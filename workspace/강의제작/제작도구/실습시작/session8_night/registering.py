"""확인이 끝난 보고서의 정비를 정비팀 시스템에 올리는 코드 — 제공 파일, 고치지 않는다. 종합 에이전트가 정비마다 등록 도구를 부르고, 무엇을 사람에게 물을지는 app/features/lead/agent.json이 정한다.

    python run.py request [사건 번호 …]             보고서의 정비마다 정비 요청을 올리고, 사건마다 사건 기록을 남긴다(번호를 주면 그 사건만)
    python run.py pending                          승인을 기다리는 정비 요청을 본다(승인 화면 output/approvals.html을 브라우저로 연다). 옆에 붙는 기록은 지금 agent.json에 적힌 대로 다시 붙인다
    python run.py registered                       정비팀에 등록된 정비 요청을 본다
    python run.py approve <번호> --by <이름>        그대로 승인한다 → 그때 등록된다
    python run.py edit <번호> due=2026-12-11 --by <이름>      칸을 고쳐서 승인한다(칸은 화면에 보이는 이름 「언제까지」로 적어도 된다)
    python run.py reject <번호> --reason "<까닭>" --by <이름>   반려한다 → 등록하지 않는다

app/features/lead/agent.json에서 정하는 것(자세한 꼴은 app/utils/mcp_client.py와 app/utils/approval.py 맨 위 설명)
    mcp_servers      정비 요청 서버(maintenance-requests)의 주소 http://127.0.0.1:8765/mcp와, 에이전트에게 열어 줄 도구(enabled_tools). 서버의 도구: list_requests(읽기) · create_request(등록) · write_incident_record(사건 기록)
    needs_approval   부르면 바로 실행하지 않고 사람 승인 대기에 올릴 도구
    approval_view    승인할 때 초안 옆에 붙여 보일 것. 서버의 읽는 도구 말고도 아래 셋을 "tool"에 쓸 수 있다 — 에이전트가 쓴 글이 아니라 기록에서 그대로 옮긴다
        night_values(source)      그 사건의 경보를 울린 센서가 잰 값 — 첫 경보 한 시간 앞 · 경보 때 · 밤의 끝      {"source": "{source}"}
        inspection_lines(asset)   그 설비의 마지막 정기 점검 기록 줄(maintenance-system/inspections/)            {"asset": "{asset}"}
        production_orders(asset)  그 설비가 지금 만들고 있는 것과 납기                                            {"asset": "{asset}"}
    approval_roles   (있으면) 초안마다 누가 정하는지를 돌려주는 코드 파일의 자리. 랩 폴더부터 센 자리로 적는다 — 예: "app/features/lead/approval_roles.py"
                     그 파일에는 who_approves(tool, arguments)가 있어야 한다. arguments의 stop_hours가 그 정비로 설비를 세우는 시간이다

정비 시간 · 설비 정지 시간 · 부품 · 근거(그 사건의 첫 경보)는 에이전트가 적지 않고 이 코드가 채운다. 보고서에 없는 정비는 올리지 못한다.
같은 밤 · 같은 설비 · 같은 정비를 이미 올렸거나 정했으면 다시 올리지 않는다 — 처음부터 다시 돌려도 회의에서 정한 것을 또 묻지 않는다. 연습으로 다시 올리려면 그 번호의 파일을 output/pending/에서 지운다.
"""
import contextlib
import io
import json
import os
import re
import webbrowser
from datetime import date, datetime, timedelta
from pathlib import Path

from app.utils import approval, detect, mcp_client, meeting, nights, team
from app.utils import lab_agent as A

AGENT, CREATE, ROLE = 'lead', 'create_request', '아침 담당자'
FILLED = {'hours': '정비 시간', 'stop_hours': '설비 정지 시간', 'parts': '부품', 'source': '근거'}      # 초안의 칸 ← 순서표의 칸(근거는 그 사건의 첫 경보)
SYSTEM = 'maintenance-system'                          # 랩 폴더 옆의 정비 시스템 — 점검 기록 · 정비 요청 표 · 요청 서버
START_SERVER = 'python ../maintenance-system/request_server.py'
approval.now = nights.clock      # 승인 대기와 결정 기록에 찍는 날짜도 이야기 속 오늘이다


def write_page():
    from app.ui import night_page
    return night_page.approvals()


approval.write_page = write_page      # 승인 화면은 이 랩의 모양으로 그린다(app/ui/night_page.py)


# ───────────── 승인할 때 붙여 보일 것 — 기록에서 그대로 옮긴다 ─────────────
NOTES = {'night_values': '센서가 잰 값을 기록에서 그대로 옮긴 것', 'inspection_lines': '마지막 정기 점검 기록에 적힌 줄 그대로', 'production_orders': '생산 오더 표의 줄 그대로', 'list_requests': '정비 요청 서버에 지금 있는 요청'}


def label(incident):
    """정비 요청의 근거로 남기는 사건 이름 — 사건 번호는 다시 묶으면 밀리므로 첫 경보로 부른다."""
    first = incident['rows'][0]
    return f'{nights.called(first["asset"])} {first["time"][11:16]} 경보'


def night_values(source):
    incident = next((i for i in team.load_incidents() if label(i) in str(source)), None)
    if incident is None:
        raise ValueError(f'근거 「{source}」에서 어느 경보인지 찾지 못했습니다')
    _, end = nights.span()
    models = {a: u['model'] for a, u in nights.units().items()}
    from app.ui.night_page import NAMES, TOOLS
    said = lambda code: f'{TOOLS[code]}({code})' if code in TOOLS else code      # 기록의 코드에 부르는 말을 붙인다 — TRIP → 정지(TRIP)
    out, done = [], set()
    for r in incident['rows']:
        rule = next((x for x in detect.load_rules() if x['pattern'] == r['pattern'] and x['model'] in ('', models[r['asset']])), None)
        have, at = nights.tags(r['asset']), datetime.fromisoformat(r['time'])
        named = [t for t in have if rule and re.search(rf'\b{t}\b', rule['condition'])]
        for tag in named:
            if (r['asset'], tag) in done:
                continue
            done.add((r['asset'], tag))
            before = lambda t: ([x for x in have[tag] if x[0] <= t.isoformat()] or [None])[-1]
            name, unit = NAMES.get(tag, (tag, ''))
            cell = lambda x: f'{x[1]:g} {unit} ({x[0][11:16]})' if x else '값 없음'
            out.append({'설비': r['asset'], '센서': f'{name} {tag}', '한 시간 앞': cell(before(at - timedelta(hours=1))), '경보 때': cell(before(at)), '밤의 끝': cell(before(end))})
        if not named and (r['asset'], '') not in done:                # 센서 값이 아니라 상태나 값이 끊긴 것으로 울린 경보
            done.add((r['asset'], ''))
            last = max(v[-1] for v in have.values())
            state = [s for s in nights.rows(nights.folder() / 'state.csv') if s['asset'] == r['asset']][-1]
            out.append({'설비': r['asset'], '마지막 값이 들어온 때': last[0][:19].replace('T', ' '), '마지막 가동 상태': said(state['run_state']), '멈춘 까닭': said(state['trip_reason'])})
    return out


def whole(v):
    v = float(v)
    return int(v) if v.is_integer() else v


def each_asset(asset):
    return [x for x in re.split(r'\s*[·,]\s*', str(asset)) if x]


def inspection_lines(asset):
    out = []
    for a in each_asset(asset):
        found = sorted(nights.beside(f'{SYSTEM}/inspections').glob(f'{a}_*.md'))
        if not found:
            out.append({'자리': a, '적힌 글': '점검 기록이 없습니다'})
            continue
        part = ''
        for n, line in enumerate(found[-1].read_text(encoding='utf-8').splitlines(), 1):
            part = line[3:] if line.startswith('## ') else part
            if line.startswith('- ') and not line.startswith(('- 점검자', '- 점검 종류')):
                out.append({'자리': f'{found[-1].name}:{n}', '적은 곳': part, '적힌 글': line[2:]})
    return out


def production_orders(asset):
    _, end = nights.span()
    return [{'설비': r['asset'], '만드는 것': r['item'], '고객': r['customer'], '납기': r['due_at'][:16].replace('T', ' ')} for a in each_asset(asset) for r in nights.rows(A.ROOT / 'data/business/orders.csv')
            if r['asset'] == a and datetime.fromisoformat(r['planned_start']) <= end < datetime.fromisoformat(r['due_at'])]


VIEWS = {f.__name__: f for f in (night_values, inspection_lines, production_orders)}


# ───────────── 등록 앞에 서는 문 ─────────────
class Gate(approval.Gate):
    """승인 코드(app/utils/approval.py)를 이 랩에 맞춘 것 — 정비를 올릴 때만 서버의 도구를 주고, 순서표에 있는 정비만 받는다."""

    def __init__(self):
        super().__init__([mcp_client], ROLE, 'requested_by')
        self.filled = {}                                              # 에이전트에게는 보이지 않고 이 코드가 채우는 칸의 설명
        self.todo = None                                              # 올릴 정비 {(설비, 정비): 순서표의 줄} — 정비를 올리는 동안에만 있다

    def start(self, args, agent):
        pass                                                          # 다른 명령에서는 서버에 잇지 않는다. 정비를 올릴 때 request()가 open으로 잇는다

    def open(self, args, todo):
        self.todo = todo
        super().start(args, A.AGENT)

    def tools(self):
        if self.todo is None:
            return []
        out = super().tools()
        for _, spec, _ in out:
            if spec['function']['name'] == CREATE:
                form = spec['function']['parameters']
                self.filled = {k: form['properties'].pop(k) for k in FILLED if k in form['properties']}
                form['required'] = [k for k in form.get('required', []) if k not in FILLED]
        return out

    def check_settings(self):
        self.fns |= VIEWS
        super().check_settings()

    def receive(self, name, arguments):
        if name == CREATE:
            key = (str(arguments.get('asset', '')).strip(), str(arguments.get('task', '')).strip())
            if key not in self.todo:
                return {'error': f'올릴 정비에 「{key[0]} {key[1]}」이 없습니다. 올릴 정비: ' + ' / '.join(f'{a} {t}' for a, t in self.todo)}
            if key in already():
                return {'error': f'「{key[0]} {key[1]}」은 이미 올렸습니다. 다시 올리지 않습니다.'}
            row = self.todo[key]
            arguments = dict(arguments) | {k: row[c] if k == 'source' else row[c] or None if k == 'parts' else whole(row[c]) for k, c in FILLED.items()}
        return super().receive(name, arguments)

    def tool_view(self, name, item, args):
        return super().tool_view(name, item, args) | ({'note': NOTES[item['tool']]} if item['tool'] in NOTES else {})

    def command_pending(self, args):
        self.attach_again(args)
        code = super().command_pending(args)
        page = A.ROOT / approval.PAGE
        if page.is_file() and not args.no_open:
            webbrowser.open(page.as_uri())
        return code

    def attach_again(self, args):
        """기다리는 초안의 옆에 붙은 기록을 지금 설정으로 다시 붙인다 — 올린 뒤에 「승인할 때 붙여 보일 것」을 고쳤어도 다시 올릴 필요가 없게."""
        waiting, before = [e for e in approval.entries() if e['tool'] == CREATE and e['status'] in approval.WAITING], os.environ.get('LAB_NIGHT')
        servers = opened() if waiting else {}
        if not servers:
            return
        try:
            reach(servers)
        except A.Stop as stop:
            A.say(f'옆에 붙는 기록은 올릴 때 그대로입니다 — {stop.message}')
            return
        self.todo = {}
        with contextlib.redirect_stdout(io.StringIO()):                 # 서버에 이었다는 알림은 정비를 올릴 때만 보인다
            mcp_client.start(args, AGENT)
        self.tools()
        for e in waiting:
            os.environ['LAB_NIGHT'] = e['context']['night']
            e |= {'view': self.views(e), 'approver': approval.who_approves(roles, e['tool'], e['arguments']) if (roles := self.settings.get('approval_roles')) else None}
            A.write_json(A.ROOT / approval.PENDING / f'{e["number"]}.json', e)
        os.environ.pop('LAB_NIGHT') if before is None else os.environ.update(LAB_NIGHT=before)
        self.finish()

    def command_edit(self, args):
        """고칠 칸을 화면에 보이는 이름(언제까지)으로 적어도 알아듣는다."""
        entry = next((e for e in approval.entries() if args.targets and str(e['number']) == args.targets[0]), {})
        shown = {approval.field_label(k, p): k for k, p in entry.get('parameters', {}).get('properties', {}).items()}
        args.targets = [f'{shown.get(k.strip(), k)}={v}' if eq else k for k, eq, v in (t.partition('=') for t in args.targets)]
        return super().command_edit(args)

    def save(self, draft, extra=None):
        draft['context'] = (draft.get('context') or {}) | {'night': nights.name(), 'task': f'{nights.name()} 밤 {draft["arguments"].get("source", "")}의 정비'}
        if draft['tool'] == CREATE:
            draft['title'] = f'{draft["arguments"]["asset"]} {draft["arguments"]["task"]}'
            draft['context'] |= {'why': said_by_agent(draft['arguments'].get('source', ''))}
            # 승인하는 사람에게는 코드가 채운 칸도 보이고, 고칠 수도 있다
            draft['parameters'] = draft['parameters'] | {'properties': draft['parameters']['properties'] | self.filled}
        return super().save(draft, extra)


def said_by_agent(source):
    """그 사건을 조사한 에이전트가 든 원인 — 승인 화면에서 원래 기록과 나란히 두고 비교한다."""
    from app.utils import review
    number = next((i['incident'] for i in team.load_incidents() if label(i) in str(source)), None)
    answers = {a['incident']: a['answer'] for a in meeting.read_json('answers.json', 'investigate')['answers']}
    return review.plain(answers.get(number, {}).get('원인', ''))


GATE = Gate()


def already():
    """이 밤에 이미 올린 정비 요청 {(설비, 정비): 승인 대기의 줄}."""
    return {(e['arguments'].get('asset'), e['arguments'].get('task')): e for e in approval.entries() if e['tool'] == CREATE and (e.get('context') or {}).get('night') == nights.name()}


def opened():
    """종합 에이전트에게 등록 도구가 열려 있나 — 열려 있으면 그 서버들의 설정."""
    A.choose_agent(AGENT)
    servers = mcp_client.configured()
    return {n: s for n, s in servers.items() if CREATE in (s.get('enabled_tools') or [CREATE]) and CREATE not in (s.get('disabled_tools') or [])}


def tried():
    """누가 정하는지를 돌려주는 코드(approval_roles)만 지금 순서표의 정비마다 불러 본 것 → (파일, [한 줄씩]) | None(정하지 않음). run.py try가 부른다."""
    A.choose_agent(AGENT)
    roles = approval.read_approval_settings()['approval_roles']
    if not roles:
        return None
    plan = meeting.read_json('order.json', 'order')
    return roles, [f'{w["설비"]} {w["정비"]}(설비 정지 {w["설비 정지 시간"]:g}시간) → {approval.who_approves(roles, CREATE, {"asset": w["설비"], "task": w["정비"], "hours": w["정비 시간"], "stop_hours": w["설비 정지 시간"]}) or "정하지 않음"}' for w in plan['오늘'] + plan['미룸']]


def registered(args):
    """정비팀에 등록된 정비 요청 표 — 끝에서부터 스무 줄."""
    for r in nights.rows(nights.beside(f'{SYSTEM}/requests.csv'))[-20:]:
        A.say(f'{r["request_id"]}  {" · ".join(map(nights.called, r["asset"].split(" · ")))} {r["task"]} — {r["status"]} · {r["due"]}까지 · {r["requested_by"]}')
    return 0


def reach(servers):
    """정비 요청 서버가 켜져 있나, 이 랩 폴더 옆의 정비 시스템을 여는 그 서버인가 — 다른 실습에서 띄운 같은 이름의 서버가 같은 자리에 켜져 있을 수 있다."""
    for name, spec in servers.items():
        server = mcp_client.Server(name, spec)
        try:
            server.connect()
        except mcp_client.McpError:
            raise A.Stop(f'정비 요청 서버({spec.get("url") or name})가 켜져 있지 않습니다. 새 터미널을 열어 {START_SERVER} 를 실행해 켜 두고, 같은 명령을 다시 실행합니다.') from None
        finally:
            server.close()
        if CREATE in [t['name'] for t in server.tools] and Path(server.info.get('folder') or '.').resolve() != nights.beside(SYSTEM).resolve():
            raise A.Stop(f'{spec.get("url") or name}에 켜져 있는 것은 다른 실습 폴더의 정비 요청 서버입니다. 그 서버를 띄운 터미널에서 Ctrl+C로 끄고, 이 랩 폴더의 터미널에서 {START_SERVER} 를 실행해 켜 둔 뒤 같은 명령을 다시 실행합니다.')


def request_message(report, todo, picked):
    from app.utils import review
    answers = {a['incident']: a for a in meeting.read_json('answers.json', 'investigate')['answers']}
    cards = [f'- 사건 {i["incident"]} · {" · ".join(dict.fromkeys(r["asset"] for r in i["rows"]))} · 첫 경보 {i["rows"][0]["time"][11:16]} · 경보 {", ".join(dict.fromkeys(r["message"].split(" — ")[0] for r in i["rows"]))}\n'
             f'  원인: {review.plain(answers[i["incident"]]["answer"].get("원인", "적혀 있지 않음"))}\n  근거: {review.plain(answers[i["incident"]]["answer"].get("근거", "적혀 있지 않음"))}' for i in team.load_incidents() if i["incident"] in picked]
    today = date.fromisoformat(nights.name()) + timedelta(days=1)
    first = {w['key'] for w in report['오늘']}
    lines = [f'- 설비 {w["설비"]} / 할 일 {w["정비"]} / ' + (f'오늘 할 정비 → 언제까지 {today.isoformat()}' if w['key'] in first else '미룬 정비 → 언제까지는 회의에서 정하므로 빈 글') for w in todo.values()]
    return (f'회의에 낼 보고서를 확인까지 마쳤습니다. {nights.workdays()}. 정비팀 시스템에 두 가지를 남겨 주세요.\n\n'
            f'1. 사건마다 사건 기록을 남깁니다. 밤은 {nights.name()}입니다. 사건 기록 도구가 없으면 건너뜁니다.\n' + '\n'.join(cards)
            + '\n\n2. 아래 정비마다 정비 요청을 하나씩 올립니다. 설비와 할 일은 적힌 그대로 옮깁니다. 올린 것은 승인 대기에 멈추고, 할지 말지는 사람이 원래 기록을 보고 정합니다.\n' + '\n'.join(lines)
            + '\n\n모두 올린 뒤 무엇을 남겼는지 두세 문장으로 알려 주세요.')


def request(args):
    report, plan = meeting.read_json('report.json', 'report'), meeting.read_json('order.json', 'order')
    servers = opened()
    if not servers:
        raise A.Stop(f'정비 요청 등록이 아직 막혀 있습니다 — app/features/{AGENT}/agent.json에 정비 요청 서버를 잇지 않았거나, enabled_tools에 {CREATE}가 없습니다.')
    incidents, answers = team.load_incidents(), {a['incident'] for a in meeting.read_json('answers.json', 'investigate')['answers']}
    picked = set(team.pick(args, incidents)) or answers
    if picked - answers:
        n = min(picked - answers)
        raise A.Stop(f'사건 {n}{A.josa(n, "은는")} 아직 조사한 답이 없어 올릴 정비가 없습니다 — python run.py investigate {n} 부터 합니다.')
    names = {i['incident']: label(i) for i in incidents}
    works, before = {(w['설비'], w['정비']): w | {'근거': names[w['사건']]} for w in plan['오늘'] + plan['미룸'] if w['사건'] in picked}, already()
    todo = {k: w for k, w in works.items() if k not in before}
    if before:
        said = [e['status'] for e in before.values()]
        A.say(f'이 밤에 이미 올린 정비 요청 {len(said)}건은 다시 올리지 않습니다(' + ' · '.join(f'{s} {said.count(s)}건' for s in dict.fromkeys(said)) + ').')
    if not todo:
        again = ' · '.join(f'{e["number"]}.json' for k, e in before.items() if k in works)
        A.say('새로 올릴 정비 요청이 없습니다.' + (f' 연습으로 다시 올려 보려면 output/pending/에서 {again}{A.josa("json", "을를")} 지우고 같은 명령을 다시 실행합니다(이미 등록된 요청은 정비팀 표에 그대로 남습니다).' if again else ''))
        return 0
    reach(servers)
    GATE.open(args, todo)
    meeting.ASKING = False
    A.FILES['result_fields'] = f'app/features/{AGENT}/올릴-때는-쓰지-않음.json'
    j = team.job(0, request_message(report, todo, picked), f'정비 요청 {len(todo)}건 올리기', 'request')
    j['run_name'] = f'{nights.tag()}--request'
    code = A.run_jobs([j], args)
    trace = json.loads((A.ROOT / 'output/trace' / f'{j["run_name"]}.json').read_text(encoding='utf-8'))
    called = [(r.get('arguments') or {}) for s in trace['steps'] for r in s.get('tool_runs', []) if r.get('tool') == CREATE and r.get('status') == 'ok']
    records = sum(r.get('tool') == 'write_incident_record' and r.get('status') == 'ok' for s in trace['steps'] for r in s.get('tool_runs', []))
    if records:                                                         # 승인 없이 한 일도 보이게 한다 — 무엇이 멈추고 무엇이 바로 됐는지
        A.say(f'사건 기록 {records}건은 사람에게 묻지 않고 바로 남겼습니다.')
    waiting = {k: e for k, e in already().items() if k in todo}
    left = [k for k in todo if k not in waiting and k not in {(c.get('asset'), c.get('task')) for c in called}]
    if len(waiting) < len(todo) - len(left):
        A.say(f'사람 승인 없이 바로 등록된 정비 요청이 {len(todo) - len(left) - len(waiting)}건 있습니다 — app/features/{AGENT}/agent.json의 needs_approval에 {CREATE}가 없습니다.')
    if left:
        A.say('올리지 못한 정비가 있습니다 — ' + ' / '.join(f'{a} {t}' for a, t in left) + '. python run.py request 를 다시 실행하면 남은 것만 올립니다.')
    return 1 if left else code
