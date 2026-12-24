"""회사 시스템에 닿는 도구를 MCP 서버로 연결하는 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py load                             랩 DB를 켜고 data/model/graph.json을 올린다(처음 한 번, 랩 DB를 새로 만들었을 때도)
    python run.py tools                            LLM이 받는 도구 목록을 그대로 띄운다(도구마다 어디서 왔는지 — 에이전트 안 · 스킬 자리 · 연결한 MCP 서버)
    python run.py agent 1                          경보 1(data/alarms.csv)을 에이전트에게 맡긴다 — 여럿은 띄어 쓰고(agent 1 3), 모두는 agent all
    python run.py ask "<맡길 일>"                   맡길 일을 글로 준다(예: python run.py ask "1호기의 가장 최근 점검 두 번에서 남은 정비를 추려 줘")
    python run.py fleet "<맡길 일>" [설비 번호 …]    설비마다 같은 일을 한 번씩 맡기고 한 표로 모은다 — 맡길 일은 「1호기(HYD-01)의」 뒤에 이어질 말로 쓴다
                                                   (예: python run.py fleet "점검 기록에서 남은 정비를 추려 줘" --agent maintenance_team). 결과는 output/fleet.html
    python run.py fleet "<맡길 일>" 5                고른 설비만 다시 맡기고, 모아 둔 표에서 그 설비의 줄만 바꾼다
    python run.py ask "<맡길 일>" --with-table       fleet이 모은 표(output/fleet.json)를 번호를 달아 함께 주고, 회의에서 볼 한 장(output/meeting.html)을 쓴다
    python run.py server-tools <서버>               그 MCP 서버가 내놓는 도구 목록을 띄운다(에이전트를 연결하기 전에 읽어 본다)
    python run.py call <서버> <도구> [이름=값 …]     그 MCP 서버의 도구 하나를 직접 부른다(LLM은 부르지 않는다)
    --agent maintenance_team                       app/features의 에이전트 대신 정비팀 에이전트(app/features/maintenance_team/)로 돌린다
    --without-server <서버 이름>                    설정에 적힌 그 서버를 이번 실행에서만 띄우지 않는다
    --no-open                                      결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트: app/features/(지시 instructions.md · 설정 agent.json · 도구 tools.py)가 이 랩의 에이전트다. 정비팀 에이전트는 app/features/maintenance_team/
(지시 · 설정만 — 자기 도구는 없다). 두 에이전트 모두 같은 스킬 자리(app/features/skills/ — app/utils/skills.py 맨 위 설명)를 읽는다.
MCP 서버에 연결하는 설정은 에이전트 설정 파일(agent.json)의 "mcp_servers"다 — 꼴은 app/utils/mcp_client.py 맨 위 설명. 서버 파일을 짓는 틀은
app/utils/mcp_server.py(꼴은 그 맨 위 설명), 이 랩에서 짓는 서버 자리는 app/features/inspection_server.py다.
정비 시스템: 랩 폴더 옆 maintenance-system/ — 점검 기록(inspections/)과 정비팀이 운영하는 정비 요청 서버(request_server.py · requests.csv).
답안지: 경보는 app/features/expected.csv(첫 열이 경보 번호), 점검 일은 app/features/inspection_expected.csv(첫 열이 설비, 한 줄에 남은 정비 하나).
ask로 맡긴 일이 남은 정비를 추리는 일이면 결과 아래에 점검 일의 답안지(맡긴 글에 나온 설비의 줄)가 선다.
에이전트 루프 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py, 랩 DB에 쿼리를 보내는 통로는 app/utils/graph.py, 랩 DB 준비는 app/utils/db.py가 한다.
"""
import sys
# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
import hashlib
import json
import re
import webbrowser
from pathlib import Path

from app.utils import db, fleet, graph, lab_agent, mcp_client, skills

ROOT = Path(__file__).resolve().parent
GRAPH_FILE = 'data/model/graph.json'
INSPECTION_EXPECTED = 'app/features/inspection_expected.csv'
AGENTS = {'maintenance_team': ('app/features/maintenance_team', '정비팀 에이전트')}
lab_agent.MAX_TOKENS = 32_000        # 설비 한 대의 1년 치를 이어 읽으면 생각하는 몫만 14,000토큰 가까이 되어 기본 16,000에서 답이 잘린다. 상한이라 실제로 쓴 만큼만 든다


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


def expected_for(text, columns, rows):
    """맡긴 글에 나온 설비(「1호기」 · 「HYD-01」 꼴)의 답안지 줄 — 설비가 하나로 정해지지 않으면 답안지 전부를 두고 그렇다고 적는다.
    답안지는 남은 정비를 추리는 일의 것이라, 맡긴 글이 그 일이 아니면(그래프에서 부품 찾기 · 부품 하나의 이력 찾기) 두지 않는다(None)."""
    if not re.search('남은|남아|끝나지 않은|안 끝난', text):
        return None
    named = {f'HYD-{int(n):02d}' for n in re.findall(r'(\d+)\s*호기', text)} | set(re.findall(r'HYD-\d{2}', text))
    if len(named) == 1 and columns:
        asset = named.pop()
        return {'file': INSPECTION_EXPECTED, 'columns': columns, 'rows': [r for _, r in rows if r.get(columns[0]) == asset], 'scope': f'설비 {asset}'}
    return {'file': INSPECTION_EXPECTED, 'columns': columns or [], 'rows': [r for _, r in rows], 'scope': '모든 설비(맡긴 글에서 설비 하나를 찾지 못함)'}


def ask(args):
    """ask "<맡길 일>" — 맡길 일을 글 그대로 에이전트에게 준다. 남은 정비를 추리는 일이면 결과 옆에 그 답안지를 둔다."""
    if len(args.targets) != 1 or not args.targets[0].strip():
        raise lab_agent.Stop('ask에는 맡길 일을 따옴표로 감싼 글 하나로 줍니다(예: python run.py ask "1호기의 가장 최근 점검 두 번에서 남은 정비를 추려 줘").')
    if args.asset or args.at:
        raise lab_agent.Stop('ask에는 --asset · --at을 쓰지 않습니다 — 맡길 일을 글로 씁니다.')
    text = args.targets[0].strip()
    if args.with_table:                              # 표를 받아 하는 일(회의 자료 같은)은 점검 일의 답안지와 견줄 일이 아니다
        try:
            message = fleet.with_table(ROOT, text)
        except ValueError as exc:
            raise lab_agent.Stop(str(exc))
        job = job_of(text, args)
        job |= {'message': message, 'fields': job['fields'] | {'with_table': fleet.TABLE}, 'source': f'맡긴 글과 모은 표({fleet.TABLE})', 'command': job['command'] + ' --with-table', 'run_name': job['run_name'] + '--with-table'}
        return run_then_open([job], args, fleet.MEETING, lambda: fleet.write_meeting(ROOT, ROOT / 'output/trace' / f'{job["run_name"]}.json', lab_agent.say))
    columns, rows = lab_agent.rows_of(INSPECTION_EXPECTED)
    return lab_agent.run_jobs([job_of(text, args) | {'expected': expected_for(text, columns, rows)}], args)


def job_of(text, args):
    """글로 맡긴 일 하나 — 에이전트에게 줄 글과, 실행 기록 이름 · 결과 화면에 보일 말."""
    agent = getattr(args, 'agent', None)
    off = sorted(set(getattr(args, 'without_server', []) or []))
    short = text if len(text) <= 40 else text[:39] + '…'
    return {'id': text, 'kind': 'ask', 'title': f'맡긴 일 「{short}」', 'source': '맡긴 글',
           'fields': {'task': text} | ({'without_server': off} if off else {}), 'message': text,
           'command': 'ask ' + json.dumps(text, ensure_ascii=False) + ''.join(f' --without-server {x}' for x in off),
           'run_name': 'ask-' + hashlib.sha256(text.encode('utf-8')).hexdigest()[:8] + (f'--{agent}' if agent else '')
                       + ''.join(f'--without-server-{lab_agent.safe(x)}' for x in off)
                       + ('--without-' + '-'.join(sorted(set(args.without))) if args.without else '')}


def run_then_open(jobs, args, page, write):
    """일을 다 돌린 뒤 write()로 이 명령의 화면을 쓰고, 처음이면 그 화면을 연다(결과 화면 result.html은 쓰기만 하고 열지 않는다)."""
    first, no_open, args.no_open = not (ROOT / page).exists(), args.no_open, True
    code = lab_agent.run_jobs(jobs, args)
    if code:
        return code
    out = write()
    if out and first and not no_open:
        webbrowser.open(out.as_uri())
    return 0 if out else 1


def fleet_command(args):
    """fleet "<맡길 일>" [설비 번호 …] — 설비마다 같은 일을 차례로 맡기고, 결과를 한 표로 모은다."""
    if not args.targets or not args.targets[0].strip():
        raise lab_agent.Stop('fleet에는 맡길 일을 따옴표로 감싼 글로 줍니다(예: python run.py fleet "점검 기록에서 남은 정비를 추려 줘").')
    if args.asset or args.at or args.with_table:
        raise lab_agent.Stop('fleet에는 --asset · --at · --with-table을 쓰지 않습니다 — 몇 대만 돌리려면 맡길 일 뒤에 설비 번호를 적습니다(예: fleet "…" 5).')
    work, picked, assets = args.targets[0].strip(), args.targets[1:], fleet.assets_of(ROOT)
    if not assets:
        raise lab_agent.Stop(f'점검 기록이 없습니다 — 실습 폴더 옆 {fleet.RECORDS}/를 봅니다.')
    if picked:
        named = {f'HYD-{int(p):02d}' if p.isdigit() else p for p in picked}
        if named - set(assets):
            raise lab_agent.Stop(f'점검 기록에 없는 설비입니다({", ".join(sorted(named - set(assets)))}). 있는 설비: {" · ".join(assets)}')
        assets = [a for a in assets if a in named]
    jobs = [job_of(f'{int(a.split("-")[1])}호기({a})의 {work}', args) for a in assets]
    for job in jobs:
        job['fields'] |= {'fleet': work}
    name = AGENTS[args.agent][1] if getattr(args, 'agent', None) else '우리 에이전트'
    runs = [(a, ROOT / 'output/trace' / f'{j["run_name"]}.json') for a, j in zip(assets, jobs)]
    code = run_then_open(jobs, args, fleet.PAGE, lambda: fleet.gather(ROOT, work, name, runs, lab_agent.say))
    if code:                                         # 도중에 멈추면 앞에서 돌린 설비도 모으지 않는다 — 여섯 대가 다 있는 표로 잘못 읽히지 않게
        lab_agent.say('설비를 다 돌리지 못해 표로 모으지 않았습니다 — 위에 적힌 까닭을 고친 뒤 같은 명령을 다시 실행합니다.')
    return code


if __name__ == '__main__':
    sys.exit(lab_agent.main(more={'load': ('랩 DB를 켜고 그래프를 올린다', load), 'ask': ('맡길 일을 글로 준다', ask, 'args'),
                                  'fleet': ('설비마다 같은 일을 맡기고 한 표로 모은다', fleet_command, 'args')},
                            extensions=[skills, mcp_client, fleet], agents=AGENTS,
                            no_key='키가 없으면 클래스룸의 완성본을 다른 자리에 풀고, 그 폴더에서 python run.py load부터 실행해 결과를 봅니다.'))
