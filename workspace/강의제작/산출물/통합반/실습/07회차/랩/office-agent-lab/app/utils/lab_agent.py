"""에이전트 실행 코드 — 도구 파일과 지시 파일만 바꾸면 어떤 일에도 그대로 도는 작은 에이전트. 제공 파일 — 고치지 않는다.

현업에서 SDK가 맡는 몫(LLM 부르기 · 목록에 있는 도구만 실행하기 · 결과를 돌려 다시 부르기 · 걸음 한도와 끝에서 멈추기 ·
실행 기록 · 결과 화면)을 이 파일이 맡는다(결과 화면을 그리는 글은 app/ui/agent_page.py). 다음에 무엇을 할지는 모델이 정하고, 루프는 이 파일(실행하는 부분)이 돌린다 — run_agent().
파이썬 3.13 이상 표준 라이브러리만 쓴다. 루트 run.py가 main()을 부른다:
    from app.utils import lab_agent
    sys.exit(lab_agent.main(more={'load': ('그래프를 랩 DB에 올린다', load)}))   # more = 그 랩에만 있는 명령

명령
    python run.py tools                         LLM에게 보내는 도구 목록을 그대로 띄운다(output/tools.json에도 쓴다, LLM은 부르지 않는다)
    python run.py agent 1                       경보 1을 에이전트에게 맡긴다(번호 여럿은 띄어 쓴다: agent 1 3)
    python run.py agent all                     data/alarms.csv의 경보를 모두 차례로 맡긴다
    python run.py agent 1 --without <도구 이름>  그 도구를 목록에서 뺀 채 돌린다(여럿이면 --without을 거듭 쓴다).
                                                결과 화면에는 같은 경보를 도구를 다 붙여 돌린 마지막 실행이 옆에 나란히 선다
    python run.py agent --asset <설비> --at <시각>
                                                기록에 없는 때를 골라 그 설비 · 그 시각을 경보로 삼아 돌린다(시각은 경보 파일의 시각과 같은 꼴 — 2026-11-24T02:00:00+09:00)
    python run.py chat                          (run.py가 main(chat=True)로 켠 랩만) 사람의 말로 일을 맡기고 같은 대화에서 주고받는다 — 한 줄 적고 Enter,
                                                빈 줄에서 Enter면 끝. 할 말을 미리 적어 주면(chat "복습하자" "2번") 그 차례대로 보내고 끝낸다.
                                                말 하나마다 걸음 한도(max_turns)만큼 돌고, 앞의 말과 답이 다음 말과 함께 다시 간다. 실행 기록 하나 · 결과 화면 하나로 남는다
    --no-open                                   결과 화면을 브라우저로 열지 않는다

읽는 파일(랩 폴더 기준 — 다른 자리에서 쓰려면 configure())
    에이전트를 여럿 둔 랩(run.py의 agents)에서 --agent로 고른 에이전트는 아래 app/features/의 지시 · 설정 · 도구 · 결과의 형식 파일을 그 에이전트 폴더
    (app/features/<에이전트>/)에서 읽는다. 경보 파일(data/alarms.csv)과 agent 명령 · 답안지는 경보를 맡기는 랩에만 있다(대화만 쓰는 랩은 main(alarms=False)).
    .env                        OPENAI_BASE_URL · LLM_API_KEY · LLM_MODEL. 키는 화면 · 터미널 · 실행 기록 어디에도 남기지 않는다.
    data/alarms.csv             한 줄 = 에이전트에게 맡길 경보 한 건. 첫 줄은 열 이름이고 alarm_id(번호) 열이 있어야 한다. 한 줄의 모든 열이
                                「- 열 이름: 값」으로 사용자 메시지에 들어간다. --asset/--at 실행은 alarm_id · asset · time 세 열만 채워 보낸다.
    app/features/tools.py       도구 = 이 파일에서 정의한 공개 함수(이름이 _로 시작하지 않고, 다른 파일에서 가져온 것이 아닌 함수).
                                함수 이름 = 도구 이름(영문 · 숫자 · _, 64자까지), docstring에서 Args: 같은 절 제목 앞의 글 전체 = 도구 설명, 인자 = 넣을 값.
                                넣을 값의 꼴은 타입 힌트(str · int · float · bool · list[...] · dict · Literal[...] · 「꼴 | None」)에서,
                                뜻은 docstring의 「Args:」 또는 「인자:」 절(Google 꼴 — 한 줄에 「인자 이름: 뜻」, 이어지는 줄은 더 들여 쓴다)에서 읽는다.
                                기본값이 있는 인자는 넣지 않아도 되는 값이다. 읽을 수 없는 함수가 하나라도 있으면 그 함수만 빼고 돌리지 않고,
                                파일:줄과 까닭을 모두 적고 멈춘다.
                                    def find_rows(query: str, limit: int = 50) -> dict:
                                        \"\"\"표에서 query에 맞는 줄을 찾아 돌려준다.

                                        Args:
                                            query: 찾을 글.
                                            limit: 돌려줄 줄 수의 한도.
                                        \"\"\"
                                돌려주는 값은 글이나 JSON으로 바꿀 수 있는 값(dict · list · 숫자 …, 날짜 · 시각은 ISO 글로 바꾼다)이고, 그대로 모델에게 결과로 간다(자르지 않는다).
    app/features/instructions.md
                                지시 — 걸음마다 시스템 메시지로 보낸다(<!-- --> 주석은 빼고 보낸다). 결과의 형식(result_fields.json)이 있으면
                                그 이름과 한 줄 설명을 「## 결과의 형식」으로 지시 뒤에 붙여 보낸다(모델은 파일을 읽지 못한다).
    app/features/agent.json     설정 — {"max_turns": 10}. max_turns(걸음 한도) = 한 일(경보 하나 · 대화의 말 하나)에서 모델을 부르는 횟수의 한도(종료 조건 가운데 「한도에 닿았을 때」).
                                한 걸음 = 모델 한 번 + 그 답에서 요청한 도구 실행. _로 시작하는 이름은 사람이 읽는 메모로 본다.
    app/features/expected.csv   (있으면) 답안지 — 첫 열이 경보 번호이고, 나머지 열을 결과 화면에서 결론 옆에 나란히 보인다. # 줄은 건너뛴다.
    app/features/result.py      (있으면) 결과를 정해 둔 형식에 담는 학생 코드 — make_result(answer, tool_runs)가 {이름: 값}을 돌려준다.
                                형식의 이름이 맨 바깥에 바로 온다(다른 이름 아래에 한 겹 더 싸면 화면에 담지 못한다). answer = 모델의 마지막 답 글(답 전체를 감싼 ```json … ``` 울타리 하나는 벗겨 넘긴다),
                                tool_runs = [{"step", "tool", "arguments", "status", "result", "seconds"}]
                                (실행한 도구 호출과 돌려준 결과 그대로 — 근거를 도구 결과에서 옮겨 넣을 때 쓴다).
    app/features/result_fields.json
                                (있으면) 결과의 형식 — {"이름": "거기에 적는 것 한 줄"}. 있으면 결과가 그 형식을 다 채웠는지 보고, 빠지거나 비었거나
                                형식에 없는 이름이 있으면 알린다. result.py가 없으면 모델의 마지막 답을 JSON 객체로 읽어 결과로 본다.

쓰는 파일
    output/trace/<실행 이름>.json  경보마다 실행 기록 하나(실행 이름: alarm-1 · alarm-1--without-<도구> · at-<설비>-<시각>, 같은 이름은 덮어쓴다).
                                request = 모델 이름 · 걸음 한도 · 뺀 도구 · 모든 걸음에 같이 보낸 도구 목록 전체.
                                steps[] = 걸음마다 sent(그 걸음에 보낸 메시지 수와, 앞 걸음 뒤에 새로 더해 보낸 메시지를 보낸 꼴 그대로) ·
                                received(모델이 쓴 글 · 요청한 도구와 넣은 값) · tool_runs(도구 · 넣은 값 · 돌려준 결과 · 상태 · 걸린 초) ·
                                tokens(입력 · 출력 · 그 가운데 생각한 몫 — 중계가 주면) · model_seconds · request_key(그 걸음의 답 기록 열쇠).
                                그리고 final_answer · stopped(멈춘 까닭) · totals(모델 · 도구 호출 수, 토큰 합, 초). request.answers = model(LLM에 보냄) · kept(답 기록).
    output/result.html          결과 화면(app/ui/agent_page.py가 그린다) — 경보마다 결론과 답안지 나란히, 경보마다 걸음 줄 나란히, 실행 기록 · 지시 · 도구 목록(접음).
    output/model_responses/<요청 열쇠>.json
                                LLM에 보낸 걸음마다 받은 답 하나(답 기록). 요청 열쇠 = 그 걸음에 보낸 대화 · 도구 목록 · 답 길이 상한의 해시이고,
                                같은 열쇠는 마지막에 받은 답으로 덮어쓴다. 어느 모델의 답인지 · 받은 시각 · 걸린 초 · 그 답을 받은 명령을 함께 적고, 키는 남기지 않는다.
    output/tool_results/<요청 열쇠>.json
                                (기록해 두는 도구가 있을 때만 — 확장의 recorded_tools) 그 걸음에서 그 도구들이 돌려준 결과(도구 결과 기록). 열쇠는 그 도구를
                                요청한 걸음의 요청 열쇠이고, 도구 호출 번호(id)마다 실행 기록 한 줄과 모델에게 돌려준 글을 적는다.

키가 없을 때(.env가 없거나 LLM_API_KEY가 비어 있을 때) — LLM에 보내지 않는다.
    - output/model_responses/에 답 기록이 있으면 걸음마다 보낼 요청의 열쇠로 그 기록에서 답을 꺼내 같은 실행을 다시 보인다. 도구는 실제로 돌리고,
      그 결과가 다음 걸음의 요청에 들어가므로 지시 · 도구 · 경보 · 도구가 돌려준 결과가 기록을 받을 때와 같아야 열쇠가 맞는다. 열쇠가 기록에 없는
      걸음에서는 짐작해 이어 가지 않고, 답이 기록된 명령을 알리며 그 걸음에서 멈춘다(stopped.reason no_record, 종료 코드 1). 답 기록은 늘리지 않는다.
      따로 받는 완성본이 이 길로 키 없이 돈다(완성본에 답 기록이 실려 있다).
    - 다만 기록해 두는 도구(로그인한 계정의 자료를 읽는 서버처럼, 다른 PC에서는 같은 결과가 나올 수 없는 도구 — 확장의 recorded_tools)는 돌리지 않고
      도구 결과 기록(output/tool_results/)에서 그때 돌려준 결과를 꺼내 쓴다. 실행 기록 · 터미널 · 결과 화면에 「영상 속 도구 결과」로 보인다.
      그 기록이 없으면 그 걸음에서 멈춘다(no_record).
    - 답 기록이 하나도 없으면 키를 넣는 법을 알리고 멈춘다(종료 코드 2).

확장(run.py가 main(extensions=[모듈, …])으로 넘길 때만 — 없으면 위 설명 그대로 돈다). 확장 모듈은 아래 이름 가운데 가진 것만 쓴다(자세한 뜻은 그 모듈 머리 설명):
    SETTINGS_KEYS               agent.json에서 더 읽을 설정 이름들
    add_arguments(parser)       명령줄에 더할 선택지
    start(args, agent)          돌리기 전에 한 번(무엇을 띄우거나 읽는다) — agent = 고른 에이전트 이름
    instructions()              지시 뒤에 붙여 모델에 보낼 글(없으면 '')
    tools()                     더할 도구 [(함수, 도구 설명, 어디서 온 도구인지)] — 도구 목록 · 실행 기록에 「어디서」가 함께 남는다
    result_files(trace)         그 실행의 결과의 형식 · 결과 코드 파일 (형식 파일, 코드 파일) — 없으면 None(그러면 app/features의 것)
    notes()                     그 실행 기록과 결과 화면에 남길 알림 목록
    recorded_tools()            키가 있을 때 결과를 기록해 두고, 키 없이 다시 보일 때는 돌리지 않고 그 기록을 쓰는 도구 이름들(위 「키가 없을 때」)
    finish()                    다 돌린 뒤 한 번(띄운 것을 끈다)
    SHOW                        {"도구 이름": 함수(record)} — 그 도구의 걸음을 터미널에 보이는 함수(사람에게 바로 묻는 도구처럼 이미 화면에 나온 글을 되풀이하지 않게). 없으면 두 줄 꼴
    COMMANDS                    {"명령": ("설명", 함수(args))} — 그 확장의 명령. 그 명령은 확장들의 start · finish를 거치지 않는다(필요한 것은 그 명령이 잇고 끈다 —
                                로그인 명령이 「먼저 로그인」으로 서버 연결에 막히지 않게)
    아래 넷은 결과 화면(app/ui/agent_page.py)이 쓴다. 없으면 넣은 값과 말을 받은 그대로 보인다.
    in_words(record, trace)     도구에 넣은 값을 사람이 읽을 줄로 푼 것 [[(이름, 글), …], …]
    reads()                     {"도구 이름": 읽기만 하는지(True · False · 표시 없음 None)} — 걸음 줄에서 읽기와 쓰기를 가른다
    made(trace)                 그 실행이 새로 만든 것 [(어느 서버, 이름, 여는 주소), …] — 화면 맨 위에서 바로 연다
    TALK                        {"도구 이름": 함수(record)} — 사람과 말을 주고받는 도구의 말 [(나인가, 글), …]을 「주고받은 말」에 잇는다
에이전트가 여럿인 랩은 main(agents={"이름": "폴더"})로 준다(값을 ("폴더", "화면에 보일 이름")으로 주면 결과 화면이 그 이름으로 부른다). 그러면 --agent <이름>으로 그 폴더의 instructions.md · agent.json · tools.py(없으면 자기 도구 없음)로 돈다.

멈추는 때(조용히 넘기지 않는다)
    - 도구 · 지시 · 설정 · 경보 · 답안지를 읽을 수 없으면 그 파일:줄과 까닭으로 멈춘다.
    - 모델이 목록에 없는 도구를 요청하면 실행하지 않고 그 사실을 결과로 돌려준다. 넣은 값의 꼴이 틀리거나 도구가 예외를 내면 프로그램을 멈추지 않고
      그 오류를 결과로 돌려준다. 셋 다 실행 기록에 상태(blocked · bad_arguments · error)로 남고 터미널 줄에도 보인다.
    - 모델의 답이 한 번의 답 길이 한도(MAX_TOKENS — 생각하는 몫까지 센다)에 닿아 잘리면(finish_reason length), 잘린 답과 도구 요청을 쓰지 않고
      그 걸음에서 멈춘다(stopped.reason truncated, 종료 코드 1 — 중계 오류처럼 남은 경보를 돌리지 않는다). 잘린 글을 결론으로 삼거나
      반쯤 적힌 도구 요청을 실행하지 않으려는 것이다.
    - 중계 오류는 키 없음 · 키가 틀림 · 키 예산 소진 · 허용되지 않은 모델 이름 · 주소 틀림 · 붐빔 · 콜드스타트 · 인증서 · 연결 실패로 가른다.
      연결 실패(닿지 못함 · 연결이 끊김)만 한 번 다시 보내고, 그 밖에는 바로 멈춘다. 멈춘 경보의 실행 기록에는 거기까지의 걸음과 멈춘 까닭이 남는다.
"""
from datetime import date, datetime, time as dtime
from pathlib import Path
import argparse
import ast
import csv
import hashlib
import http.client
import importlib
import importlib.util
import inspect
import io
import json
import os
import re
import ssl
import sys
import threading
import time
import traceback
import types
import typing
import ipaddress
import urllib.error
import urllib.parse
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
MAX_TOKENS = 16000           # 모델 한 번의 답 길이 상한 — 중계는 모델이 생각하는 몫까지 이 한도에 센다(한 번에 생각하는 몫만 3,000토큰을 넘기도 해 4,000이면 긴 답이 잘린다). 돈은 실제로 쓴 토큰만큼만 든다
TIMEOUT_S = 180              # 모델 한 번을 기다리는 시간 상한
RETRY_WAIT_S = 2             # 연결 실패 뒤 다시 보내기 전에 기다리는 초
WAIT_SAY_S = 60              # 답이 이만큼 늦을 때마다 기다리는 중이라고 한 줄 알린다
MAX_TURNS_LIMIT = 50         # agent.json의 max_turns가 넘을 수 없는 수 — 키 예산을 지킨다
MAX_RESULT = 100_000         # 도구 한 번이 LLM에게 돌려줄 수 있는 글자 수 — 한 번 보낸 글은 그 뒤 걸음마다 다시 읽으므로, 넘으면 보내지 않고 알린다
NAME_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}')
SECTION_ARGS = ('Args:', '인자:')
SECTION_HEADS = SECTION_ARGS + ('Returns:', 'Raises:', 'Yields:', 'Examples:', 'Example:', 'Note:', '돌려줌:', '예:')   # 설명은 이 절 제목 앞까지
STATUS_TAG = {'blocked': '실행하지 않은 요청 — 목록에 없는 도구', 'bad_arguments': '넣은 값 오류', 'error': '도구 오류'}
RESPONSES = 'output/model_responses'   # 답 기록 자리(머리 설명 「쓰는 파일」 · 「키가 없을 때」)
TOOL_RESULTS = 'output/tool_results'   # 기록해 두는 도구의 결과 자리(같은 두 절)
RUNNING = None               # 지금 도는 실행의 실행 기록 — 확장이 이번 실행에서 앞서 돌려준 도구 결과를 읽을 때 쓴다(스킬 프로그램에 그대로 넘기기)
NO_KEY_HINT = ''             # 키가 없고 답 기록도 없을 때 덧붙일 그 랩의 안내 한 줄(run.py가 main(no_key=)로 준다 — 예: 완성본 ZIP 이름)
_KEY = ''                    # 지금 쓰는 키 — 내보내는 모든 글에서 가린다(hide)
EXTENSIONS = []              # run.py가 main(extensions=)로 넘긴 확장 모듈(머리 설명 「확장」)
AGENTS = {}                  # 에이전트 이름 → 폴더 또는 (폴더, 화면에 보일 이름)(main(agents=)) — 없으면 app/features 한 에이전트
AGENT = None                 # 지금 고른 에이전트 이름(--agent) — None이면 기본 에이전트(app/features)
AGENT_LABEL = None           # 그 에이전트를 결과 화면에 보일 이름(예: 정비팀 에이전트) — 없으면 「<이름> 에이전트」
OWN_TOOLS_OPTIONAL = False   # 고른 에이전트에 tools.py가 없어도 되는가(기본 에이전트가 아닌 에이전트 — 자기 도구 없이 확장의 도구만 쓴다)


def ext_call(name, *args, default=None):
    """확장 모듈마다 그 이름의 함수가 있으면 불러 결과 목록을 돌려준다."""
    out = []
    for ext in EXTENSIONS:
        fn = getattr(ext, name, None)
        if callable(fn):
            out.append(fn(*args))
    return out if out else ([] if default is None else default)


def configure(root, files=None, columns=None, lead=None):
    """다른 자리에서 쓸 때만 부른다: 랩 폴더 · 파일 자리 · 경보 열 이름 · 경보 메시지 첫 줄을 바꾼다."""
    global ROOT, ALARM_LEAD
    ROOT = Path(root).resolve()
    FILES.update(files or {})
    COLUMNS.update(columns or {})
    if lead is not None:
        ALARM_LEAD = lead


class Stop(Exception):
    """무엇이 일어났는지 알리고 멈춘다(조용히 다른 길로 가지 않는다). trace = 멈춘 경보의 거기까지의 실행 기록, reason = 그 경보가 멈춘 까닭의 이름."""
    def __init__(self, message, code=1, reason='relay_error'):
        super().__init__(message)
        self.message, self.code, self.trace, self.reason = hide(message), code, None, reason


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
    text = re.sub(r'(?<![A-Za-z0-9])sk-[A-Za-z0-9_\-.]{4,}', 'sk-(키 가림)', text)   # 낱말 첫머리의 sk-만 — 실행 이름 ask-1f2e…의 「sk-」는 키가 아니다
    plain = str(ROOT)
    for root, sep in ((plain.replace('\\', '\\\\'), '\\\\'), (plain, os.sep), (ROOT.as_posix(), '/')):   # JSON 안(역슬래시 두 번) · 그대로 · / 꼴
        text = text.replace(root + sep, '').replace(root, '.')
    return text


def say(text=''):
    print(hide(text), flush=True)


def josa(word, pair):
    """낱말 뒤에 붙일 조사 하나 — pair는 받침이 있을 때 · 없을 때의 두 글자('이가' · '은는' · '을를'). 한글은 받침으로, 숫자 · 영문은 읽는 소리의 끝으로 가른다."""
    last = str(word).rstrip(' 」』)]\'"')[-1:]
    if '가' <= last <= '힣':
        has = (ord(last) - 0xAC00) % 28 != 0
    elif last.isdigit():
        has = last in '013678'
    else:
        has = last.lower() in 'lmnr' or str(word).rstrip(' 」』)]\'"').lower().endswith('ng')      # 영문은 끝소리 — L · M · N · R과 -ng(띵)에 받침이 있다
    return pair[0] if has else pair[1]


# ───────────── 연결 ─────────────
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # 프록시를 거치지 않는 연결(open_url)


def open_url(request, timeout):
    """urllib.request.urlopen과 같되, 이 PC 안(localhost · 127.0.0.0/8 · ::1)으로 가는 요청은 프록시를 거치지 않는다 — 학교 · 회사망의 프록시 설정(HTTP_PROXY · 윈도우 시스템 프록시)은
    로컬 주소까지 프록시로 보내(NO_PROXY가 없으면 127.0.0.1 · localhost도, 윈도우의 <local>은 점 없는 이름만 뺀다) 랩 DB · 이 PC의 서버에 닿지 못하게 한다.
    바깥(수업 중계 · 노션 · 구글)으로 가는 요청은 그 설정을 그대로 따른다."""
    url = request.full_url if isinstance(request, urllib.request.Request) else str(request)
    host = (urllib.parse.urlsplit(url).hostname or '').lower()
    try:
        local = host == 'localhost' or host.endswith('.localhost') or ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = False
    return (_DIRECT.open if local else urllib.request.urlopen)(request, timeout=timeout)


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
    """docstring → (설명, {인자: 뜻}, 설명 첫 줄 번호). 설명은 Args: 같은 절 제목 앞의 글 전체(문단은 빈 줄로 가른 채), 인자의 뜻은 Args: / 인자: 절에서 읽는다."""
    name = fn.__name__
    lines, line0 = _docstring(fn)
    if not lines or not any(x.strip() for x in lines):
        raise ToolFileError(fn.__code__.co_firstlineno, name, '함수 바로 아래에 설명 글(docstring)이 없습니다 — Args: 앞의 그 글이 LLM이 읽는 도구 설명입니다')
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
        raise ToolFileError(line0, name, '설명 글이 Args: 절로 바로 시작합니다 — 맨 앞 문단에 도구가 무엇을 하는지 한두 문장을 씁니다')
    args, section, entry_indent, current = {}, None, None, None
    for i, x in enumerate(lines):
        if not x.strip():
            continue
        if not x[0].isspace():                       # 들여 쓰지 않은 줄 — 절 제목(…:)이거나 본문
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
                raise ToolFileError(line0 + i, name, f'Args: 절의 줄을 읽지 못했습니다: 「{x.strip()}」 — 「인자 이름: 뜻」 꼴로 씁니다')
            current = m.group(1)
            if current in args:
                raise ToolFileError(line0 + i, name, f'Args: 절에 {current}{josa(current, "이가")} 두 번 있습니다')
            args[current] = m.group(3).strip()
        elif indent > entry_indent and current:
            args[current] = (args[current] + ' ' + x.strip()).strip()
        else:
            raise ToolFileError(line0 + i, name, f'Args: 절의 들여쓰기가 맞지 않습니다: 「{x.strip()}」')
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
    raise ToolFileError(line, name, f'인자 {arg}의 꼴 {getattr(hint, "__name__", hint)}{josa(getattr(hint, "__name__", hint), "은는")} 도구 설명으로 바꿀 수 없습니다 — '
                                    'str · int · float · bool · list[...] · dict · Literal[...] · 「꼴 | None」 가운데 하나로 씁니다')


def describe(fn):
    """학생 함수 하나 → 모델이 받는 도구 설명(OpenAI 도구 꼴)."""
    name, line = fn.__name__, fn.__code__.co_firstlineno
    if not NAME_RE.fullmatch(name):
        raise ToolFileError(line, name, '도구 이름은 영문 · 숫자 · _만, 64자까지 씁니다(LLM 서버가 다른 글자를 받지 않는다)')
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
            raise ToolFileError(line, name, f'인자 이름 {arg}{josa(arg, "은는")} 영문 · 숫자 · _만 씁니다')
        if arg not in hints:
            raise ToolFileError(line, name, f'인자 {arg}에 타입 힌트가 없습니다 — 「{arg}: str」처럼 꼴을 적습니다')
        if not docs.get(arg):
            raise ToolFileError(doc_line, name, f'설명 글의 Args: 절에 인자 {arg}의 뜻이 없습니다 — 「{arg}: 뜻」 한 줄을 더합니다')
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
                raise ToolFileError(line, name, f'인자 {arg}의 기본값 {p.default!r}{josa(repr(p.default), "은는")} 글 · 숫자 · 목록 같은 값이어야 합니다')
            schema['default'] = p.default
        properties[arg] = schema
    extra = sorted(set(docs) - set(signature.parameters))
    if extra:
        raise ToolFileError(doc_line, name, f'Args: 절의 {", ".join(extra)}{josa(extra[-1], "은는")} 함수에 없는 인자입니다')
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
    return load_file(FILES[key])


def load_file(relative):
    """랩 폴더 기준 파이썬 파일 하나를 새로 읽는다(app.features.tools처럼 모듈 이름으로 읽을 수 있는 자리는 그 이름으로,
    app/features/skills/<이름>/result.py처럼 이름이 될 수 없는 자리는 파일 자리로). 파일이 깨졌으면 그 줄로 멈춘다."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    parts = relative[:-3].split('/')
    dotted = all(p.isidentifier() for p in parts)
    name = '.'.join(parts) if dotted else 'labfile_' + re.sub(r'\W', '_', relative[:-3])
    sys.modules.pop(name, None)
    try:
        if dotted:
            return importlib.import_module(name)
        spec = importlib.util.spec_from_file_location(name, ROOT / relative)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module
    except SyntaxError as exc:
        raise Stop(f'{relative}:{exc.lineno} — 파이썬 문법이 맞지 않습니다: {exc.msg}')
    except Exception as exc:
        raise Stop(f'{where(exc)} — {relative}{josa(relative, "을를")} 읽다가 멈췄습니다: {type(exc).__name__}: {exc}')


def load_tools():
    """(이름 → 함수, 도구 설명 목록 — 파일에 적힌 차례). 이 파일에서 정의한 공개 함수 하나가 도구 하나다."""
    if not path('tools').is_file():
        if OWN_TOOLS_OPTIONAL:                       # 자기 도구 없이 확장의 도구(스킬 펼치기 · 연결한 서버의 도구)만 쓰는 에이전트
            return {}, []
        raise Stop(f'{FILES["tools"]}{josa(FILES["tools"], "이가")} 없습니다 — 받은 ZIP의 빈 파일을 지우지 않습니다.')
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


# ───────────── 지시 · 설정 · 경보 · 답안지 ─────────────
def read_text(key):
    if not path(key).is_file():
        raise Stop(f'{FILES[key]}{josa(FILES[key], "이가")} 없습니다 — 받은 ZIP의 빈 파일을 지우지 않습니다.')
    return path(key).read_text(encoding='utf-8-sig')


def read_json(key):
    try:
        return json.loads(read_text(key))
    except json.JSONDecodeError as exc:
        raise Stop(f'{FILES[key]}:{exc.lineno} — JSON 꼴이 아닙니다: {exc.msg}')


def load_format(relative=None):
    """결과의 형식(result_fields.json — relative를 주면 그 자리의 파일) → ([(이름, 거기에 적는 것)], [메모]) — 파일이 없거나 이름이 하나도 없으면 None.
    지시 뒤에 붙여 모델에 보내는 글(load_instructions)과 결과를 견주는 검사(fill_result)가 이 한 곳을 읽는다."""
    relative = relative or FILES['result_fields']
    p = ROOT / relative
    if not p.is_file():
        return None
    try:
        value = json.loads(p.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as exc:
        raise Stop(f'{relative}:{exc.lineno} — JSON 꼴이 아닙니다: {exc.msg}')
    if not isinstance(value, dict):
        raise Stop(f'{relative}{josa(relative, "은는")} {{"이름": "거기에 적는 것"}} 꼴이어야 합니다.')
    fields = [(k, v) for k, v in value.items() if not k.startswith('_')]
    return (fields, [v for k, v in value.items() if k.startswith('_')]) if fields else None


def format_text(form, relative):
    """결과의 형식을 모델에 보내는 글 — 지시 뒤(load_instructions)에도, 그 형식을 가진 확장이 돌려주는 글에도 같은 꼴로 붙는다."""
    fields, notes = form
    memo = ' '.join(n.strip() for n in notes if isinstance(n, str) and n.strip())      # 메모는 이름 목록 밖의 문장으로 — 목록 줄로 섞이면 모델이 메모를 맨 위 이름으로 읽는다
    return (f'## 결과의 형식 ({relative})\n'
            + (memo + '\n' if memo else '')
            + '마지막 답은 아래 이름을 모두 맨 위에 둔 JSON 객체 하나로 낸다 — 다른 이름으로 한 번 더 감싸지 않는다. JSON 앞뒤에 다른 글은 적지 않는다. 이름은 큰따옴표까지 글자 그대로 쓰고, 이름마다 옆에 적힌 것을 적는다.\n'
            + ''.join(f'- {json.dumps(k, ensure_ascii=False)}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}\n' for k, v in fields)).rstrip('\n')      # 이름은 JSON 꼴로 보인다 — 「원인」으로 적어 보내면 모델이 낫표를 흉내 내 JSON이 깨질 때가 있다


def load_instructions():
    """지시(instructions.md, 주석 뺌) — 결과의 형식이 있으면 그 이름과 한 줄 설명을 지시 뒤에 붙인다. 도구 설명 글을 이 코드가 도구 목록으로 보내듯,
    형식도 이 코드가 모델에 보낸다(모델은 파일을 읽지 못한다 — 지시에 파일 이름만 적으면 모델은 이름을 지어낸다). 확장이 있으면 그 글을 맨 뒤에 붙인다."""
    text = re.sub(r'<!--.*?-->', '', read_text('instructions'), flags=re.S).strip()
    if not text:
        raise Stop(f'{FILES["instructions"]}에 지시가 아직 없습니다 — 에이전트가 매번 받을 지시를 먼저 씁니다.')
    form = load_format()
    if form:
        text += '\n\n' + format_text(form, FILES['result_fields'])
    for extra in ext_call('instructions'):
        if extra and extra.strip():
            text += '\n\n' + extra.strip()
    return text


def read_settings():
    """설정(agent.json) 전체 — 읽는 이름은 max_turns와 확장이 더한 이름(SETTINGS_KEYS)이다. 모르는 이름이 있으면 멈춘다."""
    value = read_json('settings')
    if not isinstance(value, dict):
        raise Stop(f'{FILES["settings"]}{josa(FILES["settings"], "은는")} {{"max_turns": 10}} 같은 JSON 객체여야 합니다.')
    known = ['max_turns'] + [k for ext in EXTENSIONS for k in getattr(ext, 'SETTINGS_KEYS', ())]
    unknown = [k for k in value if k not in known and not k.startswith('_')]
    if unknown:
        which = 'max_turns 하나' if len(known) == 1 else ' · '.join(known)
        raise Stop(f'{FILES["settings"]}의 {", ".join(unknown)}{josa(unknown[-1], "은는")} 읽지 않는 설정입니다 — 읽는 설정은 {which}입니다(_로 시작하는 이름은 메모).')
    return value


def load_settings():
    value = read_settings()
    turns = value.get('max_turns')
    if turns is None:
        raise Stop(f'{FILES["settings"]}의 max_turns(걸음 한도 — 한 일에서 LLM을 부르는 횟수의 한도)가 아직 비어 있습니다.')
    if not isinstance(turns, int) or isinstance(turns, bool) or not 1 <= turns <= MAX_TURNS_LIMIT:
        raise Stop(f'{FILES["settings"]}의 max_turns는 1부터 {MAX_TURNS_LIMIT}까지의 정수여야 합니다(지금 {turns!r}).')
    return turns


def read_rows(key):
    """CSV → (열 이름, [(파일 줄, dict)]). # 줄 · 빈 줄은 건너뛰고 값 앞뒤 공백을 정리한다. 파일이 없으면 (None, [])."""
    return rows_of(FILES[key])


def rows_of(relative):
    """랩 폴더 기준 CSV 하나 → read_rows와 같은 꼴(답안지처럼 run.py · 확장이 자리를 정하는 표도 같은 규칙으로 읽는다)."""
    p = ROOT / relative
    if not p.is_file():
        return None, []
    kept = [(no, x) for no, x in enumerate(p.read_text(encoding='utf-8-sig').splitlines(), 1)
            if x.strip() and not x.lstrip().startswith('#')]
    if not kept:
        return [], []
    # 쉼표 뒤 빈칸 다음의 큰따옴표도 감싼 값으로 읽는다(「…, "쉼표가, 든 값"」 — AI가 자주 이렇게 쓰고, 값의 앞뒤 빈칸은 어차피 떼어 읽는다)
    reader = csv.DictReader(io.StringIO('\n'.join(x for _, x in kept)), skipinitialspace=True)
    rows = []
    for row in reader:
        line = kept[reader.line_num - 1][0]
        if None in row:
            # 넘친 값을 버리면 그 줄의 뒤 칸이 밀린 채 읽힌다 — 칸 수와 넘친 값을 대며 멈춘다(무엇 탓인지는 그 줄을 보면 안다)
            over = row[None]
            raise Stop(f'{relative}:{line} — 이 줄은 값이 {len(reader.fieldnames) + len(over)}칸인데 맨 윗줄의 열은 {len(reader.fieldnames)}개라 '
                       f'값이 제 칸에 들지 않습니다(넘친 값: {" · ".join(f"「{short(v, 40)}」" for v in over)}). '
                       '쉼표가 하나 더 들었거나, 쉼표가 든 값을 큰따옴표로 감싸지 않은 줄입니다.')
        rows.append((line, {k.strip(): (v or '').strip() for k, v in row.items()}))
    return [c.strip() for c in reader.fieldnames or []], rows


def load_alarms():
    columns, rows = read_rows('alarms')
    if columns is None:
        raise Stop(f'{FILES["alarms"]}{josa(FILES["alarms"], "이가")} 없습니다.')
    if COLUMNS['id'] not in columns:
        raise Stop(f'{FILES["alarms"]}에 경보 번호 열 {COLUMNS["id"]}{josa(COLUMNS["id"], "이가")} 없습니다(있는 열: {", ".join(columns) or "없음"}).')
    seen = {}
    for line, row in rows:
        ident = row[COLUMNS['id']]
        if not ident:
            raise Stop(f'{FILES["alarms"]}:{line} — 경보 번호({COLUMNS["id"]})가 비어 있습니다.')
        if ident in seen:
            raise Stop(f'{FILES["alarms"]}:{seen[ident]} · {line} — 경보 번호 {ident}{josa(ident, "이가")} 두 번 있습니다.')
        seen[ident] = line
    return columns, [{'id': row[COLUMNS['id']], 'fields': row, 'source': f'{FILES["alarms"]}:{line}'} for line, row in rows]


def load_expected():
    """경보 번호 → (답안지 한 줄 {열 이름: 값}, 파일:줄). 파일이 없거나 비었으면 빈 dict(답안지 없이 돈다 — 결과 화면이 그렇다고 알린다)."""
    columns, rows = read_rows('expected')
    if not columns:
        return {}
    key, out = columns[0], {}
    for line, row in rows:
        if row[key] in out:
            raise Stop(f'{out[row[key]][1]} · {line} — 경보 번호 {row[key]}의 답이 답안지에 두 줄입니다.')
        out[row[key]] = ({k: v for k, v in row.items() if k != key}, f'{FILES["expected"]}:{line}')
    return out


def alarm_message(alarm):
    """에이전트에게 맡기는 글(user 메시지). 경보는 그 줄의 열마다 한 줄, 다른 일(run.py · 확장의 명령이 만든 일)은 그 일이 가진 글 그대로."""
    if 'message' in alarm:
        return alarm['message']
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
        return '.env의 LLM 이름(LLM_MODEL)을 이 키로는 쓸 수 없습니다. .env.example에 적힌 LLM 이름과 같게 고칩니다'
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


def say_waiting(done, started):
    """답이 늦는 동안 WAIT_SAY_S초마다 한 줄 — 긴 답을 쓰는 몇 분 동안 화면이 그대로면 멈춘 줄 안다."""
    while not done.wait(WAIT_SAY_S):
        say(f'      … 아직 답을 기다리고 있습니다({round(time.monotonic() - started)}초째 — 답이 길면 몇 분 걸립니다)')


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
        started, done = time.monotonic(), threading.Event()
        threading.Thread(target=say_waiting, args=(done, started), daemon=True).start()
        try:
            with open_url(request, timeout=TIMEOUT_S) as response:
                raw = response.read()
            break
        except urllib.error.HTTPError as exc:
            raise Stop(f'LLM에 보내지 못했습니다(응답 {exc.code}): {relay_reason(exc.code, exc.read() or b"")}.')
        except (urllib.error.URLError, http.client.HTTPException, OSError) as exc:
            chain = list(_chain(exc))
            if any(isinstance(x, ssl.SSLCertVerificationError) for x in chain):
                raise Stop('중계 서버의 보안 인증서를 확인하지 못해 연결하지 않았습니다 — 학교 · 회사 인터넷이 암호화 연결을 중간에서 바꾸는 경우입니다. '
                           '다른 인터넷(휴대폰 테더링 등)으로 다시 실행하거나 강사에게 알립니다.')
            if any(isinstance(x, TimeoutError) for x in chain):
                raise Stop(f'LLM의 답이 {TIMEOUT_S}초 안에 오지 않았습니다. 중계가 깨어나는 중(콜드스타트)일 수 있으니 1분쯤 뒤 같은 명령을 다시 실행합니다.')
            why = chain[-1]
            if attempt == 1:
                say(f'  중계에 닿지 못했습니다({type(why).__name__}) — 한 번 더 보냅니다.')
                time.sleep(RETRY_WAIT_S)
                continue
            raise Stop(f'두 번 보냈지만 중계에 닿지 못했습니다({type(why).__name__}: {why}). 인터넷 연결과 .env의 접속 주소(OPENAI_BASE_URL)를 봅니다.')
        finally:
            done.set()
    seconds = round(time.monotonic() - started, 2)
    bad = f'중계가 알아볼 수 없는 답을 보냈습니다 — 「{hide(raw[:300].decode("utf-8", "replace"))}」. 강사에게 알립니다.'
    try:
        answer = json.loads(raw)
    except ValueError:
        raise Stop(bad)
    return reply_of(answer, bad, '중계가 보낸'), answer, seconds


def reply_of(answer, bad, who):
    """받은 답(OpenAI 꼴 JSON) → 모델의 메시지. 꼴이 틀리면 bad로, 도구 요청에 번호(id) · 이름이 없으면 who(어디서 온 답인지)와 함께 멈춘다."""
    try:
        message = answer['choices'][0]['message']
        calls = message.get('tool_calls') or []
        assert isinstance(calls, list)
    except (KeyError, IndexError, TypeError, AttributeError, AssertionError):
        raise Stop(bad)
    for call in calls:
        if not isinstance(call, dict) or not call.get('id') or not (call.get('function') or {}).get('name'):
            raise Stop(f'{who} 도구 요청에 번호(id)나 도구 이름이 없습니다 — 「{hide(json.dumps(call, ensure_ascii=False)[:300])}」. 강사에게 알립니다.')
    return message


# ───────────── 답 기록(머리 설명 「쓰는 파일」 · 「키가 없을 때」) ─────────────
def request_key(messages, specs):
    """요청 열쇠 — 한 걸음에 모델에게 보내는 것(대화 · 도구 목록 · 답 길이 상한)의 해시. 모델 이름은 넣지 않는다: 키 없이 다시 보일 때는
    .env가 없을 수 있고, 어느 모델의 답인지는 기록에 따로 적는다. 대화에 든 도구 결과는 hide를 지난 글이라 폴더 자리가 달라도 열쇠가 같다."""
    body = {'messages': messages, 'tools': specs or None, 'max_completion_tokens': MAX_TOKENS}
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:16]


def kept_answers():
    """이 폴더의 답 기록 파일들(없으면 빈 목록)."""
    folder = ROOT / RESPONSES
    return sorted(folder.glob('*.json')) if folder.is_dir() else []


def kept_commands():
    """답 기록이 있는 명령들(기록에 적힌 그 답을 받은 명령 — 키 없이 다시 볼 수 있는 실행)."""
    out = []
    for p in kept_answers():
        try:
            command = json.loads(p.read_text(encoding='utf-8')).get('command')
        except ValueError:
            continue
        if command and command not in out:
            out.append(command)
    return sorted(out)


def keep_answer(key, conf, answer, seconds):
    write_json(ROOT / RESPONSES / f'{key}.json', {'request_key': key, 'command': conf.get('command'), 'model': conf['LLM_MODEL'], 'response_model': answer.get('model'),
                                                  'received_at': datetime.now().astimezone().isoformat(timespec='seconds'),
                                                  'seconds': seconds, 'response': answer})


def kept_answer(key, step_no):
    """답 기록에서 이 요청의 답 → (받은 메시지, 답 전체, 그때 걸린 초). 없으면 그 걸음에서 멈춘다."""
    p = ROOT / RESPONSES / f'{key}.json'
    if not p.is_file():
        listed = kept_commands()
        raise Stop(f'걸음 {step_no}에 보낼 요청(열쇠 {key})이 이 폴더의 답 기록({RESPONSES}/)에 없어 멈춥니다 — 답을 기록할 때와 지시 · 도구 · 경보, '
                   '또는 도구가 돌려준 결과 가운데 달라진 것이 있거나, 기록해 두지 않은 명령입니다. 키가 없으면 답이 기록된 명령만 그대로 다시 볼 수 있습니다'
                   + (': ' + ' · '.join(f'python run.py {c}' for c in listed) if listed else '') + '.', reason='no_record')
    bad = f'답 기록 {RESPONSES}/{p.name}을 알아볼 수 없습니다 — 파일이 깨졌으면 그 파일을 지우고 키를 넣어 다시 돌립니다.'
    try:
        kept = json.loads(p.read_text(encoding='utf-8'))
        answer, seconds = kept['response'], kept['seconds']
    except (ValueError, KeyError, TypeError):
        raise Stop(bad, reason='no_record')
    return reply_of(answer, bad, f'답 기록 {RESPONSES}/{p.name}의'), answer, seconds


def ask(conf, messages, specs, step):
    """한 걸음의 모델 답. 키가 있으면 LLM에 보내고 받은 답을 기록하며, 키가 없으면 답 기록에서 같은 요청의 답을 꺼낸다.
    그 걸음의 요청 열쇠를 실행 기록의 걸음(step['request_key'])에 적는다 — 어느 답 기록이 어느 걸음의 것인지 따라갈 수 있게."""
    key = step['request_key'] = request_key(messages, specs)
    if conf['answers'] == 'kept':
        return kept_answer(key, step['step'])
    reply, answer, seconds = call_model(conf, messages, specs)
    keep_answer(key, conf, answer, seconds)
    return reply, answer, seconds


def keep_tool_results(step, conf, kept):
    """기록해 두는 도구가 이 걸음에서 돌려준 결과를 도구 결과 기록에 쓴다 — kept = [(도구 호출, 실행 기록 한 줄, 모델에게 돌려준 글)]."""
    write_json(ROOT / TOOL_RESULTS / f'{step["request_key"]}.json',
               {'request_key': step['request_key'], 'command': conf.get('command'),
                'results': {call['id']: {'tool': call['function']['name'], 'arguments': call['function'].get('arguments') or '',
                                         'record': record, 'content': content} for call, record, content in kept}})


def replay_tool(call, step):
    """키 없이 다시 보일 때, 기록해 두는 도구 하나의 결과를 도구 결과 기록에서 꺼낸다 → (실행 기록 한 줄, 모델에게 돌려줄 글). 없으면 그 걸음에서 멈춘다."""
    name, p = call['function']['name'], ROOT / TOOL_RESULTS / f'{step["request_key"]}.json'
    missing = (f'걸음 {step["step"]}에서 {name} 도구가 영상에서 돌려준 결과가 도구 결과 기록({TOOL_RESULTS}/{p.name})에 없어 멈춥니다 — '
               '이 도구는 다른 PC에서 같은 결과가 나오지 않아 기록에서만 꺼내 보입니다. 키가 있는 PC에서 그 명령을 다시 돌려 기록을 남깁니다.')
    if not p.is_file():
        raise Stop(missing, reason='no_record')
    try:
        kept = json.loads(p.read_text(encoding='utf-8'))['results'].get(call['id'])
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(f'도구 결과 기록 {TOOL_RESULTS}/{p.name}을 알아볼 수 없습니다 — 파일이 깨졌으면 지우고 키를 넣어 다시 돌립니다.', reason='no_record')
    if kept is None:
        raise Stop(missing, reason='no_record')
    if kept.get('tool') != name or kept.get('arguments') != (call['function'].get('arguments') or ''):
        raise Stop(f'도구 결과 기록 {TOOL_RESULTS}/{p.name}의 호출 {call["id"]}이 답 기록의 도구 요청과 다릅니다 — 두 기록을 함께 다시 받습니다.', reason='no_record')
    return kept['record'] | {'replayed': True}, kept['content']


# ───────────── 도구 한 번 실행 ─────────────
def _broken_json(value):
    """목록 · 객체를 글로 감싸 보냈는데 그 글이 JSON으로 풀리지 않으면, 어디서 깨졌는지 — 자리를 모르면 LLM이 같은 글을 되풀이해 보낸다."""
    if isinstance(value, str) and value.lstrip()[:1] in ('[', '{'):
        try:
            json.loads(value)
        except json.JSONDecodeError as exc:
            return f'. 글로 감싸 보낸 JSON이 {exc.pos}번째 글자에서 깨졌습니다({exc.msg}) — 그 앞뒤: {value[max(0, exc.pos - 40):exc.pos]}⟦여기⟧{value[exc.pos:exc.pos + 20]}'
    return ''


def _type_error(value, schema, name):
    if value is None:
        return None if 'null' in (schema.get('type') if isinstance(schema.get('type'), list) else [schema.get('type')]) or None in schema.get('enum', ())             else f'{name}에 값이 없습니다(null)'
    if 'enum' in schema and value not in schema['enum']:
        return f'{name}{josa(name, "은는")} {schema["enum"]} 가운데 하나여야 합니다(받은 값 {json.dumps(value, ensure_ascii=False)[:80]})'
    kind = schema.get('type')
    if isinstance(kind, list):                       # [꼴, 'null'] — 값이 있으면 앞의 꼴로 본다
        kind = next((k for k in kind if k != 'null'), None)
    checks = {'string': lambda v: isinstance(v, str), 'boolean': lambda v: isinstance(v, bool),
              'integer': lambda v: isinstance(v, int) and not isinstance(v, bool),
              'number': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
              'object': lambda v: isinstance(v, dict), 'array': lambda v: isinstance(v, list)}
    if kind in checks and not checks[kind](value):
        return f'{name}{josa(name, "은는")} {kind} 꼴이어야 합니다(받은 값 {json.dumps(value, ensure_ascii=False)[:80]})' + (_broken_json(value) if kind in ('array', 'object') else '')
    if kind == 'array' and 'items' in schema:
        for i, item in enumerate(value):
            problem = _type_error(item, schema['items'], f'{name}[{i}]')
            if problem:
                return problem
    return None


def unwrapped(args, parameters):
    """목록 · 객체를 받는 칸에 그 값을 JSON 글로 감싸 넣었으면 풀어서 돌려준다 — 큰 값을 넣을 때 LLM이 자주 하는 꼴이다.
    풀어서 그 칸의 꼴과 맞는 것만 바꾸고, 나머지는 받은 그대로 두어 argument_problem이 짚는다."""
    out = dict(args)
    for key, value in args.items():
        kind = parameters['properties'].get(key, {}).get('type')
        want = {'array': list, 'object': dict}.get(next((k for k in kind if k != 'null'), None) if isinstance(kind, list) else kind)
        if want and isinstance(value, str):
            try:
                opened = json.loads(value)
            except ValueError:
                continue
            if isinstance(opened, want):
                out[key] = opened
    return out


def argument_problem(args, parameters):
    """넣은 값을 도구 설명과 견준다 — 문제가 없으면 None."""
    if not isinstance(args, dict):
        return '넣은 값은 {"인자 이름": 값} 꼴의 객체여야 합니다'
    missing = [k for k in parameters['required'] if k not in args]
    unknown = [k for k in args if k not in parameters['properties']]
    problems = ([f'꼭 넣어야 하는 값 {", ".join(missing)}{josa(missing[-1], "이가")} 없습니다'] if missing else []) + \
               ([f'{", ".join(unknown)}{josa(unknown[-1], "은는")} 이 도구에 없는 인자입니다'] if unknown else [])
    problems += [p for k, v in args.items() if k in parameters['properties'] for p in [_type_error(v, parameters['properties'][k], k)] if p]
    return '; '.join(problems) or None


def _iso(o):
    """도구가 돌려준 값 속 날짜 · 시각(datetime · date · time)은 ISO 글로 — 다른 SDK도 도구 결과를 글로 바꿔 모델에 넘긴다. 그 밖의 값은 바꾸지 않고 오류로 알린다."""
    if isinstance(o, (datetime, date, dtime)):
        return o.isoformat()
    raise TypeError(f'{type(o).__name__} 값은 글로 바꿀 수 없습니다')


def run_tool(call, functions, specs_by_name):
    """모델이 요청한 도구 호출 하나 → (실행 기록 한 줄, 모델에게 돌려줄 글). 무슨 일이 있어도 프로그램을 멈추지 않는다."""
    name, raw_args = call['function']['name'], call['function'].get('arguments') or ''
    try:                                             # 넣은 값은 JSON 글로 온다 — 풀리면 푼 값을, 안 풀리면 받은 글 그대로 기록한다
        args, broken = (json.loads(raw_args) if raw_args.strip() else {}), None
    except json.JSONDecodeError as exc:
        args, broken = raw_args, f'넣은 값이 JSON 꼴이 아닙니다({exc.msg})'
    record = {'tool': name, 'arguments': args, 'status': None, 'result': None, 'seconds': 0}
    if name not in functions:
        record['status'] = 'blocked'
        record['result'] = f'[실행하지 않음] {name}{josa(name, "은는")} 이 에이전트의 도구 목록에 없어 실행하지 않았습니다. 쓸 수 있는 도구: {", ".join(functions) or "없음"}.'
        return record, record['result']
    parameters = specs_by_name[name]['function']['parameters']
    if isinstance(args, dict):
        args = record['arguments'] = unwrapped(args, parameters)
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
        value = value if isinstance(value, str) else json.loads(json.dumps(value, ensure_ascii=False, default=_iso))
        content = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        record['status'] = 'error'
        record['result'] = f'[도구 오류] {name} 도구가 돌려준 값을 글로 바꾸지 못했습니다 — {exc}. 도구는 글이나 dict · list · 숫자(날짜 · 시각 포함)를 돌려줘야 합니다.'
        return record, record['result']
    if len(content) > MAX_RESULT:
        record['status'] = 'error'
        record['result'] = (f'[도구 오류] {name} 도구가 돌려준 글이 {len(content):,}자라 LLM에게 보내지 않았습니다(한 번에 {MAX_RESULT:,}자까지). '
                            '볼 대상이나 구간을 줄여 부르고, 그래도 길면 평균처럼 줄인 값을 돌려주게 도구를 고칩니다.')
        return record, record['result']
    record['status'], record['result'] = 'ok', value
    return record, hide(content) if content != '' else f'[빈 결과] {name} 도구가 빈 글을 돌려줬습니다.'


# ───────────── 에이전트 루프 ─────────────
def run_agent(alarm, setup, conf):
    """경보 한 건을 에이전트에게 맡긴다. 다음에 무엇을 할지는 모델이 정하고, 이 함수(실행하는 부분)는 루프를 돌린다."""
    trace = new_trace(alarm, setup, conf)
    messages = [{'role': 'system', 'content': setup['instructions']}, {'role': 'user', 'content': alarm_message(alarm)}]
    if run_turn(trace, messages, setup, conf, {'sent': 0}):
        trace['final_answer'] = trace['steps'][-1]['received']['text'] or ''
        return finish(trace, 'answered', f'LLM이 도구 요청 없이 답해 끝났습니다(걸음 {len(trace["steps"])}).')
    return finish(trace, 'max_turns', f'걸음 한도 {setup["max_turns"]}에 닿아 멈췄습니다 — 마지막 걸음에서 요청한 도구는 실행했지만 '
                                      '그 결과를 LLM에게 다시 보내지 않아 마지막 답이 없습니다. ' + more_turns())


def run_turn(trace, messages, setup, conf, state):
    """대화(messages)의 마지막 말에 대해 모델이 도구 요청 없이 답할 때까지, 걸음 한도(max_turns)만큼 루프를 돌린다 — 답했으면 True, 한도에 닿았으면 False.
    걸음은 trace에 이어 붙는다(대화에서는 말마다 이 함수를 다시 부른다). state['sent'] = 앞 걸음까지 보낸 메시지 수 — 기록에는 새로 더해 보낸 것만 남긴다."""
    global RUNNING
    RUNNING = trace
    by_name = {s['function']['name']: s for s in setup['specs']}
    recorded = setup.get('recorded', set())
    first = len(trace['steps']) + 1

    for step_no in range(first, first + setup['max_turns']):
        # 1. 지시 + 경보 + 도구 목록(둘째 걸음부터는 앞 걸음의 결과까지)을 묶어 모델에게 보낸다
        step = {'step': step_no, 'sent': {'message_count': len(messages), 'new_messages': messages[state['sent']:], 'tools': list(by_name)}}
        trace['steps'].append(step)
        state['sent'] = len(messages)
        try:
            reply, answer, seconds = ask(conf, messages, setup['specs'], step)
        except Stop as stop:
            stop.trace = finish(trace, stop.reason, stop.message)
            raise

        # 2. 모델이 「이 도구를 이 값으로 불러 줘」라고 답한다(또는 도구 없이 답한다)
        calls = reply.get('tool_calls') or []
        step['received'] = {'text': reply.get('content'), 'finish_reason': answer['choices'][0].get('finish_reason'),
                            'tool_calls': [{'id': c['id'], 'tool': c['function']['name'], 'arguments': c['function'].get('arguments')} for c in calls],
                            'response_model': answer.get('model')}
        usage = answer.get('usage') or {}
        step['tokens'] = {'input': usage.get('prompt_tokens'), 'output': usage.get('completion_tokens'),
                          'reasoning': (usage.get('completion_tokens_details') or {}).get('reasoning_tokens')}   # 출력 가운데 생각한 몫
        step['model_seconds'] = seconds
        if step['received']['finish_reason'] == 'length':   # 길이 한도에서 잘린 답 — 쓰지 않고 중계 오류처럼 멈춘다(종료 코드 1)
            stop = Stop(f'LLM의 답이 한 번의 답 길이 한도({MAX_TOKENS:,}토큰 — 생각하는 몫까지 센다)에 닿아 잘렸습니다. '
                        '잘린 답과 도구 요청은 쓰지 않고 멈춥니다 — 강사에게 알립니다.')
            stop.trace = finish(trace, 'truncated', stop.message)
            raise stop
        if not calls:
            return True                              # → 도구 요청 없이 답했다

        # 3. 실행하는 부분이 목록에 있는 그 함수를 실제로 돌린다(목록에 없으면 돌리지 않고 그렇다고 돌려준다).
        #    기록해 두는 도구는 키가 있으면 돌리고 결과를 기록하며, 키 없이 다시 보일 때는 돌리지 않고 그 기록을 꺼낸다
        step['tool_runs'], results, kept = [], [], []
        for call in calls:
            name = call['function']['name']
            try:
                if name in recorded and conf['answers'] == 'kept':
                    record, content = replay_tool(call, step)
                else:
                    record, content = run_tool(call, setup['functions'], by_name)
            except Stop as stop:
                stop.trace = finish(trace, stop.reason, stop.message)
                raise
            if setup.get('origins', {}).get(record['tool']):     # 확장이 더한 도구 — 어디서 온 도구인지(스킬 · 연결한 서버)를 함께 남긴다
                record['origin'] = setup['origins'][record['tool']]
            if name in recorded and conf['answers'] == 'model':
                kept.append((call, record, content))
            step['tool_runs'].append(record)
            results.append({'role': 'tool', 'tool_call_id': call['id'], 'content': content})
            show_step(step_no, record)
        if kept:
            keep_tool_results(step, conf, kept)

        # 4. 모델의 요청과 그 결과를 대화에 붙인다 — 다음 걸음의 1에서 함께 다시 모델에게 간다
        messages.append({'role': 'assistant', 'content': reply.get('content') or None,
                         'tool_calls': [{'id': c['id'], 'type': 'function',
                                         'function': {'name': c['function']['name'], 'arguments': c['function'].get('arguments') or ''}} for c in calls]})
        messages.extend(results)
    return False                                     # 걸음 한도에 닿았다 — 마지막 걸음에서 요청한 도구의 결과는 모델에게 다시 가지 않는다


def new_trace(alarm, setup, conf):
    trace = {'run': alarm['run_name'], 'alarm': {'id': alarm['id'], 'source': alarm['source'], 'fields': alarm['fields']},
             'started_at': datetime.now().astimezone().isoformat(timespec='seconds'),
             'request': {'url_path': '/chat/completions', 'model': conf['LLM_MODEL'], 'answers': conf['answers'], 'max_completion_tokens': MAX_TOKENS,
                         'max_turns': setup['max_turns'], 'instructions_file': FILES['instructions'],
                         'tools_removed': setup['removed'], 'tools': setup['specs']},
             'steps': [], 'final_answer': None, 'stopped': None, 'totals': None}
    for key in ('kind', 'title', 'expected'):         # 경보가 아닌 일(run.py · 확장의 명령이 만든 일) — 무엇을 맡겼는지와 견줄 답안지 줄
        if key in alarm:
            trace['alarm'][key] = alarm[key]
    if AGENT:
        trace['request']['agent'] = AGENT
        if AGENT_LABEL:
            trace['request']['agent_label'] = AGENT_LABEL
    if setup.get('origins'):
        trace['request']['tool_origins'] = setup['origins']
    if setup.get('notes'):
        trace['notes'] = setup['notes']
    return trace


def finish(trace, reason, text):
    steps = trace['steps']
    runs = [r for s in steps for r in s.get('tool_runs', [])]
    tokens = {k: [s['tokens'].get(k) for s in steps if 'tokens' in s] for k in ('input', 'output', 'reasoning')}
    trace['stopped'] = {'reason': reason, 'text': text}
    trace['totals'] = {'model_calls': sum(1 for s in steps if 'received' in s), 'tool_runs': len(runs),
                       'tool_runs_by_status': {k: n for k in ('ok', 'blocked', 'bad_arguments', 'error') if (n := sum(r['status'] == k for r in runs))},
                       'input_tokens': None if None in tokens['input'] else sum(tokens['input']),
                       'output_tokens': None if None in tokens['output'] else sum(tokens['output']),
                       'reasoning_tokens': None if None in tokens['reasoning'] or not tokens['reasoning'] else sum(tokens['reasoning']),
                       'seconds': round(sum(s.get('model_seconds', 0) + sum(r['seconds'] for r in s.get('tool_runs', [])) for s in steps), 2)}
    return trace


# ───────────── 터미널 ─────────────
def short(value, size=90):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = ' '.join(str(text).split())
    return text if len(text) <= size else text[:size - 1] + '…'


def brief(value, size=200):
    """도구가 돌려준 값을 터미널 두 줄 안쪽으로: 목록 · 표는 개수로, 객체는 이름=값으로(따옴표 · 괄호 없이) — 한 값짜리를 먼저, 목록 · 객체는
    개수로 뒤에 둔다(견준 결과 같은 짧은 값이 긴 값 뒤에 묻히지 않게). 다 보는 자리는 결과 화면이다."""
    if isinstance(value, list):
        return f'{len(value)}개' + (f' — 첫 번째 {short(value[0], size - 12)}' if value else '')
    if not isinstance(value, dict):
        return short(value, size)
    single = [f'{k}={short(v, 40)}' for k, v in value.items() if not isinstance(v, (list, dict))]
    parts = single + [f'{k} {len(v)}개' if isinstance(v, list) else f'{k}=…' for k, v in value.items() if isinstance(v, (list, dict))]
    text = ''
    for i, part in enumerate(parts):
        if len(text) + len(part) + 3 > size:
            return text + f' 외 {len(parts) - i}개'
        text += (' · ' if text else '') + part
    return text


def show_step(step_no, record):
    """도구 한 번을 두 줄로: 부른 도구와 넣은 값, 그 아래 돌려받은 것. 넣은 값은 결과 화면 걸음 줄과 같은 꼴(값만 · 로)이다.
    사람에게 바로 보이는 도구(확장의 SHOW — 퀴즈 문제를 내는 도구 같은)는 그 확장이 보인다 — 이미 화면에 나온 글을 걸음 줄로 되풀이하지 않게."""
    show = next((ext.SHOW[record['tool']] for ext in EXTENSIONS if record['tool'] in getattr(ext, 'SHOW', {})), None)
    if show and record['status'] == 'ok':
        return show(record)
    args, value = record['arguments'], record['result']
    shown = short(' · '.join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in args.values()) if isinstance(args, dict) else args, 90)
    say(f'  걸음 {step_no} · {record["tool"]}' + (f' — {shown}' if shown else ''))
    say('      → ' + ('영상 속 도구 결과 · ' if record.get('replayed') else '')
        + (short(value, 110) if record['status'] != 'ok' else brief(value)))   # 막힘 · 오류는 돌려준 글이 [실행하지 않음] · [도구 오류]로 시작한다


def tokens_text(t):
    if t['input_tokens'] is None or t['output_tokens'] is None:
        return '토큰 수는 중계가 주지 않음'
    thought = t.get('reasoning_tokens')
    return f'토큰 입력 {t["input_tokens"]:,} · 출력 {t["output_tokens"]:,}' + (f'(그 가운데 생각 {thought:,})' if thought is not None else '')


def plain(line):
    """답 한 줄을 터미널에 찍을 글로 — 터미널은 마크다운을 그리지 않으니 제목 #과 굵게 **를 뗀다."""
    return re.sub(r'\*\*(.+?)\*\*', r'\1', re.sub(r'^(\s*)#+\s*', r'\1', line))


def answer_lines(text):
    """마지막 답의 앞줄 미리보기: JSON 객체면 「이름: 값」 줄로, 글이면 제목 #과 굵게 **를 떼고 그대로."""
    try:
        value = json.loads(text)
    except ValueError:
        value = None
    if isinstance(value, dict):
        return [f'{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}' for k, v in value.items()]
    return [plain(x.strip()).strip() for x in text.splitlines() if x.strip().strip('#').strip()]


def show_end(trace):
    t = trace['totals']
    say(f'  끝 — {trace["stopped"]["text"]}')
    say(f'      LLM {t["model_calls"]}번 · 도구 {t["tool_runs"]}번 · {t["seconds"]}초 · {tokens_text(t)}')
    lines = answer_lines(trace['final_answer'] or '')
    for x in lines[:3]:
        say('  │ ' + short(x, 110))
    if len(lines) > 3:
        say(f'  │ … 나머지 {len(lines) - 3}줄은 결과 화면에')


# ───────────── 결과의 형식(app/features/result.py · result_fields.json이 있을 때만) ─────────────
FENCE = re.compile(r'\A\s*```[A-Za-z]*[ \t]*\n(.*?)\n[ \t]*```\s*\Z', re.S)
BOX = re.compile(r'^[ \t]*```[A-Za-z]*[ \t]*\n(.*?)\n[ \t]*```[ \t]*$', re.S | re.M)      # 답 글 사이의 울타리 상자 하나(object_in)


def unfence(text):
    """모델이 마지막 답 전체를 마크다운 코드 울타리(```json … ```) 하나로 감싸 내면 그 바깥 울타리만 벗긴다 — LLM이 형식에 맞춘 답을 자주 이렇게 낸다.
    다른 SDK의 출력 해석기도 같은 일을 한다. 울타리가 답 일부만 감싸거나 여럿이면 손대지 않는다(무엇이 결과인지 이 코드가 정하지 않는다)."""
    m = FENCE.match(text)
    return m.group(1) if m and '```' not in m.group(1) else text


def object_in(answer):
    """답에서 결과로 읽을 JSON → (값, 어디서 — '' 답 전체 · 'box' ```json 상자 · 'tail' 설명 뒤에 그대로 붙은 객체). 상자가 여럿이거나 읽을 것이 없으면 (None, '') — 무엇이 결과인지 이 코드가 정하지 않는다."""
    text = unfence(answer or '')
    boxes = [b for b in BOX.findall(text) if b.strip().startswith('{')]
    parts = [(text, '')] + ([(boxes[0], 'box')] if len(boxes) == 1 else [(text[m.start():], 'tail') for m in re.finditer(r'(?m)^\{', text)] if not boxes else [])
    for part, where_from in parts:
        try:
            value = json.loads(part)
        except json.JSONDecodeError:
            continue
        if not where_from or isinstance(value, dict):
            return value, where_from
    return None, ''


def fill_result(trace):
    """학생의 make_result(answer, tool_runs)를 부르고, 정해 둔 형식과 견줘 빠지거나 비었거나 형식에 없는 이름이 있으면 알린다.
    확장이 그 실행의 형식 · 결과 코드 자리를 주면(result_files) 그것을, 아니면 app/features의 것을 쓴다."""
    given = next((x for x in ext_call('result_files', trace) if x), None)
    form_file, code_file = given if given else (FILES['result_fields'], FILES['result_code'])
    form = load_format(form_file)
    fields = [k for k, _ in form[0]] if form else None
    may_be_empty = {k for k, told in form[0] if '빈 목록' in str(told)} if form else set()      # 「없으면 빈 목록」이라 적은 칸 — 빈 목록이 「없다」는 답이다
    has_code = bool(code_file) and (ROOT / code_file).is_file()
    if fields is None and not has_code:
        return
    problems, result = [], None
    answer = unfence(trace['final_answer'] or '')
    if not answer:
        problems.append('마지막 답이 없어 결과를 형식에 담지 않았습니다.')
    elif has_code:
        make = getattr(load_file(code_file), 'make_result', None)
        if not callable(make):
            raise Stop(f'{code_file}에 make_result(answer, tool_runs) 함수가 없습니다.')
        runs = [{'step': s['step']} | r for s in trace['steps'] for r in s.get('tool_runs', [])]
        try:
            result = make(answer, runs)
        except Exception as exc:
            problems.append(f'make_result가 멈췄습니다 — {type(exc).__name__}: {hide(exc)} ({where(exc)})')
    else:
        result, where_from = object_in(answer)
        if result is None:
            problems.append('마지막 답이 정해 둔 형식(JSON 객체)이 아닙니다.')
        elif where_from:      # 둘레의 글은 「모델의 마지막 답 그대로」에 남는다
            problems.append(f'마지막 답에 JSON 밖의 글이 함께 있어 JSON{" 상자" if where_from == "box" else ""}만 결과로 읽었습니다 — 형식에 없는 것을 따로 적으려면 그 칸을 형식에 더합니다.')
    if given and not code_file and (ROOT / FILES['result_code']).is_file():
        problems.append(f'{FILES["result_code"]}{josa(FILES["result_code"], "이가")} 있지만, 이 실행의 결과의 형식은 펼친 스킬의 것({form_file})이라 쓰지 않았습니다 — '
                        '결과를 그 형식에 담는 코드(result.py)를 쓰려면 그 스킬 폴더로 옮깁니다.')
    if result is not None and not isinstance(result, dict):
        problems.append(f'결과는 {{"이름": 값}} 꼴이어야 합니다(받은 것: {type(result).__name__}).')
        result = None
    wrap = None
    if result is not None and fields and not any(f in result for f in fields):
        wrap = next((k for k, v in result.items() if isinstance(v, dict) and any(f in v for f in fields)), None)
    if wrap is not None:      # 형식의 이름이 모두 다른 이름 아래에 있다 — 풀어서 쓰지 않고, 이름마다 「없습니다」 대신 고칠 곳 하나를 알린다
        who = f'{code_file}의 make_result가 돌려준 결과' if has_code else '마지막 답'
        problems.append(f'{who}에서 「{fields[0]}」 같은 이름이 「{wrap}」 아래에 한 겹 더 싸여 있어 화면에 담지 못했습니다. '
                        f'이름이 맨 바깥에 바로 오게 고칩니다(이 줄을 Codex에 붙여 고쳐 달라고 하면 됩니다).')
    elif result is not None and fields:
        problems += [f'「{f}」{josa(f, "이가")} 없습니다.' for f in fields if f not in result]
        problems += [f'「{f}」{josa(f, "이가")} 비어 있습니다.' for f in fields if f in result and result[f] in (None, '', [], {}) and not (result[f] == [] and f in may_be_empty)]
        problems += [f'「{f}」{josa(f, "은는")} {form_file}의 형식에 없는 이름입니다.' for f in result if f not in fields]
    trace['result'] = {'fields': fields, 'values': result, 'problems': problems}
    if given:
        trace['result']['format_file'] = form_file
    for p in problems:
        say(f'  [결과 형식] {p}')


# ───────────── 결과 화면에 쓰는 이름 ─────────────
def from_file(trace):
    return trace['alarm']['source'].startswith(FILES['alarms'])


# ───────────── 명령 ─────────────
def safe(text):
    return re.sub(r'[^A-Za-z0-9_.-]+', '-', text).strip('-')


def prepare(without):
    """도구 목록 — 에이전트 자기 도구(tools.py) 뒤에 확장이 더한 도구(어디서 온 도구인지와 함께). 같은 이름이 둘이면 멈춘다."""
    functions, specs = load_tools()
    origins = {}
    for added in ext_call('tools'):
        for fn, spec, origin in added:
            name = spec['function']['name']
            if name in functions:
                where_from = origins.get(name) or FILES['tools']
                raise Stop(f'도구 이름 {name}{josa(name, "이가")} 두 곳({where_from} · {origin})에 있습니다 — LLM이 어느 것을 부르는지 가를 수 없어 멈춥니다.')
            functions[name], origins[name] = fn, origin
            specs.append(spec)
    unknown = [w for w in without if w not in functions]
    if unknown:
        raise Stop(f'--without {", ".join(unknown)}: 도구 목록에 없는 이름입니다. 있는 도구: {", ".join(functions) or "없음"}.')
    setup = {'functions': {k: v for k, v in functions.items() if k not in without},
             'specs': [s for s in specs if s['function']['name'] not in without], 'all_specs': specs, 'removed': sorted(set(without))}
    if origins:
        setup['origins'] = origins
    recorded = {n for got in ext_call('recorded_tools') for n in (got or ()) if n in setup['functions']}
    if recorded:
        setup['recorded'] = recorded
    notes = [n for got in ext_call('notes') for n in (got or [])]
    if notes:
        setup['notes'] = notes
    return setup


def empty_tools(own, head='도구 목록이 비어 있습니다'):
    """도구가 하나도 없을 때 알릴 글 — 자기 도구 파일을 쓰는 에이전트면 그 파일(own), 자기 도구 없이 확장의 도구만 쓰는 에이전트면 그 확장의 도구가 드는 자리를 댄다."""
    if path('tools').is_file() or not OWN_TOOLS_OPTIONAL:
        return own
    places = []
    for ext in EXTENSIONS:
        if 'mcp_servers' in getattr(ext, 'SETTINGS_KEYS', ()):
            places.append(f'연결한 서버의 도구는 에이전트 설정({FILES["settings"]})의 허용 목록(enabled_tools)에 넣은 것만 듭니다')
        elif callable(getattr(ext, 'open_skill', None)) and getattr(ext, 'FOLDER', None):
            places.append(f'스킬은 {ext.FOLDER}/<스킬 이름>/SKILL.md가 있어야 듭니다')
    return f'{head} — 이 에이전트는 자기 도구 파일 없이 확장의 도구만 씁니다' + (' — ' + ' · '.join(places) if places else '') + '.'


def write_json(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(hide(json.dumps(value, ensure_ascii=False, indent=2)) + '\n', encoding='utf-8', newline='\n')


def command_tools(args):
    setup = prepare(args.without)
    if not setup['all_specs']:
        raise Stop(empty_tools(f'{FILES["tools"]}에 도구가 아직 없습니다 — 공개 함수 하나가 도구 하나입니다.'))
    text = json.dumps(setup['specs'], ensure_ascii=False, indent=2)
    write_json(ROOT / 'output/tools.json', setup['specs'])
    for note in setup.get('notes', []):
        say(note)
    say(f'LLM에게 보내는 도구 목록 그대로입니다(도구 {len(setup["specs"])}개' + (f', 뺀 도구 {", ".join(setup["removed"])}' if setup['removed'] else '') + ').')
    if setup.get('origins'):                         # 확장이 더한 도구가 있으면 도구마다 어디서 왔는지 먼저 한 줄씩
        width = max(len(s['function']['name']) for s in setup['specs'])
        for s in setup['specs']:
            name = s['function']['name']
            say(f'  {name:<{width}}  ' + (setup['origins'].get(name) or f'에이전트 안 도구({FILES["tools"]})'))
    say(text)
    say('같은 글: output/tools.json')
    return 0


def pick_alarms(args):
    if args.asset or args.at:
        if not (args.asset and args.at):
            raise Stop('--asset과 --at은 함께 씁니다(예: --asset HYD-01 --at 2026-11-24T02:00:00+09:00).')
        if args.targets:
            raise Stop('경보 번호와 --asset/--at은 함께 쓰지 않습니다 — 하나만 씁니다.')
        try:
            at = datetime.fromisoformat(args.at)
        except ValueError:
            raise Stop(f'--at {args.at}: 시각을 읽지 못했습니다 — 경보 파일의 시각과 같은 꼴(2026-11-24T02:00:00+09:00)로 씁니다.')
        columns, known = load_alarms()
        missing = [COLUMNS[k] for k in ('asset', 'time') if COLUMNS[k] not in columns]
        if missing:
            raise Stop(f'{FILES["alarms"]}에 {", ".join(missing)} 열이 없어 설비와 시각을 넣을 자리를 모릅니다.')
        sample = next((a['fields'][COLUMNS['time']] for a in known if a['fields'].get(COLUMNS['time'])), '')
        try:      # 시간대가 있는 시각과 없는 시각은 견줄 수 없다 — 도구가 경보 시각을 값의 잰 시각과 견주다 멈추지 않게 여기서 가른다
            aware = datetime.fromisoformat(sample).tzinfo is not None if sample else None
        except ValueError:
            aware = None
        if aware is not None and aware != (at.tzinfo is not None):
            raise Stop(f'--at {args.at}: {FILES["alarms"]}의 시각({sample})과 꼴이 다릅니다 — 끝의 시간대(+09:00 같은)를 경보 파일의 시각과 같게 씁니다.')
        ident = f'{args.asset}@{args.at}'
        return [{'id': ident, 'fields': {COLUMNS['id']: ident, COLUMNS['asset']: args.asset, COLUMNS['time']: args.at},
                 'source': '직접 고른 설비 · 시각', 'run_name': 'at-' + safe(ident) + ('--without-' + '-'.join(sorted(args.without)) if args.without else '')}]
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
            raise Stop(f'경보 {", ".join(unknown)}{josa(unknown[-1], "은는")} {FILES["alarms"]}에 없습니다. 있는 번호: {", ".join(known)}.')
        chosen = [known[x] for x in dict.fromkeys(args.targets)]
    suffix = '--without-' + '-'.join(sorted(set(args.without))) if args.without else ''
    return [a | {'run_name': f'alarm-{safe(a["id"])}{suffix}'} for a in chosen]


def command_agent(args):
    return run_jobs(pick_alarms(args), args)


def begin(args):
    """맡기기 전 준비 — (도구 · 지시 · 걸음 한도를 담은 setup, 답안지, conf, 누가 답하는지). 키가 있으면 LLM에 보내고, 없으면 답 기록에서 꺼낸다."""
    global _KEY
    setup = prepare(args.without)
    if not setup['all_specs']:                       # 도구 없이 부르면 모델은 읽을 것 없이 답만 지어 돈만 든다 — 부르기 전에 멈춘다
        raise Stop(empty_tools(f'{FILES["tools"]}에 도구가 아직 없어 LLM을 부르지 않았습니다 — 공개 함수 하나가 도구 하나입니다.', '도구 목록이 비어 있어 LLM을 부르지 않았습니다'))
    setup |= {'instructions': load_instructions(), 'max_turns': load_settings()}
    expected = load_expected()
    conf = settings_env()
    _KEY = conf['LLM_API_KEY']
    if _KEY:
        empty = [n for n in ENV_NAMES if not conf[n]]
        if empty:
            raise Stop(f'.env의 {", ".join(empty)} 값이 비어 있습니다. .env.example에 적힌 그 줄을 .env에 그대로 옮겨 적습니다.')
        conf['answers'], who = 'model', 'LLM'
    else:
        kept = kept_answers()
        if not kept:
            raise Stop('키가 없어 LLM을 부르지 않았습니다(.env가 없거나 LLM_API_KEY가 비어 있음).\n'
                       '.env.example을 복사해 이름을 .env로 바꾸고, LLM_API_KEY= 뒤에 받은 키를 붙여 넣어 저장한 뒤 같은 명령을 다시 실행합니다.'
                       + (f'\n{NO_KEY_HINT}' if NO_KEY_HINT else ''), 2)
        models = []
        for p in kept:
            try:
                model = json.loads(p.read_text(encoding='utf-8'))['model']
            except (ValueError, KeyError, TypeError):
                raise Stop(f'답 기록 {RESPONSES}/{p.name}을 알아볼 수 없습니다 — 파일이 깨졌으면 그 파일을 지우고 키를 넣어 다시 돌립니다.')
            models += [model] if model not in models else []
        conf['LLM_MODEL'], conf['answers'] = ' · '.join(models), 'kept'
        who = 'LLM의 답 기록'
        say(f'키가 없어 LLM에 보내지 않고, 이 폴더의 답 기록({RESPONSES}/ — {len(kept)}개)에서 같은 요청의 답을 꺼내 다시 보입니다. 도구는 실제로 돌립니다'
            + ('(' + ' · '.join(sorted(setup['recorded'])) + '는 영상 속 결과로).' if setup.get('recorded') else '.'))
    for note in setup.get('notes', []):
        say(note)
    return setup, expected, conf, who


def write_page(shown, setup, conf, expected, notes, args):
    """결과 화면(output/result.html)을 쓴다 — 처음 쓸 때만 브라우저로 연다."""
    out = ROOT / 'output/result.html'
    first = not out.exists()
    from app.ui import agent_page          # 결과 화면은 app/ui/agent_page.py가 그린다
    out.write_text(agent_page.page(shown, setup, conf, expected, notes), encoding='utf-8', newline='\n')
    say('결과 화면: output/result.html' + ('' if first else ' — 열린 화면에서 F5로 새로 고침합니다.'))
    say('실행 기록: output/trace/')
    if first and not args.no_open:
        webbrowser.open(out.as_uri())


def run_jobs(alarms, args):
    """맡길 일(경보, 또는 run.py · 확장의 명령이 만든 일 — {'id', 'source', 'fields', 'run_name'}에 'message' · 'title' · 'command' · 'expected')을 차례로
    에이전트에게 맡기고 실행 기록 · 결과 화면을 쓴다. 돌려주는 값은 종료 코드."""
    setup, expected, conf, who = begin(args)
    traces, notes, failed = [], [], None
    for alarm in alarms:
        fields = alarm['fields']
        if 'command' in alarm:                       # 경보가 아닌 일 — 그 일을 만든 명령이 적어 준 명령 글
            conf['command'] = alarm['command']
        else:
            conf['command'] = ' '.join(['agent', alarm['id']] if from_file({'alarm': alarm}) else
                                       ['agent', '--asset', fields[COLUMNS['asset']], '--at', fields[COLUMNS['time']]])
        conf['command'] += ''.join(f' --without {w}' for w in setup['removed']) + (f' --agent {AGENT}' if AGENT and '--agent' not in conf['command'] else '')
        label = alarm.get('title') or ('경보 ' + alarm['id'] if from_file({'alarm': alarm}) else alarm['source'] + ' ' + alarm['id'])
        say(label + (f' — {AGENT_LABEL or AGENT + " 에이전트"}' if AGENT else '') + f' — {who} · 도구 {len(setup["specs"])}개'
            + (f'(뺀 도구 {", ".join(setup["removed"])})' if setup['removed'] else '') + f' · 걸음 한도 {setup["max_turns"]}')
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
                notes.append(f'경보 {t["alarm"]["id"]}{josa(t["alarm"]["id"], "을를")} 도구를 다 붙여 돌린 실행 기록이 없어 나란히 견주지 못했습니다 — 먼저 python run.py agent {t["alarm"]["id"]}로 돌립니다.')
        shown.append(t)
    write_page(shown, setup, conf, expected, notes, args)
    return failed.code if failed else 0


CHAT_PROMPT = '나 > '


def chat_command(said):
    """대화를 다시 보일 명령 — 한 말을 차례대로 적는다(답 기록 · 도구 결과 기록에 「그 답을 받은 명령」으로 남는다)."""
    return 'chat ' + ' '.join(json.dumps(x, ensure_ascii=False) for x in said) + (f' --agent {AGENT}' if AGENT else '')


def next_line(given):
    """다음에 보낼 말 — 미리 적어 준 말이 있으면 그 차례대로, 없으면 터미널에서 한 줄 받는다. 빈 줄 · 입력 끝(Ctrl+Z, Ctrl+D) · Ctrl+C면 None(대화 끝)."""
    if given is not None:
        if not given:
            return None
        line = given.pop(0)
        say(CHAT_PROMPT + line)
        return line.strip() or None
    drop_typed()
    try:
        return input(CHAT_PROMPT).strip() or None
    except (EOFError, KeyboardInterrupt):
        say('')
        return None


def drop_typed():
    """LLM의 답을 기다리는 동안 친 글쇠를 버린다 — 남겨 두면 다음 입력 칸에 들어가, 무심코 한 번 더 누른 Enter가 대화를 끝내거나 퀴즈 문제를 넘긴다.
    사람이 치는 터미널일 때만 한다(파일 · 파이프로 넣은 글은 그대로 읽는다)."""
    if not sys.stdin.isatty():
        return
    try:
        import msvcrt
    except ImportError:                              # Windows 밖
        import termios
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
        return
    while msvcrt.kbhit():
        msvcrt.getwch()


def put_aside(run_name):
    """새 대화를 시작하기 전에 앞 대화의 실행 기록을 output/trace/earlier/에 차례 번호를 붙여 옮긴다 — 같은 이름으로 덮어 잃지 않게."""
    last = ROOT / 'output/trace' / f'{run_name}.json'
    if last.is_file():
        folder = last.parent / 'earlier'
        folder.mkdir(exist_ok=True)
        last.replace(folder / f'{run_name}--{len(list(folder.glob(run_name + "--*.json"))) + 1:02d}.json')


def command_chat(args):
    """사람의 말로 일을 맡기고 같은 대화에서 주고받는다(머리 설명 「명령」 chat). 말마다 run_turn을 부르고, 앞의 말과 답을 대화에 남겨 다음 말과 함께 보낸다.
    실행 기록 하나(output/trace/chat….json — 말마다 그때까지의 것을 써 두고, 앞 대화의 것은 earlier/로 옮긴다) · 결과 화면 하나로 남는다. 답을 받는 중에
    Ctrl+C를 누르면 앞말까지의 기록과 결과 화면을 남기고 끝낸다. 돌려주는 값은 종료 코드."""
    if args.asset or args.at:
        raise Stop('chat에는 --asset · --at을 쓰지 않습니다 — 할 말은 chat 뒤에 따옴표로 적거나, chat만 치고 한 줄씩 적습니다.')
    setup, expected, conf, who = begin(args)
    given = list(args.targets) if args.targets else None
    run_name = 'chat' + (f'--{safe(AGENT)}' if AGENT else '') + ('--without-' + '-'.join(setup['removed']) if setup['removed'] else '')
    say(f'대화' + (f' — {AGENT_LABEL or AGENT + " 에이전트"}' if AGENT else '') + f' — {who} · 도구 {len(setup["specs"])}개'
        + (f'(뺀 도구 {", ".join(setup["removed"])})' if setup['removed'] else '') + f' · 말 하나마다 걸음 한도 {setup["max_turns"]}')
    if given is None:
        say('에이전트에게 할 말을 적고 Enter를 누릅니다. 빈 줄에서 Enter를 누르면 대화를 끝냅니다.')
    messages, state, said, trace, failed, notes = [{'role': 'system', 'content': setup['instructions']}], {'sent': 0}, [], None, None, []
    while (line := next_line(given)) is not None:
        said.append(line)
        conf['command'] = chat_command(said)
        if trace is None:
            trace = new_trace({'id': 'chat', 'source': '대화', 'fields': {}, 'run_name': run_name, 'kind': 'chat',
                               'title': f'대화 「{short(line, 40)}」'}, setup, conf)
            trace['turns'] = []
            put_aside(run_name)
        messages.append({'role': 'user', 'content': line})
        first = len(trace['steps']) + 1
        try:
            answered = run_turn(trace, messages, setup, conf, state)
        except Stop as stop:
            failed = stop
            notes.append(stop.message)
            say('  ' + stop.message)
            break
        except KeyboardInterrupt:
            finish(trace, 'interrupted', f'말 {len(said)}의 답을 받는 중에 Ctrl+C로 멈췄습니다 — 그 앞까지 주고받은 말은 그대로 남습니다.')
            say('')
            say('  ' + trace['stopped']['text'])
            break
        if not answered:
            finish(trace, 'max_turns', f'말 {len(said)}에서 걸음 한도 {setup["max_turns"]}에 닿아 대화를 멈췄습니다 — 마지막 걸음에서 요청한 도구는 실행했지만 '
                                       '그 결과를 LLM에게 다시 보내지 않아 그 말의 답이 없습니다. ' + more_turns())
            say('  ' + trace['stopped']['text'])
            break
        text = trace['steps'][-1]['received']['text'] or ''
        messages.append({'role': 'assistant', 'content': text})
        trace['turns'].append({'said': line, 'answer': text, 'steps': [first, len(trace['steps'])]})
        write_json(ROOT / 'output/trace' / f'{run_name}.json', trace)
        for x in (text or '(빈 답)').splitlines():
            say('  │ ' + plain(x))
    if trace is None:
        say('할 말이 없어 대화를 시작하지 않았습니다.')
        return 0
    if trace['stopped'] is None:
        trace['final_answer'] = trace['turns'][-1]['answer'] if trace['turns'] else ''
        finish(trace, 'answered', f'대화를 끝냈습니다 — 말 {len(said)}번 · 걸음 {len(trace["steps"])}.')
    if conf['answers'] == 'model':                   # 이 대화의 답 기록 · 도구 결과 기록에 대화 전체를 다시 보일 명령을 적는다(말마다 쓴 기록은 그때까지의 말만 적혀 있다)
        for s in trace['steps']:
            for folder in (RESPONSES, TOOL_RESULTS):
                p = ROOT / folder / f'{s.get("request_key")}.json'
                if s.get('request_key') and p.is_file():
                    kept = json.loads(p.read_text(encoding='utf-8'))
                    write_json(p, kept | {'command': conf['command']})
    if not failed:
        fill_result(trace)
        t = trace['totals']
        say(f'  끝 — {trace["stopped"]["text"]}')
        say(f'      LLM {t["model_calls"]}번 · 도구 {t["tool_runs"]}번 · {t["seconds"]}초 · {tokens_text(t)}')
    write_json(ROOT / 'output/trace' / f'{run_name}.json', trace)
    write_page([trace], setup, conf, expected, notes, args)
    return failed.code if failed else 0


def more_turns():
    """걸음 한도에 닿았을 때 고칠 자리 — 그 에이전트 설정 파일과 칸 이름."""
    return f'더 돌게 하려면 {FILES["settings"]}의 max_turns(걸음 한도)를 늘립니다(1~{MAX_TURNS_LIMIT}) — 같은 걸음을 되풀이했다면 지시부터 봅니다.'


def choose_agent(name):
    """--agent <이름> — 그 에이전트 폴더의 지시 · 설정 · 도구로 돈다(자기 도구 파일이 없으면 확장의 도구만 쓴다)."""
    global AGENT, AGENT_LABEL, OWN_TOOLS_OPTIONAL
    if name is None:
        return
    if name not in AGENTS:
        raise Stop(f'--agent {name}: 이 랩에 없는 에이전트입니다. 있는 에이전트: {", ".join(AGENTS)}(쓰지 않으면 app/features의 에이전트).')
    folder, label = AGENTS[name] if isinstance(AGENTS[name], (tuple, list)) else (AGENTS[name], None)
    folder = folder.rstrip('/')
    FILES.update({'instructions': f'{folder}/instructions.md', 'settings': f'{folder}/agent.json', 'tools': f'{folder}/tools.py',
                  'result_fields': f'{folder}/result_fields.json', 'result_code': f'{folder}/result.py'})     # 다른 에이전트의 형식 · 결과 코드를 물려받지 않는다
    AGENT, AGENT_LABEL, OWN_TOOLS_OPTIONAL = name, label, True


def main(argv=None, root=None, more=None, no_key=None, extensions=None, agents=None, chat=False, alarms=True):
    """run.py가 부른다. more = {"명령": ("설명", 함수)} — 그 랩에만 있는 명령(예: 그래프 올리기)을 더한다. 셋째 칸에 'args'를 두면
    함수가 명령줄 값(args)을 받는다(맡길 일을 만드는 명령 — run_jobs로 돌린다). no_key = 키도 답 기록도 없을 때 덧붙일 그 랩의 안내 한 줄.
    extensions · agents는 머리 설명 「확장」. chat=True면 사람의 말로 맡기는 chat 명령을 더한다(경보만 맡기는 랩에는 없다). alarms=False면 경보를 맡기는
    agent 명령(과 그 --asset · --at)을 두지 않는다(경보 파일이 없는 대화 랩). 돌려주는 값은 종료 코드."""
    global NO_KEY_HINT, EXTENSIONS, AGENTS
    if root is not None:
        configure(root)
    if no_key is not None:
        NO_KEY_HINT = no_key
    EXTENSIONS, AGENTS = list(extensions or []), dict(agents or {})
    more = dict(more or {})
    for ext in EXTENSIONS:
        more |= getattr(ext, 'COMMANDS', {})
    ext_commands = {k for ext in EXTENSIONS for k in getattr(ext, 'COMMANDS', {})}
    commands = ({'tools': 'LLM에게 보내는 도구 목록을 그대로 띄운다'} | ({'agent': '경보를 에이전트에게 맡긴다'} if alarms else {})
                | ({'chat': '사람의 말로 일을 맡기고 같은 대화에서 주고받는다'} if chat else {}) | {k: v[0] for k, v in more.items()})
    parser = argparse.ArgumentParser(prog='python run.py', description='에이전트 돌리기 — ' + ' · '.join(f'{k}: {v}' for k, v in commands.items()))
    parser.add_argument('command', nargs='?', help='명령: ' + ' · '.join(commands))
    parser.add_argument('targets', nargs='*', help=' · '.join(([('agent: 경보 번호(여럿은 띄어 쓴다) 또는 all')] if alarms else [])
                                                           + (['chat: 차례대로 보낼 말(없으면 한 줄씩 받는다)'] if chat else [])) or None)
    parser.add_argument('--without', action='append', default=[], metavar='도구', help='그 도구를 목록에서 빼고 돌린다(거듭 쓸 수 있다)')
    if alarms:
        parser.add_argument('--asset', help='agent: 기록에 없는 때를 경보로 삼을 설비')
        parser.add_argument('--at', help='agent: 그 시각(경보 파일의 시각과 같은 꼴 — 2026-11-24T02:00:00+09:00)')
    else:
        parser.set_defaults(asset=None, at=None)
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않는다')
    if AGENTS:
        parser.add_argument('--agent', metavar='에이전트', help='app/features의 에이전트 말고 그 에이전트로 돌린다: ' + ' · '.join(AGENTS))
    for ext in EXTENSIONS:
        if callable(getattr(ext, 'add_arguments', None)):
            ext.add_arguments(parser)
    args = parser.parse_args(argv)
    if args.command not in commands:                 # 명령이 없거나 모르는 명령 — argparse의 영어 오류 대신 쓸 수 있는 명령을 보인다
        width = max(6, max(len(k) for k in commands))
        say(('모르는 명령입니다: ' + args.command + '\n' if args.command else '') + '쓸 수 있는 명령(자세한 꼴은 run.py 맨 위 설명):\n'
            + '\n'.join(f'  python run.py {k:<{width}} {v}' for k, v in commands.items()))
        return 0 if args.command is None else 2
    started = False
    try:
        if args.command in more and (len(more[args.command]) < 3 or more[args.command][2] != 'args'):
            if args.targets or args.without or args.asset or args.at or getattr(args, 'agent', None):
                raise Stop(f'{args.command}에는 번호 · --without · --asset · --at' + (' · --agent' if AGENTS else '') + '을 쓰지 않습니다.')
            return more[args.command][1]() or 0
        if args.command == 'tools' and (args.targets or args.asset or args.at):
            raise Stop('tools에는 --without' + (' · --agent' if AGENTS else '') + '만 씁니다.')
        choose_agent(getattr(args, 'agent', None))
        if args.command in ext_commands:             # 확장의 명령(서버 목록 보기 · 로그인 …)은 그 명령이 스스로 잇고 끈다 — 다른 확장의 start(서버 연결 같은)를 거치지 않는다
            return more[args.command][1](args) or 0
        ext_call('start', args, AGENT)
        started = True
        if args.command == 'tools':
            return command_tools(args)
        if args.command == 'chat':
            return command_chat(args)
        if args.command in more:
            return more[args.command][1](args) or 0
        return command_agent(args)
    except Stop as stop:
        say(stop.message)
        return stop.code
    finally:
        if started:
            ext_call('finish')
