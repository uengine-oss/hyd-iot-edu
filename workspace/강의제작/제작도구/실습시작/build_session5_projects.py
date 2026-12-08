"""5회차 VS Code 1 랩 — 지식 그래프와 지금 값을 읽어 원인 후보를 좁히는 에이전트 만들기(cause-agent-lab, 통합반)를 새 구조(코딩랩 K-5~K-7)로 만든다.

    python build_session5_projects.py cause --dest 작업/<작업 폴더>/<새 폴더> [--completed] [--base-graph <graph.json>]
    python build_session5_projects.py cause --apply [--completed] [--base-graph <graph.json>]     (정본 교체 — 메인이 판을 읽고 정한 뒤 한다)

- 학생이 만드는 것(빈 파일로 둔다): app/features/tools.py(도구 함수 — 그래프 읽기 쿼리 도구 · 값을 기준과 견주는 도구) · instructions.md(지시) ·
  agent.json(걸음 한도) · expected.csv(기대 답). 미리 주는 것은 배관뿐이다(코딩랩 K-3, 설계 1 · 5절): app/utils/lab_agent.py(에이전트 루프 · 실행 기록 ·
  — 이 폴더의 lab_agent.py 그대로), app/ui/agent_page.py(결과 화면 — lab_agent_page.py 그대로)와 app/ui/theme.py(모든 랩이 함께 쓰는 화면 모양 — lab_theme.py 그대로), app/utils/graph.py(랩 DB에 읽기 쿼리를 보내는 통로 — session5_agent/graph.py), app/utils/db.py
  (랩 DB 준비 — 공용 lab_db.py를 이 랩 자리로 옮긴 것), run.py(session5_agent/run.py에 lab_frame.UTF8_OUT을 넣은 것).
- 자료: data_session5_agent.py — 바탕 그래프(--base-graph, 기본은 그 파일의 BASE_GRAPH)에 지식 층을 얹은 그래프, 경보 셋, 값 기록, 운전팀 메모.
  매뉴얼은 시스템 루트의 it/portal/www/samples/HM-8_cooler-fan-manual.md를 그대로 싣는다. 4회차 새 그래프가 오면 --base-graph(또는 BASE_GRAPH)만 바꾼다.
- 강사 참조: reference/session5_agent/(도구 · 지시 · 설정 · 기대 답의 한 판). 학생 폴더에는 들어가지 않고(코딩랩 K-4), --completed의 완성본에만 들어간다.
- --completed: 학생 폴더를 복사해 강사 참조로 채운 완성본(실습 ZIP 밖의 별도 묶음)을 만들고, 무료 명령(load · tools · 읽기 전용 확인)을 실제로 돌려
  <이름>-completed-execution.json에 남긴다. 수업 모델은 부르지 않는다(agent는 돌리지 않는다). 돌리려고 띄운 랩 DB 컨테이너는 끝에 docker rm -f -v로 지운다.
"""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import sys
import tempfile

import data_session5_agent as D
import lab_frame as F
from lab_package import PRIVATE, ROOT, entry, pack, register, student_files, system_root, write_zip
from project_layout import DB_RULE, errors, model_rule, write_metadata

HERE = Path(__file__).resolve().parent
SRC = HERE / 'session5_agent'
REF = HERE / 'reference/session5_agent'
WORK = ROOT / '작업/검사/session5-projects'
NAME = 'cause-agent-lab'
ID = 'integrated-05-cause-agent'
COURSE, SESSION = '통합반', '온라인 05회차'
TITLE = '지식 그래프와 지금 값을 읽어 원인 후보를 좁히는 에이전트 만들기'
VERSION = 'v1-lab'   # 2026-12-09: 첫 판 — 흐름 초안 4판(사용자 확정 12-09)대로, 배관 lab_agent(c9bd2143)와 첫 측정 자료(측정/make_data.py와 같은 값). 작업 2026-12-08_통합5-실습-새로짜기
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
REFERENCE = ('tools.py', 'instructions.md', 'agent.json', 'expected.csv')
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


def run_source():
    return renamed((SRC / 'run.py').read_text(encoding='utf-8'), [('# @UTF8_OUT@\n', F.UTF8_OUT, 1)], 'session5_agent/run.py')


def check_reference(data):
    """강사 참조 기대 답이 가리키는 메모 · 매뉴얼 줄이 그 글을 담고 있는가."""
    memo = data['notes/operations_memo.md'].split('\n')
    manual = data['manuals/hm8_manual.md'].split('\n')
    for lines, table, name in ((memo, MEMO_LINES, 'data/notes/operations_memo.md'), (manual, MANUAL_LINES, 'data/manuals/hm8_manual.md')):
        for no, needle in table.items():
            if no > len(lines) or needle not in lines[no - 1]:
                raise ValueError(f'{name}:{no}에 「{needle}」가 없습니다 — reference/session5_agent/expected.csv의 근거 줄 번호를 함께 고칩니다.')


def build(folder, base_graph):
    """학생 랩 폴더 하나를 folder에 쓴다."""
    folder = Path(folder)
    manual = (system_root() / D.MANUAL).read_text(encoding='utf-8')
    data = D.files(manual, base_graph)
    check_reference(data)
    for name, text in data.items():
        write(folder / 'data' / name, text)
    for name, text in BLANKS.items():
        write(folder / 'app/features' / name, text)
    write(folder / 'app/utils/lab_agent.py', (HERE / 'lab_agent.py').read_text(encoding='utf-8'))
    write(folder / 'app/ui/agent_page.py', (HERE / 'lab_agent_page.py').read_text(encoding='utf-8'))
    write(folder / 'app/ui/theme.py', (HERE / 'lab_theme.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/graph.py', (SRC / 'graph.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/db.py', db_source())
    write(folder / 'run.py', run_source())
    write(folder / '.env.example', F.ENV_EXAMPLE)
    write_metadata(folder, TITLE, '', extra_rules=EXTRA_RULES, readme_file=False)
    return folder


def validate(folder):
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    if issues:
        raise ValueError(issues)
    pack(folder)
    from verify_packages import check_zip
    problems = check_zip(folder.parent / (folder.name + '.zip'), folder)[0]
    if problems:
        raise ValueError(problems)
    return entry(ID, COURSE, SESSION, TITLE, VERSION, folder)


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


def completed(starter, destination):
    """완성본(실습 ZIP 밖의 별도 묶음) — 강사 참조로 채우고 무료 명령만 실제로 돌린다. 돌려주는 값 = (폴더, ZIP)."""
    folder = Path(destination) / 'completed' / starter.name
    if folder.exists():
        raise SystemExit(f'{folder}가 이미 있습니다. 다른 --dest를 씁니다.')
    shutil.copytree(starter, folder)
    for name in REFERENCE:
        write(folder / 'app/features' / name, (REF / name).read_text(encoding='utf-8'))
    write_metadata(folder, TITLE + ' · 완성본', '', extra_rules=EXTRA_RULES, readme_file=False)
    logs = {}
    try:
        for label, args in (('load', ['run.py', 'load']), ('tools', ['run.py', 'tools']), ('읽기 전용 확인', ['-c', READ_ONLY_CHECK])):
            p = subprocess.run([sys.executable, '-X', 'utf8', '-B', *args], cwd=folder, capture_output=True, text=True, encoding='utf-8')
            logs[label] = {'exit': p.returncode, 'output': (p.stdout + p.stderr).strip()}
            if p.returncode:
                raise RuntimeError(f'완성본 {label} 실패\n{logs[label]["output"][:3000]}')
        names = [s['function']['name'] for s in json.loads((folder / 'output/tools.json').read_text(encoding='utf-8'))]
        if names != ['run_graph_query', 'compare_evidence']:
            raise RuntimeError(f'완성본 도구 목록이 강사 참조와 다릅니다: {names}')
    finally:
        logs['지운 랩 DB'] = remove_lab_db(folder)
    shutil.rmtree(folder / 'output', ignore_errors=True)
    archive = Path(destination) / (starter.name + '-completed.zip')
    write_zip(archive, [(starter.name + '/' + p.relative_to(folder).as_posix(), p.read_bytes()) for p in student_files(folder, PRIVATE)])
    write(Path(destination) / (starter.name + '-completed-execution.json'), json.dumps(logs, ensure_ascii=False, indent=2) + '\n')
    return folder, archive


def generate(dest=None, apply=False, with_completed=False, base_graph=D.BASE_GRAPH):
    if dest is not None:
        parent = Path(dest).resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            raise SystemExit('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        folder = parent / NAME
        if folder.exists():
            raise SystemExit(f'{folder}가 이미 있습니다. 다른 --dest를 씁니다.')
        build(folder, base_graph)
        validate(folder)
        if with_completed:
            completed(folder, parent)
        print(folder)
        return 0
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
        source = build(Path(temp) / 'out' / NAME, base_graph)
        validate(source)
        archive = completed(source, Path(temp) / 'done')[1] if with_completed else None
        target = DEST / NAME
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)
        shutil.copyfile(source.parent / (NAME + '.zip'), DEST / (NAME + '.zip'))
        register([validate(target)])
        if archive:
            done = DEST.parent / '완성본' / archive.name
            done.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(archive, done)
    print(target)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('lab', choices=['cause'])
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', help='작업/ 아래 새 폴더 — 학생 랩 폴더 · ZIP(· 완성본)을 그 안에 만든다')
    where.add_argument('--apply', action='store_true', help='정본 자리(산출물/통합반/실습/05회차/랩)에 바꿔 끼우고 package-index에 등록한다')
    parser.add_argument('--completed', action='store_true', help='완성본도 만든다(무료 명령만 실제로 돌린다)')
    parser.add_argument('--base-graph', type=Path, default=D.BASE_GRAPH, help='지식 층을 얹을 바탕 그래프(nodes · rels JSON)')
    args = parser.parse_args(argv)
    return generate(args.dest, args.apply, args.completed, args.base_graph)


if __name__ == '__main__':
    sys.exit(main())
