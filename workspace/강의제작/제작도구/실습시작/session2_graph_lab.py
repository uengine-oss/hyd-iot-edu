"""통합반 · 실전반 2회차 그래프 랩(graph-lab) — 07 영상이 쓰는 랩 하나.

학생이 만드는 것: 06-2의 스키마대로 표로 된 원자료를 그래프 DB에 넣는 기능 — 표를 스키마대로 옮기는 일은 규칙이 정해져 있어 수업 모델을 쓰지 않는다.
학생은 매핑 표(어느 열이 어느 클래스 · 속성 · 관계가 되고, 무엇으로 같은 대상을 알아보나)를 Codex와 정하고, 미리 만들어 둔 틀이 그 표로
넣기 전에 검사한 뒤 유일 제약과 MERGE 쿼리를 지어(output/load.cypher — 화면에도 보인다) 이 폴더 전용 랩 DB에 넣는다. 질문 쿼리는 학생이 Codex와 쓰고,
`python run.py ask`가 06-2에서 먼저 적어 둔 답안지의 물을 값마다 보내 랩 DB가 돌려준 줄을 답안지 옆에 나란히 보인다. 답이 다르면 매핑 탓인지 스키마 탓인지 가르고,
스키마 탓이면 같은 폴더의 06-2 기능(draft_schema.py)의 기준을 고쳐 `python run.py draft`로 스키마를 다시 뽑는다.

- 받는 것(06-2 강사 완성본 — reference/session2_feature_answers.shipped_06_2): data/model/의 스키마 표 넷(06-2가 낸 스키마), app/features/의
  draft_schema.py · criteria.md · questions.md · expected.csv. 그래서 이 폴더 하나에 「자료 → 스키마 초안 → 그래프」 프로그램 전체가 남는다.
- 제공 코드: session2_feature/의 tables · schema · draft · render(설계 랩과 같은 바이트), mapping · graphlab · graph_actions(→ app/utils/actions.py) · show(→ app/ui/) ·
  run_graph(→ run.py), 수업 모델 부르기 lab_llm, 랩 DB 띄우기 lab_db(session2_graph_project.db_source).
- AGENTS.md: 공통 다섯 + 랩 DB 줄(project_layout.DB_RULE) + 수업 모델 줄(project_layout.model_rule) + 실전반 판에만 extra 줄(session2_design_lab.EXTRA_RULE).
- 실전반(코딩랩 「실전반 덧붙임」): 두 반은 공통 과정이 같고 반마다 실습 ZIP을 받는다. build는 실전반 판을 쓰고, 통합반 판은 그 판에서 실전반 몫(share — extra/ ·
  규칙 파일의 extra 줄 · 가이드 폴더 표의 extra 줄 · 추가 단계에서만 치는 `python run.py add`의 명령 설명 줄과 그 코드)을 뺀 것이다(project_layout.to_integrated).
  실전반이 랩 끝에 더 하는 단계의 자료는 실전반 ZIP 안 랩 맨 위 extra/에 든다(extra_files) — 보전팀이 나중에 보낸 8호기 자료(extra/new_unit/)와, 06-2 이어서
  새 질문까지 넣어 넓힌 판(extra/model/의 스키마 표 넷 — 구성 요소의 계통 속성 system · 다섯 번째 질문의 길, extra/questions.md, 8호기 몫 · 다섯 번째 질문의 답이 든
  extra/expected.csv). 그 단계의 가이드(9단계)는 실전반에만 따로 낸다(extra_guide). 9단계에서 extra 폴더를 열고, 07의 Codex 대화에 이어 부탁 하나로 넓힌 판을
  제자리(data/model/ · app/features/)에 넣고 매핑 표에 계통 줄 · 냉각 계통 질문 쿼리를 받아 load(계통 속성만 붙음) → add(8호기만 늚) → ask(질문 다섯 개)를 한다.
  자리가 data/ · app/ 밖인 까닭: 다섯 번째 질문과 8호기 답을 처음부터 app/features/에 품은 판은 공통 07의 ask에서 「답안지에는 있는데 쿼리가 없는 질문: 5」와
  8호기 빈 줄이 나와 공통 영상에 실전반 말이 섞였고, 8호기 표를 data/ 아래에 둔 판은 공통 단계 코드가 그 표까지 읽었다(코딩랩 물음 5).
"""
from pathlib import Path

import data_session2_design as DD
import lab_frame as F
import lab_guide as L
import session2_design_lab as DL
import session2_graph_project as GP
import session2_requests as R
from project_layout import DB_RULE, GUIDE, Share, join_rules, model_rule, rules_piece, write_metadata
from reference import session2_feature_answers as A

TITLE = '스키마대로 원자료를 그래프 DB에 넣는 기능 만들기'      # 이론 덱 66장 간지와 같은 글자(공통 C-9 — 이론 세션이 정함, 2026-12-09)
PURPOSE = ('스키마 초안 기능이 낸 온톨로지 스키마대로, 표로 된 원자료를 이 폴더 전용 그래프 DB(랩 DB)에 넣는 기능을 만듭니다. 온톨로지 → 에이전트 → 프로세스 가운데 첫 단계입니다. '
           '원자료 표의 어느 열이 스키마의 어느 클래스 · 속성 · 관계로 가는지 매핑 표에 정하면, 미리 만들어 둔 코드가 그 표로 유일 제약과 MERGE 쿼리를 만들어 넣습니다. '
           '넣은 뒤 보전팀 질문을 Cypher 쿼리로 물어, 스키마 초안 기능을 만들 때 먼저 적어 둔 답안지와 비교합니다.')
TEMPLATES = {'mapping.csv': A.MAPPING_HEAD + '\n대상,원자료_표,원자료_열,까닭\n', 'questions.cypher': A.QUERIES_HEAD + '\n'}
DB_TERMS = [('새 DB는 비어 있으니, 저장해 둔 적재 · 수정 파일을 같은 순서로 다시 실행하세요.', '새 DB는 비어 있으니 python run.py load로 다시 넣습니다.'),
            ('새로 만든 랩 DB라 비어 있습니다. 적재부터 다시 실행하세요.', '새로 만든 랩 DB라 비어 있습니다. python run.py load로 넣습니다.')]
EXTRA = DD.EXTRA_FOLDER

# ───────────── 부탁 글 — 강사가 07 영상에서 보내는 글(「정답 보기」에 그대로) ─────────────
# 사람이 옆 사람에게 말하듯 쓴다(영상_실습 V-13): 새 대화의 첫 부탁은 하려는 일과 사정을 먼저 말하고, 학생이 그 자리까지 화면에서 보거나 강사에게 들은 것만 딛는다.
# 영상 번호(「06-2 스키마」), 학생에게 하는 괄호 풀이(「칸(열)」), 수업 진행 말(「볼 차례야」 · 「뭐가 문제인지 봤어」), 사람이 쓰지 않는 동사(쿼리 · 식별자를 「짓다」 · 「견주다」)를
# 넣은 v122 판을 본 사용자가 「요청문이 너무 어색했음」이라고 했다(2026-12-09).
# ID_ONE은 구성 요소를 가리키는 관계 줄들을 「빠짐없이」 바꾸라고 밝힌다 — v123 시험(통합반)에서 「관계 줄에서 … 쪽도」만 쓴 판은 Codex가 USES_PART 줄을 빠뜨려 카디널리티가 아니라 식별자 꼴에서 먼저 막혔다.
# 지금 글은 2026-12-17 사용자가 대본과 함께 확정한 판이다(v107). ID_ONE은 설치위치 열이 구성 요소 이름이라는 것을, ID_BACK은 되돌릴 줄을 밝힌다 — v105 녹화에서
# 「같은 열로 바꿔 줘」에 Codex가 MONITORED_BY 줄을 빠뜨렸고 「방금 바꾸기 전으로」에는 마지막에 고친 한 줄만 되돌렸다. UNIT_Q5에서 다음에 8호기를 더한다는 예고는 뺐다.
# UNIT_Q5는 실전반이 랩 끝에 더 하는 단계의 부탁이다 — 07의 대화에 이어, extra 폴더에 온 넓힌 판(스키마 · 질문 목록 · 답안지)을 지금 쓰는 자리에 넣게 하고,
# 그 때문에 매핑 표에 계통 줄 하나와 냉각 계통 질문 쿼리가 필요하다는 사정을 말한다. extra 짜임으로 옮기며(2026-12-15) 학생이 덧붙임 ZIP을 덮어 풀던 일을
# 이 부탁의 첫 할 일로 옮기고, 설정 말(「보전팀이 그래프를 계속 쓰고 있어서」)을 빼고 「다섯째」를 「다섯 번째」로 고쳤다. 앞 판(Fable이 한 번 다듬은 판 —
# 작업 폴더 판정/07덧_윤문/결과_부탁글.md, 시험 v129)과 Codex가 할 일이 달라졌으니 ③ 시험을 다시 보낸다. 「바꿔 줘」는 규칙 파일의 「받은 원자료(data/)는
# 고치지 않는다」와 부딪힐 수 있어 ③에서 Codex가 data/model/을 바꾸는지 본다.
# 「답안지랑 비교할 수 있게」는 그 말이 없던 첫 시험(작업 폴더 판정/그래프가이드부탁_v128a_덧붙임_첫글)에서 Codex가 질문 5 쿼리를 질문 글대로 구성 요소 · 재는 것만 돌려받게 짜,
# 답안지의 센서 태그 칸과 줄마다 어긋나 보였기 때문에 넣었다(07의 질문 넷은 답안지 칸대로 짰다).
MAPPING = R.ask('이 폴더에 있는 스키마대로 원자료를 그래프 DB에 넣으려고 해. 원자료를 넣는 쿼리는 폴더에 있는 코드가 매핑 표를 보고 만들어 주니까 매핑 표만 채우면 돼. '
                '스키마의 클래스, 속성, 관계마다 원자료 테이블의 어느 열에서 값을 가져올지 매핑 표에 채워 줘. 식별자는 스키마에 이미 정해져 있으니까 거기 적힌 대로 써 줘. '
                '다 채우고 나면 두 개 이상의 열을 이어서 식별자를 만든 행만 골라서 왜 그렇게 했는지 알려 줘. 그 행들은 내가 직접 스키마랑 맞춰 볼게.',
                [('매핑 표를 보고 만들어 주니까', '넣는 쿼리는 미리 들어 있는 코드가 이 표로 만듭니다. 값이 어느 열에서 오는지만 정하면 되고, 자료가 바뀌어도 이 표만 고치면 됩니다'),
                 ('거기 적힌 대로 써 줘', '무엇으로 같은 대상을 알아볼지는 스키마에 이미 정해져 있습니다. 여기서 다시 고르면 그 판단이 흔들립니다'),
                 ('그 행들은 내가 직접 스키마랑 맞춰 볼게', '열 두 개를 이은 식별자가 틀리면 서로 다른 대상이 하나로 합쳐집니다. 판단이 든 그 줄만 골라 내가 봅니다')],
                note='새 대화를 열고 보냅니다.')
ID_ONE = R.ask('구성 요소 이름만 식별자로 쓰면 원자료를 그래프에 넣을 때 어떻게 되는지 직접 보고 싶어. 지금 매핑 표에서 구성 요소 식별자에 설비코드랑 구성요소 두 열을 쓰고 있잖아. '
               '여기서 설비코드를 빼고 구성요소 열만 쓰게 바꿔 줘. 구성 요소를 다른 노드와 잇는 관계 세 행에서도 구성 요소 쪽에서 설비코드를 빼 줘. '
               'MONITORED_BY는 설치위치 열에 적힌 게 구성 요소 이름이니까 설치위치 열만 남기면 돼. 다른 행은 그대로 둬.',
               [('설비코드를 빼고 구성요소 열만 쓰게', '설비마다 같은 이름의 구성 요소가 있어서 스키마는 설비 코드와 함께 알아보게 했습니다. 그 판단을 빼면 넣는 결과가 어떻게 달라지는지 봅니다'),
                ('관계 세 행에서도 구성 요소 쪽에서 설비코드를 빼 줘', '관계는 양쪽 노드를 식별자로 찾아 잇습니다. 한 군데라도 남으면 이을 노드를 못 찾아 다른 데서 먼저 막힙니다'),
                ('설치위치 열에 적힌 게 구성 요소 이름이니까', '센서 표에는 구성요소라는 열이 없고 설치위치 열에 구성 요소 이름이 있습니다. 이 말이 없으면 Codex가 그 행을 구성 요소 쪽으로 알아보지 못하고 빠뜨리기 쉽습니다'),
                ('다른 행은 그대로 둬', '한 번에 한 가지만 바꿔야 결과가 무엇 때문에 달라졌는지 압니다')],
               note='매핑 표를 채운 대화에 이어 보냅니다.')
ID_BACK = R.ask('넣기 전 검증에서 막히는 거 확인했어. 구성 요소 식별자가 적힌 한 행이랑 관계가 적힌 세 행을 처음에 채운 대로 되돌려 줘.',
                [('한 행이랑 관계가 적힌 세 행을 처음에 채운 대로', '방금 바꾸기 전이라고만 하면 마지막에 고친 한 줄만 되돌아올 수 있습니다. 어느 줄을 어디까지 되돌릴지 적습니다')],
                note='넣기 전 검증이 막은 것을 본 뒤 보냅니다.')
QUERIES = R.ask('이제 그래프가 보전팀 질문에 제대로 답하는지 확인하려고 해. 질문 목록을 보고 질문마다 그래프에 물어볼 Cypher 쿼리를 하나씩 써 줘. '
                '같은 질문을 1호기로 한 번, 4호기로 한 번 하는 식으로 값만 바꿔서 두 번씩 물어볼 거야. 그러니까 바뀌는 값은 쿼리에 직접 써 넣지 말고 따로 받게 해 줘. '
                '쿼리마다 어디서 출발해서 어떤 관계를 따라가는지도 쿼리 바로 위에 한 줄씩 적어 줘.',
                [('바뀌는 값은 쿼리에 직접 써 넣지 말고 따로 받게', '질문 목록의 질문마다 실제로 물어볼 말이 두 줄씩 붙어 있습니다. 같은 쿼리에 바뀌는 값만 넣어 두 번 묻습니다'),
                 ('어디서 출발해서 어떤 관계를 따라가는지', '그래프 DB는 관계를 그은 방향대로 따라갑니다. 쿼리가 어느 길로 가는지 알아야 답이 다를 때 어디를 볼지 압니다')])
CAUSE = R.ask('그래프에 "1호기에는 어느 구성 요소에 어떤 센서가 붙어 있어?"라고 물어봤는데, 그래프에서 나온 답이 답안지랑 달라. 쿼리를 잘못 썼거나 매핑 표를 잘못 채웠을 수도 있어. '
              '스키마에 필요한 게 빠졌거나 처음부터 답안지를 잘못 적었을 수도 있고. 어디서 잘못됐느냐에 따라 고칠 곳이 달라지니까, 원자료 테이블에서 해당 행을 직접 보고 뭐가 원인인지부터 알려 줘. '
              '고치는 건 그다음에 할게.',
              [('뭐가 원인인지부터', '쿼리 탓이면 쿼리를, 매핑 탓이면 매핑 표를, 스키마 탓이면 스키마 초안 기능의 기준을 고칩니다'),
               ('고치는 건 그다음에 할게', '원인을 모른 채 고치면 다른 데가 틀어집니다')],
              note='다른 줄이 나왔을 때만 보냅니다. 따옴표 안은 다르게 나온 질문의 실제로 물어볼 말로 바꿉니다.')
NEW_CODE = DD.NEW_UNIT['설비코드']
UNIT_Q5 = R.ask('extra 폴더에 냉각 계통 질문까지 넣어서 다시 뽑은 스키마가 있어. 질문 목록이랑 답안지도 같이 들어 있어. '
                '지금 쓰는 스키마랑 질문 목록, 답안지를 extra 폴더에 있는 걸로 바꿔 줘. 새 스키마에는 구성 요소에 계통이라는 속성이 하나 더 생겼으니까 매핑 표에는 계통에 해당하는 행만 하나 더해 줘. '
                '그다음엔 질문 쿼리 파일에 다섯 번째 질문인 냉각 계통 질문의 쿼리도 하나 더 써 줘. 앞의 질문들처럼 그래프에서 나온 답을 답안지랑 비교할 수 있게 해 줘. '
                '어느 구성 요소가 냉각 계통인지는 계통 속성을 보면 알 수 있어. 그래프에 넣는 건 내가 터미널에서 할게.',
                [('extra 폴더에 있는 걸로 바꿔 줘', 'extra 폴더에 온 파일은 프로그램이 읽지 않습니다. 지금 쓰는 스키마 · 질문 목록 · 답안지 자리에 넣어야 넣기와 묻기가 새 판을 씁니다'),
                 ('계통에 해당하는 행만 하나 더해 줘', '스키마에 생긴 속성은 매핑 표에 어느 열에서 오는지 적혀야 넣기 전 검증을 통과합니다. 이미 정한 줄은 그대로 두라고 그 한 줄로 좁힙니다'),
                 ('답안지랑 비교할 수 있게', 'ask는 쿼리가 돌려준 줄을 답안지 줄 옆에 나란히 보입니다. 답안지에 적은 칸을 돌려받아야 줄마다 같은지 바로 보입니다'),
                 ('계통 속성을 보면 알 수 있어', '이름으로 짐작하면 수냉 열교환기처럼 이름에 쿨러가 없는 구성 요소를 놓칩니다. 냉각 계통 질문을 더할 때 스키마에 생긴 그 속성으로 거릅니다'),
                 ('그래프에 넣는 건 내가 터미널에서 할게', 'Codex가 명령을 돌리는 자리에서는 Docker로 켠 랩 DB에 닿지 못해 그 명령이 실패합니다. 위험해서가 아니라 닿지 못해서, 넣는 명령은 내 터미널에서 돌립니다')],
                note='앞 단계에서 하던 Codex 대화에 이어 보냅니다. 대화가 없으면 새 대화로 보내도 됩니다 — 정한 것은 매핑 표와 질문 쿼리 파일에 남아 있습니다.')


# ───────────── 가이드 — 학생 가이드 새 틀(lab_guide · 가이드틀, 사용자 확정 2026-12-14 · 3-5 견본 OK 2026-12-15 「네, 이대로 나머지 가이드도 지어 주세요」)로 그린다 ─────────────
# 번호는 클래스룸 영상 번호(2-8 — 남은일 「2회차 VS Code 실습 자료 붙이기」), 이름은 노션 학생글의 실습 이름이다.
# 단계 차례 · 이름 · 부탁 글(정답 보기)은 옛 틀(session2_project_guides.section) 판 그대로다 — 녹화 도구(단계실행.mjs 가이드읽기)가 단계 번호와 그 단계 몇 번째 부탁으로 글을 찾는다.
# 부탁 글에 붙어 있던 note(「새 대화를 열고 보냅니다」 · 「다른 줄이 나왔을 때만」)와 옛 틀의 접힌 안내(내 스키마로 해 보기 · 고친 뒤 다시 확인)는 그 단계의 설명 · 확인에 옮겼다.
NO, NAME = '2-8', '그래프 DB에 넣기'
LEAD = '스키마 초안 기능이 낸 스키마대로, 표로 된 원자료를 이 폴더 전용 그래프 DB에 넣는 기능을 만듭니다. 매핑 표 하나로 넣고, 보전팀 질문을 Cypher 쿼리로 물어 답안지와 비교합니다.'
READY = '2-8 실습 파일과, Codex를 쓸 수 있는 VS Code, 켜 둔 Docker Desktop이 필요합니다.'
LOAD = 'python run.py load'
# Neo4j Browser에 치는 쿼리 — 가이드 6단계 그대로. 강사 참조 시험(reference/session2_feature_trials.py)이 넣은 그래프에 이 쿼리를 보내 가이드가 말한 결과인지 본다.
BROWSER = ["MATCH (a:Asset {code: 'HYD-01'})-[r1:HAS_COMPONENT]->(c:Component)-[r2:MONITORED_BY]->(s:Sensor) RETURN a, r1, c, r2, s",
           'MATCH (s:Sensor) WHERE s.limit IS NOT NULL RETURN s.id, s.limit, s.limitType',
           "MATCH (c:Component)-[:HAS_COMPONENT]->(a:Asset {code: 'HYD-01'}) RETURN c"]
# 명령 창의 「나온 결과」 — 받은 ZIP을 새 폴더에 풀고 강사 답(reference/session2_feature_answers의 매핑 표 · 질문 쿼리)을 단계 차례대로 넣어 학생 조건으로 돌린 실제 출력에서
# 볼 줄만 옮긴 것(작업/2026-12-15_통합3-미리세팅/검사/r2/출력잡기2.py). 「…」는 줄인 자리다 — 랩 DB 주소의 숫자처럼 PC마다 다른 줄은 줄였다.
# 강사 참조 시험(reference/session2_feature_trials.py)이 「…」 밖의 줄이 실제 출력에 그 차례로 있는지 본다.
SHOWN = {
    '01': ('[넣는 스키마] data/model/ — 받은 스키마\n[스키마 — 클래스 · 속성 · 관계]\n  Asset — 식별자: 설비 코드 · 속성: code(글자·필수), installed(날짜·필수)\n…\n'
           '  (Asset)-[:HAS_COMPONENT]->(Component) 1:N\n…\n\n[원자료 표마다 열 — 매핑 표에 적을 이름]\n  components.csv 35줄: 설비코드, 계통, 구성요소, 교체부품\n…'),
    '02': '랩 DB 준비 완료\n…\nUsername: neo4j / Password: 비워 둠',
    '04': ('[넣는 스키마] data/model/ — 받은 스키마\n[넣기 전 검증 — 넣지 않았어요]\n'
           '카디널리티를 어겼어요: 관계 HAS_COMPONENT의 카디널리티가 1:N이니, Component 하나에 이어지는 Asset의 수는 많아야 하나예요. 둘 이상 이어진 Component: 9개.\n'
           '    Component `구동 모터` ← Asset `HYD-01` · `HYD-02` · `HYD-03` · `HYD-04`\n…\n[걸린 까닭을 찾는 실마리]\n'
           '같은 식별자의 줄을 하나로 모았어요: Component: components.csv의 35줄에서 인스턴스 10개 — 식별자가 같은 줄은 같은 인스턴스입니다.\n…'),
    '05': ('[넣는 스키마] data/model/ — 받은 스키마\n[넣기 전 검증 — 통과]\n  equipment.csv 4줄 → Asset 4개 (식별자: 설비코드)\n'
           '  components.csv 35줄 → Component 35개 (식별자: 설비코드 + 구성요소)\n…\n[만든 쿼리 — output/load.cypher에도 적었어요]\n'
           '  // Asset — 식별자(id)가 같은 노드는 하나만\n    CREATE CONSTRAINT Asset_id IF NOT EXISTS FOR (n:Asset) REQUIRE n.id IS UNIQUE\n    → 건 제약 1개\n…\n'
           '  // Asset — equipment.csv의 줄마다 노드 하나 — 넘긴 줄 4개\n    UNWIND $rows AS row\n    MERGE (n:Asset {id: row.id})\n'
           '    SET n.code = row.code, n.installed = date(row.installed)\n    → 만든 노드 4개 · 쓴 속성 12개 · 붙인 레이블 4개\n…\n[랩 DB에 든 것]\n'
           '  노드: Asset 4개 · Component 35개 · Model 2개 · Part 10개 · Sensor 39개\n  관계: HAS_COMPONENT 35개 · HAS_MODEL 4개 · MONITORED_BY 39개 · USES_PART 31개\n'
           '  늘어난 것: 노드 90개 · 관계 109개'),
    '07': ('[질문 1 · 물어볼 값 HYD-01] app/features/questions.cypher:10~11\n  답안지 10줄 · 랩 DB가 돌려준 줄 10줄 (c.name | s.tag)\n'
           '    답안지             │  랩 DB\n    구동 모터 | EPS1   │  구동 모터 | EPS1\n…'),
    '08': '…\n[랩 DB에 든 것]\n…\n  늘어난 것: 노드 0개 · 관계 0개',
    '09a': ('[넣는 스키마] data/model/ — 받은 스키마\n[넣기 전 검증 — 통과]\n…\n  // Component — components.csv의 줄마다 노드 하나 — 넘긴 줄 35개\n'
            '    UNWIND $rows AS row\n    MERGE (n:Component {id: row.id})\n    SET n.name = row.name, n.system = row.system\n…\n  늘어난 것: 노드 0개 · 관계 0개'),
    '09b': ('[넣는 스키마] data/model/ — 받은 스키마\n[extra/new_unit의 줄을 받은 표 뒤에 이어 엮었을 때 새로 생긴 것]\n'
            '  Asset 1개 · Component 8개 · Sensor 9개 · Model 0개 · Part 0개 · HAS_COMPONENT 8개 · MONITORED_BY 9개 · HAS_MODEL 1개 · USES_PART 7개\n…\n'
            '  늘어난 것: 노드 18개 · 관계 25개\n  바뀐 레이블: Asset 4개 → 5개 · Component 35개 → 43개 · Sensor 39개 → 48개'),
    '09c': ('…\n[질문 5 · 물어볼 값 HYD-08] app/features/questions.cypher:27~28\n  답안지 3줄 · 랩 DB가 돌려준 줄 3줄 (c.name | s.tag | s.measures)\n…'),
}


def file_head(text, n=2):
    """빈 틀 파일의 맨 위 몇 줄 — 제공 글에서 읽어 와 어긋나지 않는다."""
    return '\n'.join(text.splitlines()[:n])


# 폴더 둘러보기 — 폴더 · 파일마다 한 줄. 학생이 읽는 글에는 영상 번호(「06-2」)를 쓰지 않는다 — 학생은 그 번호를 본 적이 없다(클래스룸 · 유튜브 이름은 「N-M」과 랩 이름). 앞 랩은 하는 일로 부른다.
FILES = [('`data`', '보전팀이 보낸 원자료 — 스키마 초안 기능을 만들 때와 같은 표 네 개와 보전팀 메모'),
         ('`data/model`', '받은 온톨로지 스키마 — 스키마 초안 기능이 낸 스키마 표 네 개(`classes.csv` · `properties.csv` · `relations.csv` · `paths.csv`)'),
         ('`app/features`', '스키마 초안 기능을 만들 때 만든 것(스키마 초안 기능 · 기준 · 질문 목록 · 답안지)과, Codex와 함께 채울 매핑 표 · 질문 쿼리의 빈 파일'),
         ('`AGENTS.md`', 'AI가 지킬 공통 규칙. 「다 해 줘」처럼 정할 것을 넘기면 Codex가 되묻게 해 둔 것은 이 랩에서 연습하려고 둔 장치입니다'),
         ('`.env.example`', '스키마 초안을 그리는 LLM에 닿는 접속 값의 견본 — 스키마를 다시 뽑을 때만 씁니다'),
         ('`run.py`', '실행 파일. 명령은 모두 `python run.py`로 시작합니다'),
         ('`app/ui` · `app/utils`', '미리 만들어 둔 처리 코드 — 매핑 표로 쿼리를 만들고 그래프 DB에 넣는 코드도 여기 있습니다'),
         DL.EXTRA_LINE]
TRUST = DL.TRUST
LIMIT = DL.LIMIT


def steps():
    """실습 가이드 단계 — 두 반이 같다. 차례와 이름은 옛 틀 판 그대로다(영상 2-8). 실전반이 끝에 더하는 단계(unit_step)는 실전반에만 내는 가이드에 있다(extra_guide).
    Browser에서 이미 넣은 설비를 CREATE로 한 번 더 만들어 유일 제약 오류를 보고 MERGE로 바꿔 돌린 뒤 개수를 세던 과정(07 wn0407 ~ wn0411)과, 넣는 쿼리를 만드는 코드 자리를
    Codex에 물어 찾아가던 단계(wn0501 ~ wn0504 · 부탁 FIND)는 최종 대본에서 뺐다. 유일 제약과 MERGE는 「만든 쿼리」를 읽어 보고, 같은 것이 두 벌 생기지 않는 것은 끝 단계
    「다시 넣어 보기」의 「늘어난 것: 노드 0개 · 관계 0개」로 본다."""
    S = L.step
    return [
        S('폴더 열고 받은 것 보기', [
            'ZIP을 풀면 `graph-lab` 폴더와 이 가이드가 나옵니다. 여는 차례와 폴더의 짜임은 앞 실습과 같습니다. 이 폴더에는 스키마 초안 기능을 만들 때 만든 것과 그 기능이 낸 스키마가 함께 들어 있어, '
            '자료에서 스키마 초안을 거쳐 그래프까지 가는 프로그램 전체가 한 폴더에 남습니다.',
            '첫 명령은 넣을 스키마와 원자료 표의 열 이름을 보여 줍니다. 맨 윗줄은 지금 넣는 스키마가 어느 것인지 밝힙니다.'],
          'VS Code로 `graph-lab` 폴더를 열고, [터미널(Terminal)] → [새 터미널(New Terminal)]에서 이 명령을 실행하세요.',
          side=[L.table(*FILES)], run=[('python run.py', SHOWN['01'])], group='준비', care=TRUST,
          tip=['맨 위에 「넣는 스키마 data/model/」이 나오고, 스키마의 클래스 · 속성 · 관계와 원자료 표마다 열 이름이 나오면 됩니다.',
               '내가 만든 스키마 초안 기능으로 해 보려면, 받은 `app/features`의 네 파일(`draft_schema.py` · `criteria.md` · `questions.md` · `expected.csv`)을 다른 폴더에 따로 옮겨 두고 '
               '`ontology-lab`의 같은 네 파일을 넣고, 그 폴더의 `output/schema`를 이 폴더에 `output/schema`로 넣습니다. 그러면 명령마다 맨 윗줄에 「넣는 스키마 output/schema/」가 나오고, '
               '아래 단계의 이름은 내 스키마의 이름으로 바꿔 읽습니다.']),
        S('그래프 DB 켜기', [
            '이 폴더에서만 쓰는 그래프 DB를 켭니다. 터미널에는 「랩 DB」라고 나옵니다. Docker Desktop이 켜져 있어야 뜨고, 처음 한 번은 시간이 좀 걸립니다.',
            '명령이 끝나면 Neo4j Browser가 열립니다. 주소와 사용자 이름은 명령이 채워 두었으니 그대로 **Connect**를 누릅니다.'],
          'Docker Desktop을 켠 뒤, 터미널에서 이 명령을 실행하세요.', run=[('python run.py db', SHOWN['02'])],
          tip='「랩 DB 준비 완료」와 Neo4j Browser 주소가 나오고 Neo4j Browser가 열리면 됩니다. 주소의 끝 숫자는 컴퓨터마다 다릅니다. Neo4j Browser 창은 닫지 않고 둡니다.'),
        S('매핑 표 채우기', [
            '원자료 표의 어느 열이 스키마의 어느 클래스 · 속성 · 관계로 가는지 매핑 표에 정합니다. 넣는 쿼리는 미리 만들어 둔 코드가 이 표로 만듭니다. '
            '`mapping.csv`(매핑 표)는 비어 있고, 맨 위 안내에 열마다 무엇을 적는지 있습니다.',
            '새 대화를 열고 하려는 일부터 말합니다. 스키마와 매핑 표가 어디 있는지는 Codex가 `AGENTS.md`(AI가 지킬 공통 규칙)의 폴더 짜임을 보고 찾습니다. '
            '**식별자**는 스키마의 클래스 표에 이미 정해 두었으니 그대로 따르게 합니다. 두 표를 잇는 열은 **관계**로 가는데, 시작 쪽 열과 종료 쪽 열로 만든 값이 양쪽 노드의 식별자와 같은 꼴이어야 이어집니다.'],
          'Codex 새 대화를 열고 매핑 표를 채워 달라고 부탁한 뒤, 열 여럿으로 만든 식별자 줄만 스키마와 맞는지 보세요.',
          side=[L.file('app/features/mapping.csv', file_head(TEMPLATES['mapping.csv'], 9))], asks=(MAPPING,), ai=1, group='매핑과 넣기', care=LIMIT,
          tip='`mapping.csv`에 스키마의 클래스마다 식별자 줄, 속성마다 열 줄, 관계마다 시작 쪽 → 종료 쪽 줄이 있고, 열 여럿으로 만든 식별자와 관계 줄이 스키마와 같은 꼴이면 됩니다.'),
        S('식별자 한 줄 바꿔 넣어 보기', [
            '매핑 표의 판단 한 줄이 넣는 결과를 정하는지 봅니다. 지금 구성 요소 식별자는 설비코드와 구성요소 두 열로 만들었고, 그래프 DB는 아직 비어 있습니다.',
            '같은 대화에 이어, 구성 요소 식별자를 구성요소 열 하나로만 바꾸게 합니다. 그 식별자를 쓰는 관계 줄도 같은 꼴로 바꿉니다. 그대로 넣어 보고, **넣기 전 검증**이 무엇을 막았는지, '
            '구성 요소 원자료 몇 줄이 인스턴스 몇 개로 모였는지 봅니다. 왜 막혔는지 말해 본 뒤 매핑 표를 처음에 채운 대로 되돌리게 합니다.'],
          '바꾸게 하고 이 명령으로 넣어 본 뒤, 막힌 것을 보고 되돌려 달라고 하세요.', run=[(LOAD, SHOWN['04'])], asks=(ID_ONE, ID_BACK), ai=1,
          tip=['「넣기 전 검증 — 넣지 않았어요」에 카디널리티를 어긴 관계가 나오고, 실마리에 구성 요소 35줄이 인스턴스 10개로 모였다고 나오면 됩니다.',
               '되돌린 뒤 매핑 표의 구성 요소 식별자가 다시 설비코드와 구성요소 두 열이면 됩니다.']),
        S('넣고 들어간 것 보기', [
            '되돌린 매핑 표로 원자료를 그래프 DB에 넣고, 코드가 만든 쿼리와 그래프 DB가 돌려준 개수를 봅니다. 「넣기 전 검증」에서 원자료 몇 줄이 노드 · 관계 몇 개가 됐는지 봅니다. '
            '걸리면 화면의 말과 짚은 줄을 Codex에게 붙여 주고 무슨 일인지 묻습니다.',
            '「만든 쿼리」에서 클래스마다 식별자(id)에 거는 **유일 제약**과, 노드 · 관계를 **MERGE**로 넣는 쿼리를 읽어 봅니다.'],
          '터미널에서 이 명령을 실행하고, 맨 아래 「늘어난 것」까지 보세요.', run=[(LOAD, SHOWN['05'])],
          tip='「넣기 전 검증 — 통과」와 쿼리마다 Neo4j가 돌려준 개수, 「늘어난 것」이 나오면 됩니다.'),
        S('그래프 보고 MATCH · WHERE 쳐 보기', [
            '넣은 그래프를 Neo4j Browser에서 눈으로 보고, MATCH · RETURN · WHERE를 손으로 쳐서 패턴이 어떻게 노드와 관계를 찾는지 익힙니다.',
            '첫 번째 쿼리로 설비 하나에서 구성 요소와 센서로 이어진 모습을 그림으로 보고, 두 번째 쿼리에서는 조건(WHERE)을 걸어 결과 줄이 어떻게 달라지는지 봅니다. '
            '세 번째 쿼리는 화살표 방향을 거꾸로 적으면 무엇이 나오는지 봅니다.'],
          'Neo4j Browser 맨 위 입력칸에 쿼리를 하나씩 붙여 넣고 [Run]을 누르세요.', browser=[(q, '') for q in BROWSER], group='그래프에 묻기',
          tip='첫 번째 쿼리는 설비 하나에 구성 요소와 센서가 이어진 그림이, 두 번째는 한계가 적힌 센서만 한계 · 한계구분과 함께, 세 번째는 방향이 거꾸로라 결과가 없음(no records)이 나오면 됩니다.'),
        S('질문을 쿼리로 묻기', [
            '질문마다 쿼리를 받아 물어볼 값마다 그래프 DB에 묻고, 스키마 초안 기능을 만들 때 먼저 적어 둔 답안지와 비교합니다. `questions.cypher`(질문 쿼리)는 비어 있고, 맨 위 안내에 지킬 것 — '
            '이름 · 화살표 방향은 스키마 그대로, 설치일은 날짜끼리 비교하기 — 이 적혀 있습니다. `questions.md`에는 질문마다 실제로 물어볼 말이 두 줄씩, `expected.csv`(답안지)에는 그 답이, '
            '`data/model/paths.csv`에는 질문마다 답할 길이 있습니다.',
            '같은 대화에 이어 질문마다 쿼리를 하나씩 한 번에 받습니다. 1호기 · 4호기처럼 바뀌는 값은 쿼리 안에 그대로 써 넣지 않고 따로 받게 합니다. 명령은 질문마다 물어볼 값 두 개로 같은 쿼리를 보냅니다.'],
          'Codex에게 질문 쿼리를 부탁한 뒤, 이 명령으로 묻고 답안지와 나란히 보세요.', run=[('python run.py ask', SHOWN['07'])], asks=(QUERIES, CAUSE), ai=2,
          tip=['물어볼 값마다 「랩 DB」 쪽 줄이 가리키는 것이 왼쪽 답안지 줄과 같으면 됩니다. 글자나 차례가 달라도 가리키는 것이 같으면 됩니다.',
               '정답 보기의 두 번째 글은 답안지와 다른 줄이 나왔을 때만 보내고, 따옴표 안은 다르게 나온 질문의 물어볼 말로 바꿉니다. 쿼리 탓이면 쿼리를, 매핑 탓이면 매핑 표를, '
               '스키마 탓이면 이 폴더에 든 스키마 초안 기능의 기준(`criteria.md`)을 고칩니다.',
               '기준을 고쳤으면 `python run.py draft`로 스키마를 다시 뽑습니다 — 키를 넣는 법과 키가 없을 때의 길은 스키마 초안 기능을 만들 때와 같고, 그 뒤 명령의 맨 윗줄이 「넣는 스키마 output/schema/」로 바뀝니다. '
               '그다음 `python run.py clear`로 그래프 DB를 비우고 `python run.py load` · `python run.py ask`를 다시 실행합니다.']),
        S('다시 넣어 보기', [
            '보전팀이 원자료를 다시 보내오면 이 기능을 또 돌리게 됩니다. 같은 매핑 표로 한 번 더 넣어, 같은 것이 한 벌 더 생기는지 봅니다.'],
          '터미널에서 이 명령을 다시 실행하고 「늘어난 것」을 보세요.', run=[(LOAD, SHOWN['08'])],
          tip=['「늘어난 것: 노드 0개 · 관계 0개」가 나오면 됩니다. 왜 늘지 않는지 유일 제약과 MERGE로 말해 봅니다.',
               '**내 말로** 식별자를 어느 열로 만들었고 왜 그래야 서로 다른 대상이 합쳐지지 않는지, 틀이 만든 쿼리가 왜 MERGE와 유일 제약을 쓰는지, '
               '질문마다 쿼리가 어느 쪽에서 어느 쪽으로 따라갔는지 말해 봅니다. 이 폴더는 USB나 개인 클라우드에 따로 보관합니다.']),
    ]


SYSTEM = A.SYSTEM      # 계통 속성 이름 — 06-2 이어서 시험의 초안이 지은 이름(강사 참조 한 곳)


def unit_step():
    """실전반이 랩 끝에 더 하는 단계(코딩랩 「실전반 덧붙임」 — 실전반에만 내는 가이드) — 처음 받은 폴더의 extra/를 열고, 07의 대화에 이어 부탁 하나로
    넓힌 판을 제자리에 넣고 매핑 표에 계통 줄 · 냉각 계통 질문 쿼리를 받아 다시 넣고(계통 속성만 붙는다) 새 설비만 더한 뒤(함께 쓰는 설비 모델 · 부품은 그대로)
    질문 다섯 개를 묻는다. 내 스키마(이 폴더에서 다시 뽑은 output/schema/)로 해 왔으면 extra/model/은 쓰이지 않는다 — 넣는 스키마는 늘 그 폴더가 먼저다(run.py 머리말)."""
    return L.step('돌아가는 그래프에 새 설비 더하기', [
        f'처음 받은 폴더 맨 위 `{EXTRA}`에 이 단계에서 쓰는 것이 들어 있습니다. 보전팀이 나중에 따로 보낸 8호기({NEW_CODE}) 자료(`{DD.NEW_FOLDER}`)와, {DD.NEW_GROUP} 계통 질문까지 넣어 '
        '다시 뽑은 스키마 표 네 개(`model` — 구성 요소에 계통 속성이 더해져 있습니다), 다섯 번째 질문이 든 질문 목록(`questions.md`), 8호기 몫과 다섯 번째 질문의 답이 든 답안지(`expected.csv`)입니다.',
        f'앞 단계의 Codex 대화에 이어 부탁 하나로, 지금 쓰는 스키마 · 질문 목록 · 답안지를 `{EXTRA}`의 넓힌 판으로 바꾸고, 스키마에 새로 생긴 계통 속성을 매핑 표에 한 줄 더하고, '
        f'{DD.NEW_GROUP} 계통 질문의 쿼리를 받습니다. 대화가 없으면 새 대화로 보내도 됩니다 — 정한 것은 매핑 표와 질문 쿼리 파일에 남아 있습니다. 그래프에 넣는 명령은 내 터미널에서 합니다.',
        '그다음 다시 넣어 노드와 관계는 늘지 않고 구성 요소에 계통 속성만 붙는지 봅니다. 이어서 그래프 DB를 비우지 않고 새 설비만 더합니다. 8호기는 4호기와 설비 모델이 같으니, '
        '함께 쓰는 설비 모델 · 부품 노드가 두 벌 생기지 않는지 개수로 본 뒤, 질문 다섯 개를 다시 묻습니다.'],
        f'탐색기에서 `{EXTRA}` 폴더를 펼쳐 본 뒤, Codex에게 부탁하고 세 명령을 차례로 실행하세요.',
        run=[(LOAD, SHOWN['09a']), ('python run.py add', SHOWN['09b']), ('python run.py ask', SHOWN['09c'])], asks=(UNIT_Q5,), ai=1, group='추가 단계',
        tip=[f'첫 명령에서 「넣기 전 검증 — 통과」와 「늘어난 것: 노드 0개 · 관계 0개」가 나오고, 「만든 쿼리」의 Component 쿼리 SET 줄에 `{SYSTEM}`이 더해지면 됩니다. '
             f'매핑 표를 고치기 전에 넣으면 「Component.{SYSTEM}: 필수 속성인데 어느 열에서 값이 오는지 적은 줄이 없어요」로 넣지 않고 멈춥니다.',
             f'두 번째 명령에서 설비 · 구성 요소 · 센서만 늘고 설비 모델 · 부품은 그대로, 세 번째 명령에서 질문 다섯 개 모두 {NEW_CODE} 줄까지 답안지와 같은 것을 가리키면 됩니다.',
             f'내 스키마로 해 왔다면 — 명령마다 맨 윗줄이 「넣는 스키마 output/schema/」이면 — `{EXTRA}/model`의 스키마 대신, `ontology-lab`에서 새 질문까지 넣어 다시 뽑은 '
             '`output/schema`를 이 폴더의 `output/schema`로 바꿔 넣고, 질문 목록 · 답안지도 그 폴더의 `questions.md` · `expected.csv`로 바꿉니다.',
             '**내 말로** 스키마가 넓어졌을 때 매핑 표에서 무엇만 더했는지, 그 뒤 8호기는 매핑 표를 고치지 않고 들어간 까닭과, 함께 쓰는 노드가 두 벌 생기지 않은 까닭을 말해 봅니다.'])


EXTRA_LEAD = '2-8 실습을 마친 뒤 이어 하는 추가 단계입니다. 돌아가는 그래프를 비우지 않고, 새 질문까지 넣어 넓힌 스키마와 나중에 받은 설비를 더해 봅니다.'
EXTRA_READY = (f'2-8 실습(1~8단계)을 마친 `graph-lab` 폴더가 필요합니다. 그래프 DB에 2-8에서 넣은 그래프가 들어 있고 질문 네 개의 답이 답안지와 같은 상태에서 이어 합니다. '
               f'추가 단계의 자료는 그 폴더 맨 위 `{EXTRA}`에 처음부터 들어 있습니다.')


def extra_files():
    """랩 맨 위 extra/에 두는 것 {랩 폴더 안 경로: 글} — 실전반 실습 ZIP에만 든다(build가 쓴다). 넓힌 판은 06-2 강사 판(shipped_06_2)의 실전반 판에서 온다:
    스키마 표는 넷 다(학생이 「다시 뽑은 스키마」 한 벌로 보고 그대로 바꿔 넣게), 앱 파일은 공통 판과 달라지는 질문 목록 · 답안지만 — 그 둘이 아닌 것이 달라지면 멈춘다."""
    common, wider = A.shipped_06_2(False), A.shipped_06_2(True)
    files = {f'{EXTRA}/model/{path.removeprefix("data/model/")}': text for path, text in wider.items() if path.startswith('data/model/')}
    changed = {path for path, text in wider.items() if path.startswith('app/features/') and common.get(path) != text}
    if changed != {'app/features/questions.md', 'app/features/expected.csv'}:
        raise ValueError(f'넓힌 판에서 달라지는 앱 파일이 질문 목록 · 답안지가 아닙니다: {sorted(changed)} — extra/에 둘 것을 다시 정합니다.')
    files |= {f'{EXTRA}/{path.removeprefix("app/features/")}': wider[path] for path in sorted(changed)}
    files |= {f'{DL.EXTRA}/{name}': text for name, text in DD.new_unit_texts().items()}
    return dict(sorted(files.items()))


def extra_guide():
    """실전반에만 따로 내는 가이드 → (HTML, 단계). 단계 번호는 실습 가이드의 마지막 단계 다음부터 센다(9)."""
    more = [unit_step()]
    return L.page(NO, NAME + ' — 추가 단계', EXTRA_LEAD, EXTRA_READY, more, start=len(steps()) + 1), more


def new_unit_source():
    """add 명령(제공 코드 graph_new_unit.py)이 읽는 자리가 생성기가 새 설비 자료를 두는 자리(extra/new_unit)와 같은지 보고 그 코드를 돌려준다."""
    code = DL.provided('graph_new_unit.py')
    place = f"DATA.parent / '{DD.EXTRA_FOLDER}' / '{DD.NEW_FOLDER}'"
    if code.count(place) != 1:
        raise ValueError(f'session2_feature/graph_new_unit.py가 새 설비 자료를 {place}에서 읽지 않습니다 — 생성기가 두는 자리({DL.EXTRA})와 맞춥니다.')
    return code


RULES = DB_RULE + '\n' + model_rule('`python run.py draft`')      # 두 반 공통 랩별 줄 — 실전반 판은 그 뒤에 extra 줄(DL.EXTRA_RULE)


def add_line():
    """run.py 맨 위 명령 설명에서 추가 단계에서만 치는 `python run.py add`의 줄(줄바꿈까지)."""
    found = [line for line in DL.provided('run_graph.py').splitlines(keepends=True) if line.startswith('python run.py add ')]
    if len(found) != 1:
        raise ValueError(f'session2_feature/run_graph.py 맨 위 설명에 `python run.py add` 줄이 {len(found)}개입니다(하나여야 실전반 몫으로 뺄 수 있다).')
    return found[0]


def share():
    """실전반 몫(project_layout.Share) — extra/ 밖에서는 규칙 파일의 extra 줄, 가이드 폴더 표의 extra 줄, 추가 단계에서만 치는 add의 명령 설명 줄과
    그 코드(actions.py 끝에 붙인 graph_new_unit.py — COMMANDS['add']까지). 통합반 판은 이것을 뺀 판이라 `python run.py add`가 없다."""
    return Share(pieces={'AGENTS.md': (rules_piece(RULES, DL.EXTRA_RULE),), GUIDE: (L.row(*DL.EXTRA_LINE),),
                         'run.py': (add_line(),), 'app/utils/actions.py': (new_unit_source(),)})


def build(folder):
    """실전반 판 학생 폴더 하나를 쓴다 — 추가 단계의 자료가 맨 위 extra/에 들고 add 명령이 있다(그 단계의 가이드는 extra_guide로 따로 낸다).
    통합반 판은 이 폴더에서 share()를 뺀다."""
    folder = Path(folder)
    DD.write(folder / 'data')
    for path, text in A.shipped_06_2(False).items():
        F.write(folder / path, text)
    for name, text in TEMPLATES.items():
        F.write(folder / 'app/features' / name, text)
    for path, text in extra_files().items():
        F.write(folder / path, text)
    DL.write_common(folder)
    for name in ('mapping.py', 'graphlab.py'):
        F.write(folder / 'app/utils' / name, DL.provided(name))
    F.write(folder / 'app/utils/actions.py', DL.provided('graph_actions.py') + new_unit_source())      # add는 실전반 몫(share) — extra/new_unit/이 없으면 멈춘다
    F.write(folder / 'app/ui/show.py', DL.provided('show.py'))
    F.write(folder / 'app/utils/db.py', GP.renamed(GP.db_source(), DB_TERMS))
    F.write(folder / 'run.py', DL.run_source('run_graph.py'))
    write_metadata(folder, TITLE, PURPOSE, extra_rules=join_rules(RULES, DL.EXTRA_RULE), readme_file=False)
    lab_steps = steps()
    F.write_guide(folder, L.page(NO, NAME, LEAD, READY, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': TITLE, 'kind': 'graph-v4'}, lab_steps
