"""작성자 · 검토자 두 에이전트로 정비 요청 초안을 대 보고, 같은 과제를 여러 번 채점하는 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py load                             랩 DB를 켜고 data/model/graph.json을 올린다(처음 한 번, 랩 DB를 새로 만들었을 때도)
    python run.py tools                            모델이 받는 도구 목록을 그대로 띄운다(도구마다 어디서 왔는지 — 에이전트 안 · 스킬 자리 · 이은 MCP 서버)
    python run.py agent 1                          경보 1(data/alarms.csv)을 에이전트에게 맡긴다 — 여럿은 띄어 쓰고(agent 1 3), 모두는 agent all
    python run.py ask "<맡길 일>"                   맡길 일을 글로 준다(예: python run.py ask "3호기 남은 정비를 정리하고, 필요한 정비 요청을 걸어 줘").
                                                   에이전트 설정에 잇기(chain)가 있으면 작성자 → 검사 프로그램 · 검토자 → 고침 차례로 돈 뒤 승인 대기에 올린다
    python run.py eval                             정비 요청 답안지의 과제(설비)마다 정한 횟수(기본 3번)씩 돌려 초안을 답안지와 대 본다 — 등록하지 않는다
    python run.py eval HYD-01 --repeats 5          그 과제만, 그 횟수만큼
    python run.py server-tools <서버>               그 MCP 서버가 내놓는 도구 목록을 띄운다
    python run.py call <서버> <도구> [이름=값 …]     그 MCP 서버의 도구 하나를 직접 부른다(모델은 부르지 않는다)
    python run.py pending                          사람 승인을 기다리는 초안과 함께 보일 것(짚은 자리 · 고친 곳 포함)을 띄운다
    python run.py approve <번호> · edit <번호> <칸 이름>=<값> … · reject <번호> --reason "<사유>"
                                                   승인 · 고쳐서 승인 · 반려 — 승인된 것만 시스템이 그 값으로 실행한다(LLM은 부르지 않는다)
    --agent maintenance_team | reviewer            app/features의 에이전트 대신 정비팀 에이전트 · 검토자 에이전트로 돌린다
    --without-server <서버 이름>                    설정에 적힌 그 서버를 이번 실행에서만 띄우지 않는다
    --by <이름>  --as <역할>                        approve · edit · reject: 결정한 사람의 이름(꼭) · 역할(쓰지 않으면 아침 담당)
    --no-open                                      결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트: app/features/(지시 instructions.md · 설정 agent.json · 도구 tools.py)가 이 랩의 에이전트(작성자)다. 정비팀 에이전트는 app/features/maintenance_team/,
검토자 에이전트는 app/features/reviewer/(두 에이전트 모두 지시 · 설정만 — 자기 도구는 없다). 모두 같은 스킬 자리(app/features/skills/ — app/utils/skills.py 맨 위 설명)를 읽는다.
MCP 서버를 잇는 설정은 에이전트 설정 파일(agent.json)의 "mcp_servers"다 — 꼴은 app/utils/mcp_client.py 맨 위 설명.
사람 승인("needs_approval" · "approval_view")은 app/utils/approval.py, 잇기("chain")는 app/utils/chain.py, 채점은 app/utils/evaluate.py 맨 위 설명.
정비 시스템: 랩 폴더 옆 maintenance-system/ — 점검 기록(inspections/)과 정비팀이 운영하는 정비 요청 서버(request_server.py · requests.csv).
정비 요청 양식: data/notes/request_form.md(정비팀이 정해 둔 칸).
답안지: 정비 요청은 app/features/request_expected.csv(첫 열이 설비 — 채점의 과제. 채점은 「맡길 글」 열의 글을 과제마다 에이전트에게 맡기고, 「걸기」 열이
걸어야 함인 줄을 나와야 할 초안으로, 「사람이 채움」을 비어 있어야 할 칸으로 읽는다). 경보 · 점검 일의 답안지는 expected.csv · inspection_expected.csv.
에이전트 루프 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py, 랩 DB에 쿼리를 보내는 통로는 app/utils/graph.py, 랩 DB 준비는 app/utils/db.py가 한다.
"""
import sys
# @UTF8_OUT@
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from app.utils import approval, chain, db, evaluate, graph, lab_agent, mcp_client, skills

ROOT = Path(__file__).resolve().parent
GRAPH_FILE = 'data/model/graph.json'
REQUEST_EXPECTED = 'app/features/request_expected.csv'
AGENTS = {'maintenance_team': ('app/features/maintenance_team', '정비팀 에이전트'), 'reviewer': ('app/features/reviewer', '검토자 에이전트')}
APPROVER = '아침 담당'          # 결정 명령에 --as가 없을 때 남는 역할 — 이 랩에서 정비 요청을 승인하는 사람
SIGNER = 'requested_by'        # 정비 요청의 「요청한 사람」 칸 — 승인으로 거는 요청은 결정한 사람이 들어간다(모델에게는 보이지 않는다)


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
    """맡긴 글에 나온 설비(「1호기」 · 「HYD-01」 꼴)의 정비 요청 답안지 줄 — 설비가 하나로 정해지지 않으면 답안지 전부를 두고 그렇다고 적는다.
    맡긴 글이 점검 · 정비 일이 아니면 두지 않는다(None)."""
    if '점검' not in text and '정비' not in text:
        return None
    named = {f'HYD-{int(n):02d}' for n in re.findall(r'(\d+)\s*호기', text)} | set(re.findall(r'HYD-\d{2}', text))
    if len(named) == 1 and columns:
        asset = named.pop()
        return {'file': REQUEST_EXPECTED, 'columns': columns, 'rows': [r for _, r in rows if r.get(columns[0]) == asset], 'scope': f'설비 {asset}'}
    return {'file': REQUEST_EXPECTED, 'columns': columns or [], 'rows': [r for _, r in rows], 'scope': '모든 설비(맡긴 글에서 설비 하나를 찾지 못함)'}


def ask(args):
    """ask "<맡길 일>" — 맡길 일을 글 그대로 에이전트에게 준다. 에이전트 설정에 잇기가 있으면 잇기로 돈다."""
    if len(args.targets) != 1 or not args.targets[0].strip():
        raise lab_agent.Stop('ask에는 맡길 일을 따옴표로 감싼 글 하나로 줍니다(예: python run.py ask "3호기 남은 정비를 정리하고, 필요한 정비 요청을 걸어 줘").')
    if args.asset or args.at:
        raise lab_agent.Stop('ask에는 --asset · --at을 쓰지 않습니다 — 맡길 일을 글로 씁니다.')
    text = args.targets[0].strip()
    agent = getattr(args, 'agent', None)
    off = sorted(set(getattr(args, 'without_server', []) or []))
    columns, rows = lab_agent.rows_of(REQUEST_EXPECTED)
    short = text if len(text) <= 40 else text[:39] + '…'
    job = {'id': text, 'kind': 'ask', 'title': f'맡긴 일 「{short}」', 'source': '맡긴 글',
           'fields': {'task': text} | ({'without_server': off} if off else {}), 'message': text,
           'command': 'ask ' + json.dumps(text, ensure_ascii=False) + ''.join(f' --without-server {x}' for x in off),
           'run_name': 'ask-' + hashlib.sha256(text.encode('utf-8')).hexdigest()[:8] + datetime.now().strftime('-%Y%m%d-%H%M%S') + (f'--{agent}' if agent else '')
                       + ''.join(f'--without-server-{lab_agent.safe(x)}' for x in off)
                       + ('--without-' + '-'.join(sorted(set(args.without))) if args.without else ''),
           'expected': expected_for(text, columns, rows)}
    return chain.run(job, args)


if __name__ == '__main__':
    sys.exit(lab_agent.main(more={'load': ('랩 DB를 켜고 그래프를 올린다', load), 'ask': ('맡길 일을 글로 준다', ask, 'args')},
                            extensions=[skills, approval.around(mcp_client, role=APPROVER, signer=SIGNER), chain, evaluate.Eval(REQUEST_EXPECTED, task='맡길 글', decide=('걸기', '걸어야 함', '걸지 않음'), fill='사람이 채움')],
                            agents=AGENTS,
                            no_key='키가 없으면 실습 폴더와 따로 받는 완성본 ZIP(@COMPLETED_ZIP@)을 풀어, 그 폴더에서 같은 명령을 키 없이 돌려 결과를 봅니다.'))
