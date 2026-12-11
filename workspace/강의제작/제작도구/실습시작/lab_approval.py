"""사람 승인 자리 — 에이전트 설정에 적은 도구는 모델이 불러도 바로 실행하지 않고, 사람이 보고 정한 것만 실행하는 배관(미리 만들어 둔 코드, 고치지 않는다).
파이썬 3.13 이상 표준 라이브러리만 쓴다. 사람이 정하는 길은 그 랩의 run.py가 고른다 — 둘 가운데 하나다:
    대화에서 그 자리에서 정하기(queue=False — 사람의 말로 맡기는 대화 랩)
        모델이 그 도구를 부르면 대화가 멈추고 터미널에 부를 값과 쓸 곳을 띄워 「실행할까요? (y/N)」를 묻는다. y면 곧바로 실행해 그 결과를 모델에게 돌려주고,
        아니면 실행하지 않고 「[사람이 반려함]」과 까닭을 돌려준다. 승인 대기 · 결정 명령(pending · approve · edit · reject)은 없다.
    승인 대기에 올려 나중에 정하기(queue=True, 기본 — 경보 · 일을 맡겨 두고 사람이 따로 정하는 랩)
        모델이 그 도구를 부르면 실행하지 않고 승인 대기에 올리고, 사람이 결정 명령으로 승인 · 고쳐서 승인한 것만 배관이 그 값으로 실행한다.
        이 랩에서도 대화(python run.py chat)로 맡기면 그 자리에서 묻는다.

run.py가 MCP 서버 잇기(app/utils/mcp_client.py)를 이 배관으로 감싸 lab_agent.main(extensions=[…])로 넘긴다 — 이은 서버가 내놓는 도구를 이 배관이 받아,
승인이 필요한 도구만 바꿔 에이전트에게 준다:
    lab_agent.main(extensions=[skills, approval.around(mcp_client, role='아침 담당', signer='requested_by')])
    lab_agent.main(extensions=[skills, approval.around(mcp_client, role='나', queue=False, where=…)], chat=True)
    role   = 결정한 사람의 역할로 남길 이름(승인 대기에서는 결정 명령에 --as를 쓰지 않았을 때).
    signer = (있으면) 승인이 필요한 도구의 칸 가운데 「누가 걸었나」를 적는 칸 — 모델에게는 이 칸을 보이지 않고(모델이 지어 넣지 않게),
             승인 · 고쳐서 승인으로 실행할 때 배관이 결정한 사람의 이름(역할)을 넣는다.
    name   = (있으면) --by를 쓰지 않았을 때 결정한 사람의 이름. 없으면 결정마다 --by가 있어야 한다 — 누가 정했는지가 기록에 남아야 책임을 묻는다.
    queue  = 위의 두 길 가운데 무엇인가(False면 대화에서 그 자리에서만 정하고, 결정 명령을 두지 않는다).
    where  = (있으면) 쓸 곳의 이름을 함께 보이는 법 — {"field": "<초안의 칸>", "tool": "<읽는 도구>", "key": "<그 도구에 id를 넣을 이름>", "empty": "<칸이 비었을 때의 말>"}.
             그 칸에 든 id마다 읽는 도구로 그것을 불러 돌려준 이름(title)을 「쓸 곳」으로 보인다(id만으로는 사람이 어디에 쓰는지 알 수 없다).

설정 — 에이전트 설정 파일(app/features/agent.json):
    "needs_approval": ["<도구 이름>", …]
        사람 승인 뒤에만 실행할 도구. 이은 서버(mcp_servers)의 도구여야 하고, 그 서버의 허용 목록(enabled_tools)에도 있어야 에이전트 도구 목록에 든다.
        승인 대기로 정하는 실행에서는 부를 값(초안)과 그때의 맥락을 승인 대기(output/pending/<번호>.json)에 저장한 뒤 모델에게는
        「[사람 승인을 기다림] 승인 대기 <번호>번 …」을 돌려준다. 모델에게 보내는 그 도구의 설명 끝에도 그 실행에서 실제로 일어나는 일 한 줄이 붙는다
        (그 자리에서 정하는 실행이면 「사람이 그 자리에서 정하고 결과가 돌아온다」, 승인 대기면 「결과가 이 대화로 돌아오지 않는다」).
    "approval_view": [{붙일 것}, …]
        승인 대기는 초안(부를 값 — 칸마다, 비어 있으면 「(빈 칸)」)을 늘 보인다. 여기에 적은 것은 초안 아래에 더 붙는다(적은 차례대로) — 사람이 초안을
        무엇과 대 보고 정할지를 고르는 자리다. 아무것도 적지 않으면 초안만 보인다. 붙일 것마다 "name"(화면에 보일 이름)과, 할 수 있는 일 둘 가운데 하나를 적는다:
            "file_lines": "<초안의 칸 이름>"
                그 칸에 적힌 「파일:줄」(여럿이면 · 나 쉼표로 잇는다)을, 그 실행에서 도구가 돌려준 글(파일 이름 file과 줄 번호를 붙인 글 text —
                「21: …」 줄)에서 찾아 그 줄 그대로 붙인다. 못 찾으면 못 찾았다고 붙인다.
            "tool": "<읽는 도구>", "arguments": {"<넣을 값 이름>": "{<초안의 칸 이름>}" 또는 정한 값, …}
                이은 서버의 읽는 도구 하나를 그 값으로 불러 돌려준 것을 붙인다. 승인이 필요한 도구는 쓸 수 없다.
        승인 대기에 오르는 그때 한 번 만들어 함께 저장한다 — 사람이 본 것이 그때의 것으로 남는다.
    "approval_roles": "<랩 폴더 기준 .py 파일>"
        (있으면) 초안마다 승인할 사람(역할)을 정하는 코드. 그 파일의 who_approves(tool, arguments)가 역할 이름(글)을 돌려준다 — 승인 대기에 오를 때 부른다.
        역할이 정해진 초안은 그 역할 자리(--as <역할>)에서만 결정할 수 있다. 없으면 모든 초안을 누구든 결정할 수 있다.

명령(queue=True인 랩만 — 사람이 자기 터미널에서 친다, LLM을 부르지 않는다):
    python run.py pending                          승인 대기와 초안마다 함께 보일 것을 띄운다(output/approvals.html에도 쓴다)
    python run.py approve <번호>                   그 초안을 그대로 승인한다 → 배관이 그 값으로 도구를 부르고 결과를 남긴다
    python run.py edit <번호> <칸 이름>=<값> …       그 칸을 고쳐서 승인한다(값은 JSON으로 읽히면 그 값, 아니면 글) → 고친 값으로 부른다
    python run.py reject <번호> --reason "<사유>"   반려한다(사유는 꼭 쓴다) → 부르지 않는다
    --by <이름>  --as <역할>  --reason "<사유>"    결정한 사람의 이름(꼭 — run.py가 정해 두지 않았으면) · 역할 · 결정의 사유(승인에도 붙일 수 있다).
                                                   --as가 없으면 run.py가 정한 역할로 남는다

결정 뒤: 배관이 에이전트 설정의 그 서버에 이어 승인된 값으로 도구를 직접 부르고 기록만 남긴다 — 모델을 다시 부르지 않는다.
    서버에 닿지 못하면 결정을 남기지 않고 멈춘다(서버를 켜고 같은 명령을 다시 친다). 도구가 오류를 돌려주면(빈 칸 · 없는 설비 같은) 「실행 실패」와 그 까닭을
    남기고, 그 초안은 다시 고쳐서 승인하거나 반려할 수 있다. 승인 · 고쳐서 승인 · 반려로 끝난 초안은 다시 결정하지 못한다.

그 자리에서 정할 때(queue=False인 랩, 또는 대화 python run.py chat): 쓸 곳 · 부를 값과 함께 보일 것을 띄우고 「실행할까요? (y/N)」 — y면 곧바로 실행해
    그 결과를 모델에게 돌려주고, 아니면(N · 빈 줄 · 입력 없음) 실행하지 않고 「[사람이 반려함]」과 까닭을 돌려준다. 어느 쪽이든 결정 기록(승인 · 반려)에 남는다.
    (키 없이 다시 보이는 대화에서 그 도구가 기록해 두는 도구 — 로그인해 쓰는 서버의 도구 — 이면 lab_agent가 녹화 때의 결과를 꺼내 쓰므로 묻지 않는다.)

쓰는 파일
    output/pending/<번호>.json   승인 대기 하나 — 도구 · 어디서 온 도구 · 초안(부를 값) · 넣을 값의 꼴 · 그때의 맥락(맡긴 일 · 실행 이름 · 걸음) · 함께 보일 것 ·
                                 승인할 사람 · 상태(대기 · 실행 실패 · 승인 · 고쳐서 승인 · 반려) · 결정들(누가 · 역할 · 때 · 결정 · 사유 · 고치기 전후 · 실행 결과)
    output/approvals.csv         결정 기록 — 결정 하나에 한 줄(번호 · 때 · 이름 · 역할 · 결정 · 도구 · 초안 · 고친 칸 · 사유 · 실행 결과)
    output/approvals.html        승인 대기와 결정 기록 화면

다른 배관이 쓰는 자리
    Gate.hold()      초안을 승인 대기에 올리지 않고 모아 두는 동안(잇기 · 채점이 쓴다) — with gate.hold() as held: …; held = [초안, …]
    Gate.submit()    모아 둔 초안을 승인 대기에 올린다(잇기가 짚은 자리 · 고친 곳을 함께 싣는다)
    그때의 맥락은 lab_agent.RUNNING(지금 도는 실행 기록)에서 읽는다.
"""
from contextlib import contextmanager
from datetime import datetime
import csv
import html
import json
import re
import sys

from app.utils import lab_agent as A

SETTINGS_KEYS = ('needs_approval', 'approval_view', 'approval_roles')
PENDING = 'output/pending'
LOG = 'output/approvals.csv'
PAGE = 'output/approvals.html'
WAIT_TAG = '[사람 승인을 기다림]'
NOTE = (' — 이 에이전트에서는 이 도구를 부르면 바로 실행되지 않고 사람 승인 대기에 오른다. 사람이 승인하거나 고쳐서 승인하면 시스템이 그 값으로 실행하고, '
        '반려하면 실행하지 않는다. 결정과 실행 결과는 이 대화로 돌아오지 않는다.')
NOTE_HERE = (' — 이 에이전트에서는 이 도구를 부르면 사람이 그 자리에서 보고 정한다. 승인하면 실행되어 그 결과가 돌아오고, '
             '반려하면 실행하지 않고 반려와 그 까닭이 돌아온다.')        # 그 자리에서 정하는 실행(대화)의 설명 끝 — 실제로 일어나는 일과 같아야 모델이 헷갈리지 않는다
KINDS = {'data_source': '데이터베이스', 'database': '데이터베이스', 'page': '페이지'}      # 쓸 곳(where)을 읽은 도구가 알려 준 종류 → 보일 이름
WAITING = ('대기', '실행 실패')                       # 아직 결정할 수 있는 상태
DECIDED = ('승인', '고쳐서 승인', '반려')              # 끝난 상태 — 다시 결정하지 못한다
VIEW_KINDS = ('file_lines', 'tool')
LOG_COLUMNS = ['번호', '때', '이름', '역할', '결정', '도구', '초안', '고친 칸', '사유', '실행 결과']
REF = re.compile(r'([^\s:·,;()「」]+\.[A-Za-z0-9]+):(\d+)(?:\s*[-~]\s*(\d+))?')       # 파일:줄 또는 파일:줄-줄
LINE = re.compile(r'^\s*(\d+):\s?(.*)$')
YES = ('y', 'yes', 'ㅛ', '예', '네', '응')


def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def value_of(text):
    """edit의 값 — JSON으로 읽히면 그 값(숫자 · true · null …), 아니면 글 그대로."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def euro(word):
    """「…으로 · …로」 — 받침이 있으면(ㄹ 받침은 빼고) 으로."""
    last = str(word)[-1:]
    if '가' <= last <= '힣':
        tail = (ord(last) - 0xAC00) % 28
        return '으로' if tail not in (0, 8) else '로'
    return '로'


def blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


def short(v, size=120):
    text = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    text = ' '.join(str(text).split())
    return text if len(text) <= size else text[:size - 1] + '…'


def finding_text(f):
    """짚은 자리 하나를 사람이 읽는 한 줄로 — 어디서 짚었는지(by) · 초안 번호는 빼고 「이름: 값」을 잇는다(「짚은 것」 하나뿐이면 그 글만)."""
    rest = {k: v for k, v in f.items() if k not in ('by', '초안') and not blank(v)}
    if list(rest) == ['짚은 것']:
        return str(rest['짚은 것'])
    return ' · '.join(f'{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}' for k, v in rest.items())


def draft_text(arguments):
    return ' · '.join(f'{k}={short(v, 60) if not blank(v) else "(빈 칸)"}' for k, v in arguments.items())


def argument_lines(arguments, size=600):
    """부를 값을 칸마다 한 줄로(대화 중 그 자리에서 정할 때) — 목록이면 항목마다 한 줄, 빈 칸은 「(빈 칸)」. 아주 긴 값만 size에서 자른다."""
    lines = []
    for k, v in arguments.items():
        if isinstance(v, list) and v:
            lines.append(f'{k}:')
            lines += [f'  {i}. {short(x, size)}' for i, x in enumerate(v, 1)]
        else:
            lines.append(f'{k}: {short(v, size) if not blank(v) else "(빈 칸)"}')
    return lines


# ───────────── 그때의 맥락 ─────────────
def last_user(trace):
    """그 실행에서 맡긴 마지막 글(경보 · 맡긴 일 · 대화의 마지막 말) — 보낸 메시지 가운데 사람(user)의 것."""
    said = [m.get('content') for s in trace.get('steps', []) for m in s.get('sent', {}).get('new_messages', []) if m.get('role') == 'user']
    return said[-1] if said else ''


def originals_in(value, out):
    """도구가 돌려준 값 안의 원문 — 파일 이름(file)과 줄 번호를 붙인 글(text의 「N: …」 줄)을 {파일: {줄 번호: 글}}로 모은다."""
    if isinstance(value, dict):
        if isinstance(value.get('file'), str) and isinstance(value.get('text'), str):
            lines = out.setdefault(value['file'], {})
            for raw in value['text'].split('\n'):
                m = LINE.match(raw)
                if m:
                    lines[int(m.group(1))] = m.group(2)
        for v in value.values():
            originals_in(v, out)
    elif isinstance(value, list):
        for v in value:
            originals_in(v, out)
    return out


def context_of(trace):
    """그때의 맥락 — 맡긴 일 · 실행 이름 · 걸음 · 에이전트 · 대화인가, 그리고 그 실행에서 도구가 돌려준 원문(함께 보일 것을 만들 때만 쓰고 저장하지 않는다).
    trace = lab_agent.RUNNING(지금 도는 실행 기록). 지금 걸음의 앞선 도구 결과까지 든다(이 호출의 기록은 아직 붙기 전이다)."""
    if not trace:
        return {}, {}
    originals = {}
    for s in trace.get('steps', []):
        for r in s.get('tool_runs', []):
            if r.get('status') == 'ok':
                originals_in(r.get('result'), originals)
    context = {'task': last_user(trace), 'run': trace.get('run'), 'step': len(trace.get('steps', [])),
               'agent': trace.get('request', {}).get('agent'), 'agent_label': trace.get('request', {}).get('agent_label'),
               'chat': trace.get('alarm', {}).get('kind') == 'chat'}
    return context, originals


# ───────────── 감싸기 ─────────────
class Gate:
    """확장(lab_agent 머리 설명 「확장」) 하나 — 안에 둔 확장(MCP 서버 잇기)을 감싸, 그 도구 가운데 needs_approval에 적힌 것을 승인 대기로 돌린다."""

    def __init__(self, inner, role, signer=None, name=None, queue=True, where=None):
        self.inner, self.role, self.signer, self.name, self.queue, self.where = list(inner), role, signer, name, queue, where
        self.here = not queue                        # 이번 실행에서 그 자리에서 정하나(start가 명령을 보고 다시 정한다)
        self.SETTINGS_KEYS = tuple(dict.fromkeys([k for ext in self.inner for k in getattr(ext, 'SETTINGS_KEYS', ())] + list(SETTINGS_KEYS)))
        self.COMMANDS = {k: v for ext in self.inner for k, v in getattr(ext, 'COMMANDS', {}).items()}
        if queue:
            self.COMMANDS |= {'pending': ('승인 대기와 초안마다 함께 보일 것을 띄운다', self.command_pending, 'args'),
                              'approve': ('승인 대기의 초안 하나를 그대로 승인한다(배관이 실행한다)', self.command_approve, 'args'),
                              'edit': ('승인 대기의 초안 하나를 고쳐서 승인한다(배관이 고친 값으로 실행한다)', self.command_edit, 'args'),
                              'reject': ('승인 대기의 초안 하나를 사유와 함께 반려한다', self.command_reject, 'args')}
        self.own = ('pending', 'approve', 'edit', 'reject') if queue else ()
        self.fns, self.specs, self.origins, self.sources = {}, {}, {}, {}
        self.held, self.made, self.settings = None, [], {}

    # ── 확장 자리 ──
    def add_arguments(self, parser):
        for ext in self.inner:
            if callable(getattr(ext, 'add_arguments', None)):
                ext.add_arguments(parser)
        if self.queue:
            parser.add_argument('--reason', metavar='사유', help='reject · approve · edit: 결정의 사유(반려에는 꼭)')
            parser.add_argument('--as', dest='role', metavar='역할', help='approve · edit · reject: 결정한 사람의 역할')
            parser.add_argument('--by', metavar='이름', help='approve · edit · reject: 결정한 사람의 이름')

    def start(self, args, agent):
        self.made = []
        self.here = not self.queue or getattr(args, 'command', None) == 'chat'
        if args.command in self.own:                 # 결정 명령은 실행할 서버 하나만 따로 잇는다(command_*)
            return
        for ext in self.inner:
            if callable(getattr(ext, 'start', None)):
                ext.start(args, agent)

    def instructions(self):
        return '\n\n'.join(x for ext in self.inner if callable(getattr(ext, 'instructions', None)) for x in [ext.instructions()] if x and x.strip())

    def notes(self):
        return [n for ext in self.inner if callable(getattr(ext, 'notes', None)) for n in (ext.notes() or [])]

    def recorded_tools(self):
        return {n for ext in self.inner if callable(getattr(ext, 'recorded_tools', None)) for n in (ext.recorded_tools() or ())}

    def result_files(self, trace):
        for ext in self.inner:
            if callable(getattr(ext, 'result_files', None)):
                got = ext.result_files(trace)
                if got:
                    return got
        return None

    def finish(self):
        for ext in self.inner:
            if callable(getattr(ext, 'finish', None)):
                ext.finish()
        if self.made:
            A.say(f'승인 대기에 초안 {len(self.made)}건을 올렸습니다({", ".join(f"{n}번" for n in self.made)}) — '
                  'python run.py pending으로 보고, approve · edit · reject로 정합니다. 화면: ' + PAGE)
            write_page()
            self.made = []

    def tools(self):
        """안에 둔 확장의 도구 — needs_approval에 적힌 도구만 승인 대기로 돌리는 함수로 바꿔 준다. 설정을 여기서 읽고 맞는지 본다."""
        self.settings = read_approval_settings()
        self.fns, self.specs, self.origins, self.sources = {}, {}, {}, {}
        out = []
        for ext in self.inner:
            for fn, spec, origin in (ext.tools() if callable(getattr(ext, 'tools', None)) else []):
                name = spec['function']['name']
                self.fns[name], self.specs[name], self.origins[name], self.sources[name] = fn, spec, origin, ext
                out.append((fn, spec, origin))
        self.check_settings()
        wrapped = []
        for fn, spec, origin in out:
            name = spec['function']['name']
            if name in self.settings['needs_approval']:
                spec = json.loads(json.dumps(spec))
                spec['function']['description'] = (spec['function']['description'] or '').rstrip() + (NOTE_HERE if self.here else NOTE)
                params = spec['function'].get('parameters') or {}
                if self.signer and self.signer in params.get('properties', {}):      # 누가 걸었나는 배관이 결정한 사람으로 넣는다 — 모델에게 보이지 않는다
                    params['properties'].pop(self.signer)
                    params['required'] = [k for k in params.get('required', []) if k != self.signer]
                self.specs[name] = spec
                wrapped.append((self.gated(name), spec, origin + ' · 사람 승인 뒤에만'))
            else:
                wrapped.append((fn, spec, origin))
        return wrapped

    def check_settings(self):
        where = A.FILES['settings']
        need, view = self.settings['needs_approval'], self.settings['approval_view']
        missing = [n for n in need if n not in self.fns]
        if missing:
            gone = self.notes()
            if gone:                                 # 닿지 못한 서버가 있으면 그 서버의 도구일 수 있다 — 이번에는 그 도구가 목록에 없으니 실행될 일도 없다
                A.say(f'{where}의 needs_approval {", ".join(missing)} — 이번 도구 목록에 없습니다(닿지 못한 서버가 있어 그 서버의 도구인지 알 수 없습니다).')
            else:
                raise A.Stop(f'{where}의 needs_approval에 적은 {", ".join(missing)}{A.josa(missing[-1], "이가")} 이번 도구 목록에 없습니다 — 이름이 맞는지, '
                             f'그 서버의 허용 목록(enabled_tools)에 있는지 봅니다(허용 목록 밖의 도구는 목록에 들지 않는다). 이은 서버의 도구: {", ".join(self.fns) or "없음"}.')
        for name in need:
            ext = self.sources.get(name)
            if ext is not None and not all(callable(getattr(ext, x, None)) for x in ('configured', 'kept_tools')) and not hasattr(ext, 'Server'):
                raise A.Stop(f'{where}의 needs_approval {name} — 이은 서버의 도구가 아니라 결정 뒤에 배관이 다시 부를 길이 없습니다.')
        for i, item in enumerate(view, 1):
            if item.get('tool') is not None:
                tool = item['tool']
                if tool in need:
                    raise A.Stop(f'{where} approval_view {i}번째({item.get("name")}) — {tool}{A.josa(tool, "은는")} 승인이 필요한 도구라 함께 보일 것을 만드는 데 쓸 수 없습니다.')
                if tool not in self.fns and not self.notes():
                    raise A.Stop(f'{where} approval_view {i}번째({item.get("name")}) — {tool}{A.josa(tool, "은는")} 이은 서버의 도구 목록에 없습니다. '
                                 f'있는 도구: {", ".join(n for n in self.fns if n not in need) or "없음"}.')

    def gated(self, name):
        def call(**arguments):
            return self.receive(name, arguments)
        call.__name__ = name
        return call

    # ── 초안 받기 ──
    def receive(self, name, arguments):
        """모델이 승인이 필요한 도구를 불렀다 — 실행하지 않고 초안으로 받는다."""
        context, originals = context_of(A.RUNNING)
        draft = {'tool': name, 'arguments': dict(arguments), 'origin': self.origins[name], 'parameters': self.specs[name]['function']['parameters'],
                 'description': self.specs[name]['function'].get('description') or '', 'servers': self.servers_for(name),
                 'context': context, 'originals': originals, 'received_at': now()}
        if self.held is not None:                    # 잇기 · 채점 — 올리지 않고 모아 둔다
            self.held.append(draft)
            return f'{WAIT_TAG} 초안 {len(self.held)} — 사람이 승인하거나 고쳐서 승인하면 시스템이 그 값으로 실행하고, 반려하면 실행하지 않습니다.'
        if context.get('chat') or not self.queue:    # 대화 · 승인 대기가 없는 랩 — 그 자리에서 묻는다
            return self.ask_here(draft)
        number = self.save(draft)
        return f'{WAIT_TAG} 승인 대기 {number}번 — 사람이 승인하거나 고쳐서 승인하면 시스템이 그 값으로 실행하고, 반려하면 실행하지 않습니다.'

    def servers_for(self, name):
        """그 도구를 내놓은 서버의 설정({서버 이름: 설정}) — 결정 뒤 다른 실행에서 배관이 그 서버에 다시 이어 부른다."""
        ext = self.sources.get(name)
        if ext is None or not callable(getattr(ext, 'configured', None)):
            return {}
        return dict(ext.configured())

    @contextmanager
    def hold(self):
        before, self.held = self.held, []
        try:
            yield self.held
        finally:
            self.held = before

    def submit(self, drafts, extra=None):
        """모아 둔 초안을 승인 대기에 올린다. extra = 초안마다 덧붙일 것(잇기의 짚은 자리 · 고친 곳 — 초안과 같은 차례의 목록) → 번호 목록."""
        self.refresh()
        numbers = []
        for i, draft in enumerate(drafts):
            numbers.append(self.save(draft, (extra or [None] * len(drafts))[i]))
        return numbers

    def refresh(self):
        """지금 고른 에이전트의 이은 서버 도구로 다시 받는다(잇기가 검토자로 바꿨다 돌아온 뒤 — 함께 보일 것을 지금 이은 서버로 만든다)."""
        self.tools()

    def save(self, draft, extra=None):
        roles = self.settings.get('approval_roles')
        approver = who_approves(roles, draft['tool'], draft['arguments']) if roles else None
        entry = {k: v for k, v in draft.items() if k != 'originals'}
        number = next_number()
        entry |= {'number': number, 'status': '대기', 'approver': approver, 'view': self.views(draft), 'decisions': []}
        same = [e['number'] for e in entries() if e['status'] in WAITING and e['tool'] == draft['tool'] and alike(e['arguments'], draft['arguments'])]
        if same:
            entry['same_waiting'] = same                 # 같은 일로 보이는 대기 건(칸이 하나까지만 다른 초안) — 둘 다 승인하면 같은 요청이 두 번 걸린다
        if extra:
            entry['chain'] = extra
        A.write_json(A.ROOT / PENDING / f'{number}.json', entry)
        self.made.append(number)
        return number

    def views(self, draft):
        """approval_view에 적은 것을 그 초안으로 만든다 → [{'name', 'kind', 'value' | 'problem'}]."""
        out = []
        args, schema = draft['arguments'], draft['parameters']
        for item in self.settings['approval_view']:
            name = item['name']
            if item.get('file_lines') is not None:
                out.append({'name': name, 'kind': 'file_lines', 'value': file_lines(args.get(item['file_lines']), draft.get('originals') or {}, item['file_lines'])})
            elif item.get('tool') is not None:
                out.append(self.tool_view(name, item, args))
        return out

    def tool_view(self, name, item, args):
        tool = item['tool']
        filled, problems = {}, []
        for key, template in (item.get('arguments') or {}).items():
            if isinstance(template, str):
                whole = re.fullmatch(r'\{([^{}]+)\}', template)
                if whole:
                    if whole.group(1) not in args:
                        problems.append(f'초안에 {whole.group(1)} 칸이 없습니다')
                    filled[key] = args.get(whole.group(1))
                    continue
                for field in re.findall(r'\{([^{}]+)\}', template):
                    if field not in args:
                        problems.append(f'초안에 {field} 칸이 없습니다')
                    template = template.replace('{' + field + '}', '' if blank(args.get(field)) else str(args.get(field)))
            filled[key] = template
        if problems:
            return {'name': name, 'kind': 'tool', 'tool': tool, 'arguments': filled, 'problem': ' · '.join(problems) + ' — 그 도구를 부르지 않았습니다.'}
        if tool not in self.fns:
            return {'name': name, 'kind': 'tool', 'tool': tool, 'arguments': filled, 'problem': f'{tool} 도구가 이번에 없습니다(닿지 못한 서버).'}
        try:
            value = self.fns[tool](**filled)
        except Exception as exc:                     # 서버가 오류로 답하거나 닿지 못함 — 그때 그렇다고 보인다
            return {'name': name, 'kind': 'tool', 'tool': tool, 'arguments': filled, 'problem': f'{tool}{A.josa(tool, "이가")} 오류로 답했습니다 — {A.hide(exc)}'}
        return {'name': name, 'kind': 'tool', 'tool': tool, 'arguments': filled, 'value': json.loads(json.dumps(value, ensure_ascii=False, default=str))}

    def ask_here(self, draft):
        """대화에서 그 자리에서 묻는다 — 부를 값과 함께 보일 것을 띄우고 y/N. y면 곧바로 실행해 그 결과를 모델에게, 아니면 반려와 까닭을 모델에게 돌려준다.
        결정은 승인 대기와 같은 꼴(output/pending · approvals.csv)로 남는다. 빈 줄 · 입력 없음은 N이다(실행하지 않는 쪽이 기본)."""
        number = self.save(draft)
        self.made.remove(number)
        entry = load_entry(number)
        A.say(f'  ┌ 사람 승인 — {entry["tool"]}({entry["origin"].replace(" · 사람 승인 뒤에만", "")})' + (f' · 승인할 사람: {entry["approver"]}' if entry.get('approver') else ''))
        for line in self.where_lines(entry['arguments']):
            A.say('  │ 쓸 곳: ' + line)
        A.say('  │ 부를 값:')
        for line in argument_lines(entry['arguments']):          # 그 자리에서 정하려면 무엇을 어디에 쓰는지가 다 보여야 한다 — 칸마다 줄을 나눠 자르지 않고 보인다
            A.say('  │   ' + line)
        for v in entry.get('view', []):
            lines = view_lines(v)
            A.say(f'  │ {v["name"]}: ' + lines[0])
            for line in lines[1:]:
                A.say('  │     ' + line)
        choice = ask_line('  └ 실행할까요? (y/N) ').strip().lower()
        by = self.name or ''
        if choice in YES:
            role = entry.get('approver') or self.role
            def run(e, values):
                try:
                    value = self.fns[e['tool']](**values)
                except Exception as exc:
                    return None, f'{e["tool"]}{A.josa(e["tool"], "이가")} 오류로 답했습니다 — {A.hide(exc)}'
                return value, (str(value['error']) if isinstance(value, dict) and 'error' in value else None)
            decide(number, 'approve', role, by, '대화 중 그 자리에서 승인', run=run, quiet=True, sign=self.signer)
            done = load_entry(number)['decisions'][-1]
            if done['failed']:
                return f'[사람이 승인함 — 실행 실패] {done["failed"]}'
            return done['result'] if isinstance(done['result'], (dict, list, str)) else json.dumps(done['result'], ensure_ascii=False)
        reason = '' if not choice else ask_line('    반려하는 까닭(없으면 Enter): ').strip()
        decide(number, 'reject', entry.get('approver') or self.role, by, reason or '그 자리에서 반려', quiet=True)
        return '[사람이 반려함] 사람이 이 호출을 반려해 실행하지 않았습니다' + (f' — 까닭: {reason}' if reason else '') + '.'

    def where_lines(self, arguments):
        """쓸 곳 — where에 적은 칸의 id마다 읽는 도구로 불러 돌려준 이름(title)과 종류. 그 도구가 없거나 이름을 못 받으면 그렇다고(id와 함께) 보인다."""
        w = self.where or {}
        if not w:
            return []
        value = arguments.get(w['field'])
        ids = [(k, v.strip()) for k, v in value.items() if isinstance(v, str) and v.strip()] if isinstance(value, dict) else (
            [(w['field'], value.strip())] if isinstance(value, str) and value.strip() else [])
        if not ids:
            return [w.get('empty') or f'{w["field"]} 칸이 비어 있습니다']
        tool = w['tool']
        if tool not in self.fns:
            return [f'{k} {v} — 이름을 읽을 {tool}{A.josa(tool, "이가")} 이 에이전트의 허용 목록에 없어 id만 보입니다' for k, v in ids]
        out = []
        for k, v in ids:
            try:
                got = self.fns[tool](**{w['key']: v})
            except Exception as exc:
                out.append(f'{k} {v} — {tool}{A.josa(tool, "이가")} 이름을 돌려주지 않았습니다({A.hide(exc)})')
                continue
            title = got.get('title') if isinstance(got, dict) and not got.get('error') else None
            kind = (got.get('metadata') or {}).get('type') if isinstance(got, dict) and isinstance(got.get('metadata'), dict) else None
            out.append(f'「{title}」' + (f'({KINDS.get(kind, kind)})' if kind else '') if title else f'{k} {v} — {tool}{A.josa(tool, "이가")} 이름을 돌려주지 않았습니다')
        return out

    # ── 명령 ──
    def decision_args(self, args, kind):
        if not args.targets:
            raise A.Stop(f'{kind}에는 승인 대기 번호를 줍니다(예: python run.py {kind} 1). 번호는 python run.py pending으로 봅니다.')
        if args.without or args.asset or args.at:
            raise A.Stop(f'{kind}에는 --without · --asset · --at을 쓰지 않습니다.')
        by = (args.by or self.name or '').strip()
        if not by:
            raise A.Stop(f'결정한 사람의 이름을 --by로 적습니다(예: python run.py {kind} {args.targets[0]} … --by <내 이름>) — 결정 기록에 누가 정했는지가 남아야 '
                         '나중에 되짚고 책임을 물을 수 있습니다.')
        return args.targets[0], args.targets[1:], (args.role or self.role or '').strip(), by, (args.reason or '').strip()

    def command_approve(self, args):
        number, rest, role, by, reason = self.decision_args(args, 'approve')
        if rest:
            raise A.Stop(f'approve에는 번호 하나만 줍니다 — 칸을 고쳐서 승인하려면 python run.py edit {number} 이름=값.')
        decide(number, 'approve', role, by, reason, sign=self.signer)
        return 0

    def command_edit(self, args):
        number, pairs, role, by, reason = self.decision_args(args, 'edit')
        if not pairs:
            raise A.Stop(f'edit에는 고칠 칸을 이름=값으로 줍니다(예: python run.py edit {number} <칸 이름>=<값>).')
        changes = {}
        for pair in pairs:
            if '=' not in pair:
                raise A.Stop(f'「{pair}」: 고칠 칸은 이름=값 꼴로 씁니다.')
            key, value = pair.split('=', 1)
            changes[key.strip()] = value_of(value)
        decide(number, 'edit', role, by, reason, changes=changes, sign=self.signer)
        return 0

    def command_reject(self, args):
        number, rest, role, by, reason = self.decision_args(args, 'reject')
        if rest:
            raise A.Stop('reject에는 번호 하나와 --reason "사유"를 줍니다.')
        if not reason:
            raise A.Stop(f'반려에는 사유를 꼭 적습니다 — python run.py reject {number} --reason "고르지 않는 까닭".')
        decide(number, 'reject', role, by, reason)
        return 0

    def command_pending(self, args):
        if args.targets:
            raise A.Stop('pending에는 번호를 주지 않습니다 — 모든 승인 대기를 띄웁니다.')
        show_pending()
        return 0


def around(*inner, role=None, signer=None, name=None, queue=True, where=None):
    """run.py가 부른다 — 안에 둘 확장(MCP 서버 잇기)을 감싼 승인 배관 하나(role · signer · name · queue · where는 머리 설명)."""
    if where is not None and not (isinstance(where, dict) and all(isinstance(where.get(k), str) and where[k] for k in ('field', 'tool', 'key'))):
        raise ValueError('approval.around(where=…)는 {"field": 칸, "tool": 읽는 도구, "key": 넣을 이름[, "empty": 말]} 꼴이다')
    return Gate(inner, role, signer, name, queue, where)


def alike(a, b):
    """두 초안이 같은 일로 보이나 — 어느 한쪽에 값이 있는 칸 가운데 다른 칸이 하나까지면(근거만 다른 같은 일 같은)."""
    keys = [k for k in dict.fromkeys(list(a) + list(b)) if not (blank(a.get(k)) and blank(b.get(k)))]
    return bool(keys) and sum(a.get(k) != b.get(k) for k in keys) <= 1


def gate_of(extensions=None):
    """lab_agent에 넘긴 확장 가운데 승인 배관(잇기 · 채점이 찾는다). 없으면 None."""
    return next((e for e in (extensions if extensions is not None else A.EXTENSIONS) if isinstance(e, Gate)), None)


# ───────────── 설정 ─────────────
def read_approval_settings():
    """지금 고른 에이전트 설정의 needs_approval · approval_view · approval_roles — 꼴이 틀리면 그 자리를 대며 멈춘다."""
    value, where = A.read_settings(), A.FILES['settings']
    need = value.get('needs_approval', [])
    if not (isinstance(need, list) and all(isinstance(x, str) and x for x in need)):
        raise A.Stop(f'{where}의 needs_approval은 도구 이름의 목록(["<도구 이름>", …])이어야 합니다.')
    view = value.get('approval_view', [])
    if not isinstance(view, list):
        raise A.Stop(f'{where}의 approval_view는 보일 것의 목록([{{"name": "…", …}}, …])이어야 합니다.')
    for i, item in enumerate(view, 1):
        if not isinstance(item, dict) or not isinstance(item.get('name'), str) or not item['name'].strip():
            raise A.Stop(f'{where} approval_view {i}번째 — {{"name": "보일 이름", …}} 꼴이어야 합니다(name이 없음).')
        kinds = [k for k in VIEW_KINDS if k in item]
        unknown = [k for k in item if k not in ('name', 'arguments') + VIEW_KINDS and not k.startswith('_')]
        if unknown:
            raise A.Stop(f'{where} approval_view {i}번째({item["name"]})의 {", ".join(unknown)} — 읽지 않는 이름입니다(읽는 이름: name · {" · ".join(VIEW_KINDS)} · arguments).')
        if len(kinds) != 1:
            raise A.Stop(f'{where} approval_view {i}번째({item["name"]}) — file_lines · tool 가운데 하나만 적습니다(지금 {len(kinds)}개).')
        if 'file_lines' in item and not (isinstance(item['file_lines'], str) and item['file_lines']):
            raise A.Stop(f'{where} approval_view {i}번째({item["name"]}) — file_lines에는 「파일:줄」이 적힌 초안의 칸 이름을 적습니다.')
        if 'tool' in item and not (isinstance(item['tool'], str) and isinstance(item.get('arguments', {}), dict)):
            raise A.Stop(f'{where} approval_view {i}번째({item["name"]}) — tool은 도구 이름, arguments는 {{"넣을 값 이름": "{{초안의 칸 이름}}"}} 꼴입니다.')
        if 'arguments' in item and 'tool' not in item:
            raise A.Stop(f'{where} approval_view {i}번째({item["name"]}) — arguments는 tool과 함께 씁니다.')
    roles = value.get('approval_roles')
    if roles is not None:
        if not (isinstance(roles, str) and roles.endswith('.py')):
            raise A.Stop(f'{where}의 approval_roles는 랩 폴더 기준 .py 파일 자리여야 합니다(예: "app/features/approval_roles.py").')
        if not (A.ROOT / roles).is_file():
            raise A.Stop(f'{where}의 approval_roles {roles} — 그 파일이 없습니다.')
    return {'needs_approval': need, 'approval_view': view, 'approval_roles': roles}


def who_approves(relative, tool, arguments):
    fn = getattr(A.load_file(relative), 'who_approves', None)
    if not callable(fn):
        raise A.Stop(f'{relative}에 who_approves(tool, arguments) 함수가 없습니다.')
    try:
        role = fn(tool, dict(arguments))
    except Exception as exc:
        raise A.Stop(f'{relative}의 who_approves가 멈췄습니다 — {type(exc).__name__}: {A.hide(exc)} ({A.where(exc)})')
    if role is not None and not (isinstance(role, str) and role.strip()):
        raise A.Stop(f'{relative}의 who_approves는 역할 이름(글)이나 None을 돌려줘야 합니다(받은 것: {role!r}).')
    return role.strip() if role else None


def file_lines(value, originals, field):
    """초안의 한 칸에 적힌 「파일:줄」마다 그 실행에서 도구가 돌려준 원문의 그 줄 → [{'ref', 'line'} | {'ref', 'problem'}]."""
    if blank(value):
        return [{'ref': '', 'problem': f'초안의 {field} 칸이 비어 있어 원문 줄을 찾을 수 없습니다.'}]
    refs = REF.findall(str(value))
    if not refs:
        return [{'ref': str(value), 'problem': f'{field} 칸에서 「파일:줄」을 읽지 못했습니다.'}]
    out = []
    for name, first, last in refs:
        lines = originals.get(name)
        for no in range(int(first), int(last or first) + 1):
            ref = f'{name}:{no}'
            if lines is None:
                out.append({'ref': ref, 'problem': '그 실행에서 도구가 돌려준 원문에 이 파일이 없습니다 — 에이전트가 읽지 않은 기록을 댔습니다.'})
            elif no not in lines:
                out.append({'ref': ref, 'problem': '그 파일에 이 줄이 없습니다.'})
            else:
                out.append({'ref': ref, 'line': lines[no] if lines[no].strip() else '(빈 줄)'})
    return out


# ───────────── 승인 대기 · 결정 ─────────────
def entries():
    folder = A.ROOT / PENDING
    found = []
    for p in sorted(folder.glob('*.json'), key=lambda x: int(x.stem) if x.stem.isdigit() else 0) if folder.is_dir() else []:
        try:
            found.append(json.loads(p.read_text(encoding='utf-8')))
        except ValueError:
            raise A.Stop(f'{PENDING}/{p.name}을 읽지 못했습니다(JSON이 깨짐) — 손으로 고친 파일이면 되돌립니다.')
    return found


def next_number():
    return 1 + max([e['number'] for e in entries()] or [0])


def load_entry(number):
    p = A.ROOT / PENDING / f'{str(number).strip()}.json'
    if not str(number).strip().isdigit() or not p.is_file():
        waiting = [str(e['number']) for e in entries() if e['status'] in WAITING]
        raise A.Stop(f'승인 대기 {number}번이 없습니다. 지금 결정할 수 있는 번호: {", ".join(waiting) or "없음"}(python run.py pending).')
    return json.loads(p.read_text(encoding='utf-8'))


def execute(entry, values):
    """결정 뒤 실행 — 에이전트 설정의 그 서버에 이어 승인된 값으로 도구를 부른다(모델은 부르지 않는다) → (돌려준 값, 실행 실패면 그 까닭)."""
    from app.utils import mcp_client as M
    tool, servers = entry['tool'], entry.get('servers') or {}
    if not servers:
        raise A.Stop(f'{entry["number"]}번의 {tool}{A.josa(tool, "을를")} 부를 서버 설정이 승인 대기에 없습니다.')
    ordered = sorted(servers, key=lambda n: not (entry.get('origin', '').startswith(M.label(n, None)) or f'({n})' in entry.get('origin', '')))
    reasons = []
    for name in ordered:
        server = M.Server(name, servers[name])
        try:
            server.connect()
            if tool not in [t['name'] for t in M.kept_tools(name, server)]:
                reasons.append(f'{name} 서버에 {tool}{A.josa(tool, "이가")} 없거나 허용 목록 밖')
                continue
            try:
                value = server.call(tool, values)
            except M.McpError as exc:
                return None, f'서버가 오류로 답했습니다 — {exc}'
            if isinstance(value, dict) and 'error' in value:
                return value, str(value['error'])
            return value, None
        except M.McpError as exc:
            reasons.append(f'{name} 서버에 닿지 못함 — {exc}')
        finally:
            server.close()
    raise A.Stop(f'{entry["number"]}번을 실행하지 못해 결정을 남기지 않았습니다 — ' + ' / '.join(reasons) + '. 서버가 켜져 있는지 보고 같은 명령을 다시 칩니다.')


def decide(number, kind, role, by, reason, changes=None, run=None, quiet=False, sign=None):
    """승인 대기 하나를 결정한다 — kind는 approve · edit · reject. 승인 · 고쳐서 승인이면 그 값으로 실행하고, 결정과 실행 결과를 남긴다."""
    entry = load_entry(number)
    if entry['status'] in DECIDED:
        last = entry['decisions'][-1]
        raise A.Stop(f'{entry["number"]}번은 이미 「{entry["status"]}」{euro(entry["status"])} 끝났습니다({last["at"][:16].replace("T", " ")}, {last["role"]}) — 다시 결정하지 않습니다.')
    need = entry.get('approver')
    if need and role != need:
        raise A.Stop(f'{entry["number"]}번은 {need} 자리에서 정합니다(지금 자리: {role or "없음"}) — python run.py {kind} {entry["number"]} … --as {need}')
    values, changed = dict(entry['arguments']), []
    if kind == 'edit':
        props = entry['parameters'].get('properties', {})
        unknown = [k for k in changes if k not in props]
        if unknown:
            raise A.Stop(f'{", ".join(unknown)}{A.josa(unknown[-1], "은는")} {entry["tool"]}의 칸이 아닙니다. 칸: {", ".join(props)}.')
        for k, v in changes.items():
            changed.append({'칸': k, '고치기 전': values.get(k), '고친 뒤': v})
            values[k] = v
        problem = A.argument_problem(values, entry['parameters'])
        if problem:
            raise A.Stop(f'고친 값이 {entry["tool"]}의 꼴에 맞지 않아 실행하지 않았습니다 — {problem}.')
    result, failed = None, None
    if kind != 'reject':
        if sign:                                     # 누가 걸었나 — 결정한 사람(배관이 넣는다, 모델이 지어 넣지 않는다)
            values[sign] = f'{by}({role})' if by and role else (by or role)
        result, failed = run(entry, values) if run else execute(entry, values)
    label = {'approve': '승인', 'edit': '고쳐서 승인', 'reject': '반려'}[kind]
    decision = {'decision': label, 'at': now(), 'by': by, 'role': role, 'reason': reason, 'changes': changed,
                'executed': kind != 'reject', 'values': values if kind != 'reject' else None, 'result': result, 'failed': failed}
    entry['decisions'].append(decision)
    entry['status'] = '실행 실패' if failed else label
    A.write_json(A.ROOT / PENDING / f'{entry["number"]}.json', entry)
    append_log(entry, decision)
    write_page()
    if quiet:
        return result
    who = f'{by}({role})' if by else (role or '이름 없음')
    if kind == 'reject':
        A.say(f'{entry["number"]}번을 반려했습니다 — {entry["tool"]}{A.josa(entry["tool"], "은는")} 부르지 않았습니다. 사유: {reason} · 결정: {who}')
    elif failed:
        A.say(f'{entry["number"]}번을 {label}했지만 {entry["tool"]} 실행이 실패했습니다 — {failed}\n'
              f'  초안은 아직 정할 수 있습니다: python run.py edit {entry["number"]} 이름=값 · reject {entry["number"]} --reason "…"')
    else:
        A.say(f'{entry["number"]}번을 {label}했습니다 — 배관이 {entry["tool"]}{A.josa(entry["tool"], "을를")} 승인된 값으로 불렀습니다(LLM은 부르지 않음). 결정: {who}')
        A.say('  돌려준 것: ' + short(result, 300))
    A.say(f'결정 기록: {LOG} · 화면: {PAGE}')
    return result


def append_log(entry, d):
    p = A.ROOT / LOG
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.is_file()
    with p.open('a', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        if new:
            w.writerow(LOG_COLUMNS)
        w.writerow([entry['number'], d['at'], d['by'], d['role'], d['decision'] + (' · 실행 실패' if d['failed'] else ''), entry['tool'],
                    A.hide(draft_text(entry['arguments'])), ' · '.join(f'{c["칸"]}: {short(c["고치기 전"], 40) if not blank(c["고치기 전"]) else "(빈 칸)"} → {short(c["고친 뒤"], 40) if not blank(c["고친 뒤"]) else "(빈 칸)"}'
                                                                    for c in d['changes']),
                    d['reason'], '' if not d['executed'] else A.hide(short(d['failed'] or d['result'], 200))])


def read_log():
    p = A.ROOT / LOG
    if not p.is_file():
        return []
    with p.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


# ───────────── 터미널 ─────────────
def ask_line(prompt):
    """터미널에서 한 줄 받는다 — 입력 끝(Ctrl+Z · Ctrl+D) · Ctrl+C · 입력 없음(사람이 없는 실행)이면 빈 글."""
    if not sys.stdin.isatty() and (sys.stdin.encoding or '').lower().replace('-', '') != 'utf8':
        sys.stdin.reconfigure(encoding='utf-8', errors='replace')      # 파이프로 받는 줄(시험 · 다른 프로그램)은 UTF-8 — 터미널 입력은 그대로
    try:
        return input(A.hide(prompt))
    except (EOFError, KeyboardInterrupt):
        A.say('')
        return ''


def view_lines(v):
    """함께 보일 것 하나 → 터미널 줄들."""
    if v.get('problem'):
        return [f'(못 만듦) {v["problem"]}']
    value = v['value']
    if v['kind'] == 'file_lines':
        return [f'{x["ref"]} 「{short(x["line"], 100)}」' if 'line' in x else f'{x["ref"]} — {x["problem"]}' for x in value]
    rows = table_rows(value)
    if rows is not None:
        return [' · '.join(short(x, 30) for x in r.values() if not blank(x)) for r in rows] or ['없음(빈 목록)']
    return [short(value, 200)]


def table_rows(value):
    """도구가 돌려준 값에서 표로 보일 줄 목록(dict의 목록) — 값이 그런 목록이거나, 그런 목록을 하나 품은 dict이면. 아니면 None."""
    if isinstance(value, list) and all(isinstance(x, dict) for x in value):
        return value
    if isinstance(value, dict):
        lists = [v for v in value.values() if isinstance(v, list) and all(isinstance(x, dict) for x in v)]
        if len(lists) == 1:
            return lists[0]
    return None


def show_pending():
    found = entries()
    waiting = [e for e in found if e['status'] in WAITING]
    write_page()
    if not waiting:
        A.say(f'승인 대기가 없습니다(결정을 마친 것 {len(found)}건 — {LOG} · {PAGE}).')
        return
    A.say(f'승인 대기 {len(waiting)}건 — 화면: {PAGE}')
    for e in waiting:
        A.say('')
        A.say(f'■ {e["number"]}번 · {e["tool"]}({e["origin"].replace(" · 사람 승인 뒤에만", "")}) · {e["status"]}'
              + (f' · 승인할 사람: {e["approver"]}' if e.get('approver') else ''))
        A.say('  초안: ' + draft_text(e['arguments']))
        for v in e.get('view', []):
            lines = view_lines(v)
            A.say(f'  {v["name"]}: ' + lines[0])
            for line in lines[1:]:
                A.say('      ' + line)
        chain = e.get('chain') or {}
        for f in chain.get('remaining', []):
            A.say(f'  남은 짚은 자리({f.get("by", "")}): ' + short(finding_text(f), 200))
        for c in chain.get('changes', []):
            A.say(f'  고친 곳: {c["칸"]} {short(c["고치기 전"], 40) if not blank(c["고치기 전"]) else "(빈 칸)"} → {short(c["고친 뒤"], 40) if not blank(c["고친 뒤"]) else "(빈 칸)"}')
        if e.get('same_waiting'):
            A.say(f'  같은 일로 보이는 초안이 이미 대기 중: {", ".join(f"{n}번" for n in e["same_waiting"])} — 둘 다 승인하면 같은 요청이 두 번 걸린다')
        if e.get('decisions'):
            last = e['decisions'][-1]
            A.say(f'  앞 결정: {last["decision"]} — 실행 실패: {last["failed"]}')
        ctx = e.get('context') or {}
        if ctx.get('task'):
            A.say(f'  맡긴 일: {short(ctx["task"], 90)}' + (f' (실행 기록 output/trace/{ctx["run"]}.json 걸음 {ctx["step"]})' if ctx.get('run') else ''))
        role = f' --as {e["approver"]}' if e.get('approver') else ''
        A.say(f'  → python run.py approve {e["number"]} --by <이름>{role} · edit {e["number"]} 칸=값 --by <이름>{role} · reject {e["number"]} --reason "…" --by <이름>{role}')


# ───────────── 화면(output/approvals.html) ─────────────
def e_(x):
    return html.escape(A.hide(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)))


def value_html(value):
    rows = table_rows(value)
    if rows is not None:
        if not rows:
            return '<p class="note">없음(빈 목록)</p>'
        cols = [k for k in dict.fromkeys(k for r in rows for k in r) if any(not blank(r.get(k)) for r in rows)]      # 모든 줄이 빈 칸인 열은 뺀다
        other = {k: v for k, v in value.items() if not isinstance(v, list)} if isinstance(value, dict) else {}
        return ((f'<p class="meta">{" · ".join(f"{e_(k)} {e_(v)}" for k, v in other.items())}</p>' if other else '')
                + '<div class="grid"><table class="md"><thead><tr>' + ''.join(f'<th>{e_(c)}</th>' for c in cols) + '</tr></thead><tbody>'
                + ''.join('<tr>' + ''.join(f'<td>{e_(r.get(c, ""))}</td>' for c in cols) + '</tr>' for r in rows) + '</tbody></table></div>')
    if isinstance(value, dict):
        return '<ul class="vals">' + ''.join(f'<li><b>{e_(k)}</b> {e_(v)}</li>' for k, v in value.items()) + '</ul>'
    return f'<p class="text">{e_(value)}</p>'


def view_html(v):
    head = f'<p class="label">{e_(v["name"])}</p>'
    if v.get('problem'):
        return head + f'<p class="problem">{e_(v["problem"])}</p>'
    value = v['value']
    if v['kind'] == 'file_lines':
        return head + ''.join(f'<p class="src"><span class="ref">{e_(x["ref"])}</span> {e_(x["line"])}</p>' if 'line' in x
                              else f'<p class="problem">{e_(x["ref"])} — {e_(x["problem"])}</p>' for x in value)
    return head + f'<p class="meta">{e_(v["tool"])}({e_(", ".join(f"{k}={x}" for k, x in v["arguments"].items()))})가 돌려준 것</p>' + value_html(value)


def draft_html(e):
    props = e['parameters'].get('properties', {})
    need = e['parameters'].get('required', [])
    rows = ''
    for k in list(props) + [k for k in e['arguments'] if k not in props]:
        v = e['arguments'].get(k)
        empty = blank(v)
        if empty and k not in need and k not in e['arguments']:
            continue
        rows += (f'<tr><td class="slot">{e_(k)}</td><td class="{"miss" if empty and k in need else ""}">{"(빈 칸)" if empty else e_(v)}</td>'
                 f'<td class="note">{e_((props.get(k) or {}).get("description", ""))}</td></tr>')
    return f'<div class="grid"><table><thead><tr><th>칸</th><th>초안의 값</th><th>칸의 뜻</th></tr></thead><tbody>{rows}</tbody></table></div>'


def chain_html(chain):
    if not chain:
        return ''
    out = f'<p class="label">잇기 — {e_(chain.get("stopped", ""))}</p>'
    remaining = chain.get('remaining', [])
    if remaining:
        out += '<p class="label">남은 짚은 자리</p>' + ''.join(
            f'<p class="problem">{e_(f.get("by", ""))} — {e_(finding_text(f))}</p>' for f in remaining)
    else:
        out += '<p class="note">남은 짚은 자리 없음</p>'
    changes = chain.get('changes', [])
    if changes:
        out += '<p class="label">고친 곳</p><ul class="vals">' + ''.join(
            f'<li><b>{e_(c["칸"])}</b> {"(빈 칸)" if blank(c["고치기 전"]) else e_(c["고치기 전"])} → {"(빈 칸)" if blank(c["고친 뒤"]) else e_(c["고친 뒤"])}'
            + (f' <span class="note">({e_(c.get("round", ""))}번째 고침)</span>' if c.get('round') else '') + '</li>' for c in changes) + '</ul>'
    if chain.get('record'):
        out += f'<p class="note">잇기 기록 {e_(chain["record"])}</p>'
    return out


def entry_html(e):
    tone = {'대기': 'info', '실행 실패': 'bad', '승인': 'ok', '고쳐서 승인': 'ok', '반려': 'warn'}[e['status']]
    ctx = e.get('context') or {}
    head = (f'<h3>{e["number"]}번 — {e_(e["tool"])} <span class="tag info">{e_(e["origin"])}</span> <span class="tag {tone}">{e_(e["status"])}</span>'
            + (f' <span class="tag warn">승인할 사람: {e_(e["approver"])}</span>' if e.get('approver') else '') + '</h3>')
    meta = (f'<p class="meta">맡긴 일: {e_(short(ctx.get("task", ""), 160))}'
            + (f' · 실행 기록 output/trace/{e_(ctx["run"])}.json 걸음 {e_(ctx.get("step"))}' if ctx.get('run') else '')
            + f' · 올라온 때 {e_(e["received_at"][:16].replace("T", " "))}</p>')
    body = draft_html(e) + ''.join(view_html(v) for v in e.get('view', [])) + chain_html(e.get('chain'))
    if e.get('same_waiting'):
        body += f'<p class="problem">같은 일로 보이는 초안이 이미 대기 중이에요 — {", ".join(f"{n}번" for n in e["same_waiting"])}. 둘 다 승인하면 같은 요청이 두 번 걸려요</p>'
    for d in e.get('decisions', []):
        who = f'{d["by"]}({d["role"]})' if d['by'] else d['role']
        text = (f'{d["decision"]} — {who} · {d["at"][:16].replace("T", " ")}' + (f' · 사유: {d["reason"]}' if d['reason'] else '')
                + (' · 고친 칸: ' + ' · '.join(f'{c["칸"]} {"(빈 칸)" if blank(c["고치기 전"]) else short(c["고치기 전"], 40)} → {"(빈 칸)" if blank(c["고친 뒤"]) else short(c["고친 뒤"], 40)}' for c in d['changes'])
                   if d['changes'] else ''))
        body += f'<p class="{"problem" if d["failed"] else "decision"}">{e_(text)}</p>'
        if d['executed']:
            body += (f'<p class="meta">실행 실패: {e_(d["failed"])}</p>' if d['failed'] else f'<p class="meta">시스템이 실행한 결과</p>{value_html(d["result"])}')
    if e['status'] in WAITING:
        role = f' --as {e["approver"]}' if e.get('approver') else ''
        body += (f'<p class="cmd">python run.py approve {e["number"]} --by 이름{e_(role)}<br>python run.py edit {e["number"]} 칸=값 --by 이름{e_(role)}<br>'
                 f'python run.py reject {e["number"]} --reason "사유" --by 이름{e_(role)}</p>')
    return f'<div class="card">{head}{meta}{body}</div>'


CSS_MORE = '''
.text{white-space:pre-wrap;overflow-wrap:anywhere}
.label{font-size:15px;font-weight:700;color:var(--ink2);margin:16px 0 4px}
.meta{color:var(--ink2);font-size:14.5px;margin:2px 0 10px}
.note{color:var(--muted);font-size:14.5px}
.problem{background:var(--bad-soft);color:var(--bad);border-radius:var(--radius-s);padding:8px 12px;margin:6px 0;font-weight:600;font-size:14.5px}
.decision{background:var(--ok-soft);color:var(--ok);border-radius:var(--radius-s);padding:8px 12px;margin:10px 0 4px;font-weight:650;font-size:15px}
.src{background:#f8f9fb;border:1px solid var(--line);border-radius:var(--radius-s);padding:8px 12px;margin:4px 0;font-size:15px}
.src .ref{font:13.5px/1.5 var(--mono);color:var(--ink2);margin-right:8px;white-space:nowrap}
.cmd{font:14px/1.7 var(--mono);color:var(--ink2);background:#f1f3f6;border-radius:var(--radius-s);padding:8px 12px;margin:14px 0 0}
td.slot{font-weight:650;white-space:nowrap;width:1%} td.miss{background:var(--warn-soft);color:var(--warn);font-weight:650}
ul.vals{margin:0;padding-left:20px;font-size:15px;line-height:1.6}
.grid{overflow:auto} table.md{font-size:14.5px}
'''


def write_page():
    from app.ui.theme import CSS, HEAD, TONE
    found = entries()
    waiting = [e for e in found if e['status'] in WAITING]
    done = [e for e in found if e['status'] in DECIDED]
    log = read_log()
    tone = 'info' if waiting else 'ok'
    ink, bg = TONE[tone]
    lead = (f'<div class="lead" style="color:{ink};background:{bg}">승인 대기 {len(waiting)}건 · 결정을 마친 초안 {len(done)}건'
            '<p>에이전트가 초안을 만들어 멈춘 자리예요. 승인하거나 고쳐서 승인한 것만 시스템이 실행하고, 결정 뒤에는 LLM을 다시 부르지 않아요.</p></div>')
    table = ''
    if log:
        cols = LOG_COLUMNS
        table = ('<div class="grid"><table class="md"><thead><tr>' + ''.join(f'<th>{e_(c)}</th>' for c in cols) + '</tr></thead><tbody>'
                 + ''.join('<tr>' + ''.join(f'<td>{e_(r.get(c, "")[:16].replace("T", " ") if c == "때" else r.get(c, ""))}</td>' for c in cols) + '</tr>' for r in log)
                 + '</tbody></table></div>')
    page = ('<!doctype html><html lang="ko"><head><meta charset="utf-8">' + HEAD + f'<title>승인 대기와 결정 기록</title><style>{CSS}{CSS_MORE}</style></head>'
            f'<body><main><h1>승인 대기와 결정 기록</h1><p class="sub">{e_(datetime.now().astimezone().strftime("%Y-%m-%d %H:%M"))} · {PENDING}/ · {LOG}</p>{lead}'
            + '<h2>승인 대기</h2>' + (''.join(entry_html(e) for e in waiting) or '<p class="note">지금 정할 초안이 없어요.</p>')
            + '<h2>결정 기록</h2>' + (table or '<p class="note">아직 결정한 것이 없어요.</p>')
            + ('<h2>결정을 마친 초안</h2>' + ''.join(entry_html(e) for e in reversed(done)) if done else '')
            + '</main></body></html>')
    p = A.ROOT / PAGE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(page, encoding='utf-8', newline='\n')
