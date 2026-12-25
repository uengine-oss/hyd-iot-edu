"""8회차 VS Code 실습(하룻밤에 쏟아진 경보를 에이전트 여럿과 함께 처리하기 — 영상 다섯 편이 한 폴더를 이어 쓴다)의 랩을 짓고 학생이 받을 ZIP으로 묶는다. 제공 코드와 학생이 받을 빈 틀은 가짜 AI 시험 넷(reference/session8_night_trials.py · _team_trials.py · _morning_trials.py · _slip_trials.py)이 본다. 완성본은 녹화 답으로 짓는다(아직 없다).

    python build_session8_night.py --dest <새 폴더> [--reference] [--nights 2026-12-03,2026-12-09]
    python build_session8_night.py --apply

- --dest는 검사용 사본만 짓는다(산출물과 목록은 건드리지 않는다). 학생 판이면 학생이 받을 ZIP까지 그 옆에 묶어 검사한다. --reference는 학생이 채울 자리에 강사 판(reference/session8_night/)을 얹는다 — 시험용이라 묶지 않는다.
- --apply는 정본 자리(산출물/통합반/실습/08회차/랩)에 바꿔 끼우고 목록에 등록한다. 목록의 가이드 번호(WEB)에 원고가 있어야 verify_packages가 지나가니, 녹화 뒤 가이드 원고를 쓰고 돌린다.
- 두 반이 이 한 벌을 쓴다(실전반 클래스룸도 이 ZIP을 붙인다 — 「배포」 「무엇을 어디에」). 실전반이 끝에 더 하는 단계(설비를 세우는 정비는 팀장 자리에서만 승인하기)는 받을 자료도, 그 단계에서만 치는 명령도 없이 승인 코드의 설정 하나(approval_roles)에 학생이 짠 코드를 잇는 일이라 실전반 몫이 없다(6회차 VS Code 2와 같다). 그 설정의 설명이 제공 코드에 적혀 있어도 공통 과정에서 AI가 앞질러 쓴 일은 없었다(2026-12-24 부탁 글 시험 두 바퀴).
- 학생이 보는 가이드는 웹에 있고 ZIP에 들지 않는다. 녹화 단계표는 대본의 「### 부탁 글」을 읽어, 녹화용 가이드(lab_guide)는 짓지 않는다.
- 자료: 값과 감지 기준 data_session8_night.py, 그래프 · 매뉴얼 · 업무 자료 data_session8_graph.py. 배관(에이전트 루프 · 결과 화면 · 랩 DB · .env.example)은 5회차 생성기의 common 그대로.
- 랩 폴더 옆에 셋을 함께 쓴다. maintenance-system/은 6회차 학생이 쓰던 정비 시스템의 12월 10일 판(점검 기록 · 정비 요청 표 · 요청 서버), plant-data/는 설비의 값이 모이는 곳, past-nights/는 답을 아는 지난 밤 둘과 보고서의 답안지다.
- 어젯밤 자료(2026-12-09 — 값과 상태, 그날 정비팀 시간과 생산 오더)는 마지막 편에서 처음 본다. 학생의 AI는 랩 폴더 전체를 읽으므로(코딩랩 물음 5) 랩 폴더 밖 plant-data/에 두고, morning 명령이 그때 받아 온다. 보고서의 답안지도 같은 까닭으로 past-nights/에 두고, measure 명령이 가져온다.
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_session5_projects as B5  # noqa: E402
import data_session5_agent as D5  # noqa: E402
import data_session8_graph as G  # noqa: E402
import data_session8_night as N  # noqa: E402
import data_session8_system as M  # noqa: E402
import lab_frame as F  # noqa: E402
from lab_package import ROOT, entry, pack, register, sha256, student_files, system_root  # noqa: E402
from project_layout import errors, model_rule, write_metadata  # noqa: E402

NAME, TITLE = 'night-alarm-lab', '하룻밤에 쏟아진 경보를 에이전트 여럿과 함께 처리하기'
SYSTEM, PLANT, PAST = 'maintenance-system', 'plant-data', 'past-nights'
SESSION = '온라인 08회차'
SIBLINGS = (SYSTEM, PAST, PLANT)      # 랩 폴더 옆에 함께 담는 폴더 셋
WEB = '8-2'                           # 이 랩을 처음 여는 활동의 웹 가이드 번호 — 8-2 · 8-3 · 8-4 · 8-6 · 8-7이 같은 실습 폴더를 이어 쓴다
HOME = F.OUT / '통합반/실습/08회차'      # 두 반이 함께 쓰는 한 벌(머리 설명)
SOURCE, REFERENCE = HERE / 'session8_night', HERE / 'reference/session8_night'
UTILS = ('detect.py', 'nights.py', 'grouping.py', 'team.py', 'meeting.py', 'review.py', 'registering.py', 'morning.py', 'measure.py')
SHARED = {'mcp_client.py': 'lab_mcp.py', 'approval.py': 'lab_approval.py'}
# 이 줄이 없자 Codex가 검토자와 조사 에이전트에게 다음 날 정비 기록을 읽는 도구를 만들어 주었다(2026-12-24 부탁 시험, 4편 ② · ③) — 답을 보고 답하게 된다
NOTES_RULE = '- `data/notes/`의 정비팀 기록은 그 밤이 지나고 다음 날 낮에 나온 것이다. 답안지를 만들 때만 읽고, 묶는 코드 · 에이전트의 도구 · 검사 코드가 읽게 만들지 않는다 — 앞으로 맞을 밤에는 그 기록이 아직 없다. 랩 폴더 옆의 정비 요청 장부(`../maintenance-system/`)에도 그 밤 뒤에 등록된 요청이 들어 있다 — 검사 코드에는 그 밤까지의 요청만 골라 넘어온다.'
# 종합 에이전트의 결과 칸 설명에 따옴표를 그대로 넣어 JSON이 깨진 채 끝났다(같은 시험, 3편 ⑤)
JSON_RULE = '- JSON이나 CSV 파일을 고친 뒤에는 파이썬으로 한 번 읽어, 꼴이 깨지지 않았는지 확인한다.'
# 이 줄이 없자 코드를 짓는 부탁 열다섯 번 가운데 열두 번을 「실행 확인은 하지 않았습니다」로 끝내, 학생이 치는 명령이 그 코드의 첫 실행이 됐다(2026-12-24 랩 검토). 돌려 보라고만 적으니
# 값을 지어내 넣거나, 확인용 코드를 파이프로 넘기다 한글이 깨져 그만뒀다 — 그래서 만든 코드만 지금 자료로 돌리는 명령을 따로 두고 그것을 쓰게 한다. 결과 화면은 학생이 명령을 쳤을 때 처음 열려야 한다
TRY_RULE = ('- 코드를 만들거나 고친 뒤에는 `python run.py try`를 한 번 돌려 본다 — `app/features/`의 코드만 지금 밤의 자료로 돌려 나온 값을 보이는 명령이라 LLM과 랩 DB가 없어도 된다. '
            '나온 값이 부탁과 맞는지 보고 답에 적고, 랩 DB가 있어야 하는 도구처럼 돌려 보지 못한 것이 있으면 무엇인지 적는다. 결과 화면을 만드는 다른 `python run.py` 명령은 사용자가 친다.')
RULES = B5.DB_RULE + '\n' + NOTES_RULE + '\n' + JSON_RULE + '\n' + TRY_RULE + '\n' + model_rule('`python run.py each` · `group` · `alone` · `investigate` · `report` · `review` · `measure` · `request` · `morning`')
BLANKS = {'investigator/brief.md': '<!-- 사건 하나를 조사 에이전트에게 맡기는 글 — {{사건}} {{경보}} {{설비}} {{시간}} 자리는 사건마다 코드가 채운다(app/utils/team.py 맨 위 설명) -->\n',
          'incident_expected.csv': '# 답안지 — 한 사건에 한 줄. 「밤」은 2026-12-03처럼 적고, 「경보」에는 그 사건에 든 경보 번호를 띄어 적는다(예: 2 5)\n밤,사건,경보,원인,정비팀이 한 일,근거\n',      # 꼴을 주지 않으면 Codex가 제 이름의 md로 만들어, 묶은 결과와 맞대지 못한다(2026-12-24 부탁 시험)
          'order_rules.csv': '# 정비 순서를 정할 기준 — 위에서부터 차례로 본다. 「기준」과 「먼저 할 것」은 이 가운데서 고른다: 멈춰 있나 · 경보가 남아 있나(예부터 · 아니오부터), 납기까지 시간 · 정비 시간(짧은 것부터 · 긴 것부터), 울린 경보 수(많은 것부터 · 적은 것부터)\n차례,기준,먼저 할 것,까닭\n',      # 고를 말을 정해 두지 않으면 Codex가 판마다 다른 말을 지어, 표를 손으로 고칠 때 무슨 말을 적어야 하는지 모른다(2026-12-25)
          'grouper/agent.json': json.dumps({'max_turns': 10}, indent=1) + '\n',
          'reviewer/agent.json': json.dumps({'max_turns': 14, 'rounds': 2}, indent=1) + '\n',
          # 정비 요청 서버의 연결은 넣어 주지 않는다 — 5편에서 등록을 맡길 때 잇는다. 미리 넣어 두면 3편의 「자료를 직접 찾아보지 않게」에 Codex가 그 연결을 지운다(2026-12-24 부탁 시험)
          'lead/agent.json': json.dumps({'max_turns': 8, 'asks_per_incident': 1}, indent=1) + '\n'}
NIGHTS = {n['date']: n for n in (N.LAST_NIGHT, N.TONIGHT)}
# 학생의 VS Code가 영상과 같은 화면이 되게(녹화한 브라우저의 설정과 같다 — 촬영/vscode/촬영도구/config.json). 앞의 것이 없으면 nights 안에 밤이 하나뿐일 때 「nights\\2026-12-03」 한 줄로 붙어 보이고,
# 뒤의 것이 없으면 .csv를 열 때 확장을 추천하는 알림이 오른쪽 아래의 Codex 입력칸을 가린다
SCREEN = {'explorer.compactFolders': False, 'extensions.ignoreRecommendations': True}


def reference_files(tools):
    """강사 판이 app/features/에 얹는 것 — 2편에서 학생이 만드는 계산 도구(read_margin.py)는 조사 에이전트의 도구 끝에 붙인다(검토자는 그 파일을 함께 쓴다)."""
    margin = (REFERENCE / 'read_margin.py').read_text(encoding='utf-8')
    files = {p.relative_to(REFERENCE).as_posix(): p.read_text(encoding='utf-8') for p in REFERENCE.rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.name != 'read_margin.py' and not p.name.startswith('incidents_')}
    return files | {'investigator/tools.py': tools.rstrip('\n') + '\n\n\n' + margin}


def build(folder, nights=None, reference=False, values=True):
    folder = Path(folder)
    if folder.exists():
        raise SystemExit(f'{folder}가 이미 있습니다 — 새 폴더를 줍니다.')
    nights = nights or [N.LAST_NIGHT['date']]
    data = G.files((system_root() / D5.MANUAL).read_text(encoding='utf-8'), [n['date'] for n in N.KNOWN_NIGHTS] + nights)
    for date in nights:
        if values:
            data |= {f'nights/{date}/{name}': text for name, text in N.night_files(NIGHTS[date]).items()}
    tools = (SOURCE / 'investigator_tools.py').read_text(encoding='utf-8')
    given = {'detection_rules.csv': N.RULES, 'investigator/tools.py': tools, 'grouper/tools.py': tools, 'alarm_agent/tools.py': tools}
    given |= {f'alarm_agent/{p.name}': p.read_text(encoding='utf-8') for p in (SOURCE / 'alarm_agent').iterdir() if p.is_file()}
    if reference:
        given |= reference_files(tools)
    else:
        given |= BLANKS | {f'investigator/{n}': (REFERENCE / 'investigator' / n).read_text(encoding='utf-8') for n in ('instructions.md', 'agent.json')}
    run_text = B5.renamed((SOURCE / 'run.py').read_text(encoding='utf-8'), [('# @UTF8_OUT@\n', F.UTF8_OUT, 1)], 'session8_night/run.py')
    B5.common(folder, data, given, run_text)
    for name in UTILS:
        B5.write(folder / 'app/utils' / name, (SOURCE / name).read_text(encoding='utf-8'))
    for name, source in SHARED.items():
        B5.write(folder / 'app/utils' / name, (HERE / source).read_text(encoding='utf-8'))
    for name in ('night_page.py', 'night_chart.py'):
        B5.write(folder / 'app/ui' / name, (SOURCE / name).read_text(encoding='utf-8'))
    B5.write(folder / '.vscode/settings.json', json.dumps(SCREEN) + '\n')
    write_metadata(folder, TITLE, '', extra_rules=RULES, readme_file=False)      # 위의 설정에 파일 숨김을 합친다
    system = folder.parent / SYSTEM
    for name, text in (M.files() | {'request_server.py': (SOURCE / 'request_server.py').read_text(encoding='utf-8')}).items():
        B5.write(system / name, text)
    if values:
        for name, text in (N.night_files(N.TONIGHT) | {f'business/{n}': t for n, t in G.night_business(N.TONIGHT['date']).items()}).items():
            B5.write(folder.parent / PLANT / N.TONIGHT['date'] / name, text)
    past = folder.parent / PAST                                      # 답을 아는 지난 밤 — 값과, 그날 조사한 답(session8_night/past/)과, 보고서의 답안지
    B5.write(past / 'report_expected.csv', G.REPORT_EXPECTED)
    for night in N.KNOWN_NIGHTS:
        for name, text in (N.night_files(night) if values else {}).items():
            B5.write(past / night['date'] / name, text)
        for p in (SOURCE / 'past' / night['date']).iterdir():
            B5.write(past / night['date'] / 'asked' / p.name, p.read_text(encoding='utf-8'))
    return folder


def answers_inside(folder):
    """학생 랩 폴더에 답이 될 것이 들었나 → 걸린 것 목록. 강사 판의 줄이 어느 파일에든 그대로 있거나(짧아서 누가 써도 같은 줄은 빼고, 코드는 흔한 한두 줄이 겹치기도 해 한 파일에 셋부터),
    아직 보지 않은 밤의 자료가 들었으면 걸린다."""
    tools = (SOURCE / 'investigator_tools.py').read_text(encoding='utf-8')
    given = set(tools.splitlines()) | {x for n in ('instructions.md', 'agent.json') for x in (REFERENCE / 'investigator' / n).read_text(encoding='utf-8').splitlines()}      # 학생에게도 주는 것
    given |= {x for text in BLANKS.values() for x in text.splitlines()}
    mine = {}
    for rel, text in reference_files(tools).items():
        for n, line in enumerate(text.splitlines(), 1):
            if len(line.strip()) >= 24 and line not in given:
                mine.setdefault(line.strip(), f'{rel}:{n}')
    out = []
    for p in student_files(folder):
        rel = p.relative_to(folder).as_posix()
        if rel.startswith('data/nights/'):
            if not rel.startswith(f'data/nights/{N.LAST_NIGHT["date"]}/'):
                out.append(f'{rel}: 아직 보지 않은 밤의 자료')
            continue
        same = [(n, mine[line.strip()]) for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1) if line.strip() in mine]
        code = [x for x in same if '.py:' in x[1]]
        out += [f'{rel}:{n}: 강사 판 {at}의 줄' for n, at in same if (n, at) not in code or len(code) > 2]
    return out


def pack_lab(folder):
    """학생 판을 옆 폴더 셋과 함께 묶고, 묶은 것이 폴더와 같은지 본다 → ZIP 경로."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name) + answers_inside(folder)
    if issues:
        raise ValueError(issues)
    archive = pack(folder, siblings=SIBLINGS, guide=False)
    from verify_packages import check_zip
    problems = check_zip(archive, folder, siblings=SIBLINGS, guide=False)[0]
    if problems:
        raise ValueError(problems)
    return archive


def apply():
    """정본 자리에 바꿔 끼우고 목록에 등록한다."""
    work = ROOT / '작업/검사/session8-night'
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix='publish-') as temp:
        made, home = build(Path(temp) / NAME), HOME / '랩'
        home.mkdir(parents=True, exist_ok=True)
        for name in (NAME, *SIBLINGS):
            if (home / name).exists():
                shutil.rmtree(home / name)
            shutil.copytree(made.parent / name, home / name)
        packed = pack_lab(home / NAME)
        register([entry('integrated-08-night', '통합반', SESSION, TITLE, 'v1-lab', home / NAME, guide_web=WEB, siblings=list(SIBLINGS))])
    return [packed]


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    where = p.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest')
    where.add_argument('--apply', action='store_true')
    p.add_argument('--reference', action='store_true')
    p.add_argument('--nights', default=N.LAST_NIGHT['date'])
    a = p.parse_args()
    if a.apply:
        if a.reference or a.nights != N.LAST_NIGHT['date']:
            p.error('--apply는 학생 판만 끼웁니다.')
        zips = apply()
    else:
        made = build(Path(a.dest) / NAME, a.nights.split(','), a.reference)
        print(made, sum(1 for x in made.rglob('*') if x.is_file()), '파일')
        zips = [] if a.reference or a.nights != N.LAST_NIGHT['date'] else [pack_lab(made)]
    for z in zips:
        print(f'{z} · {z.stat().st_size / 1e6:.1f}MB · sha256 {sha256(z)[:12]}')
