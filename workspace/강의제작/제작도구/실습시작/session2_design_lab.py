"""통합반 2회차 설계 랩(ontology-lab) 새 판 — 설계안(작업/2026-12-07_통합2-설계랩-다시짜기/설계안.md) 3 · 4 · 7 · 12-2절.

학생은 빈 표에서 클래스 · 속성 · 관계와 식별자를 직접 정하고, 그 표대로 원자료를 인스턴스로 넣어(넣기 전 검증), 원자료에서 먼저 적은 기대 답과 질문의 답을 줄 수까지 견준다.
학생마다 표가 달라도 되고, 판정은 「넣기 전 검증 통과 + 기대 답과 같음」뿐이다. 판정 로직 · 정답 표 · 기대 답은 학생 폴더에 없다(코딩랩 K-4).

- 자료: data_session2_design(깨끗한 자료 — 07도 같이 쓴다)
- 제공 코드: session2_design/ 폴더의 파일을 그대로 학생 폴더에 넣는다(design.py · actions.py → app/utils/, run.py → 루트). 결과 화면 코드(results.py · render.py)는
  다른 2회차 랩과 같은 원본(build_session2_projects.result_sources(strict=True))이다. 누가 해도 같은 일반 로직뿐이고 특정 클래스 · 칸 이름을 박지 않는다.
- 07(graph-lab)의 제공 모델도 같은 꼴(session2_design/design.py의 schema_json · fill)로 만든다 — 07을 고치는 작업이 이 함수를 쓴다.

build_session2_projects.build_ontology(folder, '통합반')가 build()를 부른다. 3 · 4회차가 기대는 옛 함수(data_session2 · session2_answers · design_model 등)는 쓰지 않는다.
"""
from pathlib import Path

import data_session2_design as DD
import lab_frame as F
import session2_project_guides as G
import session2_requests as R
from project_layout import write_metadata

HERE = Path(__file__).resolve().parent
PROVIDED = HERE / 'session2_design'
TITLE = '설비 정보를 체계화하는 온톨로지 직접 설계하기'
PURPOSE = ('이론에서 배운 역량 질문 · 클래스 · 속성 · 관계 · 식별자로, 보전팀이 보낸 설비 자료를 보전팀의 역량 질문 셋에 답하는 온톨로지로 짓습니다. 온톨로지 → 에이전트 → 프로세스 가운데 첫 단계입니다. '
           '빈 표에서 스키마를 직접 정하고, 그 표대로 원자료를 인스턴스로 넣어 넣기 전 검증을 통과시킨 뒤, 원자료에서 먼저 적어 둔 기대 답과 역량 질문의 답을 견줍니다. '
           '표는 사람마다 달라도 되고, 역량 질문의 답이 기대 답과 줄 수까지 같으면 됩니다.')

# 빈 틀 다섯 — 맨 위 # 한 줄에 칸 뜻만(값 · 예 없음, 식별자도 자리표시만 — 코딩랩 K-4 · K-6). 열 이름은 제공 코드(design.HEADERS)와 같아야 한다.
TEMPLATES = {
    'classes.csv': '# 클래스마다 한 줄. 클래스 = 영어 한 낱말(첫 글자 대문자) · 뜻 = 이 클래스가 무엇인지 우리말 한 문장 · 원자료_표 = 이 클래스의 인스턴스를 만들 data/의 표(그 표의 한 줄이 인스턴스 하나) · '
                   '식별자 = 그 표의 칸 이름을 중괄호에 넣어 지은 꼴({칸} 또는 {칸}:{칸}) · 까닭 = 이렇게 정한 까닭',
    'properties.csv': '# 속성마다 한 줄. 클래스 = 클래스 표의 이름 · 속성 = 영어 소문자와 밑줄 · 원자료_칸 = 그 값이 오는 원자료 표의 칸 이름 · 자료형 = 글자 · 수 · 날짜 · '
                      '필수 = 예(모든 인스턴스에 값이 있어야 함) 또는 아니오 · 까닭 = 이렇게 정한 까닭',
    'relations.csv': '# 관계마다 한 줄. 관계 = 영어 대문자와 밑줄 · 읽는_말 = 「시작 → 읽는 말 → 종료」로 읽히는 우리말 · 시작 · 종료 = 클래스 표의 이름(시작 클래스 · 종료 클래스) · 카디널리티 = 시작 쪽 수:종료 쪽 수(1 · N · M) · '
                     '적어도_하나 = 없음 · 시작마다 · 종료마다 · 양쪽 · 원자료_표 = 한 줄이 연결 하나가 되는 data/의 표 · 시작_식별자 · 종료_식별자 = 그 표의 칸으로 시작 · 종료 인스턴스의 식별자를 지은 꼴 · 까닭 = 이렇게 정한 까닭',
    'questions.csv': '# 질문마다 한 줄. 번호 = 숫자 · 질문 = 묻는 말 · 물을_값 = 물어볼 값(여럿이면 | 로 이음) · 출발 = 클래스.속성(물을 값과 견줄 속성) · '
                     '조건 = 길 위의 클래스에 거는 조건(없으면 비움 · 여럿이면 ;로 이음) · 볼_것 = 답으로 볼 클래스.속성(여럿이면 | 로 이음) · 까닭 = 이렇게 정한 까닭',
    'expected.csv': '# 답 한 줄마다 한 줄 — 원자료에서 먼저 찾아 적는 기대 답. 번호 = 질문 번호 · 물을_값 = 그 질문의 물을 값 하나 · 답 = 볼_것 차례대로 값을 | 로 이음(빈 값은 「없음」) · '
                    '근거 = 파일 이름과 그 줄을 찾는 값(표 둘이면 ;로 이음)',
}

# AI가 지킬 이 랩의 줄(설계안 4절 규칙 1~5). 설계 내용(무엇을 클래스로 · 식별자 · 필수 · 방향)과 자료의 처리는 적지 않는다(K-6).
LAB_RULES = (
    '- 스키마 표(`app/features/classes.csv` · `properties.csv` · `relations.csv`)와 `questions.csv`에는 학생이 검토해 고른 판만 적는다. 초안을 부탁받으면 파일은 쓰지 않고 대화에 표 모양으로 보이며, '
    '줄마다 까닭과 그 줄로 답해지는 질문을 붙인다. 학생이 받아들일 줄 · 고칠 곳과 까닭을 말하면 그 판을 적고 까닭 칸에 학생의 말을 적는다. '
    '「알아서 다 해 줘」 · 「추천대로 다 적어」처럼 검토 없이 넘기면 쓰지 않고, 어느 줄을 왜 그렇게 정할지 학생이 고르게 되묻는다.\n'
    '- 스키마 표 셋과 `questions.csv`는 한 묶음으로 적고 멈춘다. `python run.py` 명령은 AI가 실행해 실제 결과를 보인다(랩 DB 없음).\n'
    '- `app/features/expected.csv`의 기대 답은 원자료에서 찾아 근거와 함께 적고, 학생이 근거 줄 몇 곳을 열어 확인하게 한다. '
    '결과 화면이나 `output/`의 답을 옮기지 않고, 결과가 기대와 다르면 기대를 고치기 전에 원인을 원자료 줄로 먼저 보인다.\n'
    '- `output/`은 손으로 고치지 않는다.\n'
    '- 검사가 글자 그대로 견주는 모양 약속(무엇을 고를지는 정하지 않는다): 클래스는 영어 한 낱말(첫 글자 대문자), 속성은 영어 소문자와 밑줄, 관계는 영어 대문자와 밑줄(우리말 뜻은 `뜻` · `읽는_말` 칸). '
    '식별자 꼴은 `{칸 이름}`(그 표 첫 줄의 칸 이름 그대로)을 잇고, 관계의 시작_식별자 · 종료_식별자 꼴은 그 클래스의 식별자 꼴과 조각 수 · 잇는 글자가 같다. '
    '자료형은 글자 · 수 · 날짜(YYYY-MM-DD), 필수는 예 · 아니오, 카디널리티는 「시작 쪽 수:종료 쪽 수」로 1:1 · 1:N · N:1 · N:M(1은 많아야 하나), 적어도_하나는 없음 · 시작마다 · 종료마다 · 양쪽. '
    '`questions.csv`의 출발은 `클래스.속성`(뒤에 이르다 · 늦다 · 작다 · 크다를 붙이면 물을 값과 견줌), 조건은 `클래스.속성 있음` · `클래스.속성 같다 값`을 `;`로 잇고, 볼_것 · 물을_값 여럿은 ` | `로 잇는다. '
    '길은 적지 않는다(길이 둘 이상이라고 멈추면 조건에 `관계이름 지남`). '
    '`expected.csv`는 답 한 줄에 한 줄, 답은 볼_것 차례대로 ` | `로 잇고 빈 값은 「없음」이며, 관계가 볼_것까지 끝까지 이어지는 것만 답 줄이 된다. '
    '근거는 `파일 이름 · 그 줄을 찾는 값 · 값`(한 줄만 가리키게, 표 둘이면 `;`로 이음)이고 줄 번호는 쓰지 않는다.')
UTF8_FROM = '`app/features/`의 표(CSV)는 맨 위에서 `#`으로 시작하는 줄(`decisions.csv`는 두 줄, 나머지 표는 한 줄)을 모두 글 그대로 두고'
UTF8_TO = '`app/features/`의 표(CSV)는 맨 위에서 `#`으로 시작하는 한 줄을 글 그대로 두고'

DATA_LINE = ('`data/`', '받은 자료. 읽기만 한다. 설비 · 구성 요소 · 센서 · 예비 부품 표 넷과 현장 메모(`field_notes.md`)가 있다')


def utf8_rule(rule):
    """모든 2회차 랩이 쓰는 파일 쓰기 줄(build_session2_projects.UTF8_RULE)을 이 랩의 표 꼴(# 줄 하나)로 — 그 밖의 글은 그대로."""
    if rule.count(UTF8_FROM) != 1:
        raise ValueError('UTF8_RULE의 # 줄 문장이 바뀌었습니다 — 이 랩의 줄로 바꿀 자리를 다시 봅니다.')
    return rule.replace(UTF8_FROM, UTF8_TO)


def agents_rules(rule):
    return LAB_RULES + '\n' + utf8_rule(rule)


# 모든 랩의 공통 줄(project_layout.AI_RULES)은 예 줄을 「파일:줄」로 시킨다. 이 랩은 줄 번호 대신 그 줄을 찾는 값으로 받으므로(AI는 줄 번호를 세다 틀린다 — 장난감 시험 v80),
# 쓴 AGENTS.md에서 그 줄만 갈아 끼운다. 공통 줄은 다른 랩이 쓰므로 고치지 않는다.
EXAMPLE_FROM = '- 사람이 자료를 물으면 구조·특징·어긋난 곳을 실제 예 줄(파일:줄)과 개수와 함께 보여, 사람이 몇 줄 열어 확인할 수 있게 한다.'
EXAMPLE_TO = ('- 사람이 자료를 물으면 구조·특징·어긋난 곳을 실제 예 줄과 개수와 함께 보여, 사람이 몇 줄 열어 확인할 수 있게 한다. '
              '예 줄은 줄 번호 대신 그 줄을 찾는 값(설비 코드 · 태그 · 품번)으로 짚고, 개수는 눈으로 세지 않고 코드로 세어 보인다.')

# 결과 화면 코드(results.py)는 2 · 3 · 4회차 랩이 같이 쓰는 원본이라 랩 DB · 쿼리 · Cypher 그림 함수까지 들어 있다. 이 랩 폴더에는 이 랩의 제공 코드가 실제로 부르는 것만 남긴다
# (폴더 전체를 읽는 Codex에게 이 랩에 없는 랩 DB · 쿼리의 단서를 주지 않게 — 설계안 1절). 고를 때는 AST로 이름을 따라가고, 남긴 글은 컴파일되는지 본다.
DOC_FIX = {'"""단계를 멈추는 알려진 까닭(계약 어긋남 · 랩 DB 꺼짐). 글은 그대로 화면에 빨갛게 쓴다."""':
           '"""단계를 멈추는 알려진 까닭(표 꼴 어긋남 · 표를 고친 뒤 아직 넣지 않음 · 없는 파일). 글은 그대로 화면에 빨갛게 쓴다."""',
           '"""`app/features/` 파일 안에서 이 단계 몫이 아직 비었음(예: 조회 파일에 이 질문의 조회가 아직 없음). 해당 조회를 작성한 뒤 실행한다."""':
           '"""`app/features/`의 표에 이 단계 몫이 아직 비었음(예: 클래스 표나 질문 표에 줄이 아직 없음). 그 표를 채운 뒤 실행한다."""'}


def own_results(utilities, users):
    """results.py 원본 → 이 랩이 쓰는 이름만 남긴 글. users = 이 랩의 제공 코드 글(design · actions · run · render).
    쓰는 이름 = 제공 코드가 `results.이름` · `R.이름`으로 부르거나 `from app.utils.results import`로 가져온 이름, 그리고 남긴 정의가 다시 부르는 이름."""
    import ast
    import re
    tree = ast.parse(utilities)
    defined = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            defined[node.name] = node
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    defined[target.id] = node
    wanted = set()
    for text in users:
        nodes = list(ast.walk(ast.parse(text)))
        alias = set()      # 이 파일에서 results 모듈을 가리키는 이름(`from app.utils import results as R` 같은 것) — 같은 이름의 지역 변수는 세지 않는다
        for node in nodes:
            if isinstance(node, ast.ImportFrom) and node.module == 'app.utils.results':
                wanted |= {a.name for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module == 'app.utils':
                alias |= {a.asname or a.name for a in node.names if a.name == 'results'}
        wanted |= {node.attr for node in nodes if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in alias}
    missing = sorted(wanted - set(defined))
    if missing:
        raise ValueError(f'이 랩의 제공 코드가 부르는 {missing}이 결과 화면 코드(results.py 원본)에 없습니다.')
    keep, todo = set(), list(wanted)
    while todo:
        name = todo.pop()
        if name in keep:
            continue
        keep.add(name)
        todo += [n.id for n in ast.walk(defined[name]) if isinstance(n, ast.Name) and n.id in defined and n.id not in keep]
    lines = utilities.splitlines(keepends=True)
    out, last = [], 0
    for node in tree.body:
        start = (node.decorator_list[0].lineno if getattr(node, 'decorator_list', None) else node.lineno) - 1
        name = node.name if isinstance(node, (ast.FunctionDef, ast.ClassDef)) else next((t.id for t in getattr(node, 'targets', []) if isinstance(t, ast.Name)), None)
        if name is None or name in keep:      # import · 남길 정의 — 앞의 빈 줄 · 주석 줄과 함께
            out += lines[last:node.end_lineno]
        last = node.end_lineno
    out += lines[last:]
    text = ''.join(out)
    used = {n.id for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Name)}
    head = re.search(r'^import ([\w, ]+)$', text, re.M)      # 쓰지 않게 된 표준 모듈은 import 줄에서 뺀다
    if head:
        mods = [m.strip() for m in head.group(1).split(',')]
        kept = [m for m in mods if m in used]
        text = text.replace(head.group(0) + '\n', ('import ' + ', '.join(kept) + '\n') if kept else '', 1)
    for old, new in DOC_FIX.items():
        if text.count(old) != 1:
            raise ValueError(f'결과 화면 코드의 설명 「{old[:30]}…」이 {text.count(old)}곳입니다 — 원본 설명이 바뀌었는지 봅니다.')
        text = text.replace(old, new)
    compile(text, 'results.py', 'exec')
    return text


# ───────────── 「정답 보기」의 부탁 글 — 설계안 12-2절 그대로 ─────────────
LOOK_VAGUE = R.ask('자료 좀 정리해 줘.')
LOOK_FULL = R.ask('보전팀이 자주 묻는 것에 바로 답할 수 있는 설비 지식을 만들려고 해. 보전팀이 표 네 개랑 현장 메모를 보내왔는데, 나는 아직 이 자료가 어떻게 생겼는지 몰라. 그래서 자료부터 알고 싶어. '
                  '파일마다 뭐가 들어 있는지 처음 보는 사람도 알기 쉽게 설명해 주고, 어느 파일에서 봤는지랑 표끼리 어떤 칸으로 이어지는지도 알려 줘. '
                  '같은 이름이 여러 번 나오거나 비어 있는 칸, 같은 걸 다르게 적었거나 단위가 섞인 곳처럼 눈여겨볼 곳이 있으면 몇 개인지랑 예 줄도 같이 보여 줘. 개수는 눈으로 세지 말고 코드로 세 주고, 예 줄은 줄 번호 대신 그 줄을 찾을 수 있는 값으로 알려 줘. '
                  '메모에 보전팀이 알고 싶다고 적은 것도 짚어 주고, 다음에 뭐부터 하면 좋을지 까닭이랑 같이 추천해 줘. 고르는 건 내가 할게. 지금은 알아보기만 할 거라 파일은 바꾸지 마.',
                  [('설비 지식을 만들려고 해', '무엇을 하려는지 알려 주면 그 일에 맞춰 자료를 읽고 답합니다'),
                   ('아직 이 자료가 어떻게 생겼는지 몰라', '내가 무엇을 아직 모르는지 알려 주면 거기에 맞춰 설명합니다'),
                   ('몇 개인지랑 예 줄도', '개수와 예 줄이 있으면 그 줄만 열어 봐도 설명을 믿을지 알 수 있습니다'),
                   ('코드로 세 주고', 'AI가 글을 읽으며 센 개수는 틀리기 쉽습니다. 코드로 세면 자료가 커도 정확합니다'),
                   ('그 줄을 찾을 수 있는 값으로', 'AI는 줄 번호를 세다 틀리기 쉽습니다. 설비 코드나 태그 같은 값이면 편집기에서 그 값으로 찾아 바로 열 수 있습니다'),
                   ('고르는 건 내가 할게', '무엇을 만들려는지와 사정은 내가 가장 잘 알기에, 정하는 것은 사람의 몫입니다'),
                   ('파일은 바꾸지 마', '지금은 알아보기만 하는 단계입니다')],
                  note='새 대화를 열고 보냅니다.')
LOOK_MORE = R.ask('구성 요소 표에서 같은 이름이 여러 번 나오는 게 있다고 했지? 어떤 이름이 몇 번씩 나오는지, 그 줄도 몇 개 보여 줘.',
                  note='답을 보고 궁금해진 곳이 있을 때만 보냅니다. 궁금한 곳은 사람마다 다르니 내가 본 답에 맞게 바꿉니다.')
EXPECT = R.ask('보전팀이 보낸 자료로 보전팀 질문에 답할 수 있는 설비 지식을 지어 보려고 해. 나중에 맞게 답하는지 견줘 보려고, data 폴더 현장 메모 끝에 있는 보전팀 질문 셋의 답을 원자료에서 먼저 찾아 두고 싶어. '
               '질문 1은 HYD-01이랑 HYD-04로, 질문 2는 유온이랑 토출 압력으로, 질문 3은 커플링 탄성체랑 펌프 축 씰 키트(고온형 FKM)로 물어볼게. '
               '답으로는 질문 1은 구성 요소 이름이랑 센서 태그를, 질문 2는 설비 코드, 설비 모델, 정상값, 한계를, 질문 3은 설비 코드랑 구성 요소 이름을 받을게. '
               '이 차례대로 expected.csv에 적어 주고, 줄마다 그 값을 어느 파일의 어느 줄에서 찾았는지, 줄 번호 말고 설비 코드나 태그처럼 그 줄을 찾을 수 있는 값으로 붙여 줘. 몇 줄은 내가 찾아 열어서 맞는지 볼게.',
               [('먼저 찾아 두고 싶어', '결과를 보고 적으면 틀린 결과도 맞아 보입니다. 채점하려면 답안지가 먼저 있어야 합니다'),
                ('답으로는', '무엇을 답으로 볼지는 내가 정합니다. 말하지 않으면 Codex가 짐작한 칸으로 답안지를 적습니다'),
                ('줄 번호 말고', 'AI는 줄 번호를 세다 틀리기 쉽습니다. 그 줄을 찾는 값이면 편집기에서 바로 찾아 열 수 있습니다'),
                ('몇 줄은 내가 찾아 열어서', '기대 답은 원자료의 사실을 옮기는 일이라, 몇 곳을 열어 확인해 두면 믿을 수 있습니다')],
               note='새 대화를 열고 보냅니다. 물을 값은 02단계에서 Codex가 짚어 준 답을 보고 내가 고른 값으로, 답으로 받을 것은 내가 정한 대로 바꿉니다.')
FIRST = R.ask('질문 1부터 작게 지어 보려고 해. 어느 설비의 어느 구성 요소에 어떤 센서가 붙어 있는지 묻는 질문이니까, 설비 · 구성 요소 · 센서를 클래스로 두고, 설비가 구성 요소를 가지고 구성 요소에 센서가 붙는 관계 둘로 이을게. '
              '설비는 equipment.csv 한 줄이 하나고 설비 코드로 가리키면 돼. 구성 요소는 components.csv 한 줄이 하나인데, 같은 이름이 설비마다 있으니까 설비 코드랑 이름을 같이 써서 가리키고, '
              '센서도 sensors.csv 한 줄이 하나인데 태그가 설비마다 같으니까 설비 코드랑 태그를 같이 써서 가리킬게. 설비와 구성 요소는 구성 요소 표 한 줄마다, 구성 요소와 센서는 센서 표 한 줄마다 이어지고, '
              '센서가 어느 구성 요소에 붙었는지는 센서 표의 붙은곳 칸으로 찾아. 설비 하나에 구성 요소 여럿, 구성 요소 하나에 센서 여럿이야. '
              '구성 요소는 꼭 어느 설비에 있고 센서도 꼭 어느 구성 요소에 붙어 있지만, 센서가 하나도 없는 구성 요소도 있으니까 그쪽은 꼭이 아니야. '
              '속성은 질문 1에 쓰는 이름이랑 코드만 넣고, 다 글자에 꼭 있어야 하는 값으로 해 줘. '
              '질문 1은 설비 코드에서 출발해서 구성 요소 이름이랑 센서 태그를 답으로 볼게. 거는 조건은 없고, 물을 값은 기대 답에 적은 두 설비야. '
              '이대로 스키마 표 셋이랑 질문 표 첫 줄을 적어 줘. 까닭 칸에는 내가 말한 까닭을 적고.',
              [('같은 이름이 설비마다 있으니까', '이름만으로는 하나를 가리키지 못합니다. 식별자는 하나만 가리켜야 합니다'),
               ('붙은곳 칸으로 찾아', '이름만 적어 두면 따라갈 수 없어, 붙은곳은 관계로 둡니다'),
               ('센서가 하나도 없는 구성 요소도 있으니까', '「적어도 하나」는 자료와 맞을 때만 둡니다'),
               ('설비 코드에서 출발해서', '질문 표에는 어디서 출발해 무엇을 답으로 볼지를 적습니다. 답으로 볼 것은 기대 답의 칸 차례와 같아야 견줄 수 있습니다'),
               ('까닭 칸에는 내가 말한 까닭을', '정한 것과 까닭이 파일에 남아야 다음에 열어도 압니다')],
              note='결정과 까닭은 내가 원자료 줄을 열어 보고 정한 대로 바꿉니다.')
ADD = R.ask('질문 1은 내가 지은 표로 답이 맞게 나왔어. 이제 질문 2랑 3에도 답하려면 이 표에 무엇을 보태야 할지 초안을 짜 줘. 지금 표는 그대로 두고, 두 질문에 답하는 데 필요한 것만 보태 줘. '
            '내가 줄마다 따져 볼 수 있어야 하니까 그 이상은 넣지 마. 따로 가리켜서 다른 것과 이어 가야 하는 대상이면 클래스로, 그 대상에 적어 두는 값이면 속성으로, 두 대상 사이의 이어짐이면 관계로 나누고, '
            '클래스는 하나를 가리킬 식별자, 속성은 값의 종류와 꼭 있어야 하는지, 관계는 방향과 몇 대 몇인지, 꼭 이어져 있어야 하는지를 같이 적어 줘. '
            '클래스로도 속성으로도 둘 수 있어서 사람마다 갈릴 곳은 두 판을 나란히 보여 주고, 판마다 질문에 어떻게 답하게 되는지 말해 줘. '
            '질문 표에 보탤 두 줄도, 답으로 볼 것을 기대 답의 칸 차례에 맞춰 같이 짜 줘. '
            '보탠 줄마다 어느 질문에 쓰이는지랑 자료 어디서 왔는지도 붙여 줘. 고르는 건 내가 할게. 아직 파일에는 적지 마.',
            [('두 질문에 답하는 데 필요한 것만', '내가 줄마다 따져 볼 수 있는 크기여야 맞는지 압니다'),
             ('따로 가리켜서 다른 것과 이어 가야 하는 대상이면 클래스로', 'AI는 우리 수업에서 배운 기준을 모르니 말로 풀어 넣습니다'),
             ('두 판을 나란히', '클래스냐 속성이냐는 질문이 정합니다. 판마다 질문에 어떻게 답하는지 보고 고릅니다'),
             ('기대 답의 칸 차례에 맞춰', '결과와 기대 답을 칸 차례대로 견주기 때문입니다'),
             ('아직 파일에는 적지 마', '초안은 대화로 받아 따진 뒤, 고른 판만 표에 적습니다')])
PICK = R.ask('초안 잘 봤어. 설비 모델은 클래스로 두는 판으로 갈게. 질문 2가 모델별로 정상값을 견주는 거라 모델을 따로 가리켜 이어 가는 게 낫겠어. 재는 것은 센서에 적는 값으로 둘게. '
             '그리고 한계는 비어 있는 줄이 꽤 있다고 했으니까 꼭 있어야 하는 값에서 빼 줘. 한계를 정하지 않은 센서도 있는 게 자료의 사실이니까. '
             '나머지는 초안대로 가고, 이렇게 고친 판으로 스키마 표랑 질문 표에 보태 적어 줘. 까닭 칸에는 내가 말한 까닭을 적고.',
             note='한쪽을 고른 글입니다. 초안을 따져 보고 다르게 골랐으면 고른 것과 까닭을 내 말로 바꿔 보냅니다.')
FOURTH = R.ask('질문 셋은 다 맞게 나왔어. 이번엔 설치한 지 오래된 설비부터 살펴보려고 질문을 하나 더 해 보려고 해. 어느 해보다 먼저 설치한 설비에서 한계가 적혀 있는 센서랑 그 한계를 알고 싶어. '
               '2020년보다 먼저랑 2021년보다 먼저, 두 가지로 물어볼게. 물을 값은 2020-01-01이랑 2021-01-01로 적고, 답으로는 설비 코드, 센서 태그, 한계를 받을게. '
               '설비 대장에 설치일이 있으니까, 이 질문의 답을 원자료에서 먼저 찾아 expected.csv에 넷째 질문으로 적어 줘. '
               '질문 표에도 넷째 줄을 더해 줘. 설비의 설치일에서 출발해서 물을 값보다 이른 설비를 고르고, 한계가 적혀 있는 센서만 보면 돼.',
               [('두 가지로 물어볼게', '다른 값으로 한 번 더 물어 같은 길로 답이 나오는지 봅니다'),
                ('설치일에서 출발해서', '어디서 출발해 무엇을 조건으로 걸지도 내가 정해 질문 표에 남깁니다')])
WIDEN = R.ask('넷째 질문을 물었더니 설비에 설치일이 없다고 멈췄어. 처음 표를 질문에 쓰이는 것만으로 지어서 설치일을 안 넣었거든. 설치일을 설비에 적는 값으로 더해 줘. 이름은 질문 표 넷째 줄에 적은 그대로 쓰고. '
              '물을 값보다 이른지를 따져야 하니까 날짜로 두고, 네 대 모두 설치일이 적혀 있는 데다 비어 있으면 답에서 말없이 빠지니까 꼭 있어야 하는 값으로 해 줘.',
              [('날짜로 두고', '이르다 · 늦다를 따지려면 날짜여야 합니다'),
               ('비어 있으면 답에서 말없이 빠지니까', '꼭 있어야 하는지는 그 값이 없을 때 하려는 일을 못 하는지로 정합니다')])
STUCK_ASK = R.ask('검증에서 센서의 한계가 꼭 있어야 하는데 빈 줄이 28개라고 나왔어. 예로 짚은 sensors.csv 줄을 열어 보니 정말 한계 칸이 비어 있네. 한계를 정하지 않은 센서도 있는 것 같아. '
                  '이 칸을 꼭 있어야 하는 값으로 둘 때와 아닐 때 각각 어떤 일이 생기는지 알려 줘.',
                  note='검증 카드가 떴을 때만 보냅니다. 화면의 말과 내가 연 줄로 바꿉니다.')
STUCK_FIX = R.ask('꼭 있어야 하는 값에서 뺄게. 한계가 없는 센서도 있는 게 자료의 사실이니까. 그렇게 고쳐 줘.')


def steps():
    """가이드 단계(06-1 · 06-2 영상의 차례 — 설계안 6 · 7절). 막혔을 때 볼 부탁 글만 「정답 보기」에 둔다."""
    S = G.section
    return [
        G.setup('ontology-lab', DATA_LINE, '받은 원자료 표의 수와 줄 수가'),
        S('Codex에게 물어 자료 파악하기', [G.plan(
            '짓기 전에 받은 자료에 무엇이 어떻게 적혀 있는지 Codex에게 물어 알아 둔다. 같은 Codex도 부탁을 어떻게 쓰느냐에 따라 답이 달라지니, 막연한 부탁과 갖춘 부탁을 둘 다 보내 견준다.',
            ['`data/`에 표 넷과 현장 메모가 있다', G.CODEX_PLACE, '`AGENTS.md`에는 늘 지킬 규칙만 있다. 지금 하려는 일은 새 대화를 열 때마다 내가 먼저 말한다'],
            ['먼저 막연하게 「자료 좀 정리해 줘」라고만 보내 보자. 받은 답이 내게 필요한 것인지 무엇으로 판단할까?',
             ('새 대화를 열고 갖춰서 다시 부탁하자', ['무엇을 하려는가', '지금 어떤 상황이고 아직 무엇을 모르는가', '어떤 꼴로 받고 싶은가 — 파일마다 쉬운 설명 · 표끼리 이어지는 칸 · 눈여겨볼 곳의 개수와 예 줄',
                                              '다음에 무엇부터 할지 까닭과 함께', '고르는 건 누구인가', '지킬 것은 무엇인가']),
             '답이 짚은 줄 몇 개만 그 값으로 찾아 열어 보자'])],
          asks=(LOOK_VAGUE, LOOK_FULL, LOOK_MORE),
          check=G.ok('표마다 무엇이 들었고 표끼리 어느 칸으로 이어지는지, 보전팀의 역량 질문 셋이 무엇인지 내 말로 말할 수 있으면 됩니다.'), ai=2),
        S('기대 답 먼저 적기', [G.plan(
            '짓기 전에 보전팀의 역량 질문 셋에 어떤 답이 나와야 하는지 원자료에서 먼저 적어 둔다. 결과를 본 뒤에 적으면 틀린 결과도 맞아 보인다.',
            ['표마다 무엇이 들었는지 알았다', '`expected.csv`(미리 적어 두는 기대 답 표)와 `questions.csv`(질문 표)는 비어 있다',
             '질문마다 물어볼 값은 둘이다. 하나로 맞춰 보고, 다른 값으로 한 번 더 물어 같은 길로 답이 나오는지 본다'],
            [G.NEW_CHAT, '질문마다 물어볼 값 둘을 02단계에서 Codex가 짚어 준 답에서 고르자', '질문마다 무엇을 답으로 받을지 정해 그 차례대로 적게 하고, 근거는 줄 번호 말고 그 줄을 찾는 값(설비 코드 · 태그)으로 받자',
             '근거 두셋을 편집기에서 그 값으로 찾아 열어 보자. 다르면 그 줄을 고쳐 달라고 한다'])],
          asks=(EXPECT,), check=G.ok('`expected.csv`에 질문마다 물을 값 둘의 답이 있고, 열어 본 근거 줄의 값이 답과 같으면 됩니다.'), ai=1),
        S('역량 질문 하나로 스키마 표 한 장 짓기', [G.plan(
            '질문 1 하나에 필요한 것만 클래스 · 속성 · 관계로 나눠 표 한 장에 정한다. 먼저 하나를 직접 지어 봐야 뒤에서 AI의 초안을 따질 잣대가 생긴다.',
            ['기대 답을 적었다', '`classes.csv` · `properties.csv` · `relations.csv`(스키마 표 셋)는 비어 있다'],
            ['질문 1의 낱말을 나눠 보자. 따로 가리켜 이어 갈 대상은 **클래스**, 그 대상에 적는 값은 **속성**, 두 대상 사이 이어짐은 **관계**',
             '클래스마다 어느 표의 한 줄이 인스턴스 하나가 되는지, 무엇으로 하나를 가리킬지(**식별자**) 정하자. 같은 이름이 여러 설비에 있지 않은지 Codex가 짚은 줄로 확인한다',
             '관계는 문장으로 읽어 방향(시작 클래스 · 종료 클래스)을, 양쪽 끝에 서서 세어 **카디널리티**를, 자료를 보고 **적어도 하나**를 정하자',
             '질문 표에는 무엇에서 출발해(물을 값을 견줄 속성) 무엇을 조건으로 걸고 무엇을 답으로 볼지 적자. 답으로 볼 것은 기대 답의 칸 차례대로',
             '정한 것과 까닭을 평소 말로 전하고, Codex는 받아 적게만 하자'])],
          asks=(FIRST,), check=G.ok('표 셋과 질문 표 첫 줄에 내가 말한 대로 적혀 있고, 까닭 칸에 내 말이 있으면 됩니다.'), ai=1),
        S('넣고 질문 1 묻기', [G.plan(
            '내 표대로 원자료를 인스턴스로 넣고, 넣기 전 검증을 통과시킨 뒤 질문 1을 묻는다.',
            ['스키마 표 셋과 질문 1이 있다'],
            ['아래 첫 명령의 결과 화면에서 「넣기 전 검증이 원자료와 맞춰 본 것」을 읽자. 클래스마다 인스턴스 수가 원자료 줄 수와 맞는가?',
             '「원자료 한 줄 → 인스턴스 하나」에서 식별자가 내가 정한 꼴로 지어졌는지 보자',
             '둘째 명령으로 질문 1을 묻고, 물을 값 둘 모두 기대 답과 같은지 보자',
             '검증 카드가 뜨면 화면의 말을 읽고 걸린 원자료 줄을 연 뒤, 무슨 일이 났는지와 내가 바라는 것을 Codex에게 말해 까닭과 고칠 길을 묻자'], ai=False)],
          cmd='python run.py build',
          followup=[('python run.py ask 1', G.ok('질문 1의 물을 값 둘이 모두 「같음」이면 됩니다. 「다름」이면 기대에만 있는 줄과 결과에만 있는 줄을 원자료 줄로 열어 어느 쪽이 맞는지 정합니다.'))],
          check=G.ok('「넣기 전 검증을 통과했습니다」가 나오면 됩니다.'), ai=0),
        S('질문 2 · 3에 필요한 것만 초안 받기', [G.plan(
            '질문 2 · 3에 답하려면 표에 무엇을 보탤지 Codex에게 초안을 받는다. 내 표는 그대로 두고, 두 질문에 필요한 만큼만 받아야 줄마다 따질 수 있다.',
            ['질문 1은 내 표로 답이 맞게 나왔다'],
            ['하려는 일 · 지금 상황 · 받고 싶은 꼴 · 고르는 건 내가 한다는 것을 갖춰 말하자',
             '클래스 · 속성 · 관계를 가르는 기준을 말로 풀어 넣자. 고르는 건 초안을 받은 뒤 내가 한다',
             '사람마다 갈릴 곳은 두 판을 나란히, 판마다 질문에 어떻게 답하게 되는지 받자',
             '질문 표에 보탤 줄도 답으로 볼 것을 기대 답의 칸 차례에 맞춰 받자'])],
          asks=(ADD,), check=G.ok('보탤 줄마다 어느 질문에 쓰이는지와 자료 어디서 왔는지가 붙은 초안이 대화에 있고, 표 파일은 바뀌지 않았으면 됩니다.'), ai=1),
        S('보탠 줄 따지고 골라 넣기', [G.plan(
            '초안의 줄마다 질문 1에서 쓴 물음으로 따져 고르고, 고른 판을 보태 넣어 질문 셋을 묻는다.',
            ['초안이 대화에 있다'],
            ['이 초안을 내가 줄마다 따져 볼 수 있나?',
             '줄마다: 어느 질문에 쓰이나 · 식별자가 하나만 가리키나 · 필수로 둔 칸이 자료에서 비지 않나 · 값의 종류가 맞나 · 몇 대 몇이 맞나 · 적어도 하나가 자료와 맞나',
             '두 판은 질문에 어떻게 답하게 되는지로 고르자. 내 표가 남의 표와 달라도 질문의 답이 같으면 된다',
             '고른 판과 까닭을 평소 말로 전해 보태 적게 하자',
             '검증 카드가 뜨면 화면의 말을 읽고 걸린 원자료 줄을 연 뒤, 그 칸을 어떻게 둘 때 무슨 일이 생기는지 Codex에게 묻자'], ai=True)],
          asks=(PICK, STUCK_ASK, STUCK_FIX), cmd='python run.py build',
          followup=[('python run.py ask', G.ok('질문 셋 모두 「같음」이면 됩니다. 다르면 질문 표의 조건 · 볼_것과 기대 답의 칸 차례를 보고, 기대가 틀렸는지 표가 틀렸는지를 원자료 줄로 정합니다.'))],
          check=G.ok('「넣기 전 검증을 통과했습니다」가 나오면 됩니다.'), ai=1),
        S('새 역량 질문으로 스키마 넓히기', [G.plan(
            '역량 질문이 늘면 표를 넓힌다. 새 역량 질문의 기대 답을 먼저 적고 물어, 막히는 곳을 보고 표를 고친다.',
            ['질문 셋은 기대 답과 같다'],
            ['새 역량 질문: 어느 해보다 먼저 설치한 설비에서 한계가 적혀 있는 센서와 그 한계 — 2020년보다 먼저 · 2021년보다 먼저 두 가지로 묻자',
             '기대 답과 질문 표 넷째 줄(출발 · 조건 · 답으로 볼 것)을 먼저 적게 하자',
             '물어서 멈추면 화면의 말을 읽고, 넓힐 곳(어느 클래스에 어떤 속성을 · 자료형 · 필수)을 정해 고쳐 적게 하자',
             '다시 넣으면 이미 있던 인스턴스에도 새 값이 들어간다. 결과 화면의 넓히기 전 → 뒤를 보고, 다시 물어 확인하자'])],
          asks=(FOURTH, WIDEN), cmd='python run.py ask 4',
          followup=[('python run.py build', G.ok('표를 넓힌 뒤 다시 넣어 통과하고, 「넓히기 전 → 뒤」에서 이미 있던 설비에 설치일이 채워진 것이 보이면 됩니다.')),
                    ('python run.py ask 4', G.ok('넷째 질문의 물을 값 둘이 모두 「같음」이면 됩니다. 다르면 질문 표 넷째 줄의 조건 · 볼_것과 기대 답의 칸 차례를 봅니다.'))],
          check=G.ok('처음 물으면 넓히기 전이라 멈춥니다. 멈춘 까닭을 읽고 넓힐 곳을 정합니다.'), ai=2),
        G.closing(S('저장하고 다시 열어 확인하기', [G.plan(
            '폴더를 닫고 다시 열어, 정한 것이 파일에 남았는지 본다. Codex는 다음 대화에서 오늘 대화를 모르니 정한 것은 표 파일에 남아 있어야 한다.',
            ['질문 넷의 답이 기대 답과 같다'],
            ['VS Code를 껐다 켠 다음 이 폴더를 다시 열고, 표 파일의 까닭 칸에 오늘 고른 것과 까닭이 그대로 있는지 보자', '새 터미널에서 아래 명령을 실행하자', G.KEEP], ai=False)],
            cmd='python run.py ask', check=G.ok('닫기 전과 답이 같으면 됩니다.')),
            G.paragraph('**내 말로** 클래스와 식별자, 속성의 자료형과 필수, 관계의 방향 · 카디널리티 · 적어도 하나를 왜 그렇게 정했는지, 새 역량 질문 때문에 표의 어디를 왜 넓혔는지 말해 봅니다. '
                        '질문의 답이 왜 그 줄들로 나왔고, 넷째 질문은 왜 처음에 멈췄는지도 내 말로 되짚어 봅니다.')),
    ]


def build(folder, result_sources, rule):
    """학생 폴더 하나를 쓴다. result_sources = build_session2_projects.result_sources, rule = build_session2_projects.UTF8_RULE(순환 import를 피해 부르는 쪽이 넘긴다)."""
    folder = Path(folder)
    DD.write(folder / 'data')
    for name, head in TEMPLATES.items():
        F.write(folder / 'app/features' / name, head + '\n' + ','.join(COLUMNS[name]) + '\n')
    utilities, ui = result_sources(strict=True)
    provided = {name: (PROVIDED / name).read_text(encoding='utf-8') for name in ('design.py', 'actions.py', 'run.py')}
    F.write(folder / 'app/utils/results.py', own_results(utilities, [*provided.values(), ui]))
    F.write(folder / 'app/ui/render.py', ui)
    for name in ('design.py', 'actions.py'):
        F.write(folder / 'app/utils' / name, provided[name])
    run = provided['run.py']
    if run.count('#UTF8_OUT#\n') != 1:
        raise ValueError('session2_design/run.py의 #UTF8_OUT# 자리가 하나가 아닙니다.')
    F.write(folder / 'run.py', run.replace('#UTF8_OUT#\n', F.UTF8_OUT))
    write_metadata(folder, TITLE, PURPOSE, extra_rules=agents_rules(rule), readme_file=False)
    agents = folder / 'AGENTS.md'
    text = agents.read_bytes().decode('utf-8')
    if text.count(EXAMPLE_FROM) != 1:
        raise ValueError(f'{agents}: 공통 줄 「실제 예 줄(파일:줄)」이 {text.count(EXAMPLE_FROM)}곳입니다 — project_layout.AI_RULES가 바뀌었는지 보고 이 랩의 줄로 바꿀 자리를 다시 봅니다.')
    agents.write_bytes(text.replace(EXAMPLE_FROM, EXAMPLE_TO).encode('utf-8'))
    lab_steps = steps()
    F.write_guide(folder, G.render(TITLE, PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': TITLE, 'kind': 'design-v2'}, lab_steps


def provided_headers():
    """제공 코드(session2_design/design.py)가 견주는 열 이름 — 빈 틀과 한 곳에서 맞춘다."""
    import ast
    tree = ast.parse((PROVIDED / 'design.py').read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'HEADERS' for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError('session2_design/design.py에 HEADERS가 없습니다.')


COLUMNS = provided_headers()
if set(COLUMNS) != set(TEMPLATES):
    raise ValueError(f'빈 틀 {sorted(TEMPLATES)}과 제공 코드의 표 {sorted(COLUMNS)}가 다릅니다.')
