"""일하는 방법을 스킬로 꺼내 쓰는 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py load                             랩 DB를 켜고 data/model/graph.json을 올린다(처음 한 번, 랩 DB를 새로 만들었을 때도)
    python run.py tools                            LLM이 받는 도구 목록을 그대로 띄운다(app/features/tools.py의 함수 + 스킬 펼치기 도구)
    python run.py agent 1                          경보 1(data/alarms.csv)을 에이전트에게 맡긴다 — 여럿은 띄어 쓰고(agent 1 3), 모두는 agent all
    python run.py agent 1 --without <도구 이름>     그 도구를 목록에서 뺀 채 돌린다
    python run.py agent --asset <설비> --at <시각>  기록에 없는 때를 경보로 삼아 돌린다(시각 예: 2026-11-03T02:14:00+09:00)
    python run.py inspect <설비>                    그 설비의 점검 기록(data/inspections/) 가운데 가장 최근 두 건을 에이전트에게 맡긴다(예: inspect HYD-01)
    --agent maintenance_team                       app/features의 에이전트 대신 정비팀 에이전트(app/features/maintenance_team/)로 돌린다
    --no-open                                      결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트: app/features/(지시 instructions.md · 설정 agent.json · 도구 tools.py)가 이 랩의 에이전트다. 정비팀 에이전트는 app/features/maintenance_team/
(지시 · 설정만 — 자기 도구는 없다)이고, 두 에이전트 모두 같은 스킬 자리를 읽는다.
스킬 자리: app/features/skills/<스킬 이름>/ — SKILL.md(맨 위에 name · description, 그 아래 본문)와 그 일의 결과의 형식(result_fields.json) ·
결과를 그 형식에 담는 코드(result.py)를 둔다. 꼴과 에이전트가 스킬을 쓰는 차례는 app/utils/skills.py 맨 위 설명.
답안지: 경보는 app/features/expected.csv(첫 열이 경보 번호), 점검 일은 app/features/inspection_expected.csv(첫 열이 설비, 한 줄에 남은 정비 하나).
inspect로 맡긴 일의 결과 옆에는 그 설비의 줄이 나란히 선다.
에이전트 루프 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py, 랩 DB에 쿼리를 보내는 통로는 app/utils/graph.py, 랩 DB 준비는 app/utils/db.py가 한다.
"""
import sys
# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
import json
from pathlib import Path

from app.utils import db, graph, lab_agent, skills

ROOT = Path(__file__).resolve().parent
GRAPH_FILE = 'data/model/graph.json'
INSPECTIONS = 'data/inspections'
INSPECTION_EXPECTED = 'app/features/inspection_expected.csv'
RECEIVE_DAY = '2026-11-24(화)'      # 이 랩의 장면 날 — 아침 담당이 남은 정비 목록을 받는 날(맡기는 글에 싣는다)
AGENTS = {'maintenance_team': ('app/features/maintenance_team', '정비팀 에이전트')}


def load():
    """랩 DB를 켜고(없으면 이 폴더 전용으로 새로 만든다) 그래프 파일을 그대로 올린 뒤, 올라간 수를 파일의 수와 견준다."""
    try:
        db.prepare()
        data = json.loads((ROOT / GRAPH_FILE).read_text(encoding='utf-8'))
        nodes, rels = graph.replace_all(data)
    except (db.DockerOff, graph.LabDbOff, graph.GraphError, RuntimeError, OSError, ValueError, KeyError) as exc:
        print(f'랩 DB에 그래프를 올리지 못했습니다 — {exc}')
        return 1
    if (nodes, rels) != (len(data['nodes']), len(data['rels'])):
        print(f'{GRAPH_FILE}에는 노드 {len(data["nodes"])}개 · 관계 {len(data["rels"])}개가 있는데 랩 DB에는 노드 {nodes}개 · 관계 {rels}개가 올라갔습니다 — '
              '관계의 끝(id)이 노드에 없는지 봅니다.')
        return 1
    print(f'그래프를 랩 DB에 올렸습니다 — {GRAPH_FILE}의 노드 {nodes}개 · 관계 {rels}개')
    return 0


def numbered(path):
    """기록 한 건 → 맡기는 글에 넣을 꼴: 파일 자리 한 줄과, 줄마다 줄 번호를 붙인 원문(기록의 몇 번째 줄인지 가리킬 수 있게)."""
    lines = path.read_text(encoding='utf-8').rstrip('\n').split('\n')
    return f'[{path.relative_to(ROOT).as_posix()}]\n' + '\n'.join(f'{no}: {line}' for no, line in enumerate(lines, 1))


def answer_rows(asset):
    """점검 일의 답안지에서 그 설비의 줄(첫 열이 설비)."""
    columns, rows = lab_agent.rows_of(INSPECTION_EXPECTED)
    mine = [row for _, row in rows if columns and row.get(columns[0]) == asset]
    return {'file': INSPECTION_EXPECTED, 'columns': columns or [], 'rows': mine, 'scope': f'설비 {asset}'}


def inspect(args):
    """inspect <설비> — 그 설비의 점검 기록 가운데 가장 최근 두 건(파일 이름의 날짜 차례)을 줄 번호와 함께 에이전트에게 맡긴다."""
    if len(args.targets) != 1:
        raise lab_agent.Stop('inspect에는 설비 하나를 줍니다(예: python run.py inspect HYD-01).')
    if args.asset or args.at:
        raise lab_agent.Stop('inspect에는 --asset · --at을 쓰지 않습니다 — 설비는 inspect 바로 뒤에 씁니다.')
    asset = args.targets[0]
    folder = ROOT / INSPECTIONS
    every = sorted(folder.glob('*_*.md')) if folder.is_dir() else []
    mine = sorted((p for p in every if p.stem.rsplit('_', 1)[0] == asset), key=lambda p: p.stem.rsplit('_', 1)[1])
    if len(mine) < 2:
        have = sorted({p.stem.rsplit('_', 1)[0] for p in every})
        raise lab_agent.Stop(f'{INSPECTIONS}/에 {asset}의 점검 기록이 두 건 없습니다(찾은 기록 {len(mine)}건). 기록이 있는 설비: {", ".join(have) or "없음"}.')
    two = mine[-2:]
    agent = getattr(args, 'agent', None)
    job = {'id': asset, 'kind': 'inspect', 'title': f'점검 기록 {asset}', 'source': INSPECTIONS, 'fields': {'asset': asset},
           'message': f'점검 기록 두 건입니다(설비 {asset}). 아침 담당이 이 목록을 받는 날: {RECEIVE_DAY}.\n\n' + '\n\n'.join(numbered(p) for p in two),
           'command': f'inspect {asset}',
           'run_name': f'inspect-{lab_agent.safe(asset)}' + (f'--{agent}' if agent else '') + ('--without-' + '-'.join(sorted(set(args.without))) if args.without else ''),
           'expected': answer_rows(asset)}
    return lab_agent.run_jobs([job], args)


if __name__ == '__main__':
    sys.exit(lab_agent.main(more={'load': ('랩 DB를 켜고 그래프를 올린다', load),
                                  'inspect': ('그 설비의 가장 최근 점검 기록 두 건을 에이전트에게 맡긴다', inspect, 'args')},
                            extensions=[skills], agents=AGENTS,
                            no_key='키가 없으면 클래스룸의 완성본을 다른 자리에 풀고, 그 폴더에서 python run.py load부터 실행해 결과를 봅니다.'))
