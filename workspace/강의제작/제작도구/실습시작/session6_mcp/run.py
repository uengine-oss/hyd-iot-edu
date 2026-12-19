"""회사 시스템에 닿는 도구를 MCP 서버로 연결하는 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py load                             랩 DB를 켜고 data/model/graph.json을 올린다(처음 한 번, 랩 DB를 새로 만들었을 때도)
    python run.py tools                            LLM이 받는 도구 목록을 그대로 띄운다(도구마다 어디서 왔는지 — 에이전트 안 · 스킬 자리 · 연결한 MCP 서버)
    python run.py agent 1                          경보 1(data/alarms.csv)을 에이전트에게 맡긴다 — 여럿은 띄어 쓰고(agent 1 3), 모두는 agent all
    python run.py ask "<맡길 일>"                   맡길 일을 글로 준다(예: python run.py ask "1호기의 가장 최근 점검 두 번에서 남은 정비를 추려 줘")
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
ask로 맡긴 일이 점검 · 정비 일이면 결과 아래에 점검 일의 답안지(맡긴 글에 나온 설비의 줄)가 선다.
에이전트 루프 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py, 랩 DB에 쿼리를 보내는 통로는 app/utils/graph.py, 랩 DB 준비는 app/utils/db.py가 한다.
"""
import sys
# @UTF8_OUT@
import hashlib
import json
import re
from pathlib import Path

from app.utils import db, graph, lab_agent, mcp_client, skills

ROOT = Path(__file__).resolve().parent
GRAPH_FILE = 'data/model/graph.json'
INSPECTION_EXPECTED = 'app/features/inspection_expected.csv'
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


def expected_for(text, columns, rows):
    """맡긴 글에 나온 설비(「1호기」 · 「HYD-01」 꼴)의 답안지 줄 — 설비가 하나로 정해지지 않으면 답안지 전부를 두고 그렇다고 적는다.
    답안지는 점검 일의 것이라, 맡긴 글이 점검 · 정비 일이 아니면(예: 그래프에서 부품 찾기) 두지 않는다(None)."""
    if '점검' not in text and '정비' not in text:
        return None
    named = {f'HYD-{int(n):02d}' for n in re.findall(r'(\d+)\s*호기', text)} | set(re.findall(r'HYD-\d{2}', text))
    if len(named) == 1 and columns:
        asset = named.pop()
        return {'file': INSPECTION_EXPECTED, 'columns': columns, 'rows': [r for _, r in rows if r.get(columns[0]) == asset], 'scope': f'설비 {asset}'}
    return {'file': INSPECTION_EXPECTED, 'columns': columns or [], 'rows': [r for _, r in rows], 'scope': '모든 설비(맡긴 글에서 설비 하나를 찾지 못함)'}


def ask(args):
    """ask "<맡길 일>" — 맡길 일을 글 그대로 에이전트에게 준다. 점검 · 정비 일이면 결과 옆에 점검 일의 답안지를 둔다."""
    if len(args.targets) != 1 or not args.targets[0].strip():
        raise lab_agent.Stop('ask에는 맡길 일을 따옴표로 감싼 글 하나로 줍니다(예: python run.py ask "1호기의 가장 최근 점검 두 번에서 남은 정비를 추려 줘").')
    if args.asset or args.at:
        raise lab_agent.Stop('ask에는 --asset · --at을 쓰지 않습니다 — 맡길 일을 글로 씁니다.')
    text = args.targets[0].strip()
    agent = getattr(args, 'agent', None)
    off = sorted(set(getattr(args, 'without_server', []) or []))
    columns, rows = lab_agent.rows_of(INSPECTION_EXPECTED)
    short = text if len(text) <= 40 else text[:39] + '…'
    job = {'id': text, 'kind': 'ask', 'title': f'맡긴 일 「{short}」', 'source': '맡긴 글',
           'fields': {'task': text} | ({'without_server': off} if off else {}), 'message': text,
           'command': 'ask ' + json.dumps(text, ensure_ascii=False) + ''.join(f' --without-server {x}' for x in off),
           'run_name': 'ask-' + hashlib.sha256(text.encode('utf-8')).hexdigest()[:8] + (f'--{agent}' if agent else '')
                       + ''.join(f'--without-server-{lab_agent.safe(x)}' for x in off)
                       + ('--without-' + '-'.join(sorted(set(args.without))) if args.without else ''),
           'expected': expected_for(text, columns, rows)}
    return lab_agent.run_jobs([job], args)


if __name__ == '__main__':
    sys.exit(lab_agent.main(more={'load': ('랩 DB를 켜고 그래프를 올린다', load), 'ask': ('맡길 일을 글로 준다', ask, 'args')},
                            extensions=[skills, mcp_client], agents=AGENTS,
                            no_key='키가 없으면 실습 폴더와 따로 받는 완성본 ZIP(@COMPLETED_ZIP@)을 풀어, 그 폴더에서 같은 명령을 키 없이 돌려 결과를 봅니다.'))
