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
    python run.py try                      app/features/에 만든 코드(묶기 · 순서 · 검사)만 지금 밤의 자료로 한 번 돌려 나온 값을 본다. LLM도 랩 DB도 부르지 않고, 결과 파일과 화면은 만들지 않는다
    python run.py tools                    조사 에이전트가 받는 도구 목록을 그대로 본다(--agent로 다른 에이전트)
    --night <밤>                           다른 밤으로 돌린다(data/nights/의 폴더 이름). 적지 않으면 지금 보는 밤이고, 받아 둔 밤이 여럿이면 어느 밤인지 첫 줄에 알린다
    --no-open                              결과 화면을 브라우저로 열지 않는다
"""
import sys
# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
import json
import os
import re
from pathlib import Path

from app.utils import db, detect, graph, grouping, lab_agent, measure, meeting, morning, nights, registering, review, team

ROOT = Path(__file__).resolve().parent
GRAPH_FILE = 'data/model/graph.json'
lab_agent.MAX_TOKENS = 32_000      # 답 여러 장을 읽고 따져 보는 종합 에이전트는 생각이 길어, 기본 한도(16,000)로는 모자랄 수 있다
lab_agent.TIMEOUT_S = 300          # 그만큼 긴 답을 다 받을 시간 — 기본값(180초)이면 답이 거의 다 왔을 때 끊길 수 있다
lab_agent.MAX_RESULT = 40_000      # 밤새 잰 값은 한 설비에 만 줄이 넘는다 — 통째로 돌려주는 도구를 만들면 한 번 돌리는 값이 스무 배가 된다
# 답 기록은 보낸 글마다 하나라, 같은 글을 또 보내면 뒤에 받은 답이 앞의 답을 덮는다. 그런 명령은 답 기록을 따로 둔다 — 재는 동안(measure)은 차례마다, 사건을 골라 맡길 때(investigate 3)와 고치지 않고 확인만 할 때(review --no-fix)
picked = sys.argv[1:2] == ['investigate'] and any(x.isdigit() for x in sys.argv[2:])
apart = os.environ.get('LAB_SLOT') or os.environ.get('LAB_ANSWERS') or ('picked' if picked else 'checked' if '--no-fix' in sys.argv else '')
if apart:
    os.environ['LAB_ANSWERS'] = apart      # 이 명령이 켜는 에이전트 프로세스도 같은 자리에서 찾는다
    lab_agent.RESPONSES += f'/{apart}'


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
    for folder in (lab_agent.RESPONSES, 'output/trace'):              # 에이전트를 돌리는 동안 생기는 폴더 — 미리 두지 않으면 output을 펴 보는 사이에 줄이 밀려 다른 폴더가 열린다
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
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
    assets = [f'HYD-{int(m[1]):02d}' if (m := re.fullmatch(r'(\d+)(?:호기)?', t)) else t for t in args.targets]
    if not assets:
        raise lab_agent.Stop('어느 설비를 볼지 번호로 적습니다(예: python run.py chart 16).')
    team.open_page('그림', night_chart.chart(assets, args.tags), args, always=True)
    return 0


def show(args):
    """브라우저를 닫았거나 다른 날 이어서 할 때, 이 밤에 만든 화면 가운데 가장 뒤 단계의 것을 다시 연다."""
    from app.ui import night_page
    page = night_page.last_page()
    if page is None:
        raise lab_agent.Stop('이 밤에 만든 화면이 아직 없습니다.')
    team.open_page('화면', page, args, always=True)
    return 0


def try_code():
    """만든 코드를 하나씩 돌려 나온 값을 보인다 — 학생이 명령을 치기 전에, 코드를 고친 쪽이 멈추는 데가 없는지 본다."""
    stopped = False
    for part in (grouping, team, meeting, review, registering):
        try:
            name, lines = part.tried() or ('', [])
        except lab_agent.Stop as stop:
            name, lines, stopped = '멈췄습니다', [stop.message], True
        except nights.NightError as e:
            name, lines = '아직 넣어 볼 자료가 없습니다', [str(e)]
        for line in [name] * bool(lines) + [f'  {x}' for x in lines]:
            lab_agent.say(line)
    later = [f'{part.CODE}(꼴은 app/utils/{Path(part.__file__).name} 맨 위 설명)' for part in (grouping, meeting, review) if not (ROOT / part.CODE).is_file()]
    if later:
        lab_agent.say(f'아직 없는 코드 — {" · ".join(later)}. 뒤 명령이 이 자리의 이 이름으로 찾습니다.')
    return int(stopped)


def add_arguments(parser):
    parser.add_argument('--tags', nargs='+', help='chart: 볼 센서 이름(적지 않으면 그 설비의 센서 모두)')


def guarded(fn, reads_graph=False, one_night=True):
    """앞 단계의 결과나 그 밤의 자료가 없으면 까닭 한 줄로 멈춘다. 밤 하나를 보는 명령(one_night)이면, 받아 둔 밤이 여럿인데 고르지 않았을 때 어느 밤을 보는지 먼저 알린다.
    reads_graph — 에이전트의 도구가 지식 그래프를 읽는 명령은 LLM을 켜기 전에 랩 DB에 한 번 물어본다. 닿지 못한 채 돌면 에이전트가 근거 없이 답하고도 「답함」으로 끝난다."""
    def run(*args):
        try:
            if one_night and 'LAB_NIGHT' not in os.environ and (more := nights.others()):
                lab_agent.say(f'{nights.name()} 밤을 봅니다 — 다른 밤을 보려면 뒤에 --night {more[0]} 처럼 붙입니다.')
            if reads_graph and not graph.run('MATCH (n) RETURN count(n)', read_only=True)['rows'][0][0]:
                raise lab_agent.Stop('랩 DB에 지식 그래프가 없습니다 — 터미널에서 python run.py load 로 올린 뒤 같은 명령을 다시 실행합니다.')
            return fn(*args)
        except (nights.NightError, detect.RuleError, graph.LabDbOff) as e:
            raise lab_agent.Stop(str(e)) from None
    return run


if __name__ == '__main__':
    argv = sys.argv[1:]
    if '--night' in argv:
        at = argv.index('--night')
        os.environ['LAB_NIGHT'] = argv[at + 1] if at + 1 < len(argv) else ''
        del argv[at:at + 2]
    if argv[:1] == ['tools'] and '--agent' not in argv:
        argv += ['--agent', 'investigator']
    sys.exit(lab_agent.main(argv, alarms=False, no_key='키가 없으면 클래스룸의 완성본을 다른 자리에 풀고, 그 폴더에서 python run.py load부터 실행해 결과를 봅니다.',
                            extensions=[registering.GATE, meeting, review, morning, measure, sys.modules[__name__]],
                            agents={'alarm_agent': ('app/features/alarm_agent', '앞 회차까지의 에이전트'), 'grouper': ('app/features/grouper', '묶음 확인 에이전트'),
                                    'investigator': ('app/features/investigator', '조사 에이전트'), 'lead': ('app/features/lead', '종합 에이전트'), 'reviewer': ('app/features/reviewer', '검토자 에이전트')},
                            more={'load': ('랩 DB를 켜고 지식 그래프를 올린다', load), 'try': ('만든 코드만 한 번 돌려 본다', guarded(try_code)), 'detect': ('감지 프로그램으로 경보 목록을 낸다', guarded(detect_command)),
                                  'chart': ('밤새 잰 값을 그림으로 본다', guarded(chart), 'args'), 'show': ('만든 화면을 다시 연다', guarded(show), 'args'), 'registered': ('등록된 정비 요청을 본다', guarded(registering.registered, one_night=False), 'args'), 'each': ('경보를 한 건씩 맡긴다', guarded(team.each, True), 'args'),
                                  'group': ('경보를 사건으로 묶는다', guarded(grouping.group, True), 'args'), 'order': ('정비 순서를 계산한다', guarded(meeting.order), 'args'),
                                  'report': ('회의에 낼 보고서를 쓴다', guarded(meeting.report, True), 'args'), 'review': ('보고서를 확인한다', guarded(review.review, True), 'args'), 'request': ('보고서의 정비마다 정비 요청을 올린다', guarded(registering.request), 'args'),
                                  'morning': ('어젯밤을 처음부터 끝까지 돌린다', guarded(morning.morning, True, one_night=False), 'args'), 'measure': ('검토를 붙이기 전과 뒤를 잰다', guarded(measure.measure, True, one_night=False), 'args'), 'measure-one': ('보고서 한 장 재기(measure가 켠다)', guarded(measure.once), 'args'), 'look': ('보고서의 줄 하나 검토(review가 켠다)', guarded(review.look), 'args'), 'rewrite': ('짚인 줄 하나 고쳐 쓰기(review가 켠다)', guarded(review.rewrite), 'args'), 'again': ('다시 묻기(report가 켠다)', guarded(meeting.again), 'args'),
                                  'alone': ('사건 모두를 한 에이전트에게 맡긴다', guarded(team.alone, True), 'args'),
                                  'investigate': ('사건마다 하나씩 동시에 맡긴다', guarded(team.investigate, True), 'args'),
                                  'one': ('사건 하나(investigate가 켠다)', guarded(team.one), 'args')}))
