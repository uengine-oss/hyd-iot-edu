"""통합반 · 실전반 4회차 VS Code 랩 셋 — 매뉴얼을 지식 그래프에 넣는 인제스천 기능 하나의 세 토막(build_session4_labs.py가 build(lab, folder) · extra_guide(lab)를 부른다).

- ingest-extract(VS Code 1): 넣을 문서 고르기 · 지금 쓰는 판만 · 절마다 자르기 · 청크마다 LLM에게 SOP 뽑게 하기 — 3회차 SOP 표와 견주어 고친다.
- ingest-load(VS Code 2): 답안지 · 개체 연결(그래프의 구성 요소 · 부품에 잇기) · 사람이 볼 것 고르기 · 판정 · 넣을 모양 · 뺄 것만 빼고 넣기 · 보전팀 질문 쿼리.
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
부탁 글은 reference/session4/부탁.json 한 곳에 있고(대본 · 녹화 단계표와 글자까지 같다 — 코딩랩 「부탁 글」), 강사가 영상에서 내린 판정을 말하는 글도 거기 든다.
가이드는 학생 가이드 새 틀(lab_guide · 가이드틀 — 사용자 확정 2026-12-14, 3회차에서 옮김 2026-12-15)로 그린다. 번호와 이름은 영상 · 노션의 것(4-4 · 4-5 · 4-7)이고,
단계 이름과 차례 · 정답 보기의 부탁 글은 옛 틀 판 그대로다(녹화 도구 가이드읽기가 같은 번호 · 같은 글을 읽는다). 명령 창의 결과는 SHOWN — 강사 참조 시험 guide가 대조한다.
"""
from pathlib import Path
import csv
import importlib.util
import io
import json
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
# 랩 DB에 닿지 못하는 AI가 그래프의 이름을 짐작으로 써서 0줄을 찾던 것 — 시험 t6d · t6f · t6i(질문) · v7a(바뀐 지식 찾기), 2026-12-17.
# 「그래프를 바꾸는 명령」으로 쓴다 — 명령 이름을 늘어놓으면 실전반 추가 단계에만 있는 add가 통합반 규칙 파일에 남았다(랩 검토 2026-12-17).
SHAPE_RULE = ('- 그래프를 묻거나 찾는 쿼리를 쓰기 전에 `output/graph_shape.txt`를 읽고 거기 적힌 이름으로 쓴다 — 지금 랩 DB에 든 노드의 레이블과 속성, 관계가 무엇과 무엇을 잇는지를 '
              '`python run.py db` · `load`처럼 그래프를 바꾸는 명령이 돌 때마다 새로 적어 둔 파일이다.')
TABLE_RULE = ('- 표(csv)는 맨 윗줄(「#」으로 시작)이 그 표에 무엇을 적는지 알리는 설명 줄이다. 표를 읽는 코드는 그 줄을 건너뛴다 — '
              '`app/utils/docs.py`의 `table()`이 그렇게 읽는다.')
# 뒤 문장은 판정 표(207줄)를 채우는 VS Code 2 · 3에만 싣는다. 근거(2026-12-17 시험, 작업/2026-12-16_통합4-정독윤문 화면찍기/새시험): 공통 줄 「파일 편집 도구로 쓰고
# 파이프로 넘겨 쓰지 않는다」만 있으면 Codex가 긴 표를 손으로 옮겨 적어, 판정 표가 「2,000 h」의 쉼표에서 깨졌고(네 번 중 두 번) 나머지 207줄은 「일괄 기록할 수 없다」며
# 적지 않았다(두 번 중 한 번). 이 문장을 더한 사본에서는 두 번 다 제대로 적었다. VS Code 1의 표는 다섯 줄짜리 넣을 문서 표 하나라 이 줄의 시험 근거가 없다(랩 검토 2026-12-17).
TABLE_WRITE = (' 표에 줄을 더하거나 고칠 때는 값을 손으로 옮겨 적지 말고, `table()`로 읽어 `write_table()`로 쓰는 '
               '작은 파이썬 파일을 `output/`에 만들어 돌린다 — 쉼표가 든 값의 따옴표도 알아서 붙고 맨 윗줄도 그대로 남는다.')
# 규칙 파일 끝 줄 — 추가 단계의 자료(extra/). 첫 문장은 모든 회차가 같은 project_layout.EXTRA_RULE(사용자 「규칙파일에 못으로 단단히 고정해두면도잖아 이거까지 하지말라」 ·
# 「사용자가 하겠다고 안하면 언급 x」, 2026-12-15). 4회차 추가 단계는 새로 온 자료를 data/의 같은 자리에 넣어 쓴다(문서 목록 · 뽑은 줄은 새 판으로 바뀌고 매뉴얼 · 8호기
# 그래프는 더해진다 — 미리 준 코드와 학생 기능이 data/를 읽는다). 그 다루는 법을 이 랩의 줄로 더한다(project_layout 머리 — 받은 파일을 새 판으로 바꾸는 랩). 근거는
# 2회차 session2_design_lab.EXTRA_RULE과 같다: 이 문장이 없던 판의 리허설에서 학생이 「extra의 새 판으로 바꿔 줘」라고 하자 Codex가 공통 줄(「data/는 고치지 않는다」)을
# 들어 멈췄고, 파일 내용을 옮겨 적다 줄을 빠뜨렸다(2026-12-15 extra 짜임 시험 r4-graph-1 · -2). 「파일을 복사한다」로 고친 뒤에는 Copy-Item으로 정확히 같았다.
EXTRA_RULE4 = (EXTRA_RULE + ' 추가 단계에서 사용자가 `extra/`의 자료를 지금 쓰는 자리에 넣자고 하면, `extra/` 안의 파일을 `data/`의 같은 자리로 복사한다'
               '(같은 이름 파일은 통째로 바뀐다) — 내용을 옮겨 적지 않고 파일을 복사한다. 받은 자료가 새로 온 것이라 받은 원자료를 고치는 일이 아니다.')
# 랩마다 규칙 파일의 공통 랩별 줄을 짓는 값 — (LLM을 부르는 명령, 랩 DB를 쓰나). 실전반 판은 그 뒤에 EXTRA_RULE4를 붙인다(share가 그 줄을 실전반 몫으로 뺀다).
RULE_ARGS = {'extract': ('python run.py extract', False), 'load': ('python run.py extract', True), 'update': ('python run.py extract · reextract', True)}


def lab_rules(lab):
    """두 반 공통 랩별 줄. 공용 model_rule은 아직 「수업 모델」이라 부른다(코딩랩 함정 — 공용 글을 바꿀지는 사용자에게 묻는다). 4회차 랩은 과정 장부의 이름 LLM으로 싣는다."""
    commands, db = RULE_ARGS[lab]
    return model_rule(commands).replace('수업 모델', 'LLM') + '\n' + TABLE_RULE + (TABLE_WRITE + '\n' + DB_RULE + '\n' + SHAPE_RULE if db else '')


# .env.example 맨 윗줄 — 공용 lab_frame.ENV_EXAMPLE의 윗줄은 「강의에서 받은 키를 붙여 넣」으라 해 모든 학생이 키를 받는 것처럼 읽힌다(코딩랩 함정).
# 2회차(session2_design_lab.ENV_HEAD)처럼 이 랩에서 윗줄만 키 세 갈래(가이드 「LLM 키 넣기」)와 어긋나지 않는 말로 바꾼다.
ENV_HEAD = (f'# 이 파일을 복사해 이름을 .env로 바꾸면 실습 코드가 접속 주소 · 키 · 모델 이름을 여기서 읽습니다. '
            f'키는 {F.ENV_KEY}= 뒤에 넣고, 남에게 보이거나 어디에 올리지 않습니다.')


def env_example():
    head, rest = F.ENV_EXAMPLE.split('\n', 1)
    if not head.startswith('#'):
        raise ValueError('lab_frame.ENV_EXAMPLE의 맨 윗줄이 안내 줄(#)이 아닙니다 — 이 랩의 안내 줄로 바꿀 자리를 찾지 못했습니다.')
    return ENV_HEAD + '\n' + rest


# 학생 폴더의 llm_client.py — 공용 lab_llm.py(2 · 3회차도 쓴다)를 이 랩의 글로 바꿔 끼운다. 공용 머리말은 옛 랩의 쓰는 법(python llm_client.py · 결과/응답_기록/ ·
# 상한 100 · 답 4,000토큰)과 시험 사정을 적고 있어, 학생 AI가 그대로 읽어 이 폴더에 없는 명령 · 자리를 알려 줄 수 있었다(랩 검토 2026-12-17). 이 폴더에서 바뀌는 값은
# run.py가 configure로 정하니 머리말은 그쪽을 가리키게 쓴다. 멈춘 까닭은 run.py가 결과 블록으로 한 번 찍으니 Stop이 따로 찍지 않게 하고(두 번 찍혔다),
# 학생이 모르는 「모델 서버」 · 받은 시각(ISO) 꼬리는 줄인다. 공용 파일의 글이 바뀌어 맞는 자리가 없으면 멈춘다(바꿔 끼운 줄 모르고 지나가지 않게).
LLM_DOC = '''"""LLM(OpenAI 호환 /chat/completions)에 요청을 보내는 도구 — run.py가 configure로 이 폴더에 맞춘 뒤 쓴다. 접속 값(접속 주소 · 키 · 모델 이름)은 이 폴더의 .env에서 읽는다.

- 쓰는 법(명령 · 응답 기록 자리 · 이 폴더의 안내용 상한 · 답의 길이 상한)은 run.py 맨 위 설명과 run.py의 configure(…)에 있다.
  키 없이 채팅으로 받은 답 남기기와 받은 답 기록 수 보기도 run.py로 한다: python run.py --paste <요청 해시> --model <모델 이름> · python run.py --count
- 코드에서: ask(요청, form=형식) — 요청은 글 하나 또는 [{"role": "system"|"user", "content": "..."}] 목록. 돌려주는 dict의 response_text가 받은 답 글이다.
  형식(JSON 스키마)을 주면 요청에 함께 넘겨(구조화 출력) LLM이 그 칸 이름과 꼴대로만 답한다 — 다듬기와 온 답 보기는 app/utils/answer_form.py.
  서비스가 이 기능을 받지 않거나 형식을 버리고 답하면 조용히 넘어가지 않고 알리고 멈춘다.
- 보낸 요청과 받은 답은 응답 기록 파일 하나에 남는다(키 · 헤더는 남기지 않는다). 같은 모델 · 같은 요청이면 다시 보내지 않고 이 폴더의 그 기록을 쓴다.
- 답이 비었거나 서버가 걸러 낸 답은 쓸 수 없는 기록으로 남기고 알린다 — 같은 요청을 다시 실행하면 한 번 더 보낸다(같은 요청은 두 번까지).
- 키가 없으면 보내지 않고, 무엇을 했는지 알린 뒤 멈춘다.
"""
'''
LLM_SWAPS = (
    ('    한 번 돌릴 때 요청이 여럿 나가, 100이면 강사 길만으로 그 2/3를 쓴다(4회차 추출 랩 시험 68개).\n', '    한 번 돌릴 때 요청이 여럿 나가 100이면 모자랄 수 있다.\n'),
    ('(4회차처럼 그것을 청크로 배운 랩)', '(그것을 청크로 배운 랩)'),
    ('        print(message)\n', ''),
    ('    print(f\'{note}: {reply["file"]} ({data.get("method")}, 받은 시각 {data.get("received_at")})\')\n', '    print(f\'{note}: {reply["file"]}\')\n'),
    ("'내 키는 받았지만 모델 서버 쪽 설정이 맞지 않습니다.", "'내 키는 받았지만 LLM 쪽 설정이 맞지 않습니다."),
    ("f'모델 서버에 닿지 못했습니다(", "f'LLM에 닿지 못했습니다("),
    ("/에 모델 서버로 보낸 기록이 {count}개라", "/에 LLM에 보낸 기록이 {count}개라"),
    ("/: 모델 서버로 보낸 기록 {len(sent)}개", "/: LLM에 보낸 기록 {len(sent)}개"),
)

# 받을 형식(JSON 스키마)을 요청에 함께 넘기기 — 이론의 구조화 출력을 랩이 실제로 쓴다(2026-12-19). 앞 판은 지시 글로만 JSON을 부탁해 한글 칸 이름이 가끔 한 글자씩
# 한자로 바뀌어 왔고, 그것을 피하려고 키를 영어로 받게 했다 — 형식을 함께 넘기면 생기지 않는 고장이라 그 말을 뺐다(작업 2026-12-16_통합4-정독윤문
# 검토/실제장면_포털실습1.md 1-2). 공용 lab_llm.py는 다른 회차도 쓰니 이 회차 사본에만 넣는다. 형식을 다듬고 온 답을 보는 일은 session4_shared/answer_form.py다.
FORM_SWAPS = (
    ('HERE = Path(__file__).resolve().parent\n', 'from app.utils import answer_form\n\nHERE = Path(__file__).resolve().parent\n'),
    ("def body_of(messages, model):\n    return {'model': model, 'messages': messages, 'max_completion_tokens': MAX_TOKENS}\n",
     "def body_of(messages, model, form=None):\n"
     "    body = {'model': model, 'messages': messages, 'max_completion_tokens': MAX_TOKENS}\n"
     "    if form is not None:      # 받을 형식도 함께 넘긴다 — LLM이 이 칸 이름과 꼴대로만 답한다(구조화 출력)\n"
     "        body['response_format'] = {'type': 'json_schema', 'json_schema': {'name': 'answer', 'strict': True, 'schema': form}}\n"
     "    return body\n"),
    ('def _reason(error):\n', 'FORM_WORDS = (\'response_format\', \'json_schema\', \'structured\', \'output_format\', \'output_config\')      # 받을 형식 탓에 거절한 글에 나오는 말\n\n\ndef _reason(error, form=False):\n'),
    ("        detail = json.loads(error.read().decode('utf-8')).get('error') or {}\n    except ValueError:\n",
     "        detail = json.loads(error.read().decode('utf-8'))\n"
     "        detail = (detail[0] if isinstance(detail, list) else detail).get('error') or {}      # 오류를 목록에 담아 보내는 서비스도 있다\n"
     "        detail = detail if isinstance(detail, dict) else {'message': detail}\n"
     "    except (ValueError, AttributeError, IndexError):\n"),
    ("    if error.code == 404:\n",
     "    if form and any(word in message.lower() for word in FORM_WORDS):\n"
     "        return (f'지금 쓰는 LLM이 받을 형식(JSON 스키마)을 함께 넘긴 요청을 받지 않았습니다 — {message[:200]}. 개인 키를 쓰고 있으면, 구조화 출력(structured outputs)을 '\n"
     "                '지원하는 모델 이름으로 .env의 LLM_MODEL을 바꿉니다. 지원하는 모델인데도 이 글이 나오면 넘긴 형식에 그 서비스가 받지 않는 조건이 있는지 이 글을 Codex에 붙여 물어봅니다')\n"
     "    if error.code == 404:\n"),
    ("        return f'서버가 요청의 모양을 받지 않았습니다 — {message[:200]}'\n",
     "        return f'서버가 요청의 모양을 받지 않았습니다 — {message[:200]}' + ('. 받을 형식을 함께 넘긴 요청이라, 지금 쓰는 LLM이 구조화 출력(structured outputs)을 지원하지 않는 것일 수도 있습니다' if form else '')\n"),
    ("{_reason(error)}.')\n", "{_reason(error, \'response_format\' in body)}.')\n"),
    ("def write_request(digest, messages):\n", "def write_request(digest, messages, form=None):\n"),
    ("    path.write_text(''.join(f'## {m[\"role\"]}\\n\\n{m[\"content\"]}\\n\\n' for m in messages), encoding='utf-8', newline='\\n')\n",
     "    asked = f'## 받을 형식(JSON 스키마) — 이 칸 이름과 꼴의 JSON으로만 답한다\\n\\n{json.dumps(form, ensure_ascii=False, indent=1)}\\n' if form else ''\n"
     "    path.write_text(''.join(f'## {m[\"role\"]}\\n\\n{m[\"content\"]}\\n\\n' for m in messages) + asked, encoding='utf-8', newline='\\n')\n"),
    ("def ask(request, again=False):\n", "def ask(request, again=False, form=None):\n"),
    ("    messages = as_messages(request)\n    conf = settings()\n",
     "    messages = as_messages(request)\n"
     "    try:\n"
     "        form = None if form is None else answer_form.prepared(form)\n"
     "    except answer_form.Wrong as wrong:\n"
     "        raise Stop(str(wrong))\n"
     "    conf = settings()\n"),
    ("    body = body_of(messages, conf['LLM_MODEL'])\n", "    body = body_of(messages, conf['LLM_MODEL'], form)\n"),
    ("        path = write_request(digest, messages)\n", "        path = write_request(digest, messages, form)\n"),
    ("    ok = bool(text.strip()) and finish not in EMPTY_REASONS and not refusal\n",
     "    off = answer_form.differs(text, form) if form is not None and text.strip() and finish != 'length' and not refusal else ''      # 길이 상한에서 잘린 답은 잘렸다고 따로 알린다\n"
     "    ok = bool(text.strip()) and finish not in EMPTY_REASONS and not refusal and not off\n"),
    ("        data['note'] = f'서버가 거절함: {refusal}' if refusal else f'끝난 까닭 {finish}' + (', 답 글이 비어 있음' if not text.strip() else '')\n",
     "        data['note'] = f'서버가 거절함: {refusal}' if refusal else f'받을 형식과 다름: {off}' if off else f'끝난 까닭 {finish}' + (', 답 글이 비어 있음' if not text.strip() else '')\n"
     "        data['off_form'] = off\n"),
    ('경고: 받은 답에 쓸 내용이 없습니다({data["note"]}).', '경고: 받은 답을 쓸 수 없습니다({data["note"]}).'),
)


# 학생 폴더의 app/ui/theme.py — 공용 lab_theme.py의 머리말은 다른 회차의 모듈 이름과 영상 사정을 적고 있어, 이 폴더에서 쓰는 자리로 바꿔 끼운다(랩 검토 2026-12-17)
THEME_SWAPS = (
    ('"""언제: 학생 랩의 결과 화면(output/result.html — session2_feature · session3_shared · 4회차 app/ui · 5회차 agent_page가 그린다)의 글꼴과 모양을 정할 때. '
     '랩들이 이 한 벌을 써서 회차가 달라도 화면 모양이 같다.\n', '"""결과 화면(output/result.html)의 글꼴과 모양 — app/ui/render.py가 이 값을 쓴다.\n'),
    ('    from lab_theme import HEAD, CSS, TONE', '    from app.ui.theme import HEAD, CSS, TONE'),
    ('- 영상으로 봐도 읽히게 칸 머리', '- 멀리서 봐도 읽히게 칸 머리'),
)


def theme_source():
    text = (HERE / 'lab_theme.py').read_text(encoding='utf-8')
    for old, new in THEME_SWAPS:
        if text.count(old) != 1:
            raise ValueError(f'lab_theme.py에 바꿔 끼울 글이 {text.count(old)}번 있습니다(한 번이어야 함): {old[:60]}')
        text = text.replace(old, new)
    return text


def llm_client_source():
    """학생 폴더의 app/utils/llm_client.py 글 — lab_llm.py의 머리말을 LLM_DOC로, LLM_SWAPS의 줄을 이 랩의 글로 바꾼 것."""
    text = (HERE / 'lab_llm.py').read_text(encoding='utf-8')
    if not text.startswith('"""LLM(OpenAI 호환') or text.count('\n"""\n') < 1:
        raise ValueError('lab_llm.py의 머리말 꼴이 바뀌었습니다 — session4_labs.LLM_DOC를 바꿔 끼울 자리를 다시 정합니다.')
    text = LLM_DOC + text.split('\n"""\n', 1)[1]
    for old, new in LLM_SWAPS + FORM_SWAPS:
        if text.count(old) != 1:
            raise ValueError(f'lab_llm.py에 바꿔 끼울 글이 {text.count(old)}번 있습니다(한 번이어야 함): {old[:60]}')
        text = text.replace(old, new)
    return text


# 키가 없을 때 멈추는 글이 가리키는 곳 — VS Code 2는 키 단계가 없고(LLM을 부르는 명령은 앞 편 기능을 다시 돌릴 때뿐), 그 길은 4-4 가이드의 키 단계가 적는다
KEY_STEP_LINE = "KEY_STEP = '가이드의 「LLM 키 넣기」 단계'"
KEY_STEP_OF = {'extract': None, 'load': "KEY_STEP = '4-4 실습 가이드의 「LLM 키 넣기」 단계'", 'update': None}


def common_source(lab):
    text = (SHARED / 'common.py').read_text(encoding='utf-8')
    if text.count(KEY_STEP_LINE) != 1:
        raise ValueError(f'{SHARED / "common.py"}: 「{KEY_STEP_LINE}」 줄이 하나가 아닙니다 — 키가 없을 때의 안내가 가리킬 단계를 바꿔 끼우지 못합니다.')
    return text.replace(KEY_STEP_LINE, KEY_STEP_OF[lab]) if KEY_STEP_OF[lab] else text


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
    F.write(folder / 'app/utils/docs.py', (SHARED / 'docs.py').read_text(encoding='utf-8'))
    F.write(folder / 'app/utils/common.py', common_source(lab))
    for name, source in actions.items():
        F.write(folder / 'app/utils' / name, (SHARED / source).read_text(encoding='utf-8'))
    F.write(folder / 'app/utils/llm_client.py', llm_client_source())
    F.write(folder / 'app/utils/answer_form.py', (SHARED / 'answer_form.py').read_text(encoding='utf-8'))
    if db:
        import session2_graph_project as GP
        F.write(folder / 'app/utils/db.py', GP.db_source())
        F.write(folder / 'app/utils/graph.py', (SHARED / 'graph.py').read_text(encoding='utf-8'))
    F.write(folder / 'app/ui/render.py', (SHARED / 'render.py').read_text(encoding='utf-8'))
    F.write(folder / 'app/ui/theme.py', theme_source())
    F.write(folder / '.env.example', env_example())
    return join_rules(lab_rules(lab), EXTRA_RULE4)


ASKS = json.loads((HERE / 'reference' / 'session4' / '부탁.json').read_text(encoding='utf-8'))


def said(name):
    """강사가 영상에서 보내는 부탁 글 하나 — 없는 이름이면 멈춘다."""
    if name not in ASKS:
        raise SystemExit(f'reference/session4/부탁.json에 「{name}」 부탁 글이 없습니다.')
    return R.ask(ASKS[name])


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
    'sources.py': '"""넣을 문서를 고르는 기능 — 이 파일에 choose_sources(data_folder, features_folder)를 만들면 python run.py sources 명령이 불러 쓴다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'chunks.py': '"""문서를 청크로 나누는 기능 — 이 파일에 make_chunks(documents)를 만들면 python run.py chunks 명령이 불러 쓴다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'extract.py': '"""청크마다 LLM에게 SOP를 뽑게 하는 기능 — 이 파일에 extract(chunks, ask)를 만들면 python run.py extract 명령이 불러 쓴다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
}

LOOK, CHOOSE, CHUNK, EXTRACT, WHERE, CONTEXT, TUNE, PREVENT = map(said, ('LOOK', 'CHOOSE', 'CHUNK', 'EXTRACT', 'WHERE', 'CONTEXT', 'TUNE', 'PREVENT'))
# 추가 단계의 부탁(HX_ADD · HX_PLACE · RETIRE)은 새로 온 자료가 extra 폴더에 와 있다고 알리고 지금 쓰는 자리에 넣게 한다. 어디에 넣는지(data/의 같은 자리)는 규칙 파일 끝 줄(EXTRA_RULE4)이 맡고,
# 부탁 글에는 경로를 적지 않는다(코딩랩 「부탁 글」).
HX_ADD, HX_CHECK = said('HX_ADD'), said('HX_CHECK')


# ───────────── 가이드 — 학생 가이드 새 틀(lab_guide · 가이드틀, 사용자 확정 2026-12-14 · 3-5 견본 OK 2026-12-15)로 그린다 ─────────────
# 영상 번호와 이름 — 클래스룸 · 노션과 같다(제작도구/notion-design/학생글.json, 가이드 「도구 실습 가이드가 학생에게 해 주는 일」).
# 결과 화면 제목(session4_shared/*_actions.py의 TITLE)도 이 이름과 같다 — 녹화 도구가 F5 뒤 그 제목의 앞머리를 보니, 바꾸면 단계표 · 대본 조작 칸의 F5 제목도 함께 바꾼다.
# 절 나누기(load_actions.sections · section_of)는 VS Code 2 · 3에만 준다 — VS Code 1에서는 문서를 어떻게 청크로 나눌지가 학생이 정할 일이라,
# 절 나누기를 미리 주면 학생 기능이 그 함수 한 줄을 부르는 것으로 끝난다.
EXTRACT_NO, EXTRACT_NAME = '4-4', '매뉴얼에서 지식 뽑기'
LOAD_NO, LOAD_NAME = '4-5', '검토해서 그래프에 넣기'
UPDATE_NO, UPDATE_NAME = '4-7', '바뀐 곳만 다시 넣기'
TRUST = '맨 위에 「제한 모드(Restricted Mode)」라고 나오면 **관리(Manage) → 신뢰(Trust)**를 누르세요. 그래야 Codex를 쓸 수 있습니다.'
OPEN = 'VS Code로 폴더를 열고, [터미널(Terminal)] → [새 터미널(New Terminal)]에서 이 명령을 실행하세요.'
ALLOW = '승인 창이 뜨면 `app/features` 안의 파일일 때만 **Allow once**를 누르세요.'
STORE = '이 폴더를 USB나 개인 클라우드에 보관합니다.'
RULES = ('`AGENTS.md`', 'AI가 지킬 공통 규칙. 「다 해 줘」처럼 정할 것을 넘기면 되묻게 하는 줄은 단계마다 직접 정해 보게 하는 연습용이라, 내 프로젝트에는 없습니다')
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
        '04': ('■ 청크 …개 — HM-8 2판 …개 · PM-02 1판 …개\n'
                '  청크 글은 맨 아래에 접어 두었어요\n'
                '- HM-8 2판\n'
                '  청크 번호 | 절 …\n'
                '…\n'
                '  … | HM-8.1 쿨러 팬 벨트 점검 …\n'
                '…\n'
                '  … | HM-8.5 즉시 완화 조치 …\n'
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
        # 지시를 다 고친 뒤 두 문서를 다시 돌린 결과 — 쿨러 매뉴얼의 SOP(3회차 표와 나란히)와 정기 점검표의 SOP가 한 번에 나온다(강사 참조 시험 2026-12-17: SOP 14개 · 줄 242개). 개수는 뽑을 때마다 달라 비운다
        '09b': ('■ SOP …개 · 줄 …개를 뽑았어요 — …\n'
                 '  LLM에 새로 보낸 것 …번 · 받아 둔 답을 쓴 것 …번\n'
                 '  뽑은 줄은 output/sop_rows.csv에 적었어요\n'
                 '  3회차 표에 있는 SOP 5개는 3회차 표와 항목마다 나란히 놓고, 서로 다른 말을 칠했어요\n'
                 '- SOP-COOL-11 — 3회차 표와 나란히\n'
                 '…\n'
                 '- SOP-PM-11\n'
                 '…'),
    },
    'load': {
        '01': ('■ SOP 줄 242개\n'
                '  앞에서 뽑은 것: data/extracted/sop_rows.csv\n'
                '\n'
                '결과 화면: output/result.html'),
        '02': ('랩 DB 준비 완료\n'
                '…\n'
                '■ 랩 DB가 켜져 있어요 — Neo4j Browser에서 그래프를 봅니다\n'
                '  비어 있던 랩 DB에 2회차 지식 그래프(설비 · 부품)를 넣었어요(쿼리 206개)\n'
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
        '03': ('■ 이을 이름 57개 — 방법별로 이름 51개 · 남김 3개 · 새로 3개\n'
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
        '04': ('■ SOP 줄 242개 가운데 볼 줄 58개\n'
                '  고른 줄은 output/review_list.csv에 적었어요\n'
                '  줄 … | 고른 까닭\n'
                '  SOP-PM-11:안전_조건:1 … | 안전 조건\n'
                '  SOP-PM-11:준비사항:1 … | 못 이었거나 새로 세운 이름\n'
                '  SOP-PM-11:금지_사항:1 … | 금지 사항 …\n'
                '…'),
        '05': ('■ SOP 줄 242개 가운데 볼 줄 58개 · 그 가운데 판정한 줄 58개\n'
                '  고른 줄은 output/review_list.csv에 적었어요\n'
                '  판정은 app/features/review_log.csv에서 읽어요\n'
                '  줄 … | 판정 | 고친 내용\n'
                '  SOP-PM-11:준비사항:1 … | 수정 | 펌프 축 씰 키트\n'
                '  SOP-PM-14:준비사항:1 … | 제외 | —\n'
                '…'),
        '08': ('■ 쿼리 …개를 보냈어요 — 새로 생긴 노드 …개 · 새로 생긴 관계 …개\n'
                '  보낸 쿼리는 output/load.cypher에 적었어요\n'
                '- 노드 — 넣기 전과 뒤\n'
                '  레이블              | 전 | 뒤 | 바뀐 수\n'
                '…\n'
                '  FailureMode         | 0  | 2  | +2\n'
                '…\n'
                '  Prohibition         | 0  | 16 | +16\n'      # 강사 판정 표가 SOP-PM-12 금지 사항(낮에 세우지 않는다)도 제외한 뒤(47f29ccf) — 22줄에서 「매뉴얼에 없음」 셋 · 제외 셋을 뺀 수
                '  SafetyCondition     | 0  | 7  | +7\n'
                '…\n'
                '  Skill               | 0  | 14 | +14\n'
                '  Step                | 0  | 55 | +55\n'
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
                '  앞에서 뽑은 것: data/extracted/sop_rows.csv\n'
                '\n'
                '결과 화면: output/result.html'),
        '02': ('랩 DB 준비 완료\n'
                '…\n'
                '■ 랩 DB가 켜져 있어요 — Neo4j Browser에서 그래프를 봅니다\n'
                '  비어 있던 랩 DB에 2회차 지식 그래프(설비 · 부품)를 넣었어요(쿼리 206개)\n'
                '  앞에서 넣은 지식을 다시 넣었어요(SOP 줄 242개 · 쿼리 …개)\n'
                '…\n'
                '  Skill               | 14\n'
                '  Step                | 55\n'
                '…\n'
                '■ Neo4j Browser 주소\n'
                '  http://127.0.0.1:…/browser/?connectURL=…\n'
                '  Username: neo4j / Password: 비워 둠'),
        '03a': ('■ HM-8 2판 → 3판 — 절 9개 가운데 바뀐 절 1개: HM-8.6 회복 판정\n'
                 '  그대로인 절 8개는 맨 아래에 접어 두었어요\n'
                 '- HM-8.6 회복 판정 — 바뀜(빠진 말은 줄을 긋고, 더한 말은 칠했어요)\n'
                 '  지난 판 … | 새 판\n'
                 '  … | … 해제된 상태가 [유지되며, 같은 15분 동안 냉각 …\n'
                 '…'),
        '03b': ('■ HM-8: 바뀐 절(HM-8.6 회복 판정)에서 온 지식 3줄\n'
                 '  쿼리에 넘긴 값: $doc = HM-8 · $old_rev = 2 · $new_rev = 3 · $sections = HM-8.6 회복 판정\n'
                 '  SOP         | 항목 …\n'
                 '  SOP-COOL-11 | 완료_확인_기준 | …\n'
                 '  SOP-COOL-12 | 완료_확인_기준 | …\n'
                 '  SOP-COOL-13 | 완료_확인_기준 | …'),
        '05': ('■ 다시 뽑은 SOP 3개(SOP-COOL-11, SOP-COOL-12, SOP-COOL-13) — 바뀐 곳 찾기가 찾은 줄 3개를 새로 뽑은 줄 …개로 바꿨어요\n'
                 '  그 SOP의 나머지 줄 46개와 다른 SOP의 줄은 지난 판 그대로 두고 어느 판에서 왔는지만 새 판으로 적었어요(다시 뽑으면 같은 문장도 말이 조금씩 달라져서)\n'
                 '  LLM에 새로 보낸 것 …번 · 받아 둔 답을 쓴 것 …번\n'
                 '  뽑은 줄은 output/sop_rows.csv에 적었어요\n'
                 '- SOP-COOL-11 — 바꾼 줄, 지난 판과 새로 뽑은 것\n'
                 '…'),
        '06a': ('■ 새로 뽑힌 줄 …개 가운데 볼 줄 …개\n'
                 '  고른 줄은 output/review_list.csv에 적었어요\n'
                 '…\n'
                 '· 판정 표에 있지만 쓰지 않은 판정 …개 — 줄마다 까닭을 보고, 지금 내용과 원문으로 다시 판정합니다\n'
                 '…'),
        '06b': ('■ 쿼리 …개를 보냈어요 — …\n'
                 '  보낸 쿼리는 output/load.cypher에 적었어요\n'
                 '…\n'
                 '  CompletionCriterion | 11 | 14 | +3\n'
                 '…\n'
                 '- 관계 — 넣기 전과 뒤\n'
                 '…'),
        '07': ('■ 질문 6개를 랩 DB에 물었어요\n'
                '…\n'
                '◆ 질문 2 — 팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나?\n'
                '…\n'
                '  - 그래프의 답 2줄\n'
                '…\n'
                '    SOP-COOL-11 | 팬 최대 운전… | 조치 뒤 15분 동안 … | HM-8 3판 · …\n'
                '    SOP-COOL-12 | 팬 최대 운전… | 조치 뒤 15분 동안 … | HM-8 3판 · …\n'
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
        '10a': ('■ 이을 이름 63개 — 방법별로 이름 56개 · 남김 3개 · 새로 4개\n'
                 '…\n'
                 '  SOP-HX-22:준비사항:1   | 약산성 세정제 | 새로 | …\n'
                 '…\n'
                 '  수냉 열교환기 … | HYD-04:수냉 열교환기 …\n'
                 '…'),
        '10b': ('■ SOP 줄 309개 가운데 볼 줄 …\n'
                 '…'),
        '10c': ('■ 쿼리 …개를 보냈어요 — …\n'
                 '…\n'
                 '  Skill               | 14 | 18 | +4\n'
                 '…\n'
                 '- 관계 — 넣기 전과 뒤\n'
                 '  관계                     | 전 | 뒤 | 바뀐 수\n'
                 '  APPLIES_TO               | 0  | 18 | +18\n'
                 '…'),
        '10d': ('■ data/graph/new_unit.cypher의 쿼리 44개를 보냈어요\n'
                 '- 노드 — 더하기 전과 뒤\n'
                 '  레이블              | 전 | 뒤 | 바뀐 수\n'
                 '  Asset               | 4  | 5  | +1\n'
                 '…\n'
                 '  Component           | 35 | 43 | +8\n'
                 '…\n'
                 '  Sensor              | 39 | 48 | +9\n'
                 '  Skill               | 18 | 18 | —\n'
                 '…'),
        '10e': ('■ 질문 7개를 랩 DB에 물었어요\n'
                 '…\n'
                 '◆ 질문 7 — …\n'
                 '…\n'
                 '  - 그래프의 답 …줄\n'
                 '…\n'
                 '    HYD-04 | 냉각수 밸브 전개 …\n'
                 '…\n'
                 '    HYD-08 | 냉각수 밸브 전개 …\n'
                 '…'),
    },
    'update': {
        '08a': ('■ 쿼리 …개를 보냈어요 — …\n'
                 '  보낸 쿼리는 output/load.cypher에 적었어요\n'
                 '…'),
        '08b': ('■ 질문 6개를 랩 DB에 물었어요\n'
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
    return '\n'.join(l.strip() for l in lines[at:at + 5])


def env_lines():
    """.env.example의 값 줄(맨 윗줄 안내는 뺀다) — 키 자리만 비어 있다."""
    return '\n'.join(env_example().splitlines()[1:])


# 키 없는 갈래 — 완성본 폴더에서 무엇을 어떤 차례로 치는지(session4_completed.COMMANDS와 같은 차례). VS Code 1은 extract가 앞 명령의 결과 파일 없이 기능을 바로 불러
# 그 명령 하나로 돈다. VS Code 3은 다시 뽑은 줄을 고르기 · 넣기 · 묻기가 이어 받고 그 앞에 랩 DB · 두 판 견주기 · 바뀐 곳 찾기가 있어야 하니, 다시 뽑는 명령부터 끝까지를
# 완성본 폴더에서 처음부터 차례대로 친다(「그 명령만 완성본에서」로 쓴 앞 판은 4단계에서 길이 끊겼다 — 랩 검토 2026-12-17).
NO_KEY_WAY = {
    'extract': '온라인 수업에서 개인 키가 없으면 키를 넣지 않고, 이 뒤의 `python run.py extract`는 따로 받는 완성본 폴더에서 실행합니다. '
               '완성본에는 다 고친 기능과 강사가 받은 LLM의 답이 들어 있어, 키 없이 같은 명령이 돌고 마지막 기능의 결과가 나옵니다.',
    'update': '온라인 수업에서 개인 키가 없으면 키를 넣지 않고, 다음 단계의 다시 뽑는 명령부터는 따로 받는 완성본 폴더에서 합니다. 다시 뽑은 줄을 뒤 단계가 이어 받으니, '
              '완성본 폴더에서 `python run.py db` → `diff` → `changed` → `reextract` → `pick` → `load` → `ask`를 차례대로 실행합니다. '
              '완성본에는 강사가 만든 기능과 판정, 강사가 받은 LLM의 답이 들어 있어 키 없이 돕니다.',
}


def key_step(lab):
    """LLM 키 넣기 — 듣는 수업에 따라 갈래가 나뉜다(코딩랩 「랩 가이드」 키 단계 — 누가 어느 길인지는 강의 README 「이 강의」).
    영상 말에는 반마다 다르다는 말을 넣지 않는다 — 이 갈래는 가이드만 말한다."""
    return L.step('LLM 키 넣기', [
        '만든 기능이 LLM을 부르려면 이 폴더의 `.env`에 키가 있어야 합니다. `.env.example`은 접속 주소 · 키 · 모델 이름을 적는 틀이고, 키 자리(`LLM_API_KEY=`)만 비어 있습니다.',
        '**오프라인 수업**은 강의에서 받은 키를 넣고, 나머지 줄은 그대로 둡니다. **온라인 수업**에서 개인 키가 있으면 그 키를 넣고, `OPENAI_BASE_URL=`과 `LLM_MODEL=` 뒤도 '
        '그 키를 내준 서비스의 접속 주소와 모델 이름으로 바꿉니다. 적혀 있는 값은 수업에서 쓰는 것이라 다른 키로는 닿지 않습니다.',
        NO_KEY_WAY[lab]],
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
            '쿨러 매뉴얼과 정기 점검표는 넣고, 예비품 기준서(부품을 사는 절차)와 설비 점검 매뉴얼(교대 전에 설비 상태를 조회할 때 보는 참고 자료)은 이번 질문 밖이라 뺍니다.',
            '넣을지 뺄지와 그 까닭은 코드가 아니라 넣을 문서를 고르는 표(`source_choice.csv`)에 적게 하고, 기능은 그 표를 읽어 거르게 합니다. 새 문서가 오면 표에 한 줄만 더하면 됩니다. '
            '쿨러 매뉴얼은 지난 판도 있으니 문서 목록을 보고 지금 쓰는 판만 남기게 합니다.'],
          '고른 것을 까닭과 함께 말해 표와 기능을 만들게 하고, 이 명령을 실행하세요.',
          run=[('python run.py sources', E('03'))], asks=(CHOOSE,), ai=1, care=ALLOW,
          tip='넣는 문서 두 편과 빼는 문서 세 편이 까닭과 함께 나오면 됩니다. 뺀 문서가 세 편인 까닭은 쿨러 매뉴얼 1판이 지난 판이라 기능이 걸러 냈기 때문입니다.'),
        S('절마다 자르는 기능 만들기', [
            '긴 매뉴얼을 청크로 나눕니다. 이론에서 본 청킹입니다. 쿨러 매뉴얼의 즉시 완화 조치 절(HM-8.5)은 맨 앞에 「펌프 부하는 60 % 아래로 내리지 않는다」 같은 조건을 적고 '
            '그 아래에 SOP 세 개를 둡니다. SOP마다 자르면 부하를 80 %로 낮추는 SOP가 그 조건과 떨어지니, 절 단위로 자르고 청크마다 어느 문서 몇 판의 몇 절인지 붙이게 합니다.'],
          '절 단위로 나누는 기능을 부탁하고, 이 명령을 실행하세요.',
          run=[('python run.py chunks', E('04'))], asks=(CHUNK,), ai=1,
          tip='문서 두 편이 절마다 청크 하나로 나뉘고, 청크마다 문서 · 판 · 절이 붙어 있으면 됩니다. SOP가 세 개 든 즉시 완화 조치 절(HM-8.5)도 청크 하나입니다.'),
        S('청크마다 SOP를 뽑게 하는 기능 만들기', [
            '이론에서 본 추출입니다. 청크마다 LLM에게 3회차 SOP 표의 항목대로 SOP를 뽑아 오게 합니다.',
            'LLM은 지시에 적힌 것만 압니다. 3회차 표 맨 윗줄의 항목 뜻과 표의 첫 SOP 본보기를 지시에 넣고, 청크는 통째로 보내되 묻는 것은 SOP마다 나눕니다(한꺼번에 받으면 답이 잘립니다). '
            '항목마다 근거 문장을 원문 글자 그대로 받고, 원문에 없는 항목은 3회차 표처럼 「매뉴얼에 없음」과 그 까닭을 적게 합니다.',
            '답은 이론에서 본 구조화 출력으로 받습니다. 받을 칸을 정한 형식을 LLM을 부를 때 함께 넘기면 LLM은 그 칸 이름과 꼴대로만 답합니다. 지시 글로만 JSON으로 답하라고 하면 칸이 빠지거나 이름이 바뀌어 올 수 있습니다. '
            '칸 이름은 3회차 표의 열 이름 그대로 씁니다.'],
          '이 기능을 부탁하세요. 실행은 키를 넣은 뒤 8단계에서 합니다.',
          side=[L.file('data/session3_sop_table.csv', sop_table_head())], asks=(EXTRACT,), ai=1, group='추출',
          tip='추출 기능과, 그 기능이 LLM에게 보내는 지시 글이 생기면 됩니다. 항목 뜻 · 본보기 · 근거 문장이 지시에 들어갔는지, 받을 형식을 LLM을 부를 때 함께 넘기는지 Codex의 답으로 봅니다.'),
        S('LLM을 부르는 자리 찾아가기', [
            'Codex가 짠 코드를 다 읽을 필요는 없습니다. LLM을 부르는 자리 하나만 Codex에게 물어 찾아갑니다. 무엇을 언제 물을지는 우리 코드가 정하고, LLM은 불릴 때마다 답만 합니다.'],
          '파일과 줄만 알려 달라고 부탁하고, 답에 뜬 링크를 눌러 그 줄로 가세요.',
          side=[L.file('run.py', ask_doc())], asks=(WHERE,), ai=1,
          tip='링크를 눌러 LLM을 부르는 줄로 가면 됩니다. 나머지 코드는 넘어갑니다.'),
        key_step('extract'),
        S('답안지가 있는 쿨러 부분으로 먼저 채점하고 고치기', [
            '문서 두 편을 다 돌리기 전에, 3회차 표라는 답안지가 있는 쿨러 매뉴얼만 먼저 돌려 채점합니다. 결과 화면이 3회차 표와 뽑은 것을 항목마다 나란히 놓고, 서로 다른 말을 칠해 줍니다.',
            '적용 대상 · 구성 요소 · 완료 확인 기준은 SOP가 든 절이 아니라 원인 · 회복 판정 절에 있어, 청크 하나만 받은 LLM은 처음에 놓치기 쉽습니다. '
            '그러면 추출 전에 LLM이 목차에서 같이 읽을 절을 고르게 하고, 청크에 없는 항목은 그 절에서 채우게 고칩니다. 근거 문장이 어느 절에서 왔는지는 프로그램이 원문에서 찾아 적게 합니다.',
            '다시 돌려도 어긋나면, 내가 말한 것이 지시에 다 들어갔는지부터 보게 합니다. 고장 유형을 설명한 절을 같이 읽고도 적용 대상이 「매뉴얼에 없음」이면, SOP에 고장 이름이 바로 적혀 있지 않아도 같이 읽은 절로 알 수 있으면 적게 합니다. 적용 대상에 고장 유형과 함께 원인(쿨러 핀 오염 같은)까지 적어 오면, '
            '적용 대상에는 고장 유형의 이름만 적게 항목 뜻을 더 분명히 합니다. 한 SOP에 맞춘 답이나 절 이름을 지시에 적지는 않습니다. 쿨러는 맞아도 다음 문서에는 통하지 않습니다.'],
          '쿨러 매뉴얼만 돌려 채점하고, 어긋난 곳을 말해 기능을 고치게 한 뒤 다시 돌리세요. 쿨러가 맞으면 문서 두 편을 다 돌리세요.',
          run=[('python run.py extract HM-8', E('08')), ('python run.py extract', E('08b'))], asks=(CONTEXT, TUNE), ai=2,
          tip=['쿨러 SOP 다섯 개의 적용 대상 · 구성 요소 · 완료 확인 기준이 3회차 표와 같은 뜻으로 나오면 됩니다. 글자가 조금 달라 색이 칠해져도 뜻이 같으면 맞은 것입니다.',
               '정답 보기의 둘째 글은 영상에서 본 어긋남에 맞춘 것입니다. LLM의 답은 돌릴 때마다 조금씩 달라, 내 화면에서 어긋난 곳이 다르면 내가 본 것을 말합니다.',
               '문서 두 편을 다 돌린 뒤 맨 위에 「근거 문장은 모두 원문에 있어요」가 나오는지 봅니다. 원문에 없는 줄이 있다고 나오면 그 줄의 근거 문장을 원문에서 찾아봅니다.',
               f'LLM 요청은 이 폴더에서 {MAX_REQUESTS}개까지 보냅니다(비용을 지키는 안내용 상한). 같은 요청은 다시 보내지 않고 받아 둔 답을 씁니다.']),
        S('정기 점검에 맞게 완화 · 근본 항목 넓히기', [
            '정기 점검표의 SOP는 완화 · 근본 항목이 근본이거나 「매뉴얼에 없음」으로 나옵니다. 정기 점검은 고장 나기 전에 막는 일이라 완화도 근본도 아닌데, 고를 것이 그 둘뿐이라 그렇습니다.',
            '지시에서 그 항목에 예방(3회차 이론의 예방 조치)을 더하고, 예방이면 적용 대상에 그 점검이 막으려는 고장 유형을 적게 합니다. '
            '이 지시는 어느 문서에나 똑같이 쓰게 하고, 정기 점검표부터 다시 돌려 봅니다.',
            '정기 점검표가 맞으면 마지막으로 두 문서를 다 다시 돌립니다. 지시를 고쳤으니, 앞에서 맞춘 쿨러도 고친 지시로 다시 뽑아 3회차 표와 여전히 같은 뜻인지 채점합니다. '
            '그래야 `output/sop_rows.csv`의 줄이 모두 마지막 기능으로 뽑은 것이 됩니다.'],
          '예방을 더해 달라고 부탁하고, 정기 점검표만 다시 돌려 보세요. 맞으면 두 문서를 다 다시 돌리세요.',
          run=[('python run.py extract PM-02', E('09')), ('python run.py extract', E('09b'))], asks=(PREVENT,), ai=1,
          tip=['정기 점검 SOP의 완화 · 근본 항목이 예방이 되고, 적용 대상에 펌프 체적 효율 저하가 나오면 됩니다. 두 문서를 다 다시 돌린 뒤에도 쿨러 SOP 다섯 개가 3회차 표와 같은 뜻이면 됩니다.',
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
        '이 문서에는 3회차 표 같은 답안지가 없습니다. 뽑은 것을 원문과 비교해 달라고 Codex에게 맡기고, 짚은 곳은 원문을 직접 열어 봅니다. '
        '안 맞는 데가 있으면 결과가 아니라 기능의 지시를 고칩니다.',
        '이렇게 비교하면 뽑아 온 것만 봅니다. 아예 빠진 것은 거꾸로 찾아야 보입니다. 원문에서 꼭 지켜야 할 문장(하지 말라는 제한 같은)을 하나 골라, 그 말이 들어가야 할 SOP에 '
        '모두 들어갔는지 결과 화면에서 찾아봅니다. 빠졌으면 기능의 지시를 고쳐 다시 뽑습니다.'],
        f'탐색기에서 `{EXTRA_FOLDER}` 폴더를 펼쳐 본 뒤, Codex 새 대화를 열고 매뉴얼과 문서 목록을 지금 쓰는 자리에 넣어 넣을 문서에만 더해 달라고 부탁한 다음 이 명령을 실행하세요. '
        '뽑은 뒤에는 원문과 비교해 달라고 하고, 원문에서 고른 문장이 들어가야 할 SOP에 다 들어갔는지 찾아보세요.',
        run=[('python run.py extract HX-45', shown('extract', '10'))], asks=(HX_ADD, HX_CHECK), ai=2, group='추가 단계',
        tip=['열교환기 매뉴얼의 SOP가 항목대로 나오고 근거 문장이 원문에 있으면 됩니다. 근거 문장이 원문에 있다는 것은 글자가 맞는다는 뜻이라, 뜻까지 맞는지는 원문과 비교해 봐야 압니다.',
             '지시를 고쳐 다시 뽑았으면, 고친 지시로 쿨러 매뉴얼도 다시 돌려(`python run.py extract HM-8`) 3회차 표와 여전히 같은 뜻인지 채점합니다. 한 문서에 맞춰 고친 지시가 다른 문서를 틀리게 할 수 있습니다.',
             '**내 말로** 처음 보는 문서에 기능을 고치지 않고 돌릴 수 있었던 까닭과, 어긋난 곳이 있었다면 결과가 아니라 무엇을 고쳤는지, 원문에서 거꾸로 찾아본 까닭을 말해 봅니다.'])]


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
    text = path.read_text(encoding='utf-8')
    if name == 'extract_sop_rows.csv' and (wrong := row_errors(text)):
        raise SystemExit(f'{path}: 학생에게 줄 수 없는 SOP 줄 {len(wrong)}개\n  ' + '\n  '.join(wrong))
    return text


def row_errors(text):
    """뒤 편 학생이 받는 SOP 줄에서 ① 내용이 빈 줄(넣으면 글 없는 노드가 된다 — 없으면 「매뉴얼에 없음」이라고 적는다) ② 근거 문장이 그 줄을 뽑은 절에 있는데 근거_절은 다른 절인 줄
    (같은 문장이 절마다 있는 정기 점검표에서 2,000 h 점검의 절이 4,000 h 점검 줄에 적혀 나갔다 — 그 절이 고쳐져도 이 줄을 찾지 못한다)을 찾는다."""
    squash = lambda s: re.sub(r'\s+', '', re.sub(r'(?m)^\s*(#+|\d+\.|-|\|)\s*', '', str(s)).replace('|', ''))      # session4_shared/docs.squash와 같은 견줄 꼴
    manuals = {(doc, str(rev)): make() for doc, rev, make in D.MANUALS.values()} | {('HX-45', '1'): D.HX45}
    parts, out = {}, []
    for (doc, rev), body in manuals.items():
        for part in ('\n' + body).split('\n## ')[1:]:
            parts[doc, rev, part.splitlines()[0].strip()] = squash(part)
    for r in csv.DictReader(io.StringIO(text)):
        own, quote = parts.get((r['문서_번호'], r['판'], r['절'])), squash(r['근거_문장'])
        if own is None:
            out.append(f'{r["줄"]}: {r["문서_번호"]} {r["판"]}판에 「{r["절"]}」 절이 없음')
        if not r['내용'].strip():
            out.append(f'{r["줄"]}: 내용이 비어 있음')
        if quote and own and quote in own and r['근거_절'] != r['절']:
            out.append(f'{r["줄"]}: 근거 문장이 제 절 「{r["절"]}」에 있는데 근거_절은 「{r["근거_절"]}」')
    return out


# ═════════════════════════════════ ingest-load(VS Code 2) ═════════════════════════════════
LOAD_FOLDER = 'ingest-load-lab'
LOAD_TITLE = '지식 후보를 노드에 잇고 검토해 넣은 뒤 역량 질문으로 확인하기'
LOAD_PURPOSE = ('이론에서 배운 개체 연결 · 검토 · 적재 · 역량 질문으로, 앞 편에서 뽑은 SOP를 2회차에 설비 · 부품을 넣어 둔 지식 그래프(이 폴더의 그래프 DB)에 넣습니다. '
                '그래프의 설비 · 부품에 잇는 기능과 사람이 볼 줄을 고르는 기능을 Codex와 만들고, 고른 줄을 판정한 뒤 답안지를 만들어 둡니다. 그다음 넣는 기능을 만들어 넣고 보전팀 질문으로 확인합니다.')
LOAD_DOC = """명령 하나를 실행하고, 결과를 터미널과 결과 화면(output/result.html)에 보인다. 넣은 그래프는 Neo4j Browser에서 본다.

python run.py              앞에서 뽑은 SOP 줄(data/extracted/sop_rows.csv)의 수
python run.py show         닫은 결과 화면(output/result.html)을 브라우저로 다시 연다 — 명령은 실행하지 않는다
python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 지식 그래프(설비 · 부품, data/graph/session2_graph.cypher)를 넣는다. Neo4j Browser 주소를 보인다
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
python run.py add          나중에 들어온 설비의 그래프 쿼리(data/graph/new_unit.cypher)를 돌아가는 랩 DB에 더한다 — 그 파일이 없으면 멈춘다
python run.py sources · chunks · extract [문서 번호 …]
                           앞에서 만든 기능(app/features/의 sources · chunks · extract)을 그대로 다시 돌린다. 다시 뽑으면 output/sop_rows.csv가 생기고(돌린 문서의 줄만 바뀐다),
                           그 뒤 link · pick · load는 그 줄을 쓴다
"""
LOAD_TEMPLATES = {
    'expected_answers.csv': A.EXPECTED_HEAD + '\n번호,답,근거_문장,문서_번호\n',
    'link.py': '"""뽑은 SOP 줄의 설비 · 부품 이름을 그래프의 노드에 잇는 기능 — 이 파일에 link_rows(rows, graph)를 만들면 python run.py link 명령이 불러 쓴다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'review_pick.py': '"""사람이 볼 줄을 고르는 기능 — 이 파일에 pick_rows(rows, links, quotes)를 만들면 python run.py pick 명령이 불러 쓴다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'review_log.csv': A.REVIEW_HEAD + '\n' + A.REVIEW_COLUMNS + '\n',
    'load.py': '"""판정을 거친 SOP 줄을 그래프에 넣는 쿼리를 짓는 기능 — 이 파일에 build_statements(rows, links, reviews)를 만들면 python run.py load 명령이 불러 쓴다(돌려줄 꼴은 run.py 맨 위 설명)."""\n',
    'questions.cypher': '// 보전팀 질문마다 「// 질문 1」 같은 줄 아래 쿼리 하나 — 쿼리 끝은 ;\n',
}

EXPECT, LINK, PICK, SHAPE, INSERT, ASK = map(said, ('EXPECT', 'LINK', 'PICK', 'SHAPE', 'INSERT', 'ASK'))
# 판정은 본 자리에서 셋으로 나눠 적는다 — 금지 사항 → 안전 조건 → 준비사항의 이름과 나머지(예고만 하던 부탁과 천 자짜리 판정 하나를 이렇게 나눴다, 2026-12-17)
BANS, SAFETY, REST = map(said, ('BANS', 'SAFETY', 'REST'))
HX_PLACE, HX_VERDICT, MODEL = map(said, ('HX_PLACE', 'HX_VERDICT', 'MODEL'))


LOAD_LEAD = '앞에서 매뉴얼로 뽑은 SOP 줄을 2회차 지식 그래프의 설비 · 부품 노드에 잇고, 틀리면 위험한 줄을 골라 판정한 뒤 넣고, 보전팀 질문으로 확인합니다.'
LOAD_READY = '4-5 실습 파일과, Codex를 쓸 수 있는 VS Code, 그리고 켜 둔 Docker Desktop이 필요합니다.'
SHAPE_TABLE = (('SOP 하나', '조치 방법 — SOP 번호로 같은 것을 알아본다'),
               ('수행 단계', '순서를 단 작업 단계 — SOP 번호와 몇 번째 단계로 알아본다'),
               ('적용 대상', '고장 유형 — 이름으로 알아보고, 조치 방법과는 완화 · 근본 · 예방으로 잇는다(완화 · 근본 항목이 판정까지 마친 뒤에도 「매뉴얼에 없음」이면 잇지 않는다)'),
               ('작업 전제 조건 · 안전 조건 · 금지 사항 · 완료 확인 기준', '항목마다 따로 세워 조치 방법에 잇는다'),
               ('구성 요소 · 준비사항', '개체 연결에서 이은 그래프의 구성 요소 · 부품에 잇는다. 판정에서 이름을 고친 줄은 판정 표의 이름으로 찾아 잇고, 새로 세우기로 한 부품은 새 노드를 세워 잇는다'))


def load_steps():
    """4-5 실습 가이드 단계 — 두 반이 같다. 실전반이 끝에 더하는 단계(model_steps)는 실전반에만 내는 가이드에 있다(extra_guide)."""
    S, E = L.step, lambda key: shown('load', key)
    return [
        S('폴더 열고 자료 확인하기', [
            f'4-5 실습 파일의 압축을 풀면 `{LOAD_FOLDER}` 폴더가 나옵니다. 이 폴더를 VS Code로 엽니다.',
            '`data/extracted`의 SOP 줄과 `app/features`의 앞에서 만든 기능은 강사 판이라, 내가 만든 것과 조금 달라도 이 판으로 시작합니다.'],
          OPEN,
          side=[L.table(('`data`', '받은 자료 — 매뉴얼 원문(`manuals`), 문서 목록, 보전팀 요청, 앞에서 뽑은 SOP 줄(`extracted`), 2회차 설비 · 부품 그래프(`graph`). 읽기만 합니다'),
                        ('`app/features`', '앞에서 만든 기능과, 이번에 Codex와 채울 빈 파일들 — 답안지, 개체 연결, 볼 줄 고르기, 판정 표, 넣기, 질문 쿼리'),
                        RULES, *COMMON, EXTRA_LINE)],
          run=[('python run.py', E('01'))], group='준비', care=TRUST,
          tip='결과 화면이 열리고 SOP 줄 242개가 나오면 됩니다. SOP는 열네 개인데 항목 하나가 한 줄이라 줄이 많습니다. '
              '이 화면은 닫지 말고, 다음부터는 명령을 실행한 뒤 F5로 새로 고칩니다.'),
        S('그래프 DB 켜기', [
            '넣을 곳인 그래프 DB를 켭니다. 이 폴더에서만 쓰는 DB라 터미널과 결과 화면에는 「랩 DB」라고 나오고, 비어 있으면 2회차 지식 그래프(설비 · 부품)를 넣어 둡니다.'],
          'Docker Desktop을 켜 둔 채, 터미널에서 이 명령을 실행하세요.',
          run=[('python run.py db', E('02'))],
          tip='「랩 DB에 든 노드」에 설비(Asset) 4개 · 구성 요소(Component) 35개 · 부품(Part) 10개 · 센서(Sensor) 39개가 보이면 됩니다.'),
        S('개체 연결 — 그래프의 구성 요소 · 부품에 잇기', [
            '글에 적힌 이름을 그래프에 이미 있는 노드에 잇는 개체 연결입니다. 구성 요소 · 준비사항 항목의 이름을 2회차 그래프의 구성 요소 · 부품에 이어야, 설비를 물었을 때 그 설비의 매뉴얼 조치까지 따라갑니다.',
            '품번이 있으면 품번으로, 없으면 이름으로 잇되 띄어쓰기 · 괄호와, 매뉴얼 쪽 이름 뒤의 수량 · 괄호 속 덧붙임은 표기 차이로 봅니다. 그래프 쪽 이름의 괄호 속 종류(고온형 같은)는 '
            '다른 부품을 가르는 이름이라 떼지 않습니다. 구성 요소는 그 문서를 쓰는 모델의 설비(문서 목록의 적용 모델)마다 다 잇고, '
            '부품은 맞는 것이 하나일 때만 잇습니다. 여럿에 맞으면 남기고, 그래프에 없는 이름은 새로 세울 것으로 적어만 둡니다. 「매뉴얼에 없음」인 줄은 이름이 아니라 뺍니다. '
            '다른 매뉴얼에도 쓸 기능이라 부품 이름을 코드에 적지 않습니다.'],
          'Codex 새 대화를 열고, 잇는 기준을 말해 기능을 부탁한 뒤 이 명령을 실행하세요.',
          run=[('python run.py link', E('03'))], asks=(LINK,), ai=1, group='개체 연결과 볼 줄', care=ALLOW,
          tip=['이은 이름마다 방법(품번 · 이름 · 새로 · 남김)이 보이고, 주 펌프 A가 1~3호기의 주 펌프에만 이어지면 됩니다. 4호기는 다른 모델이라 빠집니다.',
               '구성 요소가 모두 「남김」으로 나오면, 같은 이름이 설비마다 있는 것은 못 정하는 경우가 아니라고 다시 말해 고치게 합니다.']),
        S('사람이 볼 줄만 고르기', [
            '242줄을 사람이 다 볼 수는 없으니, 틀리면 위험한 줄과 나머지에서 무작위로 고른 다섯 줄만 봅니다. 안전 조건과 금지 사항은 하나만 잘못 적혀도 사람이 다칠 수 있어, 「매뉴얼에 없음」인 줄까지 빼지 않고 다 봅니다.',
            '나머지 항목에서는 근거 문장이 원문에서 안 찾아지는 줄, 개체 연결에서 못 정했거나 새로 세울 이름이 든 줄, 적용 대상이나 완화 · 근본이 「매뉴얼에 없음」이라 어느 고장에 어떻게 이을지 모르는 SOP의 그 두 항목 줄, 그리고 근거 문장과 비교해 부정하는 말(「않는다」)이 한쪽에만 있거나 근거 문장에 없는 숫자가 든 줄을 고르게 합니다. '
            '숫자는 단위까지 붙여 비교합니다. 5분이 5시간으로 바뀌면 숫자만으로는 같아 보이기 때문입니다.',
            '무작위로 고르는 줄은 다시 돌려도 같은 줄이 나오게 합니다. 판정을 적은 뒤 다시 돌려 판정이 붙었는지 봐야 하기 때문입니다.'],
          '고르는 기준을 말해 기능을 부탁하고, 이 명령을 실행하세요.',
          run=[('python run.py pick', E('04'))], asks=(PICK,), ai=1,
          tip='볼 줄이 고른 까닭과 함께 나오면 됩니다. 안전 조건 15줄과 금지 사항 22줄이 모두 올라왔는지, 개체 연결에서 못 정한 씰 키트 줄과 쿨러 팬 점검 · 벨트 교체의 완화 · 근본 줄도 있는지 봅니다.'),
        S('검토하고 판정 적기', [
            f'앞에서 쓰던 `{LOAD_FOLDER}` 폴더를 그대로 엽니다. 컴퓨터를 껐다 켰으면 Docker Desktop부터 켜고, 터미널에서 `python run.py db`와 `python run.py pick`을 실행해 '
            '그래프 DB와 고른 줄을 다시 불러옵니다. 개체 연결 결과와 고른 줄은 파일에 남아 있어, 판정은 Codex 새 대화에서 말해도 됩니다.',
            '고른 줄을 결과 화면에서 근거 문장과 나란히 놓고 원문과 비교해, 채택 · 수정 · 제외 · 보류 가운데 하나로 내가 판정합니다. 다 보고 한꺼번에 말하지 않고, 금지 사항 → 안전 조건 → 나머지로 나눠 본 데까지 바로 '
            'Codex에게 판정 표(`review_log.csv`)에 적게 합니다. 판정과 그 까닭, 누가 언제 판정했는지, 수정한 줄은 고친 내용과 근거 문장까지 남깁니다. '
            '고친 것은 뽑은 SOP 줄(`sop_rows.csv`)이나 개체 연결 결과에 바로 고쳐 쓰지 않고 판정 표에만 적습니다. 다시 뽑거나 다시 이으면 그 파일들은 새로 써지기 때문입니다.',
            '금지 사항은 「않는다」가 빠져 떼어 읽으면 해도 되는 일로 읽히는 줄이 없는지, 안전 조건은 원문에 있는 말이 빠지지 않았는지, 「매뉴얼에 없음」인 줄은 원문에도 정말 없는지 봅니다. '
            '첫 번째 단계가 다른 점검의 단계부터 하라고 돼 있으면 그 절까지 따라가, 절 맨 앞의 안전 문장과 설비를 멈추고 잠금을 걸고 잔압을 빼고 확인하는 단계까지 채웁니다. '
            '나머지에서는 못 정한 부품 이름(2회차 그래프에서 그 설비에 이어진 부품을 봅니다), 부품이 아닌 이름(사람 · 공기), 근거 문장에 없는 숫자를 따져 봅니다. 골라졌다고 다 틀린 것은 아닙니다.',
            '금지 사항에서 뺀 말이 매뉴얼에 있는 제한이면, 원래 적혀 있던 자리에 남아 있는지도 봅니다. 완화 · 근본을 못 정한 조치는 쿨러 매뉴얼의 원인 절에서 무엇을 없애는 조치인지 보고 정합니다. '
            '정하지 않고 넣으면 고장 유형에서 그 조치를 찾아가지 못합니다.',
            '같은 꼴의 잘못이 여러 줄에 나오면 추출 지시가 모자란 것입니다. 이번에는 금지 사항과 안전 조건을 모두 읽으니 판정 표에서 고쳐 넣고, 다음 매뉴얼을 뽑기 전에 지시부터 고쳐 답안지로 다시 채점합니다.'],
          'Codex 새 대화를 열고, 금지 사항을 보고 판정을 말하고, 안전 조건을 보고 말하고, 나머지를 보고 말하세요. 그다음 다시 실행해 판정이 붙었는지 보세요.',
          run=[('python run.py pick', E('05'))], asks=(BANS, SAFETY, REST), ai=3, group='판정',
          tip=['고른 줄마다 판정이 붙고, 수정한 줄에는 고친 내용이 보이면 됩니다. 볼 줄로 고르지 않았지만 고친 줄은 아래에 따로 나옵니다.',
               '정답 보기의 글은 영상에서 고른 줄에 내린 판정입니다. 내가 고른 줄이 다르면 내 줄을 보고 내 판정을 말합니다.']),
        S('넣기 전에 답안지 만들기', [
            '넣고 나서 보전팀 질문을 그래프에 물었을 때 나온 답이 맞는지 알려면, 답을 먼저 매뉴얼에서 찾아 적어 둬야 합니다. 질문마다 답을 매뉴얼 원문(쿨러 매뉴얼 · 정기 점검표)에서 찾아 근거 문장과 함께 적게 합니다. '
            '뽑아 둔 줄에서 가져오면 잘못 뽑힌 줄까지 답안지에 들어가니, 꼭 원문에서 찾게 합니다.'],
          'Codex 새 대화를 열고 답안지를 부탁하세요. 답이 오면 근거 문장 한두 개를 원문에서 [Ctrl+F]로 찾아보세요.',
          side=[L.file('data/maintenance_request.md', memo_questions())], asks=(EXPECT,), ai=1, group='답안지',
          tip='질문 여섯 개마다 답과 근거 문장이 답안지(`expected_answers.csv`)에 있고, 찾아본 근거 문장이 원문에 글자 그대로 있으면 됩니다.'),
        S('그래프에 넣을 모양 정하기', [
            '이론에서 배운 적재를 하는 기능입니다. 넣는 것은 판정 표를 다 채운 다음이라, 지금은 넣을 모양만 정합니다. 대화가 길어졌으니 새 대화를 엽니다. 개체 연결 결과도 판정도 파일에 남아 있습니다.',
            '고장 유형과 조치 방법 사이는 3회차에 배운 완화 · 근본 · 예방으로 가르는데, Codex는 수업을 모르니 뜻을 풀어 말합니다. 보전팀 질문이 묻는 항목은 따로 세우고, 넣는 지식마다 근거 문장과 그 문장이 있는 문서 · 판 · 절, 판정 기록을 붙입니다. 검토하며 근거 문장을 고친 줄은 고친 문장이 실제로 있는 절을 적게 합니다. '
            '고쳐서 다시 넣어도 같은 것이 또 생기지 않게(MERGE), 무엇으로 같은 것을 알아볼지도 정해 줍니다.'],
          'Codex 새 대화를 열고, 넣을 모양을 부탁하세요.',
          side=[L.table(*SHAPE_TABLE)], asks=(SHAPE,), ai=1, group='넣고 확인하기',
          tip='넣는 기능이 생기고, 같은 것을 무엇으로 알아보는지(조치 방법은 SOP 번호, 고장 유형은 이름, 작업 단계는 SOP 번호와 단계 번호)가 Codex의 답에 나오면 됩니다. 넣는 것은 다음 단계에서 합니다.'),
        S('뺄 것만 빼고 넣기', [
            '넣는 줄은 모두 판정이 있어야 합니다. 틀리면 위험한 줄은 다 읽었으니, 볼 줄로 고르지 않은 줄도 채택으로 적어 넣습니다. 다만 읽어 보고 맞다고 한 것이 아니니 까닭에 사람이 읽지 않은 줄이라고 적어, 사람이 본 줄과 가릅니다. '
            '그다음 제외 · 보류한 줄만 건너뛰고 넣습니다. 그래프 DB에 닿는 명령은 내 터미널에서 칩니다. 만들기만 하고 한 번도 돌려 보지 않은 기능이라, 넣을 쿼리가 끝까지 만들어지는지 Codex가 먼저 돌려 보게 합니다.'],
          '판정 표를 채우고 넣는 명령을 알려 달라고 부탁한 뒤, 이 명령을 실행하세요.',
          run=[('python run.py load', E('08'))], asks=(INSERT,), ai=1,
          tip=['넣기 전과 뒤에서 고장 유형(FailureMode) · 조치 방법(Skill) · 작업 단계(Step)와 항목 넷(Precondition · SafetyCondition · Prohibition · CompletionCriterion)이 새로 생기고, '
               '새로 생긴 설비 · 구성 요소 · 부품은 그래프에 없던 것뿐이면 됩니다. 완화 · 근본 · 예방 관계를 더하면 조치 방법 14개가 모두 고장 유형에 이어져 있습니다. 판정에서 남긴 줄이 하나라도 빠지면 넣지 않고 멈추므로, 이 표가 나왔으면 빠짐없이 들어간 것입니다.',
               '「멈춘 곳이 있어요」나 「아직 넣지 않았어요」가 나오면 그래프는 넣기 전 그대로입니다. 쿼리가 틀렸거나, 넣기로 한 줄이 빠진 것입니다. 화면의 그 글을 그대로, 넣는 기능을 만든 Codex 대화에 붙여 고치게 한 뒤 다시 넣습니다. '
               '그 글에 `python run.py link`를 치라고 적혀 있으면 넣는 기능은 그대로 두고, 그 명령으로 개체 연결을 다시 한 뒤 넣습니다. '
               '한 번 넣은 뒤에 기능을 고쳤으면, 고치기 전에 만든 노드가 남을 수 있습니다. 깨끗하게 다시 넣으려면 `python run.py db`를 실행해 터미널에 나온 주소로 Neo4j Browser를 열고 `MATCH (n) DETACH DELETE n`을 실행합니다. '
               '이 랩의 그래프를 모두 지우는 쿼리이니 다른 DB에서는 실행하지 않습니다. 그다음 터미널에서 `python run.py db`와 `python run.py load`를 차례로 실행합니다. '
               '「찾는 노드가 없어 아무 일도 하지 않은 쿼리」나 「설비에 달리지 않은 구성 요소」가 나오면 그 쿼리가 무엇을 이으려던 것인지 Codex에게 물어봅니다.']),
        S('보전팀 질문으로 확인하기', [
            '이론에서 배운 역량 질문으로 확인입니다. 보전팀 질문 여섯 개를 쿼리로 바꿔 그래프에 묻고, 그래프의 답을 답안지 옆에 놓고 채점합니다.',
            '답안지를 보고 SOP 번호를 콕 집어 찾게 하면 그래프가 아니라 우리가 답을 고른 셈입니다. 질문에 나온 말에서 시작해 넣을 때 이은 관계를 따라가게 합니다. '
            '예를 들어 경보가 뜨면 바로 할 조치는 고장 유형에 완화로 이어진 조치입니다.'],
          '질문 쿼리를 부탁하고, 이 명령으로 물어보세요.',
          run=[('python run.py ask', E('09'))], asks=(ASK,), ai=1,
          tip=['질문마다 그래프의 답이 답안지의 답 옆에 근거와 함께 나오면 됩니다. 틀린 답은 추출 · 개체 연결 · 넣기 · 질문 쿼리 가운데 어디 탓인지 찾아 그 자리만 고칩니다. '
               '찾던 조치는 나왔는데 묻지 않은 조치가 섞여 나오면 질문 쿼리 탓입니다. 쿼리가 무엇으로 찾고 있었는지 Codex에게 먼저 묻고 고치게 한 뒤 다시 물어봅니다.',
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
        '앞에서 그 매뉴얼까지 뽑은 SOP 줄(`extracted/sop_rows.csv`), 곧 들어올 8호기의 그래프 쿼리(`graph/new_unit.cypher`)입니다. '
        f'`{EXTRA_FOLDER}`의 파일은 프로그램이 읽지 않으니, Codex에게 `data`의 같은 자리에 넣게 합니다. 문서 목록과 SOP 줄은 새 판으로 바뀌고, 매뉴얼과 그래프 쿼리는 더해집니다.',
        '새로 온 줄도 앞에서 한 대로 잇고, 볼 줄을 골라 판정한 뒤 넣습니다. 처음 보는 문서일수록 검토를 건너뛰지 않습니다. 옛 줄은 앞에서 적은 판정이 붙어 나오니, '
        '판정이 없는 새 줄만 읽고 판정을 말합니다. 고르지 않은 새 줄은 사람이 읽지 않은 줄이라는 까닭과 함께 채택으로 적게 합니다.',
        '조치 방법을 그 문서의 적용 모델에도 이으면, 넣은 뒤에 들어온 같은 모델 설비도 매뉴얼을 다시 넣지 않고 모델을 따라 조치를 찾습니다. 설비마다 묻는 질문도 하나 더하고, '
        '그 답은 그래프에 묻기 전에 매뉴얼 원문에서 찾아 앞에서 만든 답안지에 먼저 적게 합니다. 같은 모델의 설비는 답이 같으니 답안지에는 설비마다가 아니라 모델마다 한 번씩, '
        '1~3호기의 HPP-45A와 4호기의 HPP-45B 둘 다 적습니다. 다 적으면 열교환기 매뉴얼의 즉시 완화 조치 절과 근본 조치 절을 열어, 답안지의 조치가 빠짐없이 맞는지 봅니다. HPP-45A에는 앞에서 우리가 근본으로 정한 쿨러 팬 점검 · 벨트 교체까지 있는지 보고, 빠졌으면 더합니다.'],
        f'탐색기에서 `{EXTRA_FOLDER}` 폴더를 펼쳐 본 뒤, Codex 새 대화를 열어 지금 쓰는 자리에 넣어 달라고 하고, 잇고 고른 다음 판정을 말하세요. 모델에도 잇게 부탁해 넣은 다음, 8호기를 더하고 다시 물어보세요.',
        run=[('python run.py link', E('10a')), ('python run.py pick', E('10b')), ('python run.py load', E('10c')),
             ('python run.py add', E('10d')), ('python run.py ask', E('10e'))],
        asks=(HX_PLACE, HX_VERDICT, MODEL), ai=3, group='추가 단계',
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
# VS Code 3에는 새 설비를 더하는 add가 없다(추가 단계도 문서 폐기다) — 명령 설명에서 그 줄을 뺀다(코드는 build_update가 뺀다)
UPDATE_DOC = ''.join(l for l in LOAD_DOC.splitlines(keepends=True) if not l.startswith('python run.py add ')).replace(
                              'python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 지식 그래프(설비 · 부품, data/graph/session2_graph.cypher)를 넣는다.',
                              'python run.py db           이 폴더 전용 랩 DB를 켠다. 비어 있으면 2회차 지식 그래프(설비 · 부품, data/graph/session2_graph.cypher)와 앞에서 넣은 지식\n'
                              '                           (data/extracted/sop_rows.csv를 app/features/의 link · load 기능과 판정 표로)을 다시 넣는다.') + """python run.py diff         앞에서 넣은 판(data/extracted/sop_rows.csv의 판)과 문서 목록의 지금 쓰는 판이 다른 문서를 절마다 비교한다 — 바뀐 절 → output/changes.json
python run.py changed      바뀐 곳 찾기 — app/features/changed.cypher의 첫 쿼리를 문서마다 랩 DB에 보낸다.
                           넘기는 값: $doc(문서 번호) · $old_rev(넣어 둔 판) · $new_rev(지금 쓰는 판) · $sections(바뀐 절 이름 목록)
                           돌려줄 열: 찾은 지식마다 SOP(SOP 번호) · 근거_문장(그래프에 적어 둔 근거 문장 그대로) — 이 둘로 다시 뽑을 SOP와 바꿀 줄을 안다
                           → output/changed.json
python run.py reextract    찾은 SOP가 든 청크만 새 판에서 앞에서 만든 기능(app/features/의 chunks · extract)으로 다시 뽑는다 — 청크는 모두 넘기고,
                           찾은 SOP가 든 청크만 뽑게 '뽑음': True, 나머지는 '뽑음': False(목차 · 같이 읽을 절로만 쓴다)를 붙인다.
                           바뀐 곳 찾기가 찾은 줄만 새로 뽑은 줄로 바꾸고, 나머지 줄은 지난 판 줄을 그대로 두고 어느 판에서 왔는지만 새 판으로 고쳐 적는다
                           → output/sop_rows.csv. 그대로 둔 줄인데 근거 문장이 새 판에 없으면 판정에 넘긴다. 그 뒤 pick은 바꾼 줄과 판정에 넘긴 줄만 넘긴다
"""
UPDATE_TEMPLATES = {'changed.cypher': '// 바뀐 절에서 온 지식을 찾는 쿼리 하나 — 넘기는 값과 돌려줄 열은 run.py 맨 위 설명 · 쿼리 끝은 ;\n'}

# 따라가기 쿼리 — 고친 판 랩은 앞 편 지식을 미리 준 넣기 기능(강사 판 모양)으로 다시 넣으므로 이 모양이 늘 같다(update_actions.rebuild)
# 줄 차례: 다른 절(HM-8.6 회복 판정)에서 온 완료 확인 기준이 맨 위, 그 아래에 이 조치가 적힌 절(HM-8.5)의 수행 단계가 차례대로 — Browser 결과 칸에는 네 줄 남짓만 보여, 견줄 두 줄이 함께 보이게 한다.
# 둘째 줄(뽑은 지식만 — 항목이 적힌 노드): 강사 판 적재가 조치 방법에서 구성 요소로도 잇게 되어(WORKS_ON, 랩 검토 2026-12-17), 그 노드는 항목 · 절이 없어 절 내림차순의 맨 위에 빈 줄로 섰다
TRACE_QUERY = ("MATCH (p:Skill {id: 'SOP-COOL-11'})-->(k)\n"
               "WHERE k.item IS NOT NULL\n"
               "RETURN k.item AS 항목, k.text AS 내용, k.evidence AS 근거_문장, k.section AS 절,\n"
               "       k.doc + ' ' + k.rev + '판' AS 문서와_판, k.verdict AS 판정, k.reason AS 까닭, k.reviewer AS 판정한_사람, k.reviewedAt AS 판정한_때\n"
               "ORDER BY 절 DESC, k.order, 항목")
# OURS: 지난 판을 보고 만들어 둔 답안지를 같은 질문을 다시 묻기 전에(7단계) 새 판으로 고친다. 앞 판은 다시 뽑기 전에 LLM에게 보이는 본보기까지 새 판 문장으로 고치게 했는데, 그 본보기가
# 다시 뽑을 바로 그 SOP라 답을 보여 주고 뽑게 하는 것이었다 — 본보기를 이번에 다시 뽑지 않는 SOP로 바꿔 두고(reference/session4_answers.extract_prompt_update) 그 일을 뺐다(2026-12-19).
FIND, OURS, FRESH, KEEP, RETIRE = map(said, ('FIND', 'OURS', 'FRESH', 'KEEP', 'RETIRE'))


UPDATE_LEAD = '보전팀이 쿨러 매뉴얼의 새 판을 보냈습니다. 다 지우고 다시 넣지 않고, 바뀐 절에서 온 지식만 출처로 찾아 다시 뽑아 판정하고, 지난 기준은 지우지 않고 질문의 답에서만 뺍니다.'
UPDATE_READY = '4-7 실습 파일과, Codex를 쓸 수 있는 VS Code, 그리고 켜 둔 Docker Desktop이 필요합니다. 4단계에서 LLM 키를 넣습니다.'


def update_steps():
    """4-7 실습 가이드 단계 — 두 반이 같다. 실전반이 끝에 더하는 단계(retire_steps)는 실전반에만 내는 가이드에 있다(extra_guide).
    2단계의 쿼리는 Neo4j Browser에 넣는 글이라 browser=로 싣는다(녹화 도구 가이드읽기가 Browser 글로 읽는다 — run=에 넣으면 터미널 명령으로 읽힌다).
    그 결과는 Browser의 표라 글로 싣지 않고, 강사 참조 시험 guide가 그 쿼리를 랩 DB에 보내 열과 줄을 본다."""
    S, E = L.step, lambda key: shown('update', key)
    return [
        S('폴더 열고 자료 확인하기', [
            f'4-7 실습 파일의 압축을 풀면 `{UPDATE_FOLDER}` 폴더가 나옵니다. 이 폴더를 VS Code로 엽니다.',
            '다 지우고 새 판으로 다시 넣으면 앞에서 한 판정까지 다시 해야 하는데, 고쳐진 데는 몇 군데뿐입니다. 그래서 바뀐 절에서 온 지식만 출처로 찾아 다시 뽑고, 그것만 판정해서 넣습니다.',
            '`data/manuals`에는 쿨러 매뉴얼 1판부터 3판까지 있고, 문서 목록에서 3판이 사용 중입니다. `app/features`의 앞에서 만든 기능과 판정 표는 강사 판이라, 내가 만든 것과 조금 달라도 이 판으로 시작합니다.'],
          OPEN,
          side=[L.table(('`data`', '받은 자료 — 쿨러 매뉴얼의 새 판까지 든 매뉴얼(`manuals`), 고친 문서 목록, 앞에서 넣은 SOP 줄(`extracted`), 2회차 그래프(`graph`), 3회차 SOP 표'),
                        ('`app/features`', '앞에서 만든 기능과 판정 표, 그리고 이번에 Codex와 채울 바뀐 곳 찾기 쿼리'),
                        RULES, *COMMON, ('`.env.example`', 'LLM에 닿는 접속 값의 틀 — 4단계에서 씁니다'), EXTRA_LINE)],
          run=[('python run.py', E('01'))], group='준비', care=TRUST,
          tip='결과 화면이 열리고 SOP 줄 242개가 나오면 됩니다. 앞에서 판정해서 그래프에 넣은 그 줄들입니다. '
              '이 화면은 닫지 말고, 다음부터는 명령을 실행한 뒤 F5로 새로 고칩니다.'),
        S('넣어 둔 지식이 어디서 왔는지 따라가기', [
            '바뀐 절에서 온 지식을 찾으려면, 그래프의 지식마다 어느 절에서 왔는지가 적혀 있어야 합니다. 앞에서 넣을 때 붙인 근거 문장 · 절 · 판정 기록을 그래프에서 직접 봅니다.',
            '그래프 DB는 폴더마다 따로라, 이 폴더에서 처음 켜면 2회차 그래프와 앞에서 넣은 지식을 다시 넣습니다. 켠 뒤 터미널에 나온 Neo4j Browser 주소를 열고 '
            '[Connect]를 누릅니다(사용자 이름 neo4j, 비밀번호는 비워 둡니다).'],
          '그래프 DB를 켜고, Neo4j Browser에 아래 쿼리를 넣어 팬 최대 운전(SOP-COOL-11)의 지식을 따라가 보세요.',
          run=[('python run.py db', E('02'))], browser=[(TRACE_QUERY, '')], group='출처 따라가기',
          tip='지식마다 근거 문장 · 절 · 문서와 판 · 판정과 그 까닭 · 판정한 사람과 때가 한 줄에 보이면 됩니다. '
              '완료 확인 기준 줄은 회복 판정 절(HM-8.6)에서 왔다고 적혀 있습니다. 이 조치가 적힌 즉시 완화 조치 절이 아닌 다른 절입니다.'),
        S('바뀐 절에서 온 것 찾기', [
            '먼저 지난 판과 새 판을 절마다 비교해 무엇이 바뀌었는지 봅니다(미리 들어 있는 명령). 그다음 바뀐 절에서 온 지식을 그래프에서 찾는 쿼리를 Codex에게 만들게 합니다. '
            'SOP의 지식은 완료 확인 기준처럼 다른 절에서 오기도 하니, 지난 판 지식에 적어 둔 절(출처)을 보고 작업 단계든 다른 항목이든 가리지 않고 다 찾게 합니다.',
            '쿼리를 그래프 DB에 보내는 명령은 미리 들어 있어 내 터미널에서 칩니다.'],
          '두 판을 비교한 뒤 Codex 새 대화를 열고 쿼리를 부탁해, 찾는 명령을 실행하세요.',
          run=[('python run.py diff', E('03a')), ('python run.py changed', E('03b'))], asks=(FIND,), ai=1, group='바뀐 곳 찾기', care=ALLOW,
          tip='바뀐 절은 회복 판정 절 하나이고, 그 절에서 기준을 받아 온 조치 세 개의 완료 확인 기준이 걸려 나오면 됩니다. 조치 세 개가 적힌 절은 바뀌지 않았는데도 걸립니다.'),
        dict(key_step('update'), group='다시 뽑고 넣기'),      # LLM을 처음 부르는 다음 단계 바로 앞 — 앞의 명령 셋(db · diff · changed)에는 키가 필요 없다(영상의 차례와 같다, 2026-12-19)
        S('찾은 것만 새 판에서 다시 추출하기', [
            '찾은 SOP를 새 판에서 앞에서 만든 추출 기능으로 다시 뽑습니다. 바뀐 문장만 떼어 보내면 무슨 작업을 하고 나서 확인하라는 기준인지 알 수 없으니, 작업이 적힌 청크와 필요한 절을 같이 읽힙니다.',
            '다시 뽑는 명령(LLM을 부릅니다)은 미리 들어 있어 내 터미널에서 칩니다. 키가 없으면 이 명령부터는 앞 단계에 적은 차례대로 완성본 폴더에서 실행합니다.'],
          '다시 뽑는 명령을 실행하고, 바뀐 줄에 새 조건이 들어 있는지 보세요.',
          run=[('python run.py reextract', E('05'))],
          tip='다시 뽑은 세 줄에 새 조건(냉각 효율)이 들어 있으면 됩니다. 찾은 줄만 새로 뽑은 줄로 바뀌고, 나머지 줄은 지난 판 그대로 둔 채 어느 판에서 왔는지만 새 판으로 적힙니다.'),
        S('새로 뽑힌 것만 판정하고 지난 기준은 남기기', [
            '다시 뽑은 뒤에는 새로 뽑힌 줄만 볼 줄 고르기에 넘어옵니다. 근거 문장과 비교해 판정을 말하고, 지난 판정 기록은 지우지 않고 그 아래에 이어 적게 합니다.',
            '그대로 넣으면 SOP 번호가 같아 지난 판의 글을 덮어쓰는데, 지난 판 기준대로 한 일을 나중에 되짚으려면 그때 기준이 남아 있어야 합니다. 그래서 글이 바뀌는 지식은 지난 글을 남기되 질문의 답에는 안 나오게 하고, '
            '글이 그대로인 지식은 노드를 새로 만들지 않고 어느 판에서 왔는지만 새 판으로 고치게 합니다.'],
          '볼 줄을 고르고 판정을 말한 뒤, 지난 기준을 남기게 부탁하고 넣는 명령을 실행하세요.',
          run=[('python run.py pick', E('06a')), ('python run.py load', E('06b'))], asks=(FRESH, KEEP), ai=2,
          tip=['정답 보기의 첫 글은 세 줄이 모두 새 판 문장과 뜻이 같을 때의 판정입니다. 내 화면에서 「15분 동안」이 「15분 뒤」로 바뀐 것처럼 뜻이 달라진 줄이 있으면, 그 줄은 고친 내용과 함께 수정으로 말합니다.',
               '넣은 뒤 완료 확인 기준 노드(CompletionCriterion)가 11개에서 14개로 늘면 됩니다. 새 기준이 지난 기준을 덮어썼다면 개수는 그대로였을 것입니다.',
               '「멈춘 곳이 있어요」가 나오면 그래프는 넣기 전 그대로입니다. 넣는 쿼리가 틀렸을 때도, 「판정이 없는 줄」이나 「판정이 있지만 쓸 수 없는 줄」이 있을 때도 결과 화면의 멈춘 자리와 까닭을 그대로 Codex에게 붙여 왜 멈췄는지 보고 고치게 한 뒤 다시 넣습니다. 판정 표에 적힌 내용이 지금 줄의 글과 한 글자라도 다르면 그 판정은 쓰지 않습니다.']),
        S('같은 질문 다시 묻기', [
            '질문 2(팬 최대 운전을 한 뒤 무엇을 보면 완화됐다고 하나)가 이번에 바뀐 기준을 묻습니다. 답안지(`expected_answers.csv`)도 지난 판을 보고 만든 것이라, 그대로 채점하면 그래프가 새 기준으로 맞게 답해도 답안지와 다르게 나옵니다. '
            '먼저 질문 2의 답과 근거 문장을 새 판 원문으로 고치게 하고, 고친 데를 원문과 비교해 봅니다.',
            '그다음 같은 질문을 다시 물어, 새 판의 기준으로 답하는지와 지난 기준이 섞이지 않는지 답안지 옆에 놓고 봅니다.'],
          '답안지를 새 판으로 고치게 하고 3판 원문의 회복 판정 절과 [Ctrl+F]로 비교해 본 뒤, 이 명령으로 다시 물어보고 출처까지 확인하세요.',
          run=[('python run.py ask', E('07'))], asks=(OURS,), ai=1, group='확인', care=ALLOW,
          tip=['질문 2의 그래프의 답이 HM-8 3판으로, 냉각 효율 조건까지 답안지와 같은 뜻이면 됩니다.',
               '출처의 절도 봅니다. 회복 판정 절이 아닌 다른 절로 나오는 줄이 있으면, 다음 개정 때 바뀐 곳 찾기 쿼리가 그 기준을 놓칩니다. 근거 문장이 든 절이 출처로 적히게 넣는 기능을 고칩니다.',
               '**내 말로** 왜 다 지우고 다시 넣지 않았는지, 바뀐 절에서 온 지식을 무엇으로 찾았는지, 지난 기준을 왜 남겼는지, 답안지를 왜 다시 묻기 전에 고쳤는지 말해 봅니다. '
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
        run=[('python run.py load', E('08a')), ('python run.py ask', E('08b'))], asks=(RETIRE,), ai=1, group='추가 단계',
        tip=['정기 점검을 묻는 질문 4 · 5 · 6은 그래프의 답이 없고, 쿨러를 묻는 질문 1 · 2 · 3은 그대로 답하고, 정기 점검표에서 온 지식은 지워지지 않고 그래프에 남아 있으면 됩니다. '
             '답안지는 폐기 전에 만든 것이라 질문 4 · 5 · 6에도 답이 그대로 남아 있습니다. '
             '폐기를 무엇으로 표시했는지에 따라 넣은 뒤의 노드 · 관계 수는 그대로일 수도, 늘 수도 있습니다.',
             '넣을 때 「멈춘 곳이 있어요」가 나오면 그래프는 넣기 전 그대로입니다. 결과 화면의 멈춘 자리와 까닭을 그대로 Codex에게 붙여 고치게 한 뒤 다시 넣습니다.',
             '**내 말로** 폐기된 문서에서 온 것을 무엇으로 찾았는지, 지우지 않고 표시만 한 까닭과 설비 · 부품 · 고장 유형은 왜 그대로 두었는지 말해 봅니다.'])]


def build_update(folder):
    D.write(folder / 'data', 'update')
    F.write(folder / 'data/extracted/sop_rows.csv', shipped('extract_sop_rows.csv'))
    templates(folder, {**A.extract_files(), 'extract_prompt.md': A.extract_prompt_update()})      # 본보기는 이번에 다시 뽑지 않는 SOP(쿨러 핀 세척) — 까닭은 그 함수
    templates(folder, A.load_files())
    templates(folder, {'review_log.csv': shipped('review_log.csv')})
    templates(folder, UPDATE_TEMPLATES)
    rules = provided(folder, 'run_graph.py', {'actions.py': 'update_actions.py', 'load_actions.py': 'load_actions.py', 'extract_actions.py': 'extract_actions.py'},
                     'update', doc=UPDATE_DOC)
    without_add(folder / 'app/utils/load_actions.py')      # 새 설비를 더하는 add는 VS Code 2 추가 단계에만 쓴다 — 이 랩에는 두 반 모두 없다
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
    db = ' 그래프 DB에는 실습에서 넣은 지식이 들어 있어야 하니, Docker Desktop을 켜 둡니다.' if lab != 'extract' else ''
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


def without_add(path):
    """그 파일(load_actions.py를 옮긴 것)에서 add의 코드를 뺀다 — VS Code 3 랩은 두 반 모두 add를 쓰지 않는다."""
    text = path.read_text(encoding='utf-8')
    for piece in add_code():
        if text.count(piece) != 1:
            raise ValueError(f'{path}: add 코드 조각이 {text.count(piece)}번 있습니다(한 번이어야 뺄 수 있다).')
        text = text.replace(piece, '')
    F.write(path, text)


def share(lab):
    """실전반 몫(project_layout.Share) — extra/ 밖에서는 규칙 파일 끝 줄(EXTRA_RULE4)과 가이드 폴더 표의 extra 줄, VS Code 2는 추가 단계에서 8호기를
    더하는 add의 명령 설명 줄과 그 코드(load_actions.py가 app/utils/actions.py로 든다). 통합반 판은 이것을 뺀 판이다. VS Code 3은 두 반 모두 add가 없다(build_update)."""
    pieces = {'AGENTS.md': (rules_piece(lab_rules(lab), EXTRA_RULE4),), BESIDE_GUIDE: (L.row(*EXTRA_LINE),)}
    if lab == 'load':
        pieces['run.py'] = (add_line(),)
        pieces['app/utils/actions.py'] = add_code()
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
