"""통합반 · 실전반 2회차 그래프 랩(graph-lab) — 07 영상이 쓰는 랩 하나.

목표 하나: 설계한 온톨로지를 그래프 DB에 넣고 질문에 답하나.
학생은 06-2처럼 지은 모델 하나(data/model/의 스키마 표 셋)를 받아, 유일 제약 · 넣는 쿼리 · 질문 쿼리를 Codex와 쓴다.
미리 만들어 둔 코드(session2_graph_design/)는 받은 모델대로 원자료를 엮은 줄을 $클래스이름 · $관계이름으로 넘겨 쿼리 파일을 랩 DB에 보내고,
랩 DB가 돌려준 것(만든 개수 · 결과 줄 · 오류)을 그대로 보인다. 따로 확인 화면을 만들지 않는다 — 넣은 것과 질문의 답은 Neo4j Browser에서 본다(코딩랩 K-6).

- 자료: data_session2_design(06-2와 같은 깨끗한 자료)
- 받은 모델: MODEL(06-2 영상에서 강사가 마지막에 고른 표로 굳힌다 — 녹화 전까지는 강사 참조 판), 실전반은 계통 속성 한 줄을 더한 판
- 제공 코드: 06-2의 실행기(session2_design/design.py)를 그대로 app/utils/에, session2_graph_design/의 graphlab.py · actions.py → app/utils/, show.py → app/ui/, run.py → 루트,
  랩 DB 띄우기는 lab_db.py를 새 구조로 옮긴 것(session2_graph_project.db_source)
- AGENTS.md: 모든 랩 공통 넷 + 랩 DB 한 줄(project_layout.DB_RULE — Codex의 실행 환경에서는 Docker에 닿지 못한다는 시험 근거)
- 실전반(코딩랩 K-10): 끝에 한 단계 — 랩 DB를 비우지 않고 나중에 받은 설비(data/new_unit/)만 더하고(`python run.py add`), 기존 질문과 새 질문을 묻는다.
"""
from pathlib import Path

import data_session2_design as DD
import lab_frame as F
import session2_graph_project as GP
import session2_project_guides as G
import session2_requests as R
from project_layout import write_metadata, DB_RULE
import session2_design_lab as DL

HERE = Path(__file__).resolve().parent
PROVIDED = HERE / 'session2_graph_design'
TITLE = '설계한 온톨로지를 그래프 DB에 구현하고 검증하기'
PURPOSE = ('설계 실습처럼 지은 온톨로지 모델 하나를 이 폴더 전용 그래프 DB(랩 DB)에 넣고, 보전팀 질문을 Cypher 쿼리로 물어 봅니다. '
           '온톨로지 → 에이전트 → 프로세스 가운데 첫 단계입니다. 넣기 전에 DB가 무엇을 막아 주는지 보고, 넣는 쿼리를 따져 다듬은 뒤, '
           '원자료에서 먼저 찾아 둔 기대 답과 쿼리의 답을 Neo4j Browser에서 견줍니다.')

# 받은 모델 — 06-2와 같은 꼴의 스키마 표 셋. 녹화 뒤 06-2에서 강사가 마지막에 고른 표로 바꾼다(작업 폴더 기록 「지금」).
MODEL = {
    'classes.csv': '''클래스,의미,원자료_표,식별자,까닭
Asset,설비 대장에 올려 한 대씩 관리하는 기계,equipment.csv,설비코드,설비마다 하나라 설비코드로 가리킨다
Component,설비를 이루는 기계 하나하나,components.csv,설비코드 + 구성요소,같은 이름이 설비마다 있어 설비코드와 함께 가리킨다
Sensor,설비에서 값을 재는 장치,sensors.csv,설비코드 + 태그,태그가 설비마다 같아 설비코드와 함께 가리킨다
Model,설비의 모델,equipment.csv,모델,질문 2가 모델별로 정상값을 견준다
Part,구성 요소 안에서 닳으면 갈아 끼우는 것,spare_parts.csv,품번,질문 3이 품명으로 찾는다
''',
    'properties.csv': '''클래스,속성,원자료_칸,자료형,필수,까닭
Asset,code,설비코드,글자,예,질문의 출발과 답
Asset,installed,설치일,날짜,예,질문 4가 설치일의 앞뒤를 견준다
Component,name,구성요소,글자,예,질문의 답
Sensor,tag,태그,글자,예,질문의 답
Sensor,measures,재는것,글자,예,질문 2의 출발
Sensor,normal,정상값,수,예,질문 2가 값을 견준다
Sensor,limit,한계,수,아니오,한계를 정하지 않은 센서가 있다
Model,name,모델,글자,예,질문 2의 답
Part,partNo,품번,글자,예,부품을 가리키는 번호
Part,name,품명,글자,예,질문 3의 출발
''',
    'relations.csv': '''관계,시작,종료,카디널리티,원자료_표,시작_식별자,종료_식별자,까닭
HAS_COMPONENT,Asset,Component,1:N,components.csv,설비코드,설비코드 + 구성요소,설비가 구성 요소를 가진다
HAS_SENSOR,Component,Sensor,1:N,sensors.csv,설비코드 + 붙은곳,설비코드 + 태그,센서는 구성 요소에 붙는다
HAS_MODEL,Asset,Model,N:1,equipment.csv,설비코드,모델,설비는 모델 하나에 속한다
USES_PART,Component,Part,N:1,components.csv,설비코드 + 구성요소,교체부품,구성 요소는 갈아 끼울 부품을 쓴다
''',
}
WIDEN = 'Component,group,계통,글자,예,새 질문이 계통으로 거른다\n'      # 실전반 모델 — 06-2 실전반 끝 단계에서 넓힌 속성 하나


def model(practical=False):
    return {**MODEL, 'properties.csv': MODEL['properties.csv'] + (WIDEN if practical else '')}


TEMPLATES = {      # expected.csv는 06-2와 같은 빈 표(DL.TEMPLATES)를 쓴다
    'constraints.cypher': '// 클래스마다 식별자에 거는 유일 제약 쿼리를 적는다 — 쿼리 끝은 ;\n',
    'load.cypher': '// 받은 모델을 랩 DB에 넣는 쿼리를 적는다 — 넣을 줄은 $클래스이름 · $관계이름으로 받는다(이름과 칸은 python run.py로 본다) · 쿼리 끝은 ;\n',
    'questions.cypher': '// 질문마다 「// 질문 1」 같은 줄 아래 쿼리 하나를 적는다 — Neo4j Browser에 붙여 넣어 실행한다 · 쿼리 끝은 ;\n',
}
UNIT_TEMPLATE = ('add_unit.cypher', '// 나중에 받은 설비를 지금 랩 DB에 더하는 쿼리를 적는다 — 새로 생긴 것만 $클래스이름 · $관계이름으로 받는다(python run.py add) · 쿼리 끝은 ;\n')
DB_TERMS = [('새 DB는 비어 있으니, 저장해 둔 적재 · 수정 파일을 같은 순서로 다시 실행하세요.', '새 DB는 비어 있으니 python run.py constraints → load 차례로 다시 넣습니다.'),
            ('새로 만든 랩 DB라 비어 있습니다. 적재부터 다시 실행하세요.', '새로 만든 랩 DB라 비어 있습니다. python run.py constraints → load 차례로 넣습니다.')]

# ───────────── 부탁 글 — 강사가 07 영상에서 보내는 글(「정답 보기」에 그대로) ─────────────
EXPECT = R.ask('보전팀 질문 넷을 이번에는 그래프 DB에 쿼리로 물어보려고 해. 쿼리 결과랑 견줄 답을 원자료에서 먼저 찾아서 expected.csv에 적어 줘. '
               '질문은 data 폴더 현장 메모 끝의 셋에, 어느 날보다 먼저 설치한 설비에서 한계가 적혀 있는 센서랑 그 한계를 묻는 넷째 질문을 더할게. '
               '질문 1은 HYD-01이랑 HYD-04로, 질문 2는 유온이랑 토출 압력으로, 질문 3은 커플링 탄성체랑 펌프 축 씰 키트(고온형 FKM)로, 질문 4는 2020-01-01이랑 2021-01-01로 물어볼게. '
               '답으로는 질문 1은 구성 요소 이름이랑 센서 태그를, 질문 2는 설비 코드, 설비 모델, 센서 태그, 정상값, 한계를, 질문 3은 설비 코드랑 구성 요소 이름을, 질문 4는 설비 코드, 센서 태그, 한계를 받을게. '
               '답 하나를 한 줄로 적고, 줄마다 그 값을 어느 파일에서 찾았는지 줄 번호 말고 설비 코드나 태그처럼 그 줄을 찾을 수 있는 값으로 붙여 줘. 몇 줄은 내가 찾아 열어서 맞는지 볼게.',
               [('원자료에서 먼저', '쿼리의 결과를 본 뒤에 기대를 적으면 틀린 결과도 맞아 보입니다'),
                ('그 줄을 찾을 수 있는 값으로', '설비 코드나 태그면 편집기에서 바로 찾아 열 수 있습니다')],
               note='새 대화를 열고 보냅니다. 설계 실습에서 적은 기대 답이 있으면 그 파일을 가져와 써도 됩니다.')
CONSTRAINT = R.ask('모델을 넣기 전에, 같은 식별자를 가진 노드가 둘 생기지 않게 랩 DB에서 막아 두고 싶어. 노드를 넣을 때 식별자는 id 속성으로 넣을 거야. '
                   'data/model/classes.csv에 적힌 클래스마다 id에 유일 제약을 거는 쿼리를 constraints.cypher에 적어 줘. 쿼리마다 무엇을 막는지 한 줄씩 설명해 주고.',
                   [('같은 식별자를 가진 노드가 둘 생기지 않게', '유일 제약은 저장할 때 DB가 막는 조건입니다. 넣는 쿼리가 실수해도 DB가 거절합니다')])
LOAD_DRAFT = R.ask('이제 받은 모델을 랩 DB에 넣으려고 해. python run.py를 돌려 보니 넣을 줄이 클래스 이름이랑 관계 이름으로 넘어와. '
                   '$Asset 같은 클래스 줄에는 id랑 속성들이, $HAS_COMPONENT 같은 관계 줄에는 from_id랑 to_id가 들어 있어. '
                   '클래스마다 노드를, 관계마다 연결선을 넣는 쿼리 초안을 짜 줘. 레이블이랑 관계 이름은 data/model의 표에 적힌 그대로 쓰고, 노드는 id 속성으로 가리켜 줘. '
                   '쿼리마다 무엇을 넣는지 한 줄씩 붙여 줘. 고르는 건 내가 할게. 아직 파일에는 적지 마.',
                   [('표에 적힌 그대로', '레이블과 관계 이름이 모델과 다르면 넣은 뒤에 쿼리로 찾지 못합니다'),
                    ('아직 파일에는 적지 마', '초안을 따져 본 뒤 고친 판만 적습니다')])
LOAD_PICK = R.ask('초안 잘 봤어. 다시 넣을 때 같은 것이 한 벌 더 생기면 안 되니까, 노드랑 연결선 모두 있으면 찾고 없을 때만 만드는 MERGE로 넣어 줘. '
                  'MERGE의 패턴에는 id만 적고, 나머지 속성은 SET으로 넣어 줘. 그리고 모델에 설치일을 날짜라고 적었으니까 넣을 때 날짜로 바꿔 넣어 줘. 나머지는 초안대로 load.cypher에 적어 줘.',
                  [('MERGE로', '이론에서 본 대로 MERGE는 있으면 찾고 없을 때만 만들어, 다시 돌려도 늘지 않습니다'),
                   ('패턴에는 id만', '이름까지 패턴에 적으면 글자가 조금만 달라도 같은 노드를 못 찾고 새로 만들려 합니다'),
                   ('날짜로 바꿔 넣어 줘', '넘어오는 설치일은 글자라, 날짜로 바꿔 넣어야 앞뒤를 견줄 수 있습니다')],
                  note='초안을 보고 고칠 곳을 말한 글입니다. 초안이 처음부터 그렇게 되어 있으면 그대로 적어 달라고 합니다.')
LOAD_STUCK = R.ask('load를 돌렸더니 Neo4j가 ○○라고 했어(터미널 출력을 붙여 넣음). 왜 그런지 load.cypher의 그 줄을 짚어 알려 주고, 고칠 방법을 말해 줘. 파일은 아직 고치지 마.',
                   note='넣을 때 Neo4j가 오류를 냈거나, Browser에서 센 개수가 원자료 줄 수와 다를 때만 보냅니다.')
Q1 = R.ask('질문 1을 쿼리로 물어보고 싶어. HYD-01 설비의 구성 요소마다 붙은 센서를 구성 요소 이름이랑 센서 태그로 돌려주는 쿼리를 questions.cypher에 「// 질문 1」 아래 적어 줘. '
           '관계 이름이랑 방향은 모델 그대로 쓰고, 패턴이 어느 쪽에서 어느 쪽으로 따라가는지 한 줄로 설명해 줘.',
           [('방향은 모델 그대로', '그래프 DB는 관계를 그은 방향대로 따라갑니다. 방향이 다르면 0줄이 나옵니다')])
Q2 = R.ask('질문 2도 「// 질문 2」 아래 적어 줘. 유온을 재는 센서를 설비마다 모아서, 설비 코드, 설비 모델, 센서 태그, 정상값, 한계를 돌려주면 돼.')
Q3 = R.ask('질문 3은 커플링 탄성체 부품에서 출발해서, 그 부품을 쓰는 설비 코드랑 구성 요소 이름을 돌려주는 쿼리로 「// 질문 3」 아래 적어 줘. 출발이 반대쪽이어도 화살표 방향은 모델 그대로 써 줘.',
           [('화살표 방향은 모델 그대로', '패턴을 반대쪽부터 적어도 화살표 방향은 그은 방향 그대로입니다')])
Q4 = R.ask('질문 4는 2020-01-01보다 먼저 설치한 설비에서 한계가 적혀 있는 센서를 설비 코드, 센서 태그, 한계로 돌려주면 돼. 설치일은 날짜로 견줘 줘. 「// 질문 4」 아래 적어 줘.',
           [('날짜로 견줘 줘', '설치일을 날짜로 넣었으니 날짜끼리 견줍니다')])

NEW_CODE = DD.NEW_UNIT['설비코드']
UNIT_ADD = R.ask(f'새 설비 {NEW_CODE}가 들어왔어. 랩 DB를 비우지 않고, 돌아가는 그래프에 {NEW_CODE} 몫만 더하려고 해. '
                 f'python run.py add는 data/{DD.NEW_FOLDER}의 줄을 받은 모델대로 엮어서, 새로 생긴 노드랑 연결선만 load 때와 같은 이름($Asset, $HAS_COMPONENT 같은)으로 넘겨 줘. '
                 '이미 들어 있는 모델이나 부품 노드는 새로 만들지 말고 찾아서 이어야 해. 그 점을 생각해서 add_unit.cypher에 더하는 쿼리를 적어 주고, 쿼리마다 무엇을 하는지 한 줄씩 설명해 줘.',
                 [('랩 DB를 비우지 않고', '실제 일에서는 돌아가는 그래프를 비우고 처음부터 다시 넣지 않습니다'),
                  ('새로 만들지 말고 찾아서', '함께 쓰는 노드를 다시 만들면 두 벌이 되거나 유일 제약에 걸립니다')])
UNIT_EXPECT = R.ask(f'{NEW_CODE}가 들어와서 기존 질문 넷의 답이 늘어나는 곳이 있을 거야. expected.csv에 이미 적은 줄은 그대로 두고, {NEW_CODE} 때문에 새로 생기는 답만 원자료와 data/{DD.NEW_FOLDER}에서 찾아 더해 줘. '
                    f'그리고 현장이 새로 물어 온 다섯째 질문, 설비마다 {DD.NEW_GROUP} 계통에 어떤 구성 요소가 있고 거기 붙은 센서가 무엇을 재는지도 {DD.NEW_VALUES[0]}이랑 {DD.NEW_VALUES[1]}로 답을 찾아 더해 줘. '
                    '답으로는 구성 요소 이름, 센서 태그, 재는 것을 받을게. 근거는 지금까지처럼 그 줄을 찾을 수 있는 값으로 붙여 줘.')
UNIT_Q5 = R.ask(f'다섯째 질문을 쿼리로 물어볼게. {DD.NEW_VALUES[1]} 설비에서 계통이 {DD.NEW_GROUP}인 구성 요소와 거기 붙은 센서를 구성 요소 이름, 센서 태그, 재는 것으로 돌려주는 쿼리를 '
                'questions.cypher에 「// 질문 5」 아래 적어 줘. 구성 요소의 계통은 모델의 group 속성이야.')


# ───────────── 가이드 단계 ─────────────
def CYPHER(text):
    return F.block('cypher', text)


def then(cmd, ok, *blocks):
    """터미널 명령과 그 확인 줄 다음에 Browser 쿼리 블록들 — 명령을 먼저 하고 Browser로 넘어가는 차례대로."""
    return F.command_block(cmd) + '<p class="check">' + F.inline(ok) + '</p>' + ''.join(blocks)


def steps(practical=False):
    S = G.section
    files = [('`data/`', '보전팀이 보낸 원자료(설계 실습과 같은 표 넷과 현장 메모)'),
             ('`data/model/`', '받은 모델 — 설계 실습처럼 지은 스키마 표 셋(`classes.csv` · `properties.csv` · `relations.csv`)'),
             ('`app/features/`', 'Codex와 함께 채울 쿼리 파일들과 기대 답 표'),
             ('`AGENTS.md`', 'AI가 지킬 공통 규칙. 「다 해 줘」처럼 정할 것을 넘기면 Codex가 되묻게 해 둔 것은 연습을 위한 장치다'),
             ('`run.py`', '실행 파일. 명령은 모두 `python run.py`로 시작한다')]
    mine = ('<details><summary>설계 실습에서 지은 내 모델로 해 보려면</summary>'
            + G.paragraph('받은 `data/model/`의 세 파일을 다른 폴더에 따로 옮겨 두고, 설계 실습 폴더의 `app/features/`에 있는 `classes.csv` · `properties.csv` · `relations.csv` 세 파일을 `data/model/`에 넣습니다. '
                          '`python run.py`로 넘길 줄의 이름이 내 클래스 · 관계 이름으로 나오면 됩니다. 아래 단계의 레이블과 관계 이름은 내 모델의 이름으로 바꿔 읽습니다.')
            + '</details>')
    out = [
        S('폴더 열고 랩 DB 켜기', [G.plan(
            '받은 랩 폴더를 VS Code로 열고, 받은 모델을 본 뒤 이 폴더 전용 그래프 DB(랩 DB)를 켠다.',
            ['여는 차례는 설계 실습과 같다', ('랩 폴더 안은 이렇게 짜여 있다', [f'{n} — {w}' for n, w in files]), 'Docker Desktop이 켜져 있어야 랩 DB가 뜬다'],
            ['VS Code에서 **파일(File) → 폴더 열기(Open Folder)**로 안쪽 `graph-lab` 폴더를 연다. ' + G.TRUST,
             '**터미널(Terminal) → 새 터미널(New Terminal)**을 열고 첫 명령으로 받은 모델을 보자. 클래스 · 관계마다 넣을 줄이 몇 줄이고 어떤 이름으로 넘어가는가?',
             '둘째 명령으로 랩 DB를 켜자. Neo4j Browser가 열리면 주소 그대로 **Connect**를 누른다'], ai=False)],
          lead=mine, cmd='python run.py',
          followup=[('python run.py db', G.ok('「랩 DB 준비 완료」와 Browser 주소가 나오고 Neo4j Browser가 열리면 됩니다. Browser 창은 닫지 않고 둡니다.'))],
          check=G.ok('받은 모델의 클래스와 관계, 넘길 줄(`$Asset` 같은 이름과 줄 수)이 나오면 됩니다.'), ai=0),
        S('기대 답 먼저 적기', [G.plan(
            '쿼리로 묻기 전에 보전팀 질문 넷에 어떤 답이 나와야 하는지 원자료에서 먼저 적어 둔다.',
            ['`expected.csv`(미리 적어 두는 기대 답 표)는 비어 있다', '질문 넷은 설계 실습과 같다 — 넷째는 어느 날보다 먼저 설치한 설비의 한계가 적힌 센서', G.CODEX_PLACE],
            ['새 대화를 열고, 하려는 일부터 말하자', '질문마다 물어볼 값 둘과 답으로 받을 것을 정해 말하고, 근거는 그 줄을 찾을 수 있는 값으로 받자',
             '근거 두세 줄을 편집기에서 그 값으로 찾아 열어 보자'])],
          asks=(EXPECT,), check=G.ok('`expected.csv`에 질문마다 물을 값 둘의 답이 있고, 열어 본 근거 줄의 값이 답과 같으면 됩니다.'), ai=1),
        S('유일 제약 걸고 막히는 것 보기', [G.plan(
            '넣기 전에 클래스마다 식별자에 유일 제약을 걸고, 같은 식별자의 노드를 한 번 더 만들면 DB가 막는 것을 Browser에서 본다.',
            ['랩 DB는 비어 있다', '`constraints.cypher`는 비어 있다'],
            ['제약 쿼리를 Codex에게 받아 `constraints.cypher`에 적게 하고, 아래 첫 명령으로 랩 DB에 보내자',
             'Browser에서 같은 설비 노드를 CREATE로 두 번 만들어 보자. 두 번째는 어떻게 되는가?', '설비 노드가 몇 개 남았는지 세어 보자'])],
          asks=(CONSTRAINT,),
          extra=then('python run.py constraints', G.ok('쿼리마다 「제약 걸음 1」이 나오면 됩니다.'),
                     CYPHER("CREATE (:Asset {id: 'HYD-01'})"), CYPHER("CREATE (:Asset {id: 'HYD-01'})"), CYPHER('MATCH (a:Asset) RETURN count(a)')),
          check=G.ok('첫 CREATE는 노드를 만들고, 같은 쿼리를 한 번 더 실행하면 Neo4j가 이미 같은 id의 노드가 있다는 오류를 내며, 설비 노드는 1개만 남으면 됩니다. 남은 노드는 넣는 쿼리가 MERGE로 찾아 씁니다.'), ai=1),
        S('넣는 쿼리 초안 받고 다듬기', [G.plan(
            '받은 모델대로 노드와 연결선을 넣는 쿼리를 Codex에게 초안으로 받아, 이론의 기준으로 따져 고친 판만 `load.cypher`에 적게 한다.',
            ['넘어오는 줄의 이름과 칸을 첫 단계에서 봤다', '`load.cypher`는 비어 있다'],
            ['초안은 파일에 적지 말고 대화로 받자', '따질 것: 레이블 · 관계 이름이 모델과 같은가 · CREATE인가 MERGE인가 · MERGE의 패턴에 식별자만 적었나 · 화살표 방향이 모델과 같은가 · 날짜라고 적은 값을 날짜로 넣는가',
             '고칠 곳과 까닭을 평소 말로 전해 고친 판을 적게 하자'])],
          asks=(LOAD_DRAFT, LOAD_PICK), check=G.ok('`load.cypher`에 내가 말한 대로 고친 쿼리가 적혀 있으면 됩니다.'), ai=2),
        S('넣고 들어간 것 확인하기', [G.plan(
            '넣는 쿼리를 랩 DB에 보내고, 「넣었다」와 「다 들어갔다」가 같은지 Neo4j가 돌려준 개수와 Browser 쿼리로 본다.',
            ['제약을 걸었고 `load.cypher`가 있다'],
            ['아래 명령의 출력에서 쿼리마다 만든 노드 · 관계 수가 넘긴 줄 수와 맞는가?',
             'Browser에서 구성 요소 노드를 세어 `components.csv`의 줄 수와 견주자',
             '설치일이 날짜로 들어갔는지 `valueType`으로 보자',
             'Neo4j가 오류를 냈거나 개수가 다르면 그 출력을 Codex에게 붙여 주고 까닭부터 묻자'], ai=False)],
          asks=(LOAD_STUCK,),
          extra=then('python run.py load', G.ok('Neo4j가 오류 없이 쿼리마다 만든 노드 · 관계 수를 돌려주면 됩니다.'),
                     CYPHER('MATCH (c:Component) RETURN count(c)'), CYPHER('MATCH (a:Asset) RETURN a.code, a.installed, valueType(a.installed)')),
          check=G.ok('Browser에서 센 구성 요소 수가 `components.csv`의 줄 수(35)와 같고, 설치일의 값 종류가 `DATE NOT NULL`(날짜)로 나오면 됩니다.'), ai=0),
        S('그래프 보고 MATCH · WHERE 쳐 보기', [G.plan(
            '넣은 그래프를 Browser에서 눈으로 보고, MATCH · RETURN · WHERE를 손으로 쳐서 패턴이 어떻게 노드와 관계를 찾는지 익힌다.',
            ['그래프가 들어 있다'],
            ['설비 하나에서 구성 요소와 센서로 이어진 모습을 그림으로 보자', '조건(WHERE)을 바꿔 가며 결과 줄이 어떻게 달라지는지 보자',
             '화살표 방향을 거꾸로 적으면 무엇이 나오는지 보자'], ai=False)],
          extra=CYPHER("MATCH (a:Asset {code: 'HYD-01'})-[:HAS_COMPONENT]->(c:Component)-[:HAS_SENSOR]->(s:Sensor) RETURN a, c, s")
          + CYPHER('MATCH (s:Sensor) WHERE s.limit IS NOT NULL RETURN s.id, s.limit')
          + CYPHER("MATCH (c:Component)-[:HAS_COMPONENT]->(a:Asset {code: 'HYD-01'}) RETURN c"),
          check=G.ok('첫 쿼리는 설비 하나에 구성 요소와 센서가 이어진 그림이, 둘째는 한계가 적힌 센서만, 셋째는 방향이 거꾸로라 결과가 없음(no records)이 나오면 됩니다.'), ai=0),
        G.closing(S('질문 넷을 Cypher로 묻기', [G.plan(
            '질문마다 Codex에게 쿼리를 받아 Browser에서 실행하고, 기대 답과 견준다. 물을 값을 바꿔 한 번 더 물어 같은 쿼리로 답이 나오는지도 본다.',
            ['`questions.cypher`는 비어 있다', '`expected.csv`에 질문 넷의 기대 답이 있다'],
            ['질문 하나씩 쿼리를 받자. 관계 이름과 방향은 모델 그대로', '받은 쿼리를 Browser에 붙여 넣어 실행하고, 결과 줄을 기대 답과 견주자. 글자나 차례가 달라도 가리키는 것이 같으면 된다',
             'Browser에서 쿼리 안의 물을 값을 다른 값으로 바꿔 한 번 더 실행하자', '0줄이거나 기대 답과 다르면 결과와 기대를 함께 보여 주고 까닭부터 묻자',
             '끝으로 아래 명령으로 다시 넣어 보자. 같은 것이 한 벌 더 생기는가?', G.KEEP])],
          asks=(Q1, Q2, Q3, Q4), cmd='python run.py load',
          check=G.ok('질문 넷의 결과가 물을 값마다 기대 답과 같은 대상을 가리키고, 다시 넣었을 때 쿼리마다 「바뀐 것 없음」이거나 「속성 씀」만 나오면 됩니다.'), ai=4),
            G.paragraph('**내 말로** 유일 제약이 무엇을 막았는지, 넣는 쿼리를 왜 MERGE로 · 날짜로 고쳤는지, 질문마다 패턴이 어느 쪽에서 어느 쪽으로 따라갔는지 말해 봅니다.')),
    ]
    return out + ([unit_step()] if practical else [])


def unit_step():
    """실전반 끝 단계(코딩랩 K-10) — 돌아가는 그래프에 새 설비만 더하고, 기존 질문과 새 질문을 묻는다."""
    return G.section('돌아가는 그래프에 새 설비 더하기', [G.plan(
        f'랩 DB를 비우지 않고 나중에 받은 설비({NEW_CODE})만 더한다. 이미 있는 모델 · 부품 노드는 새로 만들지 않고 찾아 잇는지 따지고, 기존 질문과 새 질문을 쿼리로 묻는다.',
        [f'`data/{DD.NEW_FOLDER}/`에 {NEW_CODE}의 설비 · 구성 요소 · 센서 표와 메모가 있다. 메모 끝에 현장이 새로 묻는 것이 있다',
         '받은 모델에는 구성 요소의 계통(group)이 있다', '`add_unit.cypher`는 비어 있다'],
        ['더하는 쿼리를 받자. 이미 있는 노드를 CREATE하면 어떻게 될까?', '아래 첫 명령으로 더하고, Browser에서 설비 · 구성 요소 · 센서 · 모델 · 부품 노드 수가 어떻게 바뀌었는지 세어 보자',
         f'기대 답에 {NEW_CODE} 몫과 새 질문의 답을 더하게 하고, 새 질문의 쿼리를 받아 Browser에서 묻자. 기존 질문도 다시 물어 늘어난 줄을 보자'])],
        asks=(UNIT_ADD, UNIT_EXPECT, UNIT_Q5), cmd='python run.py add',
        extra=CYPHER('MATCH (n) RETURN labels(n)[0] AS 클래스, count(n) AS 개수'),
        check=G.ok(f'Neo4j가 오류 없이 만든 개수를 돌려주고, Browser에서 설비 · 구성 요소 · 센서만 늘고 모델 · 부품은 그대로이며, 질문의 결과가 기대 답과 같은 대상을 가리키면 됩니다.'), ai=3)


def build(folder, course='통합반'):
    """학생 폴더 하나를 쓴다. 실전반 = 계통 속성을 더한 모델 · data/new_unit/ · add_unit.cypher · `python run.py add` · 가이드 끝 한 단계."""
    if course not in ('통합반', '실전반'):
        raise ValueError(f'과정 「{course}」 — 통합반 · 실전반 가운데 하나입니다.')
    practical = course == '실전반'
    folder = Path(folder)
    DD.write(folder / 'data')
    for name, text in model(practical).items():
        F.write(folder / 'data/model' / name, text)
    columns = DL.provided_columns()
    F.write(folder / 'app/features/expected.csv', DL.TEMPLATES['expected.csv'] + '\n' + ','.join(columns['expected.csv']) + '\n')
    for name, head in TEMPLATES.items():
        F.write(folder / 'app/features' / name, head)
    actions = (PROVIDED / 'actions.py').read_text(encoding='utf-8')
    run = (PROVIDED / 'run.py').read_text(encoding='utf-8')
    if practical:
        DD.write_new_unit(folder / 'data' / DD.NEW_FOLDER)
        F.write(folder / 'app/features' / UNIT_TEMPLATE[0], UNIT_TEMPLATE[1])
        actions += (PROVIDED / 'new_unit.py').read_text(encoding='utf-8')
        line = next(x for x in run.splitlines() if x.startswith('python run.py load'))
        run = run.replace(line, line + '\npython run.py add           app/features/add_unit.cypher의 쿼리를 랩 DB에 보낸다 — 나중에 받은 자료(data/new_unit/)로 새로 생긴 줄만 넘긴다', 1)
    if run.count('#UTF8_OUT#\n') != 1:
        raise ValueError('session2_graph_design/run.py의 #UTF8_OUT# 자리가 하나가 아닙니다.')
    F.write(folder / 'run.py', run.replace('#UTF8_OUT#\n', F.UTF8_OUT))
    F.write(folder / 'app/utils/design.py', (DL.PROVIDED / 'design.py').read_text(encoding='utf-8'))
    F.write(folder / 'app/utils/graphlab.py', (PROVIDED / 'graphlab.py').read_text(encoding='utf-8'))
    F.write(folder / 'app/utils/actions.py', actions)
    F.write(folder / 'app/utils/db.py', GP.renamed(GP.db_source(), DB_TERMS))
    F.write(folder / 'app/ui/show.py', (PROVIDED / 'show.py').read_text(encoding='utf-8'))
    write_metadata(folder, TITLE, PURPOSE, extra_rules=DB_RULE, readme_file=False)
    lab_steps = steps(practical)
    F.write_guide(folder, G.render(TITLE, PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': TITLE, 'kind': 'graph-v3'}, lab_steps
