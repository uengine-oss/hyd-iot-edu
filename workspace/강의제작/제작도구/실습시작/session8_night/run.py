"""하룻밤에 쏟아진 경보를 에이전트 여럿과 함께 처리하기 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py load                     랩 DB를 켜고 지식 그래프를 올린다(처음 한 번)
    python run.py detect                   감지 프로그램을 돌려 그 밤의 경보 목록을 낸다(LLM은 부르지 않는다)
    python run.py chart <설비 번호 …>        그 설비가 밤새 잰 값을 그림으로 본다(예: chart 16, 센서를 고르면 chart 9 13 --tags CE TS4)
    python run.py each                     경보를 한 건씩 앞 회차까지의 에이전트에게 맡긴다
    python run.py group                    경보를 사건으로 묶고 답안지와 맞댄다(묶는 코드 app/features/group.py, 답안지 app/features/incident_expected.csv — 꼴은 app/utils/grouping.py 맨 위)
    python run.py alone                    사건 모두를 조사 에이전트 하나에게 한꺼번에 맡긴다
    python run.py investigate [사건 번호 …]  사건마다 조사 에이전트를 하나씩 켜 동시에 맡긴다
    python run.py order                    정비 순서를 계산해 오늘 할 것과 미룰 것으로 나눈다(LLM은 부르지 않는다, app/features/order.py)
    python run.py report                   종합 에이전트가 답을 다 읽고 회의에 낼 보고서를 쓴다
    python run.py review [--no-fix]        보고서를 검사 코드와 검토자 에이전트로 확인하고, 짚인 곳을 고쳐 쓰게 한다
    python run.py measure [--times 3]      답을 아는 밤마다 보고서를 여러 번 쓰게 해, 검토를 붙이기 전과 붙인 뒤를 나란히 잰다(app/utils/measure.py)
    python run.py request [사건 번호 …]      보고서의 정비마다 정비 요청을 올린다(번호를 주면 그 사건만). 사람에게 물을 것은 승인 대기에 멈춘다(app/features/lead/agent.json)
    python run.py pending                  승인을 기다리는 정비 요청을 본다. 정하는 명령: approve <번호> · edit <번호> 칸=값 · reject <번호> --reason "까닭"(모두 --by 내 이름)
    python run.py registered               정비팀에 등록된 정비 요청을 본다
    python run.py show                     앞에서 만든 화면을 브라우저로 다시 연다(맨 위 줄에서 다른 단계의 화면으로 건너간다)
    python run.py morning                  어젯밤 값을 받아 detect부터 request까지 차례로 돌린다
    --night <밤>                           다른 밤으로 돌린다(data/nights/의 폴더 이름)
    --no-open                              결과 화면을 브라우저로 열지 않는다
"""
import sys
# @UTF8_OUT@
import json
import os
from pathlib import Path

from app.utils import db, detect, graph, grouping, lab_agent, measure, meeting, morning, nights, registering, review, team

ROOT = Path(__file__).resolve().parent
GRAPH_FILE = 'data/model/graph.json'
lab_agent.MAX_TOKENS = 32_000      # 답 다섯 장을 읽고 따져 보는 종합 에이전트는 생각이 길어, 기본 한도(16,000)에서 답이 잘린 적이 있다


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
    print(f'{nights.name()} 밤 — 값 {detect.count_values(night):,}줄을 감지 기준 표와 비교합니다.')
    alarms = detect.detect(night)
    detect.write_alarms(alarms, nights.out('alarms.csv'))
    for a in alarms:
        print(f'  {a["alarm_id"]:>2}  {a["time"][11:16]}  {a["asset"]}  {a["line"]}  {a["message"].split(" — ")[0]}')
    print(f'경보 {len(alarms)}건 → {nights.out("alarms.csv").relative_to(ROOT).as_posix()}')
    return 0


def chart(args):
    from app.ui import night_chart
    assets = [f'HYD-{int(t):02d}' if t.isdigit() else t for t in args.targets]
    if not assets:
        raise lab_agent.Stop('어느 설비를 볼지 번호로 적습니다(예: python run.py chart 16).')
    team.open_page('그림', True, night_chart.chart(assets, args.tags), args)
    return 0


def show(args):
    """브라우저를 닫았거나 다른 날 이어서 할 때, 이 밤에 만든 화면 가운데 가장 뒤 단계의 것을 다시 연다."""
    from app.ui import night_page
    page = night_page.last_page()
    if page is None:
        raise lab_agent.Stop('이 밤에 만든 화면이 아직 없습니다.')
    team.open_page('화면', True, page, args)
    return 0


def add_arguments(parser):
    parser.add_argument('--tags', nargs='+', help='chart: 볼 센서 이름(적지 않으면 그 설비의 센서 모두)')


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
    sys.exit(lab_agent.main(argv, alarms=False, no_key='키가 없으면 클래스룸의 완성본을 다른 자리에 풀고, 그 폴더에서 python run.py load부터 실행해 결과를 봅니다.',
                            extensions=[registering.GATE, meeting, review, morning, measure, sys.modules[__name__]],
                            agents={'alarm_agent': ('app/features/alarm_agent', '앞 회차까지의 에이전트'), 'grouper': ('app/features/grouper', '묶음 확인 에이전트'),
                                    'investigator': ('app/features/investigator', '조사 에이전트'), 'lead': ('app/features/lead', '종합 에이전트'), 'reviewer': ('app/features/reviewer', '검토자 에이전트')},
                            more={'load': ('랩 DB를 켜고 지식 그래프를 올린다', load), 'detect': ('감지 프로그램으로 경보 목록을 낸다', guarded(detect_command)),
                                  'chart': ('밤새 잰 값을 그림으로 본다', guarded(chart), 'args'), 'show': ('만든 화면을 다시 연다', guarded(show), 'args'), 'registered': ('등록된 정비 요청을 본다', guarded(registering.registered), 'args'), 'each': ('경보를 한 건씩 맡긴다', guarded(team.each), 'args'),
                                  'group': ('경보를 사건으로 묶는다', guarded(grouping.group), 'args'), 'order': ('정비 순서를 계산한다', guarded(meeting.order), 'args'),
                                  'report': ('회의에 낼 보고서를 쓴다', guarded(meeting.report), 'args'), 'review': ('보고서를 확인한다', guarded(review.review), 'args'), 'request': ('보고서의 정비마다 정비 요청을 올린다', guarded(registering.request), 'args'),
                                  'morning': ('어젯밤을 처음부터 끝까지 돌린다', guarded(morning.morning), 'args'), 'measure': ('검토를 붙이기 전과 뒤를 잰다', guarded(measure.measure), 'args'), 'measure-one': ('보고서 한 장 재기(measure가 켠다)', guarded(measure.once), 'args'), 'look': ('보고서의 줄 하나 검토(review가 켠다)', guarded(review.look), 'args'), 'rewrite': ('짚인 줄 하나 고쳐 쓰기(review가 켠다)', guarded(review.rewrite), 'args'), 'again': ('다시 묻기(report가 켠다)', guarded(meeting.again), 'args'),
                                  'alone': ('사건 모두를 한 에이전트에게 맡긴다', guarded(team.alone), 'args'),
                                  'investigate': ('사건마다 하나씩 동시에 맡긴다', guarded(team.investigate), 'args'),
                                  'one': ('사건 하나(investigate가 켠다)', guarded(team.one), 'args')}))
