"""8회차 VS Code 실습(하룻밤에 쏟아진 경보를 에이전트 여럿과 함께 처리하기 — 영상 다섯 편이 한 폴더를 이어 쓴다)의 랩을 짓는다. **짓는 중** — 다섯 편의 배관이 섰고, 4편의 채점과 학생이 받을 빈 틀 · 가이드가 남았다.

    python build_session8_night.py --dest <새 폴더> [--reference] [--nights 2026-12-03,2026-12-09]

- --dest는 검사용 사본만 짓는다(산출물과 목록은 건드리지 않는다). --reference는 학생이 채울 자리에 강사 판(reference/session8_night/)을 얹는다 — 시험용.
- 자료: 값과 감지 기준 data_session8_night.py, 그래프 · 매뉴얼 · 업무 자료 data_session8_graph.py. 배관(에이전트 루프 · 결과 화면 · 랩 DB · .env.example)은 5회차 생성기의 common 그대로.
- 옛 8회차 랩(build_session8_projects.py — 승인 · 검토 랩 둘)은 새 랩이 다 서면 바꿔 끼운다. 그때까지 두 생성기는 서로 읽지 않는다.
- 랩 폴더 옆에 셋을 함께 쓴다. maintenance-system/은 6회차 학생이 쓰던 정비 시스템의 12월 10일 판(점검 기록 · 정비 요청 표 · 요청 서버), plant-data/는 설비의 값이 모이는 곳, past-nights/는 답을 아는 지난 밤 둘과 보고서의 답안지다.
- 어젯밤 자료(2026-12-09)는 마지막 편에서 처음 본다. 학생의 AI는 랩 폴더 전체를 읽으므로(코딩랩 물음 5) 랩 폴더 밖 plant-data/에 두고, morning 명령이 그때 받아 온다. 보고서의 답안지도 같은 까닭으로 past-nights/에 두고, measure 명령이 가져온다.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_session5_projects as B5  # noqa: E402
import data_session5_agent as D5  # noqa: E402
import data_session8_graph as G  # noqa: E402
import data_session8_night as N  # noqa: E402
import data_session8_system as M  # noqa: E402
import lab_frame as F  # noqa: E402
from lab_package import system_root  # noqa: E402
from project_layout import model_rule, write_metadata  # noqa: E402

NAME, TITLE = 'night-alarm-lab', '하룻밤에 쏟아진 경보를 에이전트 여럿과 함께 처리하기'
SOURCE, REFERENCE = HERE / 'session8_night', HERE / 'reference/session8_night'
UTILS = ('detect.py', 'nights.py', 'grouping.py', 'team.py', 'meeting.py', 'review.py', 'registering.py', 'morning.py', 'measure.py')
SHARED = {'mcp_client.py': 'lab_mcp.py', 'approval.py': 'lab_approval.py'}
RULES = B5.DB_RULE + '\n' + model_rule('`python run.py each` · `group` · `alone` · `investigate` · `report` · `review` · `measure` · `request` · `morning`')
BLANKS = {'investigator/brief.md': '<!-- 사건 하나를 조사 에이전트에게 맡기는 글 — {{사건}} {{경보}} {{설비}} {{시간}} 자리는 사건마다 코드가 채운다(app/utils/team.py 맨 위 설명) -->\n',
          'incident_expected.csv': '# 답안지 — 한 사건에 한 줄. 「밤」은 2026-12-03처럼 적고, 「경보」에는 그 사건에 든 경보 번호를 띄어 적는다(예: 1 2 11)\n밤,사건,경보,원인,정비팀이 한 일,근거\n',      # 꼴을 주지 않으면 Codex가 제 이름의 md로 만들어, 묶은 결과와 맞대지 못한다(2026-12-24 부탁 시험)
          'lead/agent.json': json.dumps({'max_turns': 8, 'asks_per_incident': 1, 'mcp_servers': {'maintenance-requests': {'url': 'http://127.0.0.1:8765/mcp', 'enabled_tools': ['list_requests']}}}, indent=1) + '\n'}
NIGHTS = {n['date']: n for n in (N.LAST_NIGHT, N.TONIGHT)}


def reference_files(tools):
    """강사 판이 app/features/에 얹는 것 — 2편에서 학생이 만드는 계산 도구(read_margin.py)는 조사 에이전트와 검토자의 도구 끝에 붙인다."""
    margin = (REFERENCE / 'read_margin.py').read_text(encoding='utf-8')
    files = {p.relative_to(REFERENCE).as_posix(): p.read_text(encoding='utf-8') for p in REFERENCE.rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.name != 'read_margin.py' and not p.name.startswith('incidents_')}
    return files | {f'{who}/tools.py': tools.rstrip('\n') + '\n\n\n' + margin for who in ('investigator', 'reviewer')}


def build(folder, nights=None, reference=False, values=True):
    folder = Path(folder)
    if folder.exists():
        raise SystemExit(f'{folder}가 이미 있습니다 — 새 폴더를 줍니다.')
    data = G.files((system_root() / D5.MANUAL).read_text(encoding='utf-8'))
    for date in nights or [N.LAST_NIGHT['date']]:
        if values:
            data |= {f'nights/{date}/{name}': text for name, text in N.night_files(NIGHTS[date]).items()}
    tools = (SOURCE / 'investigator_tools.py').read_text(encoding='utf-8')
    given = {'detection_rules.csv': N.RULES, 'investigator/tools.py': tools, 'grouper/tools.py': tools, 'reviewer/tools.py': tools, 'alarm_agent/tools.py': tools}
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
    write_metadata(folder, TITLE, '', extra_rules=RULES, readme_file=False)
    system = folder.parent / 'maintenance-system'
    for name, text in (M.files() | {'request_server.py': (SOURCE / 'request_server.py').read_text(encoding='utf-8')}).items():
        B5.write(system / name, text)
    if values:
        for name, text in N.night_files(N.TONIGHT).items():
            B5.write(folder.parent / 'plant-data' / N.TONIGHT['date'] / name, text)
    past = folder.parent / 'past-nights'                             # 답을 아는 지난 밤 — 값과, 그날 조사한 답(session8_night/past/)과, 보고서의 답안지
    B5.write(past / 'report_expected.csv', G.REPORT_EXPECTED)
    for night in N.KNOWN_NIGHTS:
        for name, text in (N.night_files(night) if values else {}).items():
            B5.write(past / night['date'] / name, text)
        for p in (SOURCE / 'past' / night['date']).iterdir():
            B5.write(past / night['date'] / 'asked' / p.name, p.read_text(encoding='utf-8'))
    return folder


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--dest', required=True)
    p.add_argument('--reference', action='store_true')
    p.add_argument('--nights', default=N.LAST_NIGHT['date'])
    a = p.parse_args()
    made = build(Path(a.dest) / NAME, a.nights.split(','), a.reference)
    print(made, sum(1 for x in made.rglob('*') if x.is_file()), '파일')
