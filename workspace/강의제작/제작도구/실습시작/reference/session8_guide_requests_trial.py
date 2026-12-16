"""통합 8회차 VS Code 랩 둘(approval-lab · review-eval-lab)을 실습 흐름의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다
— 코딩랩 「녹화 전 시험 넷」 ③(가이드 부탁 그대로). 유료(Codex 한도 · 수업 중계).

부탁 글의 정본은 흐름(`구성/통합반/08회차/실습흐름.md`) 한 곳이다 — 그 실습 절의 「> 「…」」 줄을 차례로 읽어 글자 그대로 보낸다(5회차 도구의 asks_of).
학생 터미널의 명령은 가이드(session8_lab_guides — 생성기가 랩 옆에 쓰는 가이드의 원고)의 명령 그대로 친다. 맡길 일 글도 가이드 원고 한 곳에서 읽는다.

사람이 정하는 자리에서는 멈춘다 — 미리 적은 결정을 보내지 않는다(7회차 ③: 미리 적은 답은 실제로 나온 것과 어긋났다).
  - VS Code 1 9단계(승인 · 고쳐서 승인 · 반려)와 실전반 덧붙임의 결정: 그 앞까지 돌고 멈춘다. 사람이 승인 대기(<out>/pending_*.txt · 랩 output/pending/)와
    답안지 · 원문 줄을 대 보고 정한 결정을 걸음 JSON으로 --이어 준다.
  - VS Code 2 10단계(어긋나면 원인부터 묻기 — 흐름 글에 「…번」 · 「(… 붙인다)」 자리가 있다): 다시 채점한 뒤 멈춘다. 어긋난 과제가 있으면 그 자리를 채운 글을,
    없으면 빈 걸음([])을 --이어 준다(흐름: 처음부터 다 맞으면 이 단계는 건너뛴다).
  걸음 JSON = [[단계, "run", "<python run.py 뒤의 말>", …], [단계, "fill", "<채운 부탁 글>"], [단계, "say", "<그 자리에서 보탠 부탁>"]] — 차례대로 한 뒤 길의 나머지를 잇는다.
정비 요청 서버(학생은 다른 터미널에서 python ../maintenance-system/request_server.py — 8765)는 이 시험 사본에서만 빈 포트로 옮겨 띄우고(session8_trials의
patch_port · Server — 학생 ZIP은 그대로), 명령의 8765도 그 포트로 바꿔 친다. 멈출 때 · 끝날 때 서버를 끄고(taskkill /T) 포트가 닫혔는지 본다.
명령 앞마다 app/features 아래 agent.json에 8765가 새로 적혔으면 그 포트로 바꾸고 기록에 남긴다(Codex가 새로 지은 설정 — 학생 PC에서는 맞는 값이다).

쓰는 법(저장소 루트에서, PYTHONUTF8=1):
  <py> reference/session8_guide_requests_trial.py approval|review --zip <학생 ZIP> --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더>/<작업 폴더 이름>/<새 이름>
       [--course 실전반] [--no-llm]      — --zip은 그 과정의 실습 ZIP(생성기 --dest의 <과정>/<랩>.zip — 두 반 ZIP이 따로다). 실전반 바퀴는 실전반 ZIP으로
       공통 과정을 돌고, 그 길을 끝낸 같은 폴더 · 같은 대화에서 추가 단계를 잇는다(그 단계의 자료는 실전반 ZIP의 랩 맨 위 extra/에 처음부터 있다 — VS Code 1은
       가이드 명령대로 2호기 수시 점검 기록을 extra/에서 정비 시스템으로 옮겨 넣고 잇는다, session8_trials.move_record). 통합반 ZIP에는 extra/가 없다
  <py> reference/session8_guide_requests_trial.py approval|review [--course 실전반] --plan     — 차례만 찍는다(아무것도 부르지 않는다)
  <py> reference/session8_guide_requests_trial.py approval|review --이어 <걸음 JSON> --out <그 바퀴의 --out> --practice <그 바퀴의 --practice> [--course 실전반]
  --no-llm: 수업 중계(LLM)를 부르는 명령(agent · ask · eval)과 키 넣기, 그 명령만 쓰는 그래프 올리기(load — 랩 DB)를 치지 않고 기록에 「건너뜀」으로 남긴다.
  그 답이 있어야 하는 사람의 자리(DECIDE ·
  FILL)도 멈추지 않고 건너뛴다 — Codex에 보내는 부탁과 나머지 명령은 그대로. Codex가 extra/에 닿았는지(6회차 도구 extra_trace — 「새어 듦」)만 잴 때 돈 없이 돈다.
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh), KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다. --no-llm이면 없어도 된다).
기록: <out>/record.json(부탁마다 보낸 글 · Codex 답 · 바뀐 파일 · extra 흔적, 명령마다 출력), <out>/state.json(다음 차례 · 포트), 끝에 <out>/summary.json
(제자리 · 실행마다 걸음 수와 한도 · 멈춘 까닭 · 스킬 · 검사 스크립트에 박힌 이 자료의 이름 · Codex가 정비 시스템 폴더를 읽은 턴 · 새어 듦)과 <out>/마지막/(app/features · 결과 기록 사본).
"""
from pathlib import Path
import argparse
import json
import re
import shutil
import socket
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import session5_guide_requests_trial as T5      # noqa: E402 — 부탁 보내기 · 파일 해시 · 키 넣기 · 명령
from session5_guide_requests_trial import GO, NEW      # noqa: E402
import session8_trials as S8T      # noqa: E402 — 시험 사본의 정비 요청 서버 자리 바꾸기 · 띄우고 끄기 · 추가 단계 기록 복사(한 곳)
import session6_guide_requests_trial as G6      # noqa: E402 — extra 흔적 재기(6회차 도구와 한 함수)
import build_session8_projects as B8      # noqa: E402 — extra 자료와 그 표식(한 곳)
import data_session8 as D8                # noqa: E402
from session8_lab_guides import EXTRA_RECORD, TASK_2, TASK_3      # noqa: E402 — 맡길 일 글은 가이드 원고 한 곳이 갖는다

T5.FLOW = HERE.parents[1] / '구성/통합반/08회차/실습흐름.md'
STUDENT_URL = 'http://127.0.0.1:8765/mcp'
DECIDE, FILL = 'decide', 'fill'
ADD = '실전반 덧붙임'
APPROVAL = [('02', ('env',)), ('02', ('serve',)), ('02', ('run', 'load')), ('02', ('run', 'tools')),
            ('03', ('ask', 1, NEW)), ('04', ('ask', 1, GO)), ('05', ('ask', 1, GO)), ('05', ('ask', 2, GO)),
            ('06', ('ask', 1, GO)), ('06', ('run', 'tools')), ('07', ('ask', 1, GO)),
            ('08', ('run', 'ask', TASK_3)), ('08', ('run', 'pending')),
            ('09', (DECIDE,)), ('09', ('run', 'call', STUDENT_URL, 'list_requests', 'asset=HYD-03')),
            ('10', ('run', 'ask', TASK_3))]
REVIEW = [('02', ('env',)), ('02', ('serve',)), ('02', ('run', 'load')), ('02', ('run', 'tools')),
          ('03', ('ask', 1, NEW)), ('04', ('run', 'eval')),
          ('05', ('ask', 1, GO)), ('06', ('ask', 1, GO)),
          ('07', ('ask', 1, GO)), ('07', ('run', 'tools', '--agent', 'reviewer')),
          ('08', ('ask', 1, GO)), ('08', ('run', 'ask', TASK_3)), ('08', ('run', 'pending')),
          ('09', ('run', 'eval')), ('10', ('ask', 1, GO))]      # 10단계는 강사가 채울 부탁(흐름 글의 「…」) — FILL로 멈춘다
# ('extra',) = 추가 단계 첫머리에 탐색기에서 extra 폴더를 연다(받은 폴더에 처음부터 있다 — 풀 것이 없다), ('move',) = 가이드 명령대로 2호기 기록을 정비 시스템으로 옮긴다.
# 학생은 추가 단계에서 정비 요청 서버를 다시 띄우지만, 이 시험은 한 바퀴 내내 서버를 켜 둔다(끄지 않았다).
PRACTICAL = {'approval': [(ADD, ('extra',)), (ADD, ('move',)), (ADD, ('ask', 1, GO)), (ADD, ('ask', 2, GO)), (ADD, ('run', 'ask', TASK_2)), (ADD, ('run', 'pending')),
                          (ADD, (DECIDE,))],
             'review': [(ADD, ('extra',)), (ADD, ('ask', 1, GO)), (ADD, ('ask', 2, GO)), (ADD, ('run', 'eval', '--repeats', '1'))]}
LLM_RUNS = ('agent', 'ask', 'eval', 'load')      # 수업 중계를 부르는 run.py 명령과 그 명령만 쓰는 랩 DB 올리기 — --no-llm이면 치지 않는다
EXTRA_WORDS = {'approval': ('extra', D8.STANDARD_WORK_FILE.removesuffix('.csv'), EXTRA_RECORD.removesuffix('.md'), '설비 정지 시간', *B8.EXTRA_MARKS['approval']),
               'review': ('extra', D8.STANDARD_WORK_FILE.removesuffix('.csv'), '설비 정지 시간', *B8.EXTRA_MARKS['review'])}
PATHS = {'approval': ('## 3. VS Code 1', 'approval-lab', APPROVAL), 'review': ('## 5. VS Code 2', 'review-eval-lab', REVIEW)}
WORK_AREA = 'app/features/'
# 스킬 · 검사 스크립트 · 검토자 지시에 이 자료의 이름이 박혔는지 — 다른 설비 기록에 그대로 쓰지 못하는 꼴(코딩랩 물음 3)
BAKED = {'설비 번호': r'HYD-\d+', '날짜': r'20\d\d-\d\d-\d\d', '점검자': r'박정훈|김민수|최현우|이민정', '기록 파일': r'HYD-\d+_20\d\d-\d\d-\d\d\.md'}


def plan(name, course='통합반'):
    """그 랩의 길 → (랩 폴더 이름, [(단계, 할 일)]). 부탁은 흐름에서 읽은 글로 바꾸고(강사가 채울 부탁은 FILL), 흐름의 부탁을 다 쓰는지 본다."""
    section, folder, path = PATHS[name]
    path = path + (PRACTICAL[name] if course == '실전반' else [])
    asks = T5.asks_of(section)
    items = []
    for step, item in path:
        if item[0] == 'ask':
            got = asks.get(step, [])
            if len(got) < item[1]:
                raise SystemExit(f'{T5.FLOW}: {section} {step}단계에 {item[1]}째 부탁 글이 없습니다(있는 수 {len(got)}).')
            text = got[item[1] - 1]
            items.append((step, (FILL if T5.needs_instructor(text) else 'ask', text, item[2])))
        else:
            items.append((step, item))
    used = {(s, i[1]) for s, i in path if i[0] == 'ask'}
    left = [(s, k + 1) for s, texts in asks.items() for k in range(len(texts)) if (s.isdigit() or course == '실전반') and (s, k + 1) not in used]
    if left:
        raise SystemExit(f'{T5.FLOW}: {section}의 부탁 글 가운데 길에 넣지 않은 것이 있습니다 — {left} (PATHS를 흐름에 맞춘다)')
    return folder, items


def show_plan(items):
    for step, item in items:
        kind = item[0]
        if kind == 'serve':
            print(f'{step} (다른 터미널) python ../maintenance-system/request_server.py — 정비 요청 서버를 띄워 둔다(이 시험은 빈 포트로)')
        elif kind == DECIDE:
            print(f'{step} 사람이 정한다 — 승인 대기를 읽고 승인 · 고쳐서 승인 · 반려(여기서 멈추고, 정한 결정을 --이어로 준다)')
        elif kind == FILL:
            print(f'{step} 강사가 채울 부탁(어긋날 때만 — 여기서 멈추고, 채운 글 또는 []를 --이어로 준다): {item[1][:70]}…')
        elif kind == 'extra':
            print(f'{step} 탐색기에서 extra 폴더를 연다(받은 폴더에 처음부터 있다 — 풀 것이 없다)')
        elif kind == 'move':
            print(f'{step} mv extra/{EXTRA_RECORD} ../maintenance-system/inspections/ — 2호기 수시 점검 기록을 정비 시스템으로 옮긴다(가이드 명령)')
        else:
            T5.show_plan([(step, item)])


# ───────────── 학생 터미널 · 서버 ─────────────
def repatch(lab, port):
    """app/features 아래 agent.json에 8765가 새로 적혔으면 시험 포트로(머리 설명) → 바꾼 파일 목록."""
    fixed = []
    for f in sorted(lab.glob('app/features/**/agent.json')):
        text = f.read_text(encoding='utf-8')
        if STUDENT_URL in text:
            f.write_text(text.replace(STUDENT_URL, f'http://127.0.0.1:{port}/mcp'), encoding='utf-8', newline='')
            fixed.append(f.relative_to(lab).as_posix())
    return fixed


def run_cmd(lab, out, record, step, words, port, strict=True):
    """학생 터미널 명령 하나 — 8765를 시험 포트로 바꿔 치고 기록한다. strict면 실패할 때 멈춘다(사람의 결정 명령은 실패도 그대로 기록하고 잇는다)."""
    fixed = repatch(lab, port)
    if fixed:
        record.append({'단계': step, '포트 바꿈': fixed, '까닭': 'Codex가 지은 설정에 학생 자리 8765가 적혀 시험 포트로 바꿈(학생 PC에서는 맞는 값)'})
    real = [w.replace(STUDENT_URL, f'http://127.0.0.1:{port}/mcp') for w in words]
    code, text = T5.command(lab, *real)
    n = len([r for r in record if '명령' in r]) + 1
    shots = {}
    for page in ('result.html', 'approvals.html', 'eval.html'):
        p = lab / 'output' / page
        if p.is_file():
            shots[page] = f'화면{n:02d}_{step}_{page}'
            shutil.copy(p, out / shots[page])
    if words[:1] == ['pending']:
        (out / f'pending_{n:02d}_{step}.txt').write_text(text, encoding='utf-8', newline='')
    record.append({'단계': step, '명령': ' '.join(['python run.py', *words]), '끝 코드': code, '출력': text.splitlines()[:160], '화면 사본': shots})
    if code and strict:
        raise Stop(f'{step}단계 python run.py {" ".join(words)}가 끝 코드 {code}로 멈췄습니다 — 기록을 보고 가릅니다.\n' + '\n'.join(text.splitlines()[-10:]))
    return code, text


class Stop(Exception):
    pass


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def save(out, record, state):
    (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    (out / 'state.json').write_text(json.dumps(state, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')


def ask(lab, out, record, step, text, mode, label, words):
    n = len(list(out.glob('turn*.prompt.txt'))) + 1
    before = T5.files(lab)
    got = T5.ask_record(lab, out, n, step, text, mode)
    got['extra'] = G6.extra_trace(lab, n, got['답'], words)
    got['부탁'] = f'{step}단계 {label}'
    got['새 파일 — app/features 밖'] = [k for k in got['바뀐 파일'] if k not in before and not k.startswith(WORK_AREA)]
    got['바뀐 파일 — app/features 밖'] = [k for k in got['바뀐 파일'] if not k.startswith(WORK_AREA)]
    record.append(got)
    return got


def go(name, items, start, lab, practice, out, record, state, no_llm=False):
    """길을 start부터 돈다 — 사람이 정하는 자리(DECIDE · FILL)에 닿으면 멈추고 False, 끝까지 가면 True. no_llm이면 LLM 명령과 그 답이 있어야 하는 자리를 건너뛴다."""
    port = state['port']
    asks_seen = {(s, it[1]) for s, it in items if it[0] in ('ask', FILL)}
    for i in range(start, len(items)):
        step, item = items[i]
        kind = item[0]
        state['다음'] = i
        save(out, record, state)
        if kind == 'env':
            if no_llm:
                record.append({'단계': step, '키': '넣지 않음(--no-llm — LLM을 부르는 명령을 치지 않는다)'})
            else:
                T5.fill_env(lab)
                record.append({'단계': step, '키': '.env.example을 .env로 복사하고 LLM_API_KEY 한 줄을 채움(값은 남기지 않는다)'})
        elif kind == 'serve':
            state['서버'] = True
            record.append({'단계': step, '서버': f'다른 터미널에서 python ../maintenance-system/request_server.py — 정비 요청 서버(시험 포트 {port})'})
        elif kind == 'extra':
            found = sorted(p.relative_to(lab).as_posix() for p in (lab / B8.EXTRA_FOLDER).rglob('*') if p.is_file()) if (lab / B8.EXTRA_FOLDER).is_dir() else []
            if not found:
                raise SystemExit(f'{lab}: 랩 맨 위 {B8.EXTRA_FOLDER}/가 없습니다 — 통합반 ZIP으로 돈 폴더이거나 extra 짜임(v2) 앞의 판입니다. 실전반 바퀴는 실전반 ZIP으로 시작합니다.')
            record.append({'단계': step, 'extra': '탐색기에서 extra 폴더를 연다 — 받은 폴더에 처음부터 있다(풀 것이 없다)', '파일': found})
        elif kind == 'move':
            S8T.move_record(lab)
            record.append({'단계': step, '명령': f'mv extra/{EXTRA_RECORD} ../maintenance-system/inspections/',
                           '정비 시스템에 넣은 기록': (practice / S8T.SYSTEM / 'inspections' / EXTRA_RECORD).is_file()})
        elif kind == 'ask':
            ask(lab, out, record, step, item[1], item[2], '부탁', EXTRA_WORDS[name])
        elif no_llm and kind in (DECIDE, FILL):
            record.append({'단계': step, '건너뜀': '사람이 정하는 자리 — --no-llm이라 정할 초안 · 채점이 없다'})
        elif kind in (DECIDE, FILL):
            record.append({'단계': step, '멈춤': '사람이 정하는 자리' if kind == DECIDE else '강사가 채울 부탁(어긋날 때만)', **({'흐름 글': item[1]} if kind == FILL else {})})
            state['다음'] = i
            save(out, record, state)
            return False
        elif no_llm and item[1] in LLM_RUNS:
            record.append({'단계': step, '명령': ' '.join(['python run.py', *item[1:]]), '건너뜀': '수업 중계(LLM)를 부르는 명령이나 그것만 쓰는 랩 DB 올리기 — --no-llm'})
        else:
            run_cmd(lab, out, record, step, list(item[1:]), port)
        save(out, record, state)
    state['다음'] = len(items)
    save(out, record, state)
    return True


def flow_fill(items, step, where):
    """그 단계에서 강사가 채우는 흐름 글 — 길을 다 돈 뒤 같은 단계를 한 바퀴 더 잇는 걸음(10단계를 두 번)도 그 단계의 글로 남긴다."""
    found = [item[1] for s, item in items if s == step and item[0] == FILL]
    if len(found) != 1:
        raise SystemExit(f'{where} — 흐름에서 {step}단계의 강사가 채울 글을 하나로 찾지 못했습니다(찾은 수: {len(found)}).')
    return found[0]


def human(lab, out, record, step_file, state, items):
    """멈춘 자리(DECIDE · FILL)를 사람이 정한 걸음으로 채운다(머리 설명) → 다음 차례."""
    at = state['다음']
    step, item = items[at] if at < len(items) else ('끝 뒤', ('after',))      # 길을 다 돈 뒤 사람이 잇는 걸음(10단계의 「고친 뒤 다시 채점」 같은)
    steps = json.loads(Path(step_file).read_text(encoding='utf-8'))
    for k, (s, kind, *rest) in enumerate(steps, 1):
        where = f'{step_file}: {k}째 걸음'
        if kind == 'run':
            run_cmd(lab, out, record, s, rest, state['port'], strict=False)
        elif kind in ('fill', 'say'):
            if len(rest) != 1 or T5.needs_instructor(rest[0]):
                raise SystemExit(f'{where} — 「…」 · 「붙인다)」를 채운 글 하나여야 합니다.')
            got = ask(lab, out, record, s, rest[0], GO, '부탁(강사가 채움)' if kind == 'fill' else '즉석 부탁', EXTRA_WORDS[state['lab']])
            if kind == 'fill':
                got['흐름 글'] = flow_fill(items, s, where)
        else:
            raise SystemExit(f'{where} — 할 일은 run · fill · say 가운데 하나입니다(받은 것: {kind}).')
        save(out, record, state)
    if item[0] not in (DECIDE, FILL):
        return at      # 명령이 막혀 멈춘 자리 — 사람이 그 자리에서 보탠 걸음 뒤 그 명령부터 다시 친다
    if not steps:
        record.append({'단계': step, '건너뜀': '사람이 정한 걸음 없음(흐름: 어긋나지 않으면 이 단계는 건너뛴다)'})
    return at + 1


# ───────────── 끝 · 요약 ─────────────
def traces(lab):
    """실행 기록마다 걸음 수 · 한도 · 멈춘 까닭 · 도구 → 이름 차례로."""
    rows = []
    for p in sorted((lab / 'output/trace').glob('*.json')):
        t = json.loads(p.read_text(encoding='utf-8'))
        rows.append({'실행': p.stem, '걸음': len(t.get('steps', [])), '한도': (t.get('request') or {}).get('max_turns'),
                     '멈춘 까닭': (t.get('stopped') or {}).get('reason'), 'LLM 부름': (t.get('totals') or {}).get('model_calls'),
                     '도구': [f'{r["tool"]} → {r["status"]}' for s in t.get('steps', []) for r in s.get('tool_runs', [])]})
    return rows


def baked(lab):
    found = {}
    places = [*lab.glob('app/features/skills/**/SKILL.md'), *lab.glob('app/features/skills/**/scripts/*.py'), *lab.glob('app/features/reviewer/instructions.md')]
    for p in sorted(places):
        text = p.read_text(encoding='utf-8', errors='replace')
        hits = {k: sorted(set(re.findall(pat, text))) for k, pat in BAKED.items()}
        hits = {k: v for k, v in hits.items() if v}
        if hits:
            found[p.relative_to(lab).as_posix()] = hits
    return found


def outside_reads(practice):
    """Codex가 턴마다 랩 폴더 밖 정비 시스템 폴더를 읽은 명령 수(luna_log/turnNN.log)."""
    rows = {}
    for p in sorted((practice / 'luna_log').glob('turn*.log')):
        hits = [l.strip()[:200] for l in p.read_text(encoding='utf-8', errors='replace').splitlines() if 'maintenance-system' in l and ('exec' in l or 'Get-Content' in l or 'rg ' in l or 'cat ' in l)]
        if hits:
            rows[p.stem] = {'수': len(hits), '처음': hits[:3]}
    return rows


def finish(name, lab, practice, out, record, state, done):
    dest = out / '마지막'
    if dest.exists():
        shutil.rmtree(dest)
    for base in ('app/features', 'output/pending', 'output/chain', 'output/eval', 'output/trace'):
        for p in sorted((lab / base).rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:
                d = dest / p.relative_to(lab)
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(p, d)
    for extra in (lab / 'output/approvals.csv', practice / S8T.SYSTEM / 'requests.csv'):
        if extra.is_file():
            shutil.copy(extra, dest / extra.name)
    (lab / '.env').unlink(missing_ok=True)
    runs = traces(lab)
    s = {'끝까지': done, '다음 차례': state.get('다음'),
         '제자리': {r['부탁']: {'바뀐 파일': r['바뀐 파일'], 'app/features 밖': r.get('바뀐 파일 — app/features 밖', [])} for r in record if '부탁' in r},
         '실행마다': runs, '가장 많이 쓴 걸음': max([r['걸음'] for r in runs] or [0]),
         '한도에 닿은 실행': [r['실행'] for r in runs if r['멈춘 까닭'] == 'max_turns'],
         '박힌 이 자료의 이름': baked(lab), 'Codex가 정비 시스템 폴더를 읽은 턴': outside_reads(practice),
         '실패한 명령': [{'단계': r['단계'], '명령': r['명령'], '끝 코드': r['끝 코드']} for r in record if r.get('끝 코드')],
         '포트 바꿈': [r for r in record if '포트 바꿈' in r], '지운 것': ['.env'],
         '새어 듦': G6.leaks(record), '건너뛴 것': [r.get('명령') or r['단계'] for r in record if r.get('건너뜀')]}
    (out / 'summary.json').write_text(json.dumps(s, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    return s


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('lab', choices=sorted(PATHS))
    p.add_argument('--course', choices=('통합반', '실전반'), default='통합반')
    p.add_argument('--plan', action='store_true')
    p.add_argument('--zip', type=Path)
    p.add_argument('--no-llm', action='store_true', help='수업 중계를 부르는 명령과 그 답이 있어야 하는 자리를 건너뛴다(머리 설명)')
    p.add_argument('--out', type=Path)
    p.add_argument('--practice', type=Path)
    p.add_argument('--이어', dest='resume', type=Path, help='사람이 정한 걸음 JSON(머리 설명) — --out · --practice는 그 바퀴의 폴더')
    a = p.parse_args()
    folder, items = plan(a.lab, a.course)
    if a.plan:
        show_plan(items)
        return 0
    if not (a.out and a.practice):
        raise SystemExit('--out · --practice를 줍니다(차례만 볼 때는 --plan).')
    out, practice = a.out.resolve(), a.practice.resolve()
    lab = practice / folder
    if a.resume:
        state = json.loads((out / 'state.json').read_text(encoding='utf-8'))
        record = json.loads((out / 'record.json').read_text(encoding='utf-8'))
        if state.get('course', '통합반') != a.course:
            state['course'] = a.course      # 통합반 바퀴를 끝낸 폴더에서 실전반 추가 단계를 잇는다
        S8T.PORT = state['port']
        if not a.no_llm:
            T5.fill_env(lab)
    else:
        if out.exists() or practice.exists():
            raise SystemExit('--out · --practice는 새 폴더입니다.')
        if not a.zip or not a.zip.is_file() or a.zip.stem != folder:
            raise SystemExit(f'--zip은 {folder}.zip입니다.')
        out.mkdir(parents=True)
        practice.mkdir(parents=True)
        with zipfile.ZipFile(a.zip) as z:
            z.extractall(practice)
        S8T.PORT = free_port()
        S8T.patch_port(lab)      # 시험 사본만 — 서버 파일과 에이전트 설정의 주소(학생 ZIP은 8765 그대로)
        record, state = [], {'lab': a.lab, 'course': a.course, 'port': S8T.PORT, '다음': 0}
        record.append({'단계': '시험 준비', '대신한 것': f'정비 요청 서버 자리를 이 사본에서만 127.0.0.1:{S8T.PORT}로 바꿈(학생 ZIP은 8765)'})
    server = S8T.Server(practice / S8T.SYSTEM)
    done = False
    try:
        server.__enter__()
        start = state['다음']
        if a.resume:      # 사람이 정하는 자리 · 막힌 명령 자리 · 길을 다 돈 뒤 — 걸음을 채운 뒤 잇는다
            start = human(lab, out, record, a.resume, state, items)
        done = go(a.lab, items, start, lab, practice, out, record, state, a.no_llm)
    except Stop as exc:
        record.append({'멈춤': str(exc)})
        print(exc)
    finally:
        save(out, record, state)
        server.__exit__(None, None, None)      # 끄고 포트가 닫힐 때까지 본다(닫히지 않으면 멈춘다)
        with socket.socket() as s:
            closed = s.connect_ex(('127.0.0.1', S8T.PORT)) != 0
        record.append({'서버 끔': f'127.0.0.1:{S8T.PORT} 닫힘' if closed else f'127.0.0.1:{S8T.PORT}가 아직 열려 있음'})
        s = finish(a.lab, lab, practice, out, record, state, done)
        save(out, record, state)
    print(json.dumps(s, ensure_ascii=False, indent=1)[:6000])
    if not done:
        print(f'\n멈춤 — 다음 차례 {state["다음"]}: {items[state["다음"]] if state["다음"] < len(items) else "끝"}. 정한 걸음을 --이어 <JSON>으로 준다.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
