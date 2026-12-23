"""하룻밤에 쏟아진 경보를 에이전트 여럿과 함께 처리하기 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py load                     랩 DB를 켜고 지식 그래프를 올린다(처음 한 번)
    python run.py detect                   감지 프로그램을 돌려 그 밤의 경보 목록을 낸다(LLM은 부르지 않는다)
    python run.py alone                    사건 모두를 조사 에이전트 하나에게 한꺼번에 맡긴다
    python run.py investigate [사건 번호 …]  사건마다 조사 에이전트를 하나씩 켜 동시에 맡긴다
    --night <밤>                           다른 밤으로 돌린다(data/nights/의 폴더 이름)
    --no-open                              결과 화면을 브라우저로 열지 않는다
"""
import sys
# @UTF8_OUT@
import json
import os
from pathlib import Path

from app.utils import db, detect, graph, lab_agent, nights, team

ROOT = Path(__file__).resolve().parent
GRAPH_FILE = 'data/model/graph.json'


def load():
    try:
        db.prepare()
        data = json.loads((ROOT / GRAPH_FILE).read_text(encoding='utf-8'))
        nodes, rels = graph.replace_all(data)
    except (db.DockerOff, graph.LabDbOff, graph.GraphError, RuntimeError, OSError, ValueError, KeyError) as exc:
        print(f'랩 DB에 그래프를 올리지 못했습니다 — {exc}')
        return 1
    print(f'그래프를 랩 DB에 올렸습니다 — 노드 {nodes}개 · 관계 {rels}개')
    return 0 if (nodes, rels) == (len(data['nodes']), len(data['rels'])) else 1


def detect_command():
    night = nights.folder()
    print(f'{nights.name()} 밤 — 값 {detect.count_values(night):,}줄을 감지 기준 표와 견줍니다.')
    alarms = detect.detect(night)
    detect.write_alarms(alarms, nights.out('alarms.csv'))
    for a in alarms:
        print(f'  {a["alarm_id"]:>2}  {a["time"][11:16]}  {a["asset"]}  {a["line"]}  {a["message"].split(" — ")[0]}')
    print(f'경보 {len(alarms)}건 → {nights.out("alarms.csv").relative_to(ROOT).as_posix()}')
    return 0


def guarded(fn):
    """앞 단계의 결과나 그 밤의 자료가 없으면 까닭 한 줄로 멈춘다."""
    def run(*args):
        try:
            return fn(*args)
        except (nights.NightError, detect.RuleError) as e:
            raise lab_agent.Stop(str(e)) from None
    return run


if __name__ == '__main__':
    argv = sys.argv[1:]
    if '--night' in argv:
        at = argv.index('--night')
        os.environ['LAB_NIGHT'] = argv[at + 1] if at + 1 < len(argv) else ''
        del argv[at:at + 2]
    sys.exit(lab_agent.main(argv, alarms=False, agents={'investigator': ('app/features/investigator', '조사 에이전트')},
                            more={'load': ('랩 DB를 켜고 지식 그래프를 올린다', load), 'detect': ('감지 프로그램으로 경보 목록을 낸다', guarded(detect_command)),
                                  'alone': ('사건 모두를 한 에이전트에게 맡긴다', guarded(team.alone), 'args'),
                                  'investigate': ('사건마다 하나씩 동시에 맡긴다', guarded(team.investigate), 'args'),
                                  'one': ('사건 하나(investigate가 켠다)', guarded(team.one), 'args')}))
