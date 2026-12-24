"""보고서를 확인하는 코드의 틀 — 제공 파일, 고치지 않는다. 코드로 볼 것은 app/features/check_report.py가, 글을 읽고 볼 것은 검토자 에이전트(app/features/reviewer/)가 맡는다.

    python run.py review            확인하고, 짚인 곳이 있으면 종합 에이전트가 고쳐 쓰게 한 뒤 다시 확인한다(app/features/reviewer/agent.json의 rounds번까지)
    python run.py review --no-fix   확인만 하고 고치지 않는다 — 일부러 틀리게 쓴 보고서를 넣어 볼 때 쓴다

읽는 것은 output/nights/<밤>/report.json이다. 보고서의 줄은 「미룸 2-1」 · 「오늘 1-1」 · 「정할 것 1」 · 「함께 읽고 알게 된 것 1」 · 「확인하지 못한 것 1」처럼 부른다(lines()).
app/features/check_report.py에는 check(report, facts)가 있어야 한다. 짚인 곳의 목록 [{"줄": "오늘 1-1", "무엇이": "…"}, …]을 돌려준다(없으면 []). 값과 목록이 맞는지를 본다 — 에이전트가 쓴 글의 꼴(「정할 것」의 칸 이름 · 고를 수 있는 것을 나눈 모양)은 쓸 때마다 다르니 재지 않는다. 틀렸다고 잘라 말할 수 없어 따져 봐야 하는 것에는 "따져 볼 것": True를 함께 넣는다 — 그 줄을 맡은 검토자에게 넘기고, 검토자가 맞다고 하면 짚은 것에서 뺀다. 검토자가 읽지 않는 「오늘」과 「확인하지 못한 것」에는 달지 않아도 된다.
    report   report.json 그대로
    facts    {"경보": 그 밤 경보 목록, "사건": 사건 목록, "순서": order.json, "답": answers.json의 답 목록, "이미 등록된 요청": 그 밤이 오기 전에 정비팀에 등록되어 아직 끝나지 않은 요청 [{"설비", "정비", "상태", "번호"}], "줄": {줄 이름: 그 줄의 글}, "검토자가 본 자료": [글, …]}
검토자의 도구는 조사 에이전트의 것(app/features/investigator/tools.py)을 그대로 함께 쓴다 — 복사하거나 다시 만들지 않는다. 검토자 폴더에 tools.py를 따로 두면 그 파일에 def로 적은 함수만 쓴다.
검토자 에이전트는 자료를 읽기만 한다. 보고서의 줄마다 하나씩 동시에 켜서 그 줄만 맡긴다 — 하나에게 보고서를 통째로 맡기면 읽을 것이 쌓여 느리고, 답이 길이 한도에 닿아 잘리기도 한다.
    맡기는 줄은 에이전트가 쓴 「정할 것」 · 「미룸」 · 「함께 읽고 알게 된 것」이다. 「확인하지 못한 것」은 맡기지 않는다. 결과에는 「판정」(맞다 · 다르다)과 「짚은 것」(다르면 무엇이 다른지) 칸이 있어야 하고, 「본 자료」 칸이 있으면 함께 남긴다.
고치는 것은 종합 에이전트다. 짚인 줄과, 그 줄이 바뀌면 달라지는 「정할 것」만 다시 쓰고, 나머지 줄은 이 코드가 그대로 둔다. 고칠 때도 짚인 줄마다 하나씩 동시에 켠다 —
    한꺼번에 맡기면 줄이 늘수록 생각이 길어져 답이 길이 한도에 닿기 쉽다. 고쳐 쓰지 못한 줄이 있어도 멈추지 않고, 그 줄에 짚인 것을 보고서에 남긴다.
    마지막 확인에서도 짚인 줄은 빼지 않고 그대로 둔 채, 무엇이 짚였는지를 보고서 맨 아래에 남긴다 — 어느 쪽이 맞는지는 회의에서 사람이 읽어 보고 정한다.
쓰는 것  output/nights/<밤>/review.json — 확인할 때마다 코드가 짚은 것과 검토자가 짚은 것, 그리고 고쳐 쓴 글
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from app.utils import lab_agent as A
from app.utils import meeting, nights, team

CODE, AGENT, SHARED_TOOLS = 'app/features/check_report.py', 'reviewer', 'app/features/investigator/tools.py'
VERDICT, FOUND, SEEN = '판정', '짚은 것', '본 자료'
SAME, DIFFERENT = '맞다', '다르다'
SETTINGS_KEYS = ('rounds',)
ROUNDS_LIMIT = 3
TURNS = ('', '첫 번째', '두 번째', '세 번째')
READ, DOUBT = ('정할 것', '미룸', '함께 읽고 알게 된 것'), '따져 볼 것'      # 검토자가 읽는 줄 · 코드가 검토자에게 넘기는 표시
KINDS = {'정할 것': '회의에서 사람이 고를 일을 적은 줄입니다. 고를 수 있는 것에는 순서표와 다르게 하자는 길도 들어가니, 순서표와 다르다는 것만으로는 틀린 것이 아닙니다.',
         '미룸': '순서표가 다음 근무일로 미룬 정비를 정말 미뤄도 되는지 종합 에이전트가 판단한 줄입니다. 「미루면 안 된다」는 순서를 바꾸자고 회의에 알리는 말이라, 순서표와 다르다는 것만으로는 틀린 것이 아닙니다.',
         '함께 읽고 알게 된 것': '여러 사건의 답을 함께 읽고 알게 된 것을 적은 줄입니다.'}      # 줄마다 무엇을 적은 것인지 — 모르면 순서표와 다른 판단을 모순으로 짚는다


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
    for name in ('정할 것', '함께 읽고 알게 된 것', '확인하지 못한 것'):
        for k, v in enumerate(report[name], 1):
            out[f'{name} {k}'] = plain(v)
    return out


def called(report, name):
    """터미널에 보일 줄의 이름 — 번호만으로는 어느 줄인지 알 수 없어 설비와 정비를, 「정할 것」이면 묻는 말을 붙인다."""
    kind, _, key = name.rpartition(' ')
    if kind in ('오늘', '미룸'):
        w = next((w for w in report[kind] if w['key'] == key), None)
        return f'{name} {meeting.together(w["설비"])} {w["정비"]}' if w else name
    v = report[kind][int(key) - 1] if kind == '정할 것' and key.isdigit() and int(key) <= len(report[kind]) else None
    head = next(iter(v.values()), '') if isinstance(v, dict) else v
    return f'{name} 「{head}」' if isinstance(head, str) and 0 < len(head) <= 60 else name


def registered():
    """그 밤까지 정비팀에 등록되어 아직 끝나지 않은 정비 요청 — 랩 폴더 옆 정비 시스템의 표에서 읽는다."""
    return [{'설비': r['asset'], '정비': r['task'], '상태': r['status'], '번호': r['request_id']} for r in nights.rows(nights.beside('maintenance-system/requests.csv')) if r['requested_at'] <= nights.name() and (r['status'] != '완료' or r['due'] > nights.name())]


def facts_of(report, seen=()):
    return {'경보': nights.alarms(), '사건': [{'incident': i['incident'], 'alarms': i['alarms']} for i in team.load_incidents()], '순서': meeting.read_json('order.json', 'order'),
            '답': meeting.read_json('answers.json', 'investigate')['answers'], '이미 등록된 요청': registered(), '줄': lines(report), '검토자가 본 자료': list(seen)}


def by_code(report, seen=()):
    p = A.ROOT / CODE
    if not p.is_file():
        return None
    facts = facts_of(report, seen)
    spec = importlib.util.spec_from_file_location('student_check', p)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        if not callable(getattr(module, 'check', None)):
            return None
        got = module.check(json.loads(json.dumps(report)), facts)
    except A.Stop:
        raise
    except Exception as e:
        raise A.Stop(f'{CODE}가 멈췄습니다 — {type(e).__name__}: {e} ({A.where(e)})') from None
    return tidy(got, CODE)


def tried():
    """검사 코드만 지금 보고서로 돌려 본 것 → (파일, [짚은 것 한 줄씩]) | None(아직 없음). run.py try가 부른다."""
    if not (A.ROOT / CODE).is_file():
        return None
    report = meeting.read_report()
    found = by_code(report) or []
    return CODE, [f'보고서의 줄 {len(lines(report))}개에서 {len(found)}곳을 짚었습니다'] + [f'{called(report, x["줄"])}: {x["무엇이"]}' + (' (따져 볼 것 — 검토자에게 넘긴다)' if x.get(DOUBT) else '') for x in found]


def tidy(got, who):
    if not isinstance(got, list) or any(not isinstance(x, dict) or not x.get('무엇이') for x in got):
        raise A.Stop(f'{who}의 짚은 것이 [{{"줄": "오늘 1-1", "무엇이": "…"}}] 꼴이 아닙니다: {json.dumps(got, ensure_ascii=False)[:200]}')
    return [{'줄': str(x.get('줄', '보고서')), **{k: v for k, v in x.items() if k != '줄'}} for x in got]


def job_of(number, name, text, report, hints=()):
    """줄 하나를 검토자에게 맡기는 글."""
    cards = '\n'.join(f'- 사건 {i["incident"]}: ' + ', '.join(f'{r["time"]} {r["asset"]} {r["message"].split(" — ")[0]}' for r in i['rows']) for i in team.load_incidents())
    asked = '\n'.join(f'- 사건 {a["incident"]}에게 「{a["question"]}」 → {a["answer"]}' for a in report['물은 것']) or '- 없음'
    span, plan = nights.span(), meeting.read_json('order.json', 'order')
    works = lambda rows: ' / '.join(f'{meeting.together(w["설비"])} {w["정비"]} {w["정비 시간"]:g}시간' for w in rows) or '없음'
    taken = ' / '.join(f'{meeting.together(w["설비"])} {w["정비"]}' for w in plan['이미 잡힘']) or '없음'
    j = team.job(number, f'회의에 낼 보고서의 한 줄입니다. 이 줄이 원래 기록과 맞는지 확인해 주세요. 다른 줄은 다른 검토자가 봅니다.\n\n「{name}」 줄 — {next(v for k, v in KINDS.items() if name.startswith(k))}\n{text}\n\n' + ('검사 코드가 이 줄에서 찾은 것 — 값에서 계산해 낸 것이면 맞게 계산했는지, 아니면 어디서 나온 것인지 따져 주세요\n' + '\n'.join(f'- {h}' for h in hints) + '\n\n' if hints else '') + f'{nights.workdays()}. '
                 f'이 밤의 값 기록은 {span[0].isoformat()}부터 {span[1].isoformat()}까지 있습니다.\n\n사건과 경보\n{cards}\n\n종합 에이전트가 되물어서 받은 답\n{asked}\n\n'
                 f'정비 순서표 — 시간과 순서는 코드가 정비 표준 작업 표와 기준 표로 계산한 것이라 어디서 나온 값인지 따지지 않아도 됩니다\n- 오늘 할 정비(쓸 수 있는 {plan["오늘 쓸 수 있는 시간"]:g}시간 가운데 {plan["오늘 쓴 시간"]:g}시간): {works(plan["오늘"])}\n- 다음 근무일로 미룬 정비: {works(plan["미룸"])}\n- 정비팀에 미리 잡혀 있던 오늘 일: {taken}'
                 + ('\n\n회의에서 이미 정한 정비\n' + '\n'.join(done) if (done := meeting.decided_lines(meeting.decided())) else ''), f'검토 — {name}', 'review')
    j['run_name'] = f'{nights.tag()}--review-{number}'
    return j


def look(args):
    """run.py가 줄마다 켜는 프로세스 하나 — 보고서의 줄 하나를 검토자에게 맡긴다(review가 부른다)."""
    if not A.path('tools').is_file():                                 # 도구 파일을 두 벌 두면 한쪽만 고치게 된다
        A.FILES['tools'] = SHARED_TOOLS
    number, item = int(args.targets[0]), json.loads(nights.out('review_lines.json').read_text(encoding='utf-8'))
    name, text = item['줄'][number % 100 - 1]
    return A.run_jobs([job_of(number, name, text, item['보고서'], item['따져 볼 것'].get(name, []))], args)


def by_reviewer(report, turn, only=None, hints=None):
    """보고서의 줄마다 검토자를 하나씩 켜 동시에 맡긴다 → 짚은 것의 목록. only = 이 줄들만(고쳐 쓴 뒤에는 고친 줄만 다시 본다). hints = 검사 코드가 넘긴 것 {줄: [글]}."""
    if not (A.ROOT / 'app/features' / AGENT / 'instructions.md').is_file():
        return None
    team.need_agent(AGENT, (VERDICT, FOUND))
    rows = [(k, v) for k, v in lines(report).items() if k.startswith(READ)]
    rows = [r for r in rows if only is None or r[0] in only]
    nights.out('review_lines.json').write_text(json.dumps({'줄': rows, '보고서': report, '따져 볼 것': hints or {}}, ensure_ascii=False), encoding='utf-8')
    if rows:
        A.say(f'{TURNS[turn]} 확인 — 보고서에서 확인할 줄 {len(rows)}개를 검토자 에이전트 {len(rows)}개에게 하나씩, 동시에 맡깁니다.')
    with ThreadPoolExecutor(max_workers=6) as pool:
        got = list(pool.map(lambda k: one_line(turn * 100 + k, rows[k - 1][0]), range(1, len(rows) + 1)))
    off = [x for x in got if x and x.get('켜지 못함')]
    if rows and len(off) == len(rows):                                # 줄마다 「끝내지 못했다」만 늘어놓으면 도구 파일이 잘못된 것을 알 수 없다
        raise A.Stop(f'검토자 에이전트를 켜지 못했습니다 — {off[0]["켜지 못함"]}')
    return [x for x in got if x]


def one_line(number, name):
    trace, log = A.ROOT / 'output/trace' / f'{nights.tag()}--review-{number}.json', nights.out(f'log-review-{number}.txt')
    trace.unlink(missing_ok=True)
    with open(log, 'w', encoding='utf-8', newline='\n') as f:
        try:
            subprocess.run([sys.executable, '-X', 'utf8', 'run.py', 'look', str(number), '--agent', AGENT, '--no-open'], cwd=A.ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=team.TIMEOUT_S,
                           env=os.environ | {'LAB_NIGHT': nights.name()})
        except subprocess.TimeoutExpired:
            pass
    got = json.loads(trace.read_text(encoding='utf-8')) if trace.is_file() else {}
    if errors := team.tool_errors(got):                               # 기록을 읽지 못한 채 「맞다」고 한 것일 수 있다
        A.say(f'  {name} 줄을 본 검토자 — {team.errors_said(errors)}')
    values = (got.get('result') or {}).get('values') or {}
    if not values.get(VERDICT) and (m := re.match(rf'\W*{VERDICT}\W*({SAME}|{DIFFERENT})\b(.*)', got.get('final_answer') or '', re.S)):      # JSON 대신 「판정: 맞다 …」처럼 글로 적은 답 — 확인은 끝났고 꼴만 다르다
        values = {VERDICT: m[1], FOUND: m[2].strip()}
    stopped = got.get('stopped') or {}
    if stopped.get('reason') != 'answered' or values.get(VERDICT) not in (SAME, DIFFERENT):      # 확인하지 못한 줄을 이상 없음으로 넘기지 않는다
        last = ([x.strip() for x in log.read_text(encoding='utf-8').splitlines() if x.strip()] or ['까닭이 남지 않음'])[-1]
        why = f'「{VERDICT}」 칸에 {SAME} · {DIFFERENT}가 없음' if stopped.get('reason') == 'answered' else stopped.get('text') or last
        return {'줄': name, '무엇이': f'검토자가 이 줄의 확인을 끝내지 못했다 — {why}', '끝내지 못함': True} | ({} if got else {'켜지 못함': last})
    return None if values[VERDICT] == SAME else {'줄': name, '무엇이': plain(values.get(FOUND) or '무엇이 다른지 적지 않음'), SEEN: plain(values.get(SEEN) or '')}


def fix_message(report, name, hits):
    """짚인 줄 하나를 종합 에이전트에게 고쳐 쓰게 하는 글 — 조사한 답과 순서표 뒤에 붙는다."""
    parts = {f'정할 것 {k}': json.dumps(v, ensure_ascii=False) for k, v in enumerate(report['정할 것'], 1) if isinstance(v, dict)}      # 칸을 나눠 적은 줄은 그 칸이 보이게 준다
    return ('\n\n앞서 쓴 보고서\n' + '\n'.join(f'- {k}: {v}' for k, v in (lines(report) | parts).items()) + '\n\n확인하다 짚인 곳\n'
            + '\n'.join(f'- {name}: {x["무엇이"]}' + (f' (본 자료: {x[SEEN]})' if x.get(SEEN) else '') for x in hits)
            + f'\n\n「{name}」 줄만 고쳐 주세요. 「본 자료」는 검토자가 그 설비의 기록에서 직접 읽은 값이라 조사한 답에 없더라도 그대로 쓸 수 있습니다. 짚은 것이 맞는지 답과 비교해 보고, 맞으면 다른 곳만 그 값으로 바로잡아 그 줄을 다시 쓰고(맞는 이야기까지 지우지 않습니다), 짚은 것이 틀렸으면 빈 객체 {{}}를 냅니다. 회의에 온 사람은 고치기 전 글을 보지 못하니, 앞에 무엇이라고 적었었는지나 무엇을 고쳤는지는 적지 않습니다. 고친 것 때문에 「정할 것」의 줄이 달라져야 하면 그 줄도 함께 냅니다. 마지막 답은 줄 이름을 이름으로 둔 JSON 객체 하나로 냅니다. '
            '「미룸」 줄은 {"판단": "' + ' · '.join(meeting.VERDICTS) + ' 가운데 하나", "까닭": "한두 문장"}, 「함께 읽고 알게 된 것」 줄은 {"사건": [번호], "알게 된 것": "한두 문장"}, 「정할 것」 줄은 앞서 쓴 것과 같은 칸으로 나눠 적습니다. 다른 줄은 글로 적습니다. '
            '읽는 사람은 그대로 회의에 온 사람들이라, 검토자가 쓴 센서 이름 · 조치 번호 · 상태 코드는 지시에 적힌 대로 읽는 사람이 아는 말로 바꿔 씁니다. '
            '「정할 것」은 하자던 조치가 안 되는 것으로 드러나도 지우지 않습니다 — 그 설비를 어떻게 할지는 여전히 회의에서 정해야 하니, 무엇이 왜 안 되는지와 남은 길을 적습니다. 줄 전체가 사실이 아니라서 남길 말이 없을 때만 null로 적습니다. JSON 앞뒤에 다른 글을 쓰지 않습니다.')


def rewrite(args):
    """run.py가 짚인 줄마다 켜는 프로세스 하나 — 그 줄을 종합 에이전트에게 고쳐 쓰게 한다(review가 부른다)."""
    number, item = int(args.targets[0]), json.loads(nights.out('fix_lines.json').read_text(encoding='utf-8'))
    name, hits = item['짚인 줄'][number % 100 - 1]
    got = meeting.ask_lead(fix_message(item['보고서'], name, hits), f'-fix-{number}', f'고쳐 쓰기 — {name}', item['보고서']['물은 것'], args)
    nights.out(f'fix-{number}.json').write_text(json.dumps({'고친 줄': got, '물은 것': meeting.ASKED}, ensure_ascii=False), encoding='utf-8')
    return 0


def one_fix(number):
    """→ ({줄 이름: 다시 쓴 것}, 되물은 것) 또는 끝내지 못한 까닭(글)."""
    made, log = nights.out(f'fix-{number}.json'), nights.out(f'log-fix-{number}.txt')
    trace = A.ROOT / 'output/trace' / f'{nights.tag()}--report-fix-{number}.json'
    made.unlink(missing_ok=True)
    trace.unlink(missing_ok=True)
    with open(log, 'w', encoding='utf-8', newline='\n') as f:
        try:
            subprocess.run([sys.executable, '-X', 'utf8', 'run.py', 'rewrite', str(number), '--agent', meeting.AGENT, '--no-open'], cwd=A.ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=team.TIMEOUT_S,
                           env=os.environ | {'LAB_NIGHT': nights.name()})
        except subprocess.TimeoutExpired:
            return f'{team.TIMEOUT_S}초 안에 끝나지 않음'
    if made.is_file():
        got = json.loads(made.read_text(encoding='utf-8'))
        return got['고친 줄'], got['물은 것']
    stopped = (json.loads(trace.read_text(encoding='utf-8')) if trace.is_file() else {}).get('stopped') or {}
    last = ([x.strip() for x in log.read_text(encoding='utf-8').splitlines() if x.strip()] or ['까닭이 남지 않음'])[-1]
    return stopped['text'] if stopped.get('reason') not in (None, 'answered') and stopped.get('text') else last


def fixed(report, found, turn):
    """짚인 줄마다 종합 에이전트를 하나씩 켜 그 줄만 다시 쓰게 한다 → (고친 보고서, 글이 달라진 줄의 이름, 고치지 않은 줄에 짚인 것, {짚인 줄: 고친 글 — 지웠으면 빈 글})."""
    now, hits = lines(report), {}
    for x in found:
        if x['줄'] in now and not x['줄'].startswith('오늘'):            # 「오늘」은 코드가 순서표에서 옮긴 줄이라 에이전트가 바꾸지 않는다
            hits.setdefault(x['줄'], []).append(x)
    names, out, left, asked, done, wrote = list(hits), json.loads(json.dumps(report)), [], list(report['물은 것']), set(), {}
    if not names:
        return out, set(), [], {}
    A.say('종합 에이전트가 짚인 줄만 고쳐 씁니다' + (f' — {len(names)}줄을 하나씩, 동시에 맡깁니다.' if len(names) > 1 else '.'))
    nights.out('fix_lines.json').write_text(json.dumps({'보고서': report, '짚인 줄': [[n, hits[n]] for n in names]}, ensure_ascii=False), encoding='utf-8')
    with ThreadPoolExecutor(max_workers=6) as pool:
        got = list(pool.map(lambda k: one_fix(turn * 100 + k), range(1, len(names) + 1)))
    for name, answer in zip(names, got):
        put = {} if isinstance(answer, str) else {k: v for k, v in answer[0].items() if v or v is None}      # {"정할 것 1": {}}처럼 빈 것은 고칠 것이 없다는 답이다 — 지우는 것은 null뿐
        asked += [a for a in ([] if isinstance(answer, str) else answer[1]) if a not in asked]
        for line, value in put.items():
            kind, _, key = line.rpartition(' ')
            if line not in now or line in done or kind == '오늘' or (line != name and (kind != '정할 것' or line in hits)):
                continue                                                 # 짚지 않은 줄과 다른 에이전트가 맡은 줄은 바꾸지 않는다
            if kind != '미룸':
                out[kind][int(key) - 1] = value
            elif isinstance(value, dict) and value.get('판단') in meeting.VERDICTS and value.get('까닭'):
                next(w for w in out['미룸'] if w['key'] == key).update({'판단': value['판단'], '까닭': str(value['까닭'])})
            else:
                continue
            done.add(line)
        why = '' if name in done else f'종합 에이전트가 고쳐 쓰지 못했다 — {answer}' if isinstance(answer, str) else '종합 에이전트가 낸 글이 정해진 꼴이 아니라 넣지 않았다' if name in put else '종합 에이전트는 이 줄이 맞다고 보고 그대로 두었다'
        A.say(f'  {called(report, name)}: ' + (why or ('고쳐 썼다' if put[name] else '지웠다')))
        left += [x | {'이름': called(report, name), '무엇이': f'{x["무엇이"]} ({why})'} for x in hits[name]] if why else []
        wrote[name] = '' if name in done and not put[name] else lines(out)[name]      # 지운 줄을 걷어 내면 번호가 당겨지니, 그 앞에 옮겨 둔다
    for kind in ('정할 것', '함께 읽고 알게 된 것', '확인하지 못한 것'):
        out[kind] = [x for x in out[kind] if x]
    out['물은 것'] = asked
    return out, {k for k, v in lines(out).items() if v not in now.values()}, left, wrote      # 줄을 지우면 번호가 당겨지므로 글로 비교한다


def said(got):
    lost = sum(bool(x.get('끝내지 못함')) for x in got)
    return (f'{len(got) - lost}곳을 짚음' if len(got) > lost else '짚은 곳 없음' if lost else '이상 없음') + (f' · 확인을 끝내지 못한 줄 {lost}개' if lost else '')


def review(args):
    report = meeting.read_report()
    A.choose_agent(AGENT) if (A.ROOT / 'app/features' / AGENT / 'agent.json').is_file() else None
    rounds = min(ROUNDS_LIMIT, int(A.read_settings().get('rounds', 2))) if A.AGENT == AGENT else 1
    log, only, kept, seen = [], None, [], list(report.get(SEEN, []))      # 앞 검토가 찾은 값으로 고쳐 쓴 줄을 「없는 숫자」로 잡지 않게 이어 준다
    for turn in range(1, rounds + 1):
        code, hints = by_code(report, seen), {}
        for x in code or []:
            if x.get(DOUBT) and x['줄'].startswith(READ):
                hints.setdefault(x['줄'], []).append(x['무엇이'])
        agent = by_reviewer(report, turn, only, hints)
        if agent is not None and code is not None:                    # 따져 볼 것은 틀렸다는 뜻이 아니라 검토자에게 넘기는 표시다 — 판정은 검토자의 목록에 있고, 검토자가 읽지 않는 줄의 것은 짚은 것으로 세지 않는다
            code = [x for x in code if not x.get(DOUBT)]
        seen += [x[SEEN] for x in agent or [] if x.get(SEEN)]
        if code is None and agent is None:
            raise A.Stop(f'확인할 것이 아직 없습니다 — {CODE}나 app/features/{AGENT}/를 먼저 채웁니다.')
        log.append({'차례': turn, '검사 코드': code, '검토자': agent})
        for who, got in (('검사 코드', code), ('검토자 에이전트', agent)):
            A.say(f'{TURNS[turn]} 확인 · {who} — ' + ('아직 없음' if got is None else said(got)))
            for x in got or []:
                A.say(f'  {called(report, x["줄"])}: {x["무엇이"]}')
        found = [x for x in (code or []) + (agent or []) if not x.get('끝내지 못함')]
        if not found or args.no_fix or turn == rounds:
            break
        report, only, more, log[-1]['고친 글'] = fixed(report, found, turn)
        kept += more
        if not only:                                                  # 달라진 줄이 없으면 다시 볼 것도 없다
            break
    report[SEEN] = list(dict.fromkeys(seen))
    last = [x for x in (log[-1]['검사 코드'] or []) + (log[-1]['검토자'] or []) if x['줄'] not in {k['줄'] for k in kept}]
    notes = [f'짚였지만 고쳐지지 않은 것 — {x["이름"]}: {x["무엇이"]}' for x in kept]
    notes += [f'짚였지만 고쳐지지 않은 것 — {called(report, x["줄"])}: {x["무엇이"]}' for x in last]
    report['검토'] = notes or [f'「{" · ".join(READ)}」을 {len(log)}번 확인했고 이상이 없습니다. 「확인하지 못한 것」은 확인하지 않았습니다']
    nights.out('review.json').write_text(A.hide(json.dumps(log, ensure_ascii=False, indent=1)) + '\n', encoding='utf-8', newline='\n')
    if args.no_fix:
        A.say('확인만 했습니다 — 보고서는 바꾸지 않았습니다.')
    else:
        team.open_page('보고서', meeting.keep_report(report), args)
    return 0
