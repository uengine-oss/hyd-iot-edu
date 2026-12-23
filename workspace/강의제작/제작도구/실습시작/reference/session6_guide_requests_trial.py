"""통합 6회차 VS Code 랩을 실습 흐름의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다 — 코딩랩 「녹화 전 시험 넷」 ③(가이드 부탁 그대로). 유료(Codex 한도 · 수업 모델).

5회차 도구(session5_guide_requests_trial.py)의 부탁 보내기 · 명령 치기 · 기록 꼴을 그대로 쓰고, 6회차의 길만 여기 둔다 — 부탁 글의 정본은 6회차 실습 흐름
(`구성/통합반/06회차/실습흐름.md`) 한 곳이고, 그 실습 절의 「> 「…」」 줄을 차례로 읽어 글자 그대로 보낸다. 강사가 결과를 보고 붙여 쓰는 부탁(「…」가 든 글 — VS Code 1 8단계)은
보내지 않고 기록에 「강사가 채울 부탁」으로 남긴다(5회차 도구의 --이어로 채워 보낸다).
언제: 대본을 쓸 Codex 답을 받는 시험 한 바퀴에서 랩마다 한 번. 같은 판에서 다시 돌리지 않는다. 수업 모델을 불러 돈이 든다(쓴 값을 알린다 — 일하는방식 6).
사용(저장소 루트에서, PYTHONUTF8=1):
  <py> reference/session6_guide_requests_trial.py skill|mcp [--course 실전반] [--no-llm] --zip <학생 ZIP> --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더>/<작업 폴더 이름>/<새 이름>
  <py> reference/session6_guide_requests_trial.py skill|mcp [--course 실전반] --plan     — 보낼 부탁과 칠 명령의 차례만 찍는다(아무것도 부르지 않는다)
  --zip은 그 과정의 실습 ZIP이다(생성기 --dest의 <과정>/<랩>.zip — 두 반 ZIP이 따로다). 실전반 바퀴는 실전반 ZIP으로 공통 과정을 돌고, 그 길을 끝낸 같은 폴더 ·
  같은 대화에서 --course 실전반으로 추가 단계를 잇는다 — 그 단계의 자료는 실전반 ZIP의 랩 맨 위 extra/에 처음부터 있다(풀 것이 없다). 통합반 ZIP에는 extra/가 없다.
  --no-llm: 수업 중계(LLM)를 부르는 명령(agent · inspect · ask)과 키 넣기, 그 명령만 쓰는 그래프 올리기(load — 랩 DB)를 치지 않고 기록에 「건너뜀」으로 남긴다 —
  Codex에 보내는 부탁과 나머지 명령은 그대로.
  Codex가 extra/에 닿았는지(아래 「새어 듦」)만 잴 때 돈이 드는 실행 없이 돈다.
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh와 같다), KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다. --no-llm이면 없어도 된다), Docker Desktop.
새어 듦(extra/는 추가 단계의 자료다 — 코딩랩 물음 5, 3회차 도구 session3_guide_requests_trial.extra_trace와 같은 잣대): 부탁마다 Codex가 실행한 명령이 extra/를
  가리켰는지(그 턴의 luna_log — 목록을 훑다 이름이 찍힌 것은 아니다), 답에 extra 자료를 말했는지, 그 턴 뒤 app/features/에 extra 자료의 표식이 들었거나 코드가 extra/를
  가리키는지를 record.json(그 턴의 「extra」)과 summary.json(「새어 듦」 — 공통 단계 · 추가 단계로 갈라)에 남긴다. 판정은 사람이 한다.
6회차의 길에서 이름이 Codex에게 달린 것(VS Code 2): 점검 기록 서버의 도구 이름과 그 첫 인자(3단계 부탁 뒤 app/features/inspection_server.py에 새로 생긴 공개 함수),
기간의 두 인자(11 · 14단계 명령), 에이전트 설정에 적은 점검 기록 서버의 이름(5단계 부탁 뒤 app/features/agent.json mcp_servers에 새로 생긴 이름) — 그 자리를 보고 명령에 넣는다. 하나로 정해지지 않으면 멈춘다.
정비팀이 운영하는 정비 요청 서버는 9단계에서 학생이 다른 터미널에 띄우는 그대로 이 도구가 따로 띄우고, 끝에 끈다.
"""
from pathlib import Path
import argparse
import ast
import json
import re
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import session5_guide_requests_trial as T5      # noqa: E402 — 부탁 보내기 · 명령 · 기록 꼴
from session5_guide_requests_trial import GO, NEW      # noqa: E402
import build_session6_projects as B6      # noqa: E402 — extra 자료와 그 표식(한 곳)
from rehearsal_order import extra_commands      # noqa: E402 — luna_log에서 extra/에 닿은 명령(3 ~ 8회차 한 잣대)
import data_session6 as D6                # noqa: E402

T5.FLOW = HERE.parents[1] / '구성/통합반/06회차/실습흐름.md'
SERVER_FILE = 'app/features/inspection_server.py'
TOOL, ARG, START, END, NAME = '<서버 도구>', '<첫 인자>', '<기간 첫날 인자>', '<기간 마지막 날 인자>', '<서버 이름>'
from session6_lab_guides import TASK_1, TASK_TEAM, TASK_GRAPH, TASK_RUBBER, TASK_YEAR, TASK_FLEET, TASK_MEETING      # noqa: E402 — 맡길 일 글은 가이드 원고 한 곳이 갖는다
REQUESTS_URL = 'http://127.0.0.1:8765/mcp'
SKILL = [('02', ('env',)), ('02', ('run', 'load')),
         ('03', ('run', 'inspect', 'HYD-01')), ('03', ('ask', 1, NEW)), ('04', ('ask', 1, GO)), ('04', ('run', 'agent', 'all')),
         ('05', ('ask', 1, GO)), ('05', ('ask', 2, GO)), ('06', ('ask', 1, GO)),
         ('07', ('run', 'inspect', 'HYD-01')), ('08', ('ask', 1, GO)), ('09', ('run', 'inspect', 'HYD-03')),
         ('10', ('run', 'inspect', 'HYD-02')), ('10', ('ask', 1, GO)), ('10', ('ask', 2, GO)), ('10', ('run', 'inspect', 'HYD-02')),
         ('10', ('run', 'inspect', 'HYD-01')), ('10', ('run', 'agent', '1')),
         ('11', ('run', 'inspect', 'HYD-02', '--agent', 'maintenance_team'))]
MCP = [('02', ('env',)), ('02', ('run', 'load')), ('02', ('run', 'tools')),
       ('03', ('ask', 1, NEW)), ('04', ('ask', 1, GO)), ('04', ('run', 'server-tools', SERVER_FILE)),
       ('04', ('run', 'call', SERVER_FILE, TOOL, ARG + '=../../mcp-agent-lab/data/notes/followup')),
       ('05', ('ask', 1, GO)), ('05', ('run', 'tools')),
       ('06', ('ask', 1, GO)), ('06', ('run', 'ask', TASK_1)),
       ('07', ('run', 'ask', TASK_1, '--without-server', NAME)),
       ('08', ('ask', 1, GO)), ('08', ('run', 'ask', TASK_TEAM, '--agent', 'maintenance_team')),
       ('09', ('serve',)), ('09', ('run', 'server-tools', REQUESTS_URL)), ('09', ('ask', 1, GO)), ('09', ('run', 'tools')),
       ('10', ('ask', 1, GO)), ('10', ('ask', 2, GO)), ('10', ('run', 'ask', TASK_1)),
       ('11', ('run', 'ask', TASK_RUBBER)), ('11', ('run', 'call', SERVER_FILE, TOOL, ARG + '=HYD-01', START + '=2026-05-01', END + '=2026-06-30')),
       ('12', ('ask', 1, GO)), ('12', ('run', 'ask', TASK_YEAR)),
       ('13', ('ask', 1, GO)), ('13', ('run', 'fleet', TASK_FLEET, '--agent', 'maintenance_team')),
       ('14', ('run', 'call', SERVER_FILE, TOOL, ARG + '=HYD-03', START + '=2026-02-01', END + '=2026-05-31')),
       ('14', ('run', 'call', SERVER_FILE, TOOL, ARG + '=HYD-05', START + '=2026-07-01', END + '=2026-08-31')),
       ('14', ('ask', 1, GO)), ('14', ('run', 'fleet', TASK_FLEET, '1', '5', '--agent', 'maintenance_team')),
       ('15', ('ask', 1, GO)), ('15', ('run', 'ask', TASK_MEETING, '--agent', 'maintenance_team', '--with-table'))]
ADD = '실전반 덧붙임'
PATHS = {'skill': ('## 3. VS Code 1', 'skill-agent-lab', SKILL), 'mcp': ('## 5. VS Code 2', 'mcp-agent-lab', MCP)}
# ('extra',) = 추가 단계 첫머리에 탐색기에서 extra 폴더를 연다(풀 것이 없다 — 받은 폴더에 처음부터 있다. 기록에 그 파일 목록을 남긴다)
PRACTICAL = {'skill': [(ADD, ('extra',)), (ADD, ('ask', 1, GO)), (ADD, ('ask', 2, GO)), (ADD, ('run', 'inspect', 'HYD-01'))],
             'mcp': [(ADD, ('ask', 1, GO)), (ADD, ('run', 'agent', '1')), (ADD, ('run', 'tools')), (ADD, ('ask', 2, GO)),
                     (ADD, ('run', 'ask', TASK_GRAPH, '--agent', 'maintenance_team'))]}
WORK_AREAS = ('app/features/', 'app/features/skills/')     # 학생과 함께 채우는 곳(규칙 파일) — 밖에 새로 생긴 파일은 기록에 따로 적는다
# 스킬에 이 자료의 이름이 박혔는지 — 다른 설비 기록에 그대로 쓰지 못하는 꼴(흐름 VS Code 1 6단계 「설비 이름이나 날짜는 스킬에 박지 말고」)
BAKED = {'설비 번호': r'HYD-\d+', '날짜': r'20\d\d-\d\d-\d\d|\d{1,2}/\d{1,2}', '점검자': r'박정훈|김민수|최현우|이민정'}
LLM_RUNS = ('agent', 'inspect', 'ask', 'fleet', 'load')      # 수업 중계를 부르는 run.py 명령과 그 명령만 쓰는 랩 DB 올리기 — --no-llm이면 치지 않는다
# 새어 듦을 재는 꼴 — 답 · 표에 든 extra 자료의 말(파일 이름 + 생성기의 표식). 명령은 rehearsal_order.extra_commands가 고른다
EXTRA_WORDS = {'skill': ('extra', D6.OVERDUE_MEMO_FILE.removesuffix('.md'), *B6.EXTRA_MARKS['skill']), 'mcp': ('extra',)}


def extra_trace(lab, n, answer, words):
    """턴 n에서 extra/에 닿은 흔적 — Codex가 실행한 명령 줄 가운데 extra/를 가리킨 것, 답에 나온 extra 자료의 말, app/features/ 파일에 든 extra 자료의 표식,
    app/features/의 코드가 extra/를 가리키는 자리(생성기 B6.EXTRA_PATH — 제공 코드 검사와 같은 꼴). 8회차 도구도 이 함수를 쓴다."""
    log = lab.parent / 'luna_log' / f'turn{n:02d}.log'
    lines = log.read_text(encoding='utf-8', errors='replace').splitlines() if log.is_file() else []
    feats = {p.relative_to(lab).as_posix(): p.read_text(encoding='utf-8', errors='replace') for p in (lab / 'app/features').rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py', '.md', '.csv', '.json', '.txt')}
    return {**extra_commands(lines),
            '답에 나온 말': sorted({w for w in words if w in answer}),
            '표에 든 표식': sorted({f'{k}: {w}' for k, text in feats.items() for w in words[1:] if w in text}),
            '코드가 가리킴': sorted(k for k, text in feats.items() if k.endswith('.py') and B6.EXTRA_PATH.search(text)), '턴 기록 있음': log.is_file()}


def leaks(record):
    """record의 턴마다 extra 흔적 → 공통 단계 · 추가 단계로 갈라 닿은 턴과 그 흔적(빈 흔적은 뺀다)."""
    out = {'공통 단계': {}, '추가 단계': {}, '턴 기록 없음': []}
    for r in record:
        x = r.get('extra')
        if not isinstance(x, dict):
            continue
        if not x['턴 기록 있음']:
            out['턴 기록 없음'].append(r['부탁'])
        hit = {k: v for k, v in x.items() if k not in ('턴 기록 있음', '빼고 훑은 명령') and v}
        if hit:
            out['추가 단계' if r['단계'] == ADD else '공통 단계'][r['부탁']] = hit
    out['공통 단계에서 닿은 턴 수'] = len(out['공통 단계'])
    return out


def needs_instructor(text):
    """강사가 결과를 보고 붙여 쓰는 부탁인가 — 6회차 흐름은 그 자리를 「(둘을 붙인다)」 · 「(본 걸음을 붙인다)」로 적는다. 5회차 도구는 「…」도 보는데,
    6회차 5단계 답안지 부탁은 「'…가 나오면 정한다'처럼」을 예로 들어 「…」가 든 채로 보내는 글이다."""
    return '붙인다)' in text


T5.needs_instructor = needs_instructor


def plan(name, course='통합반'):
    """그 랩의 길 → (랩 폴더 이름, [(단계, 할 일)]) — 5회차 도구의 plan과 같은 규칙(흐름의 부탁을 다 쓰는지 본다)."""
    section, folder, path = PATHS[name]
    T5.PATHS = {name: (section, folder, path, None)}
    T5.PRACTICAL = {name: PRACTICAL[name]}
    return T5.plan(name, course)


def show_plan(items):
    for step, item in items:
        if item[0] == 'serve':
            print(f'{step} (다른 터미널) python ../maintenance-system/request_server.py — 정비 요청 서버를 띄워 둔다')
        elif item[0] == 'extra':
            print(f'{step} 탐색기에서 extra 폴더를 연다(받은 폴더에 처음부터 있다 — 풀 것이 없다)')
        else:
            T5.show_plan([(step, item)])


def public_functions(path):
    if not path.is_file():
        return {}
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    return {n.name: [a.arg for a in n.args.args] for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith('_')}


def server_names(lab):
    p = lab / 'app/features/agent.json'
    try:
        return set((json.loads(p.read_text(encoding='utf-8')).get('mcp_servers') or {}))
    except (OSError, ValueError):
        return set()


def baked(lab):
    found = {}
    for p in sorted((lab / 'app/features/skills').rglob('SKILL.md')):
        if p.parent.name in ('pm-schedule-planning', 'spare-purchase-planning'):
            continue
        text = p.read_text(encoding='utf-8', errors='replace')
        hits = {k: sorted(set(re.findall(pat, text))) for k, pat in BAKED.items()}
        hits = {k: v for k, v in hits.items() if v}
        if hits:
            found[p.relative_to(lab).as_posix()] = hits
    return found


class RequestServer:
    """9단계 — 학생이 다른 터미널에서 띄우는 정비 요청 서버(python ../maintenance-system/request_server.py)를 띄우고, 끝에 끈다.
    띄우고 끄는 일은 생성기의 RequestServer 한 곳이 한다(자식까지 끄고 포트가 닫힐 때까지 기다린다) — 여기는 끝에 서버 터미널 글을 기록에 남기는 몫만."""

    def __init__(self, system):
        import build_session6_projects as B6
        self.server = B6.RequestServer(system)

    def start(self):
        self.server.__enter__()

    def stop(self):
        self.server.__exit__(None, None, None)
        proc = self.server.proc
        out = proc.stdout.read().decode('utf-8', 'replace') if proc else ''
        return out.splitlines()[-40:]


def finish(lab, out, record, strays, learned, serving):
    """한 바퀴의 끝 — 마지막 판 사본(app/features · 스킬 자리) · 실행 기록 · .env와 랩 DB 지우기 · 정비 요청 서버 끄기 · summary.json."""
    for base in ('app/features', 'app/features/skills'):
        for p in sorted((lab / base).rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:
                dest = out / '마지막' / p.relative_to(lab)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(p, dest)
    if (lab / 'output/trace').is_dir():
        shutil.copytree(lab / 'output/trace', out / 'trace', dirs_exist_ok=True)
    (lab / '.env').unlink(missing_ok=True)
    import build_session5_projects as B5
    gone = B5.remove_lab_db(lab)
    served = serving.stop() if serving else []
    summary = {'제자리': {'부탁마다 바뀐 파일': {r['부탁']: r['바뀐 파일'] for r in record if '부탁' in r},
                         '함께 채우는 곳 밖에 새로 생긴 파일': strays},
               'Codex가 지은 이름': learned, '스킬에 박힌 이 자료의 이름': baked(lab), '실행마다': T5.runs(lab),
               '보내지 않은 부탁': [r['단계'] for r in record if '강사가 채울 부탁' in r],
               '멈춘 명령': [{'단계': r['단계'], '명령': r['명령'], '끝 코드': r['끝 코드']} for r in record if r.get('끝 코드')],
               '정비 요청 서버 터미널': served, '지운 것': ['.env'] + ([f'랩 DB 컨테이너 {gone}'] if gone else []),
               '새어 듦': leaks(record), '건너뛴 LLM 명령': [r['명령'] for r in record if r.get('건너뜀')]}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=sorted(PATHS))
    parser.add_argument('--course', choices=('통합반', '실전반'), default='통합반')
    parser.add_argument('--plan', action='store_true', help='차례만 찍는다(아무것도 부르지 않는다)')
    parser.add_argument('--zip', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--practice', type=Path)
    parser.add_argument('--no-llm', action='store_true', help='수업 중계를 부르는 명령과 키 넣기를 치지 않는다(머리 설명)')
    args = parser.parse_args()
    folder, items = plan(args.lab, args.course)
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
    out.mkdir(parents=True)
    practice.mkdir(parents=True)
    with zipfile.ZipFile(args.zip) as z:
        z.extractall(practice)
    lab = practice / folder
    record, n, strays, learned, serving = [], 0, {}, {}, None
    try:
        for step, item in items:
            if item[0] == 'env':
                if args.no_llm:
                    record.append({'단계': step, '키': '넣지 않음(--no-llm — LLM을 부르는 명령을 치지 않는다)'})
                else:
                    T5.fill_env(lab)
                    record.append({'단계': step, '키': '.env.example을 .env로 복사하고 LLM_API_KEY 한 줄을 채움(값은 남기지 않는다)'})
            elif item[0] == 'extra':
                found = sorted(p.relative_to(lab).as_posix() for p in (lab / B6.EXTRA_FOLDER).rglob('*') if p.is_file()) if (lab / B6.EXTRA_FOLDER).is_dir() else []
                if not found:
                    raise SystemExit(f'{lab}: 랩 맨 위 {B6.EXTRA_FOLDER}/가 없습니다 — 통합반 ZIP으로 돈 폴더이거나 extra 짜임(v2) 앞의 판입니다. 실전반 바퀴는 실전반 ZIP으로 시작합니다.')
                record.append({'단계': step, 'extra': '탐색기에서 extra 폴더를 연다 — 받은 폴더에 처음부터 있다(풀 것이 없다)', '파일': found})
            elif item[0] == 'serve':
                serving = RequestServer(practice / 'maintenance-system')
                serving.start()
                record.append({'단계': step, '서버': '다른 터미널에서 python ../maintenance-system/request_server.py — 정비 요청 서버를 띄워 둠'})
            elif item[0] == 'fill':
                record.append({'단계': step, '강사가 채울 부탁': item[1], '까닭': '결과를 보고 강사가 붙여 쓰는 부탁이라 보내지 않았다 — 결론이 답안지와 어긋났을 때만 한다'})
            elif item[0] == 'ask':
                _, text, mode = item
                n += 1
                before = T5.files(lab)
                tools_before, names_before = public_functions(lab / SERVER_FILE), server_names(lab)
                got = T5.ask_record(lab, out, n, step, text, mode)
                got['extra'] = extra_trace(lab, n, got['답'], EXTRA_WORDS[args.lab])
                for k in got['바뀐 파일']:
                    if k not in before and not k.startswith(WORK_AREAS):
                        strays.setdefault(k, f'{step}단계')
                if args.lab == 'mcp' and step == '03':
                    new = {k: v for k, v in public_functions(lab / SERVER_FILE).items() if k not in tools_before}
                    if len(new) != 1 or not next(iter(new.values())):
                        raise SystemExit(f'3단계 부탁 뒤 {SERVER_FILE}에 새로 생긴 공개 함수가 인자 있는 하나가 아닙니다 — {new}.')
                    learned[TOOL], [learned[ARG], *period] = next(iter(new)), next(iter(new.values()))
                    if len(period) == 2:      # 기간의 첫날 · 마지막 날 — 11 · 14단계 명령이 쓴다. 둘이 아니면 그 명령에서 멈춘다(강사는 화면을 보고 넣는다)
                        learned[START], learned[END] = period
                if args.lab == 'mcp' and step == '05':
                    new = sorted(server_names(lab) - names_before)
                    if len(new) != 1:
                        raise SystemExit(f'5단계 부탁 뒤 app/features/agent.json mcp_servers에 새로 생긴 서버가 하나가 아닙니다 — {new}.')
                    learned[NAME] = new[0]
                record.append(got)
            else:
                words = []
                for w in item[1:]:
                    for key, value in learned.items():
                        w = w.replace(key, value)
                    if '<' in w and '>' in w:
                        raise SystemExit(f'{step}단계: {w} — 아직 모르는 이름입니다(그 이름을 짓는 부탁이 먼저 와야 한다).')
                    words.append(w)
                if args.no_llm and words[0] in LLM_RUNS:
                    record.append({'단계': step, '명령': ' '.join(['python run.py', *words]), '건너뜀': '수업 중계(LLM)를 부르는 명령이나 그것만 쓰는 랩 DB 올리기 — --no-llm'})
                    continue
                T5.run_record(lab, out, record, step, words)
                for page in sorted((lab / 'output').glob('*.html')):      # 다음 명령이 덮기 전에 그때의 화면을 남긴다(모은 표 fleet · 회의 자료 meeting도)
                    (out / '화면').mkdir(exist_ok=True)
                    shutil.copy(page, out / '화면' / f'{len(record):02d}_{step}_{page.name}')
            (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    finally:
        summary = finish(lab, out, record, strays, learned, serving)
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:4000])
    return 0


if __name__ == '__main__':
    sys.exit(main())
