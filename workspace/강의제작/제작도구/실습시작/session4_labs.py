"""통합반 · 실전반 4회차 VS Code 랩 셋 — 매뉴얼을 지식 그래프에 넣는 인제스천 기능 하나의 세 토막(build_session4_labs.py가 build(lab, folder) · extra_guide(lab)를 부른다).

- ingest-extract(VS Code 1): 넣을 문서 고르기 · 지금 쓰는 판만 · 절마다 자르기 · 청크마다 LLM에게 SOP 뽑게 하기 — 3회차 SOP 표와 견주어 고친다.
- ingest-load(VS Code 2): 답안지 · 개체 연결(그래프의 설비 · 부품에 잇기) · 사람이 볼 것 고르기 · 판정 · 넣을 모양 · 뺄 것만 빼고 넣기 · 보전팀 질문 쿼리.
- ingest-update(VS Code 3): 바뀐 절에서 온 지식을 출처로 찾는 쿼리 · 새로 뽑힌 것만 판정 · 지난 기준은 남기고 질문의 답에서 빼기 · 같은 질문 다시.
- 뒤 편 ZIP은 앞 편의 결과(data/extracted/)와 앞 편 기능 강사 판(app/features/ — reference/session4_answers)을 받는다(작업 폴더 흐름 초안 0절).
- 학생이 Codex와 짓는 것은 app/features/의 기능(판단이 든 코드)이고, 미리 주는 것은 배관(session4_shared — 문서 읽기 · LLM 부르기 · 랩 DB · 결과 화면)이다(코딩랩 K-3).
- 실전반(코딩랩 「실전반 덧붙임」): 두 반은 공통 과정이 같고 반마다 실습 ZIP을 받는다. build는 실전반 판을 쓰고, 통합반 판은 그 판에서 실전반 몫(share — extra/ ·
  규칙 파일 끝 줄 EXTRA_RULE4 · 가이드 폴더 표의 extra 줄, VS Code 2 · 3은 추가 단계에서 8호기를 더하는 `python run.py add`의 명령 설명 줄과 그 코드)을 뺀 것이다
  (project_layout.to_integrated). 실전반은 편마다 랩 끝에 한 단계(추가 단계)를 더한다 —
  1 보전팀이 새로 보낸 열교환기 매뉴얼에 그대로 돌리기, 2 그 매뉴얼을 모델에 잇고 나중에 들어온 8호기도 다시 넣지 않고 답하는지 보기, 3 문서 한 편 폐기.
  그 자료(새 매뉴얼 · 새 문서 목록 · 앞 실습 추가 단계까지 뽑은 줄 · 8호기)는 실전반 실습 ZIP 안 랩 맨 위 extra/에 든다(extra_files — extra/ 안의 자리는 data/ 안의 같은 자리).
  공통 단계가 읽는 data/에는 두지 않는다 — 학생의 AI는 폴더 전체를 읽어 공통 단계로 새어 든다(코딩랩 물음 5). 추가 단계에서 학생이 Codex에게 data/의 같은 자리에
  넣게 하고(규칙 파일 끝 줄 EXTRA_RULE4), 그 단계의 가이드는 실전반에만 따로 낸다(extra_guide). 2 · 3회차와 같은 짜임이다(사용자 「옮김 (2회차처럼)」 2026-12-15 —
  앞 판은 실습 ZIP 밖의 덧붙임 ZIP을 실습 ZIP을 풀었던 자리에 겹쳐 풀었다).
부탁 글은 녹화 전 윤문(2026-12-11)으로 다듬은 글이고, 대본 · 녹화 단계표와 글자까지 같다(코딩랩 「부탁 글」). 판정 말 부탁은 reference/session4/<반>/verdicts_*.txt에 있다.
가이드는 학생 가이드 새 틀(lab_guide · 가이드틀 — 사용자 확정 2026-12-14, 3회차에서 옮김 2026-12-15)로 그린다. 번호와 이름은 영상 · 노션의 것(4-4 · 4-5 · 4-7)이고,
단계 이름과 차례 · 정답 보기의 부탁 글은 옛 틀 판 그대로다(녹화 도구 가이드읽기가 같은 번호 · 같은 글을 읽는다). 명령 창의 결과는 SHOWN — 강사 참조 시험 guide가 대조한다.
"""
from pathlib import Path
import importlib.util
import re

import data_session4 as D
import lab_frame as F
import lab_guide as L
import session2_requests as R
from project_layout import DB_RULE, EXTRA_FOLDER, EXTRA_RULE, GUIDE as BESIDE_GUIDE, Share, join_rules, model_rule, rules_piece, write_metadata

HERE = Path(__file__).resolve().parent
SHARED = HERE / 'session4_shared'
# LLM 요청 상한 — 값은 학생 폴더에 드는 app/utils/common.py 한 곳에 있고, 가이드는 그 값을 읽어 적는다
_cap = re.search(r'^MAX_REQUESTS = (\d+)', (SHARED / 'common.py').read_text(encoding='utf-8'), re.M)
if not _cap:
    raise SystemExit(f'{SHARED / "common.py"}: MAX_REQUESTS 줄이 없습니다 — 가이드에 적을 LLM 요청 상한을 읽지 못합니다.')
MAX_REQUESTS = int(_cap.group(1))
spec = importlib.util.spec_from_file_location('session4_answers', HERE / 'reference' / 'session4_answers.py')
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)


# 근거: 4회차 추출 랩 가이드 부탁 그대로 시험(2026-12-09) — Codex가 3회차 SOP 표를 csv.DictReader로 읽어 맨 윗줄 설명을 칸 이름으로 잡고
# KeyError: 'SOP'로 멈췄다(작업/2026-12-08_통합4-실습-새로짜기/판정/가이드부탁_v1_extract의 08단계). 미리 준 표 읽기(docs.table)는 그 줄을 건너뛴다.
TABLE_RULE = ('- 표(csv)는 맨 윗줄(「#」으로 시작)이 그 표에 무엇을 적는지 알리는 설명 줄이다. 표를 읽는 코드는 그 줄을 건너뛴다 — '
              '`app/utils/docs.py`의 `table()`이 그렇게 읽는다.')
# 규칙 파일 끝 줄 — 추가 단계의 자료(extra/). 첫 문장은 모든 회차가 같은 project_layout.EXTRA_RULE(사용자 「규칙파일에 못으로 단단히 고정해두면도잖아 이거까지 하지말라」 ·
# 「사용자가 하겠다고 안하면 언급 x」, 2026-12-15). 4회차 추가 단계는 새로 온 자료를 data/의 같은 자리에 넣어 쓴다(문서 목록 · 뽑은 줄은 새 판으로 바뀌고 매뉴얼 · 8호기
# 그래프는 더해진다 — 미리 준 코드와 학생 기능이 data/를 읽는다). 그 다루는 법을 이 랩의 줄로 더한다(project_layout 머리 — 받은 파일을 새 판으로 바꾸는 랩). 근거는
# 2회차 session2_design_lab.EXTRA_RULE과 같다: 이 문장이 없던 판의 리허설에서 학생이 「extra의 새 판으로 바꿔 줘」라고 하자 Codex가 공통 줄(「data/는 고치지 않는다」)을
# 들어 멈췄고, 파일 내용을 옮겨 적다 줄을 빠뜨렸다(작업/2026-12-15_통합2-실전반-extra폴더 판정/r4-graph-1 · -2). 「파일을 복사한다」로 고친 뒤에는 Copy-Item으로 정확히 같았다.
EXTRA_RULE4 = (EXTRA_RULE + ' 추가 단계에서 사용자가 `extra/`의 자료를 지금 쓰는 자리에 넣자고 하면, `extra/` 안의 파일을 `data/`의 같은 자리로 복사한다'
               '(같은 이름 파일은 통째로 바뀐다) — 내용을 옮겨 적지 않고 파일을 복사한다. 받은 자료가 새로 온 것이라 받은 원자료를 고치는 일이 아니다.')
# 랩마다 규칙 파일의 공통 랩별 줄을 짓는 값 — (LLM을 부르는 명령, 랩 DB를 쓰나). 실전반 판은 그 뒤에 EXTRA_RULE4를 붙인다(share가 그 줄을 실전반 몫으로 뺀다).
RULE_ARGS = {'extract': ('python run.py extract', False), 'load': ('python run.py extract', True), 'update': ('python run.py extract · reextract', True)}


def lab_rules(lab):
    """두 반 공통 랩별 줄. 공용 model_rule은 아직 「수업 모델」이라 부른다(코딩랩 함정 — 공용 글을 바꿀지는 사용자에게 묻는다). 4회차 랩은 과정 장부의 이름 LLM으로 싣는다."""
    commands, db = RULE_ARGS[lab]
    return model_rule(commands).replace('수업 모델', 'LLM') + '\n' + TABLE_RULE + ('\n' + DB_RULE if db else '')


# .env.example 맨 윗줄 — 공용 lab_frame.ENV_EXAMPLE의 윗줄은 「강의에서 받은 키를 붙여 넣」으라 해 모든 학생이 키를 받는 것처럼 읽힌다(코딩랩 함정).
# 2회차(session2_design_lab.ENV_HEAD)처럼 이 랩에서 윗줄만 키 세 갈래(가이드 「LLM 키 넣기」)와 어긋나지 않는 말로 바꾼다.
ENV_HEAD = (f'# 이 파일을 복사해 이름을 .env로 바꾸면 실습 코드가 접속 주소 · 키 · 모델 이름을 여기서 읽습니다. '
            f'키는 {F.ENV_KEY}= 뒤에 넣고, 남에게 보이거나 어디에 올리지 않습니다.')


def env_example():
    head, rest = F.ENV_EXAMPLE.split('\n', 1)
    if not head.startswith('#'):
        raise ValueError('lab_frame.ENV_EXAMPLE의 맨 윗줄이 안내 줄(#)이 아닙니다 — 이 랩의 안내 줄로 바꿀 자리를 찾지 못했습니다.')
    return ENV_HEAD + '\n' + rest


def provided(folder, run_name, actions, lab, doc=None):
    """미리 만든 코드 — run.py · app/utils(actions = {app/utils/ 안 이름: session4_shared/ 안 파일}) · app/ui · .env.example. 돌려주는 것: 실전반 판 AGENTS.md에 더할 줄(끝은 extra 줄)."""
    db = RULE_ARGS[lab][1]
    run = (SHARED / run_name).read_text(encoding='utf-8')
    if run.count('#UTF8_OUT#\n') != 1:
        raise ValueError(f'{run_name}의 #UTF8_OUT# 자리가 하나가 아닙니다.')
    run = run.replace('#UTF8_OUT#\n', F.UTF8_OUT)
    if doc is not None:
        if run.count('#DOC#') != 1:
            raise ValueError(f'{run_name}의 #DOC# 자리가 하나가 아닙니다.')
        run = run.replace('#DOC#', doc)
    F.write(folder / 'run.py', run)
    for name in ('docs.py', 'common.py'):
        F.write(folder / 'app/utils' / name, (SHARED / name).read_text(encoding='utf-8'))
    for name, source in actions.items():
        F.write(folder / 'app/utils' / name, (SHARED / source).read_text(encoding='utf-8'))
    (folder / 'app/utils/llm_client.py').write_bytes((HERE / 'lab_llm.py').read_bytes())
    if db:
        import session2_graph_project as GP
        F.write(folder / 'app/utils/db.py', GP.db_source())
        F.write(folder / 'app/utils/graph.py', (SHARED / 'graph.py').read_text(encoding='utf-8'))
    F.write(folder / 'app/ui/render.py', (SHARED / 'render.py').read_text(encoding='utf-8'))
    F.write(folder / 'app/ui/theme.py', (HERE / 'lab_theme.py').read_text(encoding='utf-8'))
    F.write(folder / '.env.example', env_example())
    return join_rules(lab_rules(lab), EXTRA_RULE4)


def verdict(name, part='통합반'):
    """판정 말 하나 — reference/session4/<반>/<name>.txt(강사가 영상에서 보내는 글, 녹화 뒤 그 판으로 바꾼다)."""
    path = HERE / 'reference' / 'session4' / part / name
    if not path.is_file():
        raise SystemExit(f'{path}: 판정 말이 없습니다 — 강사 참조 시험에서 고른 줄을 보고 판정 말을 이 자리에 적습니다.')
    return R.ask(' '.join(path.read_text(encoding='utf-8').split()),
                 [('판정 말할게', '판정은 사람이 원문과 견주어 내립니다. 판정 표에 옮겨 적는 일만 Codex에게 맡깁니다')])


def templates(folder, files):
    for name, text in files.items():
        F.write(folder / 'app/features' / name, text)


# ═════════════════════════════════ ingest-extract(VS Code 1) ═════════════════════════════════
EXTRACT_FOLDER = 'ingest-extract-lab'
EXTRACT_TITLE = '매뉴얼을 골라 청크로 나누고 SOP 지식 후보 뽑기'
EXTRACT_PURPOSE = ('이론에서 배운 원천 고르기 · 청킹 · 추출로, 보전팀이 보낸 매뉴얼에서 SOP를 3회차 SOP 표의 항목대로 뽑는 기능을 만듭니다. '
                   '넣을 문서를 고르는 기능, 절마다 청크로 자르는 기능, 청크마다 LLM에게 SOP를 뽑게 하는 기능을 Codex와 만들고, '
                   '3회차 표가 답안지인 쿨러 부분으로 먼저 채점해 기능을 고칩니다.')
EXTRACT_TEMPLATES = {
    'source_choice.csv': '# 넣을지 뺄지 정한 문서 하나마다 한 줄 — 문서_번호 · 넣음(넣음 · 뺌) · 까닭 (쉼표가 든 값은 큰따옴표로 감싼다)\n문서_번호,넣음,까닭\n',
    'sources.py': '"""넣을 문서를 고르는 기능 — python run.py sources가 choose_sources(data_folder, features_folder)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'chunks.py': '"""문서를 청크로 나누는 기능 — python run.py chunks가 make_chunks(documents)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'extract.py': '"""청크마다 LLM에게 SOP를 뽑게 하는 기능 — python run.py extract가 extract(chunks, ask)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
}

LOOK = R.ask('보전팀이 매뉴얼을 지식 그래프에 넣어 달래. 요청 글에 적은 질문들에 그래프가 답할 수 있게 하려는 거야. 쿨러 고장 났을 때 조치랑 정기 점검, 그때 쓰는 부품을 묻는 질문이야. 폴더에 매뉴얼이 여러 편 있는데 내가 아직 내용을 잘 몰라. '
             '문서마다 뭘 다루는지 한두 줄씩 알려 주고, 이 질문들에 답하려면 어떤 문서를 넣는 게 좋을지 까닭이랑 같이 추천해 줘. 고르는 건 내가 할 거니까 아직 파일은 고치지 마.',
             [('내가 아직 내용을 잘 몰라', '아직 모르는 것을 미리 콕 집어 묻지 않고, 하려는 일과 모른다는 것을 말해 Codex가 읽고 짚게 합니다'),
              ('까닭이랑 같이 추천해 줘', '고르는 것은 사람이 합니다. 추천과 까닭을 받아야 따져 보고 고를 수 있습니다')])
CHOOSE = R.ask('추천을 보고 넣을 문서를 정했어. 정한 대로 문서를 거르는 기능을 만들어 줘. 쿨러 매뉴얼이랑 정기 점검표는 넣어. 예비품 기준서는 부품을 사는 절차를 다룬 문서고, 보충 매뉴얼은 교대 전에 설비 상태를 조회할 때 보는 참고 자료야. '
               '둘 다 이번 질문 밖이니까 빼. 문서 번호마다 넣을지 뺄지랑 그 까닭은 넣을 문서를 고르는 표에 적어 두고, 기능은 그 표를 읽어서 넣을 문서만 골라내게 해 줘. 그래야 새 문서가 와도 코드는 안 고치고 그 표에 한 줄만 더하면 돼. '
               '그리고 쿨러 매뉴얼은 지난 판도 폴더에 있어. 지난 판 조치가 섞이면 보전팀이 틀린 조치를 받게 되니까, 문서 목록을 보고 지금 쓰는 판만 남기게 해 줘.',
               [('넣을 문서를 고르는 표에 적어 두고', '고르는 판단을 코드에 박지 않고 표에 둡니다. 자기 문서로 바꿔 쓸 때 그 표만 고칩니다'),
                ('문서 목록을 보고', '어느 판이 지금 쓰는 판인지는 문서 목록이 압니다. 새 판이 나와도 문서 목록만 고치면 됩니다')])
CHUNK = R.ask('넣기로 한 문서 두 편을 청크로 나누는 기능을 만들어 줘. SOP마다 자르면 절 맨 앞에 적힌 조건이 SOP랑 떨어져 버리니까, 절 단위로 나눠 줘. 그리고 청크마다 어느 문서 몇 판의 몇 절인지도 붙여 줘. '
              '나중에 지식마다 어디서 왔는지 되짚어 봐야 하거든.',
              [('절 단위로', '정기 점검표의 「씰 키트 가용 재고가 없으면 정기 정비를 시행하지 않는다」처럼 절 맨 앞에만 있는 조건이 그 절의 SOP와 한 청크에 들어갑니다'),
               ('어느 문서 몇 판의 몇 절인지', '나중에 지식마다 어디서 왔는지 되짚는 실마리가 됩니다')])
EXTRACT = R.ask('청크마다 LLM한테 SOP를 뽑아 오게 하는 기능을 만들어 줘. 항목은 3회차 SOP 표의 항목 그대로 뽑으면 돼. 한 청크에 SOP가 여럿이면 청크는 통째로 보내되 질문은 SOP마다 따로 해 줘. 한꺼번에 물으면 답이 길어져서 중간에 잘리거든. '
                'LLM은 항목 이름만 봐서는 뜻을 모르잖아. 표 맨 윗줄에 항목마다 뜻이 적혀 있으니까 그걸 지시에 넣고, 3회차 표의 첫 SOP를 본보기로 넣어 줘. '
                '그리고 항목마다 그 내용이 나온 원문 문장을 글자 그대로 받아 오게 하고, 원문에 없는 건 지어내지 말고 비워 두라고 해 줘. LLM 답은 JSON으로 받되 키 이름은 영어로 받아 줘. '
                '한글 키는 가끔 한 글자가 한자로 바뀌어 와서 프로그램이 못 읽거든.',
                [('청크는 통째로 보내되', '청크를 SOP마다 다시 자르면 앞 걸음에서 지킨 절 맨 앞의 조건이 떨어집니다. 묻는 것만 SOP마다 나눕니다'),
                 ('SOP마다 따로', 'LLM의 답에는 길이 한도가 있어서, 정기 점검표의 SOP 네 개를 한 번에 받으면 답이 끝까지 오지 않습니다'),
                 ('그걸 지시에 넣고', 'LLM은 항목 이름만 봐서는 뜻을 모르고, 지시에 적힌 것만 압니다'),
                 ('원문 문장을 글자 그대로', '근거 문장이 글자 그대로면 원문에 있는지 컴퓨터가 셀 수 있습니다'),
                 ('비워 두라고', '원문에 없는 항목을 지어내지 않게 합니다. 지시에 넣은 표 맨 윗줄의 뜻대로, 그런 항목은 내용에 「매뉴얼에 없음」과 그 까닭이 적히고 근거 문장은 비어서 옵니다'),
                 ('키 이름은 영어로', 'LLM은 한글 키의 한 글자를 가끔 한자로 바꿔 보냅니다(「항목」이 「項목」으로). 그러면 프로그램이 키를 찾지 못해 멈춥니다')])
WHERE = R.ask('방금 만든 추출 기능에서 LLM을 부르는 자리만 보고 싶어. 코드를 다 읽을 건 아니야. 그 자리를 코드에서 찾아서 파일이랑 줄만 알려 줘. 설명은 안 해도 돼.',
              [('코드에서 찾아서', '방금 만든 코드라도 고치는 사이 줄이 바뀝니다. 기억으로 답하지 말고 지금 코드를 보고 짚게 합니다'),
               ('파일이랑 줄만', '남이 짠 코드를 다 읽지 않고도 궁금한 곳은 Codex에게 물어 찾아갑니다')])
CONTEXT = R.ask('쿨러 매뉴얼을 뽑아 보니 3회차 표랑 어긋나. 적용 대상이랑 구성 요소, 완료 확인 기준이 제대로 안 채워졌어. 청크 하나만 보내니까 LLM이 다른 절 내용을 모르는 것 같아. '
                '그러니까 추출하기 전에 LLM한테 목차랑 청크를 먼저 보여 주고, 같이 읽을 절을 고르게 하자. 이 조치가 어떤 고장을 다루는지, 끝났는지는 뭘로 보는지가 어느 절에 있을지 생각해서 고르게 해 줘. '
                '그다음 고른 절을 청크랑 같이 보내서, 청크에 없는 항목은 그 절에서 찾아 채우게 해 줘. 그러면 근거 문장이 다른 절에서도 오게 되니까, 근거 문장마다 어느 절에서 왔는지도 적어 줘. '
                '절 이름은 LLM한테 묻지 말고, 프로그램이 근거 문장을 원문에서 찾아서 적게 해 줘.',
                [('목차랑 청크를 먼저 보여 주고', '어느 고장의 조치인지는 원인 절에, 끝났는지 보는 기준은 회복 판정 절에 있습니다. 절 번호를 코드에 박지 않고 LLM이 목차에서 고르게 하면 다른 매뉴얼에서도 됩니다'),
                 ('어떤 고장을 다루는지, 끝났는지는 뭘로 보는지', '무엇을 찾는지 말하지 않으면 LLM은 청크가 가리키는 절만 고르기 쉽습니다. 회복 판정 절만 고르면 적용 대상은 그대로 「매뉴얼에 없음」입니다'),
                 ('청크에 없는 항목은 그 절에서 찾아 채우게', '같이 보내기만 하면 LLM은 그 절을 곁들여 읽을 글로만 여기고, 청크에 없는 적용 대상을 그대로 「매뉴얼에 없음」으로 둡니다'),
                 ('어느 절에서 왔는지', '근거가 다른 절에서 오면, 그 절이 바뀔 때 다시 뽑을 줄을 찾는 실마리가 됩니다'),
                 ('LLM한테 묻지 말고', '근거 문장이 원문의 어느 절에 있는지는 프로그램이 찾으면 틀리지 않습니다. LLM은 절 이름 대신 SOP 제목을 적는 식으로 가끔 틀립니다')])
TUNE = R.ask('다시 돌려 보니 아직 어긋난 데가 있어. 몇몇 SOP는 적용 대상이 여전히 매뉴얼에 없음이고, 쿨러 핀 세척은 적용 대상에 고장 유형 대신 핀 오염이라는 원인을 적었어. '
             '절을 고르게 하는 지시에, 이 조치가 어떤 고장을 다루는지 적힌 절을 찾으라는 말이 들어갔는지 봐 줘. 빠졌으면 넣어 줘. 그리고 적용 대상의 뜻에는, 원인이 아니라 그 원인 때문에 생긴 고장 유형을 적으라고 더해 줘.',
             [('들어갔는지 봐 줘', '결과가 어긋나면 내가 말한 것을 Codex가 지시에 다 옮겼는지부터 봅니다. 말한 대로 짜였는지는 코드를 다 읽지 않아도 지시 글만 보면 압니다'),
              ('원인이 아니라 그 원인 때문에 생긴 고장 유형', '3회차에 고장 유형과 원인을 갈랐습니다. 핀 오염은 고장 유형이 아니라, 쿨러 냉각 성능 상실이라는 고장 유형을 일으키는 원인입니다')])
PREVENT = R.ask('정기 점검표 SOP는 완화인지 근본인지 적는 항목이 근본이거나 매뉴얼에 없음으로 나왔어. 정기 점검은 고장 나기 전에 미리 막는 일이라 완화도 근본도 아니야. 그러니까 LLM한테 보내는 지시에서 그 항목에 예방도 고를 수 있게 해 줘. '
                '예방이면 적용 대상에는 그 점검이 막으려는 고장 유형을 적게 해 줘. 이 지시는 정기 점검표에만 따로 붙이지 말고, 어느 문서에나 똑같이 쓰게 해 줘. 다 고치면 정기 점검표만 내가 다시 돌려 볼게.',
                [('예방도 고를 수 있게', '3회차 이론의 예방 조치입니다. 고장 뒤의 조치(완화 · 근본)와 다릅니다'),
                 ('어느 문서에나 똑같이', '문서 번호로 갈라 지시를 붙이면 다음에 온 점검표에는 그 기준이 걸리지 않습니다. 기능이 처음 보는 문서에도 통하게 합니다'),
                 ('정기 점검표만 내가 다시', '쿨러 부분은 이미 맞춰 두었으니 바뀐 기준이 걸리는 문서만 다시 돌립니다')])
# 추가 단계의 부탁 셋(HX_ADD · HX_PLACE · RETIRE)은 새로 온 자료가 extra 폴더에 와 있다고 알리고 지금 쓰는 자리에 넣게 한다 — 앞 판(덧붙임 ZIP을 겹쳐 풀던 판)의 글에
# 그 말만 더했다(2026-12-15 extra 짜임). 어디에 넣는지(data/의 같은 자리)는 규칙 파일 끝 줄(EXTRA_RULE4)이 맡고, 부탁 글에는 경로를 적지 않는다(코딩랩 「부탁 글」).
HX_ADD = R.ask('보전팀이 열교환기 매뉴얼을 새로 보냈어. 매뉴얼이랑, 그 줄이 더해진 문서 목록이 extra 폴더에 와 있어. 오늘 만든 기능이 처음 보는 문서에도 통하는지 보려고 해. '
               '그러니까 기능은 고치지 말고, 매뉴얼은 다른 매뉴얼들 옆에 넣고 문서 목록은 이걸로 바꾼 다음, 이 매뉴얼을 넣을 문서에 더하기만 해 줘. 추출은 내가 돌릴게.',
               [('extra 폴더에 와 있어', '새로 온 자료는 받은 자료(data)에 섞이지 않게 랩 맨 위 extra 폴더에 따로 있습니다. 어디 있는지 알려 줘야 Codex가 그 자료를 찾습니다'),
                ('다른 매뉴얼들 옆에 넣고 문서 목록은 이걸로 바꾼', 'extra 폴더의 파일은 프로그램이 읽지 않습니다. 매뉴얼과 문서 목록이 지금 쓰는 자리에 있어야 기능이 이 문서를 찾습니다'),
                ('기능은 고치지 말고', '처음 보는 문서에 고치지 않은 기능이 그대로 통해야 집에서 내 문서에도 씁니다'),
                ('넣을 문서에 더하기만', '새 문서는 넣을 문서를 고르는 표에 한 줄만 더하면 됩니다. 앞에서 그렇게 만들어 두었습니다')])
HX_CHECK = R.ask('열교환기 매뉴얼을 뽑아 봤어. 이 문서엔 3회차 표 같은 답안지가 없으니까, 뽑은 걸 원문이랑 견줘 봐 줘. 안 맞는 데가 있어도 결과는 고치지 말고, 어느 기능의 어떤 지시 때문인지부터 알려 줘.',
                 [('원문이랑 견줘 봐 줘', '답안지가 없는 문서는 뽑은 것을 원문과 대 보는 것이 확인입니다'),
                  ('결과는 고치지 말고', '결과를 손으로 고치면 다음 문서에서 같은 문제가 또 납니다. 기능의 기준을 고칩니다')])
EXTRACT_ASKS = (LOOK, CHOOSE, CHUNK, EXTRACT, WHERE, CONTEXT, TUNE, PREVENT)


# ───────────── 가이드 — 학생 가이드 새 틀(lab_guide · 가이드틀, 사용자 확정 2026-12-14 · 3-5 견본 OK 2026-12-15)로 그린다 ─────────────
# 영상 번호와 이름 — 클래스룸 · 노션과 같다(제작도구/notion-design/학생글.json, 가이드 「도구 실습 가이드가 학생에게 해 주는 일」)
EXTRACT_NO, EXTRACT_NAME = '4-4', '매뉴얼에서 지식 뽑기'
LOAD_NO, LOAD_NAME = '4-5', '검토해서 그래프에 넣기'
UPDATE_NO, UPDATE_NAME = '4-7', '바뀐 곳만 다시 넣기'
TRUST = '맨 위에 「제한 모드(Restricted Mode)」라고 나오면 **관리(Manage) → 신뢰(Trust)**를 누르세요. 그래야 Codex를 쓸 수 있습니다.'
OPEN = 'VS Code로 폴더를 열고, [터미널(Terminal)] → [새 터미널(New Terminal)]에서 이 명령을 실행하세요.'
ALLOW = '승인 창이 뜨면 `app/features` 안의 파일일 때만 **Allow once**를 누르세요.'
STORE = '이 폴더를 USB나 개인 클라우드에 보관합니다.'
RULES = ('`AGENTS.md`', 'AI가 지킬 공통 규칙')
COMMON = [('`run.py`', '실행 파일'), ('`output`', '실행하면 생기는 결과 화면')]
# 실전반 판에는 추가 단계의 자료(extra)도 폴더 둘러보기에 한 줄로 둔다(통합반 판은 뺀다 — share) — 2 · 3회차와 같은 글(「열지 않는다」는 금지처럼 들려 「왜?」를 부른다 — 사실만)
EXTRA_LINE = (f'`{EXTRA_FOLDER}`', '실습을 마친 뒤 하는 추가 단계의 자료. 이 가이드에서는 쓰지 않습니다')

# 명령 창의 「나온 결과」 — 강사 판(reference/session4_answers)을 가이드 단계 차례대로 넣고 학생 조건으로 돌린 실제 출력에서 볼 줄만 옮긴 것.
# 줄 「…」는 줄인 자리, 줄 안의 「…」는 볼 때마다 다른 자리(LLM 답에 따라 갈리는 수 · 랩 DB 포트)다. 강사 참조 시험(reference/session4_trials.py guide)이
# 「…」 밖의 글이 실제 출력에 그 차례로 있는지 본다. EXTRA_SHOWN은 추가 단계 가이드의 것(extra/의 자료를 data/의 같은 자리에 넣은 뒤).
SHOWN = {
    'extract': {
        '01': ('■ 문서 목록에 5줄이 있어요\n'
                '  보전팀이 보낸 질문은 data/maintenance_request.md에 있어요\n'
                '- 문서 목록(data/document_list.csv)\n'
                '  HM-8 … | 1  | 2025-03-03 | 지난 판 | …\n'
                '  HM-8 … | 2  | 2026-03-02 | 사용 중 | …\n'
                '…\n'
                '\n'
                '결과 화면: output/result.html'),
        '03': ('■ 넣는 문서 2편 · 빼는 문서 3편\n'
                '  문서 번호 | 판 | 넣음 | 까닭\n'
                '  HM-8      | 1  | 뺌 …\n'
                '  HM-8      | 2  | 넣음 …\n'
                '  PM-02     | 1  | 넣음 …\n'
                '  PR-07     | 1  | 뺌 …\n'
                '  HI-01     | 1  | 뺌 …'),
        '04': ('■ 청크 18개 — HM-8 2판 8개 · PM-02 1판 10개\n'
                '  청크 글은 맨 아래에 접어 두었어요\n'
                '- HM-8 2판\n'
                '  청크 번호 | 절 …\n'
                '  HM-8-2-01 | HM-8.1 쿨러 팬 벨트 점검 …\n'
                '…\n'
                '  HM-8-2-05 | HM-8.5 즉시 완화 조치 …\n'
                '…\n'
                '- PM-02 1판\n'
                '…'),
        '08': ('■ SOP …개 · 줄 …개를 뽑았어요 — …\n'
                '  LLM에 새로 보낸 것 …번 · 받아 둔 답을 쓴 것 …번\n'
                '  뽑은 줄은 output/sop_rows.csv에 적었어요\n'
                '  3회차 표에 있는 SOP 5개는 3회차 표와 항목마다 나란히 놓고, 서로 다른 말을 칠했어요\n'
                '- SOP-COOL-11 — 3회차 표와 나란히\n'
                '…\n'
                '- SOP-COOL-12 — 3회차 표와 나란히\n'
                '…'),
        '08b': ('■ SOP …개 · 줄 …개를 뽑았어요 — …\n'
                 '  LLM에 새로 보낸 것 …번 · 받아 둔 답을 쓴 것 …번\n'
                 '  뽑은 줄은 output/sop_rows.csv에 적었어요\n'
                 '  3회차 표에 있는 SOP 5개는 3회차 표와 항목마다 나란히 놓고, 서로 다른 말을 칠했어요\n'
                 '…\n'
                 '- SOP-PM-11\n'
                 '…'),
        '09': ('■ SOP …개 · 줄 …개를 뽑았어요 — …\n'
                '  LLM에 새로 보낸 것 …번 · 받아 둔 답을 쓴 것 …번\n'
                '  뽑은 줄은 output/sop_rows.csv에 적었어요\n'
                '- SOP-PM-11\n'
                '…'),
    },
    'load': {
        '01': ('■ SOP 줄 242개\n'
                '  앞 실습에서 뽑은 것: data/extracted/sop_rows.csv\n'
                '\n'
                '결과 화면: output/result.html'),
        '02': ('랩 DB 준비 완료\n'
                '…\n'
                '■ 랩 DB가 켜져 있어요 — Neo4j Browser에서 그래프를 봅니다\n'
                '  비어 있던 랩 DB에 2회차 설비 · 부품 그래프를 넣었어요(쿼리 206개)\n'
                '- 랩 DB에 든 노드\n'
                '  레이블    | 개수\n'
                '  Asset     | 4\n'
                '  Component | 35\n'
                '  Model     | 2\n'
                '  Part      | 10\n'
                '  Sensor    | 39\n'
                '…\n'
                '■ Neo4j Browser 주소\n'
                '  http://127.0.0.1:…/browser/?connectURL=…\n'
                '  Username: neo4j / Password: 비워 둠'),
        '04': ('■ 이을 이름 57개 — 방법별로 이름 51개 · 남김 3개 · 새로 3개\n'
                '  이은 결과는 output/links.csv에 적었어요\n'
                '  같은 이름을 같은 노드들에 이은 줄은 한 줄로 묶어 보였어요\n'
                '- 사람이 볼 것 — 못 정했거나 새로 세울 이름 6개\n'
                '  SOP-PM-11:준비사항:1   | 씰 키트       | 남김 | …\n'
                '  SOP-PM-12:준비사항:1   | 씰 키트       | 남김 | …\n'
                '  SOP-PM-14:준비사항:1   | 정비 인원 4명 | 새로 | …\n'
                '…\n'
                '- 이은 이름 51개 — 같은 이름끼리 묶음\n'
                '  주 펌프 A … | HYD-01:주 펌프 (A) / HYD-02… …\n'
                '…'),
        '05': ('■ SOP 줄 242개 가운데 볼 줄 33개\n'
                '  고른 줄은 output/review_list.csv에 적었어요\n'
                '  줄 … | 고른 까닭\n'
                '  SOP-PM-11:준비사항:1 … | 못 이었거나 새로 세운 이름\n'
                '  SOP-PM-11:금지_사항:1 … | 근거 문장과 부정이 다름\n'
                '…'),
        '06': ('■ SOP 줄 242개 가운데 볼 줄 33개 · 판정한 줄 33개\n'
                '  고른 줄은 output/review_list.csv에 적었어요\n'
                '  판정은 app/features/review_log.csv에서 읽어요\n'
                '  줄 … | 판정 | 고친 내용\n'
                '  SOP-PM-11:준비사항:1 … | 수정 | 펌프 축 씰 키트\n'
                '  SOP-PM-14:준비사항:1 … | 제외 | —\n'
                '…'),
        '08': ('■ 쿼리 250개를 보냈어요 — 새로 생긴 노드 185개 · 새로 생긴 관계 199개\n'
                '  보낸 쿼리는 output/load.cypher에 적었어요\n'
                '- 노드 — 넣기 전과 뒤\n'
                '  레이블      | 전 | 뒤  | 바뀐 수\n'
                '…\n'
                '  FailureMode | 0  | 2   | +2\n'
                '…\n'
                '  Procedure   | 0  | 14  | +14\n'
                '…\n'
                '  Step        | 0  | 55  | +55\n'
                '…\n'
                '- 새로 생긴 설비 · 구성 요소 · 부품 — 이어진 곳\n'
                '…'),
        '09': ('■ 질문 6개를 랩 DB에 물었어요\n'
                '  질문마다 답안지의 답과 그래프의 답을 함께 묶어 보였어요\n'
                '◆ 질문 1 — 쿨러 냉각 성능이 떨어져 경보가 뜨면 바로 할 수 있는 조치는?\n'
                '…\n'
                '  - 그래프의 답 3줄\n'
                '…\n'
                '    SOP-COOL-11 | 팬 최대 운전 …\n'
                '    SOP-COOL-12 | 팬 최대 운전과 부하 80 % …\n'
                '    SOP-COOL-13 | 부하 70 %와 야간 핀 세척 …\n'
                '◆ 질문 2 — 팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나?\n'
                '…'),
    },
    'update': {
        '01': ('■ SOP 줄 242개\n'
                '  앞 실습에서 뽑은 것: data/extracted/sop_rows.csv\n'
                '\n'
                '결과 화면: output/result.html'),
        '02': ('랩 DB 준비 완료\n'
                '…\n'
                '■ 랩 DB가 켜져 있어요 — Neo4j Browser에서 그래프를 봅니다\n'
                '  비어 있던 랩 DB에 2회차 설비 · 부품 그래프를 넣었어요(쿼리 206개)\n'
                '  앞 실습에서 넣은 지식을 다시 넣었어요(SOP 줄 242개 · 쿼리 250개)\n'
                '…\n'
                '  Procedure   | 14\n'
                '…\n'
                '  Step        | 55\n'
                '…\n'
                '■ Neo4j Browser 주소\n'
                '  http://127.0.0.1:…/browser/?connectURL=…\n'
                '  Username: neo4j / Password: 비워 둠'),
        '04a': ('■ HM-8 2판 → 3판 — 절 9개 가운데 바뀐 절 1개: HM-8.6 회복 판정\n'
                 '  그대로인 절 8개는 맨 아래에 접어 두었어요\n'
                 '- HM-8.6 회복 판정 — 바뀜(빠진 말은 줄을 긋고, 더한 말은 칠했어요)\n'
                 '  지난 판 … | 새 판\n'
                 '  … | … 해제된 상태가 [유지되며, 같은 15분 동안 냉각 …\n'
                 '…'),
        '04b': ('■ HM-8: 바뀐 절(HM-8.6 회복 판정)에서 온 지식 3줄\n'
                 '  쿼리에 넘긴 값: $doc = HM-8 · $old_rev = 2 · $new_rev = 3 · $sections = HM-8.6 회복 판정\n'
                 '  SOP         | 항목 …\n'
                 '  SOP-COOL-11 | 완료_확인_기준 | …\n'
                 '  SOP-COOL-12 | 완료_확인_기준 | …\n'
                 '  SOP-COOL-13 | 완료_확인_기준 | …'),
        '04c': ('■ 다시 뽑은 SOP 3개(SOP-COOL-11, SOP-COOL-12, SOP-COOL-13) — 바뀐 곳 찾기가 찾은 줄 3개를 새로 뽑은 줄 …개로 바꿨어요\n'
                 '  그 SOP의 나머지 줄 46개와 다른 SOP의 줄은 지난 판 그대로 두고 어느 판에서 왔는지만 새 판으로 적었어요(다시 뽑으면 같은 문장도 말이 조금씩 달라져서)\n'
                 '  LLM에 새로 보낸 것 …번 · 받아 둔 답을 쓴 것 …번\n'
                 '  뽑은 줄은 output/sop_rows.csv에 적었어요\n'
                 '- SOP-COOL-11 — 바꾼 줄, 지난 판과 새로 뽑은 것\n'
                 '…'),
        '05a': ('■ SOP 줄 …개 가운데 볼 줄 …개\n'
                 '  고른 줄은 output/review_list.csv에 적었어요\n'
                 '…\n'
                 '· 판정 표에 있지만 쓰지 않은 판정 …개 — 판정한 뒤 그 줄의 내용이나 원문이 바뀌었어요. 지금 내용과 원문으로 다시 판정합니다\n'
                 '…'),
        '05b': ('■ 쿼리 …개를 보냈어요 — …\n'
                 '  보낸 쿼리는 output/load.cypher에 적었어요\n'
                 '…\n'
                 '  Criterion   | 113 | 116 | +3\n'
                 '…\n'
                 '- 관계 — 넣기 전과 뒤\n'
                 '  관계          | 전  | 뒤  | 바뀐 수\n'
                 '  HAD_CRITERION | 0   | 3   | +3\n'
                 '…'),
        '06': ('■ 질문 6개를 랩 DB에 물었어요\n'
                '…\n'
                '◆ 질문 2 — 팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나?\n'
                '…\n'
                '  - 그래프의 답 2줄\n'
                '…\n'
                '    SOP-COOL-11 | 조치 뒤 15분 동안 … | HM-8 3판 · …\n'
                '    SOP-COOL-12 | 조치 뒤 15분 동안 … | HM-8 3판 · …\n'
                '…'),
    },
}
EXTRA_SHOWN = {
    'extract': {
        '10': ('■ SOP …개 · 줄 …개를 뽑았어요 — …\n'
                '  LLM에 새로 보낸 것 …번 · 받아 둔 답을 쓴 것 …번\n'
                '  뽑은 줄은 output/sop_rows.csv에 적었어요\n'
                '- SOP-HX-11\n'
                '…'),
    },
    'load': {
        '10a': ('■ 이을 이름 63개 — 방법별로 이름 57개 · 남김 3개 · 새로 3개\n'
                 '…\n'
                 '  SOP-HX-22:준비사항:1   | 약산성 세정제 | 새로 | …\n'
                 '…\n'
                 '  수냉 열교환기 … | HYD-04:수냉 열교환기 …\n'
                 '…'),
        '10b': ('■ SOP 줄 309개 가운데 볼 줄 …\n'
                 '…'),
        '10c': ('■ 쿼리 …개를 보냈어요 — …\n'
                 '…\n'
                 '  Procedure   | 14  | 18  | +4\n'
                 '…\n'
                 '- 관계 — 넣기 전과 뒤\n'
                 '  관계          | 전  | 뒤  | 바뀐 수\n'
                 '  APPLIES_TO    | 0   | 18  | +18\n'
                 '…'),
        '10d': ('■ data/graph/new_unit.cypher의 쿼리 44개를 보냈어요\n'
                 '- 노드 — 더하기 전과 뒤\n'
                 '  레이블      | 전  | 뒤  | 바뀐 수\n'
                 '  Asset       | 4   | 5   | +1\n'
                 '  Component   | 35  | 43  | +8\n'
                 '…\n'
                 '  Procedure   | 18  | 18  | —\n'
                 '  Sensor      | 39  | 48  | +9\n'
                 '…'),
        '10e': ('■ 질문 7개를 랩 DB에 물었어요\n'
                 '…\n'
                 '◆ 질문 7 — …\n'
                 '…\n'
                 '  - 그래프의 답 …줄\n'
                 '…\n'
                 '    HYD-04 | SOP-HX-11   | 냉각수 밸브 전개 …\n'
                 '…\n'
                 '    HYD-08 | SOP-HX-11   | 냉각수 밸브 전개 …\n'
                 '…'),
    },
    'update': {
        '07a': ('■ 쿼리 251개를 보냈어요 — 새로 생기거나 지운 것 없음\n'
                 '  보낸 쿼리는 output/load.cypher에 적었어요\n'
                 '…'),
        '07b': ('■ 질문 6개를 랩 DB에 물었어요\n'
                 '…\n'
                 '◆ 질문 4 — 2,000시간 정기 점검에는 어떤 부품이 드나?\n'
                 '…\n'
                 '  - 그래프의 답 0줄\n'
                 '…\n'
                 '◆ 질문 6 — 정기 점검을 마친 뒤 무엇을 보면 끝났다고 하나?\n'
                 '…\n'
                 '  - 그래프의 답 0줄\n'
                 '…'),
    },
}


def shown(lab, key):
    """명령 창의 「나온 결과」 — SHOWN · EXTRA_SHOWN(아래)의 그 자리. 없는 이름이면 멈춘다(가이드와 강사 참조 시험이 같은 이름을 쓴다)."""
    table = {**SHOWN[lab], **EXTRA_SHOWN[lab]}
    if key not in table:
        raise KeyError(f'{lab} 가이드 명령 창 「{key}」의 결과가 SHOWN에 없습니다')
    return table[key]


def memo_questions():
    """보전팀 요청 글에서 질문 여섯 줄 — 가이드 오른쪽에 그 파일의 그 자리로 보인다(자료에서 읽어 와 어긋나지 않는다)."""
    lines = D.memo().splitlines()
    first = next(i for i, l in enumerate(lines) if l.startswith('1. '))
    return '\n'.join(['…', *lines[first:first + len(D.QUESTIONS)], '…'])


def sop_table_head():
    """3회차 SOP 표의 맨 윗줄(항목마다 뜻) 앞부분과 첫 줄들 — 추출 기능의 지시에 넣을 것이 이 파일에 있다."""
    head, columns, *rows = D.session3_table().splitlines()
    end = head.index(' · 구성_요소(')      # 항목 뜻은 「적용_대상(…)」까지만 보이고 나머지는 줄인다
    return '\n'.join([head[:end] + ' · …', columns, *rows[:2], '…'])


def ask_doc():
    """run.py 맨 위 설명에서 추출 기능이 받는 ask의 뜻 — LLM을 부르는 자리를 찾을 때 볼 곳."""
    lines = (SHARED / 'run_extract.py').read_text(encoding='utf-8').splitlines()
    at = next(i for i, l in enumerate(lines) if l.startswith('python run.py extract'))
    return '\n'.join(l.strip() for l in lines[at:at + 3])


def env_lines():
    """.env.example의 값 줄(맨 윗줄 안내는 뺀다) — 키 자리만 비어 있다."""
    return '\n'.join(env_example().splitlines()[1:])


def key_step(command):
    """LLM 키 넣기 — 듣는 수업에 따라 갈래가 나뉜다(코딩랩 「랩 가이드」 키 단계 — 누가 어느 길인지는 강의 README 「이 강의」).
    영상 말에는 반마다 다르다는 말을 넣지 않는다 — 이 갈래는 가이드만 말한다."""
    return L.step('LLM 키 넣기', [
        '만든 기능이 LLM을 부르려면 이 폴더의 `.env`에 키가 있어야 합니다. `.env.example`은 접속 주소 · 키 · 모델 이름을 적는 틀이고, 키 자리(`LLM_API_KEY=`)만 비어 있습니다.',
        '**오프라인 수업**은 강의에서 받은 키를 넣고, 나머지 줄은 그대로 둡니다. **온라인 수업**에서 개인 키가 있으면 그 키를 넣고, `OPENAI_BASE_URL=`과 `LLM_MODEL=` 뒤도 '
        '그 키를 내준 서비스의 접속 주소와 모델 이름으로 바꿉니다. 적혀 있는 값은 수업에서 쓰는 것이라 다른 키로는 닿지 않습니다.',
        f'온라인 수업에서 개인 키가 없으면 키를 넣지 않고, 이 뒤의 `{command}`는 따로 받는 완성본 폴더에서 실행합니다. 완성본에는 강사가 받은 LLM의 답이 들어 있어 키 없이 같은 명령이 돕니다.'],
        '탐색기에서 `.env.example`을 복사해 같은 자리에 붙여 넣고 이름을 `.env`로 바꾼 뒤, `LLM_API_KEY=` 뒤에 키를 넣고 [Ctrl+S]로 저장하세요.',
        side=[L.file('.env', env_lines())],
        care='키는 남에게 보이거나 어디에 올리지 않습니다.',
        tip='랩 폴더 맨 위에 `.env`가 있고, 그 안의 `LLM_API_KEY=` 뒤에 키가 있으면 됩니다. 완성본으로 보기로 했으면 이 단계는 넘어갑니다.')


EXTRACT_LEAD = '보전팀이 보낸 매뉴얼에서 넣을 문서를 고르고, 절마다 청크로 나눠, 청크마다 LLM에게 3회차 SOP 표의 항목대로 SOP를 뽑게 하는 기능을 Codex와 만듭니다.'
EXTRACT_READY = '4-4 실습 파일과, Codex를 쓸 수 있는 VS Code가 필요합니다. 7단계에서 LLM 키를 넣습니다.'


def extract_steps():
    """4-4 실습 가이드 단계 — 두 반이 같다. 차례와 이름은 실습 영상의 절과 같고, 영상에서 보내는 부탁 글이 정답 보기에 그대로 든다.
    실전반이 끝에 더하는 단계(hx_steps)는 실전반에만 내는 가이드에 있다(extra_guide)."""
    S, E = L.step, lambda key: shown('extract', key)
    return [
        S('폴더 열고 자료 확인하기', [
            f'4-4 실습 파일의 압축을 풀면 `{EXTRACT_FOLDER}` 폴더가 나옵니다. 이 폴더를 VS Code로 엽니다.',
            '보전팀은 쿨러가 말썽일 때의 조치, 정기 점검, 그때 쓰는 부품을 묻는 질문 여섯 개(`data/maintenance_request.md`)에 그래프가 매뉴얼 근거와 함께 답하게 해 달라고 합니다. '
            '이번에는 그 일의 앞쪽, 넣을 매뉴얼을 고르고 청크로 나눠 SOP를 뽑는 기능까지 만듭니다.'],
          OPEN,
          side=[L.table(('`data`', '받은 자료 — 매뉴얼(`manuals`), 문서 목록, 보전팀 요청, 3회차 SOP 표. 읽기만 합니다'),
                        ('`app/features`', 'Codex와 함께 채울 빈 파일들 — 넣을 문서 고르기, 청크로 나누기, SOP 추출'),
                        RULES, *COMMON, ('`.env.example`', 'LLM에 닿는 접속 값의 틀 — 7단계에서 씁니다'), EXTRA_LINE)],
          run=[('python run.py', E('01'))], group='준비', care=TRUST,
          tip='결과 화면이 열리고 문서 목록이 나오면 됩니다. 쿨러 팬 정비 매뉴얼은 1판(지난 판)과 2판(사용 중)이 함께 있습니다. '
              '이 화면은 닫지 말고, 다음부터는 명령을 실행한 뒤 F5로 새로 고칩니다.'),
        S('매뉴얼마다 무엇인지 먼저 묻기', [
            '넣을 문서부터 고릅니다. 이론에서 본 원천 고르기입니다. 매뉴얼을 아직 한 편도 읽지 않았으니, 하려는 일과 내용을 모른다는 것을 말하고 '
            '문서마다 무엇을 다루는지와 넣을 문서 추천 · 까닭을 Codex에게 받습니다. 고르는 것은 내가 하니 아직 파일은 고치지 않게 합니다.'],
          'Codex 새 대화를 열고, 하려는 일과 받고 싶은 것을 부탁하세요.',
          side=[L.file('data/maintenance_request.md', memo_questions())], asks=(LOOK,), ai=1, group='넣을 문서와 청크',
          tip='문서마다 무엇을 다루는지 한두 줄과, 넣을 문서 추천 · 까닭이 오면 됩니다. 추천은 받되, 무엇을 넣을지는 보전팀 질문에 비춰 내가 정합니다.'),
        S('고른 대로 거르고 지금 쓰는 판만 남기는 기능 만들기', [
            '쿨러 매뉴얼과 정기 점검표는 넣고, 예비품 기준서(부품을 사는 절차)와 보충 매뉴얼(교대 전에 설비 상태를 조회할 때 보는 참고 자료)은 이번 질문 밖이라 뺍니다.',
            '넣을지 뺄지와 그 까닭은 코드가 아니라 넣을 문서를 고르는 표(`source_choice.csv`)에 적게 하고, 기능은 그 표를 읽어 거르게 합니다. 새 문서가 오면 표에 한 줄만 더하면 됩니다. '
            '쿨러 매뉴얼은 지난 판도 있으니 문서 목록을 보고 지금 쓰는 판만 남기게 합니다.'],
          '고른 것을 까닭과 함께 말해 표와 기능을 만들게 하고, 이 명령을 실행하세요.',
          run=[('python run.py sources', E('03'))], asks=(CHOOSE,), ai=1, care=ALLOW,
          tip='넣는 문서 두 편과 빼는 문서 세 편이 까닭과 함께 나오면 됩니다. 뺀 문서가 세 편인 까닭은 쿨러 매뉴얼 1판이 지난 판이라 기능이 걸러 냈기 때문입니다.'),
        S('절마다 자르는 기능 만들기', [
            '긴 매뉴얼을 청크로 나눕니다. 이론에서 본 청킹입니다. 정기 점검표에는 「씰 키트 가용 재고가 없으면 정기 정비를 시행하지 않는다」처럼 절 맨 앞에만 적힌 조건이 있어, '
            'SOP마다 자르면 조건이 SOP와 떨어집니다. 그래서 절 단위로 자르고, 청크마다 어느 문서 몇 판의 몇 절인지 붙이게 합니다.'],
          '절 단위로 나누는 기능을 부탁하고, 이 명령을 실행하세요.',
          run=[('python run.py chunks', E('04'))], asks=(CHUNK,), ai=1,
          tip='문서 두 편이 절마다 청크 하나로 나뉘고, 청크마다 문서 · 판 · 절이 붙어 있으면 됩니다. SOP가 세 개 든 즉시 완화 조치 절(HM-8.5)도 청크 하나입니다.'),
        S('청크마다 SOP를 뽑게 하는 기능 만들기', [
            '이번 실습에서 가장 중요한 기능, 이론에서 본 추출입니다. 청크마다 LLM에게 3회차 SOP 표의 항목대로 SOP를 뽑아 오게 합니다.',
            'LLM은 지시에 적힌 것만 압니다. 3회차 표 맨 윗줄의 항목 뜻과 표의 첫 SOP 본보기를 지시에 넣고, 청크는 통째로 보내되 묻는 것은 SOP마다 나눕니다(한꺼번에 받으면 답이 잘립니다). '
            '항목마다 근거 문장을 원문 글자 그대로 받고 원문에 없는 것은 비우게 하며, 답은 JSON(이론의 구조화 출력)으로 받되 키 이름은 영어로 합니다. 한글 키는 한 글자가 한자로 바뀌어 오기도 합니다.'],
          '이 기능을 부탁하세요. 실행은 키를 넣은 뒤 8단계에서 합니다.',
          side=[L.file('data/session3_sop_table.csv', sop_table_head())], asks=(EXTRACT,), ai=1, group='추출',
          tip='추출 기능과, 그 기능이 LLM에게 보내는 지시 글이 생기면 됩니다. 항목 뜻 · 본보기 · 근거 문장 · 영어 키가 지시에 다 들어갔는지 Codex의 답으로 봅니다.'),
        S('LLM을 부르는 자리 찾아가기', [
            'Codex가 짠 코드를 다 읽을 필요는 없습니다. LLM을 부르는 자리 하나만 Codex에게 물어 찾아갑니다. 무엇을 언제 물을지는 우리 코드가 정하고, LLM은 불릴 때마다 답만 합니다.'],
          '파일과 줄만 알려 달라고 부탁하고, 답에 뜬 링크를 눌러 그 줄로 가세요.',
          side=[L.file('run.py', ask_doc())], asks=(WHERE,), ai=1,
          tip='링크를 눌러 LLM을 부르는 줄로 가면 됩니다. 나머지 코드는 넘어갑니다.'),
        key_step('python run.py extract'),
        S('답안지가 있는 쿨러 부분으로 먼저 채점하고 고치기', [
            '문서 두 편을 다 돌리기 전에, 3회차 표라는 답안지가 있는 쿨러 매뉴얼만 먼저 돌려 채점합니다. 결과 화면이 3회차 표와 뽑은 것을 항목마다 나란히 놓고, 서로 다른 말을 칠해 줍니다.',
            '적용 대상 · 구성 요소 · 완료 확인 기준은 SOP가 든 절이 아니라 원인 · 회복 판정 절에 있어, 청크 하나만 받은 LLM은 처음에 놓치기 쉽습니다. '
            '그러면 추출 전에 LLM이 목차에서 같이 읽을 절을 고르게 하고, 청크에 없는 항목은 그 절에서 채우게 고칩니다. 근거 문장이 어느 절에서 왔는지는 프로그램이 원문에서 찾아 적게 합니다.',
            '다시 돌려도 어긋나면, 내가 말한 것이 지시에 다 들어갔는지부터 보게 합니다. 한 SOP에 맞춘 답이나 절 이름을 지시에 적지는 않습니다. 쿨러는 맞아도 다음 문서에는 통하지 않습니다.'],
          '쿨러 매뉴얼만 돌려 채점하고, 어긋난 곳을 말해 기능을 고치게 하세요. 쿨러가 맞으면 문서 두 편을 다 돌리세요.',
          run=[('python run.py extract HM-8', E('08')), ('python run.py extract', E('08b'))], asks=(CONTEXT, TUNE), ai=2,
          tip=['쿨러 SOP 다섯 개의 적용 대상 · 구성 요소 · 완료 확인 기준이 3회차 표와 같은 뜻으로 나오면 됩니다. 글자가 조금 달라 색이 칠해져도 뜻이 같으면 맞은 것입니다.',
               '문서 두 편을 다 돌린 뒤 맨 위에 「근거 문장은 모두 원문에 있어요」가 나오는지 봅니다. 원문에 없는 줄이 있다고 나오면 그 줄의 근거 문장을 원문에서 찾아봅니다.',
               f'LLM 요청은 이 폴더에서 {MAX_REQUESTS}개까지 보냅니다(비용을 지키는 안내용 상한). 같은 요청은 다시 보내지 않고 받아 둔 답을 씁니다.']),
        S('정기 점검에 맞게 완화 · 근본 항목 넓히기', [
            '정기 점검표의 SOP는 완화 · 근본 항목이 근본이거나 「매뉴얼에 없음」으로 나옵니다. 정기 점검은 고장 나기 전에 막는 일이라 완화도 근본도 아닌데, 고를 것이 그 둘뿐이라 그렇습니다.',
            '지시에서 그 항목에 예방(3회차 이론의 예방 조치)을 더하고, 예방이면 적용 대상에 그 점검이 막으려는 고장 유형을 적게 합니다. '
            '이 지시는 어느 문서에나 똑같이 쓰게 하고, 쿨러는 이미 맞췄으니 정기 점검표만 다시 돌립니다.'],
          '예방을 더해 달라고 부탁하고, 정기 점검표만 다시 돌리세요.',
          run=[('python run.py extract PM-02', E('09'))], asks=(PREVENT,), ai=1,
          tip=['정기 점검 SOP의 완화 · 근본 항목이 예방이 되고, 적용 대상에 펌프 체적 효율 저하가 나오면 됩니다.',
               '**내 말로** 왜 그 문서 두 편을 고르고 지금 쓰는 판만 남겼는지, 왜 절 단위로 잘랐는지, 쿨러 부분이 왜 처음에 어긋났고 무엇을 고쳐 맞췄는지 말해 봅니다. '
               f'만든 기능은 `app/features`에, 뽑은 결과는 `output/sop_rows.csv`에 있습니다. {STORE}']),
    ]


def hx_steps():
    """실전반 추가 단계(코딩랩 「실전반 덧붙임」) — 보전팀이 새로 보낸 열교환기 매뉴얼에 고치지 않은 기능을 그대로 돌려, 처음 보는 문서에도 통하는지 본다.
    자료는 처음 받은 폴더 맨 위 extra/에 있고 이 단계에서 처음 연다 — 공통 단계가 읽는 data/에는 없다(공통 단계에 새어 들지 않게)."""
    return [L.step('처음 보는 열교환기 매뉴얼에 돌려 보기', [
        '보전팀이 HPP-45B 모델의 수냉 열교환기 매뉴얼을 새로 보냈습니다. 쿨러 팬 대신 공장 냉각수로 작동유를 식히는 설비입니다. '
        '지시를 고쳐 가며 맞춘 문서 두 편에서 맞았다고 처음 보는 문서에서도 맞는지는 아직 모르니, 기능은 고치지 않고 넣을 문서에만 더해 돌려 봅니다.',
        f'새로 온 자료는 처음 받은 폴더 맨 위 `{EXTRA_FOLDER}`에 들어 있습니다. 열교환기 매뉴얼(`{EXTRA_FOLDER}/manuals/{D.HX_FILE}`)과, 그 줄이 더해진 문서 목록'
        f'(`{EXTRA_FOLDER}/document_list.csv`)입니다. `{EXTRA_FOLDER}`의 파일은 프로그램이 읽지 않으니, Codex에게 매뉴얼은 `data/manuals`에 넣고 '
        '문서 목록은 `data/document_list.csv`를 이 판으로 바꾸게 합니다.',
        '이 문서에는 3회차 표 같은 답안지가 없습니다. 뽑은 것을 원문과 견줘 달라고 Codex에게 맡기고, 짚은 곳은 원문을 직접 열어 봅니다. '
        '안 맞는 데가 있으면 결과가 아니라 기능의 지시를 고칩니다.'],
        f'탐색기에서 `{EXTRA_FOLDER}` 폴더를 펼쳐 본 뒤, 매뉴얼과 문서 목록을 지금 쓰는 자리에 넣고 넣을 문서에만 더해 달라고 부탁한 다음 이 명령을 실행하세요. 뽑은 뒤에는 원문과 견줘 달라고 하세요.',
        run=[('python run.py extract HX-45', shown('extract', '10'))], asks=(HX_ADD, HX_CHECK), ai=2, group='추가 단계',
        tip=['열교환기 매뉴얼의 SOP가 항목대로 나오고 근거 문장이 원문에 있으면 됩니다. 근거 문장이 원문에 있다는 것은 글자가 맞는다는 뜻이라, 뜻까지 맞는지는 원문과 견줘 봐야 압니다.',
             '**내 말로** 처음 보는 문서에 기능을 고치지 않고 돌릴 수 있었던 까닭과, 어긋난 곳이 있었다면 결과가 아니라 무엇을 고쳤는지 말해 봅니다.'])]


def build_extract(folder):
    D.write(folder / 'data', 'extract')
    templates(folder, EXTRACT_TEMPLATES)
    rules = provided(folder, 'run_extract.py', {'actions.py': 'extract_actions.py'}, 'extract')
    write_metadata(folder, EXTRACT_TITLE, EXTRACT_PURPOSE, extra_rules=rules, readme_file=False)
    lab_steps = extract_steps()
    F.write_guide(folder, L.page(EXTRACT_NO, EXTRACT_NAME, EXTRACT_LEAD, EXTRACT_READY, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': EXTRACT_TITLE, 'kind': 'ingest-extract-v1'}, lab_steps


# 앞 편 강사 판으로 실제로 뽑은 결과 · 판정 표 — 강사 참조 시험(reference/session4_trials.py)이 쓴다. 녹화 뒤 강사 판으로 바꾼다.
# 통합반/은 실습 ZIP의 data/(공통 단계)가 받는 것, 실전반/은 VS Code 2 랩의 extra/(추가 단계)가 받는 것(앞 편 추가 단계까지 마친 판 — 열교환기 매뉴얼까지 뽑은 줄)이다.
SHIPPED = HERE / 'reference' / 'session4'


def shipped(name, part='통합반'):
    path = SHIPPED / part / name
    if not path.is_file():
        raise SystemExit(f'{path}: 앞 편 강사 판의 결과가 없습니다 — 먼저 reference/session4_trials.py로 앞 편을 돌려 그 결과를 이 자리에 둡니다.')
    return path.read_text(encoding='utf-8')


# ═════════════════════════════════ ingest-load(VS Code 2) ═════════════════════════════════
LOAD_FOLDER = 'ingest-load-lab'
LOAD_TITLE = '지식 후보를 노드에 잇고 검토해 넣은 뒤 역량 질문으로 확인하기'
LOAD_PURPOSE = ('이론에서 배운 개체 연결 · 검토 · 적재 · 역량 질문으로, 앞 편에서 뽑은 SOP를 2회차에 만든 설비 · 부품 그래프(이 폴더의 랩 DB)에 넣습니다. '
                '답안지를 먼저 만들어 두고, 그래프의 설비 · 부품에 잇는 기능, 사람이 볼 줄을 고르는 기능, 판정을 거쳐 넣는 기능을 Codex와 만든 뒤 보전팀 질문으로 확인합니다.')
LOAD_DOC = """명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다. 넣은 그래프는 Neo4j Browser에서 본다.

python run.py              앞 실습에서 뽑은 SOP 줄(data/extracted/sop_rows.csv)의 수
python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 설비 · 부품 그래프(data/graph/session2_graph.cypher)를 넣는다. Neo4j Browser 주소를 보인다
python run.py link         잇는 기능 — SOP 줄과 그래프의 노드를 app/features/link.py의 link_rows(rows, graph)에 넘긴다.
                           rows: SOP 줄마다 dict 하나(줄 · 문서_번호 · 판 · 절 · 청크_번호 · SOP · 항목 · 순서 · 내용 · 근거_문장 · 근거_절 …) — 줄은 「SOP:항목:번호」로 줄마다 다르다
                           graph: {레이블: [노드의 속성 dict(id 포함)]} — 2회차 그래프의 Asset · Component · Sensor · Model · Part.
                           Component는 'asset'에 그 구성 요소를 가진 설비 id, Asset은 'model'에 그 설비 모델 id도 담는다
                           돌려줄 것: 이은 이름마다 dict 하나 {'줄', '이름'(매뉴얼의 이름), '노드'(이은 노드의 id — 못 이었으면 빈칸), '방법'(품번 · 이름 · 새로 · 남김)}
                           (그 밖에 'SOP' · '항목' · '레이블' · '까닭'을 적으면 함께 보인다) → output/links.csv
python run.py pick         볼 줄을 고르는 기능 — app/features/review_pick.py의 pick_rows(rows, links, quotes)를 부른다.
                           links: output/links.csv의 줄들 · quotes: {줄: 근거 문장이 원문에 글자 그대로 있으면 True, 없으면 False, 근거가 비었으면 None}
                           돌려줄 것: 고른 줄마다 dict 하나 {'줄', '까닭'} → output/review_list.csv. 판정 표(app/features/review_log.csv)의 판정을 옆에 보인다
python run.py load         넣는 기능 — app/features/load.py의 build_statements(rows, links, reviews)를 부르고 돌려준 쿼리를 차례로 랩 DB에 보낸다.
                           reviews: 판정 표의 줄들 · 돌려줄 것: 쿼리 목록 — 쿼리 글 하나, 또는 값을 따로 넘기려면 (쿼리 글, 값 dict). 보낸 쿼리는 output/load.cypher
python run.py ask          app/features/questions.cypher의 질문마다(「// 질문 1」 줄 아래 쿼리 하나) 랩 DB에 묻고,
                           답안지(app/features/expected_answers.csv)의 그 번호 답 옆에 나란히 보인다
python run.py add          나중에 들어온 설비의 그래프 쿼리(data/graph/new_unit.cypher)를 돌아가는 랩 DB에 더한다 — 그 파일이 없으면 멈춘다
python run.py sources · chunks · extract [문서 번호 …]
                           앞 실습의 기능(app/features/의 sources · chunks · extract)을 그대로 다시 돌린다. 다시 뽑으면 output/sop_rows.csv가 생기고(돌린 문서의 줄만 바뀐다),
                           그 뒤 link · pick · load는 그 줄을 쓴다
"""
LOAD_TEMPLATES = {
    'expected_answers.csv': A.EXPECTED_HEAD + '\n번호,답,근거_문장,문서_번호\n',
    'link.py': '"""뽑은 SOP 줄의 설비 · 부품 이름을 그래프의 노드에 잇는 기능 — python run.py link가 link_rows(rows, graph)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'review_pick.py': '"""사람이 볼 줄을 고르는 기능 — python run.py pick이 pick_rows(rows, links, quotes)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'review_log.csv': A.REVIEW_HEAD + '\n' + A.REVIEW_COLUMNS + '\n',
    'load.py': '"""판정을 거친 SOP 줄을 그래프에 넣는 쿼리를 짓는 기능 — python run.py load가 build_statements(rows, links, reviews)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'questions.cypher': '// 보전팀 질문마다 「// 질문 1」 같은 줄 아래 쿼리 하나 — 쿼리 끝은 ;\n',
}

EXPECT = R.ask('나중에 보전팀 질문을 그래프에 물어보고, 맞게 답하는지 확인하려고 해. 그러려면 채점할 답안지가 먼저 있어야 하니까, 질문마다 답을 매뉴얼 원문에서 찾아서 근거 문장이랑 같이 답안지에 적어 줘. '
               '매뉴얼은 이번에 넣기로 한 두 편, 쿨러 매뉴얼이랑 정기 점검표야. 뽑아 둔 결과에서 답을 가져오면 잘못 뽑힌 것까지 답안지에 들어가니까, 꼭 원문에서 찾아 줘. 답이 오면 몇 개는 내가 원문을 열어서 확인해 볼게.',
               [('꼭 원문에서', '뽑은 결과를 답안지로 옮기면 틀리게 뽑힌 것도 맞아 보입니다')])
LINK = R.ask('뽑은 줄 가운데 구성 요소랑 준비사항에 적힌 이름을, 2회차 그래프의 구성 요소랑 부품에 잇는 기능을 만들어 줘. 그래야 보전팀이 설비를 물었을 때 그 설비의 매뉴얼 조치까지 따라갈 수 있어. '
             '그런데 매뉴얼에 적힌 이름이 그래프의 이름이랑 꼭 같지는 않을 거야. 품번이 있으면 품번으로 잇고, 없으면 그래프의 이름이랑 견주는데, 띄어쓰기나 괄호만 다른 건 같은 걸로 봐 줘. '
             '이름 뒤에 붙은 수량이나 괄호 속 설명은 이름이 아니니까 떼고 견주고. 다른 매뉴얼에도 쓸 기능이니까 부품 이름을 코드에 적어 두지는 말고. 2회차 그래프에는 오일 쿨러 같은 구성 요소가 설비마다 따로 있어. '
             '그러니까 구성 요소는 같은 이름이 여러 설비에 있으면 하나만 고르지 말고 다 잇되, 그 문서를 쓰는 설비에만 이어 줘. 어느 모델 설비에 쓰는 문서인지는 문서 목록에 적혀 있어. 부품은 달라. '
             '그래프에 한 번씩만 있으니까 맞는 게 하나일 때만 이어 줘. 그리고 구성 요소든 부품이든, 이름 일부만 맞아서 여러 개에 다 맞으면 억지로 잇지 말고 못 정했다고 남겨 줘. 그래프에 없는 이름은 새로 세울 걸로 적어만 두고.',
             [('구성 요소랑 준비사항에 적힌 이름', '그래프의 구성 요소 · 부품에 이을 이름은 이 두 항목에 있습니다'),
              ('품번이 있으면 품번으로', '품번은 부품 하나만 가리킵니다. 이름은 표기가 흔들립니다'),
              ('떼고 견주고', '「리턴 필터 엘리먼트 1개」처럼 수량이 붙거나 괄호로 설명이 붙은 이름은, 그대로 견주면 그래프에 있는 부품도 못 찾습니다'),
              ('부품 이름을 코드에 적어 두지는 말고', '이름 표를 코드에 박아 두면 다른 매뉴얼 · 다른 그래프에서는 처음부터 다시 짜야 합니다'),
              ('그 문서를 쓰는 설비에만 이어 줘', '2회차 그래프는 설비마다 구성 요소를 따로 세웠습니다. 같은 종류가 설비마다 있는 것은 고를 일이 아니지만, '
               '정기 점검표는 1~3호기에 쓰는 문서라 4호기 주 펌프에까지 이으면 4호기를 물을 때 맞지 않는 점검과 부품이 답으로 나옵니다'),
              ('부품은 달라', '구성 요소는 설비마다 따로 있어 같은 이름에 다 잇지만, 부품은 그래프에 한 번씩만 있습니다. 여럿에 맞으면 어느 부품인지 사람이 원문을 보고 정합니다'),
              ('억지로 잇지 말고', '틀리게 이으면 다른 부품의 조치가 답으로 나옵니다. 남긴 것은 사람이 봅니다'),
              ('새로 세울 걸로 적어', '넣는 것은 검토 뒤라, 개체 연결은 무엇을 새로 세울지만 적어 둡니다')])
PICK = R.ask('뽑은 줄을 사람이 다 볼 수는 없으니까, 사람이 볼 줄만 골라 주는 기능을 만들어 줘. 먼저 틀리면 위험한 줄이야. '
             '근거 문장이 적혀 있는데 원문에서는 안 찾아지는 줄, 아까 개체 연결에서 못 정했거나 새로 세울 이름이 든 줄, 안전 조건이 비었거나 매뉴얼에 없다고 적힌 줄. '
             '「않는다」 같은 부정하는 말이나 숫자도 틀리면 위험한데, 그런 말이 든 줄을 다 고르면 너무 많아. 그러니까 근거 문장이 있는 줄은 내용이랑 근거 문장을 견줘서, 부정하는 말이 둘 중 한쪽에만 있는 줄이랑 근거 문장에 없는 숫자가 든 줄만 골라 줘. '
             '그리고 위험한 줄만 봐서는 나머지가 괜찮은지 알 수 없으니까, 나머지에서도 몇 줄을 무작위로 골라 줘. 다만 판정을 적고 다시 돌려도 같은 줄이 나오게 해 줘. 줄마다 왜 골랐는지도 붙여 주고.',
             [('안전 조건이 비었거나 매뉴얼에 없다고 적힌', '뽑을 때 원문에 없는 항목은 「매뉴얼에 없음」으로 적혀 옵니다. 안전 조건이 그렇다면 사람이 원문을 따라가 봐야 합니다'),
              ('근거 문장이 있는 줄은 내용이랑 근거 문장을 견줘서', '근거 문장이 없는 「매뉴얼에 없음」 줄은 견줄 것이 없습니다. 그런 줄까지 견주면 고를 줄이 너무 많아집니다'),
              ('부정하는 말이 둘 중 한쪽에만', '부정이 빠지거나 숫자가 바뀐 줄은 근거 문장과 나란히 놓아야 보입니다. 들어 있기만 한 줄을 다 고르면 너무 많아 고르는 뜻이 없습니다'),
              ('다시 돌려도 같은 줄이 나오게', '판정을 적은 뒤 다시 돌려 판정이 붙었는지 봅니다. 돌릴 때마다 무작위로 새로 고르면 판정하지 않은 줄이 섞입니다'),
              ('나머지에서도 몇 줄을 무작위로', '위험한 줄만 보면 나머지가 괜찮은지는 모릅니다. 몇 줄을 무작위로 골라 봐서 나머지를 믿을 근거로 삼습니다')])
REVIEW = R.ask('고른 줄은 내가 결과 화면에서 근거 문장이랑 나란히 놓고 보고 있어. 다 보고 나서 판정을 한꺼번에 말할 테니까, 그때 줄마다 채택, 수정, 제외, 보류 가운데 무엇인지랑 그 까닭, 그리고 누가 언제 판정했는지를 판정 표에 적어 줘. '
               '수정한 줄은 어떻게 고쳤는지랑 근거 문장도 같이 적고. 나중에 왜 그렇게 정했는지 되짚어 볼 수 있어야 하거든.',
               [('판정을 한꺼번에 말할 테니까', '고른 줄을 다 본 뒤 한 번에 말합니다. 한 줄씩 묻고 답하면 대화만 길어집니다'),
                ('누가 언제 판정했는지', '나중에 왜 그렇게 정했는지 되짚는 실마리입니다')])
SHAPE = R.ask('뽑은 SOP를 그래프에 넣는 기능을 만들어 줘. 실제로 넣는 건 판정 표를 다 채운 다음에 할 거라, 지금은 어떤 모양으로 넣을지만 정하려고 해. '
              'SOP 하나는 조치 방법으로, 그 안의 수행 단계는 순서를 단 작업 단계로 세우고, 적용 대상은 고장 유형으로 세워서 조치 방법과 이어 줘. 고장 유형과 조치 방법 사이의 관계 유형은 세 가지로 나뉘어. '
              '증상을 우선 낮추는 조치면 완화, 원인을 없애는 조치면 근본, 고장 나기 전에 미리 막는 조치면 예방이야. 어느 쪽인지는 완화 · 근본 항목에 적혀 있으니까, 그걸 보고 관계 유형을 갈라 줘. '
              '보전팀 질문에는 작업 전에 할 것, 하면 안 되는 것, 끝났는지 보는 기준, 챙길 부품을 묻는 것도 있어. '
              '그래프에서 그걸 찾으려면 항목이 따로 서 있어야 하니까, 작업 전제 조건, 안전 조건, 금지 사항, 완료 확인 기준도 항목마다 따로 세워서 조치 방법에 이어 줘. '
              '준비사항과 구성 요소는 개체 연결에서 이은 대로 그래프의 부품과 구성 요소에 잇고, 그래프에 없어서 새로 세울 걸로 적어 둔 이름은 새로 세워서 이어 줘. 넣는 지식마다 근거 문장과 그 문장이 나온 절, 판정 기록도 붙여 주고. '
              '그리고 고쳐서 다시 넣을 때마다 같은 게 또 생기면 안 되니까, 이미 들어 있는 건 새로 만들지 않게 해 줘. 같은 건지는 고장 유형은 이름으로, 조치 방법은 SOP 번호로, 작업 단계는 SOP 번호랑 몇 번째 단계인지로 보면 돼.',
              [('관계 유형을 갈라 줘', '3회차에서 고장 유형과 조치를 완화 · 근본 · 예방으로 갈라 이었습니다. Codex는 수업에서 배운 것을 모르니 「3회차 모양대로」 대신 그 뜻을 말로 풀어 부탁합니다'),
               ('보전팀 질문에는', '무엇을 어떤 모양으로 넣을지는 답할 질문이 정합니다. 질문이 묻는 항목이 그래프에 따로 서 있어야 관계를 따라가 답을 찾습니다'),
               ('개체 연결에서 이은 대로', '개체 연결에서 매뉴얼에 적힌 이름을 그래프의 부품 · 구성 요소에 이어 두었습니다. 넣을 때는 그 결과대로 관계만 겁니다'),
               ('새로 세워서 이어 줘', '개체 연결은 새로 세울 이름을 적어만 두었습니다. 판정에서 빼지 않은 것은 넣을 때 새 노드로 섭니다'),
               ('그 문장이 나온 절', '매뉴얼이 고쳐지면 바뀐 절에서 온 지식을 이 절로 찾습니다'),
               ('이미 들어 있는 건 새로 만들지 않게', '고쳐서 다시 넣을 때마다 같은 노드가 또 생기면 질문의 답이 겹칩니다(MERGE)')])
INSERT = R.ask('검토하려고 고른 줄은 고칠 건 고쳤고 나머지는 원문이랑 맞았으니까, 고르지 않은 줄도 믿고 넣으려고 해. 고르지 않은 줄은 판정 표에 채택으로 적되, 내가 직접 본 줄이랑 구별되게 까닭에는 볼 줄로 고르지 않았다고 적어 줘. '
               '그다음 제외하거나 보류한 줄만 빼고 그래프에 넣을 거야. 넣는 기능이 그 줄들을 건너뛰게 해 두고, 넣는 명령을 알려 줘. 넣는 건 내가 터미널에서 칠게.',
               [('고르지 않은 줄도 믿고', '무작위로 고른 줄까지 맞았으니 나머지를 믿고 넣습니다'),
                ('볼 줄로 고르지 않았다고', '사람이 본 줄과 믿고 넣은 줄이 판정 표에서 갈립니다')])
ASK = R.ask('보전팀 질문 여섯 개를 쿼리로 바꿔서 그래프에 물어봐 줘. 그래프가 제대로 답하는지 보려는 거니까, 답안지를 보고 SOP 번호를 콕 집지는 말고, 질문에 나온 말에서 시작해서 넣을 때 이은 관계를 따라가서 찾아 줘. '
            '예를 들어 경보가 뜨면 바로 할 조치는 고장 유형에 완화로 이어진 조치야. 그리고 답마다 근거 문장이랑 어느 문서 몇 절인지도 붙여 줘.',
            [('SOP 번호를 콕 집지는 말고', '답안지를 보고 번호를 집으면 그래프가 아니라 우리가 답을 고른 셈이라, 그래프가 질문에 답하는지 확인이 안 됩니다'),
             ('넣을 때 이은 관계를 따라가서', '문서로만 찾으면 그 문서의 조치가 다 나와서, 무엇이 답인지 사람이 다시 골라야 합니다'),
             ('어느 문서 몇 절인지', '답을 믿으려면 근거를 원문에서 바로 찾아볼 수 있어야 합니다')])
HX_PLACE = R.ask('열교환기 매뉴얼을 그래프에 넣을 자료가 extra 폴더에 와 있어. 매뉴얼, 그 줄이 더해진 문서 목록, 앞 실습에서 이 매뉴얼까지 뽑은 SOP 줄, 곧 들어올 8호기 그래프 쿼리야. '
                 '문서 목록이랑 SOP 줄은 지금 쓰는 걸 이걸로 바꾸고, 매뉴얼이랑 8호기 그래프 쿼리는 받은 자료에 더해 줘. 잇고 넣는 건 내가 돌릴게.',
                 [('extra 폴더에 와 있어', '새로 온 자료는 받은 자료(data)에 섞이지 않게 랩 맨 위 extra 폴더에 따로 있습니다. 어디 있는지 알려 줘야 Codex가 그 자료를 찾습니다'),
                  ('지금 쓰는 걸 이걸로 바꾸고', 'extra 폴더의 파일은 프로그램이 읽지 않습니다. 지금 쓰는 자리에 있어야 잇기 · 고르기 · 넣기가 새 줄을 씁니다'),
                  ('잇고 넣는 건 내가 돌릴게', '잇기 · 고르기 · 넣기는 앞에서 한 대로 내가 결과를 보며 돌립니다')])
MODEL = R.ask('보전팀이 새로 보낸 열교환기 매뉴얼은 4호기 같은 HPP-45B 모델 설비에 쓰는 문서야. 문서 목록의 적용 모델에 그렇게 적혀 있어. '
              '앞에서 만든 개체 연결은 구성 요소를 설비마다 이었는데, 그러면 같은 모델 설비가 새로 들어올 때마다 매뉴얼을 다시 넣어야 해. 그러니까 넣는 기능이 문서 목록의 적용 모델을 읽어서, 조치 방법을 그 모델에도 잇게 더해 줘. '
              '그러면 같은 모델 설비가 새로 들어와도 모델을 따라가서 조치를 찾을 수 있어. 그리고 질문 쿼리에 질문을 하나 더해 줘. 설비마다, 그 설비의 모델에 쓰는 매뉴얼에서 냉각 성능이 떨어질 때 할 조치가 뭔지 묻는 질문이야. '
              '답마다 어느 설비인지랑 근거 문장, 어느 문서 몇 절인지도 붙여 줘. 이 질문의 답은 묻기 전에 매뉴얼 원문에서 찾아서 답안지에 먼저 적어 주고.',
              [('그 모델에도 잇게', '설비마다 이어 두면 나중에 들어온 같은 모델 설비에는 아무 조치도 이어지지 않습니다. 모델에 이어 두면 새 설비도 모델을 따라 찾아갑니다'),
               ('문서 목록의 적용 모델을 읽어서', '어느 문서를 어느 모델에 쓰는지는 문서 목록이 압니다. 문서 번호를 코드에 박지 않으면 모델에 쓰는 매뉴얼이 또 와도 목록 한 줄이면 됩니다'),
               ('설비마다', '같은 모델 두 대가 같은 근거로 답하는지 보려는 질문입니다'),
               ('답안지에 먼저', '질문을 더하면 그 답도 결과를 보기 전에 원문에서 찾아 답안지에 먼저 적습니다 — 통합반에서 한 그대로입니다')])


LOAD_LEAD = '앞 실습에서 매뉴얼로 뽑은 SOP 줄을 2회차 설비 · 부품 그래프의 노드에 잇고, 틀리면 위험한 줄을 골라 판정한 뒤 넣고, 보전팀 질문으로 확인합니다.'
LOAD_READY = '4-5 실습 파일과, Codex를 쓸 수 있는 VS Code, 그리고 켜 둔 Docker Desktop이 필요합니다.'
SHAPE_TABLE = (('SOP 하나', '조치 방법 — SOP 번호로 같은 것을 알아본다'),
               ('수행 단계', '순서를 단 작업 단계 — SOP 번호와 몇 번째 단계로 알아본다'),
               ('적용 대상', '고장 유형 — 이름으로 알아보고, 조치 방법과는 완화 · 근본 · 예방으로 잇는다'),
               ('작업 전제 조건 · 안전 조건 · 금지 사항 · 완료 확인 기준', '항목마다 따로 세워 조치 방법에 잇는다'),
               ('구성 요소 · 준비사항', '개체 연결에서 이은 그래프의 구성 요소 · 부품에 잇는다'))


def load_steps():
    """4-5 실습 가이드 단계 — 두 반이 같다. 실전반이 끝에 더하는 단계(model_steps)는 실전반에만 내는 가이드에 있다(extra_guide)."""
    S, E = L.step, lambda key: shown('load', key)
    return [
        S('폴더 열고 자료 확인하기', [
            f'4-5 실습 파일의 압축을 풀면 `{LOAD_FOLDER}` 폴더가 나옵니다. 이 폴더를 VS Code로 엽니다.',
            '앞 실습에서 뽑은 SOP 줄은 아직 지식 후보라, 지식 그래프에는 한 줄도 들어가지 않았습니다. 이번에는 그 줄을 2회차 설비 · 부품 그래프에 넣는 기능을 만듭니다. '
            '`data/extracted`의 SOP 줄과 `app/features`의 앞 실습 기능은 강사 판이라, 내가 만든 것과 조금 달라도 이 판으로 시작합니다.'],
          OPEN,
          side=[L.table(('`data`', '받은 자료 — 매뉴얼 원문(`manuals`), 문서 목록, 보전팀 요청, 앞 실습에서 뽑은 SOP 줄(`extracted`), 2회차 설비 · 부품 그래프(`graph`). 읽기만 합니다'),
                        ('`app/features`', '앞 실습의 기능과, 이번에 Codex와 채울 빈 파일들 — 답안지, 개체 연결, 볼 줄 고르기, 판정 표, 넣기, 질문 쿼리'),
                        RULES, *COMMON, EXTRA_LINE)],
          run=[('python run.py', E('01'))], group='준비', care=TRUST,
          tip='결과 화면이 열리고 SOP 줄 242개가 나오면 됩니다. SOP는 열네 개인데 항목 하나가 한 줄이라 줄이 많습니다. '
              '이 화면은 닫지 말고, 다음부터는 명령을 실행한 뒤 F5로 새로 고칩니다.'),
        S('랩 DB 켜기', [
            '넣을 곳인 그래프 DB를 켭니다. 이 폴더에서만 쓰는 랩 DB이고, 비어 있으면 2회차 설비 · 부품 그래프를 넣어 둡니다.'],
          'Docker Desktop을 켜 둔 채, 터미널에서 이 명령을 실행하세요.',
          run=[('python run.py db', E('02'))],
          tip='「랩 DB에 든 노드」에 설비(Asset) 4개 · 구성 요소(Component) 35개 · 부품(Part) 10개 · 센서(Sensor) 39개가 보이면 됩니다. '
              '레이블은 그래프 DB의 영어 이름 그대로 나옵니다.'),
        S('답안지부터 만들어 두기', [
            '맨 끝에 보전팀 질문을 그래프에 물어 채점하려면 답안지가 먼저 있어야 합니다. 질문마다 답을 매뉴얼 원문(쿨러 매뉴얼 · 정기 점검표)에서 찾아 근거 문장과 함께 적게 합니다. '
            '뽑아 둔 줄에서 가져오면 잘못 뽑힌 줄까지 답안지에 들어가니, 꼭 원문에서 찾게 합니다.'],
          'Codex 새 대화를 열고 답안지를 부탁하세요. 답이 오면 근거 문장 한두 개를 원문에서 [Ctrl+F]로 찾아보세요.',
          side=[L.file('data/maintenance_request.md', memo_questions())], asks=(EXPECT,), ai=1, group='답안지', care=ALLOW,
          tip='질문 여섯 개마다 답과 근거 문장이 답안지(`expected_answers.csv`)에 있고, 찾아본 근거 문장이 원문에 글자 그대로 있으면 됩니다.'),
        S('개체 연결 — 그래프의 설비 · 부품에 잇기', [
            '글에 적힌 이름을 그래프에 이미 있는 노드에 잇는 개체 연결입니다. 구성 요소 · 준비사항 항목의 이름을 2회차 그래프의 구성 요소 · 부품에 이어야, 설비를 물었을 때 그 설비의 매뉴얼 조치까지 따라갑니다.',
            '품번이 있으면 품번으로, 없으면 이름으로 잇되 띄어쓰기 · 괄호, 이름 뒤의 수량 · 괄호 속 설명은 표기 차이로 봅니다. 구성 요소는 그 문서를 쓰는 모델의 설비(문서 목록의 적용 모델)마다 다 잇고, '
            '부품은 맞는 것이 하나일 때만 잇습니다. 여럿에 맞으면 남기고, 그래프에 없는 이름은 새로 세울 것으로 적어만 둡니다. 다른 매뉴얼에도 쓸 기능이라 부품 이름을 코드에 적지 않습니다.'],
          '잇는 기준을 말해 기능을 부탁하고, 이 명령을 실행하세요.',
          run=[('python run.py link', E('04'))], asks=(LINK,), ai=1, group='개체 연결과 검토',
          tip=['이은 이름마다 방법(품번 · 이름 · 새로 · 남김)이 보이고, 주 펌프 A가 1~3호기의 주 펌프에만 이어지면 됩니다. 4호기는 다른 모델이라 빠집니다.',
               '구성 요소가 모두 「남김」으로 나오면, 같은 이름이 설비마다 있는 것은 못 정하는 경우가 아니라고 다시 말해 고치게 합니다.']),
        S('사람이 볼 줄만 고르기', [
            '242줄을 사람이 다 볼 수는 없으니, 틀리면 위험한 줄과 나머지에서 무작위로 고른 몇 줄만 봅니다. 위험한 줄은 근거 문장이 원문에서 안 찾아지는 줄, '
            '개체 연결에서 못 정했거나 새로 세울 이름이 든 줄, 안전 조건이 비었거나 「매뉴얼에 없음」인 줄, 그리고 근거 문장과 견줘 부정하는 말(「않는다」)이 한쪽에만 있거나 근거 문장에 없는 숫자가 든 줄입니다.',
            '무작위로 고르는 줄은 다시 돌려도 같은 줄이 나오게 합니다. 판정을 적은 뒤 다시 돌려 판정이 붙었는지 봐야 하기 때문입니다.'],
          '고르는 기준을 말해 기능을 부탁하고, 이 명령을 실행하세요.',
          run=[('python run.py pick', E('05'))], asks=(PICK,), ai=1,
          tip='볼 줄이 고른 까닭과 함께 나오면 됩니다. 개체 연결에서 못 정한 씰 키트 줄도 올라와 있는지 봅니다.'),
        S('검토하고 판정 적기', [
            '고른 줄을 결과 화면에서 근거 문장과 나란히 놓고 원문과 견줘, 채택 · 수정 · 제외 · 보류 가운데 하나로 내가 판정합니다. Codex에게는 판정 표(`review_log.csv`)에 옮겨 적는 일만 맡기고, '
            '수정한 줄은 고친 내용과 근거 문장, 누가 언제 판정했는지도 함께 적게 합니다.',
            '따져 볼 만한 줄은 「않는다」가 빠진 금지 사항, 근거 문장에 없는 숫자, 비었거나 뜻이 거꾸로인 안전 조건(빠지면 안 되는 것은 원문을 따라가 채웁니다), 못 정한 부품 이름, '
            '부품이 아닌 이름(사람 · 공기) 같은 것입니다. 골라졌다고 다 틀린 것은 아닙니다.'],
          '판정을 적어 달라고 먼저 부탁하고, 다 본 뒤 판정을 한꺼번에 말하세요. 다시 실행해 판정이 붙었는지 보세요.',
          run=[('python run.py pick', E('06'))], asks=(REVIEW, verdict('verdicts_load.txt')), ai=2,
          tip=['고른 줄마다 판정이 붙고, 수정한 줄에는 고친 내용이 보이면 됩니다.',
               '정답 보기의 두 번째 글은 영상에서 고른 줄에 내린 판정입니다. 내가 고른 줄이 다르면 내 줄을 보고 내 판정을 말합니다.']),
        S('그래프에 넣을 모양 정하기', [
            '이론에서 배운 적재를 하는 기능입니다. 넣는 것은 판정 표를 다 채운 다음이라, 지금은 넣을 모양만 정합니다. 대화가 길어졌으니 새 대화를 엽니다. 개체 연결 결과도 판정도 파일에 남아 있습니다.',
            '고장 유형과 조치 방법 사이는 3회차에 배운 완화 · 근본 · 예방으로 가르는데, Codex는 수업을 모르니 뜻을 풀어 말합니다. 보전팀 질문이 묻는 항목은 따로 세우고, 넣는 지식마다 근거 문장 · 절 · 판정 기록을 붙입니다. '
            '고쳐서 다시 넣어도 같은 것이 또 생기지 않게(MERGE), 무엇으로 같은 것을 알아볼지도 정해 줍니다.'],
          'Codex 새 대화를 열고, 넣을 모양을 부탁하세요.',
          side=[L.table(*SHAPE_TABLE)], asks=(SHAPE,), ai=1, group='넣고 확인하기',
          tip='넣는 기능이 생기고, 같은 것을 무엇으로 알아보는지(조치 방법은 SOP 번호, 고장 유형은 이름, 작업 단계는 SOP 번호와 단계 번호)가 Codex의 답에 나오면 됩니다. 넣는 것은 다음 단계에서 합니다.'),
        S('뺄 것만 빼고 넣기', [
            '넣는 줄은 모두 판정이 있어야 합니다. 무작위로 고른 줄까지 원문과 맞았으니 고르지 않은 줄도 믿고 채택으로 적되, 까닭에 볼 줄로 고르지 않았다고 적어 사람이 본 줄과 가릅니다. '
            '그다음 제외 · 보류한 줄만 건너뛰고 넣습니다. 랩 DB에 닿는 명령은 내 터미널에서 칩니다.'],
          '판정 표를 채우고 넣는 명령을 알려 달라고 부탁한 뒤, 이 명령을 실행하세요.',
          run=[('python run.py load', E('08'))], asks=(INSERT,), ai=1,
          tip='넣기 전과 뒤에서 고장 유형(FailureMode) · 조치 방법(Procedure) · 작업 단계(Step)가 새로 생기고, 새로 생긴 설비 · 구성 요소 · 부품은 그래프에 없던 것뿐이면 됩니다. '
              '「설비에 달리지 않은 구성 요소」가 나오면 넣는 기능을 고칩니다.'),
        S('보전팀 질문으로 확인하기', [
            '이론에서 배운 역량 질문으로 확인입니다. 보전팀 질문 여섯 개를 쿼리로 바꿔 그래프에 묻고, 그래프의 답을 답안지 옆에 놓고 채점합니다.',
            '답안지를 보고 SOP 번호를 콕 집어 찾게 하면 그래프가 아니라 우리가 답을 고른 셈입니다. 질문에 나온 말에서 시작해 넣을 때 이은 관계를 따라가게 합니다. '
            '예를 들어 경보가 뜨면 바로 할 조치는 고장 유형에 완화로 이어진 조치입니다.'],
          '질문 쿼리를 부탁하고, 이 명령으로 물어보세요.',
          run=[('python run.py ask', E('09'))], asks=(ASK,), ai=1,
          tip=['질문마다 그래프의 답이 답안지의 답 옆에 근거와 함께 나오면 됩니다. 틀린 답은 추출 · 개체 연결 · 넣기 · 질문 쿼리 가운데 어디 탓인지 찾아 그 자리만 고칩니다.',
               '**내 말로** 왜 답안지를 원문에서 먼저 만들었는지, 이름이 다른 부품을 무엇으로 같은 것으로 봤는지, 왜 다 보지 않고 고른 줄만 봤는지, 넣을 때 무엇으로 같은 것을 알아봤는지 말해 봅니다. '
               f'만든 기능과 판정 표는 `app/features`에 있습니다. {STORE}']),
    ]


def model_steps():
    """실전반 추가 단계(코딩랩 「실전반 덧붙임」) — 새 열교환기 매뉴얼의 줄을 통합반과 같은 고르기 · 판정을 거쳐 넣고, 조치를 문서의 적용 모델에도 이어
    넣은 뒤에 들어온 같은 모델 설비(8호기)도 다시 넣지 않고 같은 근거로 답하는지 본다. 처음 보는 문서일수록 검토를 건너뛰지 않는다.
    자료는 처음 받은 폴더 맨 위 extra/에 있고, 이 단계 첫 부탁(HX_PLACE)으로 data/의 같은 자리에 넣는다."""
    E = lambda key: shown('load', key)
    return [L.step('새 모델 매뉴얼을 검토해 넣고 모델에 잇기', [
        '열교환기 매뉴얼은 설비 한 대가 아니라 HPP-45B 모델의 설비 모두에 쓰는 문서입니다. 지금 그래프에서 그 모델 설비는 4호기(HYD-04) 하나이고, 곧 8호기(HYD-08)가 들어옵니다.',
        f'이 단계의 자료는 처음 받은 폴더 맨 위 `{EXTRA_FOLDER}`에 들어 있습니다. 열교환기 매뉴얼, 그 줄이 더해진 문서 목록(적용 모델 HPP-45B), '
        '앞 실습에서 그 매뉴얼까지 뽑은 SOP 줄(`extracted/sop_rows.csv`), 곧 들어올 8호기의 그래프 쿼리(`graph/new_unit.cypher`)입니다. '
        f'`{EXTRA_FOLDER}`의 파일은 프로그램이 읽지 않으니, Codex에게 `data`의 같은 자리에 넣게 합니다. 문서 목록과 SOP 줄은 새 판으로 바뀌고, 매뉴얼과 그래프 쿼리는 더해집니다.',
        '새로 온 줄도 앞에서 한 대로 잇고, 볼 줄을 골라 판정한 뒤 넣습니다. 처음 보는 문서일수록 검토를 건너뛰지 않습니다. 이미 판정한 옛 줄이 다시 오르면 새 줄에서 고르게 고치고, '
        '고르지 않은 새 줄은 볼 줄로 고르지 않았다는 까닭과 함께 채택으로 적게 합니다.',
        '조치 방법을 그 문서의 적용 모델에도 이으면, 넣은 뒤에 들어온 같은 모델 설비도 매뉴얼을 다시 넣지 않고 모델을 따라 조치를 찾습니다. 설비마다 묻는 질문도 하나 더합니다.'],
        f'탐색기에서 `{EXTRA_FOLDER}` 폴더를 펼쳐 본 뒤, Codex에게 지금 쓰는 자리에 넣어 달라고 하고 잇고 고르고 판정을 말하세요. 모델에도 잇게 부탁해 넣은 다음, 8호기를 더하고 다시 물어보세요.',
        run=[('python run.py link', E('10a')), ('python run.py pick', E('10b')), ('python run.py load', E('10c')),
             ('python run.py add', E('10d')), ('python run.py ask', E('10e'))],
        asks=(HX_PLACE, verdict('verdicts_hx.txt', '실전반'), MODEL), ai=3, group='추가 단계',
        tip=['열교환기 매뉴얼의 이름은 4호기의 노드에만 이어지고, 넣은 뒤 조치 방법과 모델 사이의 관계가 새로 생기면 됩니다. 8호기를 더하면 설비 · 구성 요소 · 센서만 늘고 조치 방법은 그대로입니다.',
             '새 질문에서 4호기와 8호기가 같은 조치를 같은 근거 문장으로 내면 됩니다. 8호기는 넣은 뒤에 들어왔는데도 답이 나옵니다.',
             '**내 말로** 새 문서의 줄도 고르고 판정한 까닭, 설비마다 잇지 않고 모델에 이은 까닭, 8호기가 넣은 뒤에 들어왔는데도 답이 나온 까닭을 말해 봅니다.'])]


def build_load(folder):
    D.write(folder / 'data', 'load')
    F.write(folder / 'data/extracted/sop_rows.csv', shipped('extract_sop_rows.csv'))
    templates(folder, A.extract_files())
    templates(folder, LOAD_TEMPLATES)
    rules = provided(folder, 'run_graph.py', {'actions.py': 'load_actions.py', 'extract_actions.py': 'extract_actions.py'}, 'load', doc=LOAD_DOC)
    write_metadata(folder, LOAD_TITLE, LOAD_PURPOSE, extra_rules=rules, readme_file=False)
    lab_steps = load_steps()
    F.write_guide(folder, L.page(LOAD_NO, LOAD_NAME, LOAD_LEAD, LOAD_READY, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': LOAD_TITLE, 'kind': 'ingest-load-v1'}, lab_steps


# ═════════════════════════════════ ingest-update(VS Code 3) ═════════════════════════════════
UPDATE_FOLDER = 'ingest-update-lab'
UPDATE_TITLE = '고친 매뉴얼의 바뀐 절만 출처로 찾아 다시 넣기'
UPDATE_PURPOSE = ('이론에서 배운 출처 · 판본으로, 보전팀이 고쳐 낸 쿨러 매뉴얼의 새 판을 넣습니다. 다 지우고 다시 넣지 않고, 바뀐 절에서 온 지식만 출처로 찾아 다시 뽑고 '
                  '새로 뽑힌 것만 판정하며, 지난 기준은 지우지 않고 질문의 답에서만 뺍니다.')
UPDATE_DOC = LOAD_DOC.replace('python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 설비 · 부품 그래프(data/graph/session2_graph.cypher)를 넣는다.',
                              'python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 설비 · 부품 그래프(data/graph/session2_graph.cypher)와 앞 실습에서 넣은 지식\n'
                              '                           (data/extracted/sop_rows.csv를 app/features/의 link · load 기능과 판정 표로)을 다시 넣는다.') + """python run.py diff         그래프에 넣어 둔 판과 문서 목록의 지금 쓰는 판이 다른 문서를 절마다 견준다 — 바뀐 절 → output/changes.json
python run.py changed      바뀐 곳 찾기 — app/features/changed.cypher의 첫 쿼리를 문서마다 랩 DB에 보낸다.
                           넘기는 값: $doc(문서 번호) · $old_rev(넣어 둔 판) · $new_rev(지금 쓰는 판) · $sections(바뀐 절 이름 목록)
                           돌려줄 열: 찾은 지식마다 SOP(SOP 번호) · 근거_문장(그래프에 적어 둔 근거 문장 그대로) — 이 둘로 다시 뽑을 SOP와 바꿀 줄을 안다
                           → output/changed.json
python run.py reextract    찾은 SOP가 든 청크만 새 판에서 앞 실습의 기능(app/features/의 chunks · extract)으로 다시 뽑는다 — 청크는 모두 넘기고,
                           찾은 SOP가 든 청크만 뽑게 '뽑음': True, 나머지는 '뽑음': False(목차 · 같이 읽을 절로만 쓴다)를 붙인다.
                           바뀐 곳 찾기가 찾은 줄만 새로 뽑은 줄로 바꾸고, 나머지 줄은 지난 판 줄을 그대로 두고 어느 판에서 왔는지만 새 판으로 고쳐 적는다
                           → output/sop_rows.csv. 그대로 둔 줄인데 근거 문장이 새 판에 없으면 판정에 넘긴다. 그 뒤 pick은 바꾼 줄과 판정에 넘긴 줄만 넘긴다
"""
UPDATE_TEMPLATES = {'changed.cypher': '// 바뀐 절에서 온 지식을 찾는 쿼리 하나 — 넘기는 값과 돌려줄 열은 run.py 맨 위 설명 · 쿼리 끝은 ;\n'}

# 따라가기 쿼리 — 고친 판 랩은 앞 편 지식을 미리 준 넣기 기능(강사 판 모양)으로 다시 넣으므로 이 모양이 늘 같다(update_actions.rebuild)
TRACE_QUERY = ("MATCH (p:Procedure {id: 'SOP-COOL-11'})-[:HAS_STEP|HAS_CRITERION]->(k)\n"
               "RETURN coalesce(k.slot, '수행_단계') AS 항목, k.text AS 내용, k.evidence AS 근거_문장, k.section AS 절,\n"
               "       k.doc + ' ' + k.rev + '판' AS 문서와_판, k.verdict AS 판정, k.reason AS 까닭, k.reviewer AS 판정한_사람, k.reviewedAt AS 판정한_때\n"
               "ORDER BY 항목")
FIND = R.ask('쿨러 매뉴얼이 새 판으로 고쳐져서, 바뀐 절에서 온 지식만 다시 뽑으려고 해. 새 판에서는 회복 판정 절 하나만 바뀌었어. 그런데 SOP의 지식이 그 SOP가 적힌 절에서만 오는 건 아니야. 완료 확인 기준처럼 다른 절에서 온 것도 있잖아. '
             '그래프에 넣어 둔 지난 판 지식에는 근거 문장마다 어느 절에서 왔는지 적어 뒀어. 그걸 보고, 바뀐 절에서 온 지식을 작업 단계든 다른 항목이든 가리지 말고 다 찾는 쿼리를 만들어 줘.',
             [('그래프에 넣어 둔 지난 판 지식', '새 판은 아직 그래프에 없습니다. 찾을 곳은 지금 그래프에 든 지난 판 지식입니다'),
              ('어느 절에서 왔는지 적어 뒀어', '앞 편에서 근거마다 적어 둔 절이 출처입니다. SOP가 든 절이 그대로여도 걸려 나옵니다'),
              ('작업 단계든 다른 항목이든 가리지 말고', '완료 확인 기준은 예일 뿐입니다. 한 항목만 찾게 짜면 다른 항목이 그 절에서 왔을 때 놓칩니다')])
KEEP = R.ask('새로 뽑힌 걸 그대로 그래프에 넣으면, SOP 번호가 같아서 지난 판의 글을 덮어쓸 거야. 그러면 지난 판 기준이 사라져. 그런데 지난 판 기준대로 한 일을 나중에 되짚어 보려면, 그때 기준이 뭐였는지 알아야 해. '
             '그러니까 글이 바뀌는 지식은 지난 글을 지우지 말고 남겨 두되, 질문에 답할 때는 안 나오게 해 줘. 글이 그대로인 지식은 새 판에서도 맞으니까, 노드를 새로 만들지 말고 어느 판에서 왔는지만 새 판으로 고쳐 줘. '
             '그렇게 해 놓고, 새로 뽑힌 걸 그래프에 넣는 명령을 알려 줘. 넣는 건 내가 터미널에서 칠게.',
             [('지우지 말고 남겨 두되', '지난 판 기준으로 내린 판단이 무엇을 따랐는지 사라지지 않게 합니다'),
              ('글이 바뀌는 지식은', '이번에 바뀐 것은 완료 확인 기준이지만, 다음 개정에서는 다른 항목이 바뀔 수 있습니다'),
              ('노드를 새로 만들지 말고', '바뀌지 않은 지식까지 판마다 한 벌씩 새로 만들면 그래프가 판마다 불어나고, 무엇이 바뀌었는지가 오히려 묻힙니다')])
AGAIN = R.ask('매뉴얼이 새 판으로 바뀌었으니까 답안지도 바뀌어야 해. 답안지에서 "팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나"의 답을 먼저 새 판 원문으로 고쳐 줘. 고친 답은 내가 새 판 원문을 열어서 확인해 볼게. '
              '그다음 같은 질문을 그래프에 다시 물어서, 답이 새 판의 근거 문장으로 나오는지, 지난 기준이 섞여 나오지는 않는지 답안지 옆에 놓고 보여 줘.',
              [('답을 먼저', '답안지도 매뉴얼을 따라 바뀝니다. 결과를 보기 전에 먼저 고칩니다')])
RETIRE = R.ask('문서 목록 새 판이 extra 폴더에 와 있는데, 정기 점검표가 폐기됐어. 지금 쓰는 문서 목록을 이걸로 바꿔 줘. 이 문서에서 뽑은 조치 방법이랑 작업 단계는 이제 질문의 답에서 빠져야 해. 그런데 지우지는 마. 폐기되기 전에 이 점검표대로 한 정비가 그때 무엇을 따랐는지, 나중에 되짚어 봐야 하거든. '
               '폐기된 문서에서 왔다고 표시만 해 둬. 넣는 기능이 문서 목록을 보고 폐기된 문서에서 온 것을 표시하게 하고, 질문 쿼리는 어느 질문이든 표시된 걸 거쳐 가는 답이면 빼고 답하게 고쳐 줘. 설비랑 부품, 고장 유형은 문서와 상관없이 있는 거니까, 그것들에는 표시하지 말고.',
               [('extra 폴더에 와 있는데', '새로 온 문서 목록은 받은 자료(data)에 섞이지 않게 랩 맨 위 extra 폴더에 따로 있습니다. 어디 있는지 알려 줘야 Codex가 찾습니다'),
                ('이걸로 바꿔 줘', 'extra 폴더의 파일은 프로그램이 읽지 않습니다. 지금 쓰는 문서 목록이 새 판이어야 넣는 기능이 폐기를 봅니다'),
                ('지우지는 마', '폐기 전에 그 점검표를 따라 한 일이 무엇을 따랐는지 되짚을 수 있어야 합니다. 앞에서 지난 기준을 남긴 것과 같은 까닭입니다'),
                ('문서 목록을 보고', '어느 문서가 폐기됐는지는 문서 목록이 압니다. 문서 번호를 코드에 박지 않으면 다음에 다른 문서가 폐기돼도 목록만 바뀌면 됩니다'),
                ('문서와 상관없이 있는 거니까', '문서가 폐기돼도 설비 · 부품은 그대로 있고, 고장 유형에는 다른 문서의 조치가 이어져 있을 수 있습니다. 그 문서가 넣은 지식만 뺍니다')])


UPDATE_LEAD = '보전팀이 쿨러 매뉴얼의 새 판을 보냈습니다. 다 지우고 다시 넣지 않고, 바뀐 절에서 온 지식만 출처로 찾아 다시 뽑아 판정하고, 지난 기준은 지우지 않고 질문의 답에서만 뺍니다.'
UPDATE_READY = '4-7 실습 파일과, Codex를 쓸 수 있는 VS Code, 그리고 켜 둔 Docker Desktop이 필요합니다. 3단계에서 LLM 키를 넣습니다.'


def update_steps():
    """4-7 실습 가이드 단계 — 두 반이 같다. 실전반이 끝에 더하는 단계(retire_steps)는 실전반에만 내는 가이드에 있다(extra_guide).
    2단계의 쿼리는 Neo4j Browser에 넣는 글이라 browser=로 싣는다(녹화 도구 가이드읽기가 Browser 글로 읽는다 — run=에 넣으면 터미널 명령으로 읽힌다).
    그 결과는 Browser의 표라 글로 싣지 않고, 강사 참조 시험 guide가 그 쿼리를 랩 DB에 보내 열과 줄을 본다."""
    S, E = L.step, lambda key: shown('update', key)
    return [
        S('폴더 열고 자료 확인하기', [
            f'4-7 실습 파일의 압축을 풀면 `{UPDATE_FOLDER}` 폴더가 나옵니다. 이 폴더를 VS Code로 엽니다.',
            '다 지우고 새 판으로 다시 넣으면 앞 실습에서 한 판정까지 다시 해야 하는데, 고쳐진 데는 몇 군데뿐입니다. 그래서 바뀐 절에서 온 지식만 출처로 찾아 다시 뽑고, 그것만 판정해서 넣습니다.',
            '`data/manuals`에는 쿨러 매뉴얼 1판부터 3판까지 있고, 문서 목록에서 3판이 사용 중입니다. `app/features`의 앞 실습 기능과 판정 표는 강사 판이라, 내가 만든 것과 조금 달라도 이 판으로 시작합니다.'],
          OPEN,
          side=[L.table(('`data`', '받은 자료 — 쿨러 매뉴얼의 새 판까지 든 매뉴얼(`manuals`), 고친 문서 목록, 앞 실습에서 넣은 SOP 줄(`extracted`), 2회차 그래프(`graph`). 읽기만 합니다'),
                        ('`app/features`', '앞 실습의 기능과 판정 표, 그리고 이번에 Codex와 채울 바뀐 곳 찾기 쿼리'),
                        RULES, *COMMON, ('`.env.example`', 'LLM에 닿는 접속 값의 틀 — 3단계에서 씁니다'), EXTRA_LINE)],
          run=[('python run.py', E('01'))], group='준비', care=TRUST,
          tip='결과 화면이 열리고 SOP 줄 242개가 나오면 됩니다. 앞 실습에서 판정해서 그래프에 넣은 그 줄들입니다. '
              '이 화면은 닫지 말고, 다음부터는 명령을 실행한 뒤 F5로 새로 고칩니다.'),
        S('넣어 둔 지식이 어디서 왔는지 따라가기', [
            '바뀐 절에서 온 지식을 찾으려면, 그래프의 지식마다 어느 절에서 왔는지가 적혀 있어야 합니다. 앞 실습에서 넣을 때 붙인 근거 문장 · 절 · 판정 기록을 그래프에서 직접 봅니다.',
            '랩 DB는 폴더마다 따로라, 이 폴더에서 처음 켜면 2회차 그래프와 앞 실습에서 넣은 지식을 다시 넣습니다. 켠 뒤 터미널에 나온 Neo4j Browser 주소를 열고 '
            '[Connect]를 누릅니다(사용자 이름 neo4j, 비밀번호는 비워 둡니다).'],
          '랩 DB를 켜고, Neo4j Browser에 아래 쿼리를 넣어 팬 최대 운전(SOP-COOL-11)의 지식을 따라가 보세요.',
          run=[('python run.py db', E('02'))], browser=[(TRACE_QUERY, '')], group='출처 따라가기',
          tip='지식마다 근거 문장 · 절 · 문서와 판 · 판정과 그 까닭 · 판정한 사람과 때가 한 줄에 보이면 됩니다. '
              '완료 확인 기준 줄은 회복 판정 절(HM-8.6)에서 왔다고 적혀 있습니다. 이 조치가 적힌 즉시 완화 조치 절이 아닌 다른 절입니다.'),
        key_step('python run.py reextract'),
        S('바뀐 절에서 온 것 찾아 다시 추출하기', [
            '먼저 지난 판과 새 판을 절마다 견줘 무엇이 바뀌었는지 봅니다(미리 들어 있는 명령). 그다음 바뀐 절에서 온 지식을 그래프에서 찾는 쿼리를 Codex에게 만들게 합니다. '
            'SOP의 지식은 완료 확인 기준처럼 다른 절에서 오기도 하니, 지난 판 지식에 적어 둔 절(출처)을 보고 작업 단계든 다른 항목이든 가리지 않고 다 찾게 합니다.',
            '찾은 SOP는 새 판에서 앞 실습의 추출 기능으로 다시 뽑습니다. 쿼리를 랩 DB에 보내는 명령과 다시 뽑는 명령(LLM을 부릅니다)은 미리 들어 있어 내 터미널에서 칩니다.'],
          '두 판을 견준 뒤 Codex 새 대화를 열고 쿼리를 부탁하세요. 그다음 찾는 명령과 다시 뽑는 명령을 차례로 실행하세요.',
          run=[('python run.py diff', E('04a')), ('python run.py changed', E('04b')), ('python run.py reextract', E('04c'))],
          asks=(FIND,), ai=1, group='다시 뽑고 넣기', care=ALLOW,
          tip=['바뀐 절은 회복 판정 절 하나이고, 그 절에서 기준을 받아 온 조치 세 개의 완료 확인 기준이 걸려 나오면 됩니다. 조치 세 개가 적힌 절은 바뀌지 않았는데도 걸립니다.',
               '다시 뽑은 뒤에는 찾은 줄만 새로 뽑은 줄로 바뀌고, 나머지 줄은 지난 판 그대로 둔 채 어느 판에서 왔는지만 새 판으로 적힙니다. 키가 없으면 다시 뽑는 명령은 완성본 폴더에서 실행합니다.']),
        S('새로 뽑힌 것만 판정하고 지난 기준은 남기기', [
            '다시 뽑은 뒤에는 새로 뽑힌 줄만 볼 줄 고르기에 넘어옵니다. 근거 문장과 견줘 판정을 말하고, 지난 판정 기록은 지우지 않고 그 아래에 이어 적게 합니다.',
            '그대로 넣으면 SOP 번호가 같아 지난 판의 글을 덮어쓰는데, 지난 판 기준대로 한 일을 나중에 되짚으려면 그때 기준이 남아 있어야 합니다. 그래서 글이 바뀌는 지식은 지난 글을 남기되 질문의 답에는 안 나오게 하고, '
            '글이 그대로인 지식은 노드를 새로 만들지 않고 어느 판에서 왔는지만 새 판으로 고치게 합니다.'],
          '볼 줄을 고르고 판정을 말한 뒤, 지난 기준을 남기게 부탁하고 넣는 명령을 실행하세요.',
          run=[('python run.py pick', E('05a')), ('python run.py load', E('05b'))], asks=(verdict('verdicts_update.txt'), KEEP), ai=2,
          tip=['넣은 뒤 항목 노드(Criterion)가 새 기준만큼 늘고, 지난 기준을 남겨 둔 관계가 새로 생기면 됩니다. 새 기준이 지난 기준을 덮어썼다면 개수는 그대로였을 것입니다.',
               '「판정이 없는 줄」로 멈추면 결과 화면의 멈춘 자리와 까닭을 그대로 Codex에게 붙여 왜 멈췄는지 보고 고치게 합니다. 판정 표에 적힌 내용이 지금 줄의 글과 한 글자라도 다르면 그 판정은 쓰지 않습니다.']),
        S('같은 질문 다시 묻기', [
            '질문 2(팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나)가 이번에 바뀐 기준을 묻습니다. 답안지도 매뉴얼을 따라 바뀌니, 묻기 전에 그 답부터 새 판 원문으로 고칩니다. '
            '그다음 같은 질문을 다시 물어, 새 판의 근거 문장으로 답하는지와 지난 기준이 섞이지 않는지 답안지 옆에 놓고 봅니다.'],
          '답안지를 고치고 다시 묻게 부탁한 뒤, 이 명령으로 물어보세요.',
          run=[('python run.py ask', E('06'))], asks=(AGAIN,), ai=1, group='확인',
          tip=['질문 2의 그래프의 답이 HM-8 3판으로, 냉각 효율 조건까지 답안지와 같은 뜻이면 됩니다.',
               '출처의 절이 회복 판정 절이 아니라 즉시 완화 조치 절로 나오는 줄이 있으면, 다음 개정 때 바뀐 곳 찾기 쿼리가 그 기준을 놓칩니다. 근거 문장이 든 절이 출처로 적히게 넣는 기능을 고칩니다.',
               '**내 말로** 왜 다 지우고 다시 넣지 않았는지, 바뀐 절에서 온 지식을 무엇으로 찾았는지, 지난 기준을 왜 남겼는지 말해 봅니다. '
               f'만든 기능과 판정 표는 `app/features`에 있습니다. {STORE}']),
    ]


def retire_steps():
    """실전반 추가 단계(코딩랩 「실전반 덧붙임」) — 새 문서 목록에서 정기 점검표가 폐기로 바뀌었다. 그 문서에서 온 지식만 지우지 않고 질문의 답에서 뺀다.
    새 문서 목록은 처음 받은 폴더 맨 위 extra/에 있고, 이 단계의 부탁(RETIRE)으로 data/의 문서 목록을 그 판으로 바꾼다."""
    E = lambda key: shown('update', key)
    return [L.step('문서 한 편이 폐기될 때', [
        '보전팀이 문서 목록을 새로 보냈는데, 정기 점검표(PM-02)가 폐기로 바뀌었습니다. 이 문서에서 온 조치 방법과 작업 단계는 이제 질문의 답에서 빠져야 합니다.',
        f'새로 온 문서 목록은 처음 받은 폴더 맨 위 `{EXTRA_FOLDER}/document_list.csv`에 들어 있습니다. `{EXTRA_FOLDER}`의 파일은 프로그램이 읽지 않으니, '
        'Codex에게 지금 쓰는 문서 목록(`data/document_list.csv`)을 이 판으로 바꾸게 합니다.',
        '폐기 전에 그 점검표대로 한 정비가 무엇을 따랐는지 되짚어야 하니 지우지는 않습니다. 넣는 기능이 문서 목록을 보고 폐기된 문서에서 온 것에 표시만 하게 하고, '
        '질문 쿼리는 표시된 것을 빼고 답하게 합니다. 설비 · 부품 · 고장 유형은 문서와 상관없이 있는 것이라 그대로 둡니다.'],
        f'탐색기에서 `{EXTRA_FOLDER}` 폴더의 문서 목록을 본 뒤, 목록을 바꾸고 표시하고 빼게 부탁하고, 다시 넣고 물어보세요.',
        run=[('python run.py load', E('07a')), ('python run.py ask', E('07b'))], asks=(RETIRE,), ai=1, group='추가 단계',
        tip=['새로 생기거나 지운 노드와 관계가 없고, 정기 점검을 묻는 질문 4 · 5 · 6은 그래프의 답이 없고, 쿨러를 묻는 질문 1 · 2 · 3은 그대로 답하면 됩니다.',
             '**내 말로** 폐기된 문서에서 온 것을 무엇으로 찾았는지, 지우지 않고 표시만 한 까닭과 설비 · 부품 · 고장 유형은 왜 그대로 두었는지 말해 봅니다.'])]


def build_update(folder):
    D.write(folder / 'data', 'update')
    F.write(folder / 'data/extracted/sop_rows.csv', shipped('extract_sop_rows.csv'))
    templates(folder, A.extract_files())
    templates(folder, A.load_files())
    templates(folder, {'review_log.csv': shipped('review_log.csv')})
    templates(folder, UPDATE_TEMPLATES)
    rules = provided(folder, 'run_graph.py', {'actions.py': 'update_actions.py', 'load_actions.py': 'load_actions.py', 'extract_actions.py': 'extract_actions.py'},
                     'update', doc=UPDATE_DOC)
    write_metadata(folder, UPDATE_TITLE, UPDATE_PURPOSE, extra_rules=rules, readme_file=False)
    lab_steps = update_steps()
    F.write_guide(folder, L.page(UPDATE_NO, UPDATE_NAME, UPDATE_LEAD, UPDATE_READY, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': UPDATE_TITLE, 'kind': 'ingest-update-v1'}, lab_steps


LABS = {'extract': (EXTRACT_FOLDER, build_extract), 'load': (LOAD_FOLDER, build_load), 'update': (UPDATE_FOLDER, build_update)}
EXTRA_STEPS = {'extract': (hx_steps, extract_steps), 'load': (model_steps, load_steps), 'update': (retire_steps, update_steps)}
GUIDE = {'extract': (EXTRACT_NO, EXTRACT_NAME), 'load': (LOAD_NO, LOAD_NAME), 'update': (UPDATE_NO, UPDATE_NAME)}
# 추가 단계 가이드의 머리 — 학생 글에는 반을 티 내는 말(실전반 · 덧붙임)을 쓰지 않는다(사실표 01 「추가 단계」 줄). 가이드 파일 이름의 「실전반덧붙임」은 그대로다
EXTRA_LEAD = {
    'extract': '4-4 실습을 마친 뒤 이어 하는 추가 단계입니다. 보전팀이 새로 보낸 열교환기 매뉴얼에, 만든 기능을 고치지 않고 돌려 봅니다.',
    'load': '4-5 실습을 마친 뒤 이어 하는 추가 단계입니다. 열교환기 매뉴얼을 검토해 넣고, 조치를 설비 모델에 이어 나중에 들어온 설비도 답하게 합니다.',
    'update': '4-7 실습을 마친 뒤 이어 하는 추가 단계입니다. 문서 한 편이 폐기되면, 그 문서에서 온 지식을 지우지 않고 질문의 답에서만 뺍니다.',
}


def extra_ready(lab):
    no, _ = GUIDE[lab]
    n = len(EXTRA_STEPS[lab][1]())
    db = ' 랩 DB에는 실습에서 넣은 지식이 들어 있어야 하니, Docker Desktop을 켜 둡니다.' if lab != 'extract' else ''
    return f'{no} 실습(1~{n}단계)을 마친 `{LABS[lab][0]}` 폴더가 필요합니다. 추가 단계의 자료는 그 폴더 맨 위 `{EXTRA_FOLDER}`에 처음부터 들어 있습니다.' + db


def extra_files(lab):
    """랩 맨 위 extra/에 두는 것 {랩 폴더 안 경로: 글} — 실전반 실습 ZIP에만 든다(build가 쓴다). extra/ 안의 자리는 data/ 안의 같은 자리다 —
    추가 단계에서 학생이 Codex에게 그 자리에 넣게 한다(EXTRA_RULE4). load는 앞 실습(4-4) 추가 단계까지 마친 판의 뽑은 줄을 함께 받는다
    (열교환기 매뉴얼까지 뽑은 줄 — 쿨러 · 정기 점검표 줄은 data/extracted/의 통합반 판과 글자까지 같아 앞 실습 판정이 그대로 쓰인다)."""
    files = {f'{EXTRA_FOLDER}/{path}': text for path, text in D.extra_files(lab).items()}
    if lab == 'load':
        files[f'{EXTRA_FOLDER}/extracted/sop_rows.csv'] = shipped('extract_sop_rows.csv', '실전반')
    return dict(sorted(files.items()))


def add_line():
    """run.py 맨 위 명령 설명(LOAD_DOC — UPDATE_DOC도 이어 받는다)에서 추가 단계에서만 치는 `python run.py add`의 줄(줄바꿈까지)."""
    found = [line for line in LOAD_DOC.splitlines(keepends=True) if line.startswith('python run.py add ')]
    if len(found) != 1:
        raise ValueError(f'LOAD_DOC에 `python run.py add` 줄이 {len(found)}개입니다(하나여야 실전반 몫으로 뺄 수 있다).')
    return found[0]


ADD_ENTRY = "    ('add', ('새 설비 더하기', add)),\n"      # load_actions.COMMANDS의 add 줄


def add_code():
    """load_actions.py에서 add의 코드 — NEW_UNIT · add() 블록(앞 빈 줄까지)과 COMMANDS의 그 줄. 못 찾으면 멈춘다."""
    code = (SHARED / 'load_actions.py').read_text(encoding='utf-8')
    start, body = code.find('\n\n\nNEW_UNIT = '), code.find('\n\n\ndef add(_):')
    end = code.find('\n\n\ndef ', body + 1) if 0 <= start < body else -1      # add 다음 함수 앞까지
    if end < 0 or code.count(ADD_ENTRY) != 1:
        raise ValueError('session4_shared/load_actions.py에서 add 블록(NEW_UNIT · def add)이나 COMMANDS의 add 줄을 찾지 못했습니다 — 실전반 몫으로 뺄 자리를 다시 정합니다.')
    return code[start:end], ADD_ENTRY


def share(lab):
    """실전반 몫(project_layout.Share) — extra/ 밖에서는 규칙 파일 끝 줄(EXTRA_RULE4)과 가이드 폴더 표의 extra 줄, VS Code 2 · 3은 추가 단계에서 8호기를
    더하는 add의 명령 설명 줄과 그 코드(load_actions.py — VS Code 2는 app/utils/actions.py, VS Code 3은 app/utils/load_actions.py로 든다). 통합반 판은 이것을 뺀 판이다."""
    pieces = {'AGENTS.md': (rules_piece(lab_rules(lab), EXTRA_RULE4),), BESIDE_GUIDE: (L.row(*EXTRA_LINE),)}
    if lab in ('load', 'update'):
        pieces['run.py'] = (add_line(),)
        pieces['app/utils/actions.py' if lab == 'load' else 'app/utils/load_actions.py'] = add_code()
    return Share(pieces=pieces)


def build(lab, folder):
    """실전반 판 학생 폴더 하나를 쓴다 — 추가 단계의 자료가 맨 위 extra/에 든다(그 단계의 가이드는 extra_guide로 따로 낸다). 통합반 판은 이 폴더에서 share(lab)를 뺀다."""
    D.check()
    folder = Path(folder)
    made = LABS[lab][1](folder)
    for path, text in extra_files(lab).items():
        F.write(folder / path, text)
    return made


def extra_guide(lab):
    """실전반에만 따로 내는 추가 단계 가이드 → (HTML, 그 단계). 단계 번호는 실습 가이드의 마지막 단계 다음부터 센다."""
    step, common = EXTRA_STEPS[lab]
    no, name = GUIDE[lab]
    more = step()
    return L.page(no, name + ' — 추가 단계', EXTRA_LEAD[lab], extra_ready(lab), more, start=len(common()) + 1), more
