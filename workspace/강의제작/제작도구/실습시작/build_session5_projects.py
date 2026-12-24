"""5회차 VS Code 랩 둘을 새 구조(코딩랩 K-5~K-7)로 반마다 만든다. 두 반은 공통 과정이 같고 반마다 실습 ZIP을 받는다(코딩랩 「실전반 덧붙임」 — 사용자
「공통만 공통인 것만 공통으로 하지 다른 거는 왜 똑같이 하냐고」 · 「반으로 나누셈」, 2026-12-16). 학생용 완성본은 키 없이 돈다(코딩랩 K-4).
- cause — VS Code 1 「지식 그래프와 지금 값을 읽어 원인 후보를 좁히는 에이전트 만들기」(cause-agent-lab)
- handover — VS Code 2 「앞에서 만든 에이전트가 원인 다음에 할 일까지 추천해 사람에게 넘기게 키우기」(handover-agent-lab)

    python build_session5_projects.py <cause|handover> --dest 작업/<작업 폴더>/<새 폴더> [--completed [--from <랩 폴더>] [--key-file <파일>]] [--base-graph <graph.json>]
    python build_session5_projects.py <cause|handover> --apply [--completed …] [--base-graph …]     (정본 교체 — 메인이 판을 읽고 정한 뒤 한다)

- cause에서 학생이 만드는 것(빈 파일로 둔다): app/features/tools.py(도구 함수 — 그래프 읽기 쿼리 도구 · 값을 기준과 견주는 도구) · instructions.md(지시) ·
  agent.json(걸음 한도) · expected.csv(답안지). 미리 주는 것은 배관뿐이다(코딩랩 K-3, 설계 1 · 5절): app/utils/lab_agent.py(에이전트 루프 · 실행 기록 · 답 기록
  — 이 폴더의 lab_agent.py 그대로), app/ui/agent_page.py(결과 화면 — lab_agent_page.py 그대로)와 app/ui/theme.py(모든 랩이 함께 쓰는 화면 모양 — lab_theme.py 그대로),
  app/utils/graph.py(랩 DB에 읽기 쿼리를 보내는 통로 — session5_agent/graph.py), app/utils/db.py(랩 DB 준비 — 공용 lab_db.py를 이 랩 자리로 옮긴 것),
  run.py(session5_agent/run.py에 lab_frame.UTF8_OUT을 넣은 것 — 완성본은 파일 이름이 아니라 「클래스룸의 완성본」으로 부른다, 지침 「코딩랩」 「완성본」).
- handover는 cause의 강사 마지막 판(reference/session5_agent/ — 도구 둘 · 지시 · 설정 · 답안지 세 줄)과 같은 배관 위에서 시작한다(설계 3 · 5절). 새 빈 자리는
  app/features/result_fields.json(결과의 형식) · value_limits.json(값을 쓸 기준) 둘이고, 학생은 tools.py에 판단 기능 도구 · 납기 도구를 더하고 값 도구에 거르는 기준을 넣으며
  지시 · 설정 · 답안지를 고치고, 근거를 도구 결과에서 옮기는 result.py를 새로 짓는다(배관 머리 설명의 자리). data/judge/에는 3회차 판단 기능을 생성할 때마다 3회차의 지금 판에서 그대로 옮겨 온다
  (judge_files — 3회차 파일은 고치지 않는다). 자료는 data_session5_handover.py(VS Code 1 자료를 바이트 그대로 받고 경보 둘 · 설비 상태 기록 · 납기 기록 · 아침 담당 메모를 더함).
- 자료: data_session5_agent.py — 바탕 그래프(--base-graph, 기본은 그 파일의 BASE_GRAPH)에 지식 층을 얹은 그래프, 경보 셋, 값 기록, 운전팀 메모.
  매뉴얼은 시스템 루트의 it/portal/www/samples/HM-8_cooler-fan-manual.md를 그대로 싣는다. 4회차 새 그래프가 오면 --base-graph(또는 BASE_GRAPH)만 바꾼다.
- 두 반 판(project_layout 「두 반 판」): 랩의 build(build_cause · build_handover_lab)는 실전반 판을 쓰고, 통합반 판은 그 폴더에서 실전반 몫(share — 랩 맨 위 extra/,
  규칙 파일 끝의 extra 줄, 실습 가이드 첫 단계 폴더 표의 extra 줄, cause는 추가 단계에서만 치는 python run.py add-unit — run.py 맨 위 명령 설명 줄 · 코드와
  app/utils/new_unit.py)을 뺀다(make — project_layout.to_integrated). 통합반 학생의 Codex는 run.py 맨 위 설명을 읽어 명령을 고르므로, 없는 폴더를 읽는 명령도 실전반 몫이다.
  통합반 판은 실전반 몫과 그 표식(INTEGRATED_MARKS)이 하나도 남지 않았는지(project_layout.integrated_errors), 실전반 판은 extra/가 생성기가 정한 그대로이고 extra/ 밖에
  그 자료의 표식이 없는지(extra_errors) 묶기 전에 보고, 실전반 실습 ZIP에서 실전반 몫을 뺀 것이 통합반 실습 ZIP과 바이트까지 같은지 본다(project_layout.same_zip).
  실전반 판은 v15 그대로다(그 판으로 돈 시험 · 녹화가 그대로 유효하다).
- 추가 단계 자료(data_session5_practical — 그 단계가 쓰는 입력만): 실전반 실습 ZIP 안 랩 맨 위 extra/에 두고, 받은 원자료(data/) · 학생이 채우는 곳(app/)에는 섞지 않는다
  (코딩랩 물음 5 — 공통 단계가 읽는 자리에 미리 두면 학생의 AI가 폴더 전체를 읽어 공통 단계로 새어 든다. 2회차 실전반이 data/new_unit/을 처음부터 품었다가 공통 단계에서
  Codex가 8호기 표까지 LLM에 보냈다). cause는 8호기 자료를 extra/new_unit/에 두고, 실전반 판의 python run.py add-unit(app/utils/new_unit.py)이 그것을 data/의
  경보 · 값 기록 · 그래프 뒤에 더하고 랩 DB에 다시 올린다. handover는 정비 표준 작업 한 파일(extra/task_standards.csv — 학생의 납기 도구가 추가 단계에서 그 자리를 읽는다).
  제공 코드 가운데 extra/를 읽는 것은 add-unit 하나다(load · tools · agent는 읽지 않는다 — reference/session5_guide_trials가 공통 단계에서 가짜 중계에 간 글을 잰다).
  추가 단계 자료가 정해 둔 파일(DP.FILES)뿐이고 모두 extra/ 아래인지 · add-unit이 통합반 줄 · 노드를 차례 그대로 앞에 둔 채 세 파일에 다 더하고 두 번 돌려도 같은지 ·
  강사 답안지가 가리키는 줄이 그 글을 담는지를 지을 때마다 본다(check_extra).
  그 단계의 가이드(<랩>_실전반덧붙임_guide.html — 실습 가이드의 마지막 단계 다음 번호부터)는 실전반에만 따로 낸다. 앞 판(v14까지)의 실전반 덧붙임 ZIP
  (<랩>_실전반덧붙임.zip — 실습 ZIP을 풀었던 자리에 풀던 것)은 없앴다 — --apply가 그 자리에 남은 옛 ZIP을 지운다.
- 학생이 보는 가이드는 웹 하나다(원고 제작도구/가이드/5-3 · 5-6_*.py, 지침 「가이드」) — 실습 ZIP에는 들지 않고, 목록 항목에 그 웹 번호(WEB)를 적는다.
  session5_lab_guides가 랩 폴더 옆에 쓰는 <랩>_guide.html은 녹화 단계표가 부탁 글을 찾는 옛 꼴이라 학생에게 내지 않는다(단계는 실습 흐름의 VS Code 절 단계와 같은 번호). 6회차가 부르는 build_handover는 extra/ · extra 규칙 줄 ·
  가이드를 쓰지 않는다(그 폴더는 통합반 판 handover와 같은 자료 · 배관 · 규칙 파일이다).
- 자리: --dest는 <dest>/<과정>/<랩>/ · <랩>.zip · <랩>_guide.html, 실전반 추가 단계 가이드는 <dest>/실전반/덧붙임/, 완성본은 <dest>/완성본/<과정>/.
  --apply는 과정마다 산출물/<과정>/실습/05회차/랩/에 그 과정 판을 바꿔 끼우고 두 과정 항목으로 등록하며, 실전반 추가 단계 가이드는 실전반 산출물의 덧붙임/ 자리
  (verify_packages가 보는 랩/ 밖)에 쓴다.
- 강사 참조: reference/session5_agent/ · reference/session5_handover/(그 랩 끝의 한 판), 실전반은 reference/session5_practical.py(추가 단계가 바꾸는 곳만).
  학생 폴더에는 들어가지 않고(코딩랩 K-4), 완성본에만 들어간다.
- --completed(코딩랩 K-4 — 실습 ZIP 밖의 별도 묶음): <랩>-completed.zip을 과정마다 하나, 그 과정 판 폴더에서 짓는다 — 통합반은 통합반 판(실전반 몫 없이) + 기능 파일,
  실전반은 실전반 판 + 기능 파일(추가 단계 자료는 extra/에 그대로 두어, 학생이 그 단계에서 add-unit을 친다).
  키 없이 돈다: output/model_responses/에 수업 모델의 답 기록을 실어, 학생이 키 없이 python run.py agent …를 돌리면 배관이 그 기록에서 같은 요청의 답을 꺼낸다
  (lab_agent 머리 「키가 없을 때」). 기능 파일과 답은 --from에서 받고, --from이 없으면 강사 참조를 쓴다. --from은 둘 가운데 하나다(과정마다 다르면 <폴더>/<과정>/<랩>으로 둔 그 위 폴더):
  녹화나 시험 한 바퀴를 끝낸 학생 폴더(「키 없이 도는 완성본도 녹화 답으로」 — 실행 기록이 있으면 그때 물은 것과 견줘 같은 물음의 답을 싣는다. 도구 결과의 줄 차례만 다른 것도 같은
  물음이다)이거나, 먼저 지은 완성본을 푼 폴더(답 기록을 그대로 이어 써 수업 모델에 다시 묻지 않는다 — 랩을 고친 뒤 다시 지을 때).
  돌리는 것은 키 없는 학생이 완성본에서 밟는 길 그대로다(student_path — 가이드가 완성본으로 옮기라고 하는 단계부터 끝까지, 걸음 한도를 줄이고 기준을 바꿨다 되돌리는 것까지).
  실행마다 먼저 키 없이 돌려 보고, 받아 둔 답이 없는 걸음만 --key-file(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않고 reference/fill_lab_env.sh가 .env에 채운다, 끝에 지운다)로
  수업 모델을 불러 채운다(유료 — 쓴 값을 알린다. 있는 답은 다시 묻지 않는다 — KeptFirst).
  --key-file 없이 채울 실행이 남으면 그 실행을 대며 멈춘다. 그 길이 쓴 답 기록만 남기고, 새 폴더에 ZIP을 풀어 키 없이 같은 길을 다시 돌려 걸음마다 요청 열쇠 · 받은 답 ·
  도구 상태와 결과 · 마지막 답 · 멈춘 까닭이 같고 답 기록 수가 그대로인지 본다(fresh_check). 띄운 랩 DB 컨테이너는
  docker rm -f -v로 지운다. 실행마다의 출력과 견준 결과는 <완성본 ZIP 이름>-execution.json에 남는다.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent / 'reference'))
from rehearsal_order import git_bash      # noqa: E402 — 키를 .env에 채우는 fill_lab_env.sh를 돌릴 Git Bash
import data_session2_design as DD
import data_session3 as D3
import data_session5_agent as D
import data_session5_handover as DH
import data_session5_practical as DP
import lab_frame as F
import session3_answers as A3
import lab_guide as L
import session5_lab_guides as G
from lab_package import PRIVATE, ROOT, entry, pack, register, student_files, system_root, write_zip
from project_layout import (DB_RULE, EXTRA_FOLDER, EXTRA_RULE, GUIDE as BESIDE_GUIDE, Share, errors, integrated_errors, join_rules, model_rule, rules_piece,
                            same_zip, strip_share, to_integrated, write_metadata)

HERE = Path(__file__).resolve().parent
SRC = HERE / 'session5_agent'
WORK = ROOT / '작업/검사/session5-projects'
SESSION = '온라인 05회차'
COURSES = {'통합반': dict(home=F.OUT / '통합반/실습/05회차', prefix='integrated', version='v17-lab'),
           '실전반': dict(home=F.OUT / '실전반/실습/05회차', prefix='practical', version='v16-practical')}
WEB = {'cause': {'통합반': '5-3', '실전반': '5-3-plus'}, 'handover': {'통합반': '5-6', '실전반': '5-6-plus'}}      # 랩마다 학생이 여는 웹 가이드의 번호(실전반은 추가 단계까지 이은 판)
# v17 · v16-practical(2026-12-24): 실습 ZIP에서 가이드를 뺌(웹 하나로 — 사용자 「zip안에있더나 뭐는 안에잇거나 일관성이없음」), 키 없는 학생에게 클래스룸에 없는 파일 이름
# (<랩>-completed.zip)을 대던 run.py 안내 한 줄을 「클래스룸의 완성본」으로. 여럿이 쓰는 결과 화면(agent_page.py)에
# 줄 목록 표의 칸 고침(6회차)이 함께 들어왔으나 5회차 결과에는 그 표가 없다. 그 밖의 파일은 v16 · v15와 바이트까지 같다 — 시험 · 녹화가 그대로 유효하다.
# v16(2026-12-16, 통합반만): v15에서 실전반 몫(share)을 뺀 판 — 반마다 나눔(사용자 「반으로 나누셈」, workspace 269e041d). 공통 과정의 파일은 v15와
# 바이트까지 같고, 실전반 판은 v15 그대로다.
# v15(2026-12-15): 실전반 추가 단계 자료를 덧붙임 ZIP에서 실습 ZIP 안 랩 맨 위 extra/로(사용자 「옮김 (2회차처럼)」 — 4~8회차, 작업/2026-12-15_통합3-미리세팅).
# 규칙 파일 끝에 extra 줄(project_layout.EXTRA_RULE), add-unit은 extra/new_unit/을 읽고, 정비 표준 작업은 extra/task_standards.csv. 추가 단계 부탁 글 둘에 「extra 폴더에 따로 와 있는」
# (흐름 정본), 두 실습 가이드 첫 단계의 폴더 표에 extra 한 줄, VS Code 2 8단계 셋째 부탁 「열다섯으로」 → 「열다섯 걸음으로」(숫자만 쓴 말).
# v10(2026-12-10): v9 + 판단 기능 머리말의 주변_온도가 어디서 오는지(캐비닛 온도 TS4) 밝힘 — 「설비 둘레의 온도」만 적혀 TS4를 주변 온도로 볼지 판마다 갈렸다(시험 handover v8은 못 본다며 판정 전부를 미룸)
# v14(2026-12-11): v13 + VS Code 2가 받는 VS Code 1 강사 판(reference/session5_agent/tools.py)과 VS Code 2 강사 판(완성본 · 6회차 시작본)의 글도 같은 이름으로 — 값 도구 설명 · 오류 글 「값 기록」 → 「계측값 기록」, 판단 기능 도구의 「사실」 → 「입력 데이터」(돌려주는 이름 넣은_입력_데이터 · 모은_입력_데이터 · 못_모은_입력_데이터 · 입력_데이터를_읽은_곳, result.py · 답안지 · 값을 쓸 기준 설명 · 강사 참조 시험의 기대 글도)\n# v13(2026-12-11): v12 + 학생이 읽는 제공 글을 대본 · 다듬은 부탁 글의 이름에 맞춤 — 판단 기능 머리말 · 알림의 「사실」 → 「입력 데이터」(3회차 결정의 입력 데이터, 부탁 ② · ④), 「값 기록」 → 「계측값 기록」(decide.py 주변_온도 줄 · add-unit 안내와 터미널 글, 사실표 「계측값」), 3회차를 따라 「셈」 → 「계산」(견줄 성과 표 칸 · decide.py의 칸 이름 · 순위의 「계산」 · 알림 — 3회차 session3_judge 판이 칸을 「계산」으로 바꿈). 동작은 그대로\n# v12(2026-12-10): v11 + 3회차 기능은 「판단 기능」 한 이름(judge.py 머리 · decide.py 설명 · 오류 글의 「판정 기능」을 걷음 — 사실표 「같은 말」, 3회차 빈 틀 첫 줄도 그 이름) · 강사 판 답안지의 「1위」 → 「1순위」
# v11(2026-12-10): v10 + 「맞는 답」 → 「답안지」(결과 화면 글 · 오류 한 줄 · expected.csv 머리말 · 강사 판 답안지 열 「답을 가져온 곳」 — 사실표 「같은 말」, 2 · 3회차와 같은 이름). LLM에 건네는 글은 그대로라 답 기록은 v10 것을 쓴다
# v9(2026-12-10): v8 + 배관이 결과의 형식(result_fields.json — 이름과 한 줄 설명)을 지시 뒤에 붙여 모델에 보냄(모델이 형식 파일을 읽지 못해 이름을 지어냈다 — 시험 handover v6)
# v8(2026-12-10): v7 + 배관이 답 전체를 감싼 ```json 울타리 하나를 벗겨 결과 코드에 넘김 · 결과 화면이 백틱 이름을 글자 모양으로, 형식 칸의 목록 값을 항목마다 한 줄로 그림(시험 v8 · handover v5)
# v7(2026-12-10): v6 + 배관이 도구가 돌려준 날짜 · 시각을 ISO 글로 바꿔 넘김(Codex가 datetime을 그대로 돌려줘 값 도구가 막힌 판 — 시험 v7)
# v6(2026-12-10): v5 + 빈 tools.py 머리말이 배관이 읽는 설명 글 꼴(맨 앞 설명 · Args: 인자마다 한 줄)을 직접 적음 — 가리키기만 하자 Codex가 Args 없이 써서 tools에서 멈춘 판(시험 v6)
# v5(2026-12-10): v4 + 결과 화면이 모델 결론의 마크다운 표 · 번호 목록을 표 · 번호 목록으로 그림(막대가 글로 남던 것), 결론 칸 6 · 맞는 답 칸 4
# v4(2026-12-10): v3 + 적대 검토(판정/랩검토_v2.json) 고침 — 시각은 시간대까지 · 그래프 통로의 읽기 · 쓰기는 도구가 정함 · 조치 방법 일곱의 단계를 매뉴얼에서 · 아침 담당 메모 · LLM 이름 · 조사 · 완성본은 도구 오류 실행을 싣지 않음
# v3(2026-12-10): 실전반 = 통합반 실습 ZIP + 덧붙임 ZIP(새 파일만 — v1의 실전반 판은 8호기 자료를 처음부터 data/new_unit/에 품었고, v2는 덧붙임이 data/ 파일을
# 바꿔 넣었다), add-unit은 두 반 공통 코드(new_unit/이 없으면 멈춤), 배관 답 기록 · 키 없는 완성본
# 실전반에만 내는 추가 단계 가이드의 이름 꼬리(<랩>_실전반덧붙임_guide.html)와 그 자리(랩/ 옆 실전반/실습/05회차/덧붙임/) — 6 · 8회차 생성기가 이 두 값을 함께 쓴다.
ADDON = '_실전반덧붙임'
ADDON_DIR = '덧붙임'
COMPLETED_DIR = '완성본'      # 완성본 ZIP 자리 — 랩/ 옆(<과정>/실습/05회차/완성본/)
# 규칙 파일의 모델 줄 — 공용 project_layout.model_rule과 같은 뜻이고 「그 LLM에」 한 낱말만 다르다. 이 판으로 시험 · 녹화를 마쳐 학생 ZIP의 바이트를 바꾸지 않으려고 그대로 둔다
# 두 반 공통 랩별 줄(통합반 판 · 6회차가 부르는 build_handover는 이것만)
RULES = DB_RULE + '\n' + ('- LLM을 부르는 명령(`python run.py agent`)은 사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력과 '
                           '`output/`의 결과로 확인한다. AI의 실행 환경에서는 그 LLM에 닿지 못한다.')
# 실전반 판의 규칙 파일 줄 — 공통 줄 끝에 extra 줄(추가 단계 자료의 자리)을 붙인다. 그 줄은 실전반 몫이다(share — 통합반 판에서는 뺀다).
PRACTICAL_RULES = join_rules(RULES, EXTRA_RULE)
if DP.EXTRA != EXTRA_FOLDER + '/':
    raise ValueError(f'data_session5_practical.EXTRA({DP.EXTRA})가 project_layout.EXTRA_FOLDER({EXTRA_FOLDER}/)와 다릅니다.')
# .env.example — 값 줄은 lab_frame.ENV_EXAMPLE 한 곳 그대로, 맨 윗줄 안내만 이 랩 것(2회차 session2_design_lab.ENV_HEAD와 같은 꼴). 공용 윗줄 「주소와 모델 이름은
# 그대로 둡니다」는 자기 키를 쓰는 학생(그 키를 준 곳의 주소 · 모델 이름으로 바꿔야 돈다 — 코딩랩 K-3 「.env만 바꿔 돈다」)과 어긋난다.
ENV_HEAD = (f'# 이 파일을 복사해 이름을 .env로 바꾸면 에이전트가 LLM의 접속 주소 · 키 · 모델 이름을 여기서 읽습니다. 키는 {F.ENV_KEY}= 뒤에 넣고, '
            '남에게 보이거나 어디에 올리지 않습니다. 따로 쓰는 키를 넣으면 그 키를 준 곳의 접속 주소와 모델 이름으로 함께 바꿉니다.')


def env_example():
    head, rest = F.ENV_EXAMPLE.split('\n', 1)
    if not head.startswith('#'):
        raise ValueError('lab_frame.ENV_EXAMPLE의 맨 윗줄이 안내 줄(#)이 아닙니다 — 이 랩의 안내 줄로 바꿀 자리를 찾지 못했습니다.')
    return ENV_HEAD + '\n' + rest

# 빈 파일 — 맨 윗줄에 무엇이 들어가는지 한 줄(코딩랩 K-5). 값 · 선택 · 해결 로직은 적지 않는다(K-4).
BLANKS = {
    'tools.py': ('"""에이전트가 쓸 도구 — 이 파일의 공개 함수 하나가 도구 하나다(함수 이름 = 도구 이름, 인자 = 넣을 값 — 인자마다 「name: str」처럼 타입 힌트를 붙인다).\n'
                 '함수 바로 아래 설명 글은 실행 코드가 읽어 LLM에게 보내는 도구 설명이다 — 맨 앞에 언제 쓰는 도구인지 쓰고, 그 아래 「Args:」 줄 뒤에\n'
                 '인자마다 「인자 이름: 뜻」을 한 줄씩 쓴다(꼴은 app/utils/lab_agent.py 맨 위 설명). 그래프 DB에 쿼리를 보내는 통로는 app/utils/graph.py에 있다.\n"""\n'),
    'instructions.md': '<!-- 에이전트가 매번 받는 지시를 적는 곳 — 이 주석 줄은 LLM에게 보내지 않는다 -->\n',
    'agent.json': '{"_": "에이전트 설정 — max_turns = 한 경보에서 LLM을 부르는 횟수의 한도(걸음 한도)", "max_turns": null}\n',
    'expected.csv': '# 답안지 — 경보마다 에이전트가 넘겼어야 할 답 한 줄. 첫 열은 경보 번호(data/alarms.csv의 alarm_id)이고, 그 뒤 열은 무엇을 적을지 정해 쓴다\n',
}
# 새 빈 자리는 둘이다(흐름 VS Code 2 ② — 결과의 형식 · 값을 쓸 기준). 근거를 채우는 app/features/result.py는 빈 파일로 두지 않는다 — 배관은 그 파일이 있으면
# make_result를 부르므로 빈 파일이 있으면 ⑧ 전에 돌린 agent가 멈추고, 없으면 결과의 형식 없이 VS Code 1처럼 돈다. ⑧에서 Codex가 배관 머리 설명(app/utils/lab_agent.py)의 자리에 만든다.
HANDOVER_BLANKS = {
    'result_fields.json': '{"_": "결과의 형식 — 경보마다 에이전트가 낼 결과에 담을 것을 \\"이름\\": \\"거기에 적는 것 한 줄\\"로 적는다(_로 시작하는 이름은 메모)"}\n',
    'value_limits.json': '{"_": "값을 쓸 기준 — 값 도구가 읽어 믿을 수 없는 값을 거르는 숫자를 적는다(_로 시작하는 이름은 메모)"}\n',
}
# 공용 lab_db.py를 이 랩 자리(app/utils/db.py)와 이 랩 명령으로 옮긴다 — 바꿀 글이 원본에 정해진 수만큼 있어야 한다(원본이 바뀌면 여기서 멈춘다)
DB_RENAMES = [
    ('HERE=Path(__file__).resolve().parent\n', 'HERE=Path(__file__).resolve().parents[2]\n', 1),
    ('python lab_db.py 를 다시 실행하세요.', 'python run.py load를 다시 실행합니다.', 1),
    ('새 DB는 비어 있으니, 저장해 둔 적재 · 수정 파일을 같은 순서로 다시 실행하세요.', '새 DB에 그래프를 이어서 올립니다.', 1),
    ("if renewed:print('새로 만든 랩 DB라 비어 있습니다. 적재부터 다시 실행하세요.')", "if renewed:print('새로 만든 랩 DB라 비어 있어 그래프를 이어서 올립니다.')", 1),
]
# 강사 참조 답안지의 근거 줄이 가리키는 메모 줄에 있어야 하는 글 — 메모를 고치면 여기서 멈춰 답안지의 줄 번호를 함께 고치게 한다
MEMO_LINES = {6: '핀 사이에 먼지와 기름때', 7: '팬은 소리와 떨림이 평소와 같았다', 11: '팬 벨트가 늘어나', 16: '팬 진동 센서(VS1) 선이'}
MANUAL_LINES = {38: '핀 오염을 1순위 원인으로'}
# handover 강사 답안지가 가리키는 줄(아침 담당 메모 · 판단 기능의 결정표 · 납기 기록 · 매뉴얼)
MORNING_LINES = {5: '무엇 때문인지부터', 6: '언제 잰 값인지와 함께', 7: '하나를 먼저 추천', 8: '왜 그것을 고르지 않았는지', 9: '납기가 얼마나 남았는지',
                 10: '제가 승인하고', 11: '믿을 수 없는 값이 있었으면', 13: '그 값으로 원인을 정하지 마세요'}
RULE_LINES = {2: '지금 해도 되나,1,', 5: '불리한 점은 없나,1,', 6: '지금 해도 되나,4,'}
ORDER_LINES = {10: 'MO-1123-07,HYD-01,'}
HANDOVER_MANUAL_LINES = {34: '핀 오염으로 판정한다', 67: '경보 해제에 실패할 수 있으므로'}
# 실전반 강사 답안지(reference/session5_practical.py)가 가리키는 줄 — cause는 8호기 메모 · HX-45, handover는 근본 조치 절 · 정비 표준 작업 · 틈의 앞뒤 오더
EXTRA_LINES = {
    'cause': [(DP.MEMO_FILE, {6: '밸브는 끝까지 열려', 7: '스트레이너 망에'}),
              (DP.HX_FILE, {20: '12 L/min 미만이면 유량 부족으로', 21: '정상인데 출구 유온 TS2가 52 ℃를 넘으면'})],
    'handover': [('data/manuals/hm8_manual.md', {70: '승인은 설비보전팀장이 한다', 72: 'SOP-COOL-14 쿨러 핀 세척'}),
                 (DP.TASKS_FILE, {2: 'HYD-01,SOP-COOL-14,쿨러 핀 세척,3'}),
                 ('data/business/orders.csv', {10: 'MO-1123-07,HYD-01,', 14: 'MO-1124-02,HYD-01,', 15: 'MO-1124-05,HYD-01,'})],
}


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def renamed(text, pairs, source):
    for old, new, times in pairs:
        if text.count(old) != times:
            raise ValueError(f'{source}: 바꿀 글이 {text.count(old)}번 나옵니다(정해 둔 수 {times}) — {old!r}')
        text = text.replace(old, new)
    return text


def db_source():
    text = (HERE / 'lab_db.py').read_text(encoding='utf-8')
    text = renamed(text, DB_RENAMES, 'lab_db.py')
    if '랩_연결.json' not in text:
        raise ValueError('lab_db.py: 연결 파일 이름(랩_연결.json)이 없습니다 — 원본이 바뀌었으면 이 생성기의 바꿈을 다시 봅니다.')
    return text.replace('랩_연결.json', '.lab_connection.json')


def run_source(title_pairs=()):
    """랩의 run.py — 출력 글자표 줄(lab_frame.UTF8_OUT)을 넣는다."""
    return renamed((SRC / 'run.py').read_text(encoding='utf-8'),
                   [('# @UTF8_OUT@\n', F.UTF8_OUT, 1), *title_pairs], 'session5_agent/run.py')


def check_lines(name, text, table, owner):
    lines = text.split('\n')
    for no, needle in table.items():
        if no > len(lines) or needle not in lines[no - 1]:
            raise ValueError(f'{name}:{no}에 「{needle}」가 없습니다 — {owner}의 근거 줄 번호를 함께 고칩니다.')


def check_reference(data):
    """강사 참조 답안지가 가리키는 메모 · 매뉴얼 줄이 그 글을 담고 있는가."""
    check_lines('data/notes/operations_memo.md', data['notes/operations_memo.md'], MEMO_LINES, 'reference/session5_agent/expected.csv')
    check_lines('data/manuals/hm8_manual.md', data['manuals/hm8_manual.md'], MANUAL_LINES, 'reference/session5_agent/expected.csv')


def new_unit_module():
    """미리 주는 새 설비 자료 더하기(session5_agent/new_unit.py) — 생성할 때 add-unit이 더할 결과를 미리 따져 보는 데 쓴다."""
    spec = importlib.util.spec_from_file_location('session5_new_unit', SRC / 'new_unit.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_extra(key, data, extra):
    """추가 단계 자료(랩 폴더 기준 경로 → 글)가 그 단계의 입력만 담는가. 파일은 정해 둔 것(DP.FILES)과 같고 모두 랩 맨 위 extra/ 아래여야 한다 —
    data/ · app/의 파일을 바꿔 넣거나 그 자리에 두면 공통 단계에서 정한 것이 흔들리거나 공통 단계로 새어 든다. cause는 add-unit이 extra/new_unit/을 data/의 세 파일에
    다 더하고, 더한 결과가 통합반 줄(그래프는 노드 · 관계)을 차례 그대로 앞에 두며, 한 번 더 돌리면 더할 것이 없는지 본다. 실전반 강사 답안지가 가리키는 줄도 본다."""
    if sorted(extra) != sorted(DP.FILES[key]):
        raise ValueError(f'추가 단계 자료 {key}의 파일이 정해 둔 것과 다릅니다 — 받은 {sorted(extra)} · 정해 둔 것 {DP.FILES[key]}')
    outside = sorted(n for n in extra if not n.startswith(EXTRA_FOLDER + '/'))
    if outside:
        raise ValueError(f'추가 단계 자료 {key}의 {outside}이 랩 맨 위 {EXTRA_FOLDER}/ 밖입니다 — 그 단계의 자료는 {EXTRA_FOLDER}/에만 둡니다(코딩랩 물음 5).')
    merged = {'data/' + k: v for k, v in data.items()} | extra
    if key == 'cause':
        unit = new_unit_module()
        have = {target: merged[target] for target in unit.TARGETS.values()}
        new = {name: extra[f'{unit.FOLDER}/{name}'] for name in unit.TARGETS}
        out, _ = unit.plan(have, new)
        if sorted(out) != sorted(unit.TARGETS.values()):
            raise ValueError(f'add-unit이 더할 파일이 {sorted(out)}입니다 — 세 파일 모두에 더해야 합니다.')
        a, b = json.loads(have['data/model/graph.json']), json.loads(out['data/model/graph.json'])
        if b['nodes'][:len(a['nodes'])] != a['nodes'] or b['rels'][:len(a['rels'])] != a['rels'] or \
                not all(out[t].startswith(have[t]) for t in ('data/alarms.csv', 'data/timeseries/values.csv')):
            raise ValueError('add-unit이 더한 결과에 통합반 줄 · 노드 · 관계가 차례 그대로 앞에 남지 않습니다.')
        if unit.plan(out, new)[0]:
            raise ValueError('add-unit을 한 번 더 돌리면 또 더합니다 — 두 번 돌려도 같아야 합니다.')
    for name, table in EXTRA_LINES[key]:
        check_lines(name, merged[name], table, 'reference/session5_practical.py')


def write_extra(folder, extra):
    """추가 단계 자료를 랩 맨 위 extra/에 쓴다(check_extra를 지난 것)."""
    for rel, text in extra.items():
        write(Path(folder) / rel, text)


def extra_errors(folder, key, extra):
    """지은 랩 폴더의 extra/가 생성기가 정한 그대로인가, 그 자료의 표식(DP.MARKS)이 extra/ 밖(받은 원자료 · 앱 · 규칙 · 랩 폴더 옆 실습 가이드)에 새어 있지 않은가
    → 걸린 것 목록. 3회차 build_session3_projects.extra_errors와 같은 검사를 5회차 자료로 한다."""
    folder, root = Path(folder), EXTRA_FOLDER + '/'
    want = {path: text.encode('utf-8') for path, text in extra.items()}
    if not want or any(not path.startswith(root) for path in want):
        return [f'{folder.name}: 추가 단계 자료의 경로가 비었거나 {root} 밖입니다: {sorted(want)}']
    files = {p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}
    got = {path: data for path, data in files.items() if path.startswith(root)}
    out = [f'{folder.name}/{path}: extra/에 {"없음" if path not in got else "생성기가 정한 것과 다름"}' for path in sorted(want) if got.get(path) != want[path]]
    out += [f'{folder.name}/{path}: 생성기가 정하지 않은 파일이 extra/에 있음' for path in sorted(set(got) - set(want))]
    marks = DP.MARKS[key]
    if not all(any(mark.encode('utf-8') in data for data in want.values()) for mark in marks):
        out.append(f'{folder.name}: 표식 {marks}이 extra/ 자료에 없습니다 — 자료가 바뀌었으면 data_session5_practical.MARKS를 다시 고릅니다(표식이 없으면 새어 듦을 재지 못한다).')
    guide = F.guide_path(folder)
    outside = {**{path: data for path, data in files.items() if not path.startswith(root)}, **({guide.name: guide.read_bytes()} if guide.is_file() else {})}
    for mark in marks:
        out += [f'{path}: extra/에만 둘 「{mark}」가 extra/ 밖에 있음' for path, data in sorted(outside.items()) if mark.encode('utf-8') in data]
    return out


def common(folder, data, blanks, run_text):
    """두 랩이 같이 쓰는 배관과 규칙 파일을 쓴다."""
    for name, text in data.items():
        write(folder / 'data' / name, text)
    for name, text in blanks.items():
        write(folder / 'app/features' / name, text)
    write(folder / 'app/utils/lab_agent.py', (HERE / 'lab_agent.py').read_text(encoding='utf-8'))
    write(folder / 'app/ui/agent_page.py', (HERE / 'lab_agent_page.py').read_text(encoding='utf-8'))
    write(folder / 'app/ui/theme.py', (HERE / 'lab_theme.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/graph.py', (SRC / 'graph.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/db.py', db_source())
    write(folder / 'run.py', run_text)
    write(folder / '.env.example', env_example())


def build_cause(folder, base_graph):
    """VS Code 1 실전반 판 학생 랩 폴더 하나를 folder에 쓴다(추가 단계 자료는 맨 위 extra/에, add-unit까지) → (폴더, data/ 아래 {상대 경로: 글},
    추가 단계 자료 {랩 폴더 기준 경로: 글}). 통합반 판은 이 폴더에서 share('cause')를 뺀다(make)."""
    folder = Path(folder)
    manual = (system_root() / D.MANUAL).read_text(encoding='utf-8')
    data = D.files(manual, base_graph)
    check_reference(data)
    extra = DP.cause_extra(data)
    check_extra('cause', data, extra)
    common(folder, data, BLANKS, run_source(ADD_UNIT_RUN))
    write(folder / 'app/utils/new_unit.py', (SRC / 'new_unit.py').read_text(encoding='utf-8'))      # add-unit은 실전반 몫(share — extra/new_unit/을 읽는다)
    write_extra(folder, extra)
    write_metadata(folder, LABS['cause']['title'], '', extra_rules=PRACTICAL_RULES, readme_file=False)
    return folder, data, extra


# ───────────── handover — 3회차 판단 기능을 그 자리에서 옮겨 온다 ─────────────
S3 = HERE / 'session3_judge'
SHARED3 = HERE / 'session3_shared'
SRC2 = HERE / 'session5_handover'


def session3_reference():
    """3회차 06 판단 기능의 강사 판(reference/session3_judge_answer.py) — 판단 기능 몸통 JUDGE · 인터록 규칙 · 견줄 성과 표."""
    spec = importlib.util.spec_from_file_location('session3_judge_answer', HERE / 'reference/session3_judge_answer.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def judge_source(ref):
    """judge.py — 3회차 빈 판단 기능의 머리(받는 것 · 내는 것)에 3회차 강사 판의 몸통을 얹은 것(3회차 06을 마친 판단 기능의 꼴)."""
    blank = (S3 / 'judge_blank.py').read_text(encoding='utf-8')
    head = blank[:blank.index('"""', 3) + 3]
    head = renamed(head, [('판단 기능 — 조치 하나를 결정표로 판정한다. Codex와 함께 채운다.',
                           '판단 기능 — 조치 하나를 결정표로 판정한다. 3회차에 Codex와 함께 채운 것이고, 이 폴더의 decide.py가 조치마다 부른다. 고치지 않는다.', 1),
                          ('받는 것(run.py가 넘긴다)', '받는 것(decide.py가 넘긴다)', 1)], 'session3_judge/judge_blank.py')
    body = ref.JUDGE
    first = body.split('\n', 1)
    if not (first[0].startswith('"""') and first[0].endswith('"""') and len(first[0]) > 6):
        raise ValueError('reference/session3_judge_answer.JUDGE의 첫 줄이 한 줄짜리 설명 글이 아닙니다 — 판단 기능 몸통을 떼어 낼 자리가 바뀌었으면 judge_source를 다시 봅니다.')
    return head + '\n' + first[1]


# 이 랩에 없는 「업무 값」 표(business_values.csv)를 가리키는 설명과, 그 표가 있어야 세는 계산 둘을 money.py에서 걷어낸다 — 2026-12-17 리허설에서 Codex가
# 「그 표가 없어 추천을 다 정할 수 없다」고 답했다. 3회차 파일은 그대로 둔다.
MONEY_PAIRS = [
    ('1단위에 몇 원으로 볼지는 app/features/compare_measures.csv가 정한다', '1단위에 몇 원으로 볼지는 같은 폴더의 compare_measures.csv가 정한다', 1),
    ('- 못_만든_개수(개, 잃는 것): 부하를 낮추면 야간 정비 시간까지 시간당 생산량 × (1 − 새 부하 ÷ 지금 부하) × 남은 시간, 설비를 세우면 시간당 생산량 × 세우는 시간.\n'
     '  개수는 개 단위로 반올림한다.\n- 설비_복구_시간(시간, 잃는 것): 설비를 세우는 조치면 세워 두는 시간(업무 값의 핀_세척_정지_시간), 아니면 0\n'
     '- 정비_작업비(원, 잃는 것): 업무 값의 핀_세척_작업비 — 완화 조치를 골라도 원인(핀 오염)은 남아 쿨러 핀 세척을 정비 요청으로 하므로 어느 후보에나 센다\n',
     '- 못_만든_개수(개, 잃는 것): 부하를 낮추면 시간당 생산량 × (1 − 새 부하 ÷ 지금 부하) × 남은 시간. 개 단위로 반올림한다.\n'
     '  설비를 세우는 조치(핀 세척 같은 정비)는 몇 시간 세우는지를 받지 않으므로 세지 않고 멈춘다 — 이 판단 기능은 유온부터 낮추는 완화 조치끼리 견준다.\n', 1),
    ('환산값 칸에는 원 단위 수를 적거나, 업무 값(business_values.csv)의 항목 이름과 수를 + − × ÷ 와 괄호로 이은 계산식을 적는다\n(계산식은 판단하는 경보의 업무 값으로 계산해 원 단위로 반올림한다).',
     '환산값 칸에는 원 단위 수를 적거나, 시간당_생산량과 수를 + − × ÷ 와 괄호로 이은 계산식을 적는다(원 단위로 반올림한다).', 1),
    ("'설비_복구_시간': ('시간', True), '정비_작업비': ('원', True), ", '', 1),
    ('환산값의 계산식 글 → 수. 업무 값 이름과 수를', '환산값의 계산식 글 → 수. values의 이름과 수를', 1),
    ('업무 값(business_values.csv)에 없는 항목 이름입니다: 「{node.id}」 — 있는 항목:', '환산값 계산식에 쓸 수 없는 이름입니다: 「{node.id}」 — 쓸 수 있는 이름:', 1),
    ('수도 아니고, 업무 값 이름과 수를', '수도 아니고, 쓸 수 있는 이름과 수를', 2),
    ("        return values['시간당_생산량'] * values['핀_세척_정지_시간']\n",
     "        raise ValueError('설비를 세우는 조치는 몇 시간 세우는지를 받지 않아 견주지 않습니다 — 완화 조치만 넣습니다')\n", 1),
    ("    if calc == '설비_복구_시간':\n        return values['핀_세척_정지_시간'] if settings[sop]['설비_정지'] == '예' else 0\n    if calc == '정비_작업비':\n        return values['핀_세척_작업비']\n", '', 1),
]


def judge_files():
    """data/judge/ — 3회차 판단 기능(judge.py · 예상 유온 계산 · 원 환산 계산 · 표 읽기)과 그 표. 생성할 때마다 3회차의 지금 판에서 읽는다.
    표는 3회차 강사의 마지막 판: 05의 결정표(session3_answers) + 06에서 더한 인터록 규칙과 결정의 입력 데이터(예상_유온) + 06 견줄 성과 표 + 조치별 설정 + 센서 한계."""
    ref = session3_reference()
    tables = A3.tables()
    decisions = renamed(tables['decisions.csv'], [('운전_모드|조치_종류,', '운전_모드|조치_종류|예상_유온,', 1)], 'session3_answers decisions.csv')
    rules = tables['rules.csv'] + D3.csv_text(['x'] * 6, [ref.INTERLOCK_RULE]).split('\n', 1)[1]
    measures = D3.csv_text(['성과', 'BSC_관점', '계산', '환산값', '까닭'], ref.MEASURES)
    forecast = renamed((S3 / 'forecast.py').read_text(encoding='utf-8'),
                       [("ROOT / 'data' / 'action_settings.csv'", "Path(__file__).resolve().parent / 'action_settings.csv'", 1),
                        ('"""data/action_settings.csv →', '"""같은 폴더의 action_settings.csv →', 1)], 'session3_judge/forecast.py')
    money = renamed((S3 / 'money.py').read_text(encoding='utf-8'),
                    [("ROOT / 'data' / 'plant' / 'sensors.csv'", "Path(__file__).resolve().parent / 'sensors.csv'", 1), *MONEY_PAIRS], 'session3_judge/money.py')
    return {'judge/decide.py': (SRC2 / 'decide.py').read_text(encoding='utf-8'),
            'judge/judge.py': judge_source(ref),
            'judge/forecast.py': forecast,
            'judge/money.py': money,
            'judge/tables.py': (SHARED3 / 'tables.py').read_text(encoding='utf-8'),
            'judge/decisions.csv': decisions,
            'judge/rules.csv': rules,
            'judge/compare_measures.csv': measures,
            'judge/action_settings.csv': D3.csv_text(D3.SETTINGS_COLS, D3.SETTINGS),
            'judge/sensors.csv': DD.texts()['sensors.csv']}

# VS Code 1 강사 마지막 판을 받아 시작한다 — 그 파일 머리의 「완성본」 말만 이 랩의 말로 바꾼다(바꿀 글이 꼭 한 번 있어야 한다)
START_FROM_CAUSE = {
    'tools.py': [('원인 후보를 좁히는 에이전트의 완성본 한 판.', '원인 후보를 좁히는 에이전트의 도구 — 이 랩은 이 판에서 시작한다.', 1)],
    'instructions.md': [('원인 후보를 좁히는 에이전트의 완성본 한 판', '원인 후보를 좁히는 에이전트의 지시 — 이 랩은 이 판에서 시작한다', 1)],
    'agent.json': [], 'expected.csv': [],
}

ADD_UNIT_FN = '''

def add_unit():
    """추가 단계의 새 설비 자료(이 폴더 맨 위 extra/new_unit/)를 경보 · 계측값 기록 · 그래프 파일 뒤에 더하고(이미 더했으면 그대로 둔다) 그래프를 랩 DB에 다시 올린다."""
    try:
        said = new_unit.merge(ROOT)
    except (new_unit.Stop, OSError, ValueError, KeyError) as exc:
        print(f'새 설비 자료를 더하지 못했습니다 — {exc}')
        return 1
    print(f'새 설비 자료를 더했습니다 — {said}' if said else '새 설비 자료는 이미 더해 두었습니다 — 파일은 그대로 두고 그래프를 랩 DB에 다시 올립니다.')
    return load()
'''
# VS Code 1 실전반 판 run.py에 add-unit을 더한다(extra/new_unit/을 읽는다 — 그 폴더가 없으면 멈춘다). 바꿈마다 한 자리에 글을 끼우기만 해서, 끼운 글이 곧 실전반 몫의
# run.py 조각이다(add_unit_pieces — 통합반 판 run.py는 그 조각을 뺀 것, 곧 add-unit을 넣기 전 run.py). VS Code 2는 새 설비를 받지 않아 두지 않는다.
ADD_UNIT_RUN = [
    ('(처음 한 번, 랩 DB를 새로 만들었을 때도)\n',
     '(처음 한 번, 랩 DB를 새로 만들었을 때도)\n'
     '    python run.py add-unit                         추가 단계에서 쓴다 — 맨 위 extra/new_unit/의 새 설비 자료를 경보 · 계측값 기록 · 그래프 파일 뒤에 더하고\n'
     '                                                   랩 DB에 다시 올린다(이미 더했으면 파일은 그대로 둔다)\n', 1),
    ('랩 DB 준비는 app/utils/db.py가 한다.', '랩 DB 준비는 app/utils/db.py, 새 설비 자료 더하기는 app/utils/new_unit.py가 한다.', 1),
    ('from app.utils import db, graph, lab_agent\n', 'from app.utils import db, graph, lab_agent, new_unit\n', 1),
    ("\n\nif __name__ == '__main__':\n", ADD_UNIT_FN + "\n\nif __name__ == '__main__':\n", 1),
    ("{'load': ('랩 DB를 켜고 그래프를 올린다', load)}", "{'load': ('랩 DB를 켜고 그래프를 올린다', load), 'add-unit': ('새 설비 자료를 더하고 그래프를 다시 올린다', add_unit)}", 1),
]
HANDOVER_RUN = [('원인 후보를 좁히는 에이전트 만들기 — 실행 파일', '「그래서 무엇을 하나」까지 넘기는 에이전트 만들기 — 실행 파일', 1)]


def handover_blanks():
    """handover의 app/features — VS Code 1 강사 마지막 판(바이트 그대로, 머리의 「완성본」 말만 바꿈)과 새 빈 자리 셋."""
    out = {name: renamed((HERE / 'reference/session5_agent' / name).read_text(encoding='utf-8'), pairs, f'reference/session5_agent/{name}')
           for name, pairs in START_FROM_CAUSE.items()}
    return out | HANDOVER_BLANKS


def check_handover_reference(data):
    check_lines('data/notes/morning_memo.md', data['notes/morning_memo.md'], MORNING_LINES, 'reference/session5_handover/expected.csv')
    check_lines('data/judge/rules.csv', data['judge/rules.csv'], RULE_LINES, 'reference/session5_handover/expected.csv')
    check_lines('data/business/orders.csv', data['business/orders.csv'], ORDER_LINES, 'reference/session5_handover/expected.csv')
    check_lines('data/manuals/hm8_manual.md', data['manuals/hm8_manual.md'], HANDOVER_MANUAL_LINES, 'reference/session5_handover/expected.csv')

def handover_folder(folder, base_graph, rules):
    """VS Code 2 랩 폴더의 몫(자료 · 배관 · 규칙 파일)을 folder에 쓴다 → (폴더, data/ 아래 {상대 경로: 글}, 추가 단계 자료 {랩 폴더 기준 경로: 글} — 쓰지는 않는다)."""
    folder = Path(folder)
    manual = (system_root() / D.MANUAL).read_text(encoding='utf-8')
    data = DH.files(manual, base_graph) | judge_files()
    check_reference(data)
    check_handover_reference(data)
    extra = DP.handover_extra(data)
    check_extra('handover', data, extra)
    common(folder, data, handover_blanks(), run_source(HANDOVER_RUN))
    write_metadata(folder, LABS['handover']['title'], '', extra_rules=rules, readme_file=False)
    return folder, data, extra


def build_handover(folder, base_graph):
    """VS Code 2 랩의 자료와 배관을 folder에 쓴다 → (폴더, data/ 아래 {상대 경로: 글}, 추가 단계 자료 {랩 폴더 기준 경로: 글}). 6회차 생성기가 그 랩의 바탕으로 부른다 —
    extra/와 extra 규칙 줄은 쓰지 않는다(5회차 학생 폴더는 build_handover_lab — 그 통합반 판의 랩 폴더가 이것과 같다)."""
    return handover_folder(folder, base_graph, RULES)


def build_handover_lab(folder, base_graph):
    """VS Code 2 실전반 판 학생 랩 폴더 하나를 folder에 쓴다(추가 단계 자료는 맨 위 extra/에, 규칙 파일 끝에 extra 줄) → build_handover와 같은 꼴.
    통합반 판은 이 폴더에서 share('handover')를 뺀다(make)."""
    folder, data, extra = handover_folder(folder, base_graph, PRACTICAL_RULES)
    write_extra(folder, extra)
    return folder, data, extra


LABS = {
    'cause': dict(name='cause-agent-lab', id='integrated-05-cause-agent', title='지식 그래프와 지금 값을 읽어 원인 후보를 좁히는 에이전트 만들기',
                  build=build_cause, ref=HERE / 'reference/session5_agent', reference=('tools.py', 'instructions.md', 'agent.json', 'expected.csv'),
                  tools=['run_graph_query', 'compare_evidence']),
    'handover': dict(name='handover-agent-lab', id='integrated-05-handover-agent', title='앞에서 만든 에이전트가 원인 다음에 할 일까지 추천해 사람에게 넘기게 키우기',
                     build=build_handover_lab, ref=HERE / 'reference/session5_handover',
                     reference=('tools.py', 'instructions.md', 'agent.json', 'expected.csv', 'result_fields.json', 'value_limits.json', 'result.py'),
                     tools=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines']),
}


def student_path(key, course, value_tool):
    """키 없는 학생이 완성본에서 밟는 길 — 가이드가 완성본으로 옮기라고 하는 단계(session5_lab_guides.MOVE)부터 끝까지, 시키는 차례 그대로다.
    [('run', agent 뒤에 치는 글) | ('turns', 걸음 한도) | ('cypher', 그래프를 바꾸는 쿼리) | ('lab', 그 밖의 명령), …]. 경보 번호 'all'은 그때 data/alarms.csv에 있는 경보 하나하나로 푼다.
    완성본의 답 기록은 이 길을 통째로 돌려 본 것만 싣는다 — 같은 agent 1이라도 기준을 60으로 바꾼 뒤에는 LLM에 가는 글이 달라, 마지막 실행의 답만 실으면 학생이 그 단계에서 멈춘다."""
    if key == 'handover':
        return [('run', ['all'])]
    path = [('run', ['all']), ('turns', 3), ('run', ['1']), ('turns', 10), ('cypher', G.LOWER), ('run', ['1']), ('lab', 'load'), ('run', ['1']),
            ('run', ['1', '--without', value_tool]), ('run', ['--asset', 'HYD-01', '--at', G.AT])]
    return path + ([('lab', 'add-unit'), ('run', ['6']), ('run', ['all'])] if course == '실전반' else [])


# ───────────── 두 반 판 — 통합반 판 = 실전반 판 − 실전반 몫(project_layout 「두 반 판」) ─────────────
def add_unit_pieces():
    """run.py에서 add-unit의 몫 — ADD_UNIT_RUN의 바꿈마다 끼운 글(차례대로). 바꿈이 한 자리에 글을 끼운 꼴이 아니거나, 조각을 다 뺀 run.py가
    add-unit을 넣기 전 run.py와 다르면 멈춘다(통합반 판 run.py에 add-unit의 글이 반쯤 남지 않게)."""
    pieces = []
    for old, new, _ in ADD_UNIT_RUN:
        i = len(os.path.commonprefix([old, new]))
        j = len(os.path.commonprefix([old[i:][::-1], new[i:][::-1]]))
        piece = new[i:len(new) - j]
        if not piece or old[:i] + piece + old[i:] != new:
            raise ValueError(f'ADD_UNIT_RUN의 바꿈이 한 자리에 글을 끼운 꼴이 아닙니다 — 실전반 몫 조각으로 뺄 수 없습니다: {old[:80]!r}')
        pieces.append(piece)
    if strip_share(run_source(ADD_UNIT_RUN), pieces, 'cause run.py') != run_source():
        raise ValueError('cause run.py에서 add-unit 조각을 다 뺀 글이 add-unit을 넣기 전 run.py와 다릅니다 — ADD_UNIT_RUN을 확인합니다.')
    return tuple(pieces)


def share(key):
    """실전반 몫(project_layout.Share) — extra/ 밖에서는 규칙 파일 끝의 extra 줄, 실습 가이드 첫 단계 폴더 표의 extra 줄과 마지막 단계의 다음 가이드 줄(session5_lab_guides.EXTRA_ROW · EXTRA_NEXT),
    cause는 추가 단계에서만 치는 add-unit — run.py 맨 위 명령 설명 줄 · 코드(add_unit_pieces)와 app/utils/new_unit.py. 통합반 판은 이것을 뺀 판이다."""
    pieces = {'AGENTS.md': (rules_piece(RULES, EXTRA_RULE),), BESIDE_GUIDE: (L.row(*G.EXTRA_ROW), f'<p class="tip">{G.EXTRA_NEXT}</p>')}
    if key == 'cause':
        return Share(files=('app/utils/new_unit.py',), pieces=pieces | {'run.py': add_unit_pieces()})
    return Share(pieces=pieces)


# 통합반 판에 남으면 안 되는 표식 — 추가 단계 자료의 표식(DP.MARKS — 실전반 extra_errors도 쓴다)에 추가 단계에서만 쓰는 이름을 더한다
# (add-unit 명령 · new_unit 코드 · 정비 표준 작업 파일, 그리고 「추가 단계」 — 통합반에는 그 단계가 없다).
INTEGRATED_MARKS = {'cause': (*DP.MARKS['cause'], 'add-unit', 'new_unit', '추가 단계'),
                    'handover': (*DP.MARKS['handover'], 'task_standards', '추가 단계')}


def make(key, folder, course, base_graph):
    """그 과정 판 랩 폴더(옆 실습 가이드까지)를 folder에 짓는다 — 실전반 판을 쓰고, 통합반이면 실전반 몫(share)을 뺀다 → (폴더, 추가 단계 자료 {랩 폴더 기준 경로: 글}
    — 통합반 폴더에는 없는 것, 실전반 검사 extra_errors가 쓴다)."""
    folder, _, extra = LABS[key]['build'](Path(folder), base_graph)
    write_guide(key, folder)
    if course == '통합반':
        to_integrated(folder, share(key))
    return folder, extra


def lab_id(key, course):
    return LABS[key]['id'].replace('integrated', COURSES[course]['prefix'], 1)


def practical_reference():
    """실전반 강사 판 모듈(reference/session5_practical.py) — 통합반 강사 판에서 추가 단계가 바꾸는 곳만 둔다."""
    spec = importlib.util.spec_from_file_location('session5_practical', HERE / 'reference/session5_practical.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference_files(key, course):
    """완성본에 얹을 강사 판 {파일 이름: 글}."""
    if course == '실전반':
        return practical_reference().files(key)
    return {name: (LABS[key]['ref'] / name).read_text(encoding='utf-8') for name in LABS[key]['reference']}


def validate(folder, key, course, extra):
    """구조 검사(project_layout.errors)와 반 검사(실전반 extra_errors — extra = 생성기가 정한 추가 단계 자료, 통합반 project_layout.integrated_errors)를 본 뒤
    ZIP을 묶고, verify_packages로 확인한 목록 항목."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    issues += extra_errors(folder, key, extra) if course == '실전반' else integrated_errors(folder, share(key), INTEGRATED_MARKS[key])
    if issues:
        raise ValueError(issues)
    pack(folder, guide=False)
    from verify_packages import check_zip
    problems = check_zip(folder.parent / (folder.name + '.zip'), folder, guide=False)[0]
    if problems:
        raise ValueError(problems)
    return entry(lab_id(key, course), course, SESSION, LABS[key]['title'], COURSES[course]['version'], folder,
                 guide_web=WEB[key][course])


def write_extra_guide(key, folder, where):
    """실전반에만 내는 추가 단계 가이드를 where에 쓰고 → 그 경로. folder = 지은 실전반 판 학생 랩 폴더(오른쪽 파일 칸을 그 extra/에서 읽는다).
    그 자리에 앞 판의 덧붙임 ZIP이 남아 있으면 지운다(자료는 이제 실습 ZIP의 extra/에 있다 — 3회차 build_session3_projects.write_extra_guide와 같은 꼴)."""
    name = LABS[key]['name']
    page, more = G.extra_page(key, folder)
    where = Path(where)
    where.mkdir(parents=True, exist_ok=True)
    guide = where / (name + ADDON + F.GUIDE_SUFFIX)
    guide.write_bytes(page.encode('utf-8'))
    old = where / (name + ADDON + '.zip')
    if old.exists():
        old.unlink()
        print(f'{old} — 앞 판의 덧붙임 ZIP을 지움(자료는 실습 ZIP의 extra/에 있다)')
    print(f'{guide} — 실전반에만 내는 가이드 · 단계 {", ".join(s["name"] for s in more)}')
    return guide


def write_guide(key, folder):
    """녹화 단계표가 부탁 글을 찾는 옛 꼴 가이드를 랩 폴더 옆에 쓴다(학생이 받는 ZIP에는 들지 않는다 — 머리 설명 「학생이 보는 가이드」)."""
    text, steps = G.page(key, folder)
    return F.write_guide(folder, text, ai_turns=sum(s['ai'] for s in steps))


def remove_lab_db(folder):
    """그 폴더가 띄운 랩 DB 컨테이너를 익명 볼륨째 지우고(CLAUDE.md 4절) 연결 파일도 지운다. 지운 컨테이너 이름을 돌려준다."""
    state = Path(folder) / '.lab_connection.json'
    if not state.is_file():
        return None
    name = json.loads(state.read_text(encoding='utf-8'))['container']
    subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True, text=True, check=True)
    left = subprocess.run(['docker', 'ps', '-a', '-q', '--filter', f'name=^/{name}$'], capture_output=True, text=True, check=True).stdout.strip()
    if left:
        raise RuntimeError(f'랩 DB 컨테이너 {name}가 지워지지 않았습니다.')
    state.unlink()
    return name


READ_ONLY_CHECK = ('from app.features import tools; r = tools.run_graph_query("CREATE (n:Probe) RETURN n"); '
                   'print(r); raise SystemExit(0 if "error" in r and "읽기만" in r["error"] else 1)')

# ───────────── 학생용 완성본(코딩랩 K-4 — 실습 ZIP 밖, 키 없이 돈다) ─────────────
def run_lab(folder, *args):
    """학생 조건(UTF-8 모드 꺼짐)으로 python run.py … → (끝 코드, 출력)."""
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')} | {'PYTHONDONTWRITEBYTECODE': '1'}
    p = subprocess.run([sys.executable, 'run.py', *args], cwd=folder, capture_output=True, env=env)
    return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')


def alarm_ids(folder):
    import csv
    with open(Path(folder) / 'data/alarms.csv', encoding='utf-8') as f:
        return [row['alarm_id'] for row in csv.DictReader(f)]


def expand(runs, folder):
    out = []
    for args in runs:
        out += [[i] for i in alarm_ids(folder)] if args == ['all'] else [args]
    return out


def run_name(args):
    """실행 목록 한 줄 → 배관이 쓰는 실행 기록 이름(lab_agent.pick_alarms와 같은 규칙)."""
    import re
    safe = lambda text: re.sub(r'[^A-Za-z0-9_.-]+', '-', text).strip('-')
    without = sorted(args[i + 1] for i, x in enumerate(args) if x == '--without')
    suffix = '--without-' + '-'.join(without) if without else ''
    if args[0] == '--asset':
        return 'at-' + safe(f'{args[1]}@{args[3]}') + suffix
    return f'alarm-{safe(args[0])}{suffix}'


def fingerprint(trace):
    """견줄 몫 — 걸음마다 요청 열쇠 · 받은 답 · 도구 상태와 결과, 마지막 답, 멈춘 까닭(걸린 초 · 시각은 뺀다)."""
    return {'steps': [{'key': s.get('request_key'), 'received': s.get('received'),
                       'tools': [(r['tool'], r['status'], r['result']) for r in s.get('tool_runs', [])]} for s in trace['steps']],
            'final': trace['final_answer'], 'stopped': trace['stopped']['reason']}


def settled(value):
    """목록 안을 글 순서로 세운 값 — 줄 차례만 다른 두 결과를 같다고 보려고 견줄 때만 쓴다."""
    if isinstance(value, dict):
        return {k: settled(v) for k, v in value.items()}
    if isinstance(value, list):
        return sorted((settled(v) for v in value), key=lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True))
    return value


def question(messages, tools):
    """LLM에 묻는 것 하나를 견줄 글로 — 도구 결과는 줄 차례를 무시한다. 그 밖(지시 · 경보 · 앞에서 받은 답 · 도구 목록 · 값 하나하나)은 글자까지 같아야 같은 물음이다."""
    out = []
    for m in messages:
        content = m.get('content')
        if m['role'] == 'tool':
            try:
                content = settled(json.loads(content))
            except ValueError:
                pass
        out.append([m['role'], content, m.get('tool_calls')])
    return json.dumps([out, tools or None], ensure_ascii=False, sort_keys=True)


def recorded_answers(folders):
    """녹화한 랩 폴더(그때그때의 사본)들의 실행 기록 → [(물음, 그때 받은 답), …] — 앞에 준 폴더의 것이 먼저다. 실행 기록에 적힌 답과 답 기록 파일이 다르면(뒤 실행이 덮었다) 쓰지 않는다."""
    out = []
    for folder in map(Path, folders):
        for p in sorted((folder / 'output/trace').glob('*.json')):
            trace, messages = json.loads(p.read_text(encoding='utf-8')), []
            for step in trace['steps']:
                messages = messages + step['sent']['new_messages']
                kept = folder / 'output/model_responses' / f'{step.get("request_key")}.json'
                if 'received' not in step or not kept.is_file():
                    break
                answer = json.loads(kept.read_text(encoding='utf-8'))['response']
                got = answer['choices'][0]['message']
                if (got.get('content'), [c['id'] for c in got.get('tool_calls') or []]) != (step['received']['text'], [c['id'] for c in step['received']['tool_calls']]):
                    break
                out.append((question(messages, trace['request']['tools']), answer))
    return out


class KeptFirst(ThreadingHTTPServer):
    """완성본을 지을 때만 이 PC에 띄우는 중계 — 답 기록에 있는 요청에는 그 답을, 녹화 때 같은 것을 물은 적이 있으면(recorded — 도구 결과의 줄 차례만 다른 것도 같은 물음이다) 그때의 답을
    돌려주고, 둘 다 없는 요청만 수업 중계로 넘긴다(upstream이 없으면 멈춘다). 랩은 키가 있으면 걸음마다 새로 묻고 같은 열쇠의 답을 덮어쓴다. 그래서 이것 없이 빠진 실행을 채우면 이미 실은
    실행의 첫 답이 바뀌어 그 뒤가 끊긴다(기준 60의 실행과 70의 실행은 첫 걸음의 요청이 같다)."""
    daemon_threads = True

    def __init__(self, kept, recorded=(), upstream=''):
        super().__init__(('127.0.0.1', 0), KeptFirstHandler)
        self.kept, self.recorded, self.upstream, self.asked = Path(kept), recorded, upstream and upstream.rstrip('/') + '/chat/completions', 0


class KeptFirstHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        body = json.loads(raw)
        asked = {'messages': body['messages'], 'tools': body.get('tools') or None, 'max_completion_tokens': body['max_completion_tokens']}      # lab_agent.request_key와 같은 몫
        record = self.server.kept / (hashlib.sha256(json.dumps(asked, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:16] + '.json')
        if record.is_file():
            return self.reply(200, json.dumps(json.loads(record.read_text(encoding='utf-8'))['response'], ensure_ascii=False).encode('utf-8'))
        same = question(body['messages'], body.get('tools'))
        found = next((answer for asked_then, answer in self.server.recorded if asked_then == same), None)
        if found is not None:
            return self.reply(200, json.dumps(found, ensure_ascii=False).encode('utf-8'))
        if not self.server.upstream:
            return self.reply(404, json.dumps({'error': {'message': '녹화 때 받은 답에 없는 물음'}}, ensure_ascii=False).encode('utf-8'))
        self.server.asked += 1
        request = urllib.request.Request(self.server.upstream, data=raw, headers={'Authorization': self.headers['Authorization'], 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(request, timeout=300) as answer:
                self.reply(200, answer.read())
        except urllib.error.HTTPError as why:
            self.reply(why.code, why.read())

    def reply(self, status, data):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def walk(folder, path, where, key_file=None, recorded=()):
    """학생이 밟는 길(student_path)을 그 폴더에서 차례로 돌린다 → {「02 alarm-1」처럼 차례 번호가 붙은 실행 이름: 실행 하나의 요약}. where = 멈출 때 댈 이름.
    키가 없으면(.env 없음) 답 기록에서 다시 보이는 것이고, 기록에 없는 걸음은 KeptFirst가 녹화 때 받은 답(recorded)으로, 그것도 없으면 key_file이 있을 때만 수업 모델에 물어 채운다."""
    folder, runs, n = Path(folder), {}, 0
    for kind, what in path:
        if kind == 'lab':
            code, text = run_lab(folder, what)
            if code:
                raise RuntimeError(f'{where}: {what} 실패\n{text[-3000:]}')
            continue
        if kind != 'run':
            G.T5.edit_record(folder, [], where, (kind, what))      # 걸음 한도 · 그래프의 기준 — 학생이 손으로 바꾸는 것(시험 ③과 같은 함수)
            continue
        for args in expand([what], folder):
            n += 1
            name, asked = run_name(args), 0
            trace_file = folder / 'output/trace' / f'{name}.json'
            code, text = run_lab(folder, 'agent', *args, '--no-open')
            missing = code == 2 or (trace_file.is_file() and json.loads(trace_file.read_text(encoding='utf-8'))['stopped']['reason'] == 'no_record')
            if missing:
                if not key_file and not recorded:
                    raise RuntimeError(f'{where} {n:02d} {name}: 답 기록에 없어 수업 모델을 불러야 합니다(유료) — --key-file로 다시 짓습니다.\n{text[-1500:]}')
                relay = KeptFirst(folder / 'output/model_responses', recorded, F.ENV_FIXED['OPENAI_BASE_URL'] if key_file else '')
                threading.Thread(target=relay.serve_forever, daemon=True).start()
                try:
                    shutil.copyfile(folder / '.env.example', folder / '.env')
                    if key_file:
                        subprocess.run([git_bash(), str(HERE / 'reference/fill_lab_env.sh'), str(folder)], check=True, env=dict(os.environ, KEY_FILE=str(key_file)), capture_output=True)
                    env = (folder / '.env').read_text(encoding='utf-8')
                    env = env if key_file else re.sub(r'(?m)^LLM_API_KEY=\s*$', 'LLM_API_KEY=recorded-answers-only', env)
                    write(folder / '.env', re.sub(r'(?m)^OPENAI_BASE_URL=.*$', f'OPENAI_BASE_URL=http://127.0.0.1:{relay.server_address[1]}/v1', env))
                    code, text = run_lab(folder, 'agent', *args, '--no-open')
                finally:
                    (folder / '.env').unlink(missing_ok=True)
                    relay.shutdown()
                asked = relay.asked
            if code:
                raise RuntimeError(f'{where} {n:02d} {name} 실행 실패(끝 코드 {code}){"" if key_file or not missing else " — 녹화 때 받은 답에 없는 걸음이 있습니다. --key-file로 다시 짓습니다(유료)."}\n{text[-3000:]}')
            trace = json.loads(trace_file.read_text(encoding='utf-8'))
            broken = [f'걸음 {s["step"]} {r["tool"]} — {str(r["result"])[:200]}' for s in trace['steps'] for r in s.get('tool_runs', []) if r['status'] == 'error']
            if broken:
                raise RuntimeError(f'{where} {n:02d} {name}: 도구가 오류를 낸 실행은 완성본에 싣지 않습니다 — ' + ' / '.join(broken))
            runs[f'{n:02d} {name}'] = {'args': args, 'asked_model': bool(asked), 'stopped': trace['stopped'], 'model_calls': asked, 'answers': trace['request']['answers'],
                                       'fingerprint': fingerprint(trace)}
    return runs


def completed(starter, destination, key, course, source=None, key_file=None, records=(), earlier=None):
    """완성본 하나 → (ZIP, 실행 기록 요약). starter = 그 과정의 실습 ZIP을 묶은 학생 폴더 — 통합반은 통합반 판(실전반 몫 없이), 실전반은 실전반 판
    (추가 단계 자료는 그 extra/에 그대로 있고, 그 자료를 더하는 명령은 학생이 친다). 다른 과정 판 폴더를 주면 멈춘다.
    source = 기능 파일과 답을 가져올 폴더 — 녹화를 마친 랩 폴더(실행 기록 output/trace가 있다)이거나, 먼저 지은 완성본을 푼 폴더(답 기록만 있다).
    records = 녹화하며 구간마다 남긴 랩 사본들 — 뒤 실행이 덮어 source에 없는 답까지 여기서 찾는다(앞에 준 것이 먼저 — 영상에 나온 첫 실행을 앞에 둔다).
    earlier = 먼저 지은 다른 과정의 완성본 폴더 — 같은 실행은 그 답을 그대로 이어 써, 두 과정의 완성본이 같은 결과를 내고 수업 모델에 다시 묻지 않는다."""
    lab = LABS[key]
    starter = Path(starter)
    if (starter / EXTRA_FOLDER).is_dir() != (course == '실전반'):
        raise SystemExit(f'{starter}: {course} 완성본은 {course} 판 랩 폴더에서 짓습니다 — 이 폴더는 맨 위 {EXTRA_FOLDER}/가 '
                         f'{"없습니다(통합반 판)" if course == "실전반" else "있습니다(실전반 판)"}.')
    folder = Path(destination) / course / starter.name
    if folder.exists():
        raise SystemExit(f'{folder}가 이미 있습니다. 다른 --dest를 씁니다.')
    shutil.copytree(starter, folder, ignore=shutil.ignore_patterns('__pycache__'))
    for p in (folder / 'app/features').glob('*'):
        p.unlink()
    if source:
        features = {p.name: p.read_text(encoding='utf-8') for p in (Path(source) / 'app/features').glob('*') if p.is_file()}
        kept = Path(source) / 'output/model_responses'
        if kept.is_dir():
            shutil.copytree(kept, folder / 'output/model_responses')
    else:
        features = reference_files(key, course)
    for name, text in features.items():
        write(folder / 'app/features' / name, text)
    write_metadata(folder, lab['title'] + ' · 완성본', '', extra_rules=PRACTICAL_RULES if course == '실전반' else RULES, readme_file=False)
    (folder / 'output/model_responses').mkdir(parents=True, exist_ok=True)
    log = {'source': str(source) if source else 'reference'}
    tried = folder.parent / 'walked' / folder.name      # 길을 밟으면 자료 · 설정이 바뀌므로 사본에서 돌리고, 완성본에는 그 길이 쓴 답만 옮긴다
    shutil.copytree(folder, tried)
    try:
        code, text = run_lab(tried, 'load')
        if code:
            raise RuntimeError(f'완성본 load 실패\n{text[-3000:]}')
        if not source:      # 강사 판 그래프 도구는 그래프를 바꾸는 쿼리를 랩 DB가 거절해 읽기만 한다(흐름 VS Code 1 ⑤)
            p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', READ_ONLY_CHECK], cwd=tried, capture_output=True, text=True, encoding='utf-8')
            if p.returncode:
                raise RuntimeError(f'완성본 읽기 전용 확인 실패\n{(p.stdout + p.stderr)[-2000:]}')
        code, text = run_lab(tried, 'tools')
        if code:
            raise RuntimeError(f'완성본 tools 실패\n{text[-2000:]}')
        names = [s['function']['name'] for s in json.loads((tried / 'output/tools.json').read_text(encoding='utf-8'))]
        if not source and names != lab['tools']:
            raise RuntimeError(f'완성본 도구 목록이 강사 참조와 다릅니다: {names}')
        log['tools'] = names
        path = student_path(key, course, value_tool_of(names))
        recorded = recorded_answers([*records, source]) if source else []
        for p in (tried / 'output/model_responses').glob('*.json') if recorded else ():      # 녹화 때의 답은 물음으로 견줘 다시 싣는다 — 열쇠만 보면 뒤 실행이 덮은 첫 답이 앞 실행을 끊는다
            p.unlink()
        for p in (Path(earlier) / 'output/model_responses').glob('*.json') if earlier else ():      # 완성본의 답은 덮인 것이 없어 열쇠 그대로 쓴다
            shutil.copyfile(p, tried / 'output/model_responses' / p.name)
        log['runs'] = walk(tried, path, f'완성본 {course}', key_file, recorded)
        log['model_calls'] = sum(r['model_calls'] for r in log['runs'].values())
    finally:
        (tried / '.env').unlink(missing_ok=True)
        log['지운 랩 DB'] = remove_lab_db(tried)
    used = {s['key'] for r in log['runs'].values() for s in r['fingerprint']['steps']}
    kept = folder / 'output/model_responses'
    for p in sorted(kept.glob('*.json')):
        p.unlink()
    for name in sorted(used):
        shutil.copyfile(tried / 'output/model_responses' / f'{name}.json', kept / f'{name}.json')
    shutil.rmtree(tried.parent)
    entries = [(starter.name + '/' + p.relative_to(folder).as_posix(), p.read_bytes()) for p in student_files(folder, PRIVATE)]
    if any(Path(n).name in PRIVATE for n, _ in entries):
        raise RuntimeError('완성본 ZIP에 .env나 랩 DB 연결 파일이 들어갑니다.')
    archive = write_zip(Path(destination) / course / (starter.name + '-completed.zip'), entries)
    log['답 기록'] = len(used)
    log['fresh'] = fresh_check(archive, Path(destination) / course / 'fresh', starter.name, path, log['runs'])
    write(archive.with_name(archive.stem + '-execution.json'), json.dumps(log, ensure_ascii=False, indent=1) + '\n')
    return archive, log


def value_tool_of(names):
    """도구 목록에서 값 도구의 이름 — 강사 참조와 녹화 판의 이름이 다르다."""
    found = [n for n in names if n in (G.VALUE_TOOL, 'compare_evidence')]
    if len(found) != 1:
        raise RuntimeError(f'완성본 도구 목록 {names}에서 값 도구를 하나로 정하지 못했습니다.')
    return found[0]


def fresh_check(archive, work, name, path, runs):
    """새 폴더에 완성본 ZIP을 풀어 키 없이 같은 길(student_path)을 돌린다 — 실행마다 견줄 몫이 같고, 수업 모델에 보내지 않고, 답 기록 수가 그대로여야 한다."""
    if work.exists():
        raise SystemExit(f'{work}가 이미 있습니다.')
    with zipfile.ZipFile(archive) as z:
        z.extractall(work)
    folder = work / name
    if (folder / '.env').exists():
        raise RuntimeError(f'{archive}: 완성본에 .env가 있습니다.')
    count = lambda: len(list((folder / 'output/model_responses').glob('*.json')))
    before, out = count(), {}
    try:
        code, text = run_lab(folder, 'load')
        if code:
            raise RuntimeError(f'완성본 새 폴더 load 실패\n{text[-2000:]}')
        got = walk(folder, path, '완성본 새 폴더')
        for run, info in runs.items():
            same = run in got and got[run]['fingerprint'] == info['fingerprint'] and got[run]['answers'] == 'kept'
            out[run] = {'같음': same}
            if not same:
                raise RuntimeError(f'완성본 새 폴더 {run}: 키 없이 돌린 결과가 지을 때와 다릅니다')
    finally:
        gone = remove_lab_db(folder)
    if count() != before:
        raise RuntimeError(f'완성본 새 폴더: 답 기록 수가 {before} → {count()}로 바뀌었습니다(키 없이 돌렸는데 기록이 늘었다).')
    shutil.rmtree(work)
    return {'실행': out, '답 기록': before, '지운 랩 DB': gone}


def build_course(key, where, course, base_graph):
    """where 아래에 그 과정 판 학생 폴더 · 실습 가이드 · 실습 ZIP을 짓고 검사한다 → (폴더, 추가 단계 자료, 목록 항목)."""
    folder, extra = make(key, Path(where) / LABS[key]['name'], course, base_graph)
    return folder, extra, validate(folder, key, course, extra)


def zip_of(folder):
    return Path(folder).parent / (Path(folder).name + '.zip')


def generate(key, dest=None, apply=False, with_completed=False, base_graph=D.BASE_GRAPH, source=None, key_file=None):
    lab = LABS[key]
    of = lambda course: Path(source) / course / lab['name'] if source and (Path(source) / course / lab['name']).is_dir() else source      # 과정마다 다른 폴더(--from 도움말)
    if dest is not None:
        parent = Path(dest).resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            raise SystemExit('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        taken = [parent / course / lab['name'] for course in COURSES if (parent / course / lab['name']).exists()]
        if taken:
            raise SystemExit(f'{taken}가 이미 있습니다. 다른 --dest를 씁니다.')
        folders = {course: build_course(key, parent / course, course, base_graph)[0] for course in COURSES}
        same_zip(zip_of(folders['실전반']), zip_of(folders['통합반']), lab['name'], share(key))
        write_extra_guide(key, folders['실전반'], parent / '실전반' / ADDON_DIR)
        if with_completed:
            for course in COURSES:
                print(completed(folders[course], parent / COMPLETED_DIR, key, course, of(course), key_file)[0])
        for folder in folders.values():
            print(folder)
        return 0
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
        built = {course: build_course(key, Path(temp) / 'out' / course, course, base_graph) for course in COURSES}
        same_zip(zip_of(built['실전반'][0]), zip_of(built['통합반'][0]), lab['name'], share(key))
        done = {course: completed(built[course][0], Path(temp) / 'done', key, course, of(course), key_file)[0]
                for course in COURSES} if with_completed else {}
        items = []
        for course, info in COURSES.items():
            folder, extra, _ = built[course]
            home = info['home'] / '랩'
            target = home / lab['name']
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(folder, target)
            shutil.copyfile(zip_of(folder), zip_of(target))
            shutil.copyfile(F.guide_path(folder), F.guide_path(target))
            items.append(validate(target, key, course, extra))
            if course in done:
                (info['home'] / COMPLETED_DIR).mkdir(parents=True, exist_ok=True)
                shutil.copyfile(done[course], info['home'] / COMPLETED_DIR / done[course].name)
        same_zip(zip_of(COURSES['실전반']['home'] / '랩' / lab['name']), zip_of(COURSES['통합반']['home'] / '랩' / lab['name']), lab['name'], share(key))
        register(items)
        write_extra_guide(key, COURSES['실전반']['home'] / '랩' / lab['name'], COURSES['실전반']['home'] / ADDON_DIR)
    for course in COURSES:
        print(COURSES[course]['home'] / '랩' / lab['name'])
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('lab', choices=list(LABS))
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', help='작업/ 아래 새 폴더 — 과정마다 <과정>/<랩>/ · 실습 ZIP · 실습 가이드, 실전반/덧붙임/(실전반에만 내는 추가 단계 가이드)(· 완성본/)을 그 안에 만든다')
    where.add_argument('--apply', action='store_true', help='두 과정의 정본 자리(산출물/<과정>/실습/05회차/랩에 그 과정 판 · 실전반 덧붙임/의 추가 단계 가이드)에 바꿔 끼우고 package-index에 등록한다')
    parser.add_argument('--completed', action='store_true', help='두 과정의 완성본도 그 과정 판 폴더에서 만든다(키 없이 도는지 새 폴더에서 본다)')
    parser.add_argument('--from', dest='source', type=Path, help='완성본의 기능 파일 · 답을 받을 폴더(녹화 · 시험 한 바퀴를 끝낸 학생 폴더, 또는 먼저 지은 완성본을 푼 폴더). 과정마다 다르면 <폴더>/<과정>/<랩 이름>으로 둔 그 위 폴더')
    parser.add_argument('--key-file', type=Path, help='답 기록에 없는 실행을 수업 모델에 보낼 때 쓸 키 파일(LLM_API_KEY= 줄 — 저장소 밖, 유료)')
    parser.add_argument('--base-graph', type=Path, default=D.BASE_GRAPH, help='지식 층을 얹을 바탕 그래프(nodes · rels JSON)')
    args = parser.parse_args(argv)
    if (args.source or args.key_file) and not args.completed:
        parser.error('--from · --key-file은 --completed와 함께 씁니다.')
    return generate(args.lab, args.dest, args.apply, args.completed, args.base_graph, args.source, args.key_file)


if __name__ == '__main__':
    sys.exit(main())
