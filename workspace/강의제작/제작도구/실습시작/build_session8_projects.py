"""8회차 VS Code 랩 둘을 짓는다 — 6회차를 마친 정비 요청 에이전트(6회차 VS Code 2 강사 마지막 판)를 받아, 정비 요청 등록 앞에 사람 승인 자리를 두고
(VS Code 1), 그 앞의 대조를 검사 스크립트과 검토자 에이전트로 나눠 맡긴 뒤 같은 과제를 여러 번 채점해 견준다(VS Code 2).
실습 흐름은 구성/통합반/08회차/실습흐름.md(사용자 확정 12-11 — 부탁 글의 정본), 짜임은 작업 폴더 설계.md 0 · 2절.

    python build_session8_projects.py <approval|review> --dest 작업/<작업 폴더>/<새 폴더>
    python build_session8_projects.py <approval|review> --apply        (정본 교체 — 메인이 판을 읽고 정한 뒤 한다)

- --dest는 두 반 판을 <새 폴더>/통합반/ · <새 폴더>/실전반/에 짓는다(그 안에 랩 폴더 · 정비 시스템 · 가이드 · 실습 ZIP, 실전반/덧붙임/에 추가 단계 가이드).
  목록(package-index.json)은 건드리지 않는다. --apply는 두 반을 짓고 검사한 뒤 두 과정의 정본 자리에 바꿔 끼우고 등록한다.

- approval — VS Code 1 「정비 요청을 사람이 승인한 것만 거는 에이전트로 키우기」(approval-lab). 6회차 VS Code 2 랩을 6회차 생성기(build_session6_projects.build_mcp)로
  지은 뒤 app/features를 그 랩의 강사 마지막 판(build_session6_projects.mcp_reference)으로 바꾸고, 8회차 몫을 더한다: 정비 요청 양식 data/notes/request_form.md,
  빈 정비 요청 답안지 app/features/request_expected.csv, 사람 승인 배관 app/utils/approval.py(lab_approval.py 그대로), 이 랩의 run.py(session8_approval/run.py),
  정비 시스템의 8회차 판(양식의 칸으로 등록하는 정비 요청 서버 · 그 칸을 더한 요청 표 — session8_approval/request_server.py · data_session8.requests_csv).
  학생 몫: 위험 매기기(표로 추천만) → 3호기 답안지 → 승인 대기에 붙일 것(approval_view) → 등록 도구를 허용 목록에 더하고 승인 뒤에만(needs_approval) ·
  지시의 정비 요청 줄 고치기 → 점검 스킬에 초안 걸음 → 돌려 멈춘 것 보기 → 승인 · 고쳐서 승인 · 반려(--by 이름) → 결정 기록 보기.
- review — VS Code 2 「검사 스크립트과 검토자 에이전트를 붙인 멀티 에이전트로 키우고 여러 번 채점해 견주기」(review-eval-lab). approval 랩을 짓고 app/features를
  그 강사 마지막 판으로 바꾼 뒤 더한다: 검토자 에이전트 자리 app/features/reviewer/(지시 빈칸 · 설정), 잇기 app/utils/chain.py(lab_chain.py),
  채점 app/utils/evaluate.py(lab_eval.py), 이 랩의 run.py(session8_review/run.py — ask가 잇기 설정을 보면 잇기로, eval).
  학생 몫: 답안지를 다른 설비 둘로 넓히고 과제마다 맡길 글 → 지금 에이전트를 채점 → 대조 가르기 → 검사 스크립트(점검 스킬 폴더 — 잇기가 돌린다) →
  검토자 지시 · 검토 스킬 → 잇기 → 다시 채점.
- 자료: data_session8.py. 강사 참조: reference/session8_review/(검사 스크립트 · 검토 스킬 · 검토자 지시), reference/session8_practical/(실전반 — 승인할 사람 코드 ·
  표와 대 보는 검사 스크립트), VS Code 1의 점검 스킬 고침은 이 파일의 APPROVAL_STEP(6회차 강사 판의 글에 걸음을 더한다 — 바꿀 자리를 못 찾으면 멈춘다).
  강사 답안지는 data_session8.REQUEST_ANSWER(원문 줄 번호는 기록의 글에서 찾는다). 학생 폴더에는 들어가지 않는다(코딩랩 물음 5).
- 실전반(코딩랩 「실전반 덧붙임」): 두 반은 공통 과정이 같고 반마다 실습 ZIP을 받는다(사용자 「공통만 공통인 것만 공통으로 하지」 · 「반으로 나누셈」 2026-12-16).
  build는 실전반 판을 쓰고, 통합반 판은 그 폴더에서 실전반 몫(share — 랩 맨 위 extra/, 규칙 파일 끝의 extra 줄, 가이드 첫 단계 폴더 표의 extra 줄 —
  build_session6_projects.extra_share)을 뺀 것이다(project_layout.to_integrated). 추가 단계도 공통 과정의 명령(ask · pending · approve · eval)을 써서 추가 단계에서만
  치는 명령은 없다. 두 반 실습 ZIP은 실전반 ZIP에서 실전반 몫을 뺀 것이 통합반 ZIP과 바이트까지 같아야 한다(project_layout.same_zip — 정비 시스템도 두 반이 같다).
  실전반이 랩 끝에 더 하는 단계(추가 단계)의 자료는 실전반 ZIP 안 랩 맨 위 extra/에 든다(extra_files) — 두 랩 모두 정비 표준 작업 표 extra/standard_work.csv,
  approval은 정비 시스템에 들어올 2호기 수시 점검 기록 extra/HYD-02_2026-11-12.md(data_session8.EXTRA_RECORDS — 설비를 세우지 않는 일이 있어 승인할 사람이 둘로
  갈린다). 그 기록은 정비 시스템 폴더에 처음부터 두지 않는다 — 공통 단계에서 Codex가 정비 시스템을 읽을 때 섞이므로, 학생이 추가 단계 첫머리에 정비 시스템의 점검 기록
  자리로 옮겨 넣는다(session8_lab_guides.RECORD_MOVE). 실전반 판은 extra/가 정한 그대로이고 extra/ 밖(랩 폴더 옆 가이드 · 정비 시스템까지)에 그 자료가 새어 있지 않고
  제공 코드가 extra/를 가리키지 않는지(build_session6_projects.extra_errors), 통합반 판은 실전반 몫이 하나도 남지 않았는지(project_layout.integrated_errors) 묶기 전에
  본다. 2 · 3 · 4회차와 같은 짜임이다. 앞 판(v1)의 실전반 덧붙임 ZIP(<랩>_실전반덧붙임.zip)은 없앴다 — --apply가 그 자리에 남은 옛 ZIP을 지운다.
- 가이드는 session8_lab_guides가 학생 가이드 새 틀(lab_guide)로 짓는다 — 랩 폴더 옆 <랩>_guide.html(실습 ZIP 안에도, 8-3 · 8-6), 추가 단계 가이드
  <랩>_실전반덧붙임_guide.html(실전반에만 따로 낸다 — 실전반 산출물의 덧붙임/ 자리). 목록 항목에는 가이드의 단계 이름(guide_steps)을 실어 verify_packages가 가이드와 견준다.
- 완성본(--completed)은 녹화 뒤에 짓는다(코딩랩 「완성본」) — 이 생성기에는 아직 없다. 지을 때는 6회차 생성기처럼 과정마다 그 과정 판의 받은 폴더 위에 짓는다.

판: 통합반 v3 — v2에서 실전반 몫을 뺀 판(2026-12-16 반마다 나눔 — 작업/2026-12-16_반마다-실습자료-나누기). 실전반은 v2 그대로이고 공통 과정의 파일은 두 반이 같다.
"""
from pathlib import Path
import argparse
import csv
import io
import json
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'reference'))
import build_session6_projects as S6       # noqa: E402
import data_session6 as D6                 # noqa: E402
import data_session8 as D                  # noqa: E402
import lab_frame as F                      # noqa: E402
import session8_lab_guides as GD           # noqa: E402
from lab_package import ROOT, entry, pack, register, student_files    # noqa: E402
from project_layout import (DB_RULE, EXTRA_FOLDER, EXTRA_RULE, Share, errors, integrated_errors, join_rules, model_rule, same_zip, to_integrated,      # noqa: E402
                            write_metadata)

SESSION = '온라인 08회차'
COURSES = {'통합반': dict(home=F.OUT / '통합반/실습/08회차', prefix='integrated', version='v3-lab'),
           '실전반': dict(home=F.OUT / '실전반/실습/08회차', prefix='practical', version='v2-practical')}
ADDON = S6.ADDON              # 실전반에만 내는 추가 단계 가이드의 이름 꼬리 · 그 자리 — 6회차 생성기와 같다
ADDON_DIR = S6.ADDON_DIR
SYSTEM = D6.SYSTEM_FOLDER
SKILLS = 'app/features/skills'
FOLLOWUP = f'{SKILLS}/inspection-followup'
REVIEW_REF = HERE / 'reference/session8_review'
PRACTICAL_REF = HERE / 'reference/session8_practical'
SETTINGS = 'app/features/agent.json'
REVIEWER_DIR = 'app/features/' + D.REVIEWER_FOLDER
EXPECTED = 'app/features/' + D.REQUEST_EXPECTED_FILE
TASK_3 = D.task_message('HYD-03')         # VS Code 1 8단계 · VS Code 2 8단계에서 맡기는 글
TASK_2 = D.task_message('HYD-02')         # 실전반 VS Code 1 추가 단계에서 맡기는 글

# 이 랩의 자료 절반(점검 기록 · 정비 요청)은 랩 폴더 밖 옆 폴더에 있다 — 공통 규칙의 「랩 구조」 줄은 랩 폴더 안만 말해, ③(2026-12-12, review 03)에서 Codex가
# 「작업 폴더에는 정비 시스템의 점검 기록과 요청 목록이 없다」며 답안지를 넓히지 않고 되물었다(앞 ③ · 리허설에서는 스스로 찾음).
SYSTEM_RULE = f'- 회사의 정비 시스템(점검 기록 `inspections/` · 정비 요청 표 · 정비 요청 서버)은 랩 폴더 옆 `../{SYSTEM}/`에 있다. 그 폴더는 읽기만 한다.'
# 두 반 공통 랩별 줄. 두 랩 모두 추가 단계의 자료가 랩 맨 위 extra/에 있어 실전반 판은 그 뒤에 extra 줄(project_layout.EXTRA_RULE)을 붙인다(rules_for · share).
APPROVAL_RULES = SYSTEM_RULE + '\n' + DB_RULE + '\n' + model_rule('`python run.py agent` · `python run.py ask`')
REVIEW_RULES = SYSTEM_RULE + '\n' + DB_RULE + '\n' + model_rule('`python run.py agent` · `python run.py ask` · `python run.py eval`')

# ───────────── VS Code 1 강사 판 — 6회차 강사 판에서 바꾸는 곳 ─────────────
STEP8_TAIL = ' 정비 요청을 새로 걸지는 않는다.'         # 6회차 점검 스킬 8단계의 끝 — 8회차에서는 9단계가 정비 요청 초안을 올린다
APPROVAL_STEP = ('9. 「아직 요청 없음」인 일 가운데 걸어야 할 것은 정비 요청 등록 도구(create_request)로 일 하나에 한 번씩 부른다 — 부르면 바로 걸리지 않고 '
                 '사람 승인 대기에 오르니, 이 부름이 사람에게 넘기는 초안이다. 칸은 등록 도구의 칸대로 채우고, 근거(source)에는 그 일이 적힌 기록의 파일:줄을 적는다. '
                 '담당이나 기한이 기록에 없으면 지어내지 말고, 남은 정비 목록에 「미정」으로 적던 그 칸을 등록 도구에는 빈 글로 두고 「사람이 정할 것」에 그 칸을 채워 달라고 적는다. '
                 '그 일 자체에 조건이 붙어 있어서 아직 할지 모르는 일은 조건이 확인되기 전이라 부르지 않는다. 부른 일의 「정비 요청」 칸에는 「승인 대기에 올림」을 적는다.')
REQUEST_FIELD_OLD = '「정비 요청」(이미 걸린 요청의 번호와 상태, 없으면 아직 요청 없음)'
REQUEST_FIELD_NEW = '「정비 요청」(이미 걸린 요청의 번호와 상태, 이번에 초안을 올렸으면 승인 대기에 올림, 없으면 아직 요청 없음)'
APPROVAL_VIEW = [{'name': '근거가 된 점검 기록 원문 줄', 'file_lines': 'source'},
                 {'name': '같은 설비에 이미 걸린 정비 요청', 'tool': 'list_requests', 'arguments': {'asset': '{asset}'}}]
INSTRUCTION_OLD = '- 설비 설정을 바꾸거나 정비 요청을 거는 것처럼 한 번 하면 되돌릴 수 없는 일은 직접 하지 않는다. 그런 일은 결과에 담아 넘기고, 승인과 여러 가지 가운데 고르는 일은 사람이 정할 것으로 적는다.'
INSTRUCTION_NEW = ('- 설비 설정을 바꾸는 것처럼 한 번 하면 되돌릴 수 없는 일은 직접 하지 않는다. 그런 일은 결과에 담아 넘기고, 승인과 여러 가지 가운데 고르는 일은 사람이 정할 것으로 적는다.\n'
                   '- 정비 요청은 등록 도구로 초안을 올려 사람 승인을 받은 뒤에만 걸린다. 초안을 올렸으면 걸었다고 하지 않고 승인 대기에 올렸다고 적는다.')
# VS Code 2 강사 판 — 점검 스킬에 검사 스크립트을 돌리는 걸음(9단계 앞), 잇기 설정, 검토자 설정
CHAIN = {'checker': f'{FOLLOWUP}/scripts/check_drafts.py', 'reviewer': D.REVIEWER_FOLDER, 'findings': '짚을 자리', 'rounds': 2}
REVIEWER_SERVERS = {'inspection-records': {'command': 'python', 'args': [S6.SERVER_FILE]},
                    'maintenance-requests': {'url': 'http://127.0.0.1:8765/mcp', 'enabled_tools': ['list_requests']}}


def write(path, text):
    S6.write(path, text)


def settings_edit(text, change):
    value = json.loads(text)
    change(value)
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def request_answer(assets, extra=None, task=False, practical=False):
    """강사 정비 요청 답안지 CSV — 맨 윗줄은 빈 답안지와 같은 꼴 설명, 근거(source)는 기록의 파일:줄(기록 글에서 그 줄을 찾는다).
    extra = {(설비, 할 일): {열 이름: 값}} — 실전반이 더하는 열. task = 「맡길 글」 열을 둔다(VS Code 2 — 채점이 읽는다). 줄은 assets 차례대로.
    practical = 실전반 VS Code 1 추가 단계 기록의 일(data_session8.PRACTICAL_REQUEST_ANSWER)도 넣는다."""
    extra = extra or {}
    columns = (D.ANSWER_COLUMNS[:1] + ([D.TASK_COLUMN] if task else []) + D.ANSWER_COLUMNS[1:-1]
               + list(dict.fromkeys(k for v in extra.values() for k in v)) + D.ANSWER_COLUMNS[-1:])
    out = io.StringIO()
    out.write(D.REQUEST_EXPECTED_EVAL_HEAD if task else D.REQUEST_EXPECTED_BLANK)
    w = csv.writer(out, lineterminator='\n')
    w.writerow(columns)
    for wanted in assets:
        for asset, job, do, values, why, sources in D.REQUEST_ANSWER + (D.PRACTICAL_REQUEST_ANSWER if practical else []):
            if asset != wanted:
                continue
            where = ' · '.join(f'{D.record_name(asset, day)}:{S6.line_of(D.record_text(asset, day), needle, D.record_name(asset, day))}' for day, needle in sources)
            row = {'설비': asset, D.TASK_COLUMN: D.task_message(asset), '할 일': job, D.DO: do, 'source': where, '까닭': why}
            if values is not None:
                row |= {'asset': asset, 'task': job} | values
            row |= extra.get((asset, job), {})
            w.writerow([row.get(c, '') for c in columns])
    return out.getvalue()


def run_source(name, source):
    return S6.run_source(name, source)


def write_system(system):
    """정비 시스템 폴더(8회차 판) — 6회차와 같은 점검 기록, 양식의 칸을 더한 정비 요청 표, 양식으로 등록하는 정비 요청 서버."""
    if system.exists():
        shutil.rmtree(system)
    for name, text in D6.inspections().items():
        write(system / 'inspections' / name, text)
    write(system / 'requests.csv', D.requests_csv())
    write(system / 'request_server.py', (HERE / 'session8_approval/request_server.py').read_text(encoding='utf-8'))


# ───────────── 추가 단계의 자료 — 실습 ZIP 안 랩 맨 위 extra/(모듈 머리 「실전반」) ─────────────
# extra/에만 둘 자료의 표식 — extra/ 밖(받은 원자료 · 앱 · 규칙 · 랩 폴더 옆 가이드 · 정비 시스템)에 한 번이라도 나오면 새어 든 것이다(S6.extra_errors).
# 정비 표준 작업 표의 머리 줄(정비 이름 · 부품 번호는 점검 기록 · 그래프에 원래 있어 표식이 되지 못한다), 2호기 수시 점검 기록의 점검 까닭 줄.
STANDARD_MARK = '정비,설비 정지 시간,정비 시간,부품'
EXTRA_MARKS = {'approval': (STANDARD_MARK, '전환 밸브가 가끔 늦게 넘어간다'), 'review': (STANDARD_MARK,)}


def extra_files(key):
    """그 랩의 추가 단계 자료 {랩 폴더 기준 경로: 글} — 랩 맨 위 extra/에 두고 실전반 실습 ZIP에만 든다(build_course가 쓴다). 두 랩 모두 정비 표준 작업 표,
    VS Code 1은 정비 시스템에 들어올 2호기 수시 점검 기록도(학생이 추가 단계 첫머리에 정비 시스템의 점검 기록 자리로 옮겨 넣는다 — 모듈 머리)."""
    files = {f'{EXTRA_FOLDER}/{D.STANDARD_WORK_FILE}': D.STANDARD_WORK}
    if key == 'approval':
        files |= {f'{EXTRA_FOLDER}/{D.record_name(a, d)}': text for (a, d), text in D.EXTRA_RECORDS.items()}
    return files


def rules_for(key, course):
    """그 과정 판 규칙 파일의 랩별 줄 — 공통 랩별 줄(LABS[key]['rules']), 실전반 판은 그 뒤에 extra 줄."""
    rules = LABS[key]['rules']
    return join_rules(rules, EXTRA_RULE) if course == '실전반' and extra_files(key) else rules


def share(key):
    """그 랩의 실전반 몫(project_layout.Share) — 6회차 VS Code 1과 같은 꼴(규칙 파일 끝의 extra 줄 · 가이드 폴더 표의 extra 줄, S6.extra_share)."""
    return S6.extra_share(LABS[key]['rules']) if extra_files(key) else Share()


# ───────────── approval — VS Code 1 ─────────────
def build_approval(folder):
    """VS Code 1 실전반 판 학생 랩 폴더 하나(규칙 파일 끝에 extra 줄)와 그 옆 정비 시스템을 짓는다 → 폴더. 추가 단계의 자료(extra/)는 build_course가 쓴다
    (이 함수를 받아 짓는 VS Code 2에 들지 않게). 통합반 판은 build_course가 이 폴더에서 share('approval')를 뺀다."""
    folder = Path(folder)
    S6.build_mcp(folder)                                  # 6회차 VS Code 2 학생 랩(자료 · 배관 · 정비 시스템) — 아래에서 app/features를 그 강사 판으로
    for p in S6.student_paths(folder):
        p.unlink()
    for rel, text in S6.mcp_reference('통합반').items():
        write(folder / rel, text)
    write(folder / 'data' / D.REQUEST_FORM_FILE, D.REQUEST_FORM)
    write(folder / EXPECTED, D.REQUEST_EXPECTED_BLANK)
    write(folder / 'app/utils/approval.py', (HERE / 'lab_approval.py').read_text(encoding='utf-8'))
    write(folder / 'run.py', run_source(LABS['approval']['name'], 'session8_approval'))
    write_metadata(folder, LABS['approval']['title'], '', extra_rules=rules_for('approval', '실전반'), readme_file=False)
    write_system(folder.parent / SYSTEM)
    request_answer(D.APPROVAL_TASKS)                      # 강사 답안지의 원문 줄을 기록에서 찾을 수 있는지(못 찾으면 여기서 멈춘다)
    request_answer(D.PRACTICAL_APPROVAL_TASKS, practical=True)
    return folder


def approval_reference(course):
    """VS Code 1 강사 마지막 판 {랩 폴더 기준 경로: 글} — 6회차 강사 판에 등록 도구 허용 · 사람 승인 · 승인 대기에 보일 것, 점검 스킬의 초안 걸음, 지시의 정비 요청 줄, 3호기 답안지."""
    out = S6.mcp_reference('통합반')

    def open_register(value):
        value['mcp_servers']['maintenance-requests']['enabled_tools'] = ['list_requests', 'create_request']
        value['needs_approval'] = ['create_request']
        value['approval_view'] = APPROVAL_VIEW
    out[SETTINGS] = settings_edit(out[SETTINGS], open_register)
    if out['app/features/instructions.md'].count(INSTRUCTION_OLD) != 1:
        raise ValueError('6회차 강사 판 지시에서 「정비 요청을 거는 것처럼 … 직접 하지 않는다」 줄을 찾지 못했습니다 — 흐름 VS Code 1 6단계가 고치는 줄입니다.')
    out['app/features/instructions.md'] = out['app/features/instructions.md'].replace(INSTRUCTION_OLD, INSTRUCTION_NEW)
    skill = out[f'{FOLLOWUP}/SKILL.md']
    anchor = next((x for x in skill.split('\n') if x.startswith('8. ')), '')
    if not anchor.endswith(STEP8_TAIL) or skill.count(anchor) != 1:
        raise ValueError('6회차 점검 스킬: 8단계(정비 요청 읽기)의 끝 「정비 요청을 새로 걸지는 않는다.」를 찾지 못했습니다 — 초안 걸음을 더할 자리를 다시 봅니다.')
    out[f'{FOLLOWUP}/SKILL.md'] = skill.replace(anchor, anchor[:-len(STEP8_TAIL)] + '\n' + APPROVAL_STEP)
    fields = out[f'{FOLLOWUP}/result_fields.json']
    if fields.count(REQUEST_FIELD_OLD) != 1:
        raise ValueError('6회차 점검 스킬 결과의 형식: 「정비 요청」 칸 설명을 찾지 못했습니다.')
    out[f'{FOLLOWUP}/result_fields.json'] = fields.replace(REQUEST_FIELD_OLD, REQUEST_FIELD_NEW)
    if json.loads(out[f'{FOLLOWUP}/result_fields.json']).get('_', '').startswith('결과의 형식'):
        raise ValueError('점검 스킬 결과의 형식 메모(_)가 「결과의 형식 …」으로 시작합니다 — 실제 LLM이 그 머리말을 칸 이름으로 읽었습니다(6회차 v9). 머리말 없이 씁니다.')
    out[EXPECTED] = request_answer(D.APPROVAL_TASKS)
    if course == '실전반':
        out |= practical_approval(out)
    return out


def practical_approval(ref):
    """VS Code 1 실전반 추가 단계 뒤 — 답안지의 「승인할 사람」 칸, 승인할 사람을 정하는 코드(extra/의 정비 표준 작업 표를 읽는다)와 그 설정."""
    roles = {}
    for asset, task, do, values, why, sources in D.REQUEST_ANSWER + D.PRACTICAL_REQUEST_ANSWER:
        if asset in D.PRACTICAL_APPROVAL_TASKS and do == D.YES:
            roles[(asset, task)] = {'승인할 사람': who(task)}
    return {EXPECTED: request_answer(D.PRACTICAL_APPROVAL_TASKS, roles, practical=True),
            'app/features/approval_roles.py': (PRACTICAL_REF / 'approval_roles.py').read_text(encoding='utf-8'),
            SETTINGS: settings_edit(ref[SETTINGS], lambda v: v.update({'approval_roles': 'app/features/approval_roles.py'}))}


def standard_rows():
    lines = [x for x in D.STANDARD_WORK.splitlines() if x.strip() and not x.startswith('#')]
    return {r['정비']: r for r in csv.DictReader(lines)}


def who(task):
    row = standard_rows().get(task)
    return D.STOP_APPROVER if row is None or float(row['설비 정지 시간']) > 0 else D.DEFAULT_APPROVER


# ───────────── review — VS Code 2 ─────────────
def build_review(folder):
    """VS Code 2 실전반 판 학생 랩 폴더 하나와 그 옆 정비 시스템을 짓는다 — VS Code 1 강사 마지막 판에서 시작한다 → 폴더(추가 단계의 extra/는 build_course가 쓴다)."""
    folder = Path(folder)
    build_approval(folder)
    for p in S6.student_paths(folder):
        p.unlink()
    for rel, text in approval_reference('통합반').items():
        if rel == EXPECTED:      # VS Code 1 강사 답안지 그대로, 맨 윗줄만 이 랩의 채점이 읽는 꼴로(data_session8.REQUEST_EXPECTED_EVAL_HEAD)
            if not text.startswith(D.REQUEST_EXPECTED_BLANK):
                raise ValueError(f'{EXPECTED}: VS Code 1 강사 답안지가 빈 답안지 윗줄로 시작하지 않습니다.')
            text = D.REQUEST_EXPECTED_EVAL_HEAD + text[len(D.REQUEST_EXPECTED_BLANK):]
        write(folder / rel, text)
    write(folder / REVIEWER_DIR / 'instructions.md', D.REVIEWER_INSTRUCTIONS_BLANK)
    write(folder / REVIEWER_DIR / 'agent.json', D.REVIEWER_SETTINGS)
    write(folder / 'app/utils/chain.py', (HERE / 'lab_chain.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/evaluate.py', (HERE / 'lab_eval.py').read_text(encoding='utf-8'))
    write(folder / 'run.py', run_source(LABS['review']['name'], 'session8_review'))
    write_metadata(folder, LABS['review']['title'], '', extra_rules=rules_for('review', '실전반'), readme_file=False)
    write_system(folder.parent / SYSTEM)
    request_answer([a for a, *_ in D.REQUEST_ANSWER])
    return folder


def review_reference(course):
    """VS Code 2 강사 마지막 판 — VS Code 1 강사 판에 설비 셋의 답안지, 점검 스킬의 검사 스크립트과 그것을 돌리는 걸음, 검토자 지시 · 설정 · 검토 스킬, 잇기 설정."""
    out = approval_reference('통합반')
    assets = list(dict.fromkeys(a for a, *_ in D.REQUEST_ANSWER))
    out[EXPECTED] = request_answer(assets, task=True)
    out[f'{FOLLOWUP}/scripts/check_drafts.py'] = (REVIEW_REF / 'skills/inspection-followup/scripts/check_drafts.py').read_text(encoding='utf-8')
    for p in sorted((REVIEW_REF / 'skills/draft-review').rglob('*')):
        if p.is_file():
            out[f'{SKILLS}/draft-review/{p.relative_to(REVIEW_REF / "skills/draft-review").as_posix()}'] = p.read_text(encoding='utf-8')
    out[REVIEWER_DIR + '/instructions.md'] = (REVIEW_REF / 'reviewer_instructions.md').read_text(encoding='utf-8')
    out[REVIEWER_DIR + '/agent.json'] = settings_edit(D.REVIEWER_SETTINGS, lambda v: v.update({'mcp_servers': REVIEWER_SERVERS}))
    out[SETTINGS] = settings_edit(out[SETTINGS], lambda v: v.update({'chain': CHAIN}))
    if course == '실전반':
        out |= practical_review(assets)
    return out


def practical_review(assets):
    """VS Code 2 실전반 추가 단계 뒤 — 답안지의 정비 시간 · 부품 칸(정비 표준 작업 표대로), 표와 대 보는 검사 스크립트(extra/의 표를 읽는다)."""
    table = standard_rows()
    extra = {}
    for asset, task, do, values, why, sources in D.REQUEST_ANSWER:
        if do == D.YES:
            row = table[task]
            extra[(asset, task)] = {'hours': row['정비 시간'], 'parts': row['부품']}
    return {EXPECTED: request_answer(assets, extra, task=True),
            f'{FOLLOWUP}/scripts/check_drafts.py': (PRACTICAL_REF / 'check_drafts.py').read_text(encoding='utf-8')}


LABS = {
    'approval': dict(name='approval-lab', id='integrated-08-approval', title='정비 요청을 사람이 승인한 것만 거는 에이전트로 키우기',
                     build=build_approval, reference=approval_reference, rules=APPROVAL_RULES, siblings=(SYSTEM,),
                     commands={'load', 'tools', 'agent', 'ask', 'server-tools', 'call', 'pending', 'approve', 'edit', 'reject'},
                     tools=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines', 'open_skill', 'find_inspections', 'list_requests'],
                     tools_reference=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines', 'open_skill', 'find_inspections', 'list_requests',
                                      'create_request']),
    'review': dict(name='review-eval-lab', id='integrated-08-review-eval', title='검사 스크립트와 검토자 에이전트를 붙인 멀티 에이전트로 키우고 여러 번 채점해 견주기',
                   build=build_review, reference=review_reference, rules=REVIEW_RULES, siblings=(SYSTEM,),
                   commands={'load', 'tools', 'agent', 'ask', 'eval', 'server-tools', 'call', 'pending', 'approve', 'edit', 'reject'},
                   tools=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines', 'open_skill', 'find_inspections', 'list_requests', 'create_request'],
                   tools_reference=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines', 'open_skill', 'run_skill_script', 'find_inspections',
                                    'list_requests', 'create_request']),
}


def lab_id(key, course):
    return LABS[key]['id'].replace('integrated', COURSES[course]['prefix'], 1)


def validate(folder, key, course):
    """구조 검사와 반 검사(실전반 S6.extra_errors · 통합반 integrated_errors), 묶기 · verify_packages, 강사 답이 학생 폴더에 그대로 든 것이 없는지 → 목록 항목."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    issues += (S6.extra_errors(folder, extra_files(key), EXTRA_MARKS[key], LABS[key]['siblings']) if course == '실전반'
               else integrated_errors(folder, share(key), EXTRA_MARKS[key]))
    if issues:
        raise ValueError(issues)
    siblings = LABS[key]['siblings']
    pack(folder, siblings=siblings)
    from verify_packages import check_zip
    problems = check_zip(folder.parent / (folder.name + '.zip'), folder, siblings=siblings)[0]
    if problems:
        raise ValueError(problems)
    reference = LABS[key]['reference'](course)
    leaked = [rel for rel, text in reference.items() if (folder / rel).is_file() and (folder / rel).read_text(encoding='utf-8') == text
              and rel in answer_files(key)]
    if leaked:
        raise ValueError(f'학생 폴더에 강사 답이 그대로 들어 있습니다: {leaked}')
    return entry(lab_id(key, course), course, SESSION, LABS[key]['title'], COURSES[course]['version'], folder,
                 guide_steps=[s['name'] for s in GD.guide(key, folder)[0]], **({'siblings': list(siblings)} if siblings else {}))


def answer_files(key):
    """그 랩에서 학생이 짓는 답 — 학생 폴더에 강사 판 그대로 있으면 안 되는 파일."""
    if key == 'approval':
        return {SETTINGS, EXPECTED, f'{FOLLOWUP}/SKILL.md', 'app/features/instructions.md'}
    return {SETTINGS, EXPECTED, f'{FOLLOWUP}/scripts/check_drafts.py', REVIEWER_DIR + '/instructions.md',      # 점검 스킬 본문은 VS Code 2가 고치지 않는다(검사 스크립트는 잇기가 돌린다)
            REVIEWER_DIR + '/agent.json', f'{SKILLS}/draft-review/SKILL.md'}


def write_guide(key, folder):
    """랩 가이드를 랩 폴더 옆에 쓰고(실습 ZIP에도 든다) 단계 · 명령 · 정답 보기를 본다. 추가 단계 가이드 글을 돌려준다(write_extra_guide가 쓴다)."""
    lab = LABS[key]
    if (GD.TASK_3, GD.TASK_2) != (TASK_3, TASK_2):
        raise ValueError('session8_lab_guides의 맡길 일 글(TASK_3 · TASK_2)이 이 생성기의 것과 다릅니다.')
    steps, text = GD.guide(key, folder)
    bad = GD.checks(text, steps, lab['commands'])
    extra_steps, start, extra_text = GD.extra_guide(key, folder)
    bad += GD.checks(extra_text, extra_steps, lab['commands'], start)
    if bad:
        raise ValueError(f'{folder.name} 가이드:\n- ' + '\n- '.join(bad))
    write(F.guide_path(folder), text)
    return extra_text


def build_course(key, where, course):
    """그 과정 판 학생 랩 폴더와 옆 정비 시스템을 where에 짓고 묶어 검사한다 → (폴더, 추가 단계 가이드 글, 목록 항목). 실전반 판을 짓고(extra/ · 가이드까지),
    통합반이면 실전반 몫(share)을 뺀다."""
    folder = LABS[key]['build'](Path(where) / LABS[key]['name'])
    S6.write_extra(folder, extra_files(key))
    extra_guide = write_guide(key, folder)
    if course == '통합반':
        to_integrated(folder, share(key))
    return folder, extra_guide, validate(folder, key, course)


def build_all(key, where):
    """두 반 판을 where/<과정>/에 짓고, 실전반 실습 ZIP에서 실전반 몫을 뺀 것이 통합반 실습 ZIP과 바이트까지 같은지 본다
    → ({과정: 랩 폴더}, 추가 단계 가이드 글, 목록 항목들)."""
    folders, items = {}, []
    for course in COURSES:
        folders[course], extra_guide, item = build_course(key, Path(where) / course, course)
        items.append(item)
    zips = {course: folder.parent / (folder.name + '.zip') for course, folder in folders.items()}
    same_zip(zips['실전반'], zips['통합반'], LABS[key]['name'], share(key))
    return folders, extra_guide, items


def write_extra_guide(key, guide_text, where):
    """실전반에만 내는 추가 단계 가이드를 where에 쓴다 → 그 경로. 그 자리에 앞 판(v1)의 덧붙임 ZIP이 남아 있으면 지운다(자료는 이제 실습 ZIP의 extra/에 있다)."""
    name = LABS[key]['name']
    guide = Path(where) / (name + ADDON + F.GUIDE_SUFFIX)
    write(guide, guide_text)
    old = Path(where) / (name + ADDON + '.zip')
    if old.exists():
        old.unlink()
        print(f'{old} — 앞 판의 덧붙임 ZIP을 지움(자료는 실습 ZIP의 extra/에 있다)')
    return guide


def generate(key, dest=None, apply=False):
    lab = LABS[key]
    if dest is not None:
        parent = Path(dest).resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            raise SystemExit('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        if any((parent / c).exists() for c in COURSES):
            raise SystemExit(f'{parent}에 과정 폴더(통합반 · 실전반)가 이미 있습니다. 다른 --dest를 씁니다.')
        folders, extra_guide, _ = build_all(key, parent)
        print(write_extra_guide(key, extra_guide, parent / '실전반' / ADDON_DIR))
        for folder in folders.values():
            print(folder)
        return 0
    work = ROOT / '작업/검사/session8-projects'
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix='publish-') as temp:
        folders, extra_guide, _ = build_all(key, Path(temp) / 'out')
        items = []
        for course, info in COURSES.items():
            folder = folders[course]
            home = info['home'] / '랩'
            target = home / lab['name']
            if target.exists():
                shutil.rmtree(target)
            home.mkdir(parents=True, exist_ok=True)
            shutil.copytree(folder, target)
            for name in lab['siblings']:
                if (home / name).exists():
                    shutil.rmtree(home / name)
                shutil.copytree(folder.parent / name, home / name)
            shutil.copyfile(folder.parent / (lab['name'] + '.zip'), home / (lab['name'] + '.zip'))
            shutil.copyfile(F.guide_path(folder), F.guide_path(target))
            items.append(validate(target, key, course))
        same_zip(COURSES['실전반']['home'] / '랩' / (lab['name'] + '.zip'), COURSES['통합반']['home'] / '랩' / (lab['name'] + '.zip'), lab['name'], share(key))
        register(items)
        print(write_extra_guide(key, extra_guide, COURSES['실전반']['home'] / ADDON_DIR))
    print(COURSES['통합반']['home'] / '랩' / lab['name'])
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('lab', choices=list(LABS))
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', help='작업/ 아래 새 폴더 — 통합반/ · 실전반/에 그 과정 판 학생 랩 폴더 · 정비 시스템 · 실습 ZIP, 실전반/덧붙임/(추가 단계 가이드)을 만든다')
    where.add_argument('--apply', action='store_true', help='두 과정의 정본 자리(산출물/<과정>/실습/08회차/랩 · 실전반 덧붙임/의 추가 단계 가이드)에 바꿔 끼우고 package-index에 등록한다')
    args = parser.parse_args(argv)
    return generate(args.lab, args.dest, args.apply)


if __name__ == '__main__':
    sys.exit(main())
