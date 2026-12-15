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
- AGENTS.md: 공통 다섯 + 랩 DB 줄(project_layout.DB_RULE) + 수업 모델 줄(project_layout.model_rule) + extra 줄(session2_design_lab.EXTRA_RULE).
- 실전반(코딩랩 「실전반 덧붙임」): 두 반이 바이트까지 같은 실습 ZIP 한 벌을 받는다(`python run.py add`도 두 반 공통 코드 — extra/new_unit/이 없으면 그 까닭을 대며 멈춘다).
  실전반이 랩 끝에 더 하는 단계의 자료는 그 ZIP 안 랩 맨 위 extra/에 든다(extra_files) — 보전팀이 나중에 보낸 8호기 자료(extra/new_unit/)와, 06-2 이어서
  새 질문까지 넣어 넓힌 판(extra/model/의 스키마 표 넷 — 구성 요소의 계통 속성 system · 다섯 번째 질문의 길, extra/questions.md, 8호기 몫 · 다섯 번째 질문의 답이 든
  extra/expected.csv). 그 단계의 가이드(09절)는 실전반에만 따로 낸다(extra_guide). 09절에서 extra 폴더를 열고, 07의 Codex 대화에 이어 부탁 하나로 넓힌 판을
  제자리(data/model/ · app/features/)에 넣고 매핑 표에 계통 줄 · 냉각 계통 질문 쿼리를 받아 load(계통 속성만 붙음) → add(8호기만 늚) → ask(질문 다섯 개)를 한다.
  자리가 data/ · app/ 밖인 까닭: 다섯 번째 질문과 8호기 답을 처음부터 app/features/에 품은 판은 공통 07의 ask에서 「답안지에는 있는데 쿼리가 없는 질문: 5」와
  8호기 빈 줄이 나와 공통 영상에 실전반 말이 섞였고, 8호기 표를 data/ 아래에 둔 판은 공통 단계 코드가 그 표까지 읽었다(코딩랩 물음 5).
"""
from pathlib import Path

import data_session2_design as DD
import lab_frame as F
import session2_design_lab as DL
import session2_graph_project as GP
import session2_project_guides as G
import session2_requests as R
from project_layout import DB_RULE, model_rule, write_metadata
from reference import session2_feature_answers as A

TITLE = '스키마대로 원자료를 그래프 DB에 넣는 기능 만들기'      # 이론 덱 66장 간지와 같은 글자(공통 C-9 — 이론 세션이 정함, 2026-12-09)
PURPOSE = ('스키마 초안 기능이 낸 온톨로지 스키마대로, 표로 된 원자료를 이 폴더 전용 그래프 DB(랩 DB)에 넣는 기능을 만듭니다. 온톨로지 → 에이전트 → 프로세스 가운데 첫 단계입니다. '
           '원자료 표의 어느 열이 스키마의 어느 클래스 · 속성 · 관계로 가는지 매핑 표에 정하면, 미리 만들어 둔 틀이 그 표로 유일 제약과 MERGE 쿼리를 만들어 넣습니다. '
           '넣은 뒤 보전팀 질문을 Cypher 쿼리로 물어, 스키마 초안 기능을 만들 때 먼저 적어 둔 답안지와 비교합니다.')
TEMPLATES = {'mapping.csv': A.MAPPING_HEAD + '\n대상,원자료_표,원자료_열,까닭\n', 'questions.cypher': A.QUERIES_HEAD + '\n'}
DB_TERMS = [('새 DB는 비어 있으니, 저장해 둔 적재 · 수정 파일을 같은 순서로 다시 실행하세요.', '새 DB는 비어 있으니 python run.py load로 다시 넣습니다.'),
            ('새로 만든 랩 DB라 비어 있습니다. 적재부터 다시 실행하세요.', '새로 만든 랩 DB라 비어 있습니다. python run.py load로 넣습니다.')]
# 학생이 읽는 글에는 영상 번호(「06-2」)를 쓰지 않는다 — 학생은 그 번호를 본 적이 없다(클래스룸 · 유튜브 이름은 「N-M」과 랩 이름). 앞 랩은 하는 일로 부른다.
FILES = [('`data/`', '보전팀이 보낸 원자료(스키마 초안 기능을 만들 때와 같은 표 넷과 현장 메모)'),
         ('`data/model/`', '받은 온톨로지 스키마 — 스키마 초안 기능이 낸 스키마 표 넷(`classes.csv` · `properties.csv` · `relations.csv` · `paths.csv`)'),
         ('`app/features/`', '스키마 초안 기능을 만들 때 만든 것(스키마 초안 기능 · 기준 · 질문 목록 · 답안지)과, Codex와 함께 채울 매핑 표 · 질문 쿼리의 빈 파일'),
         ('`AGENTS.md`', 'AI가 지킬 공통 규칙. 「다 해 줘」처럼 정할 것을 넘기면 Codex가 되묻게 해 둔 것은 연습을 위한 장치다'),
         ('`.env.example`', '스키마 초안을 그리는 LLM에 닿는 접속 값(접속 주소 · 키 · 모델 이름)의 틀 — 스키마를 다시 뽑을 때만 쓴다. 키를 넣는 법은 스키마 초안 기능을 만들 때와 같다'),
         ('`run.py`', '실행 파일. 명령은 모두 `python run.py`로 시작한다'),
         ('`app/ui/` · `app/utils/`', '미리 만들어 둔 처리 코드 — 매핑 표로 쿼리를 만들고 랩 DB에 넣는 틀도 여기 있다'),
         DL.EXTRA_LINE]
EXTRA = DD.EXTRA_FOLDER

# ───────────── 부탁 글 — 강사가 07 영상에서 보내는 글(「정답 보기」에 그대로) ─────────────
# 사람이 옆 사람에게 말하듯 쓴다(영상_실습 V-13): 새 대화의 첫 부탁은 하려는 일과 사정을 먼저 말하고, 학생이 그 자리까지 화면에서 보거나 강사에게 들은 것만 딛는다.
# 영상 번호(「06-2 스키마」), 학생에게 하는 괄호 풀이(「칸(열)」), 수업 진행 말(「볼 차례야」 · 「뭐가 문제인지 봤어」), 사람이 쓰지 않는 동사(쿼리 · 식별자를 「짓다」 · 「견주다」)를
# 넣은 v122 판을 본 사용자가 「요청문이 너무 어색했음」이라고 했다(2026-12-09).
# ID_ONE은 구성 요소를 가리키는 관계 줄들을 「빠짐없이」 바꾸라고 밝힌다 — v123 시험(통합반)에서 「관계 줄에서 … 쪽도」만 쓴 판은 Codex가 USES_PART 줄을 빠뜨려 카디널리티가 아니라 식별자 꼴에서 먼저 막혔다.
# MAPPING · ID_ONE · ID_BACK · QUERIES는 2026-12-11 대본 윤문 때 Fable이 대본과 함께 다듬은 판과 글자까지 같다 — 말만 바뀐 글이라 시험을 다시 보내지 않았다(v125 시험은 그 앞 글).
# UNIT_Q5는 실전반이 랩 끝에 더 하는 단계의 부탁이다 — 07의 대화에 이어, extra 폴더에 온 넓힌 판(스키마 · 질문 목록 · 답안지)을 지금 쓰는 자리에 넣게 하고,
# 그 때문에 매핑 표에 계통 줄 하나와 냉각 계통 질문 쿼리가 필요하다는 사정을 말한다. extra 짜임으로 옮기며(2026-12-15) 학생이 덧붙임 ZIP을 덮어 풀던 일을
# 이 부탁의 첫 할 일로 옮기고, 설정 말(「보전팀이 그래프를 계속 쓰고 있어서」)을 빼고 「다섯째」를 「다섯 번째」로 고쳤다. 앞 판(Fable이 한 번 다듬은 판 —
# 작업 폴더 판정/07덧_윤문/결과_부탁글.md, 시험 v129)과 Codex가 할 일이 달라졌으니 ③ 시험을 다시 보낸다. 「바꿔 줘」는 규칙 파일의 「받은 원자료(data/)는
# 고치지 않는다」와 부딪힐 수 있어 ③에서 Codex가 data/model/을 바꾸는지 본다.
# 「답안지랑 비교할 수 있게」는 그 말이 없던 첫 시험(작업 폴더 판정/그래프가이드부탁_v128a_덧붙임_첫글)에서 Codex가 질문 5 쿼리를 질문 글대로 구성 요소 · 재는 것만 돌려받게 짜,
# 답안지의 센서 태그 칸과 줄마다 어긋나 보였기 때문에 넣었다(07의 질문 넷은 답안지 칸대로 짰다).
MAPPING = R.ask('이 폴더에 있는 스키마대로 원자료를 그래프 DB에 넣으려고 해. 넣는 쿼리는 폴더에 있는 코드가 매핑 표를 보고 만들어 주니까, 정할 건 매핑 표뿐이야. '
                '스키마의 클래스, 속성, 관계마다 값을 원자료 테이블의 어느 열에서 가져올지 매핑 표에 채워 줘. '
                '식별자는 스키마에 이미 정해져 있으니까, 거기 적힌 대로 해 줘. '
                '다 채우면, 식별자를 두 열 이상 이어서 만든 줄만 왜 그렇게 했는지 알려 줘. 그 줄은 내가 스키마랑 맞는지 직접 볼게.',
                [('매핑 표를 보고 만들어 주니까', '넣는 쿼리는 미리 들어 있는 틀이 이 표로 만듭니다. 값이 어느 열에서 오는지만 정하면 되고, 자료가 바뀌어도 이 표만 고치면 됩니다'),
                 ('적힌 대로 해 줘', '무엇으로 같은 대상을 알아볼지는 스키마에 이미 정해져 있습니다. 여기서 다시 고르면 그 판단이 흔들립니다'),
                 ('그 줄은 내가 스키마랑 맞는지 직접 볼게','열 두 개를 이은 식별자가 틀리면 서로 다른 대상이 하나로 합쳐집니다. 판단이 든 그 줄만 골라 내가 봅니다')],
                note='새 대화를 열고 보냅니다.')
ID_ONE = R.ask('구성 요소 식별자를 이름만으로 만들면 넣을 때 어떻게 되는지 직접 보고 싶어. '
               '매핑 표에서 구성 요소 식별자를 설비코드랑 구성요소 두 열 대신 구성요소 열 하나로만 바꿔 줘. '
               '구성 요소를 가리키는 관계 줄도, 구성 요소 쪽을 빠짐없이 같은 열로 바꿔 줘. 다른 줄은 그대로 둬.',
               [('구성요소 열 하나로만', '설비마다 같은 이름의 구성 요소가 있어서 스키마는 설비 코드와 함께 알아보게 했습니다. 그 판단을 빼면 넣는 결과가 어떻게 달라지는지 봅니다'),
                ('빠짐없이 같은 열로 바꿔 줘', '관계는 양쪽 노드를 식별자로 찾아 잇습니다. 한 군데라도 남으면 이을 노드를 못 찾아 다른 데서 먼저 막힙니다'),
                ('다른 줄은 그대로 둬', '한 번에 한 가지만 바꿔야 결과가 무엇 때문에 달라졌는지 압니다')],
               note='매핑 표를 채운 대화에 이어 보냅니다.')
ID_BACK = R.ask('넣기 전 검증에서 막히는 거 확인했어. 매핑 표를 방금 바꾸기 전으로 되돌려 줘.',
                [('바꾸기 전으로', '스키마에 적힌 대로 설비 코드와 함께 알아보는 매핑 표로 돌아가 넣습니다')],
                note='넣기 전 검증이 막은 것을 본 뒤 보냅니다.')
QUERIES = R.ask('이제 그래프가 보전팀 질문에 맞게 답하는지 확인하려고 해. 질문 목록의 질문마다 그래프에 물어볼 Cypher 쿼리를 하나씩 써 줘. '
                '같은 질문을 1호기, 4호기처럼 값만 바꿔서 두 번씩 물을 거라, 바뀌는 값은 쿼리에 직접 써 넣지 말고 따로 받게 해 줘. '
                '쿼리마다 어디서 출발해서 어디로 따라가는지도 쿼리 위에 한 줄씩 적어 줘.',
                [('바뀌는 값은 쿼리에 직접 써 넣지 말고 따로 받게','질문 목록의 질문마다 실제로 물어볼 말이 두 줄씩 붙어 있습니다. 같은 쿼리에 바뀌는 값만 넣어 두 번 묻습니다'),
                 ('어디서 출발해서 어디로 따라가는지', '그래프 DB는 관계를 그은 방향대로 따라갑니다. 쿼리가 어느 길로 가는지 알아야 답이 다를 때 어디를 볼지 압니다')])
CAUSE = R.ask('그래프에 "1호기에는 어느 구성 요소에 어떤 센서가 붙어 있어?"라고 물어봤더니 답이 답안지와 달라. 쿼리를 잘못 짰을 수도 있고, 매핑 표를 잘못 채웠을 수도, 스키마가 모자랄 수도, 답안지를 잘못 적었을 수도 있어. '
              '어디가 문제냐에 따라 고칠 곳이 다르니까, 원자료 테이블의 행을 직접 보면서 어디 탓인지부터 알려 줘. 고치는 건 그다음에 할게.',
              [('어디 탓인지부터', '쿼리 탓이면 쿼리를, 매핑 탓이면 매핑 표를, 스키마 탓이면 스키마 초안 기능의 기준을 고칩니다'),
               ('고치는 건 그다음에 할게', '원인을 모른 채 고치면 다른 데가 틀어집니다')],
              note='다른 줄이 나왔을 때만 보냅니다. 따옴표 안은 다르게 나온 질문의 실제로 물어볼 말로 바꿉니다.')
NEW_CODE = DD.NEW_UNIT['설비코드']
UNIT_Q5 = R.ask(f'{EXTRA} 폴더에 {DD.NEW_GROUP} 계통 질문까지 넣어서 다시 뽑은 스키마랑 질문 목록, 답안지가 와 있어. 지금 쓰고 있는 스키마, 질문 목록, 답안지를 이걸로 바꿔 줘. '
                '바꾸면 구성 요소에 계통 속성이 새로 생기니까, 매핑 표에 계통 줄만 하나 더해 줘. '
                f'그리고 질문 목록에 다섯 번째로 들어온 {DD.NEW_GROUP} 계통 질문을 물어볼 쿼리도 질문 쿼리 파일에 더해 줘. 다른 질문처럼 답안지랑 비교할 수 있게 써 주면 돼. '
                f'어느 구성 요소가 {DD.NEW_GROUP} 계통인지는 그 계통 속성에 적혀 있어. 그래프에 넣는 건 내가 터미널에서 할게. '
                f'이게 끝나면 {EXTRA} 폴더에 같이 온 8호기({NEW_CODE}) 자료를 더할 거야. 8호기 자료는 원래 테이블이랑 열이 똑같아서 매핑 표도 이대로 쓸 거야.',
                [('이걸로 바꿔 줘', f'{EXTRA} 폴더에 온 파일은 프로그램이 읽지 않습니다. 지금 쓰는 스키마 · 질문 목록 · 답안지 자리에 넣어야 넣기와 묻기가 새 판을 씁니다'),
                 ('매핑 표에 계통 줄만 하나 더해 줘', '스키마에 생긴 속성은 매핑 표에 어느 열에서 오는지 적혀야 넣기 전 검증을 통과합니다. 이미 정한 줄은 그대로 두라고 그 한 줄로 좁힙니다'),
                 ('답안지랑 비교할 수 있게', 'ask는 쿼리가 돌려준 줄을 답안지 줄 옆에 나란히 보입니다. 답안지에 적은 칸을 돌려받아야 줄마다 같은지 바로 보입니다'),
                 ('계통 속성에 적혀 있어', f'이름으로 짐작하면 수냉 열교환기처럼 이름에 쿨러가 없는 구성 요소를 놓칩니다. {DD.NEW_GROUP} 계통 질문을 더할 때 스키마에 생긴 그 속성으로 거릅니다'),
                 ('그래프에 넣는 건 내가 터미널에서 할게', 'Codex가 명령을 돌리는 자리에서는 Docker로 켠 랩 DB에 닿지 못해 그 명령이 실패합니다. 위험해서가 아니라 닿지 못해서, 넣는 명령은 내 터미널에서 돌립니다'),
                 ('매핑 표도 이대로 쓸 거야', '8호기 자료는 원래 받은 테이블과 열이 같아서 같은 매핑 표로 들어갑니다. 미리 알려야 Codex가 새 설비용 매핑을 따로 만들지 않습니다')],
                note='앞 단계에서 하던 Codex 대화에 이어 보냅니다. 대화가 없으면 새 대화로 보내도 됩니다 — 정한 것은 매핑 표와 질문 쿼리 파일에 남아 있습니다.')


# ───────────── 가이드 단계 ─────────────
def CYPHER(text):
    return F.block('cypher', text)


MINE =('<details><summary>내가 만든 스키마 초안 기능으로 해 보려면</summary>'
        + G.paragraph('받은 `app/features/`의 네 파일(`draft_schema.py` · `criteria.md` · `questions.md` · `expected.csv`)을 다른 폴더에 따로 옮겨 두고, 스키마 초안 기능을 만든 폴더(`ontology-lab`)의 같은 네 파일을 이 폴더 `app/features/`에 넣습니다. '
                      '그 폴더의 `output/schema/`는 이 폴더에 `output/schema/`로 넣습니다. 그러면 명령마다 맨 위 줄에 「넣는 스키마 output/schema/」가 나오고, 아래 단계의 이름은 내 스키마의 이름으로 바꿔 읽습니다.')
        + '</details>')


def steps():
    S = G.section
    out = [
        S('폴더 열고 받은 것 보기', [G.plan(
            '받은 랩 폴더를 VS Code로 열고, 받은 스키마와 넣을 원자료의 열을 본다.',
            ['여는 차례는 앞 랩과 같다', ('랩 폴더 안은 이렇게 짜여 있다', [f'{n} — {w}' for n, w in FILES])],
            ['VS Code에서 **파일(File) → 폴더 열기(Open Folder)**로 안쪽 `graph-lab` 폴더를 연다. ' + G.TRUST,
             '**터미널(Terminal) → 새 터미널(New Terminal)**을 열고 아래 명령으로 넣을 스키마와 원자료 표의 열을 보자'], ai=False)],
          lead=MINE, cmd='python run.py',
          check=G.ok('맨 위에 「넣는 스키마 data/model/」이 나오고, 스키마의 클래스 · 속성 · 관계와 원자료 표마다 열 이름이 나오면 됩니다.'), ai=0),
        S('랩 DB 켜기', [G.plan(
            '이 폴더 전용 그래프 DB(랩 DB)를 켜고 Neo4j Browser를 연다.',
            ['Docker Desktop이 켜져 있어야 랩 DB가 뜬다'],
            ['아래 명령으로 랩 DB를 켜자. Neo4j Browser가 열리면 주소 그대로 **Connect**를 누른다'], ai=False)],
          cmd='python run.py db',
          check=G.ok('「랩 DB 준비 완료」와 Browser 주소가 나오고 Neo4j Browser가 열리면 됩니다. Browser 창은 닫지 않고 둡니다.'), ai=0),
        S('매핑 표 채우기', [G.plan(
            '원자료 표의 어느 열이 스키마의 어느 클래스 · 속성 · 관계로 가는지 매핑 표에 정한다. 넣는 쿼리는 틀이 이 표로 만든다.',
            ['`mapping.csv`(매핑 표)는 비어 있다. 맨 위 줄에 열마다 무엇을 적는지 있다', G.CODEX_PLACE],
            ['새 대화를 열고 하려는 일부터 말하자. 스키마와 매핑 표가 어디 있는지는 Codex가 규칙 파일의 폴더 짜임을 보고 찾는다',
             '**식별자**는 스키마의 클래스 표에 이미 정해 두었다 — 그 식별자를 원자료의 어느 열로 만드나?',
             '두 표를 잇는 열은 **관계**로 — 시작 쪽 열과 종료 쪽 열로 만든 값이 양쪽 노드의 식별자와 같은 꼴인가?',
             '답이 오면 매핑 표를 열어 Codex가 짚은 줄이 스키마와 맞는지 보자'])],
          asks=(MAPPING,), check=G.ok('`mapping.csv`에 스키마의 클래스마다 식별자 줄, 속성마다 열 줄, 관계마다 시작 쪽 → 종료 쪽 줄이 있고, 열 여럿으로 만든 식별자와 관계 줄이 스키마와 같은 꼴이면 됩니다.'), ai=1),
        S('식별자 한 줄 바꿔 넣어 보기', [G.plan(
            '매핑 표의 판단 한 줄이 넣는 결과를 정하는지 본다. 구성 요소 식별자를 열 하나로만 바꿔 넣어 보고, 넣기 전 검증이 무엇을 막는지 본 뒤 되돌린다.',
            ['매핑 표가 있다 — 구성 요소 식별자는 설비코드와 구성요소 두 열로 만들었다', '랩 DB는 비어 있다'],
            ['구성 요소 식별자를 구성요소 열 하나로만 바꿔 달라고 하자 — 그 식별자를 쓰는 관계 줄도 같은 꼴로',
             '아래 명령으로 넣어 보자. **넣기 전 검증**은 무엇을 막았고, 구성 요소 원자료 몇 줄이 인스턴스 몇 개로 모였나?',
             '왜 막혔는지 말해 본 뒤, 매핑 표를 바꾸기 전으로 되돌려 달라고 하자'])],
          asks=(ID_ONE, ID_BACK), cmd='python run.py load',
          check=G.ok('「넣기 전 검증 — 넣지 않았어요」에 카디널리티를 어긴 관계가 나오고, 실마리에 구성 요소 35줄이 인스턴스 10개로 모였다고 나오면 됩니다. '
                     '되돌린 뒤 매핑 표의 구성 요소 식별자가 다시 설비코드와 구성요소 두 열이면 됩니다.'), ai=1),
        # Browser에서 이미 넣은 설비를 CREATE로 한 번 더 만들어 유일 제약 오류를 보고 MERGE로 바꿔 돌린 뒤 개수를 세던 과정(07 wn0407 ~ wn0411)과,
        # 넣는 쿼리를 만드는 코드 자리를 Codex에 물어 찾아가던 단계(wn0501 ~ wn0504 · 부탁 FIND)는 최종 대본에서 뺐다. 유일 제약과 MERGE는 「만든 쿼리」를 읽어 보고,
        # 같은 것이 두 벌 생기지 않는 것은 끝 단계 「다시 넣어 보기」의 「늘어난 것: 노드 0개 · 관계 0개」로 본다.
        S('넣고 들어간 것 보기', [G.plan(
            '매핑 표대로 원자료를 랩 DB에 넣고, 틀이 만든 쿼리와 랩 DB가 돌려준 개수를 본다.',
            ['매핑 표가 있다', '랩 DB는 비어 있다'],
            ['아래 명령의 「넣기 전 검증」에서 원자료 몇 줄이 노드 · 연결 몇 개가 됐는지 보자. 걸리면 화면의 말과 짚은 줄을 Codex에게 붙여 주고 무슨 일인지 묻자',
             '「만든 쿼리」에서 클래스마다 식별자(id)에 거는 **유일 제약**과, 노드 · 연결을 **MERGE**로 넣는 쿼리를 읽어 보자'], ai=False)],
          cmd='python run.py load',
          check=G.ok('「넣기 전 검증 — 통과」와 쿼리마다 Neo4j가 돌려준 개수, 「늘어난 것」이 나오면 됩니다.'), ai=0),
        S('그래프 보고 MATCH · WHERE 쳐 보기', [G.plan(
            '넣은 그래프를 Browser에서 눈으로 보고, MATCH · RETURN · WHERE를 손으로 쳐서 패턴이 어떻게 노드와 관계를 찾는지 익힌다.',
            ['그래프가 들어 있다'],
            ['설비 하나에서 구성 요소와 센서로 이어진 모습을 그림으로 보자', '조건(WHERE)을 바꿔 가며 결과 줄이 어떻게 달라지는지 보자',
             '화살표 방향을 거꾸로 적으면 무엇이 나오는지 보자'], ai=False)],
          extra=CYPHER("MATCH (a:Asset {code: 'HYD-01'})-[r1:HAS_COMPONENT]->(c:Component)-[r2:MONITORED_BY]->(s:Sensor) RETURN a, r1, c, r2, s")
          + CYPHER('MATCH (s:Sensor) WHERE s.limit IS NOT NULL RETURN s.id, s.limit, s.limitType')
          + CYPHER("MATCH (c:Component)-[:HAS_COMPONENT]->(a:Asset {code: 'HYD-01'}) RETURN c"),
          check=G.ok('첫 쿼리는 설비 하나에 구성 요소와 센서가 이어진 그림이, 둘째는 한계가 적힌 센서만 한계 · 한계구분과 함께, 셋째는 방향이 거꾸로라 결과가 없음(no records)이 나오면 됩니다.'), ai=0),
        S('질문을 쿼리로 묻기', [G.plan(
            '질문마다 쿼리를 받아 물을 값마다 랩 DB에 묻고, 스키마 초안 기능을 만들 때 먼저 적어 둔 답안지와 비교한다.',
            ['`questions.cypher`(질문 쿼리)는 비어 있고, 맨 윗줄에 지킬 것(이름 · 화살표 방향은 스키마 그대로, 설치일은 날짜끼리 비교하기)이 적혀 있다', '`questions.md`(질문 목록)에 질문마다 실제로 물어볼 말이 두 줄씩 붙어 있고, `expected.csv`(답안지)에 그 답이 있다(스키마 초안 기능을 만들 때 적어 둔 것)', '`data/model/paths.csv`에 질문마다 답할 길이 있다'],
            ['질문마다 쿼리를 하나씩 한 번에 받자 — 1호기 · 4호기처럼 바뀌는 값은 쿼리 안에 그대로 써 넣지 않고 따로 받는다',
             '아래 명령으로 묻자. 질문마다 물을 값 둘로 같은 쿼리를 보낸다. 글자나 차례가 달라도 가리키는 것이 같으면 된다',
             '다른 줄이 있으면 어디 탓인지 원자료 줄을 보며 가려 달라고 하자. 쿼리 탓이면 쿼리를, 매핑 탓이면 매핑 표를, 스키마 탓이면 이 폴더에 든 스키마 초안 기능의 기준을 고친다'])],
          asks=(QUERIES, CAUSE), cmd='python run.py ask',
          check=G.ok('질문마다 물을 값마다 랩 DB가 돌려준 줄이 가리키는 것이 답안지와 같으면 됩니다.'),
          recovery=[('python run.py draft', G.ok('스키마 탓일 때만 — 기준(`criteria.md`)을 고친 뒤 실행합니다. 키를 넣는 법과 키가 없을 때의 길은 스키마 초안 기능을 만들 때와 같습니다. 그 뒤 명령의 맨 위 줄이 「넣는 스키마 output/schema/」로 바뀝니다.')),
                    ('python run.py clear', G.ok('랩 DB의 노드와 관계를 모두 지워 「줄어든 것」에 지운 노드 · 관계 수가 나오면 됩니다.')),
                    ('python run.py load', G.ok('고친 매핑 표나 다시 뽑은 스키마로 「넣기 전 검증 — 통과」가 나오면 됩니다.')),
                    ('python run.py ask', G.ok('다르던 질문의 줄이 답안지와 같은 것을 가리키면 됩니다.'))], ai=2),
        G.closing(S('다시 넣어 보기', [G.plan(
            '같은 매핑 표로 한 번 더 넣어, 같은 것이 한 벌 더 생기는지 본다.',
            ['질문마다 답이 답안지와 같다'],
            ['아래 명령으로 다시 넣자. 「늘어난 것」은 몇 개인가?', '왜 늘지 않는지 유일 제약과 MERGE로 말해 보자', G.KEEP], ai=False)],
          cmd='python run.py load', check=G.ok('「늘어난 것: 노드 0개 · 관계 0개」가 나오면 됩니다.'), ai=0),
            G.paragraph('**내 말로** 식별자를 어느 열로 만들었고 왜 그래야 서로 다른 대상이 합쳐지지 않는지, 틀이 만든 쿼리가 왜 MERGE와 유일 제약을 쓰는지, '
                        '질문마다 쿼리가 어느 쪽에서 어느 쪽으로 따라갔는지 말해 봅니다.')),
    ]
    return out


def unit_step():
    """실전반이 랩 끝에 더 하는 단계(코딩랩 「실전반 덧붙임」 — 실전반에만 내는 가이드) — 처음 받은 폴더의 extra/를 열고, 07의 대화에 이어 부탁 하나로
    넓힌 판을 제자리에 넣고 매핑 표에 계통 줄 · 냉각 계통 질문 쿼리를 받아 다시 넣고(계통 속성만 붙는다) 새 설비만 더한 뒤(함께 쓰는 설비 모델 · 부품은 그대로)
    질문 다섯 개를 묻는다."""
    return G.closing(G.section('돌아가는 그래프에 새 설비 더하기', [G.plan(
        f'새 질문까지 넣어 넓힌 스키마와 질문 목록 · 답안지로 바꾸고 매핑 표에 새 속성 한 줄을 더해 다시 넣은 뒤, 랩 DB를 비우지 않고 나중에 받은 설비(8호기 · {NEW_CODE})만 '
        f'같은 매핑 표로 더한다. 8호기는 4호기와 설비 모델이 같으니, 함께 쓰는 설비 모델 · 부품 노드가 두 벌 생기지 않는지 개수로 보고, 기존 질문과 {DD.NEW_GROUP} 계통 질문을 묻는다.',
        ['실습 가이드의 01~08단계를 마친 폴더다 — 랩 DB에 그래프가 들어 있고, 질문 네 개의 답이 답안지와 같다',
         f'랩 폴더 맨 위 `{EXTRA}/`에 이 단계에서 쓰는 것이 들어 있다. 처음 받은 폴더에 들어 있던 것을 이 단계에서 처음 연다',
         (f'`{EXTRA}/` 안', [f'`{DD.NEW_FOLDER}/` — 보전팀이 나중에 따로 보낸 8호기의 설비 · 구성 요소 · 센서 표 세 개와 메모',
                            f'`model/` — {DD.NEW_GROUP} 계통 질문까지 넣어 다시 뽑은 스키마 표 네 개. 구성 요소에 계통 속성이, 질문마다 답할 길에 다섯 번째 질문의 길이 더해져 있다',
                            '`questions.md` — 다섯 번째 질문이 든 질문 목록', '`expected.csv` — 8호기 몫과 다섯 번째 질문의 답이 든 답안지'])],
        [f'VS Code 탐색기에서 `{EXTRA}` 폴더를 펼쳐 안에 든 것을 보자',
         f'지금 쓰는 스키마 · 질문 목록 · 답안지를 `{EXTRA}`의 넓힌 판으로 바꾸고, 스키마에 새로 생긴 계통 속성을 매핑 표에 한 줄 더하고, '
         f'{DD.NEW_GROUP} 계통 질문의 쿼리를 받자 — 앞 단계의 Codex 대화에 이어 부탁 하나로 보낸다',
         '아래 첫 번째 명령으로 다시 넣어, 노드와 관계는 늘지 않고 구성 요소에 계통 속성만 붙는지 보자',
         '두 번째 명령으로 새 설비만 더하고, 레이블마다 개수가 어떻게 바뀌었는지 보자', '세 번째 명령으로 질문 다섯 개를 다시 묻자', G.KEEP])],
        asks=(UNIT_Q5,), cmd='python run.py load', extra=OWN_SCHEMA,
        followup=[('python run.py add', G.ok('설비 · 구성 요소 · 센서만 늘고 설비 모델 · 부품은 그대로면 됩니다.')),
                  ('python run.py ask', G.ok(f'질문 다섯 개 모두 {NEW_CODE} 줄까지 답안지와 같은 것을 가리키면 됩니다.'))],
        check=G.ok(f'「넣기 전 검증 — 통과」와 「늘어난 것: 노드 0개 · 관계 0개」가 나오고, 「만든 쿼리」의 Component 쿼리 SET 줄에 `{SYSTEM}`이 더해지면 됩니다. '
                   f'매핑 표를 고치기 전에 넣으면 「Component.{SYSTEM}은(는) 필수인데 어느 열에서 올지 없어요」로 넣지 않고 멈춥니다.'), ai=1),
        G.paragraph('**내 말로** 스키마가 넓어졌을 때 매핑 표에서 무엇만 더했는지, 그 뒤 8호기는 매핑 표를 고치지 않고 들어간 까닭과, 함께 쓰는 노드가 두 벌 생기지 않은 까닭을 말해 봅니다.'))


SYSTEM = A.SYSTEM      # 계통 속성 이름 — 06-2 이어서 시험의 초안이 지은 이름(강사 참조 한 곳)
# 내 스키마(이 폴더에서 다시 뽑은 output/schema/)로 해 왔으면 extra/model/은 쓰이지 않는다 — 넣는 스키마는 늘 그 폴더가 먼저다(run.py 머리말)
OWN_SCHEMA = ('<details><summary>내 스키마로 해 왔다면</summary>'
              + G.paragraph(f'명령마다 맨 위 줄이 「넣는 스키마 output/schema/」이면 이 폴더의 `output/schema/`를 넣고 있습니다. 그때는 `{EXTRA}/model/`의 스키마 대신, '
                            '스키마 초안 기능을 만든 폴더(`ontology-lab`)에서 새 질문까지 넣어 다시 뽑은 `output/schema/`를 이 폴더의 `output/schema/`로 바꿔 넣고, '
                            '질문 목록 · 답안지도 그 폴더의 `questions.md` · `expected.csv`로 바꿉니다.')
              + '</details>')
EXTRA_LEAD = (f'실습 가이드(01~08단계)를 마친 `graph-lab` 폴더에서 이어 합니다. 추가 단계에서 쓰는 것은 처음 받은 랩 폴더 맨 위 `{EXTRA}` 폴더에 들어 있습니다 — '
              '보전팀이 나중에 따로 보낸 새 설비 자료와, 스키마 초안 기능에 새 질문까지 넣어 넓힌 스키마 · 질문 목록 · 답안지입니다.')


def extra_files():
    """랩 맨 위 extra/에 두는 것 {랩 폴더 안 경로: 글} — 두 반이 같이 받는 실습 ZIP에 든다(build가 쓴다). 넓힌 판은 06-2 강사 판(shipped_06_2)의 실전반 판에서 온다:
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
    """실전반에만 따로 내는 가이드 → (HTML, 단계). 절 번호는 실습 가이드의 마지막 절 다음부터 센다(09)."""
    more = [unit_step()]
    return F.step_page(f'{TITLE} — 실전반 덧붙임', F.inline(EXTRA_LEAD), [(s['name'], s['body']) for s in more], start=len(steps()) + 1), more


def new_unit_source():
    """add 명령(제공 코드 graph_new_unit.py)이 읽는 자리가 생성기가 새 설비 자료를 두는 자리(extra/new_unit)와 같은지 보고 그 코드를 돌려준다."""
    code = DL.provided('graph_new_unit.py')
    place = f"DATA.parent / '{DD.EXTRA_FOLDER}' / '{DD.NEW_FOLDER}'"
    if code.count(place) != 1:
        raise ValueError(f'session2_feature/graph_new_unit.py가 새 설비 자료를 {place}에서 읽지 않습니다 — 생성기가 두는 자리({DL.EXTRA})와 맞춥니다.')
    return code


def build(folder):
    """학생 폴더 하나를 쓴다 — 두 반이 같은 한 벌. 실전반이 랩 끝에 더 하는 단계의 자료도 맨 위 extra/에 함께 든다(가이드만 extra_guide로 따로 낸다)."""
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
    F.write(folder / 'app/utils/actions.py', DL.provided('graph_actions.py') + new_unit_source())      # add는 두 반 공통 코드 — extra/new_unit/이 없으면 멈춘다
    F.write(folder / 'app/ui/show.py', DL.provided('show.py'))
    F.write(folder / 'app/utils/db.py', GP.renamed(GP.db_source(), DB_TERMS))
    F.write(folder / 'run.py', DL.run_source('run_graph.py'))
    write_metadata(folder, TITLE, PURPOSE, extra_rules=DB_RULE + '\n' + model_rule('`python run.py draft`') + '\n' + DL.EXTRA_RULE, readme_file=False)
    lab_steps = steps()
    F.write_guide(folder, G.render(TITLE, PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': TITLE, 'kind': 'graph-v4'}, lab_steps
