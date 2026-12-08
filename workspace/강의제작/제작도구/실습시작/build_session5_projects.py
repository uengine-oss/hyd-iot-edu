"""5회차 VS Code 랩 둘(통합반)을 새 구조(코딩랩 K-5~K-7)로 만든다.
- cause — VS Code 1 「지식 그래프와 지금 값을 읽어 원인 후보를 좁히는 에이전트 만들기」(cause-agent-lab)
- handover — VS Code 2 「앞에서 만든 에이전트가 원인 다음에 할 일까지 추천해 사람에게 넘기게 키우기」(handover-agent-lab)

    python build_session5_projects.py <cause|handover> --dest 작업/<작업 폴더>/<새 폴더> [--completed] [--base-graph <graph.json>]
    python build_session5_projects.py <cause|handover> --apply [--completed] [--base-graph <graph.json>]     (정본 교체 — 메인이 판을 읽고 정한 뒤 한다)

- cause에서 학생이 만드는 것(빈 파일로 둔다): app/features/tools.py(도구 함수 — 그래프 읽기 쿼리 도구 · 값을 기준과 견주는 도구) · instructions.md(지시) ·
  agent.json(걸음 한도) · expected.csv(기대 답). 미리 주는 것은 배관뿐이다(코딩랩 K-3, 설계 1 · 5절): app/utils/lab_agent.py(에이전트 루프 · 실행 기록 ·
  — 이 폴더의 lab_agent.py 그대로), app/ui/agent_page.py(결과 화면 — lab_agent_page.py 그대로)와 app/ui/theme.py(모든 랩이 함께 쓰는 화면 모양 — lab_theme.py 그대로), app/utils/graph.py(랩 DB에 읽기 쿼리를 보내는 통로 — session5_agent/graph.py), app/utils/db.py
  (랩 DB 준비 — 공용 lab_db.py를 이 랩 자리로 옮긴 것), run.py(session5_agent/run.py에 lab_frame.UTF8_OUT을 넣은 것).
- handover는 cause의 강사 마지막 판(reference/session5_agent/ — 도구 둘 · 지시 · 설정 · 기대 답 세 줄)과 같은 배관 위에서 시작한다(설계 3 · 5절). 새 빈 자리는
  app/features/result_fields.json(결과 칸) · value_limits.json(값을 쓸 기준) 둘이고, 학생은 tools.py에 판단 기능 도구 · 납기 도구를 더하고 값 도구에 거르는 기준을 넣으며
  지시 · 설정 · 기대 답을 고치고, 근거 칸을 도구 결과에서 옮기는 result.py를 새로 짓는다(배관 머리 설명의 자리). data/judge/에는 3회차 판단 기능을 생성할 때마다 3회차의 지금 판에서 그대로 옮겨 온다
  (judge_files — 3회차 파일은 고치지 않는다). 자료는 data_session5_handover.py(VS Code 1 자료를 바이트 그대로 받고 경보 둘 · 설비 상태 기록 · 납기 기록 · 아침 담당 메모를 더함).
- 자료: data_session5_agent.py — 바탕 그래프(--base-graph, 기본은 그 파일의 BASE_GRAPH)에 지식 층을 얹은 그래프, 경보 셋, 값 기록, 운전팀 메모.
  매뉴얼은 시스템 루트의 it/portal/www/samples/HM-8_cooler-fan-manual.md를 그대로 싣는다. 4회차 새 그래프가 오면 --base-graph(또는 BASE_GRAPH)만 바꾼다.
- 강사 참조: reference/session5_agent/ · reference/session5_handover/(그 랩 끝의 한 판). 학생 폴더에는 들어가지 않고(코딩랩 K-4), --completed의 완성본에만 들어간다.
- --completed: 학생 폴더를 복사해 강사 참조로 채운 완성본(실습 ZIP 밖의 별도 묶음)을 만들고, 무료 명령(load · tools · 읽기 전용 확인)을 실제로 돌려
  <이름>-completed-execution.json에 남긴다. 수업 모델은 부르지 않는다(agent는 돌리지 않는다). 돌리려고 띄운 랩 DB 컨테이너는 끝에 docker rm -f -v로 지운다.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile

import data_session2_design as DD
import data_session3 as D3
import data_session5_agent as D
import data_session5_handover as DH
import lab_frame as F
import session3_answers as A3
from lab_package import PRIVATE, ROOT, entry, pack, register, student_files, system_root, write_zip
from project_layout import DB_RULE, errors, model_rule, write_metadata

HERE = Path(__file__).resolve().parent
SRC = HERE / 'session5_agent'
WORK = ROOT / '작업/검사/session5-projects'
COURSE, SESSION = '통합반', '온라인 05회차'
DEST = F.OUT / '통합반/실습/05회차/랩'
EXTRA_RULES = DB_RULE + '\n' + model_rule('`python run.py agent`')

# 빈 파일 — 맨 윗줄에 무엇이 들어가는지 한 줄(코딩랩 K-5). 값 · 선택 · 해결 로직은 적지 않는다(K-4).
BLANKS = {
    'tools.py': ('"""에이전트가 쓸 도구 — 이 파일의 공개 함수 하나가 도구 하나다(함수 이름 = 도구 이름, 함수 바로 아래 설명 글 = 모델이 읽고 고르는 설명, 인자 = 넣을 값).\n'
                 '설명 글을 쓰는 꼴은 app/utils/lab_agent.py 맨 위 설명에, 랩 DB에 쿼리를 보내는 통로는 app/utils/graph.py에 있다.\n"""\n'),
    'instructions.md': '<!-- 에이전트가 매번 받는 지시를 적는 곳 — 이 주석 줄은 모델에게 보내지 않는다 -->\n',
    'agent.json': '{"_": "에이전트 설정 — max_turns = 한 경보에서 모델을 부르는 횟수의 한도(걸음 한도)", "max_turns": null}\n',
    'expected.csv': '# 경보마다 에이전트가 넘겼어야 할 기대 답 한 줄 — 첫 열은 경보 번호(data/alarms.csv의 alarm_id)이고, 그 뒤 열은 무엇을 적을지 정해 쓴다\n',
}
# 새 빈 자리는 둘이다(흐름 VS Code 2 ② — 결과 칸 · 값을 쓸 기준). 근거 칸을 채우는 app/features/result.py는 빈 파일로 두지 않는다 — 배관은 그 파일이 있으면
# make_result를 부르므로 빈 파일이 있으면 ⑧ 전에 돌린 agent가 멈추고, 없으면 결과 칸 없이 VS Code 1처럼 돈다. ⑧에서 Codex가 배관 머리 설명(app/utils/lab_agent.py)의 자리에 만든다.
HANDOVER_BLANKS = {
    'result_fields.json': '{"_": "결과 칸 — 경보마다 에이전트가 낼 칸을 \\"칸 이름\\": \\"그 칸에 적는 것 한 줄\\"로 적는다(_로 시작하는 칸은 메모)"}\n',
    'value_limits.json': '{"_": "값을 쓸 기준 — 값 도구가 읽어 믿을 수 없는 값을 거르는 숫자를 적는다(_로 시작하는 칸은 메모)"}\n',
}
# 공용 lab_db.py를 이 랩 자리(app/utils/db.py)와 이 랩 명령으로 옮긴다 — 바꿀 글이 원본에 정해진 수만큼 있어야 한다(원본이 바뀌면 여기서 멈춘다)
DB_RENAMES = [
    ('HERE=Path(__file__).resolve().parent\n', 'HERE=Path(__file__).resolve().parents[2]\n', 1),
    ('python lab_db.py 를 다시 실행하세요.', 'python run.py load를 다시 실행합니다.', 1),
    ('새 DB는 비어 있으니, 저장해 둔 적재 · 수정 파일을 같은 순서로 다시 실행하세요.', '새 DB에 그래프를 이어서 올립니다.', 1),
    ("if renewed:print('새로 만든 랩 DB라 비어 있습니다. 적재부터 다시 실행하세요.')", "if renewed:print('새로 만든 랩 DB라 비어 있어 그래프를 이어서 올립니다.')", 1),
]
# 강사 참조 기대 답의 근거 줄이 가리키는 메모 줄에 있어야 하는 글 — 메모를 고치면 여기서 멈춰 기대 답의 줄 번호를 함께 고치게 한다
MEMO_LINES = {6: '핀 사이에 먼지와 기름때', 7: '팬은 소리와 떨림이 평소와 같았다', 11: '팬 벨트가 늘어나', 16: '팬 진동 센서(VS1) 선이'}
MANUAL_LINES = {38: '핀 오염을 1순위 원인으로'}
# handover 강사 기대 답이 가리키는 줄(아침 담당 메모 · 판단 기능의 결정표 · 납기 기록 · 매뉴얼)
MORNING_LINES = {5: '무엇 때문인지부터', 6: '언제 잰 값인지와 함께', 7: '하나를 먼저 추천', 8: '판단 기능이 낸 그대로', 9: '납기가 얼마나 남았는지',
                 10: '제가 승인합니다', 11: '믿을 수 없는 값이 있었으면', 13: '그 값으로 원인을 정하지 마세요', 14: '판정까지 받아 두고 싶습니다'}
RULE_LINES = {2: '지금 해도 되나,1,', 5: '불리한 점은 없나,1,', 6: '지금 해도 되나,4,'}
ORDER_LINES = {10: 'MO-1123-07,HYD-01,'}
HANDOVER_MANUAL_LINES = {34: '핀 오염으로 판정한다', 67: '경보 해제에 실패할 수 있으므로'}


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def renamed(text, pairs, source):
    for old, new, times in pairs:
        if text.count(old) != times:
            raise ValueError(f'{source}: 바꿀 글이 {text.count(old)}번 나옵니다(정해 둔 수 {times}) — {old!r}')
        text = text.replace(old, new)
    return text


def db_source():
    text = (HERE / 'lab_db.py').read_text(encoding='utf-8')
    text = renamed(text, DB_RENAMES, 'lab_db.py')
    if '랩_연결.json' not in text:
        raise ValueError('lab_db.py: 연결 파일 이름(랩_연결.json)이 없습니다 — 원본이 바뀌었으면 이 생성기의 바꿈을 다시 봅니다.')
    return text.replace('랩_연결.json', '.lab_connection.json')


def run_source(title_pairs=()):
    return renamed((SRC / 'run.py').read_text(encoding='utf-8'), [('# @UTF8_OUT@\n', F.UTF8_OUT, 1), *title_pairs], 'session5_agent/run.py')


def check_lines(name, text, table, owner):
    lines = text.split('\n')
    for no, needle in table.items():
        if no > len(lines) or needle not in lines[no - 1]:
            raise ValueError(f'{name}:{no}에 「{needle}」가 없습니다 — {owner}의 근거 줄 번호를 함께 고칩니다.')


def check_reference(data):
    """강사 참조 기대 답이 가리키는 메모 · 매뉴얼 줄이 그 글을 담고 있는가."""
    check_lines('data/notes/operations_memo.md', data['notes/operations_memo.md'], MEMO_LINES, 'reference/session5_agent/expected.csv')
    check_lines('data/manuals/hm8_manual.md', data['manuals/hm8_manual.md'], MANUAL_LINES, 'reference/session5_agent/expected.csv')


def common(folder, data, blanks, run_text):
    """두 랩이 같이 쓰는 배관과 규칙 파일을 쓴다."""
    for name, text in data.items():
        write(folder / 'data' / name, text)
    for name, text in blanks.items():
        write(folder / 'app/features' / name, text)
    write(folder / 'app/utils/lab_agent.py', (HERE / 'lab_agent.py').read_text(encoding='utf-8'))
    write(folder / 'app/ui/agent_page.py', (HERE / 'lab_agent_page.py').read_text(encoding='utf-8'))
    write(folder / 'app/ui/theme.py', (HERE / 'lab_theme.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/graph.py', (SRC / 'graph.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/db.py', db_source())
    write(folder / 'run.py', run_text)
    write(folder / '.env.example', F.ENV_EXAMPLE)


def build_cause(folder, base_graph):
    """VS Code 1 학생 랩 폴더 하나를 folder에 쓴다."""
    folder = Path(folder)
    manual = (system_root() / D.MANUAL).read_text(encoding='utf-8')
    data = D.files(manual, base_graph)
    check_reference(data)
    common(folder, data, BLANKS, run_source())
    write_metadata(folder, LABS['cause']['title'], '', extra_rules=EXTRA_RULES, readme_file=False)
    return folder


# ───────────── handover — 3회차 판단 기능을 그 자리에서 옮겨 온다 ─────────────
S3 = HERE / 'session3_judge'
SHARED3 = HERE / 'session3_shared'
SRC2 = HERE / 'session5_handover'


def session3_reference():
    """3회차 06 판단 기능의 강사 판(reference/session3_judge_answer.py) — 판정 기능 JUDGE · 인터록 규칙 · 견줄 성과 표."""
    spec = importlib.util.spec_from_file_location('session3_judge_answer', HERE / 'reference/session3_judge_answer.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def judge_source(ref):
    """판정 기능 judge.py — 3회차 빈 판정 기능의 머리(받는 것 · 내는 것)에 3회차 강사 판의 몸통을 얹은 것(3회차 06을 마친 판정 기능의 꼴)."""
    blank = (S3 / 'judge_blank.py').read_text(encoding='utf-8')
    head = blank[:blank.index('"""', 3) + 3]
    head = renamed(head, [('판정 기능 — 조치 하나를 결정표로 판정한다. Codex와 함께 채운다.',
                           '판정 기능 — 조치 하나를 결정표로 판정한다. 3회차에 Codex와 함께 채운 것이고, 이 폴더의 decide.py(판단 기능)가 부른다. 고치지 않는다.', 1),
                          ('받는 것(run.py가 넘긴다)', '받는 것(decide.py가 넘긴다)', 1),
                          ('app/utils/tables.py의 policy(글)', '같은 폴더 tables.py의 policy(글)', 1)], 'session3_judge/judge_blank.py')
    body = ref.JUDGE
    first = body.split('\n', 1)
    if not (first[0].startswith('"""') and first[0].endswith('"""') and len(first[0]) > 6):
        raise ValueError('reference/session3_judge_answer.JUDGE의 첫 줄이 한 줄짜리 설명 글이 아닙니다 — 판정 기능 몸통을 떼어 낼 자리가 바뀌었으면 judge_source를 다시 봅니다.')
    return head + '\n' + first[1]


def judge_files():
    """data/judge/ — 3회차 판단 기능(판정 기능 · 예상 유온 셈 · 원 환산 셈 · 표 읽기)과 그 표. 생성할 때마다 3회차의 지금 판에서 읽는다.
    표는 3회차 강사의 마지막 판: 05의 결정표(session3_answers) + 06에서 더한 인터록 규칙과 결정의 입력 데이터(예상_유온) + 06 견줄 성과 표 + 조치별 설정 + 센서 한계."""
    ref = session3_reference()
    tables = A3.tables()
    decisions = renamed(tables['decisions.csv'], [('운전_모드|조치_종류,', '운전_모드|조치_종류|예상_유온,', 1)], 'session3_answers decisions.csv')
    rules = tables['rules.csv'] + D3.csv_text(['x'] * 6, [ref.INTERLOCK_RULE]).split('\n', 1)[1]
    measures = D3.csv_text(['성과', 'BSC_관점', '셈', '환산값', '까닭'], ref.MEASURES)
    forecast = renamed((S3 / 'forecast.py').read_text(encoding='utf-8'),
                       [("ROOT / 'data' / 'action_settings.csv'", "Path(__file__).resolve().parent / 'action_settings.csv'", 1),
                        ('"""data/action_settings.csv →', '"""같은 폴더의 action_settings.csv →', 1)], 'session3_judge/forecast.py')
    money = renamed((S3 / 'money.py').read_text(encoding='utf-8'),
                    [("ROOT / 'data' / 'plant' / 'sensors.csv'", "Path(__file__).resolve().parent / 'sensors.csv'", 1)], 'session3_judge/money.py')
    return {'judge/decide.py': (SRC2 / 'decide.py').read_text(encoding='utf-8'),
            'judge/judge.py': judge_source(ref),
            'judge/forecast.py': forecast,
            'judge/money.py': money,
            'judge/tables.py': (SHARED3 / 'tables.py').read_text(encoding='utf-8'),
            'judge/decisions.csv': decisions,
            'judge/rules.csv': rules,
            'judge/compare_measures.csv': measures,
            'judge/action_settings.csv': D3.csv_text(D3.SETTINGS_COLS, D3.SETTINGS),
            'judge/sensors.csv': DD.texts()['sensors.csv']}


# VS Code 1 강사 마지막 판을 받아 시작한다 — 그 파일 머리의 「완성본」 말만 이 랩의 말로 바꾼다(바꿀 글이 꼭 한 번 있어야 한다)
START_FROM_CAUSE = {
    'tools.py': [('원인 후보를 좁히는 에이전트의 완성본 한 판.', '원인 후보를 좁히는 에이전트의 도구 — 이 랩은 이 판에서 시작한다.', 1)],
    'instructions.md': [('원인 후보를 좁히는 에이전트의 완성본 한 판', '원인 후보를 좁히는 에이전트의 지시 — 이 랩은 이 판에서 시작한다', 1)],
    'agent.json': [], 'expected.csv': [],
}
HANDOVER_RUN = [('원인 후보를 좁히는 에이전트 만들기 — 실행 파일', '「그래서 무엇을 하나」까지 넘기는 에이전트 만들기 — 실행 파일', 1)]


def handover_blanks():
    """handover의 app/features — VS Code 1 강사 마지막 판(바이트 그대로, 머리의 「완성본」 말만 바꿈)과 새 빈 자리 셋."""
    out = {name: renamed((HERE / 'reference/session5_agent' / name).read_text(encoding='utf-8'), pairs, f'reference/session5_agent/{name}')
           for name, pairs in START_FROM_CAUSE.items()}
    return out | HANDOVER_BLANKS


def check_handover_reference(data):
    check_lines('data/notes/morning_memo.md', data['notes/morning_memo.md'], MORNING_LINES, 'reference/session5_handover/expected.csv')
    check_lines('data/judge/rules.csv', data['judge/rules.csv'], RULE_LINES, 'reference/session5_handover/expected.csv')
    check_lines('data/business/orders.csv', data['business/orders.csv'], ORDER_LINES, 'reference/session5_handover/expected.csv')
    check_lines('data/manuals/hm8_manual.md', data['manuals/hm8_manual.md'], HANDOVER_MANUAL_LINES, 'reference/session5_handover/expected.csv')


def build_handover(folder, base_graph):
    """VS Code 2 학생 랩 폴더 하나를 folder에 쓴다."""
    folder = Path(folder)
    manual = (system_root() / D.MANUAL).read_text(encoding='utf-8')
    data = DH.files(manual, base_graph) | judge_files()
    check_reference(data)
    check_handover_reference(data)
    common(folder, data, handover_blanks(), run_source(HANDOVER_RUN))
    write_metadata(folder, LABS['handover']['title'], '', extra_rules=EXTRA_RULES, readme_file=False)
    return folder


LABS = {
    'cause': dict(name='cause-agent-lab', id='integrated-05-cause-agent', title='지식 그래프와 지금 값을 읽어 원인 후보를 좁히는 에이전트 만들기',
                  version='v1-lab',   # 2026-12-09: 첫 판 — 흐름 초안 4판(사용자 확정 12-09)대로, 배관 lab_agent(c9bd2143)와 첫 측정 자료(측정/make_data.py와 같은 값)
                  build=build_cause, ref=HERE / 'reference/session5_agent', reference=('tools.py', 'instructions.md', 'agent.json', 'expected.csv'),
                  tools=['run_graph_query', 'compare_evidence']),
    'handover': dict(name='handover-agent-lab', id='integrated-05-handover-agent', title='앞에서 만든 에이전트가 원인 다음에 할 일까지 추천해 사람에게 넘기게 키우기',
                     version='v1-lab',   # 2026-12-09: 첫 판 — 실습흐름.md 5절(사용자 확정 12-09)대로, VS Code 1 강사 판 위에. 작업 2026-12-08_통합5-실습-새로짜기
                     build=build_handover, ref=HERE / 'reference/session5_handover',
                     reference=('tools.py', 'instructions.md', 'agent.json', 'expected.csv', 'result_fields.json', 'value_limits.json', 'result.py'),
                     tools=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines']),
}


def validate(folder, lab):
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    if issues:
        raise ValueError(issues)
    pack(folder)
    from verify_packages import check_zip
    problems = check_zip(folder.parent / (folder.name + '.zip'), folder)[0]
    if problems:
        raise ValueError(problems)
    return entry(lab['id'], COURSE, SESSION, lab['title'], lab['version'], folder)


def remove_lab_db(folder):
    """그 폴더가 띄운 랩 DB 컨테이너를 익명 볼륨째 지우고(CLAUDE.md 4절) 연결 파일도 지운다. 지운 컨테이너 이름을 돌려준다."""
    state = Path(folder) / '.lab_connection.json'
    if not state.is_file():
        return None
    name = json.loads(state.read_text(encoding='utf-8'))['container']
    subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True, text=True, check=True)
    left = subprocess.run(['docker', 'ps', '-a', '-q', '--filter', f'name=^/{name}$'], capture_output=True, text=True, check=True).stdout.strip()
    if left:
        raise RuntimeError(f'랩 DB 컨테이너 {name}가 지워지지 않았습니다.')
    state.unlink()
    return name


READ_ONLY_CHECK = ('from app.features import tools; r = tools.run_graph_query("CREATE (n:Probe) RETURN n"); '
                   'print(r); raise SystemExit(0 if "error" in r and "읽기만" in r["error"] else 1)')


def completed(starter, destination, lab):
    """완성본(실습 ZIP 밖의 별도 묶음) — 강사 참조로 채우고 무료 명령만 실제로 돌린다. 돌려주는 값 = (폴더, ZIP)."""
    folder = Path(destination) / 'completed' / starter.name
    if folder.exists():
        raise SystemExit(f'{folder}가 이미 있습니다. 다른 --dest를 씁니다.')
    shutil.copytree(starter, folder)
    for name in lab['reference']:
        write(folder / 'app/features' / name, (lab['ref'] / name).read_text(encoding='utf-8'))
    write_metadata(folder, lab['title'] + ' · 완성본', '', extra_rules=EXTRA_RULES, readme_file=False)
    logs = {}
    try:
        for label, args in (('load', ['run.py', 'load']), ('tools', ['run.py', 'tools']), ('읽기 전용 확인', ['-c', READ_ONLY_CHECK])):
            p = subprocess.run([sys.executable, '-X', 'utf8', '-B', *args], cwd=folder, capture_output=True, text=True, encoding='utf-8')
            logs[label] = {'exit': p.returncode, 'output': (p.stdout + p.stderr).strip()}
            if p.returncode:
                raise RuntimeError(f'완성본 {label} 실패\n{logs[label]["output"][:3000]}')
        names = [s['function']['name'] for s in json.loads((folder / 'output/tools.json').read_text(encoding='utf-8'))]
        if names != lab['tools']:
            raise RuntimeError(f'완성본 도구 목록이 강사 참조와 다릅니다: {names}')
    finally:
        logs['지운 랩 DB'] = remove_lab_db(folder)
    shutil.rmtree(folder / 'output', ignore_errors=True)
    archive = Path(destination) / (starter.name + '-completed.zip')
    write_zip(archive, [(starter.name + '/' + p.relative_to(folder).as_posix(), p.read_bytes()) for p in student_files(folder, PRIVATE)])
    write(Path(destination) / (starter.name + '-completed-execution.json'), json.dumps(logs, ensure_ascii=False, indent=2) + '\n')
    return folder, archive


def generate(key, dest=None, apply=False, with_completed=False, base_graph=D.BASE_GRAPH):
    lab = LABS[key]
    if dest is not None:
        parent = Path(dest).resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            raise SystemExit('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        folder = parent / lab['name']
        if folder.exists():
            raise SystemExit(f'{folder}가 이미 있습니다. 다른 --dest를 씁니다.')
        lab['build'](folder, base_graph)
        validate(folder, lab)
        if with_completed:
            completed(folder, parent, lab)
        print(folder)
        return 0
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
        source = lab['build'](Path(temp) / 'out' / lab['name'], base_graph)
        validate(source, lab)
        archive = completed(source, Path(temp) / 'done', lab)[1] if with_completed else None
        target = DEST / lab['name']
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)
        shutil.copyfile(source.parent / (lab['name'] + '.zip'), DEST / (lab['name'] + '.zip'))
        register([validate(target, lab)])
        if archive:
            done = DEST.parent / '완성본' / archive.name
            done.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(archive, done)
    print(target)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('lab', choices=list(LABS))
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', help='작업/ 아래 새 폴더 — 학생 랩 폴더 · ZIP(· 완성본)을 그 안에 만든다')
    where.add_argument('--apply', action='store_true', help='정본 자리(산출물/통합반/실습/05회차/랩)에 바꿔 끼우고 package-index에 등록한다')
    parser.add_argument('--completed', action='store_true', help='완성본도 만든다(무료 명령만 실제로 돌린다)')
    parser.add_argument('--base-graph', type=Path, default=D.BASE_GRAPH, help='지식 층을 얹을 바탕 그래프(nodes · rels JSON)')
    args = parser.parse_args(argv)
    return generate(args.lab, args.dest, args.apply, args.completed, args.base_graph)


if __name__ == '__main__':
    sys.exit(main())
