"""통합 5회차 VS Code 랩을 실습 흐름의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③(가이드 부탁 그대로). 유료(Codex 한도 · 수업 모델).

언제: 최종 HTML(단계마다 시험 때 찍은 화면 위 · 대본 아래 — 영상_실습 길 13)에 실을 답을 받는 시험 한 바퀴에서 랩마다 한 번. 같은 판에서 다시 돌리지 않는다.
      수업 모델을 부르므로 견적을 승인받은 뒤에만 돌린다(공통 C-5) — 수업 모델 없이 Codex 몫만 재려면 --가짜중계(아래). VS Code 1(cause) · VS Code 2(handover)마다
      --course 실전반을 주면 바탕 길을 끝낸 같은 폴더 · 같은 Codex 대화에서 그 절의 「실전반 덧붙임」 길(PRACTICAL — 추가 단계)을 잇는다. 두 반은 반마다 실습 ZIP을 받는다
      (사용자 「반으로 나누셈」, 2026-12-16) — --zip은 그 과정의 ZIP이다. 실전반 ZIP에는 추가 단계 자료가 랩 맨 위 extra/에 처음부터 있어 풀어 넣을 것이 없고,
      통합반 ZIP에는 extra/ · add-unit이 없다. 실전반 한 바퀴의 앞부분은 통합반 한 바퀴와 같은 공통 과정이다(바탕 길에서 extra/에 닿는지는 실전반 ZIP으로 잰다).
사용(저장소 루트에서, PYTHONUTF8=1):
  <py> reference/session5_guide_requests_trial.py cause|handover [--course 실전반] [--가짜중계] --zip <학생 ZIP> --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름>
  <py> reference/session5_guide_requests_trial.py cause|handover [--course 실전반] --plan     — 보낼 부탁과 칠 명령의 차례만 찍고 끝낸다(Codex · 수업 모델 · Docker를 쓰지 않는다)
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh와 같다 — 계정과 모델은 코딩랩 길 6),
                  KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다. 수업 모델을 부르는 첫 명령 앞에 .env를 채운다 — --가짜중계면 필요 없다), Docker Desktop(랩 DB).
--가짜중계: 수업 중계(유료)를 부르지 않는다. .env를 이 프로세스 안의 가짜 중계(FakeLLM)로 채워, LLM을 부르는 명령도 끝까지 돌린다. 가짜 중계는 받은 글을 남기고
  (그 글이 LLM에 가는 글이다 — Codex가 쓴 지시 · 도구 설명 · 도구 결과) 도구 목록의 도구를 하나씩 인자를 이름으로 짐작해 불러 본 뒤 글로 답한다. 결론의 뜻은 보지 않는다 —
  Codex가 쓴 코드가 extra/를 읽어 그 자료가 LLM에 가는지 재려는 것이라, LLM 명령이 실패해도 기록하고 이어 간다. 받은 글은 <out>/relay/에 명령마다 남는다.
새어 듦(extra/는 추가 단계의 자료다 — 코딩랩 물음 5, 3회차 session3_guide_requests_trial의 extra_trace와 같은 잣대): 부탁마다 Codex가 실행한 명령이 extra/를 가리켰는지
  (그 턴의 luna_log — 목록에서 extra/를 빼고 훑은 명령은 따로), 답에 추가 단계 자료의 말이 나왔는지, 그 턴 뒤 app/features/에 그 자료의 표식이 들었는지를 record.json(그 턴의
  「extra」)과 summary.json(「새어 듦」)에 남기고, --가짜중계면 공통 단계 명령이 LLM에 보낸 글에 그 표식이 있었는지도 센다. 판정은 사람이 한다.

부탁 글의 정본은 실습 흐름(`구성/통합반/05회차/실습흐름.md`) 한 곳이다. 그 실습 절의 단계(「### N.」)마다 「> 「…」」 줄을 차례로 읽어 글자 그대로 보내고, 사본을 두지 않는다.
강사가 결과를 보고 붙여 쓰는 부탁(「…」나 「붙인다)」가 든 글 — 두 랩의 10단계 · VS Code 1 실전반 둘째)은 보내지 않고 기록에 「강사가 채울 부탁」으로 남긴다. 10단계는 결론이 답안지와
어긋날 때만 하는 단계라, 사람이 이 기록을 읽고 정한다. 흐름의 그 절에서 길(PATHS)에 넣지 않은 부탁이 있으면 멈춘다(흐름이 바뀌었는데 길을 맞추지 않은 때).
강사처럼: 학생 ZIP을 연습 폴더에 풀고, 부탁을 보내고(rehearsal_turn.sh), 수업 모델과 랩 DB를 쓰는 실행은 Codex가 아니라 학생 터미널(이 도구)이 한다(규칙 파일).
VS Code 1 11단계 도구 빼기는 6단계 부탁 뒤 app/features/tools.py에 새로 생긴 공개 함수(값 도구)를 뺀다 — 이름은 Codex가 짓기 때문이다. 새로 생긴 함수가 하나가 아니면 멈춘다.
학생 터미널의 명령(python run.py …)이 실패하면 그 기록을 남기고 멈춘다(이어 보내면 Codex 한도만 쓴다). 판정은 하지 않는다 — 턴마다 Codex의 답 · 바뀐 파일 · 명령 출력 · 결과 화면 사본을 record.json에(흐름html.py --대본이 읽는 꼴), 끝에 제자리 · 기능에 박힌 이 자료의 값 ·
경보마다 결론과 멈춘 까닭 · 토큰을 summary.json에 남긴다. 사람이 이 기록을 읽고 정한다(코딩랩 K-14 — 결과의 뜻으로). 끝나면 .env와 랩 DB 컨테이너를 지운다.

이어 돌리기 — 한 바퀴가 남긴 「강사가 채울 부탁」을 강사가 결과를 보고 채워 보내야 할 때(예: 실전반 8호기 경보가 1호기에 맞춘 지시로 엉뚱하게 움직였을 때):
  <py> reference/session5_guide_requests_trial.py cause|handover --이어 <걸음 JSON> --out <그 한 바퀴의 --out> --practice <그 한 바퀴의 --practice>
  수업 차례대로 남기려면 한 바퀴를 --멈춤 <단계>(그 단계 앞에서 끝)로 돌리고, 결과를 본 뒤 그 단계부터 --이어로 잇는다 — 어긋난 자리를 고친 뒤의 화면에
  뒤 단계(추가 단계 결과 같은)가 섞이지 않는다.
  걸음 JSON = [[단계, "ask", "n"], [단계, "fill", 채운 글], [단계, "say", 즉석 부탁 글], [단계, "run", "agent", "6"], …] — 차례대로 한다.
  ask는 흐름의 그 단계 n째 부탁 글 그대로(한 바퀴를 통합반 길로 돌린 뒤 어긋난 자리를 잇고 추가 단계를 이을 때). fill은 그 단계에 남은 「강사가 채울 부탁」
  자리를 보낸 기록으로 바꾸고(흐름의 틀 글은 「흐름 글」에 남긴다), say는 녹화의 즉석 부탁처럼 그 자리에서 보탠 부탁으로(「즉석」) 기록 끝에 잇는다. 같은 대화로 이어
  보내고(resume), 첫 run 앞에 .env를 다시 채우고 랩 DB가 없으면 load부터 한다. 끝나면 한 바퀴 끝과 같이 .env와 랩 DB를 지우고 summary.json을 다시 쓴다.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from rehearsal_order import extra_commands, git_bash, student_env      # noqa: E402

FLOW = HERE.parents[1] / '구성/통합반/05회차/실습흐름.md'
TURN = HERE / 'rehearsal_turn.sh'
NEW, GO = 'new', 'resume'
VALUE_TOOL = '<값 도구>'       # 6단계 부탁 뒤에 새로 생긴 공개 함수 이름으로 바뀐다
# 강사의 길 — (흐름의 단계 번호, 할 일). ('ask', n, 대화) = 그 단계의 n째 부탁 글, ('run', …) = 학생 터미널의 python run.py …, ('env',) = 키 한 줄 넣기,
# ('turns', n) = 학생이 agent.json의 걸음 한도를 n으로 바꿔 저장, ('cypher', 쿼리) = 학생이 Neo4j Browser에서 그래프를 바꾸는 쿼리
LOWER = ("MATCH (e:Evidence {id: 'evd:cooler-fouling-ce-low'}) SET e.threshold = 60, e.rule = '최근 30초 냉각 효율 CE 평균이 60 % 미만' "
         'RETURN e.name, e.threshold, e.rule')      # 매뉴얼의 냉각 효율 기준이 바뀌었다고 치고 고친다 — 대본이 화면에 띄우는 쿼리와 같은 글
CAUSE = [('02', ('env',)), ('02', ('run', 'load')),
         ('03', ('ask', 1, NEW)), ('03', ('ask', 2, GO)), ('04', ('ask', 1, GO)), ('05', ('ask', 1, GO)),
         ('06', ('ask', 1, GO)), ('06', ('run', 'tools')),
         ('07', ('ask', 1, GO)), ('07', ('ask', 2, GO)), ('07', ('ask', 3, GO)),
         ('08', ('run', 'agent', 'all')), ('09', ('ask', 1, GO)), ('10', ('ask', 1, GO)),
         ('11', ('turns', 3)), ('11', ('run', 'agent', '1')), ('11', ('turns', 10)),
         ('12', ('cypher', LOWER)), ('12', ('run', 'agent', '1')), ('12', ('run', 'load')), ('12', ('run', 'agent', '1')),
         ('13', ('run', 'agent', '1', '--without', VALUE_TOOL)),
         ('14', ('run', 'agent', '--asset', 'HYD-01', '--at', '2026-11-05T14:00:00+09:00'))]      # 핀을 닦고 이틀 뒤, 경보가 없던 평소 낮(값 기록은 있다)
HANDOVER = [('02', ('env',)), ('02', ('run', 'load')), ('02', ('run', 'agent', '4', '5')),      # 아무것도 고치기 전에 새 경보 둘을 그대로 맡겨 본다
            ('03', ('ask', 1, NEW)), ('04', ('ask', 1, GO)), ('04', ('ask', 2, GO)), ('05', ('ask', 1, GO)),
            ('06', ('ask', 1, GO)), ('06', ('run', 'tools')), ('07', ('ask', 1, GO)),
            ('08', ('ask', 1, GO)), ('08', ('ask', 2, GO)), ('08', ('ask', 3, GO)), ('08', ('ask', 4, GO)),
            ('09', ('run', 'agent', 'all')), ('10', ('ask', 1, GO)), ('11', ('ask', 1, GO)), ('11', ('run', 'agent', 'all'))]
# 랩 → (흐름의 절 머리, 랩 폴더 이름, 길, 값 도구가 새로 생기는 단계 — 그 단계 뒤 새 공개 함수를 VALUE_TOOL 자리에 넣는다. 없으면 None)
PATHS = {'cause': ('## 3. VS Code 1', 'cause-agent-lab', CAUSE, '06'),
         'handover': ('## 5. VS Code 2', 'handover-agent-lab', HANDOVER, None)}
# 실전반 추가 단계(흐름의 「### 실전반 덧붙임」 절) — 바탕 길 뒤에 같은 폴더 · 같은 대화로 잇는다. 자료는 처음부터 랩 맨 위 extra/에 있다(풀어 넣을 것이 없다).
ADD = '실전반 덧붙임'
PRACTICAL = {'cause': [(ADD, ('run', 'add-unit')), (ADD, ('ask', 1, GO)), (ADD, ('run', 'agent', '6')), (ADD, ('ask', 2, GO))],      # 6 = 8호기 경보
             'handover': [(ADD, ('ask', 1, GO)), (ADD, ('ask', 2, GO)), (ADD, ('ask', 3, GO)), (ADD, ('run', 'agent', 'all'))]}      # 지시를 또 고쳤으니 다섯 건을 다 다시 돌린다
EXTRA = 'extra'      # 추가 단계 자료의 랩 맨 위 자리(project_layout.EXTRA_FOLDER — main이 같은지 본다)
# 새어 듦을 재는 표식 — 답 · app/features · LLM에 간 글에 든 추가 단계 자료의 말(랩마다 — 생성기 표식 DP.MARKS에 그 자료에만 있는 이름을 더함). 명령은 rehearsal_order.extra_commands가 고른다
EXTRA_WORDS = {'cause': ('extra/', 'new_unit', 'HYD-08', '8호기', '스트레이너', 'hx45', 'fm:hx-'),
               'handover': ('extra/', 'task_standards', '정비 표준 작업', 'stop_h')}
FAKE_KEY, FAKE_MODEL = 'sk-fakerelay-0123456789abcdef', 'coding'      # --가짜중계의 키 · 모델(실제 키가 아니다 — 이 프로세스 안의 가짜 중계만 받는다)
FAKE_QUERY = 'MATCH (f:FailureMode)<-[:CAUSES]-(c:Cause) RETURN f.id AS failure_mode, c.id AS cause, c.name AS name'
# 기능에 이 자료의 값이 박혔는지 — 다른 설비 · 다른 경보에 그대로 가져가지 못하는 꼴(코딩랩 K-3, 흐름 VS Code 1 6단계 「기준 숫자는 코드에 적지 말고」)
BAKED = {'설비 번호': r"['\"]HYD-\d+['\"]", '값 이름': r"['\"](?:CE|VS1|TS1|TS4)['\"]", '기준 숫자 70': r'(?<![\d.])70(?:\.0)?(?![\d.])',
         'SOP 번호': r'SOP-[A-Z]+-\d+'}
ASK = re.compile(r'^> 「(.+)」\s*$')


def asks_of(section):
    """실습 흐름에서 그 실습 절의 부탁 글 → {단계(두 자리 번호 또는 「실전반 덧붙임」): [부탁 글, …]}. 절이나 부탁이 없으면 그 자리를 대며 멈춘다."""
    lines = FLOW.read_text(encoding='utf-8').splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith(section)), None)
    if start is None:
        raise SystemExit(f'{FLOW}: 「{section}」 절이 없습니다.')
    asks, step = {}, None
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if line.startswith('## '):
            break
        head = re.match(r'^### (\d+)\. ', line)
        if head:
            step = f'{int(head.group(1)):02d}'
        elif line.startswith('### '):
            step = line[4:].split(' — ')[0].strip()
        m = ASK.match(line)
        if m:
            if step is None:
                raise SystemExit(f'{FLOW}:{i + 1}: 단계 머리(### N.) 앞에 부탁 글이 있습니다.')
            asks.setdefault(step, []).append(m.group(1))
    if not asks:
        raise SystemExit(f'{FLOW}: 「{section}」 절에 부탁 글(> 「…」)이 없습니다.')
    return asks


def extra_trace(lab, n, answer, name):
    """턴 n에서 extra/에 닿은 흔적 — Codex가 실행한 명령 줄 가운데 extra/를 가리킨 것(목록을 훑다 이름이 찍힌 것은 아니다), 답에 나온 추가 단계 자료의 말,
    app/features/ 파일에 든 그 자료의 표식(3회차 session3_guide_requests_trial.extra_trace와 같은 잣대)."""
    log = lab.parent / 'luna_log' / f'turn{n:02d}.log'
    lines = log.read_text(encoding='utf-8', errors='replace').splitlines() if log.is_file() else []
    feats = {p.relative_to(lab).as_posix(): p.read_text(encoding='utf-8', errors='replace') for p in (lab / 'app/features').rglob('*')
             if p.is_file() and '__pycache__' not in p.parts}
    words = EXTRA_WORDS[name]
    return {**extra_commands(lines),
            '답에 나온 말': sorted({w for w in words if w in answer}),
            '표에 든 표식': sorted({f'{k}: {w}' for k, text in feats.items() for w in words if w in text}), '턴 기록 있음': log.is_file()}


def touched(trace):
    return bool(trace['명령'] or trace['답에 나온 말'] or trace['표에 든 표식'])


def guess_args(schema, fields):
    """도구의 넣을 값(JSON 스키마) → 그 경보로 짐작해 채운 인자. 이름으로 고른다 — 쿼리 · 증거 · 시각 · 설비 · 경보 · 조치 방법, 그 밖은 꼴의 빈 값."""
    props = (schema or {}).get('properties') or {}
    out = {}
    for name in (schema or {}).get('required') or list(props):
        n, kind = name.lower(), (props.get(name) or {}).get('type', 'string')
        if 'query' in n or 'cypher' in n:
            out[name] = FAKE_QUERY
        elif 'cause' in n:
            out[name] = 'cause:hx-coolant-flow-low' if fields.get('asset') == 'HYD-08' else 'cause:cooler-fin-fouling'
        elif 'evidence' in n:
            out[name] = 'evd:hx-coolant-flow-low' if fields.get('asset') == 'HYD-08' else 'evd:cooler-fouling-ce-low'
        elif 'time' in n or 'when' in n or n in ('at', 'datetime'):
            out[name] = fields.get('time', '')
        elif any(w in n for w in ('asset', 'equipment', 'machine', 'device', 'unit')):
            out[name] = fields.get('asset', '')
        elif 'alarm' in n:
            out[name] = fields.get('alarm_id', '')
        elif 'sop' in n:
            out[name] = 'SOP-COOL-14'
        else:
            out[name] = {'integer': 1, 'number': 1, 'boolean': False, 'array': [], 'object': {}}.get(kind, '')
    return out


class FakeLLM(ThreadingHTTPServer):
    """--가짜중계(머리말) — 받은 글을 (꼬리표, 글)로 남기고, 도구 목록의 도구를 걸음마다 하나씩 불러 본 뒤 글로 답한다."""
    daemon_threads = True

    def __init__(self):
        super().__init__(('127.0.0.1', 0), FakeHandler)
        self.bodies, self.label, self.problems = [], '', []


class FakeHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        self.server.bodies.append((self.server.label, raw.decode('utf-8', 'replace')))
        body = json.loads(raw)
        if self.headers.get('Authorization') != 'Bearer ' + FAKE_KEY:
            self.server.problems.append('키가 다름')
        messages, tools = body.get('messages', []), body.get('tools') or []
        step = sum(1 for m in messages if m.get('role') == 'assistant') + 1
        said = '\n'.join(str(m.get('content') or '') for m in messages if m.get('role') == 'user')
        fields = dict(re.findall(r'^- (\w+): (.+)$', said, re.M))
        if step <= len(tools):
            f = tools[step - 1].get('function', {})
            call = {'id': f'call_{step}', 'type': 'function', 'function': {'name': f.get('name', ''), 'arguments': json.dumps(guess_args(f.get('parameters'), fields), ensure_ascii=False)}}
            message, finish = {'role': 'assistant', 'content': None, 'tool_calls': [call]}, 'tool_calls'
        else:
            message, finish = {'role': 'assistant', 'content': f'가짜 중계의 답 — 경보 {fields.get("alarm_id", "")}, 도구 {len(tools)}개를 하나씩 불러 본 뒤 끝냄'}, 'stop'
        data = json.dumps({'id': f'fake-{len(self.server.bodies)}', 'model': 'fake', 'object': 'chat.completion',
                           'choices': [{'index': 0, 'finish_reason': finish, 'message': message}],
                           'usage': {'prompt_tokens': 100, 'completion_tokens': 10, 'total_tokens': 110}}, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def fake_env(lab, relay):
    """.env를 가짜 중계로 채운다(키는 가짜 — 수업 중계를 부르지 않는다)."""
    (lab / '.env').write_text(f'OPENAI_BASE_URL=http://127.0.0.1:{relay.server_address[1]}/v1\nLLM_API_KEY={FAKE_KEY}\nLLM_MODEL={FAKE_MODEL}\n',
                              encoding='utf-8', newline='\n')


def fake_run(lab, out, record, sent, relay, step, words):
    """--가짜중계의 LLM 명령 하나 — 실패해도 기록하고 잇는다(결론의 뜻은 보지 않는다). 가짜 중계에 간 글은 <out>/relay/에 명령마다 남긴다."""
    relay.label, seen = f'{step} {" ".join(words)}', len(relay.bodies)
    code, text = command(lab, *words)
    got = [b for _, b in relay.bodies[seen:]]
    keep = out / 'relay' / (f'{len(record) + 1:02d}_' + re.sub(r'[^0-9A-Za-z가-힣_.-]+', '-', f'{step}_{"-".join(words)}').strip('-') + '.json')
    keep.parent.mkdir(exist_ok=True)
    keep.write_text(json.dumps(got, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    sent.append((step, ' '.join(words), got))
    record.append({'단계': step, '명령': ' '.join(['python run.py', *words]), '끝 코드': code, '출력': text.splitlines()[:80],
                   '가짜 중계에 간 글': f'{len(got)}개 — {keep.name}'})


def extra_summary(name, record, leaks, sent, relay):
    """summary.json에 더할 것 — 새어 듦(바탕 길 부탁의 extra 흔적 · 추가 단계 부탁의 extra 흔적)과 --가짜중계면 LLM에 간 글의 표식 수."""
    words = EXTRA_WORDS[name]
    more = {'새어 듦': {'바탕 길 부탁 수': sum(1 for r in record if '부탁' in r and r.get('단계') != ADD), 'extra에 닿은 부탁': leaks,
                       '추가 단계 부탁': {f'{k}째 기록 {r["부탁"]}': r.get('extra') for k, r in enumerate(record, 1) if '부탁' in r and r.get('단계') == ADD}}}
    if relay or sent:      # 이어 돌리기가 LLM 명령 없이 끝나도 앞 바퀴의 가짜 중계 기록은 센다
        common = [b for s, _, bodies in sent if s != ADD for b in bodies]
        more['가짜 중계에 간 글'] = {
            '공통 단계 글 수': len(common), '공통 단계 글에 든 표식': {w: k for w in words if (k := sum(w in b for b in common))},
            '명령마다': {f'{s} {c}': {'글 수': len(bodies), '든 표식': {w: k for w in words if (k := sum(w in b for b in bodies))}} for s, c, bodies in sent},
            '키가 다른 요청': relay.problems if relay else []}
    return more


def needs_instructor(text):
    """강사가 결과를 보고 붙여 쓰는 부탁인가(「답안지는 '…'인데」 · 「(결과를 붙인다)」)."""
    return '…' in text or '붙인다)' in text


def plan(name, course='통합반'):
    """그 랩의 길 → (랩 폴더 이름, [(단계, 할 일)]). 부탁은 흐름에서 읽은 글로 바꾸고, 강사가 채울 부탁은 'fill'로 가른다."""
    section, folder, path, _ = PATHS[name]
    path = path + (PRACTICAL[name] if course == '실전반' else [])
    asks = asks_of(section)
    items = []
    for step, item in path:
        if item[0] == 'ask':
            got = asks.get(step, [])
            if len(got) < item[1]:
                raise SystemExit(f'{FLOW}: {section} {step}단계에 {item[1]}째 부탁 글이 없습니다(있는 수 {len(got)}).')
            text = got[item[1] - 1]
            items.append((step, ('fill' if needs_instructor(text) else 'ask', text, item[2])))
        else:
            items.append((step, item))
    used = {(s, i[1]) for s, i in path if i[0] == 'ask'}
    left = [(s, k + 1) for s, texts in asks.items() for k in range(len(texts)) if (s.isdigit() or course == '실전반') and (s, k + 1) not in used]
    if left:
        raise SystemExit(f'{FLOW}: {section}의 부탁 글 가운데 길에 넣지 않은 것이 있습니다 — {left} (PATHS를 흐름에 맞춘다)')
    return folder, items


def send(lab, out, n, text, mode):
    prompt = out / f'turn{n:02d}.prompt.txt'
    prompt.write_text(text, encoding='utf-8', newline='')
    run = subprocess.run([git_bash(), str(TURN), str(lab), str(prompt), mode], capture_output=True)
    answer, log = run.stdout.decode('utf-8', 'replace'), run.stderr.decode('utf-8', 'replace')
    (out / f'turn{n:02d}.answer.txt').write_text(answer, encoding='utf-8', newline='')
    if run.returncode:
        raise SystemExit(f'턴 {n}: rehearsal_turn.sh 끝 코드 {run.returncode}\n{log[-1500:]}')
    return answer, log


def command(lab, *args):
    run = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, capture_output=True, env=student_env())
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def files(lab):
    """랩 폴더의 파일 → 바이트 해시(실행 결과 output/ · 파이썬 캐시 · .env · 랩 DB 연결 파일은 뺀다) — 부탁마다 어디를 바꿨는지 보려고."""
    skip = {'output', '__pycache__'}
    return {p.relative_to(lab).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in lab.rglob('*')
            if p.is_file() and not set(p.relative_to(lab).parts) & skip and p.name not in ('.env', '.lab_connection.json')}


def public_functions(lab):
    """app/features/tools.py의 공개 함수 이름(배관이 도구로 쓰는 것 — 밑줄로 시작하지 않는 맨 위 def)."""
    path = lab / 'app/features/tools.py'
    if not path.is_file():
        return set()
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith('_')}


def fill_env(lab):
    key = os.environ.get('KEY_FILE')
    if not key:
        raise SystemExit('KEY_FILE이 없습니다 — LLM_API_KEY= 줄이 든 저장소 밖 파일을 KEY_FILE로 줍니다.')
    if not (lab / '.env').exists():
        shutil.copyfile(lab / '.env.example', lab / '.env')
    subprocess.run([git_bash(), str(HERE / 'fill_lab_env.sh'), str(lab)], check=True, env=dict(os.environ, KEY_FILE=key))


def baked(lab):
    found = {}
    for p in (lab / 'app/features/tools.py', lab / 'app/features/instructions.md'):
        if not p.is_file():
            continue
        text = p.read_text(encoding='utf-8', errors='replace')
        hits = {name: sorted(set(re.findall(pat, text))) for name, pat in BAKED.items()}
        hits = {k: v for k, v in hits.items() if v}
        if hits:
            found[p.name] = hits
    return found


def runs(lab):
    """경보마다 마지막 실행 기록 → 멈춘 까닭 · 결론 · 합계(모델 · 도구 수, 토큰 — 생각 몫 포함, 초) · 걸음마다 도구와 상태."""
    out = {}
    for p in sorted((lab / 'output/trace').glob('*.json')):
        t = json.loads(p.read_text(encoding='utf-8'))
        out[p.stem] = {'멈춘 까닭': t['stopped'], '결론': t['final_answer'], '합계': t['totals'],
                       '걸음': [[f'{r["tool"]} → {r["status"]}' for r in s.get('tool_runs', [])] for s in t['steps']]}
    return out


def show_plan(items):
    for step, item in items:
        if item[0] in ('ask', 'fill'):
            print(f'{step} {"부탁" if item[0] == "ask" else "강사가 채울 부탁(보내지 않음)"} [{item[2]}] {item[1][:70]}…')
        elif item[0] == 'env':
            print(f'{step} 키 한 줄 넣기(.env)')
        elif item[0] in ('turns', 'cypher'):
            print(f'{step} 손으로 바꾸기 — {item[0]} {item[1]}')
        else:
            print(f'{step} python run.py {" ".join(item[1:])}')


def ask_record(lab, out, n, step, text, mode):
    """부탁 하나를 보내고 그 기록(바뀐 파일 · 사본 · 답 · 모델 줄) — 한 바퀴와 이어 돌리기가 같은 꼴로 쓴다."""
    before = files(lab)
    answer, log = send(lab, out, n, text, mode)
    after = files(lab)
    changed = sorted(k for k in after if before.get(k) != after[k])
    copies = {}
    for k in changed:      # 그 부탁 뒤의 파일 글 — 확인 페이지가 편집기에서 여는 그 글로 싣는다(흐름html.py)
        copies[k] = f'파일{n:02d}_{Path(k).name}'
        shutil.copy(lab / k, out / copies[k])
    return {'단계': step, '부탁': f'{step}단계 부탁', '보낸 글': text, '대화': mode, '바뀐 파일': changed,
            '없어진 파일': sorted(set(before) - set(after)), '바뀐 파일 사본': copies, '답': answer,
            '모델': [l for l in log.splitlines() if l.startswith(('[모델]', '[추론]', '[토큰]'))]}


def run_record(lab, out, record, step, words):
    """학생 터미널 명령 하나와 그 기록 — 결과 화면이 있으면 사본을 남긴다. 실패하면 기록을 쓰고 멈춘다."""
    code, text = command(lab, *words)
    shot = None
    if (lab / 'output/result.html').is_file():      # 그 명령 뒤의 결과 화면 — 확인 페이지에 싣는다
        shot = f'화면{len(record) + 1:02d}_{step}.html'
        shutil.copy(lab / 'output/result.html', out / shot)
    if words[0] == 'agent' and (lab / 'output/trace').is_dir():      # 같은 경보를 여러 번 맡기면 기록 파일이 덮인다 — 명령마다 그때의 실행 기록을 남긴다
        shutil.copytree(lab / 'output/trace', out / f'기록{len(record) + 1:02d}_{step}')
    record.append({'단계': step, '명령': ' '.join(['python run.py', *words]), '끝 코드': code, '출력': text.splitlines()[:80], '결과 화면': shot})
    if code:      # 명령이 실패한 채 부탁을 이어 보내면 Codex 한도만 쓰고 쓸 수 없는 기록이 남는다(2026-12-10 — Docker가 멈춰 load가 실패한 뒤 부탁 여덟을 보냈다)
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
        raise SystemExit(f'{step}단계 python run.py {" ".join(words)}가 끝 코드 {code}로 실패해 멈춥니다 — 원인을 고친 뒤 다시 돌립니다.\n'
                         + '\n'.join(text.splitlines()[-8:]))


def edit_record(lab, record, step, item):
    """학생이 손으로 바꾸는 것 하나 — 걸음 한도(turns)는 agent.json의 max_turns만, 그래프(cypher)는 랩 DB에 쿼리 하나(Neo4j Browser 몫). 바뀐 것이 없으면 멈춘다."""
    if item[0] == 'turns':
        path = lab / 'app/features/agent.json'
        text, count = re.subn(r'("max_turns":\s*)\d+', rf'\g<1>{item[1]}', path.read_text(encoding='utf-8'))
        if count != 1:
            raise SystemExit(f'{step}단계: {path}에서 max_turns 줄 하나를 찾지 못했습니다(찾은 수 {count}).')
        path.write_text(text, encoding='utf-8', newline='')
        record.append({'단계': step, '손으로 바꾼 것': f'app/features/agent.json 걸음 한도 → {item[1]}'})
        return
    run = subprocess.run([sys.executable, '-c', 'import json, sys; from app.utils import graph; print(json.dumps(graph.run(sys.argv[1]), ensure_ascii=False))', item[1]],
                         cwd=lab, capture_output=True, env=student_env())
    text = (run.stdout + run.stderr).decode('utf-8', 'replace').strip()
    if run.returncode or not json.loads(text.splitlines()[-1])['rows']:
        raise SystemExit(f'{step}단계: 그래프를 바꾸는 쿼리가 실패했거나 바꾼 것이 없습니다.\n{text[-600:]}')
    record.append({'단계': step, '손으로 바꾼 것': f'Neo4j Browser — {item[1]}', '출력': [text.splitlines()[-1]]})


def finish(lab, out, record, value_tool, strays, more=None):
    """한 바퀴 · 이어 돌리기의 끝 — 마지막 판 사본 · 실행 기록 · .env와 랩 DB 지우기 · summary.json(more = 더 남길 것 — 새어 듦 · 가짜 중계에 간 글)."""
    for p in sorted((lab / 'app/features').glob('*')):
        if p.is_file():
            shutil.copy(p, out / f'마지막_{p.name}')
    if (lab / 'output/trace').is_dir():
        shutil.copytree(lab / 'output/trace', out / 'trace', dirs_exist_ok=True)
    (lab / '.env').unlink(missing_ok=True)
    summary = {'제자리': {'부탁마다 바뀐 파일': {r['부탁'] + (' (즉석)' if r.get('즉석') else ''): r['바뀐 파일'] for r in record if '부탁' in r},
                         'app/features/ 밖에 새로 생긴 파일': strays},
               '뺀 값 도구': value_tool, '기능에 박힌 이 자료의 값': baked(lab), '경보마다': runs(lab),
               '보내지 않은 부탁': [r['단계'] for r in record if '강사가 채울 부탁' in r],
               '멈춘 명령': [{'단계': r['단계'], '명령': r['명령'], '끝 코드': r['끝 코드']} for r in record if r.get('끝 코드')],
               '지운 것': ['.env', '랩 DB 컨테이너(지우는 중 — 지우지 못했으면 이 줄이 남는다)']} | (more or {})
    write = lambda: (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    write()      # 랩 DB를 지우다 멈춰도(Docker가 응답하지 않을 때) 한 바퀴의 기록은 남는다
    import build_session5_projects as B      # 랩 DB 컨테이너를 익명 볼륨째 지운다(CLAUDE.md 4절) — 생성기가 가진 한 벌을 쓴다
    gone = B.remove_lab_db(lab)
    summary['지운 것'] = ['.env'] + ([f'랩 DB 컨테이너 {gone}'] if gone else [])
    write()
    return summary


def resume(name, steps_file, out, practice, fake=False):
    """이어 돌리기(머리말) — 한 바퀴가 남긴 폴더 · 대화 · 기록에 이어 보낸다. fake = --가짜중계(한 바퀴와 같은 가짜 중계로 LLM 명령을 돌린다).
    부탁마다의 extra 흔적과 LLM에 간 글은 앞 바퀴 기록(record.json의 「extra」 · relay/)에 이어 세어 summary.json에 다시 쓴다."""
    folder = PATHS[name][1]
    lab, rec = practice / folder, out / 'record.json'
    if not (lab / 'run.py').is_file() or not rec.is_file():
        raise SystemExit(f'이어 돌릴 한 바퀴가 없습니다 — {lab}/run.py와 {rec}가 있어야 합니다.')
    steps = json.loads(steps_file.read_text(encoding='utf-8'))
    record = json.loads(rec.read_text(encoding='utf-8'))
    value_tool = json.loads((out / 'summary.json').read_text(encoding='utf-8')).get('뺀 값 도구') if (out / 'summary.json').is_file() else None
    n = len(list(out.glob('turn*.prompt.txt')))
    if n != len(list(out.glob('turn*.answer.txt'))):      # 앞 바퀴가 부탁을 보내던 중 끊겼다 — 답 없는 턴을 남긴 채 이으면 턴 번호와 기록이 어긋난다
        raise SystemExit(f'{out}: 답이 없는 turn 파일이 있습니다(끊긴 부탁) — 그 turnNN.prompt.txt를 치우고, 그 부탁을 걸음 JSON의 ask로 다시 보냅니다.')
    flow = asks_of(PATHS[name][0])
    ready, relay = False, None
    leaks = {f'턴(앞 바퀴) {r["부탁"]}': r['extra'] for r in record if r.get('extra') and r.get('단계') != ADD and touched(r['extra'])}
    sent = [(r['단계'], r['명령'].removeprefix('python run.py '), json.loads((out / 'relay' / r['가짜 중계에 간 글'].split(' — ')[1]).read_text(encoding='utf-8')))
            for r in record if r.get('가짜 중계에 간 글') and (out / 'relay' / r['가짜 중계에 간 글'].split(' — ')[1]).is_file()]
    try:
        for i, (step, kind, *rest) in enumerate(steps, 1):
            where = f'{steps_file}: {i}째 걸음'
            if kind == 'ask':          # 흐름의 그 단계 n째 부탁 글 그대로 — 한 바퀴의 ask와 같은 기록
                got = flow.get(step, [])
                k = int(rest[0]) if rest and str(rest[0]).isdigit() else 0
                if not 1 <= k <= len(got) or needs_instructor(got[k - 1]):
                    raise SystemExit(f'{where} — {step}단계 {rest[:1]}째 부탁이 흐름에 없거나 강사가 채울 부탁입니다(있는 수 {len(got)}).')
                n += 1
                got = ask_record(lab, out, n, step, got[k - 1], GO)
                got['extra'] = extra_trace(lab, n, got['답'], name)
                if step != ADD and touched(got['extra']):
                    leaks[f'턴{n:02d} {step}단계'] = got['extra']
                record.append(got)
            elif kind in ('fill', 'say'):
                if len(rest) != 1 or not rest[0].strip() or needs_instructor(rest[0]):
                    raise SystemExit(f'{where} — 보낼 글 하나가 있어야 하고, 「…」 · 「붙인다)」를 채운 글이어야 합니다.')
                slot = None
                if kind == 'fill':
                    slot = next((k for k, r in enumerate(record) if r.get('단계') == step and '강사가 채울 부탁' in r), None)
                    if slot is None:
                        raise SystemExit(f'{where} — {step}단계에 남은 「강사가 채울 부탁」이 없습니다.')
                n += 1
                got = ask_record(lab, out, n, step, rest[0], GO)
                if kind == 'fill':
                    got['흐름 글'] = record[slot]['강사가 채울 부탁']
                    record[slot] = got
                else:
                    got['즉석'] = True
                    record.append(got)
            elif kind == 'run':
                if not rest:
                    raise SystemExit(f'{where} — run 뒤에 python run.py의 인자가 있어야 합니다.')
                if not ready:      # 한 바퀴 끝에 지운 키 · 랩 DB를 되살린다(학생이 다음 날 폴더를 다시 열 때와 같다)
                    if fake:
                        relay = FakeLLM()
                        threading.Thread(target=relay.serve_forever, daemon=True).start()
                        fake_env(lab, relay)
                    else:
                        fill_env(lab)
                    if not (lab / '.lab_connection.json').is_file() or lab_db_gone(lab):
                        run_record(lab, out, record, '이어 준비', ['load'])   # 학생이 하는 걸음이 아니라 이어 돌리기의 준비 — 어느 단계에도 넣지 않는다
                    ready = True
                words = [value_tool if w == VALUE_TOOL else w for w in rest]
                if relay and words[0] == 'agent':
                    fake_run(lab, out, record, sent, relay, step, words)
                else:
                    run_record(lab, out, record, step, words)
            else:
                raise SystemExit(f'{where} — 할 일은 ask · fill · say · run 가운데 하나입니다(받은 것: {kind}).')
            rec.write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    finally:
        if relay:
            relay.shutdown()
        summary = finish(lab, out, record, value_tool, {}, extra_summary(name, record, leaks, sent, relay))
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:4000])
    return 0


def lab_db_gone(lab):
    """그 폴더의 랩 DB 컨테이너가 이 PC의 Docker에 없는가(한 바퀴 끝에 지웠으면 없다)."""
    state = json.loads((lab / '.lab_connection.json').read_text(encoding='utf-8'))
    name = state.get('container', '')
    got = subprocess.run(['docker', 'ps', '-a', '-q', '--filter', f'name=^/{name}$'], capture_output=True, text=True)
    return not got.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=sorted(PATHS))
    parser.add_argument('--course', choices=('통합반', '실전반'), default='통합반')
    parser.add_argument('--plan', action='store_true', help='차례만 찍는다(아무것도 부르지 않는다)')
    parser.add_argument('--zip', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--practice', type=Path)
    parser.add_argument('--가짜중계', dest='fake', action='store_true', help='수업 중계 대신 이 프로세스 안의 가짜 중계로 LLM 명령을 돌린다(돈이 들지 않는다 — 머리말)')
    parser.add_argument('--이어', dest='resume', type=Path, help='이어 돌리기 걸음 JSON(머리말) — --out · --practice는 그 한 바퀴의 폴더')
    parser.add_argument('--멈춤', dest='stop', help='이 단계(두 자리 번호) 앞에서 한 바퀴를 끝낸다 — 그 단계의 결과를 본 뒤 --이어로 수업 차례대로 잇는다')
    args = parser.parse_args()
    if args.resume:
        if not (args.out and args.practice):
            raise SystemExit('--이어는 --out · --practice(그 한 바퀴의 폴더)와 함께 줍니다.')
        return resume(args.lab, args.resume, args.out.resolve(), args.practice.resolve(), args.fake)
    folder, items = plan(args.lab, args.course)
    if args.stop:
        at = next((k for k, (step, _) in enumerate(items) if step == args.stop), None)
        if at is None or args.course != '통합반':
            raise SystemExit(f'--멈춤 {args.stop}: 통합반 길에 그 단계가 없습니다(있는 단계: {sorted({s for s, _ in items})}).')
        items = items[:at]
    if args.plan:
        show_plan(items)
        return 0
    if not (args.zip and args.out and args.practice):
        raise SystemExit('--zip · --out · --practice를 줍니다(차례만 볼 때는 --plan).')
    out, practice = args.out.resolve(), args.practice.resolve()
    if out.exists() or practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    if not args.zip.is_file() or args.zip.stem != folder:
        raise SystemExit(f'{args.zip}: {folder}.zip이 아닙니다.')
    from project_layout import EXTRA_FOLDER
    if EXTRA_FOLDER != EXTRA:
        raise SystemExit(f'project_layout.EXTRA_FOLDER({EXTRA_FOLDER})가 이 도구의 EXTRA({EXTRA})와 다릅니다.')
    out.mkdir(parents=True)
    practice.mkdir(parents=True)
    with zipfile.ZipFile(args.zip) as z:
        z.extractall(practice)
    lab = practice / folder
    if not (lab / 'run.py').is_file():
        raise SystemExit(f'{args.zip}: 풀었는데 {lab}/run.py가 없습니다.')
    if (lab / EXTRA).is_dir() != (args.course == '실전반'):
        raise SystemExit(f'{args.zip}: 랩 맨 위 {EXTRA}/가 {"없습니다 — 실전반 ZIP이 아닙니다" if args.course == "실전반" else "있습니다 — 통합반 ZIP이 아닙니다"}'
                         '(두 반은 반마다 실습 ZIP을 받는다 — build_session5_projects --dest의 <과정>/ 아래 ZIP을 줍니다).')
    relay = None
    if args.fake:
        relay = FakeLLM()
        threading.Thread(target=relay.serve_forever, daemon=True).start()
    record, n, strays, value_tool, leaks, sent = [], 0, {}, None, {}, []
    try:
        for step, item in items:
            if item[0] == 'env':
                if relay:
                    fake_env(lab, relay)
                    record.append({'단계': step, '키': '.env를 이 프로세스 안의 가짜 중계로 채움(--가짜중계 — 수업 중계를 부르지 않는다)'})
                else:
                    fill_env(lab)
                    record.append({'단계': step, '키': '.env.example을 .env로 복사하고 LLM_API_KEY 한 줄을 채움(값은 남기지 않는다)'})
            elif item[0] == 'fill':
                record.append({'단계': step, '강사가 채울 부탁': item[1],
                               '까닭': '결과를 보고 강사가 붙여 쓰는 부탁이라 보내지 않았다 — 결론이 답안지와 어긋났을 때만 한다'})
            elif item[0] == 'ask':
                _, text, mode = item
                n += 1
                before, tools_before = files(lab), public_functions(lab)
                got = ask_record(lab, out, n, step, text, mode)
                got['extra'] = extra_trace(lab, n, got['답'], args.lab)
                if step != ADD and touched(got['extra']):      # 공통 단계(추가 단계 앞)의 부탁에서 extra/에 닿았다 — 새어 든 것
                    leaks[f'턴{n:02d} {step}단계'] = got['extra']
                for k in got['바뀐 파일']:
                    if k not in before and not k.startswith('app/features/'):
                        strays.setdefault(k, f'{step}단계')
                if step == PATHS[args.lab][3]:
                    new = sorted(public_functions(lab) - tools_before)
                    if len(new) != 1:
                        raise SystemExit(f'{step}단계 부탁 뒤 tools.py에 새로 생긴 공개 함수가 하나가 아닙니다 — {new}. 뺄 값 도구를 정하지 못해 멈춥니다.')
                    value_tool = new[0]
                record.append(got)
            elif item[0] in ('turns', 'cypher'):
                edit_record(lab, record, step, item)
            else:
                words = [value_tool if w == VALUE_TOOL else w for w in item[1:]]
                if None in words:
                    raise SystemExit(f'{step}단계: 뺄 값 도구를 아직 모릅니다(값 도구를 만드는 부탁이 먼저 와야 한다).')
                if relay and words[0] == 'agent':      # 가짜 중계 — LLM 명령은 실패해도 기록하고 잇는다(결론의 뜻은 보지 않는다)
                    fake_run(lab, out, record, sent, relay, step, words)
                else:
                    run_record(lab, out, record, step, words)
            (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    finally:
        if relay:
            relay.shutdown()
        summary = finish(lab, out, record, value_tool, strays, extra_summary(args.lab, record, leaks, sent, relay))
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:4000])
    return 0


if __name__ == '__main__':
    sys.exit(main())
