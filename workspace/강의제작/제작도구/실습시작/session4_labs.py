"""통합반 · 실전반 4회차 VS Code 랩 셋 — 매뉴얼을 지식 그래프에 넣는 인제스천 기능 하나의 세 토막(build_session4_labs.py가 build(lab, folder) · addon(lab)을 부른다).

- ingest-extract(VS Code 1): 넣을 문서 고르기 · 지금 쓰는 판만 · 절마다 자르기 · 조각마다 LLM에게 SOP 뽑게 하기 — 3회차 SOP 표와 견주어 고친다.
- ingest-load(VS Code 2): 맞는 답 표 · 그래프의 설비 · 부품에 잇기 · 사람이 볼 것 고르기 · 판정 · 넣을 모양 · 뺄 것만 빼고 넣기 · 보전팀 질문 쿼리.
- ingest-update(VS Code 3): 바뀐 절에서 온 지식을 출처로 찾는 쿼리 · 새로 뽑힌 것만 판정 · 지난 기준은 남기고 지금 쓰는 답에서 빼기 · 같은 질문 다시.
- 뒤 편 ZIP은 앞 편의 결과(data/extracted/)와 앞 편 기능 강사 판(app/features/ — reference/session4_answers)을 받는다(작업 폴더 흐름 초안 0절).
- 학생이 Codex와 짓는 것은 app/features/의 기능(판단이 든 코드)이고, 미리 주는 것은 배관(session4_shared — 문서 읽기 · LLM 부르기 · 랩 DB · 결과 화면)이다(코딩랩 K-3).
- 실전반(코딩랩 K-10): 실습 ZIP은 두 반이 바이트까지 같은 한 벌이고, 실전반은 편마다 끝에 한 단계를 더하는 「실전반 덧붙임 ZIP」(addon)을 더 받는다 —
  1 보전팀이 새로 보낸 열교환기 매뉴얼에 그대로 돌리기, 2 그 매뉴얼을 모델에 잇고 나중에 들어온 8호기도 다시 넣지 않고 답하는지 보기, 3 문서 한 편 폐기.
  덧붙임 자료(새 매뉴얼 · 새 문서 관리 대장 · 8호기)는 공통 단계가 읽는 자리에 미리 두지 않는다 — 학생의 AI는 폴더 전체를 읽어 공통 단계로 새어 든다.
부탁 글은 사용자에게 보인 흐름 HTML(작업 폴더 흐름_4회차실습.md)의 글 그대로다.
"""
from pathlib import Path
import importlib.util

import data_session4 as D
import lab_frame as F
import session2_project_guides as G
import session2_requests as R
from project_layout import DB_RULE, model_rule, write_metadata

HERE = Path(__file__).resolve().parent
SHARED = HERE / 'session4_shared'
spec = importlib.util.spec_from_file_location('session4_answers', HERE / 'reference' / 'session4_answers.py')
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)


# 근거: 4회차 뽑기 랩 가이드 부탁 그대로 시험(2026-12-09) — Codex가 3회차 SOP 표를 csv.DictReader로 읽어 맨 윗줄 설명을 칸 이름으로 잡고
# KeyError: 'SOP'로 멈췄다(작업/2026-12-08_통합4-실습-새로짜기/판정/가이드부탁_v1_extract의 08단계). 미리 준 표 읽기(docs.table)는 그 줄을 건너뛴다.
TABLE_RULE = ('- 표(csv)는 맨 윗줄(「#」으로 시작)이 그 표에 무엇을 적는지 알리는 설명 줄이다. 표를 읽는 코드는 그 줄을 건너뛴다 — '
              '`app/utils/docs.py`의 `table()`이 그렇게 읽는다.')
# .env.example 맨 윗줄 — 공용 lab_frame.ENV_EXAMPLE의 윗줄은 「강의에서 받은 키를 붙여 넣」으라 해 모든 학생이 키를 받는 것처럼 읽힌다(코딩랩 함정).
# 2회차(session2_design_lab.ENV_HEAD)처럼 이 랩에서 윗줄만 키 세 갈래(가이드 「LLM 키 넣기」)와 어긋나지 않는 말로 바꾼다.
ENV_HEAD = (f'# 이 파일을 복사해 이름을 .env로 바꾸면 실습 코드가 접속 주소 · 키 · 모델 이름을 여기서 읽습니다. '
            f'키는 {F.ENV_KEY}= 뒤에 넣고, 남에게 보이거나 어디에 올리지 않습니다.')


def env_example():
    head, rest = F.ENV_EXAMPLE.split('\n', 1)
    if not head.startswith('#'):
        raise ValueError('lab_frame.ENV_EXAMPLE의 맨 윗줄이 안내 줄(#)이 아닙니다 — 이 랩의 안내 줄로 바꿀 자리를 찾지 못했습니다.')
    return ENV_HEAD + '\n' + rest


def provided(folder, run_name, actions, model_commands, db=False, doc=None):
    """미리 만든 코드 — run.py · app/utils(actions = {app/utils/ 안 이름: session4_shared/ 안 파일}) · app/ui · .env.example. 돌려주는 것: AGENTS.md에 더할 줄."""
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
    # 공용 model_rule은 아직 「수업 모델」이라 부른다(코딩랩 함정 — 공용 글을 바꿀지는 사용자에게 묻는다). 4회차 랩은 과정 장부의 이름 LLM으로 싣는다
    return model_rule(model_commands).replace('수업 모델', 'LLM') + '\n' + TABLE_RULE + ('\n' + DB_RULE if db else '')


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
                   '넣을 문서를 고르는 기능, 절마다 조각으로 자르는 기능, 조각마다 LLM에게 SOP를 뽑게 하는 기능을 Codex와 만들고, '
                   '답을 아는 쿨러 부분을 3회차 표와 견주어 기능을 고칩니다.')
EXTRACT_TEMPLATES = {
    'source_choice.csv': '# 넣을지 뺄지 정한 문서 하나마다 한 줄 — 문서_번호 · 넣음(넣음 · 뺌) · 까닭\n문서_번호,넣음,까닭\n',
    'sources.py': '"""넣을 문서를 고르는 기능 — python run.py sources가 choose_sources(data_folder, features_folder)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'chunks.py': '"""문서를 조각으로 나누는 기능 — python run.py chunks가 make_chunks(documents)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'extract.py': '"""조각마다 LLM에게 SOP를 뽑게 하는 기능 — python run.py extract가 extract(chunks, ask)를 부른다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
}

LOOK = R.ask('보전팀이 메모에 적은 질문들에 답할 수 있게 매뉴얼을 넣어 달래. 쿨러 고장 났을 때 조치랑 정기 점검, 그때 쓰는 부품에 대한 질문이야. '
             '폴더에 매뉴얼이 여러 편 있는데 내가 아직 내용을 잘 몰라. 문서마다 뭘 다루는지 한두 줄씩 알려 주고, '
             '이 질문들에 답하려면 어떤 문서를 넣는 게 좋을지 까닭이랑 같이 추천해 줘. 아직 파일은 고치지 마.',
             [('내가 아직 내용을 잘 몰라', '아직 모르는 것을 미리 콕 집어 묻지 않고, 하려는 일과 모른다는 것을 말해 AI가 읽고 짚게 합니다'),
              ('까닭이랑 같이 추천해 줘', '고르는 것은 사람이 합니다. 추천과 까닭을 받아야 따져 보고 고를 수 있습니다')])
CHOOSE = R.ask('방금 정한 대로 넣을 문서를 거르는 기능을 만들어 줘. '
               '쿨러 매뉴얼이랑 정기 점검표는 넣고, 예비품 구매 기준서는 구매 절차를 다룬 문서고 점검 보충 매뉴얼은 교대 전에 설비 상태를 조회하는 참고라서 이번 질문 밖이니까 빼. '
               '넣을지 뺄지는 문서 번호마다 까닭이랑 같이 넣을 문서를 고르는 표에 적어 두고, 기능은 그 표를 읽어서 넣을 문서만 골라내게 해 줘. 그래야 새 문서가 와도 그 표에 한 줄만 더하면 돼. '
               '그리고 쿨러 매뉴얼은 지난 판도 폴더에 있어. 지난 판 조치가 섞이면 보전팀이 틀린 조치를 받게 되니까, 문서 목록을 보고 지금 쓰는 판만 남기게 해 줘.',
               [('넣을 문서를 고르는 표에 적어 두고', '고르는 판단을 코드에 박지 않고 표에 둡니다. 자기 문서로 바꿔 쓸 때 그 표만 고칩니다'),
                ('문서 목록을 보고', '어느 판이 지금 쓰는 판인지는 문서 목록이 압니다. 새 판이 나와도 문서 목록만 고치면 됩니다')])
CHUNK = R.ask('두 문서를 조각으로 나누는 기능을 만들어 줘. SOP마다 자르면 절 머리에 적힌 조건이 SOP랑 떨어져 버리니까 절 단위로 나눠 줘. '
              '조각마다 어느 문서 몇 판의 몇 절인지도 붙여 줘. 나중에 지식마다 어디서 왔는지 되짚어 봐야 하거든.',
              [('절 단위로', '정기 점검표의 「씰 키트 가용 재고가 없으면 정기 정비를 시행하지 않는다」처럼 절 맨 앞에만 있는 조건이 그 절의 SOP와 한 조각에 들어갑니다'),
               ('어느 문서 몇 판의 몇 절인지', '나중에 지식마다 어디서 왔는지(출처) 되짚는 실마리가 됩니다')])
EXTRACT = R.ask('조각마다 LLM한테 3회차 SOP 표의 항목대로 SOP를 뽑아 오게 하는 기능을 만들어 줘. 한 조각에 SOP가 여럿이면 조각은 그대로 보내되 SOP마다 따로 물어봐 줘. '
                '한꺼번에 받으면 답이 길어져서 중간에 잘리거든. AI는 항목 뜻을 모르니까 표 맨 윗줄에 적힌 항목마다의 뜻을 지시에 넣고, 3회차 표의 첫 SOP를 본보기로 넣어 줘. '
                '그리고 항목마다 그 내용이 나온 원문 문장을 그대로 받아 오게 하고, 원문에 없는 건 지어내지 말고 비워 두라고 해 줘. '
                'LLM한테 답은 JSON으로 받되 키 이름은 영어로 받아 줘. 한글 키는 가끔 한 글자가 한자로 바뀌어 와서 못 읽거든.',
                [('조각은 그대로 보내되', '조각을 SOP마다 다시 자르면 앞 걸음에서 지킨 절 머리의 조건이 떨어집니다. 묻는 것만 SOP마다 나눕니다'),
                 ('SOP마다 따로', 'LLM의 답에는 길이 한도가 있어서, 정기 점검표의 SOP 넷을 한 번에 받으면 답이 끝까지 오지 않습니다'),
                 ('항목마다의 뜻을 지시에 넣고', '3회차에는 사람이 본보기를 보고 알았지만, LLM은 지시에 적힌 것만 압니다'),
                 ('원문 문장을 그대로', '근거 문장이 글자 그대로면 원문에 있는지 컴퓨터가 셀 수 있습니다'),
                 ('키 이름은 영어로', 'LLM은 한글 키의 한 글자를 가끔 한자로 바꿔 보냅니다(「항목」이 「項목」으로). 그러면 프로그램이 키를 찾지 못해 멈춥니다')])
WHERE = R.ask('방금 만든 뽑기 기능에서 LLM한테 물어보는 자리만 보고 싶어. 코드를 다 읽을 건 아니고. '
              '그 자리를 코드에서 찾아서 파일이랑 줄만 알려 줘. 설명은 말고.',
              [('코드에서 찾아서', '방금 만든 코드라도 고치는 사이 줄이 바뀝니다. 기억으로 답하지 말고 지금 코드를 보고 짚게 합니다'),
               ('파일이랑 줄만', '남이 짠 코드를 다 읽지 않고도 궁금한 곳은 AI에게 물어 찾아갑니다')])
CONTEXT = R.ask('쿨러 부분이 3회차 표랑 어긋나. 적용 대상이 비어 있고, 완료 확인 기준엔 다른 절을 따르라는 말만 있어. 조각 하나만 보내서 다른 절 내용을 모르는 것 같아. '
                '뽑기 전에 LLM한테 목차랑 조각을 먼저 보여 주고, 이 조치가 어떤 고장을 다루는지, 끝났는지 뭘로 보는지 같은 게 어느 절에 있을지 생각해서 같이 읽을 절을 고르게 해 줘. '
                '그다음 고른 절을 조각이랑 같이 보내서, 조각에 없는 항목은 그 절에서 찾아 채우게 해 줘. 그러면 근거 문장이 다른 절에서도 오니까, 근거 문장마다 어느 절에서 왔는지 적어 줘. 절 이름은 LLM한테 묻지 말고 근거 문장을 원문에서 찾아서 적고.',
                [('목차랑 조각을 먼저 보여 주고', '어느 고장의 조치인지는 원인 절에, 끝났는지 보는 기준은 회복 판정 절에 있습니다. 절 번호를 코드에 박지 않고 AI가 목차에서 고르게 하면 다른 매뉴얼에서도 됩니다'),
                 ('어떤 고장을 다루는지, 끝났는지 뭘로 보는지', '무엇을 찾는지 말하지 않으면 AI는 조각이 가리키는 절만 고르기 쉽습니다. 회복 판정 절만 고르면 적용 대상은 그대로 빕니다'),
                 ('조각에 없는 항목은 그 절에서 찾아 채우게', '같이 보내기만 하면 LLM은 그 절을 곁들여 읽을 글로만 여기고, 조각에 없는 적용 대상을 그대로 비워 둡니다'),
                 ('어느 절에서 왔는지', '근거가 다른 절에서 오면, 그 절이 바뀔 때 다시 뽑을 줄을 찾는 실마리가 됩니다'),
                 ('LLM한테 묻지 말고', '근거 문장이 원문의 어느 절에 있는지는 프로그램이 찾으면 틀리지 않습니다. LLM은 절 이름 대신 SOP 제목을 적는 식으로 가끔 틀립니다')])
TUNE = R.ask('다시 돌려 보니 아직 어긋난 데가 있어. 몇몇 SOP는 적용 대상이 비어 있고, 쿨러 핀 세척은 고장 대신 핀 오염이라는 원인을 적었어. '
             '같이 읽을 절을 고르게 하는 지시에, 이 조치가 어떤 고장을 다루는지가 적힌 절을 찾으라는 말이 들어갔는지 보고, 빠졌으면 넣어 줘. '
             '그리고 적용 대상 뜻에는 원인이 아니라 그 원인 때문에 생긴 고장을 적으라고 더해 줘.',
             [('들어갔는지 보고', '결과가 어긋나면 내가 말한 것을 Codex가 지시에 다 옮겼는지부터 봅니다. 말한 대로 짜였는지는 코드를 다 읽지 않아도 지시 글만 보면 압니다'),
              ('원인이 아니라 그 원인 때문에 생긴 고장', '3회차에 고장과 원인을 갈랐습니다. 핀 오염은 고장이 아니라 쿨러 냉각 성능 상실을 일으키는 원인입니다')])
PREVENT = R.ask('정기 점검은 고장 나기 전에 막는 일이라 완화도 근본도 아니야. LLM한테 보내는 지시에서 완화인지 근본인지 적는 항목에 예방도 고를 수 있게 해 주고, '
                '예방이면 적용 대상에는 그 점검이 막으려는 고장을 적게 해 줘. 정기 점검표에만 따로 걸지 말고 어느 문서에나 같은 지시로. 정기 점검표만 다시 돌려 볼게.',
                [('예방도 고를 수 있게', '3회차 이론의 예방 조치입니다. 고장 뒤의 조치(완화 · 근본)와 다릅니다'),
                 ('어느 문서에나 같은 지시로', '문서 번호로 갈라 지시를 붙이면 다음에 온 점검표에는 그 기준이 걸리지 않습니다. 기능이 처음 보는 문서에도 통하게 합니다'),
                 ('정기 점검표만 다시', '쿨러 부분은 이미 맞춰 두었으니 바뀐 기준이 걸리는 문서만 다시 돌립니다')])
HX_ADD = R.ask('보전팀이 열교환기 매뉴얼을 새로 보냈어. 오늘 만든 기능이 처음 보는 문서에도 통하는지 보려고 해. '
               '기능은 고치지 말고, 이 매뉴얼을 넣을 문서에 더해 줘. 뽑기는 내가 돌릴게.',
               [('기능은 고치지 말고', '처음 보는 문서에 고치지 않은 기능이 그대로 통해야 집에서 내 문서에도 씁니다'),
                ('넣을 문서에 더해 줘', '새 문서는 넣을 문서를 고르는 표에 한 줄만 더하면 됩니다. 앞에서 그렇게 만들어 두었습니다')])
HX_CHECK = R.ask('열교환기 매뉴얼을 뽑았어. 이 문서엔 3회차 표 같은 답이 없으니까, 뽑은 걸 원문이랑 견줘 봐 줘. '
                 '안 맞는 데가 있으면 결과를 고치지 말고, 어느 기능의 어떤 지시 때문인지부터 알려 줘.',
                 [('원문이랑 견줘 봐 줘', '맞는 답 표가 없는 문서는 뽑은 것을 원문과 대 보는 것이 확인입니다'),
                  ('결과를 고치지 말고', '결과를 손으로 고치면 다음 문서에서 같은 문제가 또 납니다. 기능의 기준을 고칩니다')])
EXTRACT_ASKS = (LOOK, CHOOSE, CHUNK, EXTRACT, WHERE, CONTEXT, TUNE, PREVENT)


def key_step(command):
    """LLM 키 넣기 — 듣는 수업에 따라 갈래가 나뉜다(코딩랩 「랩 가이드」 키 단계, 2회차 session2_design_lab의 「AI 키 넣기」와 같은 꼴).
    영상 말에는 반마다 다르다는 말을 넣지 않는다 — 이 갈래는 가이드만 말한다."""
    return G.section('LLM 키 넣기', [G.plan(
        '만든 기능이 LLM을 부르려면 이 폴더의 `.env`에 키가 있어야 한다. 키를 넣는 자리를 알고, 내 경우에 맞는 길로 실행할 준비를 한다.',
        ['`.env.example`은 접속 주소 · 키 · 모델 이름처럼 코드 밖에 두는 설정 값을 적는 `.env`의 틀이다. 접속 주소와 모델 이름은 적혀 있고 키 자리(`LLM_API_KEY=`)만 비어 있다',
         '키는 남에게 보이거나 어디에 올리지 않는다'],
        [('넣을 키는 듣는 수업에 따라 다르다', [
            '오프라인 수업 — 강의에서 받은 키를 넣는다. 접속 주소와 모델 이름은 그대로 둔다',
            '온라인 수업 — 개인 키가 있으면 그 키를 넣는다. 이때는 `OPENAI_BASE_URL=` 뒤를 그 키를 내준 서비스의 접속 주소로, `LLM_MODEL=` 뒤를 그 서비스의 모델 이름으로 함께 바꾼다. '
            '적혀 있는 주소와 모델 이름은 수업에서 쓰는 것이라 다른 키로는 닿지 않는다',
            f'온라인 수업에서 개인 키가 없으면 키를 넣지 않는다. 이 뒤의 `{command}`는 따로 받는 완성본 폴더에서 실행해 결과를 본다. '
            '완성본에는 강사가 받은 LLM의 답이 들어 있어 키 없이 같은 명령이 돈다']),
         '키를 넣을 때는 탐색기에서 `.env.example`을 복사해 같은 자리에 붙여 넣고, 이름을 `.env`로 바꾼다',
         '`.env`를 열어 `LLM_API_KEY=` 뒤에 키를 붙여 넣고(개인 키면 접속 주소와 모델 이름 줄도 바꾸고) **Ctrl+S**로 저장한다'], ai=False)],
        check=G.ok('키를 넣었으면 랩 폴더 맨 위에 `.env`가 있고, 그 안의 `LLM_API_KEY=` 뒤에 키가 있으면 됩니다. 완성본으로 보기로 했으면 이 단계는 넘어갑니다.'), ai=0)


def extract_steps():
    S = G.section
    last = S('정기 점검에 맞게 완화 · 근본 항목 넓히기', [G.plan(
        '정기 점검은 고장 나기 전에 막는 일이라 완화 · 근본에 맞지 않는다. 지시 글의 기준만 넓혀 정기 점검표를 다시 뽑는다.',
        ['쿨러 부분이 3회차 표와 같은 뜻으로 나온다', '정기 점검표의 SOP는 완화 · 근본 항목이 어색하게 채워져 있다'],
        ['LLM에게 보내는 지시에서 그 항목에 예방을 더한다', '적용 대상에는 그 점검이 막으려는 고장을 적게 한다', '정기 점검표만 다시 돌린다'])],
        asks=(PREVENT,), cmd='python run.py extract PM-02',
        check=G.ok('정기 점검 SOP의 완화 · 근본 항목이 예방이 되고, 적용 대상에 펌프 체적 효율 저하가 나오면 됩니다.'), ai=1)
    steps = [
        G.setup(EXTRACT_FOLDER, ('`data/`', '받은 자료. 매뉴얼 몇 편(`manuals/`) · 문서 목록(`document_list.csv`) · 보전팀 요청(`maintenance_request.md`) · 3회차 SOP 표(`session3_sop_table.csv`)가 있다. 읽기만 한다'),
                '문서 목록이', again=True),
        S('매뉴얼마다 무엇인지 먼저 묻기', [G.plan(
            '보전팀 질문에 답하려면 어떤 문서를 넣어야 할지, 문서를 아직 모르니 먼저 Codex에게 묻는다.',
            ['`maintenance_request.md` — 보전팀이 그래프로 답하게 해 달라는 질문들', '`document_list.csv` — 문서마다 판과 쓰는 중인지'],
            ['문서마다 무엇을 다루는지 한두 줄씩 받는다', '어떤 문서를 넣을지 추천과 까닭을 받아 따져 보고 고른다'])],
            asks=(LOOK,), check=G.ok('문서마다 한두 줄 설명과, 넣을 문서 추천 · 까닭을 받으면 됩니다.'), ai=1),
        S('고른 대로 거르고 지금 쓰는 판만 남기는 기능 만들기', [G.plan(
            '넣을 문서와 뺄 문서를 까닭과 함께 파일에 적고, 그 파일을 읽어 넣을 문서만 남기는 기능을 만든다. 같은 매뉴얼의 지난 판이 섞이지 않게 문서 목록을 보고 지금 쓰는 판만 남긴다.',
            ['쿨러 매뉴얼 · 정기 점검표를 넣고 예비품 구매 기준서 · 점검 보충 매뉴얼을 빼기로 정했다', '쿨러 매뉴얼은 지난 판도 폴더에 있다'],
            ['고른 것을 Codex에게 말해 파일과 기능을 만들게 한다', '거르는 기능이 문서 목록의 상태를 보게 한다'])],
            asks=(CHOOSE,), cmd='python run.py sources', check=G.ok('넣는 문서와 빼는 문서가 까닭과 함께 보이고, 쿨러 매뉴얼은 지금 쓰는 판 하나만 넣음으로 나오면 됩니다.'), ai=1),
        S('절마다 자르는 기능 만들기', [G.plan(
            '긴 매뉴얼을 통째로 주면 조건을 빠뜨리기 쉬워 조각으로 나눈다. 절 머리의 조건이 SOP와 떨어지지 않게 절 단위로 자른다.',
            ['정기 점검표에는 절 맨 앞에만 있는 조건이 있다'], ['절 단위로 나누고, 조각마다 어느 문서 몇 판의 몇 절인지 붙인다'])],
            asks=(CHUNK,), cmd='python run.py chunks', check=G.ok('두 문서가 절마다 조각으로 나뉘고, 조각마다 문서 · 판 · 절이 보이면 됩니다.'), ai=1),
        S('조각마다 SOP를 뽑게 하는 기능 만들기', [G.plan(
            '조각마다 LLM에게 3회차 SOP 표의 항목대로 SOP를 뽑아 오게 한다. 항목 뜻과 본보기는 지시에 글로 적는다.',
            ['`session3_sop_table.csv` — 3회차에 확인을 마친 쿨러 SOP 표. 맨 윗줄에 항목마다 뜻이 있다'],
            ['지시에 항목마다 뜻을 한 줄씩, 3회차 표의 첫 SOP를 본보기로 넣는다', '항목마다 근거 문장을 원문 그대로 받고, 원문에 없는 건 비우게 한다'])],
            asks=(EXTRACT,), check=G.ok('뽑는 기능과, 그 기능이 읽는 지시 글이 생기면 됩니다.'), ai=1),
        S('LLM을 부르는 자리 찾아가기', [G.plan(
            '코드는 다 읽지 않고, LLM을 부르는 자리 하나만 Codex에 물어 찾아간다.',
            ['뽑는 기능이 생겼다'], ['파일과 줄만 받아 링크를 눌러 그 줄로 간다'])],
            asks=(WHERE,), check=G.ok('링크를 눌러 LLM을 부르는 줄로 가면 됩니다. 나머지 코드는 넘어갑니다.'), ai=1),
        key_step('python run.py extract'),
        S('답을 아는 쿨러 부분으로 먼저 견주고 고치기', [G.plan(
            '다 돌리기 전에 답이 있는 쿨러 부분만 돌려 3회차 표와 견주고, 어긋난 까닭을 기능에서 고친다.',
            ['앞 단계에서 키를 넣었거나, 완성본 폴더에서 실행한다', '쿨러 매뉴얼의 SOP는 3회차 표에 답이 있다'],
            ['쿨러 매뉴얼만 먼저 돌려 결과 화면에서 3회차 표와 항목마다 나란히 본다', '어긋난 항목을 말하고, 목차에서 같이 읽을 절을 AI가 고르게 해 그 절을 함께 보내게 기능을 고친다',
             '다시 돌려 아직 어긋난 곳이 있으면, 내가 말한 것이 지시에 들어갔는지부터 보게 해 한 번 더 고친다', '쿨러가 3회차 표와 맞으면 두 문서를 다 돌린다'])],
            lead=G.commands([('python run.py extract HM-8', G.ok('쿨러 SOP가 3회차 표와 항목마다 나란히 보이면, 적용 대상과 완료 확인 기준이 3회차 표와 어디서 다른지 봅니다.'))]),
            asks=(CONTEXT, TUNE), cmd='python run.py extract HM-8',
            check=G.ok('쿨러 SOP의 적용 대상과 완료 확인 기준이 3회차 표와 같은 뜻으로 나오고, 근거 문장마다 어느 절에서 왔는지 보이면 됩니다.'),
            followup=[('python run.py extract', G.ok('두 문서의 SOP가 다 뽑히고, 근거 문장이 모두 원문에 있다고 나오면 됩니다.'))], ai=2),
    ]
    tail = G.paragraph('**내 말로** 왜 그 두 문서를 고르고 지금 쓰는 판만 남겼는지, 왜 절 단위로 잘랐는지, 쿨러 부분이 왜 처음에 어긋났고 무엇을 고쳐 맞췄는지 말해 봅니다.') + \
        G.paragraph('**저장** 만든 기능은 `app/features/`에, 뽑은 결과는 `output/sop_rows.csv`에 있습니다. 이 폴더는 USB나 개인 클라우드에도 따로 보관합니다.')
    return steps + [G.closing(last, tail)]


UNZIP = ('덧붙임 ZIP을 실습 ZIP을 풀었던 자리에 풀어, 안의 `{folder}` 폴더를 내 `{folder}` 폴더에 합친다. 같은 이름의 파일은 바꾼다. '
         '다른 자리에 풀었으면 그 안의 폴더와 파일을 내 `{folder}` 폴더의 같은 자리로 옮긴다')


def hx_step():
    """실전반 덧붙임(코딩랩 K-10) — 보전팀이 새로 보낸 열교환기 매뉴얼에 고치지 않은 기능을 그대로 돌려, 처음 보는 문서에도 통하는지 본다."""
    return G.closing(G.section('처음 보는 열교환기 매뉴얼에 돌려 보기', [G.plan(
        '만든 기능을 고치지 않고 보전팀이 새로 보낸 열교환기 매뉴얼에 돌려, 처음 보는 문서에도 통하는지 본다.',
        ['실습 가이드의 마지막 단계까지 마친 폴더다',
         f'실전반 덧붙임 ZIP 안에는 `{EXTRACT_FOLDER}` 폴더와 이 가이드가 있다. 그 폴더에는 보전팀이 새로 보낸 열교환기 매뉴얼'
         f'(`data/manuals/{D.HX_FILE}` — 물로 식히는 HPP-45B 모델의 매뉴얼)과, 그 줄이 더해진 문서 관리 대장(`data/document_list.csv`)이 들어 있다',
         '이 문서에는 3회차 표 같은 답이 없다'],
        [UNZIP.format(folder=EXTRACT_FOLDER), '기능은 고치지 않고 넣을 문서에만 더해 달라고 하자', '아래 명령으로 뽑은 뒤, 뽑은 것을 원문과 견줘 달라고 하자',
         '안 맞는 데가 있으면 결과가 아니라 기능의 지시를 고친다'])],
        asks=(HX_ADD, HX_CHECK), cmd='python run.py extract HX-45',
        check=G.ok('열교환기 매뉴얼의 SOP가 항목대로 나오고 근거 문장이 원문에 있으면 됩니다. 그다음 원문과 견줘 달라고 합니다.'), ai=2),
        G.paragraph('**내 말로** 처음 보는 문서에 기능을 고치지 않고 돌릴 수 있었던 까닭과, 어긋난 곳이 있었다면 결과가 아니라 무엇을 고쳤는지 말해 봅니다.'))


def build_extract(folder):
    D.write(folder / 'data', 'extract')
    templates(folder, EXTRACT_TEMPLATES)
    rules = provided(folder, 'run_extract.py', {'actions.py': 'extract_actions.py'}, 'python run.py extract')
    write_metadata(folder, EXTRACT_TITLE, EXTRACT_PURPOSE, extra_rules=rules, readme_file=False)
    lab_steps = extract_steps()
    F.write_guide(folder, G.render(EXTRACT_TITLE, EXTRACT_PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': EXTRACT_TITLE, 'kind': 'ingest-extract-v1'}, lab_steps


# 앞 편 강사 판으로 실제로 뽑은 결과 · 판정 표 — 강사 참조 시험(reference/session4_trials.py)이 쓴다. 녹화 뒤 강사 판으로 바꾼다.
# 통합반/은 실습 ZIP(두 반 같음)이 받는 것, 실전반/은 실전반 덧붙임 ZIP이 받는 것(앞 편 덧붙임까지 마친 판 — 열교환기 매뉴얼까지 뽑은 줄)이다.
SHIPPED = HERE / 'reference' / 'session4'
# 뒤 편 첫 단계에서 app/features/를 짚는 말 — 뒤 편은 앞 편 기능의 강사 판을 받아 시작한다(내 것과 달라도 이 판으로 시작한다)
GIVEN = ('Codex와 함께 채울 빈 파일들과, 앞 실습에서 만든 기능의 강사 판이 들어 있다. 내가 앞 실습에서 만든 것과 조금 달라도 이 판으로 시작한다')


def shipped(name, part='통합반'):
    path = SHIPPED / part / name
    if not path.is_file():
        raise SystemExit(f'{path}: 앞 편 강사 판의 결과가 없습니다 — 먼저 reference/session4_trials.py로 앞 편을 돌려 그 결과를 이 자리에 둡니다.')
    return path.read_text(encoding='utf-8')


# ═════════════════════════════════ ingest-load(VS Code 2) ═════════════════════════════════
LOAD_FOLDER = 'ingest-load-lab'
LOAD_TITLE = '지식 후보를 노드에 잇고 검토해 넣은 뒤 역량 질문으로 확인하기'
LOAD_PURPOSE = ('이론에서 배운 개체 연결 · 검토 · 적재 · 역량 질문으로, 앞 편에서 뽑은 SOP를 2회차에 만든 설비 · 부품 그래프(이 폴더의 랩 DB)에 넣습니다. '
                '맞는 답을 먼저 정해 두고, 그래프의 설비 · 부품에 잇는 기능, 사람이 볼 줄을 고르는 기능, 판정을 거쳐 넣는 기능을 Codex와 만든 뒤 보전팀 질문으로 확인합니다.')
LOAD_DOC = """명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다. 넣은 그래프는 Neo4j Browser에서 본다.

python run.py              앞 편에서 뽑은 SOP 줄(data/extracted/sop_rows.csv)의 수
python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 설비 · 부품 그래프(data/graph/session2_graph.cypher)를 넣는다. Neo4j Browser 주소를 보인다
python run.py link         잇는 기능 — SOP 줄과 그래프의 노드를 app/features/link.py의 link_rows(rows, graph)에 넘긴다.
                           rows: SOP 줄마다 dict 하나(줄 · 문서_번호 · 판 · 절 · 조각_번호 · SOP · 항목 · 순서 · 내용 · 근거_문장 · 근거_절 …) — 줄은 「SOP:항목:번호」로 줄마다 다르다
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
                           맞는 답 표(app/features/expected_answers.csv)의 그 번호 답 옆에 나란히 보인다
python run.py add          나중에 들어온 설비의 그래프 쿼리(data/graph/new_unit.cypher)를 돌아가는 랩 DB에 더한다 — 그 파일이 없으면 멈춘다
python run.py sources · chunks · extract [문서 번호 …]
                           앞 편의 기능(app/features/의 sources · chunks · extract)을 그대로 다시 돌린다. 다시 뽑으면 output/sop_rows.csv가 생기고(돌린 문서의 줄만 바뀐다),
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

EXPECT = R.ask('나중에 그래프에 보전팀 질문을 물어서 맞게 답하는지 확인하려고 해. '
               '그러려면 맞는 답을 미리 알아 둬야 하니까, 질문마다 맞는 답을 넣기로 한 두 매뉴얼 원문에서 찾아 근거 문장과 함께 맞는 답 표에 적어 줘. '
               '뽑은 결과에서 가져오면 잘못 뽑힌 것도 맞아 보이니까 꼭 원문에서. 몇 개는 내가 원문을 열어서 볼게.',
               [('꼭 원문에서', '뽑은 결과를 맞는 답으로 옮기면 틀리게 뽑힌 것도 맞아 보입니다')])
LINK = R.ask('뽑은 것에 나오는 설비랑 부품을 2회차 그래프의 설비 · 부품에 잇는 기능을 만들어 줘. 그래야 보전팀이 설비를 물었을 때 매뉴얼 조치까지 따라가. 이름이 꼭 같지는 않을 거야. '
             '품번이 있으면 품번으로 잇고, 없으면 이름을 견줘서 표기만 다른 건 같은 걸로 봐 줘. 2회차 그래프는 설비마다 오일 쿨러 같은 구성 요소가 따로 있으니까, 같은 이름이 설비마다 있으면 그 문서를 쓰는 설비에는 다 이어 줘. 어느 모델 설비에 쓰는 문서인지는 문서 목록에 적혀 있어. '
             '이름이 다른 것 여럿에 맞아서 어느 것인지 못 정하면 억지로 잇지 말고 못 정했다고 남겨 두고, 그래프에 없는 건 새로 세울 걸로 적어 줘.',
             [('품번이 있으면 품번으로', '품번은 부품 하나만 가리킵니다. 이름은 표기가 흔들립니다'),
              ('그 문서를 쓰는 설비에는 다 이어 줘', '2회차 그래프는 설비마다 구성 요소를 따로 세웠습니다. 같은 종류가 설비마다 있는 것은 고를 일이 아니지만, '
               '정기 점검표는 1~3호기에 쓰는 문서라 4호기 주 펌프에까지 이으면 4호기를 물을 때 맞지 않는 점검과 부품이 답으로 나옵니다'),
              ('억지로 잇지 말고', '틀리게 이으면 다른 부품의 조치가 답으로 나옵니다. 남긴 것은 사람이 봅니다'),
              ('새로 세울 걸로 적어', '넣는 것은 검토 뒤라, 잇기는 무엇을 새로 세울지만 적어 둡니다')])
PICK = R.ask('뽑은 걸 다 볼 수는 없으니까, 틀렸을 때 위험한 줄만 골라 주는 기능을 만들어 줘. '
             '근거 문장을 적었는데 원문에서 안 찾아지는 줄, 아까 못 이었거나 새로 세울 이름이 든 줄, 안전 조건이 비었거나 매뉴얼에 없다고 적힌 줄. '
             '그리고 「않는다」 같은 부정이나 숫자가 든 줄은 다 고르면 너무 많으니까, 근거 문장이 있는 줄만 견줘서 근거 문장에는 부정이 있는데 내용에는 없거나 그 반대인 줄, 근거 문장에 없는 숫자가 든 줄만 골라 줘. '
             '이것만 보면 나머지가 괜찮은지 모르니까 나머지에서도 몇 줄은 아무거나 골라 주고, 줄마다 왜 골랐는지 붙여 줘.',
             [('안전 조건이 비었거나 매뉴얼에 없다고 적힌', '뽑을 때 원문에 없는 항목은 「매뉴얼에 없음」으로 적혀 옵니다. 안전 조건이 그렇다면 사람이 원문을 따라가 봐야 합니다'),
              ('근거 문장이 있는 줄만 견줘서', '근거 문장이 없는 「매뉴얼에 없음」 줄은 견줄 것이 없습니다. 그런 줄까지 견주면 고를 줄이 너무 많아집니다'),
              ('근거 문장에는 부정이 있는데 내용에는 없거나', '부정이 빠지거나 숫자가 바뀐 줄은 근거 문장과 나란히 놓아야 보입니다. 들어 있기만 한 줄을 다 고르면 너무 많아 고르는 뜻이 없습니다'),
              ('나머지에서도 몇 줄은 아무거나', '위험한 줄만 보면 나머지가 괜찮은지는 모릅니다. 몇 줄을 아무거나 봐서 나머지를 믿을 근거로 삼습니다')])
REVIEW = R.ask('고른 줄은 결과 화면에서 근거 문장이랑 나란히 보고 있어. 내가 다 보고 판정을 한꺼번에 말할 테니까, 그러면 줄마다 채택, 수정, 제외, 보류 가운데 '
               '무엇인지와 그 까닭, 누가 언제 판정했는지를 판정 표에 적어 줘. 수정한 건 어떻게 고쳤는지랑 근거 문장도 같이 적고. 나중에 왜 그렇게 정했는지 되짚어 볼 수 있어야 하거든.',
               [('판정을 한꺼번에 말할 테니까', '고른 줄을 다 본 뒤 한 번에 말합니다. 한 줄씩 묻고 답하면 대화만 길어집니다'),
                ('누가 언제 판정했는지', '나중에 왜 그렇게 정했는지 되짚는 실마리입니다 — 다음 편의 출처가 됩니다')])
SHAPE = R.ask('뽑은 SOP를 그래프에 넣는 기능을 만들어 줘. 실제로 넣는 건 판정 표를 다 채운 다음에 할 거고, 지금은 어떤 모양으로 넣을지 정하려고 해. '
              'SOP 한 편은 조치 방법으로, 단계는 순서를 단 작업 단계로, 적용 대상은 고장으로 세워서 조치 방법과 이어 줘. '
              '고장과 조치 방법 사이는 증상을 우선 낮추는 조치인지, 원인을 없애는 조치인지, 미리 막는 조치인지가 완화 · 근본 항목에 적혀 있으니까 그걸로 관계 이름을 갈라 줘. '
              '근거 문장과 그 문장이 나온 절, 판정 기록도 붙여 주고. '
              '고쳐서 다시 넣을 때마다 같은 게 또 생기면 안 되니까, 이미 들어 있는 건 새로 만들지 않게 해 줘. '
              '고장은 이름으로, 조치 방법은 SOP 번호로, 작업 단계는 SOP 번호랑 몇 번째 단계인지로 같은지 보면 돼.',
              [('관계 이름을 갈라 줘', '3회차에서 고장과 조치를 완화 · 근본 · 예방으로 갈라 이었습니다. AI는 수업에서 배운 것을 모르니 「3회차 모양대로」 대신 그 뜻을 말로 풀어 부탁합니다'),
               ('그 문장이 나온 절', '매뉴얼이 고쳐지면 바뀐 절에서 온 지식을 이 절로 찾습니다'),
               ('이미 들어 있는 건 새로 만들지 않게', '고쳐서 다시 넣을 때마다 같은 노드가 또 생기면 질문의 답이 겹칩니다(MERGE)')])
INSERT = R.ask('아까 고른 줄 가운데 고칠 건 고쳤고 나머지는 원문이랑 맞았으니까, 고르지 않은 줄도 믿고 넣으려고 해. '
               '고르지 않은 줄은 판정 표에 채택으로 적되, 내가 본 줄이랑 구별되게 까닭에 검토 목록에 안 올랐다고 적어 줘. 그다음 제외하거나 보류한 것만 빼고 그래프에 넣어 줘.',
               [('고르지 않은 줄도 믿고', '아무거나 본 줄이 맞았으니 나머지를 믿고 넣습니다'),
                ('검토 목록에 안 올랐다고', '사람이 본 줄과 믿고 넣은 줄이 판정 표에서 갈립니다')])
ASK = R.ask('보전팀 질문을 쿼리로 바꿔서 그래프에 물어봐 줘. 그래프가 제대로 답하는지 보려는 거니까 맞는 답을 보고 SOP 번호를 콕 집지 말고, '
            '질문에 나온 말에서 넣을 때 이은 관계를 따라가서 찾아 줘. 예를 들어 경보가 뜨면 바로 할 조치는 고장에 완화로 이어진 조치야. '
            '그리고 답마다 그 답을 뽑은 근거 문장이랑 어느 문서 몇 절인지도 붙여 줘.',
            [('SOP 번호를 콕 집지 말고', '맞는 답을 보고 번호를 집으면 그래프가 아니라 우리가 답을 고른 셈이라, 그래프가 질문에 답하는지 확인이 안 됩니다'),
             ('넣을 때 이은 관계를 따라가서', '문서로만 찾으면 그 문서의 조치가 다 나와서, 무엇이 답인지 사람이 다시 골라야 합니다'),
             ('어느 문서 몇 절인지', '답을 믿으려면 근거를 원문에서 바로 찾아볼 수 있어야 합니다')])
MODEL = R.ask('보전팀이 보낸 열교환기 매뉴얼은 4호기 같은 HPP-45B 모델 설비에 쓰는 문서야. 문서 목록 적용 모델에 그렇게 적혀 있어. '
              '오늘 만든 잇기는 구성 요소를 설비마다 이었는데, 그러면 같은 모델 설비가 새로 들어올 때마다 다시 넣어야 해. '
              '넣는 기능이 문서 목록의 적용 모델을 읽어서 조치 방법을 그 모델에도 잇게 더해 줘. 그래야 같은 모델 설비가 새로 들어와도 모델을 따라 찾아가. '
              '그리고 설비마다 그 설비 모델에 쓰는 매뉴얼에서 냉각 성능이 떨어질 때 할 조치를 묻는 질문을 질문 쿼리에 더해 줘. 답마다 어느 설비인지랑 근거 문장, 어느 문서 몇 절인지도 붙여서. '
              '그 질문의 맞는 답은 묻기 전에 매뉴얼 원문에서 찾아 맞는 답 표에 먼저 적어 주고.',
              [('그 모델에도 잇게', '설비마다 이어 두면 나중에 들어온 같은 모델 설비에는 아무 조치도 이어지지 않습니다. 모델에 이어 두면 새 설비도 모델을 따라 찾아갑니다'),
               ('문서 목록의 적용 모델을 읽어서', '어느 문서를 어느 모델에 쓰는지는 문서 목록이 압니다. 문서 번호를 코드에 박지 않으면 모델에 쓰는 매뉴얼이 또 와도 목록 한 줄이면 됩니다'),
               ('설비마다', '같은 모델 두 대가 같은 근거로 답하는지 보려는 질문입니다'),
               ('맞는 답 표에 먼저', '질문을 더하면 맞는 답도 결과를 보기 전에 원문에서 먼저 정합니다 — 통합반에서 한 그대로입니다')])


def load_steps():
    S = G.section
    steps = [
        G.setup(LOAD_FOLDER, ('`data/`', '받은 자료. 매뉴얼(`manuals/`) · 문서 목록 · 보전팀 요청 · 앞 편에서 뽑은 SOP 줄(`extracted/sop_rows.csv`) · 2회차 그래프(`graph/`)가 있다. 읽기만 한다'),
                'SOP 줄 수가', again=True, seen='앞 VS Code 실습', given=GIVEN),
        S('랩 DB 켜기', [G.plan('2회차에 만든 설비 · 부품 그래프가 든 이 폴더의 랩 DB를 켠다.', ['Docker Desktop이 켜져 있다'], ['명령을 내 터미널에서 실행한다'], ai=False)],
          cmd='python run.py db', check=G.ok('결과 화면에 랩 DB에 든 2회차 그래프의 설비 · 구성 요소 · 부품 · 센서 개수가 보이면 됩니다.')),
        S('맞는 답부터 정해 두기', [G.plan('마지막에 견주려고 보전팀 질문마다 맞는 답을 원문 매뉴얼에서 찾아 먼저 적는다.',
                                        ['`expected_answers.csv`(맞는 답 표)는 비어 있다'], ['원문에서 찾게 하고, 근거 몇 개를 원문과 대 본다'])],
          asks=(EXPECT,), check=G.ok('질문마다 맞는 답과 근거 문장이 맞는 답 표에 있으면 됩니다.'), ai=1),
        S('그래프의 설비 · 부품에 잇기', [G.plan('매뉴얼의 설비 · 부품 이름을 그래프의 노드에 잇는다. 이름이 꼭 같지는 않다.',
                                           ['랩 DB에 2회차 그래프가 있다', '문서 목록에 문서마다 쓰는 설비 모델(적용 모델)이 있다'],
                                           ['품번 → 이름 → 못 정하면 남김 → 없으면 새로 세움', '설비마다 있는 구성 요소는 그 문서를 쓰는 모델의 설비에만'])],
          asks=(LINK,), cmd='python run.py link', check=G.ok('이은 이름마다 방법(품번 · 이름 · 새로 · 남김)이 보이고, 정기 점검표의 주 펌프는 1~3호기에만 이어지면 됩니다.'), ai=1),
        S('사람이 볼 줄만 고르기', [G.plan('뽑은 것을 다 보지 않고, 틀렸을 때 위험한 줄과 아무거나 몇 줄을 고른다.', ['잇기가 끝났다'], ['고를 기준을 말하고 줄마다 까닭을 붙이게 한다'])],
          asks=(PICK,), cmd='python run.py pick', check=G.ok('볼 줄 몇 개가 고른 까닭과 함께 보이면 됩니다.'), ai=1),
        S('검토하고 판정 적기', [G.plan('고른 줄을 원문과 대 보며 판정을 말하고, Codex가 판정 표에 적는다.', ['`review_log.csv`(판정 표)는 비어 있다'],
                                      ['고른 까닭을 보며 원문과 대 본다 — 부정(「않는다」)이 빠진 금지 문장, 못 정해 남긴 부품 이름, 비어 있는 안전 조건, 부품이 아닌 이름 같은 것',
                                       '빠지면 안 되는 안전 조건은 사람이 원문을 따라가 채운다', '판정은 내가 말하고, 판정 표에 적는 일만 Codex에게 맡긴다'])],
          asks=(REVIEW, verdict('verdicts_load.txt')), cmd='python run.py pick', check=G.ok('고른 줄마다 판정과 까닭이 판정 표에 남으면 됩니다.'), ai=2),
        S('그래프에 넣을 모양 정하기', [G.plan('뽑은 항목이 그래프의 무엇이 될지 3회차에 배운 모양대로 정한다.', ['2회차 그래프에는 고장이 없다'],
                                            ['조치 방법 · 작업 단계 · 고장과 근거 · 판정 기록', '같은 것을 무엇으로 알아볼지 정한다'])],
          asks=(SHAPE,), check=G.ok('넣는 기능이 생기면 됩니다.'), ai=1),
        S('뺄 것만 빼고 넣기', [G.plan('판정 표대로 제외 · 보류만 빼고 넣는다.', ['고른 줄의 판정이 끝났다'], ['고르지 않은 줄은 채택으로 적는다'])],
          asks=(INSERT,), cmd='python run.py load', check=G.ok('넣기 전과 뒤 개수에서 고장 · 조치 방법 · 작업 단계가 새로 생기고, 설비와 부품은 그래프에 없던 것만 늘었으면 됩니다.'), ai=1),
    ]
    last = S('보전팀 질문으로 확인하기', [G.plan('질문을 쿼리로 바꿔 묻고 맞는 답과 나란히 본다.', ['맞는 답 표가 있다'], ['틀린 답은 넣기 · 뽑기 · 잇기 가운데 어디 탓인지 찾아 그 기능만 고친다'])],
             asks=(ASK,), cmd='python run.py ask', check=G.ok('질문마다 그래프의 답이 맞는 답 옆에 근거와 함께 보이면 됩니다.'), ai=1)
    tail = G.paragraph('**내 말로** 왜 맞는 답을 원문에서 먼저 정했는지, 이름이 다른 부품을 무엇으로 같은 것으로 봤는지, 왜 다 보지 않고 고른 줄만 봤는지, 넣을 때 무엇으로 같은 것을 알아봤는지 말해 봅니다.') + \
        G.paragraph('**저장** 만든 기능과 판정 표는 `app/features/`에 있습니다. 이 폴더는 USB나 개인 클라우드에도 따로 보관합니다.')
    return steps + [G.closing(last, tail)]


def model_step():
    """실전반 덧붙임(코딩랩 「실전반 덧붙임」) — 새 열교환기 매뉴얼의 줄을 통합반과 같은 고르기 · 판정을 거쳐 넣고, 조치를 문서의 적용 모델에도 이어
    넣은 뒤에 들어온 같은 모델 설비(8호기)도 다시 넣지 않고 같은 근거로 답하는지 본다. 처음 보는 문서일수록 검토를 건너뛰지 않는다."""
    return G.closing(G.section('새 모델 매뉴얼을 검토해 넣고 모델에 잇기', [G.plan(
        '열교환기 매뉴얼은 HPP-45B 모델 설비에 쓰는 문서다. 새로 온 줄은 통합반에서 한 대로 골라 판정한 뒤 넣고, 조치를 그 모델에도 이어 넣은 뒤에 들어온 같은 모델 설비(8호기)도 다시 넣지 않고 같은 근거로 답하게 한다.',
        ['실습 가이드의 마지막 단계까지 마친 폴더다 — 랩 DB에 쿨러 매뉴얼과 정기 점검표가 들어 있다',
         f'실전반 덧붙임 ZIP 안에는 `{LOAD_FOLDER}` 폴더와 이 가이드가 있다. 그 폴더에는 보전팀이 새로 보낸 열교환기 매뉴얼(`data/manuals/{D.HX_FILE}`)과 그 줄이 더해진 문서 목록(적용 모델 HPP-45B), '
         '뽑기 실습의 실전반 덧붙임에서 그 매뉴얼까지 뽑은 SOP 줄(`data/extracted/sop_rows.csv`), 그리고 곧 들어올 8호기(HYD-08)의 그래프 쿼리(`data/graph/new_unit.cypher`)가 들어 있다',
         '그래프에서 HPP-45B 모델을 쓰는 설비는 지금 4호기(HYD-04) 하나다'],
        [UNZIP.format(folder=LOAD_FOLDER), '새 줄을 잇고 볼 줄을 고른 뒤, 고른 새 줄의 판정을 말하고 고르지 않은 새 줄은 검토 목록에 안 올랐다고 채택으로 적게 하자',
         '열교환기 매뉴얼의 조치를 모델에도 잇게 하고, 설비마다 묻는 질문을 더해 달라고 하자', '넣은 뒤 8호기를 더하고 질문을 다시 묻자'])],
        lead=G.commands([('python run.py link', G.ok('열교환기 매뉴얼의 이름들이 4호기의 노드에 이어지면 됩니다.')),
                         ('python run.py pick', G.ok('새로 온 열교환기 줄 가운데 볼 줄이 고른 까닭과 함께 보이면 됩니다.'))]),
        asks=(verdict('verdicts_hx.txt', '실전반'), MODEL), cmd='python run.py load',
        followup=[('python run.py add', G.ok('8호기의 설비 · 구성 요소 · 센서만 늘고 설비 모델 · 부품은 그대로면 됩니다.')),
                  ('python run.py ask', G.ok('설비마다 묻는 질문에서 4호기와 8호기가 같은 조치를 같은 근거 문장으로 내면 됩니다. 8호기는 넣은 뒤에 들어왔는데도 답이 나옵니다.'))],
        check=G.ok('조치 방법과 모델 사이의 관계가 새로 생기고, 열교환기 줄이 판정대로 들어가면 됩니다.'), ai=2),
        G.paragraph('**내 말로** 새 문서의 줄도 고르고 판정한 까닭, 설비마다 잇지 않고 모델에 이은 까닭, 8호기가 넣은 뒤에 들어왔는데도 답이 나온 까닭을 말해 봅니다.'))


def build_load(folder):
    D.write(folder / 'data', 'load')
    F.write(folder / 'data/extracted/sop_rows.csv', shipped('extract_sop_rows.csv'))
    templates(folder, A.extract_files())
    templates(folder, LOAD_TEMPLATES)
    rules = provided(folder, 'run_graph.py', {'actions.py': 'load_actions.py', 'extract_actions.py': 'extract_actions.py'},
                     'python run.py extract', db=True, doc=LOAD_DOC)
    write_metadata(folder, LOAD_TITLE, LOAD_PURPOSE, extra_rules=rules, readme_file=False)
    lab_steps = load_steps()
    F.write_guide(folder, G.render(LOAD_TITLE, LOAD_PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': LOAD_TITLE, 'kind': 'ingest-load-v1'}, lab_steps


# ═════════════════════════════════ ingest-update(VS Code 3) ═════════════════════════════════
UPDATE_FOLDER = 'ingest-update-lab'
UPDATE_TITLE = '고친 매뉴얼의 바뀐 절만 출처로 찾아 다시 넣기'
UPDATE_PURPOSE = ('이론에서 배운 출처 · 판본으로, 보전팀이 고쳐 낸 쿨러 매뉴얼의 새 판을 넣습니다. 다 지우고 다시 넣지 않고, 바뀐 절에서 온 지식만 출처로 찾아 다시 뽑고 '
                  '새로 뽑힌 것만 판정하며, 지난 기준은 지우지 않고 지금 쓰는 답에서만 뺍니다.')
UPDATE_DOC = LOAD_DOC.replace('python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 설비 · 부품 그래프(data/graph/session2_graph.cypher)를 넣는다.',
                              'python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 설비 · 부품 그래프(data/graph/session2_graph.cypher)와 앞 편에서 넣은 지식\n'
                              '                           (data/extracted/sop_rows.csv를 app/features/의 link · load 기능과 판정 표로)을 다시 넣는다.') + """python run.py diff         그래프에 넣어 둔 판과 문서 목록의 지금 쓰는 판이 다른 문서를 절마다 견준다 — 바뀐 절 → output/changes.json
python run.py changed      바뀐 곳 찾기 — app/features/changed.cypher의 첫 쿼리를 문서마다 랩 DB에 보낸다.
                           넘기는 값: $doc(문서 번호) · $old_rev(넣어 둔 판) · $new_rev(지금 쓰는 판) · $sections(바뀐 절 이름 목록)
                           돌려줄 열: 찾은 지식마다 SOP(SOP 번호) · 근거_문장(그래프에 적어 둔 근거 문장 그대로) — 이 둘로 다시 뽑을 SOP와 바꿀 줄을 안다
                           → output/changed.json
python run.py reextract    찾은 SOP가 든 조각만 새 판에서 앞 편 기능(app/features/의 chunks · extract)으로 다시 뽑는다 — 조각은 모두 넘기고,
                           찾은 SOP가 든 조각만 뽑게 '뽑음': True, 나머지는 '뽑음': False(목차 · 같이 읽을 절로만 쓴다)를 붙인다.
                           바뀐 곳 찾기가 찾은 줄만 새로 뽑은 줄로 바꾸고, 나머지 줄은 지난 판 줄을 그대로 두고 어느 판에서 왔는지만 새 판으로 고쳐 적는다
                           → output/sop_rows.csv. 그대로 둔 줄인데 근거 문장이 새 판에 없으면 판정에 넘긴다. 그 뒤 pick은 바꾼 줄과 판정에 넘긴 줄만 넘긴다
"""
UPDATE_TEMPLATES = {'changed.cypher': '// 바뀐 절에서 온 지식을 찾는 쿼리 하나 — 넘기는 값과 돌려줄 열은 run.py 맨 위 설명 · 쿼리 끝은 ;\n'}

# 따라가기 쿼리 — 고친 판 랩은 앞 편 지식을 미리 준 넣기 기능(강사 판 모양)으로 다시 넣으므로 이 모양이 늘 같다(update_actions.rebuild)
TRACE_QUERY = ("MATCH (p:Procedure {id: 'SOP-COOL-11'})-[:HAS_STEP|HAS_CRITERION]->(k)\n"
               "RETURN coalesce(k.slot, '수행_단계') AS 항목, k.text AS 내용, k.evidence AS 근거_문장, k.section AS 절,\n"
               "       k.doc + ' ' + k.rev + '판' AS 문서와_판, k.verdict AS 판정, k.reason AS 까닭, k.reviewer AS 판정한_사람, k.reviewedAt AS 판정한_때\n"
               "ORDER BY 항목")
TRACE_NOTE = '그래프에서 검토한 조치 하나를 열고 근거 문장 → 절 → 문서와 판 → 누가 언제 판정했는지까지 따라간다(Neo4j Browser).'
FIND = R.ask('바뀐 데서 온 것만 다시 뽑으려고 해. 새 판에서는 회복 판정 절 하나만 바뀌었어. SOP가 든 절은 그대로여도, 끝났는지 보는 기준처럼 다른 절에서 끌어온 지식이 있잖아. '
             '그래프에 넣어 둔 지난 판 지식은 근거 문장마다 어느 절에서 왔는지 적어 뒀으니까, 그 가운데 바뀐 절에서 온 지식을 작업 단계든 다른 항목이든 상관없이 다 찾는 쿼리를 만들어 줘.',
             [('그래프에 넣어 둔 지난 판 지식', '새 판은 아직 그래프에 없습니다. 찾을 곳은 지금 그래프에 든 지난 판 지식입니다'),
              ('어느 절에서 왔는지 적어 뒀으니까', '앞 편에서 근거마다 적어 둔 절이 출처입니다. SOP가 든 절이 그대로여도 걸려 나옵니다'),
              ('작업 단계든 다른 항목이든 상관없이', '끝났는지 보는 기준은 예일 뿐입니다. 한 항목만 찾게 짜면 다른 항목이 그 절에서 왔을 때 놓칩니다')])
KEEP = R.ask('새로 뽑힌 걸 그래프에 넣으면 같은 SOP 번호라서 지난 판의 글을 덮어쓸 거야. '
             '지난 판으로 일한 기록을 나중에 되짚어 볼 때 그때 무슨 기준이었는지 알아야 하니까, 글이 바뀌는 지식은 지난 글을 지우지 말고 남겨 두되 지금 쓰는 답에는 안 나오게 해 줘. '
             '글이 그대로인 지식은 새 판에서도 맞으니까 노드를 새로 만들지 말고 어느 판에서 왔는지만 새 판으로 고쳐 줘. 그렇게 해 놓고 새로 뽑힌 걸 그래프에 넣어 줘.',
             [('지우지 말고 남겨 두되', '지난 판 기준으로 내린 판단이 무엇을 따랐는지 사라지지 않게 합니다'),
              ('글이 바뀌는 지식은', '이번에 바뀐 것은 끝났는지 보는 기준이지만, 다음 개정에서는 다른 항목이 바뀔 수 있습니다'),
              ('노드를 새로 만들지 말고', '바뀌지 않은 지식까지 판마다 한 벌씩 새로 만들면 그래프가 판마다 불어나고, 무엇이 바뀌었는지가 오히려 묻힙니다')])
AGAIN = R.ask('매뉴얼이 바뀌었으니까, 맞는 답 표에서 "팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나"의 맞는 답을 먼저 새 판 원문으로 고쳐 줘. 고친 답은 내가 새 판 원문을 열어 볼게. '
              '그다음 같은 질문을 다시 물어서, 답이 새 판의 근거 문장으로 나오는지, 지난 기준이 섞여 나오지는 않는지 맞는 답 옆에 놓고 보여 줘.',
              [('맞는 답을 먼저', '맞는 답도 매뉴얼을 따라 바뀝니다. 결과를 보기 전에 먼저 고칩니다')])
RETIRE = R.ask('문서 관리 대장이 새로 왔는데 정기 점검표가 폐기됐어. 이 문서에서 뽑은 조치랑 작업 단계는 지금 쓰는 답에서 빠져야 해. '
               '지우지는 말고 폐기된 문서에서 왔다고 표시해 둬. 나중에 그때 무엇을 따랐는지 되짚어 봐야 하거든. '
               '넣는 기능이 문서 관리 대장을 보고 폐기된 문서에서 온 것을 표시하게 하고, 질문 쿼리도 표시된 건 빼고 답하게 고쳐 줘. '
               '설비랑 부품, 고장은 문서와 상관없이 있는 거니까 남겨 두고.',
               [('지우지는 말고', '폐기 전에 그 점검표를 따라 한 일이 무엇을 따랐는지 되짚을 수 있어야 합니다. 앞에서 지난 기준을 남긴 것과 같은 까닭입니다'),
                ('문서 관리 대장을 보고', '어느 문서가 폐기됐는지는 대장이 압니다. 문서 번호를 코드에 박지 않으면 다음에 다른 문서가 폐기돼도 대장만 바뀌면 됩니다'),
                ('문서와 상관없이 있는 거니까', '문서가 폐기돼도 설비 · 부품은 그대로 있고, 고장에는 다른 문서의 조치가 이어져 있을 수 있습니다. 그 문서가 넣은 지식만 뺍니다')])


def update_steps():
    S = G.section
    trace = S('넣어 둔 지식이 어디서 왔는지 따라가기', [G.plan(TRACE_NOTE, ['랩 DB에 앞 편에서 넣은 지식이 있다'],
                                                    ['랩 DB를 켜고, 터미널에 나온 Neo4j Browser 주소를 연다', '아래 쿼리로 쿨러 팬 최대 운전 조치의 지식을 하나씩 따라간다'], ai=False)],
              cmd='python run.py db', check=G.ok('랩 DB가 켜지고 Neo4j Browser 주소가 나오면, 그 주소를 열고 Connect를 누릅니다(사용자 이름 neo4j, 비밀번호는 비워 둡니다).'))
    trace = dict(trace, body=trace['body'] + F.block('cypher', TRACE_QUERY)
                 + '<p class="check">' + F.inline(G.ok('지식마다 근거 문장 · 절 · 문서와 판 · 판정과 그 까닭 · 판정한 사람과 때가 한 줄에 보이면 됩니다.')) + '</p>')
    steps = [
        G.setup(UPDATE_FOLDER, ('`data/`', '받은 자료. 고친 쿨러 매뉴얼의 새 판까지 든 매뉴얼(`manuals/`) · 고친 문서 목록 · 앞 편에서 넣은 것이 있다. 읽기만 한다'),
                'SOP 줄 수가', again=True, seen='앞 VS Code 실습', given=GIVEN),
        trace,
        key_step('python run.py reextract'),
        S('바뀐 절에서 온 것 찾아 다시 뽑기', [G.plan('두 판을 절마다 견주고, 바뀐 절에서 기준을 끌어온 지식을 출처로 찾아 그 조각만 다시 뽑는다.',
                                                ['랩 DB의 지식마다 어느 문서 몇 판의 몇 절에서 왔는지 적혀 있다'],
                                                ['두 판을 절마다 견주어 바뀐 절을 본다', '바뀐 절에서 온 지식을 찾는 쿼리를 만들게 한다', '그 쿼리로 찾고, 걸린 SOP가 든 조각만 다시 뽑는다'])],
          lead=G.commands([('python run.py diff', G.ok('바뀐 절과 바뀐 문장이 지난 판 · 새 판으로 나란히 보이면 됩니다.'))]),
          asks=(FIND,), cmd='python run.py changed', check=G.ok('SOP가 든 절은 그대로인데도 회복 판정 절에서 기준을 받아 온 SOP들이 걸려 나오면 됩니다.'),
          followup=[('python run.py reextract', G.ok('찾은 줄만 새로 뽑혀 지난 판과 나란히 보이면 됩니다. 키가 없으면 완성본 폴더에서 실행합니다.'))], ai=1),
        S('새로 뽑힌 것만 판정하고 지난 기준은 남기기', [G.plan('새로 뽑힌 줄은 앞 편의 고르기 · 판정 그대로 보고, 지난 기준은 지우지 않고 지금 쓰는 답에서만 뺀다.',
                                                     ['다시 뽑기가 바뀐 절에서 온 줄만 새 줄로 바꿨다'],
                                                     ['새로 뽑힌 줄을 볼 줄로 넘겨 근거 문장과 견주고, 판정을 말해 판정 표에 이어 적게 한다', '지난 기준을 어떻게 둘지 정해 넣는다'])],
          lead=G.commands([('python run.py pick', G.ok('새로 뽑힌 줄만 볼 줄로 나오면 됩니다. 결과 화면에서 근거 문장과 견주어 판정을 Codex에게 말합니다.'))]),
          asks=(verdict('verdicts_update.txt'), KEEP), cmd='python run.py load', check=G.ok('바뀐 SOP만 새로 들어가고, 지난 완료 확인 기준은 남은 채 지금 쓰는 답에서 빠지면 됩니다.'), ai=2),
    ]
    last = S('같은 질문 다시 묻기', [G.plan('바뀐 기준이 답에 드러나는 질문을 다시 묻는다. 맞는 답부터 새 판 원문으로 고친다.', ['새 판이 들어갔다'], ['맞는 답을 고친 뒤 다시 묻는다'])],
             asks=(AGAIN,), cmd='python run.py ask', check=G.ok('답에 냉각 효율 조건이 더해지고 근거도 새 판으로 바뀌면 됩니다.'), ai=1)
    tail = G.paragraph('**내 말로** 왜 다 지우고 다시 넣지 않았는지, 바뀐 절에서 온 지식을 무엇으로 찾았는지, 지난 기준을 왜 남겼는지 말해 봅니다.') + \
        G.paragraph('**저장** 만든 기능과 판정 표는 `app/features/`에 있습니다. 이 폴더는 USB나 개인 클라우드에도 따로 보관합니다.')
    return steps + [G.closing(last, tail)]


def retire_step():
    """실전반 덧붙임(코딩랩 K-10) — 새 문서 관리 대장에서 정기 점검표가 폐기로 바뀌었다. 그 문서에서 온 지식만 지우지 않고 지금 쓰는 답에서 뺀다."""
    return G.closing(G.section('문서 한 편이 폐기될 때', [G.plan(
        '새로 온 문서 관리 대장에서 정기 점검표가 폐기로 바뀌었다. 출처로 그 문서에서 온 조치 · 작업 단계만 찾아 지우지 않고 지금 쓰는 답에서 뺀다.',
        ['실습 가이드의 마지막 단계까지 마친 폴더다 — 랩 DB에 고친 쿨러 매뉴얼과 정기 점검표가 들어 있다',
         f'실전반 덧붙임 ZIP 안에는 `{UPDATE_FOLDER}` 폴더와 이 가이드가 있다. 그 폴더에는 정기 점검표(PM-02)의 상태가 폐기로 바뀐 새 문서 관리 대장(`data/document_list.csv`)이 들어 있다'],
        [UNZIP.format(folder=UPDATE_FOLDER), '넣는 기능이 대장을 보고 폐기된 문서에서 온 것을 표시하게 하고, 질문 쿼리도 표시된 건 빼게 하자',
         '아래 명령으로 다시 넣고 질문을 다시 묻자', '설비 · 부품 · 고장은 남는지 본다'])],
        asks=(RETIRE,), cmd='python run.py load',
        followup=[('python run.py ask', G.ok('정기 점검 질문의 답은 사라지고 쿨러 질문의 답은 그대로 남으면 됩니다.'))],
        check=G.ok('노드와 관계는 지워지지 않고 그대로 있으면 됩니다.'), ai=1),
        G.paragraph('**내 말로** 폐기된 문서에서 온 것을 무엇으로 찾았는지, 지우지 않고 표시만 한 까닭과 설비 · 부품 · 고장은 왜 그대로 두었는지 말해 봅니다.'))


def build_update(folder):
    D.write(folder / 'data', 'update')
    F.write(folder / 'data/extracted/sop_rows.csv', shipped('extract_sop_rows.csv'))
    templates(folder, A.extract_files())
    templates(folder, A.load_files())
    templates(folder, {'review_log.csv': shipped('review_log.csv')})
    templates(folder, UPDATE_TEMPLATES)
    rules = provided(folder, 'run_graph.py', {'actions.py': 'update_actions.py', 'load_actions.py': 'load_actions.py', 'extract_actions.py': 'extract_actions.py'},
                     'python run.py extract · reextract', db=True, doc=UPDATE_DOC)
    write_metadata(folder, UPDATE_TITLE, UPDATE_PURPOSE, extra_rules=rules, readme_file=False)
    lab_steps = update_steps()
    F.write_guide(folder, G.render(UPDATE_TITLE, UPDATE_PURPOSE, lab_steps), ai_turns=sum(s['ai'] for s in lab_steps))
    return {'title': UPDATE_TITLE, 'kind': 'ingest-update-v1'}, lab_steps


LABS = {'extract': (EXTRACT_FOLDER, build_extract), 'load': (LOAD_FOLDER, build_load), 'update': (UPDATE_FOLDER, build_update)}
ADDON_STEPS = {'extract': (hx_step, extract_steps), 'load': (model_step, load_steps), 'update': (retire_step, update_steps)}
ADDON_LEAD = {
    'extract': '보전팀이 새로 보낸 열교환기 매뉴얼과, 그 줄이 더해진 문서 관리 대장이 들어 있습니다.',
    'load': '보전팀이 새로 보낸 열교환기 매뉴얼과 그 줄이 더해진 문서 관리 대장, 뽑기 실습의 실전반 덧붙임에서 그 매뉴얼까지 뽑은 SOP 줄, 그리고 곧 들어올 8호기의 그래프 쿼리가 들어 있습니다.',
    'update': '정기 점검표가 폐기로 바뀐 새 문서 관리 대장이 들어 있습니다.',
}


def build(lab, folder):
    """학생 폴더 하나를 쓴다 — 두 반이 같은 한 벌(실전반 몫은 addon이 따로 묶는다)."""
    D.check()
    return LABS[lab][1](Path(folder))


def addon(lab):
    """실전반 덧붙임 ZIP에 담는 것 → ({ZIP 안 경로: 바이트}, 덧붙임 가이드 HTML, 덧붙임 단계). 경로는 랩 폴더 이름부터 시작한다 — 실습 ZIP을 풀었던 자리에 풀면
    랩 폴더에 합쳐진다. 자료는 공통 단계가 읽는 자리에 미리 두지 않고 이 ZIP으로만 들어온다(코딩랩 K-10)."""
    folder, _ = LABS[lab]
    files = {f'{folder}/data/{path}': text for path, text in D.addon_files(lab).items()}
    if lab == 'load':      # 뽑기 실습의 실전반 덧붙임까지 마친 판 — 열교환기 매뉴얼까지 뽑은 줄(쿨러 · 정기 점검표 줄은 통합반 판과 같다)
        files[f'{folder}/data/extracted/sop_rows.csv'] = shipped('extract_sop_rows.csv', '실전반')
    step, common = ADDON_STEPS[lab]
    title = {'extract': EXTRACT_TITLE, 'load': LOAD_TITLE, 'update': UPDATE_TITLE}[lab]
    lead = f'실습 가이드의 마지막 단계까지 마친 `{folder}` 폴더에서 이어 합니다. 실전반은 실습 ZIP과 함께 이 가이드가 든 실전반 덧붙임 ZIP을 받습니다 — ' + ADDON_LEAD[lab]
    extra = [step()]
    page = F.step_page(f'{title} — 실전반 덧붙임', F.inline(lead), [(s['name'], s['body']) for s in extra], start=len(common()) + 1)
    return {path: text.encode('utf-8') for path, text in sorted(files.items())}, page, extra
