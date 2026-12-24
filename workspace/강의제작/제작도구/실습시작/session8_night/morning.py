"""아침에 한 번 치는 명령 — 제공 파일, 고치지 않는다. 지금까지 하나씩 치던 명령을 차례대로 돌린다.

    python run.py morning

1. 어젯밤 값이 아직 없으면 랩 폴더 옆 plant-data/(설비의 값이 모이는 곳)에서 받아 온다. 그날 정비팀 시간과 생산 오더도 함께 받아 data/business/의 표에 이어 적는다. 그 뒤로는 모든 명령이 어젯밤을 본다(다른 밤은 --night).
2. detect → group → investigate → order → report → review → request 를 차례로 돌린다. 하나라도 멈추면 거기서 멈추고 까닭을 알린다.
다시 치면 처음부터 다시 돈다. 다만 울린 경보도 맡기는 글도 그대로인 사건은 앞에서 조사한 답을 그대로 쓰고, 이미 올린 정비 요청은 다시 올리지 않는다.
단계마다 나온 글은 output/nights/<밤>/log-morning-<명령>.txt에 남는다.
"""
import json
import os
import subprocess
import sys
import time

from app.utils import lab_agent as A
from app.utils import nights, registering, team

STEPS = (('detect', '값에서 경보를 찾습니다'), ('group', '경보를 사건으로 묶습니다'), ('investigate', '사건마다 조사 에이전트를 켭니다'), ('order', '정비 순서를 계산합니다'),
         ('report', '종합 에이전트가 보고서를 씁니다'), ('review', '보고서를 확인합니다'), ('request', '정비 요청을 올립니다'))


def add_arguments(parser):
    parser.add_argument('--changed', action='store_true', help='investigate: 경보도 맡기는 글도 그대로인 사건은 앞에서 조사한 답을 쓰고 달라진 사건만 맡긴다')


def morning(args):
    night = nights.latest()
    A.say(f'{night} 밤을 봅니다. 이제부터 다른 명령도 이 밤을 봅니다.')
    os.environ['LAB_NIGHT'] = night
    servers = registering.opened()
    if servers:
        registering.reach(servers)                                    # 다 돌린 뒤에 서버가 꺼진 것을 알면 늦다
    begin = time.perf_counter()
    for k, (command, title) in enumerate(STEPS, 1):
        if command == 'request' and not servers:
            A.say(f'[{k}/{len(STEPS)}] 정비 요청 등록이 막혀 있어 올리지 않습니다.')
            continue
        A.say(f'[{k}/{len(STEPS)}] {title}')
        at, log = time.perf_counter(), nights.out(f'log-morning-{command}.txt')
        with open(log, 'w', encoding='utf-8', newline='\n') as f:
            code = subprocess.run([sys.executable, '-X', 'utf8', 'run.py', command, *(['--changed'] if command == 'investigate' else []), *([] if command == 'detect' else ['--no-open'])], cwd=A.ROOT, stdout=f,
                                  stderr=subprocess.STDOUT, env=os.environ | {'LAB_NIGHT': night}).returncode
        said = [x for x in log.read_text(encoding='utf-8').splitlines() if x.strip()]
        ends = [n for n, x in enumerate(said) if x.startswith('실행 기록:')]
        shown = said[ends[-1] + 1:] if ends and not code else said
        for line in shown if command == 'detect' else shown[-14:]:        # 경보는 몇 건이든 다 보인다 — 앞의 것이 말없이 빠지지 않게
            A.say('      ' + line.strip())
        if code and command == 'investigate' and any(a['status'] == '답함' for a in json.loads(nights.out('answers.json').read_text(encoding='utf-8'))['answers']):
            A.say('      끝내지 못한 사건은 보고서에 그대로 남기고 이어 갑니다.')
        elif code:
            raise A.Stop(f'여기서 멈췄습니다 — 고친 뒤 python run.py morning 을 다시 칩니다. 나온 글 전체: {log.relative_to(A.ROOT).as_posix()}')
        A.say(f'      {round(time.perf_counter() - at)}초')
    A.say(f'모두 {round(time.perf_counter() - begin)}초 걸렸습니다.')
    if servers:
        A.say('승인을 기다리는 정비 요청은 python run.py pending 으로 봅니다.')
    team.open_page('보고서', nights.out('report.html'), args)
    return 0
