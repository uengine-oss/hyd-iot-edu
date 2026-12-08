"""통합반 · 실전반 2회차 그래프 랩(graph-lab) — 07 영상이 쓰는 랩 하나.

학생이 만드는 것: 06-2의 스키마대로 표로 된 원자료를 그래프 DB에 넣는 기능 — 표를 스키마대로 옮기는 일은 규칙이 정해져 있어 수업 모델을 쓰지 않는다.
학생은 매핑 표(어느 열이 어느 클래스 · 속성 · 관계가 되고, 무엇으로 같은 대상을 알아보나)를 Codex와 정하고, 미리 만들어 둔 틀이 그 표로
넣기 전에 검사한 뒤 유일 제약과 MERGE 쿼리를 지어(output/load.cypher — 화면에도 보인다) 이 폴더 전용 랩 DB에 넣는다. 질문 쿼리는 학생이 Codex와 쓰고,
`python run.py ask`가 06-2에서 먼저 찾아 둔 기대 답의 물을 값마다 보내 랩 DB가 돌려준 줄을 기대 답 옆에 나란히 보인다. 답이 다르면 매핑 탓인지 스키마 탓인지 가르고,
스키마 탓이면 같은 폴더의 06-2 기능(draft_schema.py)의 기준을 고쳐 `python run.py draft`로 스키마를 다시 뽑는다.

- 받는 것(06-2 강사 완성본 — reference/session2_feature_answers.shipped_06_2): data/model/의 스키마 표 넷(06-2가 낸 스키마), app/features/의
  draft_schema.py · criteria.md · questions.md · expected.csv. 그래서 이 폴더 하나에 「자료 → 스키마 초안 → 그래프」 프로그램 전체가 남는다.
- 제공 코드: session2_feature/의 tables · schema · draft · render(설계 랩과 같은 바이트), mapping · graphlab · graph_actions(→ app/utils/actions.py) · show(→ app/ui/) ·
  run_graph(→ run.py), 수업 모델 부르기 lab_llm, 랩 DB 띄우기 lab_db(session2_graph_project.db_source).
- AGENTS.md: 공통 다섯 + 랩 DB 줄(project_layout.DB_RULE) + 수업 모델 줄(project_layout.model_rule).
- 실전반(코딩랩 K-10): 받는 것이 06-2 덧붙임까지 마친 판이고, 끝에 한 단계 — 같은 매핑 표로 새 설비(data/new_unit/)만 돌아가는 그래프에 더하고(`python run.py add`),
  기존 질문과 다섯째 질문을 묻는다.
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
PURPOSE = ('06-2에서 만든 기능이 낸 스키마대로, 표로 된 원자료를 이 폴더 전용 그래프 DB(랩 DB)에 넣는 기능을 만듭니다. 온톨로지 → 에이전트 → 프로세스 가운데 첫 단계입니다. '
           '어느 열이 어느 클래스 · 속성 · 관계가 되고 무엇으로 같은 대상을 알아보는지 매핑 표를 정하면, 미리 만들어 둔 틀이 그 표로 유일 제약과 MERGE 쿼리를 지어 넣습니다. '
           '넣은 뒤 보전팀 질문을 Cypher 쿼리로 물어 06-2에서 먼저 찾아 둔 기대 답과 견줍니다.')
TEMPLATES = {'mapping.csv': A.MAPPING_HEAD + '\n대상,원자료_표,원자료_열,까닭\n', 'questions.cypher': A.QUERIES_HEAD + '\n'}
DB_TERMS = [('새 DB는 비어 있으니, 저장해 둔 적재 · 수정 파일을 같은 순서로 다시 실행하세요.', '새 DB는 비어 있으니 python run.py load로 다시 넣습니다.'),
            ('새로 만든 랩 DB라 비어 있습니다. 적재부터 다시 실행하세요.', '새로 만든 랩 DB라 비어 있습니다. python run.py load로 넣습니다.')]
FILES = [('`data/`', '보전팀이 보낸 원자료(06-2와 같은 표 넷과 현장 메모)'),
         ('`data/model/`', '06-2에서 받은 스키마 — 스키마 초안 기능이 낸 스키마 표 넷(`classes.csv` · `properties.csv` · `relations.csv` · `paths.csv`)'),
         ('`app/features/`', '06-2에서 만든 것(스키마 초안 기능 · 기준 · 질문 목록 · 기대 답)과, Codex와 함께 채울 매핑 표 · 질문 쿼리 빈 틀'),
         ('`AGENTS.md`', 'AI가 지킬 공통 규칙. 「다 해 줘」처럼 정할 것을 넘기면 Codex가 되묻게 해 둔 것은 연습을 위한 장치다'),
         ('`.env.example`', '수업 모델에 닿는 접속 값의 틀 — 스키마를 다시 뽑을 때만 키를 넣는다'),
         ('`run.py`', '실행 파일. 명령은 모두 `python run.py`로 시작한다'),
         ('`app/ui/` · `app/utils/`', '미리 만들어 둔 처리 코드 — 매핑 표로 쿼리를 짓고 랩 DB에 넣는 틀도 여기 있다')]

# ───────────── 부탁 글 — 강사가 07 영상에서 보내는 글(「정답 보기」에 그대로) ─────────────
MAPPING = R.ask('받은 스키마대로 원자료를 넣으려고 해. '
                '매핑 표에 스키마의 클래스마다 식별자를 어느 열로 지을지, 속성마다 값이 어느 열에서 오는지, 관계마다 두 표를 어느 열로 잇는지 적어 줘. '
                '스키마에 없는 열은 넣지 않아. '
                '식별자는 그 값 하나로 인스턴스 하나만 가리켜야 하니까, 한 열로 모자라면 어떻게 할지 고를 것을 나한테 물어 줘.',
                [('스키마의 클래스마다', '넣을 대상은 스키마가 정했으니 대상마다 값이 어느 열에서 오는지만 정하면, 넣는 쿼리는 틀이 이 표로 짓습니다. 자료가 바뀌어도 이 표만 고치면 됩니다'),
                 ('스키마에 없는 열은 넣지 않아', '스키마에 없는 열은 그래프에 담을 자리가 없습니다. 필요해지면 스키마를 먼저 넓힙니다'),
                 ('인스턴스 하나만 가리켜야', '같은 값이 여러 대상에 있으면 서로 다른 대상이 노드 하나로 합쳐집니다'),
                 ('고를 것을 나한테 물어 줘', '식별자는 질문의 답을 가르는 판단이라 내가 고릅니다')],
                note='새 대화를 열고 보냅니다.')
MAPPING_PICK = R.ask('구성 요소는 설비코드랑 구성요소를 같이 써서, 센서는 설비코드랑 태그를 같이 써서 가리켜 줘. 같은 이름의 구성 요소와 같은 태그가 설비마다 있으니까. '
                     '나머지는 말한 대로 매핑 표에 적어 주고, 까닭 칸에는 내가 말한 까닭을 적어 줘.',
                     [('같이 써서', '이론의 식별자 — 한 열로 하나를 가리키지 못하면 다른 열과 짝지어 하나만 가리키게 합니다')],
                     note=R.CHOSEN)
QUERIES = R.ask('이제 질문 넷을 그래프에 물어보려고 해. 질문 쿼리에 질문마다 쿼리 하나씩 적어 줘. '
                '물을 값은 $value로 받게 하고, 돌려줄 값은 기대 답 표의 답과 같은 차례로 해 줘. 레이블이랑 관계 이름, 화살표 방향은 받은 스키마 그대로 쓰고, '
                '길은 스키마와 함께 받은 질문마다의 답할 길대로 따라가 줘. 날짜는 날짜끼리 견주게 해 줘. 쿼리마다 어느 쪽에서 어느 쪽으로 따라가는지 한 줄씩 설명해 줘.',
                [('$value로 받게', '같은 쿼리에 물을 값만 바꿔 넣어 두 번 묻습니다'),
                 ('화살표 방향은 받은 스키마 그대로', '그래프 DB는 관계를 그은 방향대로 따라갑니다. 방향이 다르면 0줄이 나옵니다'),
                 ('질문마다의 답할 길', '06-2에서 스키마를 뽑을 때 질문마다 답할 길도 함께 받아 두었습니다'),
                 ('날짜끼리', '설치일은 날짜로 넣었으니 날짜끼리 견줍니다')])
CAUSE = R.ask('질문 ○의 답이 처음 찾아 둔 답과 달라. 매핑 탓인지 스키마 탓인지 원자료 줄로 가려 줘. 파일은 아직 고치지 마.',
              [('매핑 탓인지 스키마 탓인지', '매핑 탓이면 매핑 표를, 스키마 탓이면 06-2 기능의 기준을 고칩니다')],
              note='답이 기대 답과 다를 때만 보냅니다. ○에는 그 질문의 번호를 넣습니다.')
NEW_CODE = DD.NEW_UNIT['설비코드']
UNIT_Q5 = R.ask(f'새 설비 {NEW_CODE}를 돌아가는 그래프에 더하고, 다섯째 질문도 물어보려고 해. 질문 쿼리에 다섯째 질문의 쿼리를 더해 줘. '
                f'물을 값은 $value로 받고, {DD.NEW_GROUP} 계통은 스키마에 있는 구성 요소의 계통 속성으로 걸러 줘.',
                [('다섯째 질문', '06-2 덧붙임에서 기대 답과 질문 목록에 더한 질문입니다')])


# ───────────── 가이드 단계 ─────────────
def CYPHER(text):
    return F.block('cypher', text)


def then(cmd, ok, *blocks):
    """터미널 명령과 그 확인 줄 다음에 Browser 쿼리 블록들 — 명령을 먼저 하고 Browser로 넘어가는 차례대로."""
    return F.command_block(cmd) + '<p class="check">' + F.inline(ok) + '</p>' + ''.join(blocks)


MINE = ('<details><summary>06-2에서 만든 내 것으로 해 보려면</summary>'
        + G.paragraph('받은 `app/features/`의 네 파일(`draft_schema.py` · `criteria.md` · `questions.md` · `expected.csv`)을 다른 폴더에 따로 옮겨 두고, 06-2 폴더의 같은 네 파일을 이 폴더 `app/features/`에 넣습니다. '
                      '06-2 폴더의 `output/schema/`는 이 폴더에 `output/schema/`로 넣습니다. 그러면 명령마다 맨 위 줄에 「넣는 스키마 output/schema/」가 나오고, 아래 단계의 이름은 내 스키마의 이름으로 바꿔 읽습니다.')
        + '</details>')


def steps(practical=False):
    S = G.section
    out = [
        S('폴더 열고 받은 것 보기', [G.plan(
            '받은 랩 폴더를 VS Code로 열고, 06-2에서 받은 스키마와 넣을 원자료의 열을 본다.',
            ['여는 차례는 06-2와 같다', ('랩 폴더 안은 이렇게 짜여 있다', [f'{n} — {w}' for n, w in FILES])],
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
        S('매핑 표 짓기', [G.plan(
            '스키마의 클래스 · 속성 · 관계마다 원자료의 어느 열에서 값이 오는지 매핑 표에 정한다. 넣는 쿼리는 틀이 이 표로 짓는다.',
            ['`mapping.csv`(매핑 표)는 비어 있다. 맨 위 줄에 칸마다 무엇을 적는지 있다', G.CODEX_PLACE],
            ['새 대화를 열고 하려는 일부터 말하자. 스키마와 매핑 표가 어디 있는지는 Codex가 규칙 파일의 폴더 짜임을 보고 찾는다',
             '클래스마다 **식별자**를 어느 열로 지을지가 판단이다 — 그 값 하나로 인스턴스 하나만 가리키나? 같은 이름이 여러 설비에 있지 않나?',
             '두 표를 잇는 열은 **관계**로 — 시작 쪽 열과 종료 쪽 열이 양쪽 인스턴스의 식별자와 같은 꼴인가?',
             'Codex가 물으면 고른 것과 까닭을 평소 말로 전하자'])],
          asks=(MAPPING, MAPPING_PICK), check=G.ok('`mapping.csv`에 스키마의 클래스마다 식별자 줄, 속성마다 열 줄, 관계마다 시작 쪽 → 종료 쪽 줄이 있고, 까닭 칸에 내 말이 있으면 됩니다.'), ai=2),
        S('넣고 들어간 것 보기', [G.plan(
            '매핑 표대로 원자료를 랩 DB에 넣고, 틀이 지은 쿼리와 랩 DB가 돌려준 개수를 본다. Browser에서 같은 노드를 CREATE로 한 번 더 만들면 유일 제약이 막는 것도 본다.',
            ['매핑 표가 있다', '랩 DB는 비어 있다'],
            ['아래 첫 명령의 「넣기 전 검사」에서 원자료 몇 줄이 노드 · 연결 몇 개가 됐는지 보자. 걸리면 화면의 말과 짚은 줄을 Codex에게 붙여 주고 무슨 일인지 묻자',
             '「지은 쿼리」에서 클래스마다 식별자(id)에 거는 **유일 제약**과, 노드 · 연결을 **MERGE**로 넣는 쿼리를 읽어 보자',
             'Browser에서 이미 넣은 설비를 CREATE로 한 번 더 만들어 보자. 어떻게 되는가? MERGE로 하면?', '설비 노드가 몇 개인지 세어 보자'], ai=False)],
          extra=then('python run.py load', G.ok('「넣기 전 검사 — 통과」와 쿼리마다 Neo4j가 돌려준 개수, 「늘어난 것」이 나오면 됩니다.'),
                     CYPHER("CREATE (:Asset {id: 'HYD-01'})"), CYPHER("MERGE (:Asset {id: 'HYD-01'})"), CYPHER('MATCH (a:Asset) RETURN count(a)')),
          check=G.ok('CREATE는 이미 같은 id의 노드가 있다는 오류로 막히고, MERGE는 바뀐 것이 없다(no changes)고 나오며, 설비 노드는 `equipment.csv`의 줄 수와 같으면 됩니다.'), ai=0),
        S('그래프 보고 MATCH · WHERE 쳐 보기', [G.plan(
            '넣은 그래프를 Browser에서 눈으로 보고, MATCH · RETURN · WHERE를 손으로 쳐서 패턴이 어떻게 노드와 관계를 찾는지 익힌다.',
            ['그래프가 들어 있다'],
            ['설비 하나에서 구성 요소와 센서로 이어진 모습을 그림으로 보자', '조건(WHERE)을 바꿔 가며 결과 줄이 어떻게 달라지는지 보자',
             '화살표 방향을 거꾸로 적으면 무엇이 나오는지 보자'], ai=False)],
          extra=CYPHER("MATCH (a:Asset {code: 'HYD-01'})-[r1:HAS_COMPONENT]->(c:Component)-[r2:HAS_SENSOR]->(s:Sensor) RETURN a, r1, c, r2, s")
          + CYPHER('MATCH (s:Sensor) WHERE s.limit IS NOT NULL RETURN s.id, s.limit, s.limitType')
          + CYPHER("MATCH (c:Component)-[:HAS_COMPONENT]->(a:Asset {code: 'HYD-01'}) RETURN c"),
          check=G.ok('첫 쿼리는 설비 하나에 구성 요소와 센서가 이어진 그림이, 둘째는 한계가 적힌 센서만 한계 · 한계구분과 함께, 셋째는 방향이 거꾸로라 결과가 없음(no records)이 나오면 됩니다.'), ai=0),
        S('질문 넷을 쿼리로 묻기', [G.plan(
            '질문마다 쿼리를 받아 물을 값마다 랩 DB에 묻고, 06-2에서 먼저 찾아 둔 기대 답과 견준다.',
            ['`questions.cypher`(질문 쿼리)는 비어 있다', '`expected.csv`에 질문 넷의 기대 답이 있다(06-2에서 찾아 둔 것)', '`data/model/paths.csv`에 질문마다 답할 길이 있다'],
            ['질문 넷의 쿼리를 한 번에 받자 — 물을 값은 `$value`로, 관계 이름과 방향은 스키마 그대로',
             '아래 명령으로 묻자. 질문마다 물을 값 둘로 같은 쿼리를 보낸다. 글자나 차례가 달라도 가리키는 것이 같으면 된다',
             '다른 줄이 있으면 매핑 탓인지 스키마 탓인지 원자료 줄로 가려 달라고 하자. 매핑 탓이면 매핑 표를, 스키마 탓이면 06-2 기능의 기준을 고친다'])],
          asks=(QUERIES, CAUSE), cmd='python run.py ask',
          check=G.ok('질문 넷 모두 물을 값마다 랩 DB가 돌려준 줄이 가리키는 것이 기대 답과 같으면 됩니다.'),
          recovery=[('python run.py draft', G.ok('스키마 탓일 때만 — 기준(`criteria.md`)을 고친 뒤 실행합니다. 키는 06-2처럼 `.env`에 넣습니다. 그 뒤 명령의 맨 위 줄이 「넣는 스키마 output/schema/」로 바뀝니다.')),
                    ('python run.py clear', G.ok('랩 DB의 노드와 관계를 모두 지워 「줄어든 것」에 지운 노드 · 관계 수가 나오면 됩니다.')),
                    ('python run.py load', G.ok('고친 매핑 표나 다시 뽑은 스키마로 「넣기 전 검사 — 통과」가 나오면 됩니다.')),
                    ('python run.py ask', G.ok('다르던 질문의 줄이 기대 답과 같은 것을 가리키면 됩니다.'))], ai=2),
        G.closing(S('다시 넣어 보기', [G.plan(
            '같은 매핑 표로 한 번 더 넣어, 같은 것이 한 벌 더 생기는지 본다.',
            ['질문 넷의 답이 기대 답과 같다'],
            ['아래 명령으로 다시 넣자. 「늘어난 것」은 몇 개인가?', '왜 늘지 않는지 유일 제약과 MERGE로 말해 보자', G.KEEP], ai=False)],
          cmd='python run.py load', check=G.ok('「늘어난 것: 노드 0개 · 관계 0개」가 나오면 됩니다.'), ai=0),
            G.paragraph('**내 말로** 식별자를 어느 열로 지었고 왜 그래야 서로 다른 대상이 합쳐지지 않는지, 틀이 지은 쿼리가 왜 MERGE와 유일 제약을 쓰는지, '
                        '질문마다 쿼리가 어느 쪽에서 어느 쪽으로 따라갔는지 말해 봅니다.')),
    ]
    return out + ([unit_step()] if practical else [])


def unit_step():
    """실전반 끝 단계(코딩랩 K-10) — 같은 매핑 표로 새 설비만 돌아가는 그래프에 더하고, 기존 질문과 다섯째 질문을 묻는다."""
    return G.closing(G.section('돌아가는 그래프에 새 설비 더하기', [G.plan(
        f'랩 DB를 비우지 않고 나중에 받은 설비({NEW_CODE})만 같은 매핑 표로 더한다. 함께 쓰는 모델 · 부품 노드가 두 벌 생기지 않는지 개수로 보고, 기존 질문과 다섯째 질문을 묻는다.',
        [f'`data/{DD.NEW_FOLDER}/`에 {NEW_CODE}의 설비 · 구성 요소 · 센서 표가 있다',
         f'`expected.csv`에는 06-2 덧붙임에서 찾아 둔 {NEW_CODE} 몫과 다섯째 질문의 기대 답이 이미 있다 — 앞 단계에서 짝이 없던 {NEW_CODE} 줄이 그것이다'],
        ['다섯째 질문의 쿼리를 받자', '아래 첫 명령으로 새 설비만 더하고, 레이블마다 개수가 어떻게 바뀌었는지 보자',
         '기존 질문과 다섯째 질문을 다시 묻자', G.KEEP])],
        asks=(UNIT_Q5,), cmd='python run.py add',
        followup=[('python run.py ask', G.ok(f'질문 다섯 모두 {NEW_CODE} 줄까지 기대 답과 같은 것을 가리키면 됩니다.'))],
        check=G.ok('설비 · 구성 요소 · 센서만 늘고 모델 · 부품은 그대로면 됩니다.'), ai=1),
        G.paragraph(f'**내 말로** 매핑 표를 고치지 않고 {NEW_CODE}가 들어간 까닭과, 함께 쓰는 노드가 두 벌 생기지 않은 까닭을 말해 봅니다.'))


def build(folder, course='통합반'):
    """학생 폴더 하나를 쓴다. 실전반 = 06-2 덧붙임까지 받은 판 · data/new_unit/ · `python run.py add` · 가이드 끝 한 단계."""
    if course not in ('통합반', '실전반'):
        raise ValueError(f'과정 「{course}」 — 통합반 · 실전반 가운데 하나입니다.')
    practical = course == '실전반'
    folder = Path(folder)
    DD.write(folder / 'data')
    if practical:
        DD.write_new_unit(folder / 'data' / DD.NEW_FOLDER)
    for path, text in A.shipped_06_2(practical).items():
        F.write(folder / path, text)
    for name, text in TEMPLATES.items():
        F.write(folder / 'app/features' / name, text)
    DL.write_common(folder)
    for name in ('mapping.py', 'graphlab.py'):
        F.write(folder / 'app/utils' / name, DL.provided(name))
    F.write(folder / 'app/utils/actions.py', DL.provided('graph_actions.py') + (DL.provided('graph_new_unit.py') if practical else ''))
    F.write(folder / 'app/ui/show.py', DL.provided('show.py'))
    F.write(folder / 'app/utils/db.py', GP.renamed(GP.db_source(), DB_TERMS))
    run = DL.run_source('run_graph.py')
    if practical:
        line = next(x for x in run.splitlines() if x.startswith('python run.py clear'))
        run = run.replace(line, line + '\npython run.py add      나중에 받은 자료(data/new_unit/)의 줄을 같은 매핑 표로 엮어, 새로 생긴 노드 · 연결만 load와 같은 쿼리로 보낸다', 1)
    F.write(folder / 'run.py', run)
    write_metadata(folder, TITLE, PURPOSE, extra_rules=DB_RULE + '\n' + model_rule('`python run.py draft`'), readme_file=False)
    lab_steps = steps(practical)
    F.write_guide(folder, G.render(TITLE, PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': TITLE, 'kind': 'graph-v4'}, lab_steps
