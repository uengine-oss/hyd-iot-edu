"""에이전트 배관 — 도구 파일과 지시 파일만 바꾸면 어떤 일에도 그대로 도는 작은 에이전트 실행기. 제공 파일 — 고치지 않는다.

현업에서 SDK가 맡는 몫(수업 모델 부르기 · 목록에 있는 도구만 실행하기 · 결과를 돌려 다시 부르기 · 최대 반복과 끝에서 멈추기 ·
실행 기록 · 결과 화면)을 이 파일 하나가 한다. 다음에 무엇을 할지는 모델이 정하고, 루프는 이 파일(실행하는 부분)이 돌린다 — run_agent().
파이썬 3.13 이상 표준 라이브러리만 쓴다. 생성기가 랩의 app/utils/lab_agent.py로 복사하고, 루트 run.py가 main()을 부른다:
    from app.utils import lab_agent
    sys.exit(lab_agent.main(more={'load': ('그래프를 랩 DB에 올린다', load)}))   # more = 그 랩에만 있는 명령

명령
    python run.py tools                         모델에게 보내는 도구 목록을 그대로 띄운다(output/tools.json에도 쓴다, 모델은 부르지 않는다)
    python run.py agent 1                       경보 1을 에이전트에게 맡긴다(번호 여럿은 빈칸으로 잇는다: agent 1 3)
    python run.py agent all                     data/alarms.csv의 경보를 모두 차례로 맡긴다
    python run.py agent 1 --without <도구 이름>  그 도구를 목록에서 뺀 채 돌린다(여럿이면 --without을 거듭 쓴다).
                                                결과 화면에는 같은 경보를 도구를 다 붙여 돌린 마지막 실행이 옆에 나란히 선다
    python run.py agent --asset <설비> --at <시각>
                                                기록에 없는 때를 골라 그 설비 · 그 시각을 경보로 삼아 돌린다(시각은 2026-10-21T03:00:00 꼴)
    --no-open                                   결과 화면을 브라우저로 열지 않는다

읽는 파일(랩 폴더 기준 — 다른 자리에서 쓰려면 configure())
    .env                        OPENAI_BASE_URL · LLM_API_KEY · LLM_MODEL. 키는 화면 · 터미널 · 실행 기록 어디에도 남기지 않는다.
    data/alarms.csv             한 줄 = 에이전트에게 맡길 경보 한 건. 첫 줄은 열 이름이고 alarm_id(번호) 열이 있어야 한다. 한 줄의 모든 칸이
                                「- 열 이름: 값」으로 사용자 메시지에 들어간다. --asset/--at 실행은 alarm_id · asset · time 세 칸만 채워 보낸다.
    app/features/tools.py       도구 = 이 파일에서 정의한 공개 함수(이름이 _로 시작하지 않고, 다른 파일에서 가져온 것이 아닌 함수).
                                함수 이름 = 도구 이름(영문 · 숫자 · _, 64자까지), docstring에서 Args: 같은 칸 제목 앞의 글 전체 = 도구 설명, 인자 = 넣을 값.
                                넣을 값의 꼴은 타입 힌트(str · int · float · bool · list[...] · dict · Literal[...] · 「꼴 | None」)에서,
                                뜻은 docstring의 「Args:」 또는 「인자:」 칸(Google 꼴 — 한 줄에 「인자 이름: 뜻」, 이어지는 줄은 더 들여 쓴다)에서 읽는다.
                                기본값이 있는 인자는 넣지 않아도 되는 값이다. 읽을 수 없는 함수가 하나라도 있으면 그 함수만 빼고 돌리지 않고,
                                파일:줄과 까닭을 모두 적고 멈춘다.
                                    def find_rows(query: str, limit: int = 50) -> dict:
                                        \"\"\"표에서 query에 맞는 줄을 찾아 돌려준다.

                                        Args:
                                            query: 찾을 글.
                                            limit: 돌려줄 줄 수의 한도.
                                        \"\"\"
                                돌려주는 값은 글이나 JSON으로 바꿀 수 있는 값(dict · list · 숫자 …)이고, 그대로 모델에게 결과로 간다(자르지 않는다).
    app/features/instructions.md
                                지시 — 걸음마다 시스템 메시지로 보낸다(<!-- --> 주석은 빼고 보낸다).
    app/features/agent.json     설정 — {"max_turns": 10}. max_turns(최대 반복 수) = 한 경보에서 모델을 부르는 최대 횟수.
                                한 걸음 = 모델 한 번 + 그 답에서 요청한 도구 실행. _로 시작하는 칸은 사람이 읽는 메모로 본다.
    app/features/expected.csv   (있으면) 기대 답 — 첫 열이 경보 번호이고, 나머지 열을 결과 화면에서 결론 옆에 나란히 보인다. # 줄은 건너뛴다.
    app/features/result.py      (있으면) 결과 칸을 채우는 학생 코드 — make_result(answer, tool_runs)가 {칸 이름: 값}을 돌려준다.
                                answer = 모델의 마지막 답 글, tool_runs = [{"step", "tool", "arguments", "status", "result", "seconds"}]
                                (실행한 도구 호출과 돌려준 결과 그대로 — 근거 칸을 도구 결과에서 옮겨 넣을 때 쓴다).
    app/features/result_fields.json
                                (있으면) 결과 칸 — {"칸 이름": "그 칸에 적는 것 한 줄"}. 있으면 결과가 그 칸을 다 채웠는지 보고, 칸이 없거나 비었거나
                                없는 칸이 있으면 알린다. result.py가 없으면 모델의 마지막 답을 JSON 객체로 읽어 칸으로 본다.

쓰는 파일
    output/trace/<실행 이름>.json  경보마다 실행 기록 하나(실행 이름: alarm-1 · alarm-1--without-<도구> · at-<설비>-<시각>, 같은 이름은 덮어쓴다).
                                request = 모델 이름 · 최대 반복 · 뺀 도구 · 모든 걸음에 같이 보낸 도구 목록 전체.
                                steps[] = 걸음마다 sent(그 걸음에 보낸 메시지 수와, 앞 걸음 뒤에 새로 더해 보낸 메시지를 보낸 꼴 그대로) ·
                                received(모델이 쓴 글 · 요청한 도구와 넣은 값) · tool_runs(도구 · 넣은 값 · 돌려준 결과 · 상태 · 걸린 초) ·
                                tokens(입력 · 출력) · model_seconds. 그리고 final_answer · stopped(멈춘 까닭) · totals(모델 · 도구 호출 수, 토큰 합, 초).
    output/result.html          결과 화면 — 경보마다 결론과 기대 답 나란히, 경보마다 걸음 줄 나란히, 실행 기록 · 지시 · 도구 목록(접음).

멈추는 때(조용히 넘기지 않는다)
    - 도구 · 지시 · 설정 · 경보 · 기대 답 파일을 읽을 수 없으면 그 파일:줄과 까닭으로 멈춘다.
    - 모델이 목록에 없는 도구를 요청하면 실행하지 않고 그 사실을 결과로 돌려준다. 넣은 값의 꼴이 틀리거나 도구가 예외를 내면 프로그램을 멈추지 않고
      그 오류를 결과로 돌려준다. 셋 다 실행 기록에 상태(blocked · bad_arguments · error)로 남고 터미널 줄에도 보인다.
    - 중계 오류는 키 없음 · 키가 틀림 · 키 예산 소진 · 허용되지 않은 모델 이름 · 주소 틀림 · 붐빔 · 콜드스타트 · 인증서 · 연결 실패로 가른다.
      연결 실패(닿지 못함 · 연결이 끊김)만 한 번 다시 보내고, 그 밖에는 바로 멈춘다. 멈춘 경보의 실행 기록에는 거기까지의 걸음과 멈춘 까닭이 남는다.
"""
from datetime import datetime
from pathlib import Path
import argparse
import ast
import csv
import html
import http.client
import importlib
import inspect
import io
import json
import os
import re
import ssl
import sys
import time
import traceback
import types
import typing
import urllib.error
import urllib.request
import webbrowser

# ───────────── 자리와 값 ─────────────
ROOT = Path(__file__).resolve().parents[2]          # app/utils/lab_agent.py → 랩 폴더
FILES = {'alarms': 'data/alarms.csv', 'tools': 'app/features/tools.py', 'instructions': 'app/features/instructions.md',
         'settings': 'app/features/agent.json', 'expected': 'app/features/expected.csv', 'result_code': 'app/features/result.py',
         'result_fields': 'app/features/result_fields.json'}
COLUMNS = {'id': 'alarm_id', 'asset': 'asset', 'time': 'time'}
ALARM_LEAD = '경보 한 건입니다.'
ENV_NAMES = ('OPENAI_BASE_URL', 'LLM_API_KEY', 'LLM_MODEL')
MAX_TOKENS = 4000            # 모델 한 번의 답 길이 상한
TIMEOUT_S = 180              # 모델 한 번을 기다리는 시간 상한
RETRY_WAIT_S = 2             # 연결 실패 뒤 다시 보내기 전에 기다리는 초
MAX_TURNS_LIMIT = 50         # agent.json의 max_turns가 넘을 수 없는 수 — 키 예산을 지킨다
NAME_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}')
SECTION_ARGS = ('Args:', '인자:')
SECTION_HEADS = SECTION_ARGS + ('Returns:', 'Raises:', 'Yields:', 'Examples:', 'Example:', 'Note:', '돌려줌:', '예:')   # 설명은 이 칸 제목 앞까지
STATUS_TAG = {'blocked': '실행 안 함 — 목록에 없음', 'bad_arguments': '넣은 값 오류', 'error': '도구 오류'}
_KEY = ''                    # 지금 쓰는 키 — 내보내는 모든 글에서 가린다(hide)


def configure(root, files=None, columns=None, lead=None):
    """다른 자리에서 쓸 때만 부른다: 랩 폴더 · 파일 자리 · 경보 열 이름 · 경보 메시지 첫 줄을 바꾼다."""
    global ROOT, ALARM_LEAD
    ROOT = Path(root).resolve()
    FILES.update(files or {})
    COLUMNS.update(columns or {})
    if lead is not None:
        ALARM_LEAD = lead


class Stop(Exception):
    """무엇이 일어났는지 알리고 멈춘다(조용히 다른 길로 가지 않는다). trace = 멈춘 경보의 거기까지의 실행 기록."""
    def __init__(self, message, code=1):
        super().__init__(message)
        self.message, self.code, self.trace = hide(message), code, None


def path(key):
    return ROOT / FILES[key]


def rel(p):
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(p).name


def hide(text):
    """키와 키 꼴(sk-…)의 글을 가리고, 학생 PC의 절대 경로를 폴더 기준으로 줄인다. 화면 · 터미널 · 기록으로 나가는 글은 모두 이것을 지난다."""
    text = str(text)
    if _KEY:
        text = text.replace(_KEY, '(키 가림)')
    text = re.sub(r'sk-[A-Za-z0-9_\-.]{4,}', 'sk-(키 가림)', text)
    plain = str(ROOT)
    for root, sep in ((plain.replace('\\', '\\\\'), '\\\\'), (plain, os.sep), (ROOT.as_posix(), '/')):   # JSON 안(역슬래시 두 번) · 그대로 · / 꼴
        text = text.replace(root + sep, '').replace(root, '.')
    return text


def say(text=''):
    print(hide(text), flush=True)


# ───────────── .env ─────────────
def settings_env():
    """.env의 세 값. 같은 이름이 두 번 있으면(뒤의 빈 값이 이겨 키가 없는 것처럼 된다) 줄을 짚고 멈춘다."""
    found, seen = {n: '' for n in ENV_NAMES}, {}
    env = ROOT / '.env'
    if env.is_file():
        for no, line in enumerate(env.read_text(encoding='utf-8-sig').splitlines(), 1):
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = (x.strip() for x in line.split('=', 1))
                seen.setdefault(key, []).append(no)
                if key in found:
                    found[key] = value.strip('"\'')
    twice = [f'{" · ".join(map(str, lines))}줄에 {name}' for name, lines in seen.items() if len(lines) > 1 and name in found]
    if twice:
        raise Stop('.env ' + ', '.join(twice) + '가 두 번 있습니다 — 하나만 남기고 저장합니다.')
    return found


# ───────────── 도구 목록 만들기(학생 함수 → 모델이 받는 도구 설명) ─────────────
class ToolFileError(Exception):
    def __init__(self, line, name, why):
        super().__init__(f'{FILES["tools"]}:{line} — {name}: {why}')


def _docstring(fn):
    """(docstring 줄 목록, 그 첫 줄의 파일 줄 번호) — 없으면 (None, def 줄). 줄 번호는 ast로 잡는다(inspect.getdoc은 앞 빈 줄을 지워 줄이 밀린다)."""
    source, start = inspect.getsourcelines(fn)
    lead = len(source[0]) - len(source[0].lstrip())
    node = ast.parse(''.join(x[lead:] if x[:lead].isspace() else x for x in source)).body[0]
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) is False or not node.body:
        return None, start
    first = node.body[0]
    if not (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str)):
        return None, fn.__code__.co_firstlineno
    raw = first.value.value.expandtabs().split('\n')
    indent = min((len(x) - len(x.lstrip()) for x in raw[1:] if x.strip()), default=0)
    return [raw[0].strip()] + [x[indent:].rstrip() for x in raw[1:]], start + first.lineno - 1


def _read_doc(fn):
    """docstring → (설명, {인자: 뜻}, 설명 첫 줄 번호). 설명은 Args: 같은 칸 제목 앞의 글 전체(문단은 빈 줄로 가른 채), 인자의 뜻은 Args: / 인자: 칸에서 읽는다."""
    name = fn.__name__
    lines, line0 = _docstring(fn)
    if not lines or not any(x.strip() for x in lines):
        raise ToolFileError(fn.__code__.co_firstlineno, name, '함수 바로 아래에 설명 글(docstring)이 없습니다 — Args: 앞의 그 글이 모델이 읽는 도구 설명입니다')
    while not lines[0].strip():
        lines, line0 = lines[1:], line0 + 1
    paragraphs = [[]]
    for x in lines:
        if not x[:1].isspace() and x.strip() in SECTION_HEADS:
            break
        if x.strip():
            paragraphs[-1].append(x.strip())
        elif paragraphs[-1]:
            paragraphs.append([])
    first = [' '.join(par) for par in paragraphs if par]
    if not first:
        raise ToolFileError(line0, name, '설명 글이 Args: 칸으로 바로 시작합니다 — 맨 앞 문단에 도구가 무엇을 하는지 한두 문장을 씁니다')
    args, section, entry_indent, current = {}, None, None, None
    for i, x in enumerate(lines):
        if not x.strip():
            continue
        if not x[0].isspace():                       # 들여 쓰지 않은 줄 — 칸 제목(…:)이거나 본문
            section = 'args' if x.strip() in SECTION_ARGS else None
            entry_indent = current = None
            continue
        if section != 'args':
            continue
        indent = len(x) - len(x.lstrip())
        entry_indent = indent if entry_indent is None else entry_indent
        if indent == entry_indent:
            m = re.fullmatch(r'\s*([^\s(:]+)\s*(\([^)]*\))?\s*:\s*(.*)', x)
            if not m:
                raise ToolFileError(line0 + i, name, f'Args: 칸의 줄을 읽지 못했습니다: 「{x.strip()}」 — 「인자 이름: 뜻」 꼴로 씁니다')
            current = m.group(1)
            if current in args:
                raise ToolFileError(line0 + i, name, f'Args: 칸에 {current}가 두 번 있습니다')
            args[current] = m.group(3).strip()
        elif indent > entry_indent and current:
            args[current] = (args[current] + ' ' + x.strip()).strip()
        else:
            raise ToolFileError(line0 + i, name, f'Args: 칸의 들여쓰기가 맞지 않습니다: 「{x.strip()}」')
    return '\n\n'.join(first), args, line0


def _schema(hint, fn, arg):
    """타입 힌트 하나 → (JSON 스키마 조각, None을 받는지)."""
    line, name = fn.__code__.co_firstlineno, fn.__name__
    origin, params = typing.get_origin(hint), typing.get_args(hint)
    if origin in (typing.Union, types.UnionType):
        rest = [p for p in params if p is not type(None)]
        if len(rest) != 1 or len(params) == len(rest):
            raise ToolFileError(line, name, f'인자 {arg}의 꼴이 둘 이상입니다 — 한 꼴(또는 「꼴 | None」)로 씁니다')
        return _schema(rest[0], fn, arg)[0], True
    simple = {str: 'string', bool: 'boolean', int: 'integer', float: 'number', dict: 'object'}
    if hint in simple:
        return {'type': simple[hint]}, False
    if origin is dict:
        return {'type': 'object'}, False
    if hint is list:
        return {'type': 'array'}, False
    if origin is list:
        return {'type': 'array', 'items': _schema(params[0], fn, arg)[0]}, False
    if origin is typing.Literal:
        if not params or not all(type(p) in simple and type(p) is not dict for p in params):
            raise ToolFileError(line, name, f'인자 {arg}의 Literal 값은 글 · 숫자 · 참거짓만 씁니다')
        kinds = {type(p) for p in params}
        return ({'type': simple[kinds.pop()]} if len(kinds) == 1 else {}) | {'enum': list(params)}, False
    raise ToolFileError(line, name, f'인자 {arg}의 꼴 {getattr(hint, "__name__", hint)}은 도구 설명으로 바꿀 수 없습니다 — '
                                    'str · int · float · bool · list[...] · dict · Literal[...] · 「꼴 | None」 가운데 하나로 씁니다')


def describe(fn):
    """학생 함수 하나 → 모델이 받는 도구 설명(OpenAI 도구 꼴)."""
    name, line = fn.__name__, fn.__code__.co_firstlineno
    if not NAME_RE.fullmatch(name):
        raise ToolFileError(line, name, '도구 이름은 영문 · 숫자 · _만, 64자까지 씁니다(모델 서버가 다른 글자를 받지 않는다)')
    description, docs, doc_line = _read_doc(fn)
    try:
        hints = typing.get_type_hints(fn)
    except Exception as exc:
        raise ToolFileError(line, name, f'타입 힌트를 읽지 못했습니다 — {type(exc).__name__}: {exc}')
    properties, required = {}, []
    signature = inspect.signature(fn)
    for arg, p in signature.parameters.items():
        if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            raise ToolFileError(line, name, f'*{arg} · **{arg}처럼 개수가 정해지지 않은 인자는 도구 설명으로 바꿀 수 없습니다')
        if not NAME_RE.fullmatch(arg):
            raise ToolFileError(line, name, f'인자 이름 {arg}는 영문 · 숫자 · _만 씁니다')
        if arg not in hints:
            raise ToolFileError(line, name, f'인자 {arg}에 타입 힌트가 없습니다 — 「{arg}: str」처럼 꼴을 적습니다')
        if not docs.get(arg):
            raise ToolFileError(doc_line, name, f'설명 글의 Args: 칸에 인자 {arg}의 뜻이 없습니다 — 「{arg}: 뜻」 한 줄을 더합니다')
        schema, nullable = _schema(hints[arg], fn, arg)
        schema = schema | {'description': docs[arg]}
        if nullable:                                 # 「꼴 | None」 — JSON 스키마 표준 꼴로 null도 받는다고 적는다
            if 'type' in schema:
                schema['type'] = [schema['type'], 'null']
            if 'enum' in schema:
                schema['enum'] = schema['enum'] + [None]
        if p.default is p.empty:
            required.append(arg)
        else:
            try:
                json.dumps(p.default)
            except TypeError:
                raise ToolFileError(line, name, f'인자 {arg}의 기본값 {p.default!r}는 글 · 숫자 · 목록 같은 값이어야 합니다')
            schema['default'] = p.default
        properties[arg] = schema
    extra = sorted(set(docs) - set(signature.parameters))
    if extra:
        raise ToolFileError(doc_line, name, f'Args: 칸의 {", ".join(extra)}는 함수에 없는 인자입니다')
    return {'type': 'function',
            'function': {'name': name, 'description': description,
                         'parameters': {'type': 'object', 'properties': properties, 'required': required, 'additionalProperties': False}}}


def where(exc, prefer='app/features/'):
    """예외가 난 자리 — 학생 파일(app/features/) 안의 마지막 줄을 먼저 짚는다."""
    frames = traceback.extract_tb(exc.__traceback__)
    mine = [f for f in frames if rel(f.filename).startswith(prefer)]
    f = (mine or frames or [None])[-1]
    return f'{rel(f.filename)}:{f.lineno}' if f else '?'


def _load_module(key):
    """app/features의 학생 파이썬 파일 하나를 새로 읽는다. 파일이 깨졌으면 그 줄로 멈춘다."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    name = FILES[key][:-3].replace('/', '.')
    sys.modules.pop(name, None)
    try:
        return importlib.import_module(name)
    except SyntaxError as exc:
        raise Stop(f'{FILES[key]}:{exc.lineno} — 파이썬 문법이 맞지 않습니다: {exc.msg}')
    except Exception as exc:
        raise Stop(f'{where(exc)} — {FILES[key]}을 읽다가 멈췄습니다: {type(exc).__name__}: {exc}')


def load_tools():
    """(이름 → 함수, 도구 설명 목록 — 파일에 적힌 차례). 이 파일에서 정의한 공개 함수 하나가 도구 하나다."""
    if not path('tools').is_file():
        raise Stop(f'{FILES["tools"]}가 없습니다 — 받은 ZIP의 빈 파일을 지우지 않습니다.')
    module = _load_module('tools')
    functions, problems = {}, []
    for attr, value in vars(module).items():
        if attr.startswith('_') or not inspect.isfunction(value) or value.__module__ != module.__name__:
            continue
        if value.__name__ != attr:
            problems.append(ToolFileError(value.__code__.co_firstlineno, attr, f'다른 이름({value.__name__})의 함수를 가리킵니다 — def {attr}(…)로 정의합니다'))
            continue
        functions[attr] = value
    specs = []
    for fn in sorted(functions.values(), key=lambda f: f.__code__.co_firstlineno):
        try:
            specs.append(describe(fn))
        except ToolFileError as exc:
            problems.append(exc)
    if problems:
        raise Stop('도구 파일에서 도구 설명으로 바꾸지 못한 함수가 있어 멈춥니다(그 함수만 빼고 돌리지 않습니다):\n' + '\n'.join(f'  {p}' for p in problems))
    return {s['function']['name']: functions[s['function']['name']] for s in specs}, specs


# ───────────── 지시 · 설정 · 경보 · 기대 답 ─────────────
def read_text(key):
    if not path(key).is_file():
        raise Stop(f'{FILES[key]}가 없습니다 — 받은 ZIP의 빈 파일을 지우지 않습니다.')
    return path(key).read_text(encoding='utf-8-sig')


def read_json(key):
    try:
        return json.loads(read_text(key))
    except json.JSONDecodeError as exc:
        raise Stop(f'{FILES[key]}:{exc.lineno} — JSON 꼴이 아닙니다: {exc.msg}')


def load_instructions():
    text = re.sub(r'<!--.*?-->', '', read_text('instructions'), flags=re.S).strip()
    if not text:
        raise Stop(f'{FILES["instructions"]}에 지시가 아직 없습니다 — 에이전트가 매번 받을 지시를 먼저 씁니다.')
    return text


def load_settings():
    value = read_json('settings')
    if not isinstance(value, dict):
        raise Stop(f'{FILES["settings"]}는 {{"max_turns": 10}} 같은 JSON 객체여야 합니다.')
    unknown = [k for k in value if k != 'max_turns' and not k.startswith('_')]
    if unknown:
        raise Stop(f'{FILES["settings"]}의 {", ".join(unknown)}는 이 실행기가 읽지 않는 칸입니다 — 읽는 칸은 max_turns 하나입니다(_로 시작하는 칸은 메모).')
    turns = value.get('max_turns')
    if turns is None:
        raise Stop(f'{FILES["settings"]}의 max_turns(최대 반복 수)가 아직 비어 있습니다.')
    if not isinstance(turns, int) or isinstance(turns, bool) or not 1 <= turns <= MAX_TURNS_LIMIT:
        raise Stop(f'{FILES["settings"]}의 max_turns는 1부터 {MAX_TURNS_LIMIT}까지의 정수여야 합니다(지금 {turns!r}).')
    return turns


def read_rows(key):
    """CSV → (열 이름, [(파일 줄, dict)]). # 줄 · 빈 줄은 건너뛰고 칸 앞뒤 공백을 정리한다. 파일이 없으면 (None, [])."""
    if not path(key).is_file():
        return None, []
    kept = [(no, x) for no, x in enumerate(path(key).read_text(encoding='utf-8-sig').splitlines(), 1)
            if x.strip() and not x.lstrip().startswith('#')]
    if not kept:
        return [], []
    reader = csv.DictReader(io.StringIO('\n'.join(x for _, x in kept)))
    rows = []
    for row in reader:
        line = kept[reader.line_num - 1][0]
        if None in row:
            raise Stop(f'{FILES[key]}:{line} — 칸 수가 열 이름보다 많습니다(쉼표가 든 값은 큰따옴표로 감쌉니다).')
        rows.append((line, {k.strip(): (v or '').strip() for k, v in row.items()}))
    return [c.strip() for c in reader.fieldnames or []], rows


def load_alarms():
    columns, rows = read_rows('alarms')
    if columns is None:
        raise Stop(f'{FILES["alarms"]}가 없습니다.')
    if COLUMNS['id'] not in columns:
        raise Stop(f'{FILES["alarms"]}에 경보 번호 열 {COLUMNS["id"]}가 없습니다(있는 열: {", ".join(columns) or "없음"}).')
    seen = {}
    for line, row in rows:
        ident = row[COLUMNS['id']]
        if not ident:
            raise Stop(f'{FILES["alarms"]}:{line} — 경보 번호({COLUMNS["id"]})가 비어 있습니다.')
        if ident in seen:
            raise Stop(f'{FILES["alarms"]}:{seen[ident]} · {line} — 경보 번호 {ident}가 두 번 있습니다.')
        seen[ident] = line
    return columns, [{'id': row[COLUMNS['id']], 'fields': row, 'source': f'{FILES["alarms"]}:{line}'} for line, row in rows]


def load_expected():
    """경보 번호 → (기대 답 칸 dict, 파일:줄). 파일이 없거나 비었으면 빈 dict(기대 답 없이 돈다 — 결과 화면이 그렇다고 알린다)."""
    columns, rows = read_rows('expected')
    if not columns:
        return {}
    key, out = columns[0], {}
    for line, row in rows:
        if row[key] in out:
            raise Stop(f'{out[row[key]][1]} · {line} — 경보 번호 {row[key]}의 기대 답이 두 줄입니다.')
        out[row[key]] = ({k: v for k, v in row.items() if k != key}, f'{FILES["expected"]}:{line}')
    return out


def alarm_message(alarm):
    return ALARM_LEAD + '\n' + '\n'.join(f'- {k}: {v}' for k, v in alarm['fields'].items() if v != '')


# ───────────── 중계(OpenAI 호환 /chat/completions) ─────────────
def relay_reason(status, body):
    """중계가 200이 아닌 응답을 줬을 때 학생이 할 일. 원문은 가르는 데만 쓴다(400만 원문 앞부분을 키 꼴을 가려 함께 보인다)."""
    text = body[:8192].decode('utf-8', 'replace')
    low = text.lower()
    if 'budget' in low or 'insufficient_quota' in low or 'credit_balance' in low:
        return '이 키의 사용 한도(예산)를 다 썼습니다. 키를 준 강사만 한도를 풀 수 있으니 강사에게 알립니다'
    if 'key_model_access_denied' in low or 'model' in low and any(w in low for w in (
            'not allowed', 'not available', 'invalid model', 'not found', 'does not exist', 'no access')):
        return '.env의 모델 이름(LLM_MODEL)을 이 키로는 쓸 수 없습니다. .env.example에 적힌 모델 이름과 같게 고칩니다'
    if status == 401 and 'litellm.authenticationerror' in low:
        return '내 키는 받았지만 중계 쪽 설정이 맞지 않습니다. 내 .env 문제가 아니니 강사에게 알립니다'
    if status in (401, 403):
        return '.env의 키(LLM_API_KEY)가 받은 키와 다르거나 만료됐습니다. LLM_API_KEY= 뒤에 받은 키를 다시 붙여 넣습니다'
    if status == 429:
        return '중계가 지금 요청이 많아 받지 않았습니다. 1분쯤 뒤 같은 명령을 다시 실행합니다'
    if status in (500, 502, 503, 504):
        return ('중계 서버가 잠들었다 깨어나는 중이거나(콜드스타트) 잠시 응답하지 못했습니다. '
                '1분쯤 뒤 같은 명령을 다시 실행하고, 같으면 강사에게 알립니다')
    if status == 404:
        return '.env의 접속 주소(OPENAI_BASE_URL)가 중계 주소와 다릅니다. .env.example에 적힌 주소와 같게 고칩니다'
    if status == 400:
        return f'중계가 요청의 모양을 받지 않았습니다 — 「{hide(" ".join(text[:300].split()))}」'
    return f'중계가 요청을 받지 않았습니다(응답 {status}). 강사에게 알립니다'


def _chain(exc):
    while exc is not None:
        yield exc
        exc = exc.reason if isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, BaseException) else (exc.__cause__ or exc.__context__)


def call_model(conf, messages, specs):
    """모델 한 번 → (받은 메시지, 응답 전체, 걸린 초). 연결 실패(닿지 못함 · 끊김)만 한 번 다시 보낸다."""
    body = {'model': conf['LLM_MODEL'], 'messages': messages, 'max_completion_tokens': MAX_TOKENS}
    if specs:
        body['tools'] = specs
    data = json.dumps(body, ensure_ascii=False).encode('utf-8')
    url = conf['OPENAI_BASE_URL'].rstrip('/') + '/chat/completions'
    for attempt in (1, 2):
        request = urllib.request.Request(url, data=data, headers={'Authorization': 'Bearer ' + conf['LLM_API_KEY'],
                                                                  'Content-Type': 'application/json'})
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
                raw = response.read()
            break
        except urllib.error.HTTPError as exc:
            raise Stop(f'수업 모델에 보내지 못했습니다(응답 {exc.code}): {relay_reason(exc.code, exc.read() or b"")}.')
        except (urllib.error.URLError, http.client.HTTPException, OSError) as exc:
            chain = list(_chain(exc))
            if any(isinstance(x, ssl.SSLCertVerificationError) for x in chain):
                raise Stop('중계 서버의 보안 인증서를 확인하지 못해 연결하지 않았습니다 — 학교 · 회사 인터넷이 암호화 연결을 중간에서 바꾸는 경우입니다. '
                           '다른 인터넷(휴대폰 테더링 등)으로 다시 실행하거나 강사에게 알립니다.')
            if any(isinstance(x, TimeoutError) for x in chain):
                raise Stop(f'수업 모델의 답이 {TIMEOUT_S}초 안에 오지 않았습니다. 중계가 깨어나는 중(콜드스타트)일 수 있으니 1분쯤 뒤 같은 명령을 다시 실행합니다.')
            why = chain[-1]
            if attempt == 1:
                say(f'  중계에 닿지 못했습니다({type(why).__name__}) — 한 번 더 보냅니다.')
                time.sleep(RETRY_WAIT_S)
                continue
            raise Stop(f'두 번 보냈지만 중계에 닿지 못했습니다({type(why).__name__}: {why}). 인터넷 연결과 .env의 접속 주소(OPENAI_BASE_URL)를 봅니다.')
    seconds = round(time.monotonic() - started, 2)
    try:
        answer = json.loads(raw)
        message = answer['choices'][0]['message']
        calls = message.get('tool_calls') or []
        assert isinstance(calls, list)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, AssertionError):
        raise Stop(f'중계가 알아볼 수 없는 답을 보냈습니다 — 「{hide(raw[:300].decode("utf-8", "replace"))}」. 강사에게 알립니다.')
    for call in calls:
        if not isinstance(call, dict) or not call.get('id') or not (call.get('function') or {}).get('name'):
            raise Stop(f'중계가 보낸 도구 요청에 번호(id)나 도구 이름이 없습니다 — 「{hide(json.dumps(call, ensure_ascii=False)[:300])}」. 강사에게 알립니다.')
    return message, answer, seconds


# ───────────── 도구 한 번 실행 ─────────────
def _type_error(value, schema, name):
    if value is None:
        return None if 'null' in (schema.get('type') if isinstance(schema.get('type'), list) else [schema.get('type')]) or None in schema.get('enum', ())             else f'{name}에 값이 없습니다(null)'
    if 'enum' in schema and value not in schema['enum']:
        return f'{name}는 {schema["enum"]} 가운데 하나여야 합니다(받은 값 {json.dumps(value, ensure_ascii=False)[:80]})'
    kind = schema.get('type')
    if isinstance(kind, list):                       # [꼴, 'null'] — 값이 있으면 앞의 꼴로 본다
        kind = next((k for k in kind if k != 'null'), None)
    checks = {'string': lambda v: isinstance(v, str), 'boolean': lambda v: isinstance(v, bool),
              'integer': lambda v: isinstance(v, int) and not isinstance(v, bool),
              'number': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
              'object': lambda v: isinstance(v, dict), 'array': lambda v: isinstance(v, list)}
    if kind in checks and not checks[kind](value):
        return f'{name}는 {kind} 꼴이어야 합니다(받은 값 {json.dumps(value, ensure_ascii=False)[:80]})'
    if kind == 'array' and 'items' in schema:
        for i, item in enumerate(value):
            problem = _type_error(item, schema['items'], f'{name}[{i}]')
            if problem:
                return problem
    return None


def argument_problem(args, parameters):
    """넣은 값을 도구 설명과 견준다 — 문제가 없으면 None."""
    if not isinstance(args, dict):
        return '넣은 값은 {"인자 이름": 값} 꼴의 객체여야 합니다'
    missing = [k for k in parameters['required'] if k not in args]
    unknown = [k for k in args if k not in parameters['properties']]
    problems = ([f'꼭 넣어야 하는 값 {", ".join(missing)}이 없습니다'] if missing else []) + \
               ([f'{", ".join(unknown)}은 이 도구에 없는 인자입니다'] if unknown else [])
    problems += [p for k, v in args.items() if k in parameters['properties'] for p in [_type_error(v, parameters['properties'][k], k)] if p]
    return '; '.join(problems) or None


def run_tool(call, functions, specs_by_name):
    """모델이 요청한 도구 호출 하나 → (실행 기록 한 칸, 모델에게 돌려줄 글). 무슨 일이 있어도 프로그램을 멈추지 않는다."""
    name, raw_args = call['function']['name'], call['function'].get('arguments') or ''
    try:                                             # 넣은 값은 JSON 글로 온다 — 풀리면 푼 값을, 안 풀리면 받은 글 그대로 기록한다
        args, broken = (json.loads(raw_args) if raw_args.strip() else {}), None
    except json.JSONDecodeError as exc:
        args, broken = raw_args, f'넣은 값이 JSON 꼴이 아닙니다({exc.msg})'
    record = {'tool': name, 'arguments': args, 'status': None, 'result': None, 'seconds': 0}
    if name not in functions:
        record['status'] = 'blocked'
        record['result'] = f'[실행하지 않음] {name}은 이 에이전트의 도구 목록에 없어 실행하지 않았습니다. 쓸 수 있는 도구: {", ".join(functions) or "없음"}.'
        return record, record['result']
    parameters = specs_by_name[name]['function']['parameters']
    problem = broken or argument_problem(args, parameters)
    if problem:
        record['status'] = 'bad_arguments'
        record['result'] = (f'[넣은 값 오류] {name} 도구를 실행하지 않았습니다 — {problem}. '
                            f'이 도구가 받는 값: {json.dumps(parameters["properties"], ensure_ascii=False)}')
        return record, record['result']
    started = time.monotonic()
    try:
        value = functions[name](**args)
    except Exception as exc:
        record['status'], record['seconds'] = 'error', round(time.monotonic() - started, 3)
        record['result'] = f'[도구 오류] {name} 도구가 실행 중 멈췄습니다 — {type(exc).__name__}: {hide(exc)} ({where(exc)})'
        return record, record['result']
    record['seconds'] = round(time.monotonic() - started, 3)
    try:
        content = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        record['status'] = 'error'
        record['result'] = f'[도구 오류] {name} 도구가 돌려준 값을 글로 바꾸지 못했습니다 — {exc}. 도구는 글이나 dict · list · 숫자를 돌려줘야 합니다.'
        return record, record['result']
    record['status'], record['result'] = 'ok', value
    return record, hide(content) if content != '' else f'[빈 결과] {name} 도구가 빈 글을 돌려줬습니다.'


# ───────────── 에이전트 루프 ─────────────
def run_agent(alarm, setup, conf):
    """경보 한 건을 에이전트에게 맡긴다. 다음에 무엇을 할지는 모델이 정하고, 이 함수(실행하는 부분)는 루프를 돌린다."""
    trace = new_trace(alarm, setup, conf)
    messages = [{'role': 'system', 'content': setup['instructions']}, {'role': 'user', 'content': alarm_message(alarm)}]
    by_name = {s['function']['name']: s for s in setup['specs']}
    sent_before = 0                                  # 앞 걸음까지 보낸 메시지 수 — 기록에는 새로 더해 보낸 것만 남긴다

    for step_no in range(1, setup['max_turns'] + 1):
        # 1. 지시 + 경보 + 도구 목록(둘째 걸음부터는 앞 걸음의 결과까지)을 묶어 모델에게 보낸다
        step = {'step': step_no, 'sent': {'message_count': len(messages), 'new_messages': messages[sent_before:], 'tools': list(by_name)}}
        trace['steps'].append(step)
        sent_before = len(messages)
        try:
            reply, answer, seconds = call_model(conf, messages, setup['specs'])
        except Stop as stop:
            stop.trace = finish(trace, 'relay_error', stop.message)
            raise

        # 2. 모델이 「이 도구를 이 값으로 불러 줘」라고 답한다(또는 도구 없이 답한다)
        calls = reply.get('tool_calls') or []
        step['received'] = {'text': reply.get('content'), 'finish_reason': answer['choices'][0].get('finish_reason'),
                            'tool_calls': [{'id': c['id'], 'tool': c['function']['name'], 'arguments': c['function'].get('arguments')} for c in calls],
                            'response_model': answer.get('model')}
        step['tokens'] = {'input': (answer.get('usage') or {}).get('prompt_tokens'), 'output': (answer.get('usage') or {}).get('completion_tokens')}
        step['model_seconds'] = seconds
        if not calls:
            break                                    # → 5. 도구 요청 없이 답했다

        # 3. 실행하는 부분이 목록에 있는 그 함수를 실제로 돌린다(목록에 없으면 돌리지 않고 그렇다고 돌려준다)
        step['tool_runs'], results = [], []
        for call in calls:
            record, content = run_tool(call, setup['functions'], by_name)
            step['tool_runs'].append(record)
            results.append({'role': 'tool', 'tool_call_id': call['id'], 'content': content})
            show_step(step_no, record)

        # 4. 모델의 요청과 그 결과를 대화에 붙인다 — 다음 걸음의 1에서 함께 다시 모델에게 간다
        messages.append({'role': 'assistant', 'content': reply.get('content') or None,
                         'tool_calls': [{'id': c['id'], 'type': 'function',
                                         'function': {'name': c['function']['name'], 'arguments': c['function'].get('arguments') or ''}} for c in calls]})
        messages.extend(results)

    # 5. 도구 요청 없이 답했으면 끝, 최대 반복에 닿았으면 멈춘다(그 까닭을 기록에 남긴다)
    last = trace['steps'][-1]
    if 'tool_runs' not in last:
        trace['final_answer'] = last['received']['text'] or ''
        return finish(trace, 'answered', f'모델이 도구 요청 없이 답해 끝났습니다(걸음 {len(trace["steps"])}).')
    return finish(trace, 'max_turns', f'최대 반복 수 {setup["max_turns"]}에 닿아 멈췄습니다 — 마지막 걸음에서 요청한 도구는 실행했지만 '
                                      '그 결과를 모델에게 다시 보내지 않아 마지막 답이 없습니다.')


def new_trace(alarm, setup, conf):
    return {'run': alarm['run_name'], 'alarm': {'id': alarm['id'], 'source': alarm['source'], 'fields': alarm['fields']},
            'started_at': datetime.now().astimezone().isoformat(timespec='seconds'),
            'request': {'url_path': '/chat/completions', 'model': conf['LLM_MODEL'], 'max_completion_tokens': MAX_TOKENS,
                        'max_turns': setup['max_turns'], 'instructions_file': FILES['instructions'],
                        'tools_removed': setup['removed'], 'tools': setup['specs']},
            'steps': [], 'final_answer': None, 'stopped': None, 'totals': None}


def finish(trace, reason, text):
    steps = trace['steps']
    runs = [r for s in steps for r in s.get('tool_runs', [])]
    tokens = {k: [s['tokens'][k] for s in steps if 'tokens' in s] for k in ('input', 'output')}
    trace['stopped'] = {'reason': reason, 'text': text}
    trace['totals'] = {'model_calls': sum(1 for s in steps if 'received' in s), 'tool_runs': len(runs),
                       'tool_runs_by_status': {k: n for k in ('ok', 'blocked', 'bad_arguments', 'error') if (n := sum(r['status'] == k for r in runs))},
                       'input_tokens': None if None in tokens['input'] else sum(tokens['input']),
                       'output_tokens': None if None in tokens['output'] else sum(tokens['output']),
                       'seconds': round(sum(s.get('model_seconds', 0) + sum(r['seconds'] for r in s.get('tool_runs', [])) for s in steps), 2)}
    return trace


# ───────────── 터미널 ─────────────
def short(value, size=90):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = ' '.join(str(text).split())
    return text if len(text) <= size else text[:size - 1] + '…'


def show_step(step_no, record):
    args, value = record['arguments'], record['result']
    shown = ', '.join(f'{k}={short(v, 60)}' for k, v in args.items()) if isinstance(args, dict) else short(args, 60)
    if record['status'] != 'ok':
        got = short(value, 130)
    elif isinstance(value, list):
        got = f'{len(value)}개 받음' + (f' · 첫째 {short(value[0], 70)}' if value else '')
    else:
        got = short(value, 110)
    say(f'  걸음 {step_no} · {record["tool"]}({shown}) → {got}')


def tokens_text(t):
    if t['input_tokens'] is None or t['output_tokens'] is None:
        return '토큰 수는 중계가 주지 않음'
    return f'토큰 입력 {t["input_tokens"]:,} · 출력 {t["output_tokens"]:,}'


def show_end(trace):
    t = trace['totals']
    say(f'  끝 · {trace["stopped"]["text"]} 모델 {t["model_calls"]}번 · 도구 {t["tool_runs"]}번 · {tokens_text(t)} · {t["seconds"]}초')
    lines = [x for x in (trace['final_answer'] or '').splitlines() if x.strip()]
    for x in lines[:3]:
        say('  │ ' + short(x, 110))
    if len(lines) > 3:
        say(f'  │ … (나머지 {len(lines) - 3}줄은 결과 화면에)')


# ───────────── 결과 칸(app/features/result.py · result_fields.json이 있을 때만) ─────────────
def fill_result(trace):
    """학생의 make_result(answer, tool_runs)를 부르고, 정해 둔 칸과 견줘 칸이 없거나 비었거나 없는 칸이 있으면 알린다."""
    fields = None
    if path('result_fields').is_file():
        value = read_json('result_fields')
        if not isinstance(value, dict):
            raise Stop(f'{FILES["result_fields"]}는 {{"칸 이름": "그 칸에 적는 것"}} 꼴이어야 합니다.')
        fields = [k for k in value if not k.startswith('_')] or None
    has_code = path('result_code').is_file()
    if fields is None and not has_code:
        return
    problems, result = [], None
    if not trace['final_answer']:
        problems.append('마지막 답이 없어 결과 칸을 채우지 않았습니다.')
    elif has_code:
        make = getattr(_load_module('result_code'), 'make_result', None)
        if not callable(make):
            raise Stop(f'{FILES["result_code"]}에 make_result(answer, tool_runs) 함수가 없습니다.')
        runs = [{'step': s['step']} | r for s in trace['steps'] for r in s.get('tool_runs', [])]
        try:
            result = make(trace['final_answer'], runs)
        except Exception as exc:
            problems.append(f'make_result가 멈췄습니다 — {type(exc).__name__}: {hide(exc)} ({where(exc)})')
    else:
        try:
            result = json.loads(trace['final_answer'])
        except json.JSONDecodeError:
            problems.append('마지막 답이 정해 둔 칸 꼴(JSON 객체)이 아닙니다.')
    if result is not None and not isinstance(result, dict):
        problems.append(f'결과 칸은 {{"칸 이름": 값}} 꼴이어야 합니다(받은 것: {type(result).__name__}).')
        result = None
    if result is not None and fields:
        problems += [f'칸 「{f}」가 없습니다.' for f in fields if f not in result]
        problems += [f'칸 「{f}」가 비어 있습니다.' for f in fields if f in result and result[f] in (None, '', [], {})]
        problems += [f'칸 「{f}」는 {FILES["result_fields"]}에 없는 칸입니다.' for f in result if f not in fields]
    trace['result'] = {'fields': fields, 'values': result, 'problems': problems}
    for p in problems:
        say(f'  [결과 칸] {p}')


# ───────────── 결과 화면 ─────────────
CSS = ('*{box-sizing:border-box}body{margin:0;background:#181b20;color:#e6eaf0;font:17px/1.65 "Malgun Gothic","Apple SD Gothic Neo",sans-serif}'
       'main{max-width:1280px;margin:auto;padding:30px 24px 60px}h1{font-size:28px;margin:4px 0 6px}h2{font-size:22px;margin:0 0 6px}'
       'h3{font-size:18px;margin:0 0 10px}small,.dim{color:#aeb9c8}section{margin:20px 0;padding:22px;background:#232830;border:1px solid #3b424e;border-radius:10px}'
       '.lead{color:#c8d1dd;margin:0 0 16px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:12px 0}'
       '.box{background:#1d2128;border:1px solid #3b424e;border-radius:8px;padding:14px 16px}.box>h3{font-size:15px;color:#aeb9c8;font-weight:600}'
       '.text{white-space:pre-wrap;overflow-wrap:anywhere}dl{margin:0}dt{color:#aeb9c8;font-size:14px}dd{margin:0 0 10px}'
       '.stop{display:inline-block;padding:2px 10px;border-radius:999px;font-size:14px;font-weight:400;background:#2d4a3e;color:#a8ecc9;margin-left:8px}'
       '.stop.max_turns,.stop.relay_error{background:#4a3d22;color:#f3d38a}.alarm+.alarm{border-top:1px solid #3b424e;padding-top:18px;margin-top:18px}'
       '.grid{overflow:auto}table{border-collapse:collapse;width:100%;font-size:15px}'
       'th,td{padding:10px 12px;border:1px solid #3b424e;text-align:left;vertical-align:top}th{background:#303743}'
       'td.n{color:#aeb9c8;white-space:nowrap;width:1%}.call{display:block;margin:0 0 8px}.call b{color:#9fd0ff;font-weight:600}'
       '.call code{color:#d7dde6;font-size:13px;overflow-wrap:anywhere}.call.blocked b,.call.error b,.call.bad_arguments b{color:#ffaaa4}'
       '.tag{font-size:12px;padding:1px 7px;border-radius:5px;background:#5a2f30;color:#ffc9c4;margin-left:6px}.end{color:#a8ecc9}'
       'details{margin:10px 0;background:#1d2128;border:1px solid #3b424e;border-radius:8px}summary{cursor:pointer;padding:12px 16px;font-weight:600}'
       'details .in{padding:0 16px 14px}pre{margin:4px 0 12px;padding:12px;background:#14171b;border-radius:6px;white-space:pre-wrap;overflow-wrap:anywhere;'
       'font:13px/1.55 Consolas,"D2Coding",monospace;color:#d7dde6;max-height:420px;overflow:auto}.step{border-left:3px solid #3f6f9a;padding-left:14px;margin:16px 0}'
       '.label{font-size:14px;color:#aeb9c8;margin:8px 0 0}.err{border-left:4px solid #ff8e88;padding:12px 14px;background:#422b2d;white-space:pre-wrap;margin:10px 0}'
       'button{font:inherit;font-size:14px;color:#e6eaf0;background:#303743;border:1px solid #687589;border-radius:6px;padding:4px 12px;cursor:pointer;margin-left:8px}'
       '@media(max-width:760px){.pair{grid-template-columns:1fr}main{padding:18px 12px}}')
JS = ('<script>document.querySelectorAll("button.all").forEach(function(b){b.addEventListener("click",function(){'
      'var open=b.dataset.open!=="1";b.closest("section").querySelectorAll("details").forEach(function(d){d.open=open});'
      'b.dataset.open=open?"1":"0";b.textContent=open?"모두 접기":"모두 펼치기"})})</script>')
STOP_LABEL = {'answered': '종료 조건 — 도구 요청 없이 답함', 'max_turns': '종료 조건 — 최대 반복에 닿음', 'relay_error': '중계 오류로 멈춤'}


def e(x):
    return html.escape(hide(x))


def pretty(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    return json.dumps(value, ensure_ascii=False, indent=2)


def from_file(trace):
    return trace['alarm']['source'].startswith(FILES['alarms'])


def run_title(trace):
    title = f'경보 {trace["alarm"]["id"]}' if from_file(trace) else f'직접 고른 때 {trace["alarm"]["id"]}'
    removed = trace['request']['tools_removed']
    return title + (f' — {", ".join(removed)} 뺌' if removed else (' — 도구 다 붙임' if trace.get('_compare') else ''))


def stop_badge(trace):
    return f'<span class="stop {e(trace["stopped"]["reason"])}">{e(STOP_LABEL[trace["stopped"]["reason"]])} · 걸음 {len(trace["steps"])}</span>'


def conclusion_block(trace, expected):
    left = (f'<div class="text">{e(trace["final_answer"])}</div>' if trace['final_answer']
            else f'<p class="dim">마지막 답 없음 — {e(trace["stopped"]["text"])}</p>')
    result, cells = trace.get('result'), (expected or ({}, ''))[0]
    if result:
        rows = ''.join(f'<tr><th>{e(f)}</th><td class="text">{e(v if isinstance(v, str) else pretty(v))}</td><td class="text">{e(cells.get(f, ""))}</td></tr>'
                       for f in (result['fields'] or list(result['values'] or {})) for v in [(result['values'] or {}).get(f, '')])
        problems = ''.join(f'<div class="err">{e(p)}</div>' for p in result['problems'])
        left += f'<h3 style="margin-top:16px">결과 칸</h3>{problems}<div class="grid"><table><tr><th>칸</th><th>에이전트 결과</th><th>기대 답</th></tr>{rows}</table></div>'
    if expected:
        right = '<dl>' + ''.join(f'<dt>{e(k)}</dt><dd class="text">{e(v)}</dd>' for k, v in cells.items()) + f'</dl><small>{e(expected[1])}</small>'
    elif from_file(trace):
        right = f'<p class="dim">{e(FILES["expected"])}에 이 경보의 기대 답이 아직 없습니다.</p>'
    else:
        right = '<p class="dim">기록에 없는 때라 미리 정해 둔 기대 답이 없습니다.</p>'
    return (f'<div class="alarm"><h3>{e(run_title(trace))}{stop_badge(trace)}</h3>'
            f'<div class="pair"><div class="box"><h3>에이전트의 결론</h3>{left}</div><div class="box"><h3>기대 답</h3>{right}</div></div></div>')


def call_line(record):
    args = record['arguments']
    shown = ' · '.join(short(v, 80) for v in args.values()) if isinstance(args, dict) else short(args, 80)
    full = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
    tag = STATUS_TAG.get(record['status'])
    return (f'<span class="call {e(record["status"])}" title="{e(full)}"><b>{e(record["tool"])}</b>'
            + (f'<span class="tag">{e(tag)}</span>' if tag else '') + (f'<br><code>{e(shown)}</code>' if shown else '') + '</span>')


def steps_grid(traces):
    head = '<tr><th></th>' + ''.join(f'<th>{e(run_title(t))}<br><small>{e(t["started_at"][11:19])}에 돌림</small></th>' for t in traces) + '</tr>'
    body = ''
    for i in range(max(len(t['steps']) for t in traces)):
        cells = ''
        for t in traces:
            s = t['steps'][i] if i < len(t['steps']) else None
            last = s is not None and i == len(t['steps']) - 1
            if s is None:
                cells += '<td></td>'
            elif 'tool_runs' in s:
                stop = '<span class="tag">여기서 최대 반복에 닿아 멈춤</span>' if last and t['stopped']['reason'] == 'max_turns' else ''
                cells += '<td>' + ''.join(call_line(r) for r in s['tool_runs']) + stop + '</td>'
            elif 'received' in s:
                cells += '<td class="end">도구 요청 없이 답함 — 끝</td>'
            else:
                cells += '<td class="dim">보냈지만 답을 받지 못함 — 중계 오류로 멈춤</td>'
        body += f'<tr><td class="n">걸음 {i + 1}</td>{cells}</tr>'
    return f'<div class="grid"><table>{head}{body}</table></div>'


def as_value(text):
    """JSON 글이면 푼 값, 아니면 글 그대로 — 화면에서 글 안의 글(\\"…\\")로 겹쳐 보이지 않게."""
    try:
        return json.loads(text) if isinstance(text, str) else text
    except ValueError:
        return text


def calls_text(calls):
    return pretty([{'tool': c['tool'], 'arguments': as_value(c['arguments'])} for c in calls])


def message_text(m):
    if m['role'] == 'tool':
        return f'tool_call_id {m["tool_call_id"]}\n{pretty(m["content"])}'
    text = m.get('content') or ''
    if m.get('tool_calls'):
        text += ('\n' if text else '') + calls_text([{'tool': c['function']['name'], 'arguments': c['function']['arguments']} for c in m['tool_calls']])
    return text


def trace_block(trace):
    t = trace['totals']
    inner = ''
    for s in trace['steps']:
        sent = s['sent']
        inner += (f'<div class="step"><h3>걸음 {s["step"]}</h3><div class="label">보낸 것 — 대화 메시지 {sent["message_count"]}개'
                  + (f'(앞 걸음 뒤에 새로 더한 {len(sent["new_messages"])}개만 아래에)' if s['step'] > 1 else '')
                  + f' · 도구 목록 {e(", ".join(sent["tools"]) or "없음")}</div>'
                  + ''.join(f'<pre>{e(m["role"])}\n{e(message_text(m))}</pre>' for m in sent['new_messages']))
        if 'received' in s:
            r = s['received']
            got = (r['text'] or '') + ('\n' if r['text'] and r['tool_calls'] else '') + (calls_text(r['tool_calls']) if r['tool_calls'] else '')
            inner += (f'<div class="label">받은 것 — {s["model_seconds"]}초 · 토큰 입력 {s["tokens"]["input"]} · 출력 {s["tokens"]["output"]}'
                      + (' · 모델이 요청한 도구 호출과 넣은 값' if r['tool_calls'] else ' · 도구 요청 없는 답') + f'</div><pre>{e(got or "(빈 답)")}</pre>')
        for r in s.get('tool_runs', []):
            inner += (f'<div class="label">실행한 결과 — {e(r["tool"])} · {e(STATUS_TAG.get(r["status"], "실행함"))} · {r["seconds"]}초</div>'
                      f'<pre>{e(pretty(r["result"]))}</pre>')
        inner += '</div>'
    return (f'<details><summary>{e(run_title(trace))} — 모델 {t["model_calls"]}번 · 도구 {t["tool_runs"]}번 · {e(tokens_text(t))} · {t["seconds"]}초 '
            f'<small>output/trace/{e(trace["run"])}.json</small></summary><div class="in"><p class="dim">{e(trace["stopped"]["text"])}</p>{inner}</div></details>')


def page(traces, setup, conf, expected, notes):
    removed = sorted({x for t in traces for x in t['request']['tools_removed']})
    head = (f'수업 모델 {e(conf["LLM_MODEL"])} · 도구 {len(setup["all_specs"])}개' + (f'(이번에 뺀 도구 {e(", ".join(removed))})' if removed else '')
            + f' · 최대 반복 {setup["max_turns"]} · {e(datetime.now().astimezone().strftime("%Y-%m-%d %H:%M"))}')
    finals = ''.join(conclusion_block(t, expected.get(t['alarm']['id']) if from_file(t) else None) for t in traces)
    tools = ''.join(f'<pre>{e(json.dumps(s, ensure_ascii=False, indent=2))}</pre>' for s in setup['all_specs'])
    return ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>에이전트 실행 결과</title><style>{CSS}</style><main><small>{head}</small><h1>에이전트 실행 결과</h1>'
            + ''.join(f'<div class="err">{e(n)}</div>' for n in notes)
            + f'<section><h2>결론과 기대 답</h2><p class="lead">에이전트가 마지막에 낸 답을 미리 정해 둔 기대 답 옆에 둡니다. '
              f'글자가 달라도 가리키는 것이 같으면 같은 답입니다.</p>{finals}</section>'
            + f'<section><h2>걸음 줄 — 걸음마다 요청한 도구 호출</h2><p class="lead">에이전트 루프의 한 걸음은 모델을 한 번 부르고, '
              f'모델이 요청한 도구를 실행한 것입니다. 칸에 마우스를 올리면 넣은 값 전체가 보입니다.</p>{steps_grid(traces)}</section>'
            + f'<section><h2>실행 기록<button class="all">모두 펼치기</button></h2><p class="lead">걸음마다 모델에게 보낸 것과 받은 것, '
              f'도구가 돌려준 결과입니다.</p>{"".join(trace_block(t) for t in traces)}'
              f'<details><summary>지시 — 걸음마다 모델이 받은 시스템 메시지 <small>{e(FILES["instructions"])}</small></summary>'
              f'<div class="in"><pre>{e(setup["instructions"])}</pre></div></details>'
              f'<details><summary>도구 목록 — 모델이 받은 도구 설명 그대로 <small>{e(FILES["tools"])}</small></summary><div class="in">{tools}</div></details>'
              '</section></main>' + JS + '</html>')


# ───────────── 명령 ─────────────
def safe(text):
    return re.sub(r'[^A-Za-z0-9_.-]+', '-', text).strip('-')


def prepare(without):
    functions, specs = load_tools()
    unknown = [w for w in without if w not in functions]
    if unknown:
        raise Stop(f'--without {", ".join(unknown)}: 도구 목록에 없는 이름입니다. 있는 도구: {", ".join(functions) or "없음"}.')
    return {'functions': {k: v for k, v in functions.items() if k not in without},
            'specs': [s for s in specs if s['function']['name'] not in without], 'all_specs': specs, 'removed': sorted(set(without))}


def write_json(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(hide(json.dumps(value, ensure_ascii=False, indent=2)) + '\n', encoding='utf-8', newline='\n')


def command_tools(args):
    setup = prepare(args.without)
    if not setup['all_specs']:
        raise Stop(f'{FILES["tools"]}에 도구가 아직 없습니다 — 공개 함수 하나가 도구 하나입니다.')
    text = json.dumps(setup['specs'], ensure_ascii=False, indent=2)
    write_json(ROOT / 'output/tools.json', setup['specs'])
    say(f'수업 모델에게 보내는 도구 목록 그대로입니다(도구 {len(setup["specs"])}개' + (f', 뺀 도구 {", ".join(setup["removed"])}' if setup['removed'] else '') + ').')
    say(text)
    say('같은 글: output/tools.json')
    return 0


def pick_alarms(args):
    if args.asset or args.at:
        if not (args.asset and args.at):
            raise Stop('--asset과 --at은 함께 씁니다(예: --asset HYD-03 --at 2026-10-21T03:00:00).')
        if args.targets:
            raise Stop('경보 번호와 --asset/--at은 함께 쓰지 않습니다 — 하나만 씁니다.')
        try:
            datetime.fromisoformat(args.at)
        except ValueError:
            raise Stop(f'--at {args.at}: 시각을 읽지 못했습니다 — 2026-10-21T03:00:00 꼴로 씁니다.')
        columns, _ = load_alarms()
        missing = [COLUMNS[k] for k in ('asset', 'time') if COLUMNS[k] not in columns]
        if missing:
            raise Stop(f'{FILES["alarms"]}에 {", ".join(missing)} 열이 없어 설비와 시각을 넣을 칸을 모릅니다.')
        ident = f'{args.asset}@{args.at}'
        return [{'id': ident, 'fields': {COLUMNS['id']: ident, COLUMNS['asset']: args.asset, COLUMNS['time']: args.at},
                 'source': '직접 준 설비 · 시각', 'run_name': 'at-' + safe(ident) + ('--without-' + '-'.join(sorted(args.without)) if args.without else '')}]
    if not args.targets:
        raise Stop('맡길 경보를 줍니다: agent <번호> · agent all · agent --asset <설비> --at <시각>.')
    _, alarms = load_alarms()
    if not alarms:
        raise Stop(f'{FILES["alarms"]}에 경보가 없습니다.')
    if 'all' in args.targets:
        if args.targets != ['all']:
            raise Stop('all은 번호와 함께 쓰지 않습니다.')
        chosen = alarms
    else:
        known = {a['id']: a for a in alarms}
        unknown = [x for x in args.targets if x not in known]
        if unknown:
            raise Stop(f'경보 {", ".join(unknown)}는 {FILES["alarms"]}에 없습니다. 있는 번호: {", ".join(known)}.')
        chosen = [known[x] for x in dict.fromkeys(args.targets)]
    suffix = '--without-' + '-'.join(sorted(set(args.without))) if args.without else ''
    return [a | {'run_name': f'alarm-{safe(a["id"])}{suffix}'} for a in chosen]


def command_agent(args):
    global _KEY
    alarms = pick_alarms(args)
    setup = prepare(args.without)
    setup |= {'instructions': load_instructions(), 'max_turns': load_settings()}
    expected = load_expected()
    conf = settings_env()
    _KEY = conf['LLM_API_KEY']
    if not _KEY:
        raise Stop('키가 없어 수업 모델을 부르지 않았습니다(.env가 없거나 LLM_API_KEY가 비어 있음).\n'
                   '.env.example을 복사해 이름을 .env로 바꾸고, LLM_API_KEY= 뒤에 받은 키를 붙여 넣어 저장한 뒤 같은 명령을 다시 실행합니다.', 2)
    empty = [n for n in ENV_NAMES if not conf[n]]
    if empty:
        raise Stop(f'.env의 {", ".join(empty)} 값이 비어 있습니다. .env.example에 적힌 그 줄을 .env에 그대로 옮겨 적습니다.')
    traces, notes, failed = [], [], None
    for alarm in alarms:
        say(('경보 ' + alarm['id'] if from_file({'alarm': alarm}) else alarm['source'] + ' ' + alarm['id'])
            + f' — 수업 모델 {conf["LLM_MODEL"]} · 도구 {len(setup["specs"])}개'
            + (f'(뺀 도구 {", ".join(setup["removed"])})' if setup['removed'] else '') + f' · 최대 반복 {setup["max_turns"]}')
        try:
            trace = run_agent(alarm, setup, conf)
        except Stop as stop:
            failed, trace = stop, stop.trace
            notes.append(stop.message)
            say('  ' + stop.message)
        else:
            fill_result(trace)
            show_end(trace)
        write_json(ROOT / 'output/trace' / f'{alarm["run_name"]}.json', trace)
        traces.append(trace)
        if failed:
            break
    shown = []
    for t in traces:                                 # 도구를 뺀 실행 옆에는 같은 경보를 도구를 다 붙여 돌린 마지막 실행을 나란히 둔다
        if t['request']['tools_removed'] and from_file(t):
            full = ROOT / 'output/trace' / f'alarm-{safe(t["alarm"]["id"])}.json'
            if full.is_file():
                shown.append(json.loads(full.read_text(encoding='utf-8')) | {'_compare': True})
            else:
                notes.append(f'경보 {t["alarm"]["id"]}를 도구를 다 붙여 돌린 실행 기록이 없어 나란히 견주지 못했습니다 — 먼저 python run.py agent {t["alarm"]["id"]}로 돌립니다.')
        shown.append(t)
    out = ROOT / 'output/result.html'
    first = not out.exists()
    out.write_text(page(shown, setup, conf, expected, notes), encoding='utf-8', newline='\n')
    say('실행 기록: output/trace/ · 결과: output/result.html' + ('' if first else ' — 열린 화면에서 F5로 새로 고침합니다.'))
    if first and not args.no_open:
        webbrowser.open(out.as_uri())
    return failed.code if failed else 0


def main(argv=None, root=None, more=None):
    """run.py가 부른다. more = {"명령": ("설명", 함수)} — 그 랩에만 있는 명령(예: 그래프 올리기)을 더한다. 돌려주는 값은 종료 코드."""
    if root is not None:
        configure(root)
    more = more or {}
    commands = {'tools': '모델에게 보내는 도구 목록을 그대로 띄운다', 'agent': '경보를 에이전트에게 맡긴다'} | {k: v[0] for k, v in more.items()}
    parser = argparse.ArgumentParser(prog='python run.py', description='에이전트 실행기 — ' + ' · '.join(f'{k}: {v}' for k, v in commands.items()))
    parser.add_argument('command', choices=list(commands))
    parser.add_argument('targets', nargs='*', help='agent: 경보 번호(여럿은 빈칸으로) 또는 all')
    parser.add_argument('--without', action='append', default=[], metavar='도구', help='그 도구를 목록에서 빼고 돌린다(거듭 쓸 수 있다)')
    parser.add_argument('--asset', help='agent: 기록에 없는 때를 경보로 삼을 설비')
    parser.add_argument('--at', help='agent: 그 시각(2026-10-21T03:00:00 꼴)')
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않는다')
    args = parser.parse_args(argv)
    try:
        if args.command in more:
            if args.targets or args.without or args.asset or args.at:
                raise Stop(f'{args.command}에는 번호 · --without · --asset · --at을 쓰지 않습니다.')
            return more[args.command][1]() or 0
        if args.command == 'tools':
            if args.targets or args.asset or args.at:
                raise Stop('tools에는 --without만 씁니다.')
            return command_tools(args)
        return command_agent(args)
    except Stop as stop:
        say(stop.message)
        return stop.code
