"""명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다. 넣은 그래프는 Neo4j Browser에서 본다.

python run.py              앞에서 뽑은 SOP 줄(data/extracted/sop_rows.csv)의 수
python run.py show         닫은 결과 화면(output/result.html)을 브라우저로 다시 연다 — 명령은 실행하지 않는다
python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 지식 그래프(설비 · 부품, data/graph/session2_graph.cypher)와 앞에서 넣은 지식
                           (data/extracted/sop_rows.csv를 app/features/의 link · load 기능과 판정 표로)을 다시 넣는다. Neo4j Browser 주소를 보인다
python run.py link         잇는 기능 — SOP 줄과 그래프의 노드를 app/features/link.py의 link_rows(rows, graph)에 넘긴다.
                           rows: SOP 줄마다 dict 하나(줄 · 문서_번호 · 판 · 절 · 청크_번호 · SOP · 항목 · 순서 · 내용 · 근거_문장 · 근거_절 …) — 줄은 「SOP:항목:번호」로 줄마다 다르다
                           graph: {레이블: [노드의 속성 dict(id 포함)]} — 2회차 그래프의 Asset · Component · Sensor · Model · Part.
                           Component의 'asset'은 그 구성 요소를 가진 설비(Asset)의 id이고, Asset의 'model'은 그 설비의 모델 id(문서 목록의 적용_모델과 같은 값)다
                           돌려줄 것: 이은 노드마다 dict 하나 — 한 이름을 설비 세 대의 구성 요소에 이으면 dict 셋.
                           {'줄', '이름'(매뉴얼의 이름), '노드'(이은 노드의 id 하나 — 못 정했거나 새로 만들 이름이면 빈칸), '방법'(품번 · 이름 · 새로 · 남김)}
                           (그 밖에 'SOP' · '항목' · '레이블' · '까닭'을 적으면 함께 보인다) → output/links.csv
python run.py pick         볼 줄을 고르는 기능 — app/features/review_pick.py의 pick_rows(rows, links, quotes)를 부른다.
                           links: output/links.csv의 줄들 · quotes: {줄: 근거 문장이 원문에 글자 그대로 있으면 True, 없으면 False, 근거가 비었으면 None}
                           돌려줄 것: 고른 줄마다 dict 하나 {'줄', '까닭'} → output/review_list.csv. 판정 표(app/features/review_log.csv)의 판정을 옆에 보인다.
                           한 번이라도 고른 줄은 output/review_seen.csv에 남겨, 앞에서 골라 판정했지만 이번 고르기에서는 고르지 않은 줄을 따로 보인다
python run.py load         넣는 기능 — app/features/load.py의 build_statements(rows, links, reviews)를 부르고 돌려준 쿼리를 랩 DB에 보낸다.
                           보내기 전에 모두 검사해 틀린 쿼리를 한꺼번에 알리고, 하나라도 틀리면 아무것도 넣지 않는다(그래프는 넣기 전 그대로다).
                           rows: 위 link의 rows와 같은 줄들 — 「순서」는 수행 단계가 몇 번째인지 적는 칸이라 다른 항목에서는 비어 있다. 줄마다 다른 것은 「줄」(SOP:항목:번호)이다
                           reviews: 판정 표의 줄들 · 돌려줄 것: 쿼리 목록 — 쿼리 글 하나, 또는 값을 따로 넘기려면 (쿼리 글, 값 dict). 보낸 쿼리는 output/load.cypher
                           Neo4j의 속성 하나에는 글 · 숫자 · 참/거짓이나 그 목록만 들어간다 — dict(판정 기록 같은 묶음)는 속성을 나눠 하나씩 넣는다
                           넣는 기능이 쓸 수 있는 도구: app/utils/actions.py의 section_of(근거 문장, 문서_번호, 판, 절) — 그 문장이 원문의 어느 절에 있는지(절 이름, 못 찾으면 빈 글).
                           절에는 그 줄을 뽑은 절(줄의 「절」)을 넘긴다 — 여러 절에 똑같이 적힌 문장은 그 절에서 먼저 찾는다
                           쿼리 하나에서 MERGE · CREATE 뒤에 MATCH를 이어 쓰려면 사이에 WITH가 있어야 한다
                           확정하기 전에 판정이 채택 · 수정인 줄이 빠지지 않는지 본다 — 구성 요소 · 준비사항 줄은 그 줄의 노드(개체 연결 결과의 노드 · 판정에서 이름을 고친 줄은
                           판정 표의 고친 이름의 노드)가 그 SOP의 지식에 이어지는지, 작업 단계 · 조건 · 금지 사항 줄은 줄마다 노드가 남는지. 빠지는 줄이 있으면 그 줄을 알리고
                           아무것도 넣지 않는다. 빼려고 정한 줄이라 그대로 넣으려면 python run.py load --anyway
                           그래프를 바꾸는 명령은 돌릴 때마다 그래프에 든 레이블 · 속성 · 관계의 이름을 output/graph_shape.txt에 적어 둔다 — 쿼리를 쓸 때 본다
python run.py ask          app/features/questions.cypher의 질문마다(「// 질문 1」 줄 아래 쿼리 하나) 랩 DB에 묻고,
                           답안지(app/features/expected_answers.csv)의 그 번호 답 옆에 나란히 보인다
python run.py sources · chunks · extract [문서 번호 …]
                           앞에서 만든 기능(app/features/의 sources · chunks · extract)을 그대로 다시 돌린다. 다시 뽑으면 output/sop_rows.csv가 생기고(돌린 문서의 줄만 바뀐다),
                           그 뒤 link · pick · load는 그 줄을 쓴다
python run.py diff         앞에서 넣은 판(data/extracted/sop_rows.csv의 판)과 문서 목록의 지금 쓰는 판이 다른 문서를 절마다 비교한다 — 바뀐 절 → output/changes.json
python run.py changed      바뀐 곳 찾기 — app/features/changed.cypher의 첫 쿼리를 문서마다 랩 DB에 보낸다.
                           넘기는 값: $doc(문서 번호) · $old_rev(넣어 둔 판) · $new_rev(지금 쓰는 판) · $sections(바뀐 절 이름 목록)
                           돌려줄 열: 찾은 지식마다 SOP(SOP 번호) · 근거_문장(그래프에 적어 둔 근거 문장 그대로) — 이 둘로 다시 뽑을 SOP와 바꿀 줄을 안다
                           → output/changed.json
python run.py reextract    찾은 SOP가 든 청크만 새 판에서 앞에서 만든 기능(app/features/의 chunks · extract)으로 다시 뽑는다 — 청크는 모두 넘기고,
                           찾은 SOP가 든 청크만 뽑게 '뽑음': True, 나머지는 '뽑음': False(목차 · 같이 읽을 절로만 쓴다)를 붙인다.
                           바뀐 곳 찾기가 찾은 줄만 새로 뽑은 줄로 바꾸고, 나머지 줄은 지난 판 줄을 그대로 두고 어느 판에서 왔는지만 새 판으로 고쳐 적는다
                           → output/sop_rows.csv. 그대로 둔 줄인데 근거 문장이 새 판에 없으면 판정에 넘긴다. 그 뒤 pick은 바꾼 줄과 판정에 넘긴 줄만 넘긴다

"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

from app.utils import llm_client
from app.utils.common import ANNOUNCE, ANSWER_TOKENS, MAX_REQUESTS, NO_KEY

# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent
llm_client.configure(ROOT, project=True, max_tokens=ANSWER_TOKENS, max_sent=MAX_REQUESTS, announce=ANNOUNCE, no_key=NO_KEY, word='요청', piece=('청크', '청크를'))      # LLM의 답 기록은 output/model_responses/, 접속 값과 키는 이 폴더의 .env

from app.utils import actions      # noqa: E402 — llm_client를 이 폴더로 맞춘 뒤 불러온다
from app.utils.common import Blank, lead, model_message      # noqa: E402
from app.utils.docs import Stop      # noqa: E402
from app.utils.graph import Off      # noqa: E402
from app.utils.db import DockerOff      # noqa: E402
from app.ui.render import page, lines      # noqa: E402


def local(text):
    """글에서 이 폴더의 절대 경로를 뗀다 — 화면과 터미널에 PC의 경로를 보이지 않는다."""
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text


def main():
    if sys.argv[1:2] and sys.argv[1] in ('--paste', '--count'):      # 키 없이 채팅으로 받은 답 남기기 · 받은 답 기록 수 보기 — LLM이 멈출 때 이 명령을 알려 준다
        try:
            sys.exit(llm_client.main(sys.argv[1:]))
        except llm_client.Stop as stop:      # 멈춘 까닭은 여기서 한 번만 찍는다(명령 실행 중의 멈춤은 결과 블록이 찍는다)
            print(stop.message)
            sys.exit(stop.code)
    if sys.argv[1:] == ['show']:      # 닫은 결과 화면을 다시 연다 — 명령은 실행하지 않는다
        target = ROOT / 'output' / 'result.html'
        if not target.exists():
            print('아직 결과 화면이 없어요 — 명령을 하나 실행하면 output/result.html이 생깁니다')
            sys.exit(1)
        print('결과 화면: output/result.html — 브라우저로 엽니다')
        webbrowser.open(target.as_uri())
        sys.exit(0)
    parser = argparse.ArgumentParser(description=actions.TITLE)
    parser.add_argument('action', nargs='?', default='look', choices=list(actions.COMMANDS))
    parser.add_argument('documents', nargs='*', help='extract만 — 돌릴 문서 번호(비우면 넣는 문서 모두)')
    parser.add_argument('--no-open', action='store_true', help='결과 화면을 브라우저로 열지 않습니다')
    parser.add_argument('--anyway', action='store_true', help='load만 — 빠지는 줄이 있어도 그대로 넣습니다')
    args = parser.parse_args()
    name, action = actions.COMMANDS[args.action]
    try:
        title, blocks = action(args)
    except Blank as blank:
        title, blocks = name, [lead('아직 만들지 않은 기능이에요', 'info', str(blank))]
    except Stop as stop:
        title, blocks = name, [lead('멈춘 곳이 있어요', 'stop'), {'kind': 'problems', 'title': '자리와 까닭', 'items': stop.problems}]
    except llm_client.Stop as stop:
        title, blocks = name, [lead('LLM에 보내지 못했어요', 'stop', model_message(stop))]
    except (Off, DockerOff) as off:
        title, blocks = name, [lead(getattr(off, 'head', Off.head), 'stop', str(off))]
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    command = 'python run.py' + (f' {args.action}' if args.action != 'look' else '') + ''.join(f' {d}' for d in args.documents)
    target.write_text(local(page(f'{actions.TITLE} — {title}', f'방금 실행한 명령: {command}', blocks)), encoding='utf-8', newline='\n')
    print(local('\n'.join(lines(blocks))))
    print('\n결과 화면: output/result.html' + ('' if first else ' — 열어 둔 화면에서 F5로 새로 고침합니다(닫았으면 python run.py show)'))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    sys.exit(1 if any(b['kind'] == 'lead' and b.get('tone') == 'stop' for b in blocks) else 0)


if __name__ == '__main__':
    main()
