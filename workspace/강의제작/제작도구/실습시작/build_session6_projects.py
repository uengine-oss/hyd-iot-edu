"""6회차 VS Code 랩 둘을 짓는다 — 5회차에 만든 에이전트(5회차 VS Code 2 강사 마지막 판)를 받아, 일하는 방법은 스킬로(VS Code 1), 회사 시스템에 닿는 도구는
MCP 서버로(VS Code 2) 꺼내 쓰게 키운다. 실습 흐름은 구성/통합반/06회차/실습흐름.md(사용자 확정 12-10 — 부탁 글의 정본), 짜임은 작업 폴더 설계.md 4절.
가이드는 session6_lab_guides가 학생 가이드 새 틀(lab_guide)로 짓는다 — 랩 폴더 옆 <랩>_guide.html(실습 ZIP 안에도, 6-3 · 6-6), 추가 단계 가이드
<랩>_실전반덧붙임_guide.html(실전반에만 따로 낸다 — 실전반 산출물의 덧붙임/ 자리). 목록 항목에는 가이드의 단계 이름(guide_steps)을 실어 verify_packages가 가이드와 견준다.

    python build_session6_projects.py <skill|mcp> --dest 작업/<작업 폴더>/<새 폴더> [--completed [--course <과정> --from <랩 폴더>] [--key-file <파일>]]
    python build_session6_projects.py <skill|mcp> --apply [--completed …]     (정본 교체 — 메인이 판을 읽고 정한 뒤 한다)

- --dest는 두 반 판을 <새 폴더>/통합반/ · <새 폴더>/실전반/에 짓는다(그 안에 랩 폴더 · 옆 폴더 · 가이드 · 실습 ZIP, 실전반/덧붙임/에 추가 단계 가이드,
  --completed면 <새 폴더>/완성본/<과정>/). 목록(package-index.json)은 건드리지 않는다. --apply는 두 반을 짓고 검사한 뒤 두 과정의 정본 자리에 바꿔 끼우고 등록한다.

- skill — VS Code 1 「앞에서 만든 에이전트의 일하는 방법을 스킬로 나누고 점검 스킬 더하기」(skill-agent-lab). 5회차 VS Code 2 랩을 5회차 생성기
  (build_session5_projects.build_handover)로 지은 뒤 app/features를 그 랩의 강사 마지막 판(reference/session5_handover — 도구 넷 · 지시 · 설정 ·
  결과의 형식 · 결과 코드 · 값을 쓸 기준 · 답안지)으로 바꾸고, 6회차 몫을 더한다: 스킬 자리 app/features/skills/(이웃 스킬 둘 — 정기 정비 계획 · 예비 부품 구매),
  점검 기록 data/inspections/(설비 셋 두 건씩), 아침 담당 메모 data/notes/followup_memo.md, 정비팀 에이전트 app/features/maintenance_team/(지시 · 설정),
  점검 일의 빈 답안지 app/features/inspection_expected.csv, 스킬 배관 app/utils/skills.py(lab_skills.py 그대로)와 이 랩의 run.py(session6_skill/run.py).
  배관 app/utils/lab_agent.py · app/ui/agent_page.py는 5회차와 같은 파일이다(확장 자리 — lab_agent 머리 「확장」).
  학생 몫: 지시에서 경보를 처리할 때만 필요한 것 가르기 → 경보 스킬로 옮기기(결과의 형식 · 결과 코드도) → 점검 일의 답안지 → 점검 스킬 → 돌려 보기.
- mcp — VS Code 2 「점검 기록을 찾는 도구를 MCP 서버로 짓고, 정비팀의 서버와 함께 여러 에이전트에 연결하기」(mcp-agent-lab). (아래 build_mcp)
- 자료: data_session6.py. 강사 참조: reference/session6_skill/(지시 · 스킬 둘), 점검 일 답안지는 INSPECTION_ANSWER(기록의 글로 줄 번호를 찾아 짓는다).
  학생 폴더에는 들어가지 않고 완성본에만 들어간다(코딩랩 물음 5).
- 실전반(코딩랩 「실전반 덧붙임」): 두 반은 공통 과정이 같고 반마다 실습 ZIP을 받는다(사용자 「공통만 공통인 것만 공통으로 하지」 · 「반으로 나누셈」 2026-12-16).
  build는 실전반 판을 쓰고, 통합반 판은 그 폴더에서 실전반 몫(share — 랩 맨 위 extra/, 규칙 파일 끝의 extra 줄, 가이드 첫 단계 폴더 표의 extra 줄)을 뺀 것이다
  (project_layout.to_integrated). 추가 단계도 공통 과정의 명령(skill은 inspect)을 써서 추가 단계에서만 치는 명령은 없다. 두 반 실습 ZIP은 실전반 ZIP에서 실전반 몫을
  뺀 것이 통합반 ZIP과 바이트까지 같아야 한다(project_layout.same_zip). 실전반이 랩 끝에 더 하는 단계(추가 단계)의 자료는 실전반 ZIP 안 랩 맨 위 extra/에 든다
  (extra_files — skill은 아침 담당 메모 한 장 extra/followup_memo_overdue.md). mcp는 받을 자료가 없어 실전반 몫이 없다 — 두 반 ZIP이 바이트까지 같다.
  받은 원자료(data/)와 학생이 채우는 곳(app/)에는 섞지 않는다(코딩랩 물음 5). 실전반 판은 extra/가 정한 그대로이고 extra/ 밖(랩 폴더 옆 가이드 · 정비 시스템까지)에
  그 자료가 새어 있지 않고 제공 코드가 extra/를 가리키지 않는지(extra_errors), 통합반 판은 실전반 몫이 하나도 남지 않았는지(project_layout.integrated_errors) 묶기 전에 본다.
  2 · 3 · 4회차와 같은 짜임이다. 앞 판(v1)의 실전반 덧붙임 ZIP(<랩>_실전반덧붙임.zip)은 없앴다 — --apply가 그 자리에 남은 옛 ZIP을 지운다.
- --completed: <랩>-completed.zip을 과정마다 그 과정 판의 받은 폴더 위에 짓는다(통합반은 실전반 몫 없이, 실전반은 extra/까지) — 강사 판(또는 --from 폴더의
  app/features · app/features/skills · 답 기록)을 얹고 COMPLETED_RUNS(실전반은 PRACTICAL_RUNS까지)를 돌려 답 기록을 싣고, 새 폴더에 풀어 키 없이 같은 결과인지 본다
  (5회차 생성기와 같은 길 — fingerprint · fresh_check). --from은 녹화 · 시험 한 바퀴를 끝낸 한 과정의 폴더라 --course로 그 과정을 함께 댄다(실전반 한 바퀴의 끝 판을
  통합반 완성본에 얹으면 추가 단계 몫이 통합반에 든다). 답 기록에 없는 실행은 --key-file이 있을 때만 수업 모델을 부른다(유료).

판: 통합반 v3 — v2에서 실전반 몫을 뺀 판(2026-12-16 반마다 나눔 — workspace 269e041d). 실전반은 v2 그대로이고 공통 과정의 파일은 두 반이 같다.
"""
from pathlib import Path
import argparse
import contextlib
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'reference'))
import build_session5_projects as B5       # noqa: E402
import data_session5_agent as D5           # noqa: E402
import data_session6 as D                  # noqa: E402
import lab_frame as F                      # noqa: E402
import lab_guide as L                      # noqa: E402
import session6_lab_guides as GD           # noqa: E402
from lab_package import PRIVATE, ROOT, entry, pack, register, student_files, write_zip    # noqa: E402
from project_layout import (DB_RULE, EXTRA_FOLDER, EXTRA_RULE, GUIDE, Share, errors, integrated_errors, join_rules, rules_piece, same_zip,      # noqa: E402
                            to_integrated, write_metadata)
from rehearsal_order import git_bash      # noqa: E402

SESSION = '온라인 06회차'
COURSES = {'통합반': dict(home=F.OUT / '통합반/실습/06회차', prefix='integrated', version='v3-lab'),
           '실전반': dict(home=F.OUT / '실전반/실습/06회차', prefix='practical', version='v2-practical')}
ADDON = '_실전반덧붙임'      # 실전반에만 내는 추가 단계 가이드의 이름 꼬리 — <랩>_실전반덧붙임_guide.html(작업자 쪽 파일 이름 — 학생 글에는 쓰지 않는다)
ADDON_DIR = '덧붙임'          # 실전반 산출물에서 그 가이드를 두는 자리 — 랩/ 옆(실전반/실습/06회차/덧붙임/)
COMPLETED_DIR = B5.COMPLETED_DIR
REF = HERE / 'reference/session6_skill'
REF5 = HERE / 'reference/session5_handover'
SKILLS = 'app/features/skills'

# 규칙 파일의 랩별 줄 — 랩 DB(5회차와 같은 근거) · LLM을 부르는 명령. 스킬 자리는 app/features 안(app/features/skills/)이라 공통 규칙이 덮는다 —
# 처음 두었던 .agents/skills/는 Codex가 제 스킬 자리로 읽어 랩의 스킬을 제 목록에 넣었다(v3 장난감 시험의 Codex 세션 기록, 랩 검토 v4 3번)
LLM_RULE = ('- LLM을 부르는 명령(`python run.py agent` · `python run.py inspect`)은 사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력과 '
            '`output/`의 결과로 확인한다. AI의 실행 환경에서는 그 LLM에 닿지 못한다.')
SKILL_RULES = DB_RULE + '\n' + LLM_RULE      # 두 반 공통 랩별 줄 — 실전반 판은 그 뒤에 extra 줄(project_layout.EXTRA_RULE)을 붙인다(rules_for · share)

# 5회차 강사 마지막 판을 받아 시작한다 — 그 파일 머리의 「한 판」 말만 이 랩의 말로 바꾼다(바꿀 글이 꼭 한 번 있어야 한다)
START_FROM_5 = {
    'tools.py': [('「그래서 무엇을 하나」까지 넘기는 에이전트의 한 판.', '「그래서 무엇을 하나」까지 넘기는 에이전트의 도구.', 1)],
    'instructions.md': [('「그래서 무엇을 하나」까지 넘기는 에이전트의 한 판', '「그래서 무엇을 하나」까지 넘기는 에이전트의 지시', 1)],
    'agent.json': [], 'expected.csv': [], 'result_fields.json': [], 'value_limits.json': [], 'result.py': [],
}

# 점검 일의 강사 답안지 — (설비, 할 일, 담당, 기한, 조건, 원문 [(기록 날짜, 그 줄에 있어야 할 글) …]). 원문 줄 번호는 기록의 글에서 찾는다(기록을 고치면 따라간다).
# 기준은 아침 담당 메모: 끝난 일은 빼고, 담당 · 기한이 기록에 없으면 미정, 조건이 붙은 일은 조건, 원문 줄.
# 뒤 기록의 「남은 일」에는 이번에 새로 생긴 일만 있고, 앞에서 넘어온 일의 형편은 「지난 점검에서 남은 일」에만 있다(현장 양식 — 랩 검토 v4 4번).
# 그래서 넘어온 일은 두 기록을 이어 봐야 나오고, 원문은 앞 기록의 그 일 줄과 뒤 기록의 형편 줄 둘이다.
INSPECTION_ANSWER = [
    ('HYD-01', '리턴 필터 엘리먼트 교체', '미정', '11/20', '', [('2026-11-10', '1. 리턴 필터 엘리먼트 교체 — 11/20까지')]),
    ('HYD-01', '구동 모터 베어링 진동 측정', '박정훈', '12/8 정기 점검 때', '진동이 기준을 넘으면 베어링 교체를 정한다', [('2026-11-10', '2. 구동 모터 베어링 진동 측정')]),
    ('HYD-01', '주 펌프(A) 축 씰 누유 지켜보기', '미정', '12/8 정기 점검 때', '누유가 늘었으면 씰 교체를 정한다',
     [('2026-10-13', '2. 주 펌프(A) 축 씰 누유 지켜보기'), ('2026-11-10', '- 펌프 씰: 누유는 그대로')]),
    ('HYD-01', '어큐뮬레이터 봉입 압력 측정', '미정', '미정', '압력 게이지가 수리에서 돌아오면',
     [('2026-10-13', '3. 어큐뮬레이터 봉입 압력 측정'), ('2026-11-10', '- 어큐뮬레이터: 게이지가 아직 수리 중')]),
    ('HYD-03', '커플링 탄성체 교체', '최현우', '미정', '부품이 들어오면(입고 예정 11/18)',
     [('2026-10-15', '2. 커플링 탄성체 교체'), ('2026-11-12', '- 커플링 탄성체: 부품이 아직')]),
    ('HYD-03', '전환 밸브 솔레노이드 코일 교체', '김민수', '11/19', '', [('2026-11-12', '1. 전환 밸브 솔레노이드 코일 교체')]),
    ('HYD-03', '어큐뮬레이터 질소 보충', '미정', '12/10 정기 점검 때', '', [('2026-11-12', '2. 어큐뮬레이터 질소 보충')]),
]
INSPECTION_COLUMNS = ['설비', '할 일', '담당', '기한', '조건', '원문']
# VS Code 2 ⑩ — 1호기 남은 정비마다 이미 걸린 정비 요청(정비 시스템 requests.csv). 어큐뮬레이터 측정 자체에는 요청이 없고, 그 조건인 게이지 수리 요청이 진행 중이다.
REQUEST_ANSWER = {'리턴 필터 엘리먼트 교체': 'MR-2611-004(대기)', '구동 모터 베어링 진동 측정': '아직 요청 없음',
                  '주 펌프(A) 축 씰 누유 지켜보기': '아직 요청 없음',
                  '어큐뮬레이터 봉입 압력 측정': '아직 요청 없음(측정의 조건인 압력 게이지 수리는 MR-2610-013 진행 중)'}


REQUEST_COLUMNS = ['같은 일의 정비 요청', '필요한 다른 일의 정비 요청']      # 끝 판 답안지의 두 칸 — 확정 대본 10절이 부르는 이름
REQUEST_NEEDED = {'어큐뮬레이터 봉입 압력 측정': ('아직 요청 없음', '어큐뮬레이터 압력 게이지 수리 MR-2610-013(진행 중)')}


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def line_of(text, needle, where):
    hits = [i for i, line in enumerate(text.split('\n'), 1) if needle in line]
    if len(hits) != 1:
        raise ValueError(f'{where}: 「{needle}」가 든 줄이 {len(hits)}개입니다(하나여야 한다) — 강사 답안지의 원문 줄을 찾지 못했습니다.')
    return hits[0]


def inspection_answer(requests=False):
    """강사 답안지 CSV — 원문 칸은 기록의 파일 이름:줄(기록 글에서 그 줄을 찾는다 — VS Code 1은 data/inspections/, VS Code 2는 정비 시스템에 같은 이름으로 있다).
    requests면 VS Code 2 ⑩의 「정비 요청」 칸을 더한다(1호기만 채운다 — 흐름 ⑩이 1호기로 넓힌다)."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(INSPECTION_COLUMNS + (['정비 요청'] if requests else []))
    for asset, task, who, due, cond, sources in INSPECTION_ANSWER:
        where = ' · '.join(f'{D.record_name(asset, day)}:{line_of(D.record_text(asset, day), needle, D.record_name(asset, day))}' for day, needle in sources)
        row = [asset, task, who, due, cond, where]
        w.writerow(row + ([REQUEST_ANSWER[task] if asset == 'HYD-01' else ''] if requests else []))
    return out.getvalue()


def inspection_answer_final():
    """끝 판 답안지 — 정비 요청을 같은 일의 요청과 필요한 다른 일의 요청 두 칸으로 나눈다(1호기만 채운다)."""
    head, *rows = csv.reader(io.StringIO(inspection_answer(requests=True)))
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(head[:-1] + REQUEST_COLUMNS)
    for r in rows:
        w.writerow(r[:-1] + list(REQUEST_NEEDED.get(r[1], (r[-1], '')) if r[0] == 'HYD-01' else ('', '')))
    return out.getvalue()


def from_5():
    """5회차 VS Code 2 강사 마지막 판 {파일 이름: 글} — 머리의 「한 판」 말만 바꿈."""
    return {name: B5.renamed((REF5 / name).read_text(encoding='utf-8'), pairs, f'reference/session5_handover/{name}')
            for name, pairs in START_FROM_5.items()}


def run_source(name, source):
    return B5.renamed((HERE / source / 'run.py').read_text(encoding='utf-8'),
                      [('# @UTF8_OUT@\n', F.UTF8_OUT, 1), ('@COMPLETED_ZIP@', f'{name}-completed.zip', 1)], f'{source}/run.py')


def check_records():
    """VS Code 1이 받는 기록이 정비 시스템의 그 설비 가장 최근 두 건과 같은가(VS Code 2 6단계의 「VS Code 1에서 본 그 두 건」)."""
    for asset in ('HYD-01', 'HYD-02', 'HYD-03'):
        days = sorted(d for a, d in D.RECORDS if a == asset)
        lab = sorted(d for a, d in D.LAB1_RECORDS if a == asset)
        if days[-2:] != lab:
            raise ValueError(f'{asset}: VS Code 1이 받는 기록 {lab}이 정비 시스템의 가장 최근 두 건 {days[-2:]}과 다릅니다.')


def build_skill(folder, base_graph=D5.BASE_GRAPH):
    """VS Code 1 실전반 판 학생 랩 폴더 하나를 folder에 쓴다(규칙 파일 끝에 extra 줄) → 폴더. 추가 단계의 자료(extra/)는 여기서 쓰지 않는다 — 이 함수를 받아 짓는
    VS Code 2 · 8회차 랩에 들지 않게, 그 랩의 extra는 build_course가 쓴다(write_extra). 통합반 판은 build_course가 이 폴더에서 share('skill')를 뺀다."""
    folder = Path(folder)
    check_records()
    B5.build_handover(folder, base_graph)                 # 5회차 VS Code 2 랩(자료 · 배관) — 아래에서 app/features · run.py · 규칙 파일을 바꾼다
    if (folder / EXTRA_FOLDER).exists():                  # 5회차 랩의 추가 단계 자료(5회차 생성기가 extra/를 짓는 판) — 6회차 랩의 extra/는 6회차 자료만 담는다
        shutil.rmtree(folder / EXTRA_FOLDER)
    shutil.rmtree(folder / 'app/features')
    for name, text in from_5().items():
        write(folder / 'app/features' / name, text)
    write(folder / 'app/features' / D.INSPECTION_EXPECTED_FILE, D.INSPECTION_EXPECTED_BLANK)
    write(folder / 'app/features' / D.TEAM_FOLDER / 'instructions.md', D.TEAM_INSTRUCTIONS)
    write(folder / 'app/features' / D.TEAM_FOLDER / 'agent.json', D.TEAM_SETTINGS)
    for name, text in D.NEIGHBOR_SKILLS.items():
        write(folder / SKILLS / name / 'SKILL.md', text)
    for name, text in D.inspections(D.LAB1_RECORDS).items():
        write(folder / 'data/inspections' / name, text)
    write(folder / 'data' / D.FOLLOWUP_MEMO_FILE, D.FOLLOWUP_MEMO)
    write(folder / 'app/utils/skills.py', (HERE / 'lab_skills.py').read_text(encoding='utf-8'))
    write(folder / 'run.py', run_source(LABS['skill']['name'], 'session6_skill'))
    write_metadata(folder, LABS['skill']['title'], '', extra_rules=rules_for('skill', '실전반'), readme_file=False)
    inspection_answer()                                   # 강사 답안지의 원문 줄을 기록에서 찾을 수 있는지(못 찾으면 여기서 멈춘다)
    return folder


def skill_reference(course):
    """VS Code 1 강사 마지막 판 {랩 폴더 기준 경로: 글} — app/features(5회차 판에서 결과의 형식 · 결과 코드를 경보 스킬로 옮기고, 지시는 어느 일에서나 같은 몫만)와 스킬 둘."""
    five = from_5()
    out = {f'app/features/{n}': five[n] for n in ('tools.py', 'agent.json', 'expected.csv', 'value_limits.json')}
    out['app/features/instructions.md'] = (REF / 'instructions.md').read_text(encoding='utf-8')
    out['app/features/' + D.INSPECTION_EXPECTED_FILE] = inspection_answer()
    out['app/features/' + D.TEAM_FOLDER + '/instructions.md'] = D.TEAM_INSTRUCTIONS
    out['app/features/' + D.TEAM_FOLDER + '/agent.json'] = D.TEAM_SETTINGS
    alarm = f'{SKILLS}/cooler-alarm-response'
    out[f'{alarm}/SKILL.md'] = (REF / 'skills/cooler-alarm-response/SKILL.md').read_text(encoding='utf-8')
    alarm_form = json.loads((REF5 / 'result_fields.json').read_text(encoding='utf-8'))
    # 메모 줄(_)이 「결과의 형식 — …」으로 시작하면 모델이 그것을 칸 이름으로 읽어 「결과의 형식」 칸을 더 적었다(v8 · v9 실제 LLM — 경보 다섯 가운데 넷).
    # 배관의 형식 머리(「## 결과의 형식」)는 5회차와 같은 파일이라 두고, 스킬로 옮기는 이 랩의 형식에서만 메모 줄의 머리말을 뗀다
    if not alarm_form.get('_', '').startswith('결과의 형식 — '):
        raise ValueError(f'{REF5 / "result_fields.json"}: 메모 줄(_)이 「결과의 형식 — 」으로 시작하지 않습니다 — 떼어 낼 머리말을 다시 봅니다.')
    alarm_form['_'] = alarm_form['_'][len('결과의 형식 — '):]
    out[f'{alarm}/result_fields.json'] = json.dumps(alarm_form, ensure_ascii=False, indent=2) + '\n'

    out[f'{alarm}/result.py'] = (REF5 / 'result.py').read_text(encoding='utf-8')
    for p in sorted((REF / 'skills/inspection-followup').rglob('*')):
        if p.is_file():
            out[f'{SKILLS}/inspection-followup/{p.relative_to(REF / "skills/inspection-followup").as_posix()}'] = p.read_text(encoding='utf-8')
    for name, text in D.NEIGHBOR_SKILLS.items():
        out[f'{SKILLS}/{name}/SKILL.md'] = text
    if course == '실전반':
        out |= practical_skill(out)
    return out


# ───────────── 실전반 강사 판 — 추가 단계가 바꾸는 곳만(통합반 강사 판 위에) ─────────────
PRACTICAL_REF = HERE / 'reference/session6_practical'
BASE_DAY = '2026-11-24'          # 실전반 기준일 — extra/의 아침 담당 메모(data_session6.OVERDUE_MEMO)와 맡기는 글의 받는 날(session6_skill/run.py RECEIVE_DAY)이 같아야 한다
OVERDUE_ANSWER = {('HYD-01', '리턴 필터 엘리먼트 교체'): '4일 지남', ('HYD-01', '구동 모터 베어링 진동 측정'): '아님',
                  ('HYD-01', '주 펌프(A) 축 씰 누유 지켜보기'): '아님', ('HYD-03', '전환 밸브 솔레노이드 코일 교체'): '5일 지남',
                  ('HYD-03', '어큐뮬레이터 질소 보충'): '아님'}      # 기한이 미정인 일은 비운다
OVERDUE_STEP = ('7. 남은 일마다 기한이 지났는지와 며칠 지났는지는 이 스킬 폴더의 프로그램(scripts/overdue.py)을 기준일과 기한들로 돌려(run_skill_script) '
                '그 결과를 그대로 쓴다. 기준일은 맡긴 글에 적힌, 아침 담당이 이 목록을 받는 날이다. 기한이 미정인 일은 계산하지 않고 비운다.')


def practical_skill(ref):
    """VS Code 1 실전반 추가 단계 뒤의 점검 스킬 — 계산 프로그램 · 그것을 돌리는 걸음 · 결과의 「기한 지남」 · 답안지의 「기한 지남」 칸(1호기)."""
    base = f'{SKILLS}/inspection-followup'
    skill = ref[f'{base}/SKILL.md']
    anchor = '6. 남은 일마다 그 일이 적힌 기록의 파일과 줄 번호를 붙인다(기록마다 줄 앞에 붙은 번호).'
    if skill.count(anchor) != 1:
        raise ValueError('실전반 점검 스킬: 걸음을 더할 자리(6단계 줄)를 찾지 못했습니다.')
    if BASE_DAY not in D.OVERDUE_MEMO or f"RECEIVE_DAY = '{BASE_DAY}" not in (HERE / 'session6_skill/run.py').read_text(encoding='utf-8'):
        raise ValueError(f'실전반 기준일 {BASE_DAY}이 extra/의 아침 담당 메모(data_session6.OVERDUE_MEMO)와 session6_skill/run.py RECEIVE_DAY(맡기는 글의 받는 날)에 같게 있어야 합니다.')
    fields = json.loads(ref[f'{base}/result_fields.json'])
    fields['남은 정비'] = fields['남은 정비'] + ', 「기한 지남」(기한이 지났으면 며칠 지났는지, 지나지 않았으면 아님, 기한이 미정이면 빈 글)'
    rows = list(csv.reader(io.StringIO(ref['app/features/' + D.INSPECTION_EXPECTED_FILE])))
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(rows[0] + ['기한 지남'])
    for row in rows[1:]:
        w.writerow(row + [OVERDUE_ANSWER.get((row[0], row[1]), '')])
    return {f'{base}/SKILL.md': skill.replace(anchor, anchor + '\n' + OVERDUE_STEP),
            f'{base}/result_fields.json': json.dumps(fields, ensure_ascii=False, indent=2) + '\n',
            f'{base}/scripts/overdue.py': (PRACTICAL_REF / 'skill/overdue.py').read_text(encoding='utf-8'),
            'app/features/' + D.INSPECTION_EXPECTED_FILE: out.getvalue()}


def without_functions(text, names):
    """파이썬 글에서 그 이름의 맨 위 함수들을 지운다(실전반 VS Code 2 — 그래프 도구를 서버로 옮긴 뒤의 tools.py)."""
    import ast
    tree = ast.parse(text)
    lines = text.split('\n')
    spans = [(n.lineno - 1 - len(n.decorator_list), n.end_lineno) for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    if len(spans) != len(names):
        raise ValueError(f'tools.py에서 지울 함수 {names} 가운데 없는 것이 있습니다.')
    for start, end in sorted(spans, reverse=True):
        while end < len(lines) and not lines[end].strip():
            end += 1
        del lines[start:end]
    return '\n'.join(lines)


# ───────────── mcp — VS Code 2 ─────────────
REF6 = HERE / 'reference/session6_mcp'
SYSTEM = D.SYSTEM_FOLDER
SERVER_FILE = 'app/features/inspection_server.py'
MCP_LLM_RULE = ('- LLM을 부르는 명령(`python run.py agent` · `python run.py ask` · `python run.py fleet`)은 사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력과 '
                '`output/`의 결과로 확인한다. AI의 실행 환경에서는 그 LLM에 닿지 못한다.')
MCP_RULES = DB_RULE + '\n' + MCP_LLM_RULE
SERVERS_MINE = {'inspection-records': {'command': 'python', 'args': [SERVER_FILE]},
                'maintenance-requests': {'url': 'http://127.0.0.1:8765/mcp', 'enabled_tools': ['list_requests']}}
SERVERS_TEAM = {'inspection-records': {'command': 'python', 'args': [SERVER_FILE]}}
TASK_1, TASK_TEAM, TASK_GRAPH = GD.TASK_1, GD.TASK_TEAM, GD.TASK_GRAPH
TEAM = ['--agent', 'maintenance_team']      # 맡길 일 글은 가이드 원고 한 곳이 갖는다(가이드 명령 · 완성본 실행 · 시험 ③이 같은 글)
GRAPH_SERVER = {'knowledge-graph': {'command': 'python', 'args': ['app/features/graph_server.py']}}


def build_mcp(folder, base_graph=D5.BASE_GRAPH):
    """VS Code 2 학생 랩 폴더 하나와 그 옆 정비 시스템 폴더를 짓는다 → 폴더. VS Code 1 강사 마지막 판에서 시작하고,
    점검 기록은 랩 폴더 밖(정비 시스템)으로 옮긴다 — 에이전트가 거기 닿는 문은 서버 하나다(설계 4절). 추가 단계는 받을 자료가 없어 extra/가 없고,
    규칙 파일에도 extra 줄이 없다 — 실전반 몫이 없어 두 반 판이 같다(share('mcp')가 빈다)."""
    folder = Path(folder)
    build_skill(folder, base_graph)
    for p in student_paths(folder):
        p.unlink()
    for rel, text in skill_reference('통합반').items():
        write(folder / rel, text)
    shutil.rmtree(folder / 'data/inspections')
    write(folder / SERVER_FILE, (HERE / 'session6_mcp/inspection_server_blank.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/mcp_client.py', (HERE / 'lab_mcp.py').read_text(encoding='utf-8'))
    write(folder / 'app/utils/mcp_server.py', (HERE / 'lab_mcp_server.py').read_text(encoding='utf-8'))
    write(folder / 'run.py', run_source(LABS['mcp']['name'], 'session6_mcp'))
    write_metadata(folder, LABS['mcp']['title'], '', extra_rules=MCP_RULES, readme_file=False)
    write_system(folder.parent / SYSTEM)
    return folder


def build_mcp_lab(folder, base_graph=D5.BASE_GRAPH):
    """VS Code 2 랩 — build_mcp(8회차 랩도 여기서 시작한다)에 공장 전체를 맡기는 몫을 더한다: 정비 시스템에 설비 여섯 대의 1년 치 기록,
    설비보전팀장의 메모. 여섯 대의 강사 답(data_session6.FLEET_ANSWER)은 시험에만 쓰고 학생 폴더에도 완성본에도 넣지 않는다."""
    folder = build_mcp(folder, base_graph)
    write(folder / 'app/utils/fleet.py', (HERE / 'session6_mcp/fleet.py').read_text(encoding='utf-8'))
    D.fleet_expected_csv()                                # 강사 답안지의 원문 줄이 기록에 있는지(없으면 여기서 멈춘다)
    write(folder / 'data' / D.TEAM_MEMO_FILE, D.TEAM_MEMO)
    short_dropped(folder / SKILLS / 'inspection-followup/result_fields.json')
    write_system(folder.parent / SYSTEM, whole=True)
    return folder


DROPPED_OLD = '앞 기록에서 하기로 한 일 가운데 뒤 기록에서 끝났거나 다른 일로 이어져 목록에서 뺀 것 — 일마다 한 항목, 뺀 까닭과 원문(파일:줄). 없으면 「없음」'
DROPPED_NEW = '앞 기록에서 하기로 한 일 가운데 끝났거나 다른 일로 이어져 목록에서 뺀 일의 이름만 쉼표로 이어 적는다. 없으면 「없음」'


def short_dropped(path):
    """받은 점검 스킬의 「끝나서 뺀 일」을 이름만 적게 — 1년 치를 이어 읽으면 뺀 일이 열 건을 넘어 까닭까지 적으면 답이 길어진다."""
    text = path.read_text(encoding='utf-8')
    if text.count(DROPPED_OLD) != 1:
        raise ValueError(f'{path}: 「끝나서 뺀 일」 설명을 찾지 못했습니다.')
    write(path, text.replace(DROPPED_OLD, DROPPED_NEW))


def write_system(system, whole=False):
    """정비 시스템 폴더 — 점검 기록, 정비 요청 표, 정비팀이 운영하는 정비 요청 서버. whole이면 설비 여섯 대의 1년 치(72장), 아니면 설비 셋의 넉 달 치(8회차 랩)."""
    if system.exists():
        shutil.rmtree(system)
    for name, text in (D.system_inspections() if whole else D.inspections()).items():
        write(system / 'inspections' / name, text)
    write(system / 'requests.csv', D.requests_csv(D.SYSTEM_REQUESTS if whole else None))
    write(system / 'request_server.py', (HERE / 'session6_mcp/request_server.py').read_text(encoding='utf-8'))


def settings_with(text, servers):
    value = json.loads(text)
    value['mcp_servers'] = servers
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def mcp_reference(course):
    """VS Code 2 강사 마지막 판 — VS Code 1 강사 판에 점검 기록 서버(도구 하나 · 폴더 밖 막기 · 읽기 전용 표시), 두 에이전트의 서버 설정,
    기록을 스스로 찾고 정비 요청을 확인하는 점검 스킬, 「정비 요청」 칸을 더한 답안지."""
    out = skill_reference('통합반')            # VS Code 2 실습 ZIP은 두 반이 같다 — VS Code 1 통합반 강사 판에서 시작
    out[SERVER_FILE] = (REF6 / 'inspection_server.py').read_text(encoding='utf-8')
    out['app/features/agent.json'] = settings_with(out['app/features/agent.json'], SERVERS_MINE)
    out[TEAM_DIR + '/agent.json'] = settings_with(out[TEAM_DIR + '/agent.json'], SERVERS_TEAM)
    for p in sorted((REF6 / 'skills/inspection-followup').rglob('*')):
        if p.is_file():
            out[f'{SKILLS}/inspection-followup/{p.relative_to(REF6 / "skills/inspection-followup").as_posix()}'] = p.read_text(encoding='utf-8')
    out['app/features/' + D.INSPECTION_EXPECTED_FILE] = inspection_answer(requests=True)
    if course == '실전반':        # 추가 단계 — 5회차 그래프 도구를 지식 그래프 서버로 옮긴다(도구 함수 · 설명은 그대로, 에이전트는 서버에서 받는다)
        out['app/features/graph_server.py'] = (PRACTICAL_REF / 'mcp/graph_server.py').read_text(encoding='utf-8')
        out['app/features/tools.py'] = without_functions(out['app/features/tools.py'], ['run_graph_query', '_names'])
        out['app/features/agent.json'] = settings_with(out['app/features/agent.json'], {**SERVERS_MINE, **GRAPH_SERVER})
        out[TEAM_DIR + '/agent.json'] = settings_with(out[TEAM_DIR + '/agent.json'], {**SERVERS_TEAM, **GRAPH_SERVER})      # 정비팀 에이전트도 같은 서버에 한 줄
    return out


def mcp_final(course):
    """VS Code 2 랩을 끝까지 마친 강사 판 — mcp_reference(정비 요청까지 확인하는 판, 8회차 랩이 시작하는 판) 위에, 그 설비의 기록을 처음부터 이어 보는 점검 스킬,
    월요일 회의 자료 스킬, 정비 요청을 두 칸으로 나눈 답안지, 정비팀 에이전트의 정비 요청 서버 연결을 얹는다."""
    out = mcp_reference(course)
    [answer] = [rel for rel in out if rel.endswith('/inspection_expected.csv')]
    out[answer] = inspection_answer_final()
    for p in sorted((REF6 / 'skills_final').rglob('*')):
        if p.is_file():
            out[f'{SKILLS}/{p.relative_to(REF6 / "skills_final").as_posix()}'] = p.read_text(encoding='utf-8')
    team = json.loads(out[TEAM_DIR + '/agent.json'])['mcp_servers']
    graph = {k: team.pop(k) for k in GRAPH_SERVER if k in team}
    team = {**team, 'maintenance-requests': SERVERS_MINE['maintenance-requests'], **graph}      # 학생이 연결하는 차례 — 지식 그래프 서버는 추가 단계에서 맨 나중에 더한다
    out[TEAM_DIR + '/agent.json'] = settings_with(out[TEAM_DIR + '/agent.json'], team)      # 여섯 대를 맡는 정비팀 에이전트도 정비 요청을 읽기만 한다
    return out


TEAM_DIR = 'app/features/' + D.TEAM_FOLDER
LABS = {
    'skill': dict(name='skill-agent-lab', id='integrated-06-skill-agent', title='앞에서 만든 에이전트의 일하는 방법을 스킬로 나누고 점검 스킬 더하기',
                  build=build_skill, reference=skill_reference, rules=SKILL_RULES, siblings=(), commands={'load', 'tools', 'agent', 'inspect'},
                  tools=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines', 'open_skill'],
                  tools_practical=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines', 'open_skill', 'run_skill_script']),
    'mcp': dict(name='mcp-agent-lab', id='integrated-06-mcp-agent', title='점검 기록을 찾는 도구를 MCP 서버로 짓고, 정비팀의 서버와 함께 여러 에이전트에 연결하기',
                build=build_mcp_lab, reference=mcp_final, rules=MCP_RULES, siblings=(SYSTEM,), request_server=True,
                commands={'load', 'tools', 'agent', 'ask', 'fleet', 'server-tools', 'call'},
                tools=['run_graph_query', 'compare_evidence', 'judge_actions', 'read_deadlines', 'open_skill', 'find_inspections', 'list_requests'],
                tools_practical=['compare_evidence', 'judge_actions', 'read_deadlines', 'open_skill', 'find_inspections', 'list_requests', 'run_graph_query']),
}
# 완성본에서 돌릴 실행(흐름의 실행 단계대로) — VS Code 1 ④ 경보 다섯 · ⑦ 1호기 · ⑨ 3호기 · ⑩ 정비팀 에이전트 3호기,
# VS Code 2 ⑩ 1호기(두 서버) · ⑦ 점검 기록 서버를 띄우지 않고 · ⑧ 정비팀 에이전트 3호기 · 방진 고무 · 1년 치 1호기 · 여섯 대 · 회의 자료
COMPLETED_RUNS = {'skill': [['agent', 'all'], ['inspect', 'HYD-01'], ['inspect', 'HYD-03'], ['inspect', 'HYD-02'], ['inspect', 'HYD-02', '--agent', 'maintenance_team']],
                  'mcp': [['ask', TASK_1], ['ask', TASK_1, '--without-server', 'inspection-records'], ['ask', TASK_TEAM, *TEAM], ['ask', GD.TASK_RUBBER], ['ask', GD.TASK_YEAR],
                          ['fleet', GD.TASK_FLEET, *TEAM], ['ask', GD.TASK_MEETING, *TEAM, '--with-table']]}
PRACTICAL_RUNS = {'skill': [], 'mcp': [['agent', '1'], ['ask', TASK_GRAPH, '--agent', 'maintenance_team']]}       # 실전반 추가 단계의 실행(VS Code 1은 1호기 점검을 다시 — 위 inspect HYD-01이 그 실행이다)


def public_functions_of(path):
    """파이썬 파일의 맨 위 공개 함수 이름들(밑줄로 시작하지 않는 def) — 배관이 도구로 읽는 것."""
    import ast
    path = Path(path)
    if not path.is_file():
        return set()
    return {n.name for n in ast.parse(path.read_text(encoding='utf-8')).body if isinstance(n, ast.FunctionDef) and not n.name.startswith('_')}


def lab_id(key, course):
    return LABS[key]['id'].replace('integrated', COURSES[course]['prefix'], 1)


# ───────────── 추가 단계의 자료 — 실습 ZIP 안 랩 맨 위 extra/(모듈 머리 「실전반」) ─────────────
# extra/에만 둘 자료의 표식 — extra/ 밖(받은 원자료 · 앱 · 규칙 · 랩 폴더 옆 가이드 · 정비 시스템)에 한 번이라도 나오면 새어 든 것이다(extra_errors).
# skill: 아침 담당 메모의 기준일 문장(날짜 2026-11-24만으로는 5회차 경보 시각 · 점검 일을 맡기는 글에 원래 있어 표식이 되지 못한다).
EXTRA_MARKS = {'skill': ('기준일은 2026-11-24(화)로 봐 주세요',), 'mcp': ()}
# 제공 코드(.py)가 extra/를 가리키는 꼴 — 글 속 경로 조각(extra/ · extra\), pathlib의 / 'extra', os.path.join(…, 'extra'). 이름이 extra인 변수 · 사전 열쇠
# (채점 결과의 'extra' 같은)는 폴더를 가리키지 않아 세지 않는다.
EXTRA_PATH = re.compile(r'(?<![\w.-])extra[\\/]|/\s*[\'"]extra[\'"]|join\([^)]*[\'"]extra[\'"]')


def extra_files(key):
    """그 랩의 추가 단계 자료 {랩 폴더 기준 경로: 글} — 랩 맨 위 extra/에 두고 실전반 실습 ZIP에만 든다(build_course가 쓴다). 받을 자료가 없는 랩은 빈 dict(extra/ 없음 —
    실전반 몫이 없는 랩이다)."""
    return {'skill': {f'{EXTRA_FOLDER}/{D.OVERDUE_MEMO_FILE}': D.OVERDUE_MEMO}, 'mcp': {}}[key]


def rules_for(key, course):
    """그 과정 판 규칙 파일의 랩별 줄 — 공통 랩별 줄(LABS[key]['rules']), 추가 단계 자료가 있는 랩의 실전반 판은 그 뒤에 extra 줄."""
    rules = LABS[key]['rules']
    return join_rules(rules, EXTRA_RULE) if course == '실전반' and extra_files(key) else rules


def extra_share(rules):
    """추가 단계 자료가 extra/에 있는 랩의 실전반 몫(project_layout.Share) — extra/ 밖에서는 규칙 파일 끝의 extra 줄과 가이드 첫 단계 폴더 표의 extra 줄
    (session6_lab_guides.EXTRA_LINE). 6 · 8회차 랩은 추가 단계도 공통 과정의 명령을 써서, 추가 단계에서만 치는 명령 · 코드가 없다. 8회차 생성기도 이 함수를 쓴다."""
    return Share(pieces={'AGENTS.md': (rules_piece(rules, EXTRA_RULE),), GUIDE: (L.row(*GD.EXTRA_LINE),)})


def share(key):
    """그 랩의 실전반 몫 — 추가 단계 자료가 없는 랩(mcp)은 비어 두 반 판이 바이트까지 같다."""
    return extra_share(LABS[key]['rules']) if extra_files(key) else Share()


def write_extra(folder, files):
    for rel, text in files.items():
        write(Path(folder) / rel, text)


def extra_errors(folder, files, marks, siblings=()):
    """지은 랩 폴더의 extra/가 files(생성기가 정한 그대로)인가, marks가 extra/ 밖(받은 원자료 · 앱 · 규칙 · 랩 폴더 옆 가이드 · 옆 폴더)에 새어 있지 않은가,
    제공 코드(extra/ 밖 .py — 랩 폴더와 옆 폴더)가 extra/를 가리키지 않는가 → 걸린 것 목록. 2 · 3회차(build_session3_projects.extra_errors)와 같은 검사를
    6 · 8회차 랩의 자료로 한다(build_session8_projects가 이 함수를 그 랩의 자료로 부른다)."""
    folder, root = Path(folder), EXTRA_FOLDER + '/'
    want = {path: text.encode('utf-8') for path, text in files.items()}
    if any(not path.startswith(root) for path in want):
        return [f'{folder.name}: 추가 단계 자료의 경로가 {root} 밖입니다: {sorted(want)}']
    if bool(want) != bool(marks) or not all(any(m.encode('utf-8') in data for data in want.values()) for m in marks):
        return [f'{folder.name}: 표식 {marks}이 extra/ 자료에 없거나, 자료가 있는데 표식이 없습니다 — 자료가 바뀌었으면 표식을 다시 고릅니다(표식이 없으면 새어 듦을 재지 못한다).']
    mine = {p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}
    got = {path: data for path, data in mine.items() if path.startswith(root)}
    out = [f'{folder.name}/{path}: extra/에 {"없음" if path not in got else "생성기가 정한 것과 다름"}' for path in sorted(want) if got.get(path) != want[path]]
    out += [f'{folder.name}/{path}: 생성기가 정하지 않은 파일이 extra/에 있음' for path in sorted(set(got) - set(want))]
    outside = {f'{folder.name}/{path}': data for path, data in mine.items() if not path.startswith(root)}
    guide = F.guide_path(folder)
    if guide.is_file():
        outside[guide.name] = guide.read_bytes()
    for name in siblings:
        side = folder.parent / name
        outside |= {f'{name}/{p.relative_to(side).as_posix()}': p.read_bytes() for p in student_files(side)}
    for mark in marks:
        out += [f'{path}: extra/에만 둘 「{mark}」가 extra/ 밖에 있음' for path, data in sorted(outside.items()) if mark.encode('utf-8') in data]
    for path, data in sorted(outside.items()):
        hit = EXTRA_PATH.search(data.decode('utf-8', 'replace')) if path.endswith('.py') else None
        if hit:
            line = data.decode('utf-8', 'replace')[:hit.start()].count('\n') + 1
            out.append(f'{path}:{line}: 제공 코드가 extra/를 가리킴 — 공통 단계의 코드가 추가 단계 자료를 읽으면 새어 든다(코딩랩 물음 5)')
    return out


def validate(folder, key, course):
    """구조 검사(project_layout.errors)와 반 검사(실전반 extra_errors · 통합반 integrated_errors)를 본 뒤 ZIP을 묶고 verify_packages로 확인한다 → 목록 항목."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    issues += (extra_errors(folder, extra_files(key), EXTRA_MARKS[key], LABS[key]['siblings']) if course == '실전반'
               else integrated_errors(folder, share(key), EXTRA_MARKS[key]))
    if issues:
        raise ValueError(issues)
    siblings = LABS[key]['siblings']
    pack(folder, siblings=siblings)
    from verify_packages import check_zip
    problems = check_zip(folder.parent / (folder.name + '.zip'), folder, siblings=siblings)[0]
    if problems:
        raise ValueError(problems)
    return entry(lab_id(key, course), course, SESSION, LABS[key]['title'], COURSES[course]['version'], folder,
                 guide_steps=[s['name'] for s in GD.guide(key, folder)[0]], **({'siblings': list(siblings)} if siblings else {}))


REQUESTS_PORT = 8765        # 정비 요청 서버가 기다리는 자리(maintenance-system/request_server.py — 학생 ZIP과 같은 값)


def port_open(port=REQUESTS_PORT):
    import socket
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.2):
            return True
    except OSError:
        return False


class RequestServer:
    """완성본을 짓고 볼 때(그리고 시험이) 정비 시스템의 정비 요청 서버를 띄운다(학생이 다른 터미널에서 띄우는 그 서버).
    끌 때는 자식 프로세스까지 끄고 포트가 닫힐 때까지 기다린다 — Windows의 venv python.exe는 진짜 파이썬을 자식으로 띄우는 런처라
    terminate()는 런처만 끄고, 자식이 0.5초쯤 포트를 쥔 채 남는다. 그 사이 다음 실행이 「꺼 둔 서버」에 닿아 6회차 mcp 배관 시험이 30/31로 떨어졌다(12-11)."""

    def __init__(self, system):
        self.system, self.proc = Path(system), None

    def __enter__(self):
        import time
        if port_open():          # 다른 프로세스(다른 세션의 시험 서버 같은)가 이미 쥐고 있으면, 우리 서버는 뜨지 못하는데 아래 확인은 그쪽에 닿아 뜬 줄 안다
            raise RuntimeError(f'127.0.0.1:{REQUESTS_PORT}를 다른 프로세스가 이미 쓰고 있어 정비 요청 서버를 띄우지 않습니다 — 그 프로세스를 끄고 다시 돌립니다.')
        self.proc = subprocess.Popen([sys.executable, '-X', 'utf8', 'request_server.py'], cwd=self.system, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for _ in range(100):
            if port_open():
                return self
            if self.proc.poll() is not None:
                raise RuntimeError(f'정비 요청 서버가 뜨지 않았습니다: {self.proc.stdout.read().decode("utf-8", "replace")[-500:]}')
            time.sleep(0.1)
        raise RuntimeError(f'정비 요청 서버가 {REQUESTS_PORT}에서 기다리지 않습니다.')

    def __exit__(self, *exc):
        import time
        if not self.proc:
            return
        if self.proc.poll() is None:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(self.proc.pid), '/T', '/F'], capture_output=True)
            else:
                self.proc.terminate()
            self.proc.wait(timeout=10)
        for _ in range(100):
            if not port_open():
                return
            time.sleep(0.1)
        raise RuntimeError(f'정비 요청 서버를 껐는데 127.0.0.1:{REQUESTS_PORT}가 10초 넘게 열려 있습니다 — 다른 프로세스가 그 자리를 쓰는지 봅니다.')


# ───────────── 완성본(코딩랩 「완성본」 — 실습 ZIP 밖, 키 없이 돈다) ─────────────
def run_name(args):
    """실행 명령 한 줄 → 배관 · run.py가 쓰는 실행 기록 이름."""
    safe = lambda text: re.sub(r'[^A-Za-z0-9_.-]+', '-', text).strip('-')
    agent = args[args.index('--agent') + 1] if '--agent' in args else None
    without = sorted(args[i + 1] for i, x in enumerate(args) if x == '--without')
    off = sorted(set(args[i + 1] for i, x in enumerate(args) if x == '--without-server'))
    flags = ('--agent', '--without', '--without-server')
    rest = [x for i, x in enumerate(args) if x not in flags and (i == 0 or args[i - 1] not in flags)]
    tail = ('--without-' + '-'.join(without) if without else '')
    if rest[0] == 'inspect':
        return f'inspect-{safe(rest[1])}' + (f'--{agent}' if agent else '') + tail
    if rest[0] == 'ask':
        import hashlib
        return ('ask-' + hashlib.sha256(rest[1].strip().encode('utf-8')).hexdigest()[:8] + (f'--{agent}' if agent else '')
                + ''.join(f'--without-server-{safe(x)}' for x in off) + tail + ('--with-table' if '--with-table' in args else ''))
    return B5.run_name(rest[1:] + sum((['--without', w] for w in without), []))


def run_names(args):
    """실행 명령 한 줄이 남기는 실행 기록 이름들 — fleet은 설비마다 하나씩(run.py fleet_command와 같은 글), 나머지는 하나."""
    if args[0] != 'fleet':
        return [run_name(args)]
    return [run_name(['ask', f'{int(a.split("-")[1])}호기({a})의 {args[1]}', *args[2:]]) for a in sorted({n.split('_')[0] for n in D.system_inspections()})]


def expand(runs, folder):
    out = []
    for args in runs:
        out += [['agent', i] for i in B5.alarm_ids(folder)] if args == ['agent', 'all'] else [args]
    return out


def runs_from(source):
    """녹화 · 시험을 끝낸 랩 폴더의 실행 기록 → 돌릴 실행 목록. 실행 기록이 없으면 None."""
    folder = Path(source) / 'output/trace'
    out = []
    for p in sorted(folder.glob('*.json')) if folder.is_dir() else []:
        t = json.loads(p.read_text(encoding='utf-8'))
        a, req = t['alarm'], t['request']
        if a.get('kind') == 'inspect':
            args = ['inspect', a['fields']['asset']]
        elif a.get('kind') == 'ask' and a['fields'].get('fleet'):
            args = ['fleet', a['fields']['fleet']]
        elif a.get('kind') == 'ask':
            args = ['ask', a['fields']['task']] + sum((['--without-server', x] for x in a['fields'].get('without_server', [])), [])
        elif a['source'].startswith('data/alarms.csv'):
            args = ['agent', a['id']]
        else:
            args = ['agent', '--asset', a['fields']['asset'], '--at', a['fields']['time']]
        for tool in req['tools_removed']:
            args += ['--without', tool]
        if req.get('agent'):
            args += ['--agent', req['agent']]
        if a['fields'].get('with_table'):
            args += ['--with-table']
        if args not in out:                          # fleet은 설비마다 기록이 있지만 명령은 하나다
            out.append(args)
    return sorted(out, key=lambda x: '--with-table' in x) or None      # 모은 표를 받는 일은 표를 모은 뒤에


def student_paths(folder):
    """완성본에서 강사 판으로 바꿔 넣을 학생 몫 — app/features 아래 파일 전부와 스킬 자리."""
    return [p for p in (Path(folder) / 'app/features').rglob('*') if p.is_file()]      # 스킬 자리(app/features/skills/)도 이 안이다


def completed(starter, destination, key, course, source=None, key_file=None):
    """완성본 하나 → (ZIP, 실행 기록 요약). 5회차 생성기 completed와 같은 길에, 학생 몫이 스킬 자리까지 넓고 실행이 명령(agent · inspect · ask · --agent)이며,
    랩 폴더 옆 폴더(정비 시스템)를 함께 담고, 정비 요청 서버를 띄운 채 돌리는 것이 다르다. starter는 그 과정 판의 받은 폴더다 — 실전반의 추가 단계 자료는
    그 폴더의 extra/에 이미 있어 따로 얹지 않고, 통합반은 실전반 몫 없이 짓는다(다 지은 뒤 integrated_errors로 본다)."""
    lab = LABS[key]
    folder = Path(destination) / course / starter.name
    if folder.exists():
        raise SystemExit(f'{folder}가 이미 있습니다. 다른 --dest를 씁니다.')
    if source and course == '통합반' and (Path(source) / EXTRA_FOLDER).exists():
        raise SystemExit(f'{source}: {EXTRA_FOLDER}/가 있는 실전반 폴더입니다 — 통합반 완성본은 통합반 ZIP으로 돈 폴더에서 짓습니다(--course를 봅니다).')
    shutil.copytree(starter, folder, ignore=shutil.ignore_patterns('__pycache__'))
    for name in lab['siblings']:
        shutil.copytree(starter.parent / name, folder.parent / name, ignore=shutil.ignore_patterns('__pycache__'))
    for p in student_paths(folder):
        p.unlink()
    if source:
        files = {p.relative_to(source).as_posix(): p.read_text(encoding='utf-8') for p in student_paths(source)}
        kept = Path(source) / 'output/model_responses'
        if kept.is_dir():
            shutil.copytree(kept, folder / 'output/model_responses')
    else:
        files = lab['reference'](course)
    for rel, text in files.items():
        write(folder / rel, text)
    write_metadata(folder, lab['title'] + ' · 완성본', '', extra_rules=rules_for(key, course), readme_file=False)
    runs = runs_from(source) if source else None
    if source and runs is None:
        raise SystemExit(f'{source}: 실행 기록(output/trace/)이 없어 완성본에서 돌릴 실행을 정하지 못했습니다.')
    runs = expand(runs or COMPLETED_RUNS[key] + (PRACTICAL_RUNS[key] if course == '실전반' else []), folder)
    log = {'source': str(source) if source else 'reference', 'runs': {}, 'model_calls': 0}
    serving = RequestServer(folder.parent / SYSTEM) if lab.get('request_server') else contextlib.nullcontext()
    try:
        serving.__enter__()
        code, text = B5.run_lab(folder, 'load')
        if code:
            raise RuntimeError(f'완성본 load 실패\n{text[-3000:]}')
        for args in runs:
            names, name = run_names(args), ' '.join(args)
            files_of = [folder / 'output/trace' / f'{n}.json' for n in names]
            code, text = B5.run_lab(folder, *args, '--no-open')
            asked = False
            if code:
                stopped = {json.loads(p.read_text(encoding='utf-8'))['stopped']['reason'] for p in files_of if p.is_file()}
                if code == 2 or 'no_record' in stopped:
                    if not key_file:
                        raise RuntimeError(f'완성본 {course} {name}: 답 기록에 없어 수업 모델을 불러야 합니다(유료) — --key-file로 다시 짓습니다.\n{text[-1500:]}')
                    shutil.copyfile(folder / '.env.example', folder / '.env')
                    subprocess.run([git_bash(), str(HERE / 'reference/fill_lab_env.sh'), str(folder)], check=True,
                                   env=dict(os.environ, KEY_FILE=str(key_file)), capture_output=True)
                    try:
                        code, text = B5.run_lab(folder, *args, '--no-open')
                    finally:
                        (folder / '.env').unlink(missing_ok=True)
                    asked = True
            if code:
                raise RuntimeError(f'완성본 {course} {name} 실행 실패(끝 코드 {code})\n{text[-3000:]}')
            for n, p in zip(names, files_of):
                trace = json.loads(p.read_text(encoding='utf-8'))
                broken = [f'걸음 {s["step"]} {r["tool"]} — {str(r["result"])[:200]}' for s in trace['steps'] for r in s.get('tool_runs', []) if r['status'] == 'error']
                if broken:
                    raise RuntimeError(f'완성본 {course} {name}: 도구가 오류를 낸 실행은 완성본에 싣지 않습니다 — ' + ' / '.join(broken))
                log['runs'][n] = {'args': args, 'asked_model': asked, 'stopped': trace['stopped'], 'model_calls': trace['totals']['model_calls'],
                                  'fingerprint': B5.fingerprint(trace)}
                log['model_calls'] += trace['totals']['model_calls'] if asked else 0
        code, text = B5.run_lab(folder, 'tools')
        if code:
            raise RuntimeError(f'완성본 tools 실패\n{text[-2000:]}')
        log['tools'] = [s['function']['name'] for s in json.loads((folder / 'output/tools.json').read_text(encoding='utf-8'))]
        if not source and log['tools'] != lab['tools_practical' if course == '실전반' else 'tools']:
            raise RuntimeError(f'완성본 도구 목록이 강사 참조와 다릅니다: {log["tools"]}')
    finally:
        serving.__exit__(None, None, None)
        (folder / '.env').unlink(missing_ok=True)
        log['지운 랩 DB'] = B5.remove_lab_db(folder)
        if lab['siblings']:
            write_system(folder.parent / SYSTEM, whole=True)          # 정비 요청 서버가 표를 바꿨더라도 완성본에는 처음 판을 담는다(등록 도구는 허용 목록 밖이라 바뀌지 않아야 한다)
    used = {s['key'] for r in log['runs'].values() for s in r['fingerprint']['steps']}
    for p in sorted((folder / 'output/model_responses').glob('*.json')):
        if p.stem not in used:
            p.unlink()
    left = sorted(p.stem for p in (folder / 'output/model_responses').glob('*.json'))
    if sorted(used) != left:
        raise RuntimeError(f'완성본 {course}: 실행 기록이 쓴 답 기록 {len(used)}개와 남은 답 기록 {len(left)}개가 다릅니다.')
    shutil.rmtree(folder / 'output/trace', ignore_errors=True)
    for name in ('result.html', 'tools.json', 'fleet.html', 'fleet.json', 'meeting.html'):
        (folder / 'output' / name).unlink(missing_ok=True)
    if course == '통합반':
        left_over = integrated_errors(folder, share(key), EXTRA_MARKS[key])
        if left_over:
            raise RuntimeError(f'완성본 통합반: 실전반 몫이 남았습니다(--from이 실전반 폴더인지 봅니다) — {left_over}')
    entries = [(starter.name + '/' + p.relative_to(folder).as_posix(), p.read_bytes()) for p in student_files(folder, PRIVATE)]
    for name in lab['siblings']:
        entries += [(f'{name}/{p.relative_to(folder.parent / name).as_posix()}', p.read_bytes()) for p in student_files(folder.parent / name, PRIVATE)]
    archive = write_zip(Path(destination) / course / (starter.name + '-completed.zip'), entries)
    log['답 기록'] = len(left)
    log['fresh'] = fresh_check(archive, Path(destination) / course / 'fresh', starter.name, log['runs'], lab.get('request_server'))
    write(archive.with_name(archive.stem + '-execution.json'), json.dumps(log, ensure_ascii=False, indent=1) + '\n')
    return archive, log


def fresh_check(archive, work, name, runs, request_server=False):
    """새 폴더에 완성본 ZIP을 풀어 키 없이 같은 실행을 돌린다 — 실행마다 견줄 몫이 같고, 수업 모델에 보내지 않고, 답 기록 수가 그대로여야 한다.
    request_server면 풀린 정비 시스템의 정비 요청 서버를 띄운 채 돌린다(학생이 다른 터미널에서 띄우는 그대로)."""
    if work.exists():
        raise SystemExit(f'{work}가 이미 있습니다.')
    with zipfile.ZipFile(archive) as z:
        z.extractall(work)
    folder = work / name
    if (folder / '.env').exists():
        raise RuntimeError(f'{archive}: 완성본에 .env가 있습니다.')
    count = lambda: len(list((folder / 'output/model_responses').glob('*.json')))
    before, out = count(), {}
    serving = RequestServer(work / SYSTEM) if request_server else contextlib.nullcontext()
    try:
        serving.__enter__()
        code, text = B5.run_lab(folder, 'load')
        if code:
            raise RuntimeError(f'완성본 새 폴더 load 실패\n{text[-2000:]}')
        ran = {}
        for run, info in runs.items():
            if tuple(info['args']) not in ran:       # fleet은 명령 하나가 설비마다 기록을 남긴다
                ran[tuple(info['args'])] = B5.run_lab(folder, *info['args'], '--no-open')
            code, text = ran[tuple(info['args'])]
            trace = folder / 'output/trace' / f'{run}.json'
            got = json.loads(trace.read_text(encoding='utf-8')) if trace.is_file() else None
            same = got is not None and B5.fingerprint(got) == info['fingerprint'] and got['request']['answers'] == 'kept'
            out[run] = {'끝 코드': code, '같음': same}
            if code or not same or '답 기록' not in text:
                raise RuntimeError(f'완성본 새 폴더 {run}: 키 없이 돌린 결과가 지을 때와 다릅니다(끝 코드 {code}, 같음 {same})\n{text[-2000:]}')
    finally:
        serving.__exit__(None, None, None)
        gone = B5.remove_lab_db(folder)
    if count() != before:
        raise RuntimeError(f'완성본 새 폴더: 답 기록 수가 {before} → {count()}로 바뀌었습니다(키 없이 돌렸는데 기록이 늘었다).')
    shutil.rmtree(work)
    return {'실행': out, '답 기록': before, '지운 랩 DB': gone}


def write_guide(key, folder):
    """랩 가이드를 랩 폴더 옆에 쓰고(실습 ZIP에도 든다) 단계 · 명령 · 정답 보기를 본다. 추가 단계 가이드 글을 돌려준다(write_extra_guide가 쓴다)."""
    lab = LABS[key]
    steps, text = GD.guide(key, folder)
    bad = GD.checks(text, steps, lab['commands'])
    extra_steps, start, extra_text = GD.extra_guide(key, folder)
    bad += GD.checks(extra_text, extra_steps, lab['commands'], start)
    if bad:
        raise ValueError(f'{folder.name} 가이드:\n- ' + '\n- '.join(bad))
    write(F.guide_path(folder), text)
    return extra_text


def build_course(key, where, course):
    """그 과정 판 학생 랩 폴더(와 옆 폴더)를 where에 짓고 묶어 검사한다 → (폴더, 추가 단계 가이드 글, 목록 항목). 실전반 판을 짓고(extra/ · 가이드까지),
    통합반이면 실전반 몫(share)을 뺀다 — 2 · 4회차 생성기의 make와 같은 길."""
    folder = LABS[key]['build'](Path(where) / LABS[key]['name'])
    write_extra(folder, extra_files(key))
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


def generate(key, dest=None, apply=False, with_completed=False, source=None, key_file=None, course=None):
    """두 반 판을 짓는다. 완성본은 course가 있으면 그 과정만(--from은 한 과정의 폴더다), 없으면 두 과정 모두."""
    lab = LABS[key]
    courses = [course] if course else list(COURSES)
    if dest is not None:
        parent = Path(dest).resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            raise SystemExit('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        if any((parent / c).exists() for c in COURSES):
            raise SystemExit(f'{parent}에 과정 폴더(통합반 · 실전반)가 이미 있습니다. 다른 --dest를 씁니다.')
        folders, extra_guide, _ = build_all(key, parent)
        print(write_extra_guide(key, extra_guide, parent / '실전반' / ADDON_DIR))
        if with_completed:
            for c in courses:
                print(completed(folders[c], parent / COMPLETED_DIR, key, c, source, key_file)[0])
        for folder in folders.values():
            print(folder)
        return 0
    work = ROOT / '작업/검사/session6-projects'
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix='publish-') as temp:
        folders, extra_guide, _ = build_all(key, Path(temp) / 'out')
        left = [x for text in [*(F.guide_path(f).read_text(encoding='utf-8') for f in folders.values()), extra_guide] for x in re.findall(r'<div class="later">(.*?)</div>', text)]
        if left:      # 말로만 시킨 자리에서 학생이 따라오지 못한다(「가이드」 「못 따라온 자리」) — 화면을 다 찍어 넣은 뒤에 낸다
            raise SystemExit(f'가이드에 아직 못 찍은 화면이 {len(left)}곳 있어 정본 자리에 넣지 않습니다:\n- ' + '\n- '.join(dict.fromkeys(left)))
        done = {c: completed(folders[c], Path(temp) / 'done', key, c, source, key_file)[0] for c in courses} if with_completed else {}
        items = []
        for c, info in COURSES.items():
            folder = folders[c]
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
            items.append(validate(target, key, c))
            if c in done:
                (info['home'] / COMPLETED_DIR).mkdir(parents=True, exist_ok=True)
                shutil.copyfile(done[c], info['home'] / COMPLETED_DIR / done[c].name)
        same_zip(COURSES['실전반']['home'] / '랩' / (lab['name'] + '.zip'), COURSES['통합반']['home'] / '랩' / (lab['name'] + '.zip'), lab['name'], share(key))
        register(items)
        print(write_extra_guide(key, extra_guide, COURSES['실전반']['home'] / ADDON_DIR))
    print(COURSES['통합반']['home'] / '랩' / lab['name'])
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('lab', choices=list(LABS))
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', help='작업/ 아래 새 폴더 — 통합반/ · 실전반/에 그 과정 판 학생 랩 폴더 · 실습 ZIP, 실전반/덧붙임/(추가 단계 가이드)(· 완성본/)을 만든다')
    where.add_argument('--apply', action='store_true', help='두 과정의 정본 자리(산출물/<과정>/실습/06회차/랩 · 실전반 덧붙임/의 추가 단계 가이드)에 바꿔 끼우고 package-index에 등록한다')
    parser.add_argument('--completed', action='store_true', help='완성본도 만든다(키 없이 도는지 새 폴더에서 본다) — --course가 없으면 두 과정 모두')
    parser.add_argument('--course', choices=list(COURSES), help='완성본을 지을 과정 하나(--from을 쓸 때는 꼭 — 그 폴더가 어느 과정의 한 바퀴인지)')
    parser.add_argument('--from', dest='source', type=Path, help='완성본의 학생 몫 · 답 기록 · 실행을 받을 랩 폴더(녹화 · 시험 한 바퀴를 끝낸 그 과정의 학생 폴더)')
    parser.add_argument('--key-file', type=Path, help='답 기록에 없는 실행을 수업 모델에 보낼 때 쓸 키 파일(LLM_API_KEY= 줄 — 저장소 밖, 유료)')
    args = parser.parse_args(argv)
    if (args.source or args.key_file or args.course) and not args.completed:
        parser.error('--course · --from · --key-file은 --completed와 함께 씁니다.')
    if args.source and not args.course:
        parser.error('--from은 한 과정의 폴더라 --course로 그 과정을 함께 댑니다.')
    return generate(args.lab, args.dest, args.apply, args.completed, args.source, args.key_file, args.course)


if __name__ == '__main__':
    sys.exit(main())
