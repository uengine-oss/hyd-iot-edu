"""원인 후보를 좁히는 에이전트 만들기 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py load                             랩 DB를 켜고 data/model/graph.json을 올린다(처음 한 번, 랩 DB를 새로 만들었을 때도)
    python run.py add-unit                         추가 단계에서 쓴다 — 맨 위 extra/new_unit/의 새 설비 자료를 경보 · 계측값 기록 · 그래프 파일 뒤에 더하고
                                                   랩 DB에 다시 올린다(이미 더했으면 파일은 그대로 둔다)
    python run.py tools                            LLM이 받는 도구 목록을 그대로 띄운다(app/features/tools.py의 함수에서 만든다)
    python run.py agent 1                          경보 1(data/alarms.csv)을 에이전트에게 맡긴다 — 여럿은 띄어 쓰고(agent 1 3), 모두는 agent all
    python run.py agent 1 --without <도구 이름>     그 도구를 목록에서 뺀 채 돌린다
    python run.py agent --asset <설비> --at <시각>  기록에 없는 때를 경보로 삼아 돌린다(시각 예: 2026-11-03T02:14:00+09:00)
    --no-open                                      결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트 루프 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py, 랩 DB에 쿼리를 보내는 통로는 app/utils/graph.py, 랩 DB 준비는 app/utils/db.py, 새 설비 자료 더하기는 app/utils/new_unit.py가 한다.
"""
import sys
# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
import json
from pathlib import Path

from app.utils import db, graph, lab_agent, new_unit

ROOT = Path(__file__).resolve().parent
GRAPH_FILE = 'data/model/graph.json'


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


def add_unit():
    """추가 단계의 새 설비 자료(이 폴더 맨 위 extra/new_unit/)를 경보 · 계측값 기록 · 그래프 파일 뒤에 더하고(이미 더했으면 그대로 둔다) 그래프를 랩 DB에 다시 올린다."""
    try:
        said = new_unit.merge(ROOT)
    except (new_unit.Stop, OSError, ValueError, KeyError) as exc:
        print(f'새 설비 자료를 더하지 못했습니다 — {exc}')
        return 1
    print(f'새 설비 자료를 더했습니다 — {said}' if said else '새 설비 자료는 이미 더해 두었습니다 — 파일은 그대로 두고 그래프를 랩 DB에 다시 올립니다.')
    return load()


if __name__ == '__main__':
    sys.exit(lab_agent.main(more={'load': ('랩 DB를 켜고 그래프를 올린다', load), 'add-unit': ('새 설비 자료를 더하고 그래프를 다시 올린다', add_unit)},
                            no_key='키가 없으면 실습 폴더와 따로 받는 완성본 ZIP(cause-agent-lab-completed.zip)을 풀어, 그 폴더에서 같은 명령을 키 없이 돌려 결과를 봅니다.'))
