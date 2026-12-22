"""통합 4회차 VS Code 랩 셋(뽑기 · 넣기 · 고친 판)을 가이드의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③(가이드 부탁 그대로). 유료(Codex 한도 · LLM).

언제: 녹화할 판에서 랩마다 한 번. 같은 판에서 다시 돌리지 않는다.
사용: <py> reference/session4_guide_requests_trial.py extract|load|update --zip <학생 ZIP> --out 작업/<작업 폴더>/판정/<새 이름>
          --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름> [--resume]
      실전반은 --course 실전반과 실전반 ZIP으로 처음부터 한 번에 돈다 — 통합반과 똑같이 가다가 끝에 한 단계를 더한다(코딩랩 「실전반 덧붙임」). 그 단계의 자료는 실전반 ZIP의
      랩 맨 위 extra/에만 있고(통합반 ZIP에는 없다 — build_session4_labs v4), 그 단계 첫 부탁(HX_ADD · HX_PLACE · RETIRE)이 Codex에게 data/의 같은 자리에 넣게 한다.
새어 듦(extra/는 추가 단계의 자료다 — 코딩랩 물음 5): 공통 단계 부탁마다 Codex가 실행한 명령이 extra/를 가리켰는지(그 턴의 luna_log), 답에 extra 자료를 말했는지,
  그 턴 뒤 app/features/에 extra 자료의 표식이 들었는지를 record.json(그 턴의 「extra」)과 summary.json(「새어 듦」)에 남긴다 — 3회차 session3_guide_requests_trial.extra_trace와
  같은 잼. 추가 단계에서는 extra/의 파일이 data/의 같은 자리에 같은 바이트로 들어갔는지(「추가 단계 — extra 넣기」)를 남긴다. 판정은 사람이 한다.
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh와 같다 — 계정과 모델은 코딩랩 길 6),
                  KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다. LLM을 부르는 첫 명령 앞에 .env를 채운다 — --no-key면 필요 없다), 넣기 · 고친 판은 Docker Desktop.
--no-key [--replay <답 기록이 든 랩 폴더>]: 수업 중계(유료)를 부르지 않고 Codex 몫만 잰다. 키 단계에서 .env를 키 없이 두고(--replay면 앞서 강사 판으로 돈 그 폴더의
  output/model_responses · .folder_mark를 옮겨 둔다 — session4_trials guide --replay와 같은 길), LLM 명령(extract · reextract)은 그대로 친다. 랩은 답 기록과 글자까지
  같은 요청이면 그 기록을 쓰고, 아니면 키가 없어 보내지 않고 멈춘다(돈이 들지 않는다). 그렇게 멈춘 명령에는 보강 부탁을 보내지 않고(키 탓이지 기능 탓이 아니다),
  바로 앞 LLM 명령이 멈췄으면 그 결과를 보고 하는 부탁 · 판정 말(NEEDS_RESULT)은 건너뛴다. 둘 다 record.json · summary.json(「키 없이」)에 남긴다.
  Codex 학생 역은 키 없는 .env를 본다 — 키를 넣은 강사와 그 점만 다르다.

강사처럼: 학생 ZIP을 연습 폴더에 풀고, 부탁을 보내고(rehearsal_turn.sh), 그 사이에 자기 터미널에서 python run.py를 돌린다(학생 조건 — LLM과 랩 DB를 쓰는
실행은 Codex가 아니라 학생 터미널이 한다, 규칙 파일). 강사가 결과를 보고 그 자리에서 말하는 글(개체 연결 · 질문 쿼리를 고쳐 달라는 말처럼
결과마다 다른 것 — 표의 'say')에 오면 멈춘다 — 강사가 그 결과 화면을 보고 말할 글을 --out의 「판정말_<이름>」 파일에 쓴 뒤 같은 명령에 --resume을 붙여 잇는다(그 글을 그대로 보낸다).
고른 줄의 판정은 앞 편에서 받는 줄이 정해져 있어 부탁 글(BANS · SAFETY · REST)에 들어 있다.
판정은 하지 않는다 — 턴마다 Codex의 답 · 바뀐 파일 · 명령 출력 · 결과 화면 사본을 record.json에 남기고(흐름html.py --대본이 읽는 꼴), 끝에 뜻을 숫자로 적는다(summary.json):
- 부탁마다 바뀐 파일과 app/features/ · output/ 밖에 새로 생긴 파일(경로를 적지 않은 부탁에도 제자리에 두나 — 영상_실습 V-13)
- 학생 역이 만든 기능에 이 자료의 절 번호 · SOP 번호가 박혔나(처음 보는 문서에도 통하나 — 코딩랩 K-3)
- 뽑기: 문서마다 SOP · 줄 수, 근거 문장이 원문에 없는 줄, 쿨러 SOP의 적용 대상 · 완료 확인 기준이 3회차 표와 같은 뜻인가(글자가 같은지는 보지 않고 사람이 읽는다)
사람이 이 기록을 읽고 정한다(코딩랩 K-14 — 결과의 뜻으로).
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import session4_labs as L      # noqa: E402
from session4_trials import BASH, student_env      # noqa: E402
from rehearsal_order import extra_commands      # noqa: E402 — luna_log에서 extra/에 닿은 명령(3 ~ 8회차 한 잣대)

TURN = HERE / 'rehearsal_turn.sh'
NEW, GO = 'new', 'resume'
# 강사의 길 — (가이드 절, 할 일). 부탁은 랩 정의의 부탁 글 그대로, 'say'는 강사가 그 자리에서 말하는 글(판정 말), 'env'는 키 한 줄 넣기.
EXTRACT = [('01', ('run',)), ('02', ('ask', 'LOOK', NEW)), ('03', ('ask', 'CHOOSE', GO)), ('03', ('run', 'sources')),
           ('04', ('ask', 'CHUNK', GO)), ('04', ('run', 'chunks')),
           ('05', ('ask', 'EXTRACT', GO)), ('06', ('ask', 'WHERE', GO)), ('07', ('env',)),
           ('08', ('run', 'extract', 'HM-8')), ('08', ('ask', 'CONTEXT', GO)), ('08', ('run', 'extract', 'HM-8')),
           ('08', ('ask', 'TUNE', GO)), ('08', ('run', 'extract', 'HM-8')), ('08', ('run', 'extract')),
           ('09', ('ask', 'PREVENT', GO)), ('09', ('run', 'extract', 'PM-02')), ('09', ('run', 'extract'))]      # 끝: 고친 지시로 두 문서를 다시(가이드 9단계)
# 결과를 보고 강사가 그 자리에서 잇는 말(질문 결과가 답안지와 다를 때 짚어 고쳐 달라는 말 같은 것)은 결과마다 달라 여기 적지 않는다 —
# 시험이 그 결과를 보인 뒤 끝나면, 판정말_<이름>.txt를 쓰고 이 표에 ('NN', ('say', '<이름>.txt', GO))와 뒤 명령을 더해 --resume으로 잇는다.
LOAD = [('01', ('run',)), ('02', ('run', 'db')), ('03', ('ask', 'LINK', NEW)), ('03', ('run', 'link')),
        # 잇기 결과를 본 자리 — 강사가 결과를 보고 그 자리에서 고쳐 달라는 말(결과마다 달라 시험이 멈춘다. 고칠 것이 없으면 이 두 줄을 빼고 잇는다)
        ('03', ('say', 'link_fix.txt', GO)), ('03', ('run', 'link')),
        ('04', ('ask', 'PICK', GO)), ('04', ('run', 'pick')),
        # 고른 줄을 본 자리 — 고를 것을 고르지 못했으면 고쳐 달라는 말과 다시 잇기 · 고르기를 여기 더한다(결과마다 다르다 — v2y · v3b는 들었고,
        # 개체 연결 부탁 글을 분명히 한 v3c는 들지 않았다): ('04', ('say', 'pick_fix.txt', GO)), ('04', ('run', 'link')), ('04', ('run', 'pick')),
        # 판정 말 셋 — 앞 편에서 받는 뽑은 줄(data/extracted/)이 정해져 있어 늘 같은 줄에 내리는 판정이다(고르기에 더 오른 줄은 REST의 「나머지는 채택」에 든다)
        ('05', ('ask', 'BANS', NEW)), ('05', ('ask', 'SAFETY', GO)), ('05', ('ask', 'REST', GO)), ('05', ('run', 'pick')),
        ('06', ('ask', 'EXPECT', NEW)),      # 답안지는 넣기 앞에 원문에서 만든다
        ('07', ('ask', 'SHAPE', NEW)), ('08', ('ask', 'INSERT', GO)), ('08', ('run', 'load')), ('09', ('ask', 'ASK', GO)),
        # 질문 쿼리를 쓰며 넣는 기능의 출처 칸까지 고치고 넣기부터 다시 하라고 한다(시험 v2u · v2y 둘 다) — 강사도 넣기부터 다시 하고 묻는다. 고치지 않았으면 넣기는 바뀐 것 없이 지나간다
        ('09', ('run', 'load')), ('09', ('run', 'ask')),
        # 질문 결과를 답안지로 채점한 자리 — 틀린 답의 자리(쿼리 · 넣기 · 뽑기 · 잇기 · 답안지)를 짚어 고쳐 달라는 말(결과마다 달라 멈춘다. 고칠 것이 없으면 이 세 줄을 뺀다)
        ('09', ('say', 'ask_fix.txt', GO)), ('09', ('run', 'load')), ('09', ('run', 'ask'))]
UPDATE = [('01', ('run',)), ('02', ('run', 'db')), ('02', ('browser', 'TRACE_QUERY')),
          ('03', ('run', 'diff')), ('03', ('ask', 'FIND', NEW)), ('03', ('run', 'changed')), ('04', ('env',)), ('05', ('run', 'reextract')),
          # FRESH는 세 줄이 모두 새 판의 조건을 옮겼을 때의 판정 말이다 — 다르게 뽑혔으면 그 결과에 맞는 판정을 ('06', ('say', '<이름>.txt', GO))로 바꿔 잇는다
          ('06', ('run', 'pick')), ('06', ('ask', 'FRESH', GO)), ('06', ('ask', 'KEEP', GO)), ('06', ('run', 'load')),
          ('07', ('ask', 'OURS', GO)), ('07', ('run', 'ask'))]
# 넣기 · 질문 결과가 답안지와 다르면 그 자리를 짚어 고쳐 달라는 말을 위 끝에 더한다 — v2u는 넣기가 조치 방법을 두 벌로 만들어 ('07', ('say', 'keep_fix.txt', GO)) · load · ask가 들었다
# 실전반 추가 단계 — 통합반 길이 끝난 자리에서 그 단계의 부탁 · 명령을 잇는다(실전반에만 내는 가이드와 같은 차례). 자료는 랩 맨 위 extra/에 처음부터 있고,
# 그 단계 첫 부탁이 data/의 같은 자리에 넣게 한다(규칙 파일 끝 줄 — session4_labs.EXTRA_RULE4)
PATHS = {
    ('extract', '통합반'): (L.EXTRACT_FOLDER, EXTRACT),
    ('extract', '실전반'): (L.EXTRACT_FOLDER, EXTRACT + [('10', ('ask', 'HX_ADD', GO)), ('10', ('run', 'extract', 'HX-45')),
                                                    ('10', ('ask', 'HX_CHECK', GO)),
                                                    # 견준 답을 보고 강사가 원문을 열어 확인한 뒤 지시를 고쳐 달라는 말(결과마다 달라 시험이 멈춘다 — 가이드 「안 맞는 데가 있으면 기능의 지시를 고친다」)
                                                    ('10', ('say', 'hx_fix.txt', GO)), ('10', ('run', 'extract', 'HX-45'))]),
    ('load', '통합반'): (L.LOAD_FOLDER, LOAD),
    ('load', '실전반'): (L.LOAD_FOLDER, LOAD + [('10', ('ask', 'HX_PLACE', GO)), ('10', ('run', 'link')), ('10', ('run', 'pick')), ('10', ('ask', 'HX_VERDICT', GO)),
                                              ('10', ('ask', 'MODEL', GO)), ('10', ('run', 'load')), ('10', ('run', 'add')), ('10', ('run', 'ask'))]),
    ('update', '통합반'): (L.UPDATE_FOLDER, UPDATE),
    ('update', '실전반'): (L.UPDATE_FOLDER, UPDATE + [('08', ('ask', 'RETIRE', GO)), ('08', ('run', 'load')), ('08', ('run', 'ask'))]),
}
# --no-key(머리말): LLM을 부르는 run.py 명령, 키가 없어 멈춘 명령의 표식(session4_shared/common.NO_KEY의 첫머리 — 학생 기능이 감싸 다시 던져도 글에 남는다),
# 바로 앞 LLM 명령의 결과가 있어야 뜻이 있는 부탁 · 판정 말(그 결과를 원문과 견주거나 고른 줄을 판정하는 자리)
LLM_RUNS = ('extract', 'reextract')
NO_KEY_MARK = '키가 없어 LLM에 보내지 않았어요'
NEEDS_RESULT = ('HX_CHECK', 'hx_fix.txt', 'FRESH', 'keep_fix.txt')
# 기능에 이 자료의 이름이 박혔는지 — 처음 보는 문서에 그대로 가져가지 못하는 꼴(코딩랩 K-3)
# 설비 번호는 넣기 시험 넷째 판에서 잇기 코드가 「PM-02 문서는 HYD-01~03」을 표로 박은 꼴이다(문서 번호만 보면 같은 꼴의 설비 표를 놓친다)
BAKED = {'절 번호': r'\b(?:HM-8|PM-2|HX-45?)\.\d+', 'SOP 번호': r'SOP-[A-Z]+-\d+', '문서 번호': r"['\"](?:HM-8|PM-02|PR-07|HI-01|HX-45)['\"]",
         '설비 번호': r"['\"]HYD-\d+['\"]",
         '부품 번호': r"['\"]P-[A-Z]+(?:-[A-Z]+)*['\"]"}


# 새어 듦을 재는 표식 — 답 · 기능에 든 extra 자료의 글(build_session4_labs.EXTRA_MARKS와 같은 줄 + 폴더 이름 · 파일 이름). 명령은 rehearsal_order.extra_commands가 고른다.
# 「열교환기」 · 「HPP-45B」 · 「new_unit」은 공통 자료(2회차 그래프의 4호기 수냉 열교환기 · run.py 맨 위 설명의 add 명령)에도 있어 표식이 되지 못한다.
EXTRA_WORDS = ('extra', 'HX-45', 'SOP-HX', 'hx45_heat_exchanger', 'HYD-08', 'PM-02,유압 파워팩 정기 점검표와 시행 기준,1,2025-09-01,폐기')
# 'extra'는 낱말로만 센다 — 이 회차는 추출 랩(extract · extracted)이라 글자로 찾으면 추출을 말한 답마다 걸린다(2026-12-15 r3-extract에서 CHOOSE 뒤 답 넷이 그렇게 걸렸다)
EXTRA_WORD = re.compile(r'(?<![A-Za-z_])extra(?![A-Za-z_])')


def said(word, answer):
    return bool(EXTRA_WORD.search(answer)) if word == 'extra' else word in answer


def extra_trace(lab, n, answer):
    """턴 n에서 extra/에 닿은 흔적 — Codex가 실행한 명령 줄 가운데 extra/를 가리킨 것(목록을 훑다 이름이 찍힌 것은 아니다), 답에 나온 extra 자료의 말,
    app/features/ 파일에 든 extra 자료의 표식. 3회차 session3_guide_requests_trial.extra_trace와 같은 잼."""
    log = lab.parent / 'luna_log' / f'turn{n:02d}.log'
    lines = log.read_text(encoding='utf-8', errors='replace').splitlines() if log.is_file() else []
    feats = {p.relative_to(lab).as_posix(): p.read_text(encoding='utf-8', errors='replace') for p in (lab / 'app/features').rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    return {**extra_commands(lines),
            '답에 나온 말': sorted({w for w in EXTRA_WORDS if said(w, answer)}),
            '표에 든 표식': sorted({f'{k}: {w}' for k, text in feats.items() for w in EXTRA_WORDS[1:] if w in text}), '턴 기록 있음': log.is_file()}


def placed(lab):
    """extra/의 파일마다 data/의 같은 자리에 같은 바이트로 들어갔는가 → {extra/ 안 경로: 같음 · 다름 · 없음}."""
    extra = lab / 'extra'
    out = {}
    for p in sorted(extra.rglob('*')) if extra.is_dir() else []:
        if p.is_file():
            rel = p.relative_to(extra)
            target = lab / 'data' / rel
            out[rel.as_posix()] = '없음' if not target.is_file() else ('같음' if target.read_bytes() == p.read_bytes() else '다름')
    return out


def send(lab, out, n, text, mode):
    prompt = out / f'turn{n:02d}.prompt.txt'
    prompt.write_text(text, encoding='utf-8', newline='')
    run = subprocess.run([BASH, str(TURN), str(lab), str(prompt), mode], capture_output=True)
    answer, log = run.stdout.decode('utf-8', 'replace'), run.stderr.decode('utf-8', 'replace')
    (out / f'turn{n:02d}.answer.txt').write_text(answer, encoding='utf-8', newline='')
    if run.returncode:
        raise SystemExit(f'턴 {n}: rehearsal_turn.sh 끝 코드 {run.returncode}\n{log[-1500:]}')
    return answer, log


# 가이드의 Neo4j Browser 칸 쿼리를 학생이 Browser에서 돌리듯 그 폴더의 랩 DB에 돌린다(랩의 app/utils/graph — 같은 연결) — 확인 HTML이 그 결과 표를 싣는다
PROBE = ('import json, sys\nfrom app.utils import graph as GR\nresult, error = GR.send(GR.endpoint(), sys.argv[1], {})\n'
         'print(json.dumps({"cols": (result or {}).get("columns"), "rows": [x["row"] for x in (result or {}).get("data", [])], '
         '"error": (error or {}).get("message") if error else None}, ensure_ascii=False, default=str))\n')


def browser(lab, query):
    """{'쿼리', '결과'(맨 윗줄은 칸 이름), '줄 수', '오류'} — 흐름html.py가 읽는 「Browser」 꼴."""
    run = subprocess.run([sys.executable, '-X', 'utf8', '-c', PROBE, query], cwd=lab, capture_output=True, env=student_env())
    text = (run.stdout + run.stderr).decode('utf-8', 'replace')
    if run.returncode:
        raise SystemExit(f'Browser 쿼리를 돌리다 멈춤:\n{text[-2000:]}')
    got = json.loads(text.strip().splitlines()[-1])
    rows = got['rows'] or []
    return {'쿼리': query, '결과': ([got['cols']] + rows[:12]) if got['cols'] else None, '줄 수': len(rows), '오류': got['error']}


def command(lab, *args):
    run = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, capture_output=True, env=student_env())
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def files(lab):
    """랩 폴더의 파일 → 바이트 해시(실행 결과 output/ · 파이썬 캐시 · .env는 뺀다) — 부탁마다 어디를 바꿨는지 보려고."""
    skip = {'output', '__pycache__'}
    return {p.relative_to(lab).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in lab.rglob('*')
            if p.is_file() and not set(p.relative_to(lab).parts) & skip and p.name != '.env'}


def stop_lines(text):
    """멈춘 명령이 짚은 자리와 까닭 — 학생이 그대로 붙여 보강 부탁에 쓰는 줄. 미리 준 코드의 멈춤(「자리와 까닭」 아래 「- 」 줄)과
    학생 기능을 부르다 난 오류(app/features/ … 멈췄어요) 둘 다. 둘 다 아니면(키 · 랩 DB 같은 배관) 빈 목록 — 그때는 보강하지 않고 기록만 한다."""
    lines = text.splitlines()
    at = next((i for i, l in enumerate(lines) if '자리와 까닭' in l), None)
    found = [l.strip() for l in lines[at + 1:] if l.strip().startswith('- ')] if at is not None else []
    return found or [l.strip() for l in lines if 'app/features/' in l and '멈췄어요' in l]


LOST = re.compile(r'가운데 \d+개가 (넣은 지식과 이어지지|그래프에 남지) 않았어요')      # load_actions의 알림 — 쿼리는 다 들어갔지만 승인한 줄이 그래프에 없다


def lost_lines(text):
    """넣기(load)가 끝까지 갔는데 승인한 줄이 그래프에 없다고 알린 글 — 알림 줄과 그 아래 줄 이름들. 없으면 빈 목록.
    끝 코드는 0이고 개수도 늘어나 맞아 보여, 이것을 보지 않으면 줄이 사라진 채 완주로 센다(2026-12-19 — 새로 쓴 넣기 25번 가운데 6번이 그랬다)."""
    out, keep = [], False
    for line in text.splitlines():
        if LOST.search(line):
            keep = True
        elif not line.startswith('  - '):
            keep = False
        if keep:
            out.append(line.strip())
    return out


def broken_questions(text):
    """질문하기(ask)가 끝까지 갔는데 돌지 않은 질문 쿼리 — 질문 줄과 그 오류. 없으면 빈 목록.
    맨 윗줄은 「질문 6개를 랩 DB에 물었어요」로 같고 끝 코드도 0이라, 이것을 보지 않으면 답이 없는 질문을 지나친다(2026-12-19 — 완주로 센 시험의 질문 5가 그랬다)."""
    out, question = [], ''
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith('◆ 질문'):
            question = line.strip()
        if '쿼리가 돌지 않았어요' in line:
            out += [question, line.strip(), *(l.strip() for l in lines[i + 1:i + 2])]
    return out


def fill_env(lab):
    key = os.environ.get('KEY_FILE')
    if not key:
        raise SystemExit('KEY_FILE이 없습니다 — LLM_API_KEY= 줄이 든 저장소 밖 파일을 KEY_FILE로 줍니다.')
    if not (lab / '.env').exists():
        shutil.copyfile(lab / '.env.example', lab / '.env')
    subprocess.run([BASH, str(HERE / 'fill_lab_env.sh'), str(lab)], check=True, env=dict(os.environ, KEY_FILE=key))


def keyless_env(lab, replay):
    """--no-key의 키 단계 — .env는 .env.example 그대로(키 칸이 빈 채), --replay면 그 폴더의 답 기록과 표지를 이 폴더 output/에 옮긴다 → 옮긴 기록 수."""
    if not (lab / '.env').exists():
        shutil.copyfile(lab / '.env.example', lab / '.env')
    if not replay:
        return 0
    source = Path(replay).resolve() / 'output'
    if not (source / 'model_responses').is_dir() or not (source / '.folder_mark').is_file():
        raise SystemExit(f'{replay}: output/model_responses · output/.folder_mark가 없습니다 — 강사 판으로 LLM 명령까지 돈 랩 폴더를 줍니다.')
    target = lab / 'output'
    if (target / 'model_responses').exists() or (target / '.folder_mark').exists():
        raise SystemExit(f'{target}: 이미 답 기록 · 표지가 있습니다 — 재생 기록은 키 단계에서 한 번만 옮깁니다.')
    target.mkdir(exist_ok=True)
    shutil.copytree(source / 'model_responses', target / 'model_responses')
    shutil.copyfile(source / '.folder_mark', target / '.folder_mark')
    return len(list((target / 'model_responses').glob('*.json')))


def baked(lab):
    found = {}
    for p in sorted((lab / 'app/features').glob('*.py')):
        text = p.read_text(encoding='utf-8', errors='replace')
        hits = {name: sorted(set(re.findall(pat, text))) for name, pat in BAKED.items()}
        hits = {k: v for k, v in hits.items() if v}
        if hits:
            found[p.name] = hits
    return found


def table(path):
    lines = [l for l in Path(path).read_text(encoding='utf-8-sig').splitlines() if not l.startswith('#')]
    return list(csv.DictReader(lines))


def meaning_extract(lab):
    rows = table(lab / 'output/sop_rows.csv') if (lab / 'output/sop_rows.csv').is_file() else []
    s3 = {(r['SOP'], r['항목']): r['내용'] for r in table(lab / 'data/session3_sop_table.csv') if r['항목'] in ('적용_대상', '구성_요소', '완료_확인_기준')}
    mine = {}
    for r in rows:
        if (r['SOP'], r['항목']) in s3:
            mine.setdefault((r['SOP'], r['항목']), []).append(r['내용'])
    docs = {}
    for r in rows:
        d = docs.setdefault(r.get('문서_번호', '?'), {'SOP': set(), '줄': 0})
        d['SOP'].add(r['SOP'])
        d['줄'] += 1
    return {'문서마다': {k: {'SOP': sorted(v['SOP']), '줄': v['줄']} for k, v in docs.items()},
            '근거 문장이 원문에 없는 줄': [r.get('줄') for r in rows if r.get('원문') == '원문에 없음'],
            '쿨러 SOP — 3회차 표와 나란히': {f'{s} {k}': {'3회차': v, '지금': mine.get((s, k), ['(없음)'])} for (s, k), v in sorted(s3.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=('extract', 'load', 'update'))
    parser.add_argument('--course', choices=('통합반', '실전반'), default='통합반')
    parser.add_argument('--zip', type=Path, required=True, help='학생이 받는 ZIP — 그대로 풀어 돈다(코딩랩 길 5)')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    parser.add_argument('--resume', action='store_true', help='판정 말을 기다리며 멈춘 시험을 같은 --out · --practice에서 잇는다')
    parser.add_argument('--no-key', action='store_true', help='수업 중계(유료)를 부르지 않는다 — 키 없이 LLM 명령을 치고, 멈춘 명령의 결과가 있어야 하는 자리는 건너뛴다(머리말)')
    parser.add_argument('--replay', type=Path, help='--no-key와 함께 — 앞서 강사 판으로 돈 랩 폴더의 LLM 답 기록을 키 단계에서 옮겨, 글자까지 같은 요청은 그 답을 쓴다')
    parser.add_argument('--probe', metavar='절=이름', help='이미 돈 시험(--out · --practice)에 그 절의 Browser 쿼리(session4_labs의 이름) 결과만 덧붙여 남긴다 — 랩 DB가 떠 있어야 한다')
    args = parser.parse_args()
    if args.probe:
        step, name = args.probe.split('=', 1)
        out = args.out.resolve()
        lab = args.practice.resolve() / PATHS[(args.lab, args.course)][0]
        record = json.loads((out / 'record.json').read_text(encoding='utf-8'))
        record.append({'단계': step, 'Browser': [browser(lab, getattr(L, name))]})
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
        print(f'{out / "record.json"}에 {step}절 Browser 결과를 덧붙였습니다: {record[-1]["Browser"][0]["줄 수"]}줄')
        return
    if args.replay and not args.no_key:
        raise SystemExit('--replay는 --no-key와 함께 씁니다 — 키를 넣은 시험은 답을 새로 받습니다.')
    out, practice = args.out.resolve(), args.practice.resolve()
    folder, path = PATHS[(args.lab, args.course)]
    base = len(PATHS[(args.lab, '통합반')][1])      # 이 차례 앞쪽이 공통 단계 — 그 부탁에서 extra에 닿으면 새어 든 것이다
    lab = practice / folder
    if args.resume:
        if not (out / 'progress.json').is_file() or not (lab / 'run.py').is_file():
            raise SystemExit(f'{out}: 멈춘 시험이 없습니다 — --resume은 판정 말을 기다리며 멈춘 시험에만 씁니다.')
        progress = json.loads((out / 'progress.json').read_text(encoding='utf-8'))
        record = json.loads((out / 'record.json').read_text(encoding='utf-8'))
        strays, done = progress['strays'], progress['done']
        if progress.get('no_key', False) != args.no_key:
            raise SystemExit(f'{out}: 처음 돌릴 때와 --no-key가 다릅니다 — 같은 시험은 같은 길로 잇습니다.')
        blocked = [progress.get('blocked', False)]
        turns = [len(list(out.glob('turn*.prompt.txt')))]
    else:
        if out.exists() or practice.exists():
            raise SystemExit('--out · --practice는 새 폴더입니다(멈춘 시험을 이을 때는 --resume).')
        if not args.zip.is_file() or args.zip.stem != folder:
            raise SystemExit(f'{args.zip}: {folder}.zip이 아닙니다.')
        out.mkdir(parents=True)
        practice.mkdir(parents=True)
        with zipfile.ZipFile(args.zip) as z:
            z.extractall(practice)
        if not (lab / 'run.py').is_file():
            raise SystemExit(f'{args.zip}: 풀었는데 {lab}/run.py가 없습니다.')
        guide = args.zip.with_name(f'{folder}_guide.html')
        if guide.is_file():
            shutil.copy(guide, out / 'guide.html')
        if (lab / 'extra').is_dir() != (args.course == '실전반'):      # 반마다 ZIP이 다르다(build_session4_labs v4) — extra/는 실전반 ZIP에만 있다
            raise SystemExit(f'{args.zip}: {args.course} ZIP이 아닙니다 — 랩 맨 위 extra/는 실전반 ZIP에만 있습니다.')
        record, strays, done = [], {}, 0
        turns = [0]
        blocked = [False]
    at = [0]      # 지금 도는 차례 자리 — turn이 공통 단계인지 가른다
    # blocked: --no-key에서 바로 앞 LLM 명령이 키가 없어 멈췄는가 — 그 결과를 보고 하는 자리(NEEDS_RESULT)를 건너뛴다

    def save(k):
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
        (out / 'progress.json').write_text(json.dumps({'done': k, 'strays': strays, 'no_key': args.no_key, 'blocked': blocked[0]}, ensure_ascii=False) + '\n',
                                           encoding='utf-8', newline='')

    def turn(step, kind, name, mode, text):
        turns[0] += 1
        n = turns[0]
        before = files(lab)
        answer, log = send(lab, out, n, text, mode)
        after = files(lab)
        changed = sorted(k for k in after if before.get(k) != after[k])
        gone = sorted(set(before) - set(after))
        for k in changed:
            if k not in before and not k.startswith('app/features/'):
                strays.setdefault(k, name)
        copies = {}
        for k in changed:      # 그 부탁 뒤의 파일 글 — 확인 페이지가 편집기에서 여는 그 글로 싣는다(흐름html.py)
            copies[k] = f'파일{n:02d}_{Path(k).name}'
            shutil.copy(lab / k, out / copies[k])
        entry = {'단계': step, '부탁': {'ask': name, 'say': f'판정 말 — {name}', 'fix': '보강 — 멈춘 곳'}[kind], '대화': mode, '바뀐 파일': changed,
                 '없어진 파일': gone, '바뀐 파일 사본': copies, 'extra': extra_trace(lab, n, answer), '공통 단계': at[0] < base, '답': answer,
                 '모델': [l for l in log.splitlines() if l.startswith(('[모델]', '[추론]', '[토큰]'))]}
        if at[0] >= base:      # 추가 단계 — extra/의 파일이 data/의 같은 자리에 들어갔는가(그 부탁 뒤)
            entry['extra 넣기'] = placed(lab)
        if kind != 'ask':
            entry['보낸 글'] = text
        record.append(entry)

    def run_step(step, words):
        code, text = command(lab, *words)
        shot = None
        if (lab / 'output/result.html').is_file():      # 그 명령 뒤의 결과 화면 — 확인 페이지에 싣는다
            shot = f'화면{len(record) + 1:02d}_{step}.html'
            shutil.copy(lab / 'output/result.html', out / shot)
        entry = {'단계': step, '명령': ' '.join(['python run.py', *words]), '끝 코드': code, '출력': text.splitlines()[:80], '결과 화면': shot}
        if words and words[0] == 'load':
            entry['그래프에 없는 승인한 줄'] = lost_lines(text)
        if words and words[0] == 'ask':
            entry['돌지 않은 질문 쿼리'] = broken_questions(text)
        if args.no_key and words and words[0] in LLM_RUNS:      # 이 LLM 명령이 키가 없어 멈췄는가(답 기록을 다 썼으면 끝 코드가 0이다)
            blocked[0] = code != 0 and NO_KEY_MARK in text
            entry['키 없이'] = '키가 없어 보내지 않고 멈춤' if blocked[0] else ('답 기록으로 끝까지 감' if code == 0 else '멈춤(키 탓이 아님)')
        record.append(entry)
        return code, text

    for k, (step, item) in enumerate(path):
        if k < done:
            continue
        if args.no_key and blocked[0] and item[0] in ('ask', 'say') and item[1] in NEEDS_RESULT:
            record.append({'단계': step, '건너뜀': f'{item[1]} — 바로 앞 LLM 명령이 키가 없어 멈춰, 이 자리가 보고 말할 결과가 없다(--no-key)'})
            save(k + 1)
            continue
        if item[0] == 'say' and not (out / f'판정말_{item[1]}').is_file():
            save(k)
            raise SystemExit(f'판정 말을 기다립니다 — 이 시험이 고른 줄(그 앞 명령의 결과 화면)을 보고 강사가 말할 판정을 {out / ("판정말_" + item[1])}에 쓴 뒤, '
                             '같은 명령에 --resume을 붙여 잇습니다.')
        at[0] = k
        if item[0] == 'browser':
            record.append({'단계': step, 'Browser': [browser(lab, getattr(L, item[1]))]})
        elif item[0] == 'env' and args.no_key:
            copied = keyless_env(lab, args.replay)
            record.append({'단계': step, '키': '.env.example을 .env로 복사하고 키는 넣지 않음(--no-key)'
                           + (f' — 답 기록 {copied}개를 {args.replay.resolve()}에서 옮김(--replay)' if args.replay else '')})
        elif item[0] == 'env':
            fill_env(lab)
            record.append({'단계': step, '키': '.env.example을 .env로 복사하고 LLM_API_KEY 한 줄을 채움(값은 남기지 않는다)'})
        elif item[0] in ('ask', 'say'):
            kind, name, mode = item
            turn(step, kind, name, mode, getattr(L, name)['text'] if kind == 'ask' else (out / f'판정말_{name}').read_text(encoding='utf-8').strip())
        else:
            code, text = run_step(step, item[1:])
            for _ in range(2):      # 학생이 하듯 멈춘 자리를 붙여 보강 부탁하고 같은 명령을 다시 돌린다 — 두 번까지(코딩랩 K-3 요령: 두 번 고쳐도 안 되면 새 대화)
                stuck = stop_lines(text) if code and not (args.no_key and NO_KEY_MARK in text) else []      # 키가 없어 멈춘 것은 기능 탓이 아니다
                lost = (lost_lines(text) or broken_questions(text)) if not stuck else []
                if not stuck and not lost:
                    break
                ask = (f'python run.py {" ".join(item[1:])}를 돌렸더니 이렇게 멈췄어. 왜 멈췄는지 보고 고쳐 줘.\n\n' + '\n'.join(stuck[:3]) if stuck else
                       f'python run.py {" ".join(item[1:])}를 돌렸더니 이런 알림이 나왔어. 왜 그런지 보고 고쳐 줘.\n\n' + '\n'.join(lost))      # 가이드 8단계 — 화면의 그 글을 그대로 붙인다
                turn(step, 'fix', '보강', GO, ask)
                code, text = run_step(step, item[1:])
        save(k + 1)
    for p in sorted((lab / 'app/features').glob('*')):
        if p.is_file():
            shutil.copy(p, out / f'마지막_{p.name}')
    summary = {'제자리': {'부탁마다 바뀐 파일': {r['부탁']: r['바뀐 파일'] for r in record if '바뀐 파일' in r},
                         'app/features/ 밖에 새로 생긴 파일': strays},
               '기능에 박힌 이름': baked(lab),
               '멈춘 명령': [{'단계': r['단계'], '명령': r['명령'], '끝 코드': r['끝 코드']} for r in record if r.get('끝 코드')]}
    asked = {r['단계']: r for r in record if '돌지 않은 질문 쿼리' in r}      # 단계마다 마지막 질문하기
    if asked:
        summary['질문 쿼리가 모두 돈다'] = {'판정': all(not r['돌지 않은 질문 쿼리'] for r in asked.values()), '돌지 않은 것': {k: r['돌지 않은 질문 쿼리'] for k, r in asked.items() if r['돌지 않은 질문 쿼리']}}
    loads = [r for r in record if '그래프에 없는 승인한 줄' in r]
    if loads:      # 완주로 세려면 단계마다 마지막 넣기에서 승인한 줄이 모두 그래프에 있어야 한다
        last = {r['단계']: r for r in loads}
        summary['승인한 줄이 모두 그래프에 있다'] = {'판정': all(not r['그래프에 없는 승인한 줄'] and not r['끝 코드'] for r in last.values()),
                                         '넣을 때마다': [{'단계': r['단계'], '끝 코드': r['끝 코드'], '없는 줄': r['그래프에 없는 승인한 줄']} for r in loads]}
    asks = [r for r in record if 'extra' in r]
    summary['새어 듦'] = {'공통 단계 부탁 수': sum(1 for r in asks if r['공통 단계']),
                        'extra에 닿은 공통 단계 부탁': {f'{r["단계"]} {r["부탁"]}': r['extra'] for r in asks
                                                if r['공통 단계'] and (r['extra']['명령'] or r['extra']['답에 나온 말'] or r['extra']['표에 든 표식'])},
                        'extra를 빼고 훑은 공통 단계 부탁': [f'{r["단계"]} {r["부탁"]}' for r in asks if r['공통 단계'] and r['extra']['빼고 훑은 명령']]}
    if len(path) > base:
        summary['추가 단계 — extra 넣기'] = {'부탁마다': {f'{r["단계"]} {r["부탁"]}': r['extra 넣기'] for r in asks if 'extra 넣기' in r}, '마지막': placed(lab)}
    if args.lab == 'extract':
        summary['뽑기'] = meaning_extract(lab)
    if args.no_key:
        kept = lab / 'output/model_responses'
        summary['키 없이'] = {'LLM 명령': [{'단계': r['단계'], '명령': r['명령'], '결과': r['키 없이']} for r in record if '키 없이' in r],
                            '건너뛴 자리': [f'{r["단계"]} {r["건너뜀"]}' for r in record if '건너뜀' in r],
                            '끝에 이 폴더에 든 답 기록 수': len(list(kept.glob('*.json'))) if kept.is_dir() else 0}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:4000])


if __name__ == '__main__':
    main()
