"""3회차 VS Code 랩 하나(조치 기준 만들기 action-criteria-lab 또는 판단 기능 만들기 judgement-lab)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session3_projects.py criteria --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session3_projects.py judge --apply [--course 실전반]

- 랩의 내용은 session3_criteria_lab(05) · session3_judge_lab(06)이 갖고, 강사가 05 끝에 고른 표 넷은 session3_answers 한 곳에 있다(06이 app/features/에 넣는다).
- 두 반은 공통 과정이 같고 반마다 실습 ZIP을 받는다(코딩랩 「실전반 덧붙임」, 사용자 「반으로 나누셈」 2026-12-16). 랩 모듈의 build는 실전반 판을 쓰고, 통합반 판은
  그 폴더에서 실전반 몫(그 랩의 share — 랩 맨 위 extra/, 규칙 파일의 extra 줄, 가이드 폴더 표의 extra 줄)을 뺀다(project_layout.to_integrated). 실전반을 만들 때
  그 실습 ZIP에서 실전반 몫을 뺀 것이 통합반 실습 ZIP과 바이트까지 같은지 보고 다르면 멈춘다(project_layout.same_zip — 2회차와 한 함수).
  실전반이 랩 끝에 더 하는 단계(추가 단계)의 자료는 실전반 ZIP 안 랩 맨 위 extra/에 든다(그 랩의 extra_files — 05는 운전팀의 다음 요청 extra/next_request/,
  06은 2호기 경보 extra/next_alarm/). 받은 원자료(data/)와 학생이 채우는 곳(app/)에는 섞지 않는다(코딩랩 물음 5). 실전반 판은 extra/가 생성기가 정한 그대로이고
  extra/ 밖(랩 폴더 옆 가이드까지)에 그 자료가 새어 있지 않은지(extra_errors), 통합반 판은 실전반 몫이 하나도 남지 않았는지(project_layout.integrated_errors) 묶기 전에 본다.
  2회차와 같은 짜임이다(build_session2_projects 머리 — 3회차로 넓힘은 작업/2026-12-15_통합3-미리세팅). 그 단계의 가이드(<랩>_실전반덧붙임_guide.html — 그 랩의 extra_guide)는 실전반에만 따로 내고,
  실전반 산출물의 덧붙임/ 자리(verify_packages가 보는 랩/ 밖)에 둔다. 앞 판(v26까지)의 실전반 덧붙임 ZIP(<랩>_실전반덧붙임.zip — 학생이 받아 실습 ZIP을 풀었던
  자리에 풀던 것)은 없앴다 — --apply가 그 자리에 남은 옛 ZIP을 지운다. extra를 쓰는 추가 단계가 뜻대로 도는지는 reference/session3_trials.py가 잰다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고(랩 폴더 · 가이드 · ZIP) 목록(package-index.json)은 건드리지 않는다 — 녹화 전 시험(코딩랩 길 5)은 이 ZIP을 그대로 푼 폴더로 한다.
  --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다 — 통합반을 먼저 하고, 실전반은 이미 바꿔 끼운 통합반 실습 ZIP과 견준다.
- 학생용 완성본(코딩랩 「완성본」)은 녹화 뒤 그 편 마지막 take의 랩 사본에서 session3_completed.py가 만든다(2026-12-17 v37 판에 05 · 06 · 05덧 · 06덧 녹화로 네 개).

판: v15 — 2026-12-08 처음부터 새로 지은 판(v11)에 사용자가 확정한 흐름 HTML 4판의 부탁 글과 단계를 넣고(v12), 녹화 전 시험 넷에서 드러난 곳을 고친 판(v13 · v14 — 경위는 git 이력)에, 한 부탁에 지시를 몰아넣지 않는 부탁 글 규칙(영상_실습 V-13 — 「프롬포트가 너무 과하게 긴데요」)대로 긴 부탁 셋(05 첫 SOP · 06 판단 기능 · 실전반 05 애매한 줄 정하기)을 둘로 나누고, 기대 답 상황 목록을 부탁 글에서 운전팀 요청 글(data/ops_request.md · ops_request_fan.md)로 옮긴 판. 나눈 06 판정 부탁의 시험에서 감점액 문장이 모든 판정에 걸려 「제외 200,000원」이 나와 「그때」로 감점일 때만으로 좁혔고, Codex가 여러_규칙이_맞을_때 글을 짐작해 견주다 틀려 빈 판단 기능 머리와 tables.policy에 그 글을 읽는 법을 적었으며, 결과 화면을 모든 랩이 함께 쓰는 모양(lab_theme.py — 판정 꼬리표, 기대 답 시험은 「✓ 같음」)으로 바꿨다. 옛 3회차 생성기(build_session3_lab.py)의 판은 쓰지 않는다.
v16 — 부탁 글을 학생이 화면에서 본 것과 강사에게 들은 것만 딛고 서게 다시 쓴 판(영상_실습 V-15 — 흐름 원고만 읽은 학생 역이 멈칫한 자리 · 「정말 그래도 되나」를 짚은 곳: 4번 상황의 까닭, 첫 SOP 구성 요소 칸의 뜻, 24시간이 금지가 아닌 까닭(8.8 감점), Priority를 고르는 까닭, 판정할 수 없음이 사람에게 넘기는 것, 50 ℃를 채우는 까닭, 벨트 조건과 진단 문장의 차이). 「기대 답」을 화면 · 빈 표 · 부탁 글 모두 「맞는 답」으로(칸 맞는_판정), 결과 화면의 맞은 규칙 칸은 「지금 해도 되나 1」 대신 그 규칙의 조건과 판정을 읽은 말(tables.rule_words)로.
v17 — 견줄 성과 표의 환산값에 천 단위 쉼표를 따옴표 없이 적은 줄(v16 실전반 시험에서 Codex가 쓴 「1,667원/개」)을 예전 판은 환산값 「1」로 읽고
알리지 않아 1순위가 바뀌었다. 표 읽기(tables.read numbers)가 갈린 수를 한 수로 잇고, 견주기(actions.compare)가 그 줄을 어떻게 읽었는지 「알아 둘 것」으로 보인다.
v18 ~ v23의 경위는 git 이력. v24 — 실전반 실습 ZIP을 통합반과 같게 하고 덧붙임 자료 · 가이드를 덧붙임 ZIP으로 뺀 판(앞 판은 실전반 실습 ZIP 맨 위에 덧붙임 자료를 처음부터 품었다).
v25 — 학생이 보는 글의 이름 둘을 과정 전체의 이름으로 맞춘 판(교재기준 4): 06에서 만드는 기능은 「판정 기능」 → 「판단 기능」(실라버스 · 결과 화면 제목 · 5회차와 같게),
맨 위 후보는 「1등」 → 「1순위」(포털 화면 글자 — 사실표 「같은 말 · 같은 값」). 판정 결과(허용 · 제외 · 감점 · 판정할 수 없음)와 동사 「판정한다」는 그대로다.
v26 — 2~6회차 대본을 다시 다듬을 때 함께 다듬은 부탁 글(작업 2026-12-11_대본윤문-2-6회차 묶음 3_05 · 3_06의 부탁글_결과.md)을 글자 그대로 넣고,
06의 「셈」(견줄 성과 표의 셈 칸 · 결과 화면 「셈 내역」 · --set 셈이름 · 제공 코드의 알림 · 가이드)을 대본의 말 「계산」(계산 칸 · 「계산 내역」 · 계산식)으로,
규칙을 입력 값에 대 보는 일은 대본대로 「맞춰 보다」로 맞춘 판. 말만 바뀐 판이라 Codex 시험은 다시 돌리지 않았다(코딩랩 「부탁 글」).
v27 — 실전반 추가 단계의 자료를 덧붙임 ZIP에서 실습 ZIP 안 랩 맨 위 extra/로 옮긴 판(위 둘째 줄). 규칙 파일 끝에 extra 줄(project_layout.EXTRA_RULE),
추가 단계 부탁 글 둘(05 FAN_EXPECT · 06 NEXT_LOOK)에 「extra 폴더에 따로 와 있어」, 2호기 명령은 `python run.py --alarm extra/next_alarm`.
v28 — 2회차 원자료 표를 부르는 이름을 2회차 07 · 사실표 「같은 말 · 같은 값」(2회차 원자료 파일 줄 — 테이블을 배운 뒤는 「설비 테이블 · 구성 요소 테이블」과 「행」)대로 맞춘 판:
05 가이드 「구성 요소 표 · 줄」 → 「구성 요소 테이블 · 행」, 두 가이드 폴더 표 「설비 자료 표」 → 「원자료 테이블(plant 폴더)」, 05 부탁 글 FIRST 「설비 자료와 이어지거든」 → 「구성 요소 테이블과 이어지거든」,
05 결과 화면 「받은 설비 자료(…)에 없습니다」 → 「구성 요소 테이블(…)에 없습니다」, 06 알림 「설비 자료 sensors.csv」 → 「센서 테이블(data/plant/sensors.csv)」. 말만 바뀐 판이라 Codex 시험은 다시 돌리지 않았다(코딩랩 「부탁 글」).
v29(통합반만) — v28에서 실전반 몫을 뺀 판(2026-12-16 반마다 나눔 — workspace 269e041d). 실전반은 v28 그대로이고, 공통 과정의 파일은 두 반이 바이트까지 같다.
v30 — 2026-12-17 「왜 SOP와 결정표로 옮기나」를 자료와 화면에서 푼 판(3회차 마지막 정독, workspace c15d09574): 운전팀 요청 글 · 05 가이드의 취지를 「경보가 뜨면 프로그램이 읽고 판정하게」로,
05 결과 화면의 결정표를 입력 데이터마다 한 열로(읽지 못한 조건은 적힌 글 그대로 보임), 두 랩 규칙 파일에 쉼표 줄(session3_criteria_lab.RULES), 06 업무 값에서 쓰이지 않던 남은_주문을 뺌,
부탁 글 스물셋을 확정 글로(05 6장의 쿨러 핀 세척 고침도 가이드에 든 부탁이 됐다).
v31 — 2026-12-17 학생 번호를 새 수업 순서로(05는 3-4, 06은 3-7 — 구성/통합반/03회차/구성.json playback), 05 추가 단계의 첫 고침 부탁(FAN_DECIDE)이 두 SOP의 조치 종류 · 담당 역할을 함께 정하게
(앞 글은 쿨러 팬 점검만 정해 시험 세 번 가운데 한 번 벨트 교체의 담당 역할이 「매뉴얼에 없음」으로 남았다).
v32 — 2026-12-17 근본 고침(사용자 「랩같은거말이야 뭐든지 근본수정으로 가야한다」): ① 따옴표 없는 쉼표로 칸이 밀린 줄을 표 읽기가 짐작해 잇던 코드(v4 ~ v22에서 Codex가
다르게 쓸 때마다 덧댄 것 — v17 줄의 numbers도)를 지우고, 그 자리를 대고 멈춘다. 쓰는 쪽은 v30의 쉼표 줄이 맡는다. ② 06에 자기 조치나 자기 경보 자료(--alarm)를 넣을 때 설정 ·
업무 값 · 센서 한계가 모자라면 파이썬 오류가 쏟아지던 것을, 무엇이 어느 파일에 없는지 알리게 했다(actions.case_of · business_of · unset_said, 시험 own_data). ③ 규칙 파일의 공통 줄이 PowerShell로 읽는 법까지 적은 판
(project_layout.AI_RULES — 2회차 녹화에서 나온 근본 고침).
v33 — 2026-12-17 05 가이드만(랩 폴더는 v32와 글자까지 같다): 6단계에서 보내는 고침 부탁(FIX)을 녹화에서 실제로 받은 표의 세 줄(캐비닛 환기 보강의 구성 요소, 근본 조치 두 개의
작업 전제 조건)로 바꾸고, 5 · 6단계 글을 카드 둘의 구성 요소 · 작업 전제 조건 · 안전 조건을 함께 보게 고쳤다. 06은 v32 그대로다.
v34 — 2026-12-17 조건의 조치 값에 번호와 이름을 함께 적으면(머리 줄과 표 읽기가 받는 꼴) 「이렇게 읽었습니다」 알림이 뜨던 것을 없앴다(tables.NAMED_SOP).
v35 — 2026-12-17 실전반만. 규칙 파일의 extra 줄이 「추가 단계나 이 폴더를 먼저 말하기 전에는」으로 — 부탁에 폴더를 대도 규칙이 막던 것(project_layout.EXTRA_RULE).
v36 — 2026-12-17 판단 기능 랩만. 06 가이드 10단계에 `--set 못_만든_개수=500`의 500이 개수가 아니라 한 개 값(원)이라는 한 문장(감독 이름 검토).
v37 — 2026-12-17 두 랩 가이드 글만(랩 폴더는 v36과 같다): 사용자 「가이드문서에는 진짜 필요한 정보만」으로 단계마다 겹친 풀이를 덜고, 결과 화면 글과 다른 이름(1 · 2 · 3호기 → HYD-01, HYD-02, HYD-03 · 「매뉴얼에 없음」 줄의 「—」 · 1,667원의 가정)을 맞추고,
  첫 단계 폴더 표의 AGENTS.md 줄에 되묻는 줄이 랩 연습용이라는 한 마디, 05 5단계에 「넣을 수 없는 줄」 알림이 뜨면 그 자리와 까닭을 Codex에 알려 고친다는 조심 한 줄(05덧 녹화에서 실제로 떴다).
v38 — 2026-12-24 두 랩 모두 ZIP에서 가이드를 뺐다. 가이드는 웹 하나다(랩 폴더는 v37과 같다).
v39 — 2026-12-28 판단 기능 랩만. .csv를 열 때 뜨는 확장 설치 알림을 끄는 설정 한 줄(.vscode/settings.json — project_layout.EDITOR). 그 밖의 바이트는 v38과 같다.
  조치 기준 랩의 낸 ZIP은 v38 그대로이고, 다음에 다시 지을 때 같은 줄이 든다(두 반을 함께 짓는다 — 한 반만 지으면 same_zip이 그 파일을 대며 멈춘다).
"""
from pathlib import Path
import argparse
import shutil
import tempfile

from lab_package import ROOT, pack, entry, register, student_files
from project_layout import EXTRA_FOLDER, errors, integrated_errors, same_zip, to_integrated
import data_session3 as D
import session3_criteria_lab as CL
import session3_judge_lab as JL

# 옛 구조 생성기가 같은 랩에 쓰던 package-index id(build_session3_lab.ID) — 이 생성기가 등록할 때 지운다
OLD_IDS = {('통합반', 'criteria'): ('integrated-03-criteria',), ('통합반', 'judge'): ('integrated-03-judge',), ('실전반', 'judge'): ('practical-03-judge',)}

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/03회차/랩', prefix='integrated', version='v39-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/03회차/랩', prefix='practical', version='v39-practical')}
LABS = {'criteria': CL, 'judge': JL}
FOLDERS = {module.FOLDER for module in LABS.values()}
# extra/에만 둘 자료의 표식 — extra/ 밖 학생 파일(랩 폴더 옆 가이드까지)에 한 번이라도 나오면 새어 든 것이다(extra_errors).
# 05: 운전팀 다음 요청의 첫 상황 줄(매뉴얼 8.1 · 8.2의 SOP 이름은 data/ 매뉴얼에 원래 있어 표식이 되지 못한다), 06: 2호기 생산 오더 번호(설비 코드 HYD-02는 data/plant/에 원래 있다).
EXTRA_MARKS = {CL.FOLDER: ('원격 자동일 때 쿨러 팬 점검을 정비 요청으로 내기',), JL.FOLDER: ('MO-0930-0415',)}
WEB = {CL.FOLDER: {'통합반': '3-4', '실전반': '3-4-plus'}, JL.FOLDER: {'통합반': '3-7', '실전반': '3-7-plus'}}      # 랩마다 학생이 여는 웹 가이드의 번호(가이드/웹에낼것.txt) — ZIP에는 가이드를 넣지 않는다. 옆에 짓는 옛 꼴 가이드는 녹화 도구와 시험이 읽는다
ADDON = '_실전반덧붙임'      # 실전반에만 내는 가이드의 이름 꼬리 — <랩>_실전반덧붙임_guide.html
ADDON_DIR = '덧붙임'          # 실전반 산출물에서 그 가이드를 두는 자리 — 랩/ 옆(<과정>/실습/03회차/덧붙임/)
WORK = ROOT / '작업/검사/session3-projects'      # --apply가 사본을 짓는 자리(끝나면 지운다)


def extra_errors(folder, module):
    """실전반 판 랩 폴더의 extra/가 생성기가 정한 그대로인가, 그 자료가 extra/ 밖(받은 원자료 · 앱 · 규칙 · 랩 폴더 옆 가이드)에 새어 있지 않은가 → 걸린 것 목록.
    2회차 build_session2_projects.extra_errors와 같은 검사를 3회차 랩의 자료와 표식으로 한다."""
    want = {path: text.encode('utf-8') for path, text in module.extra_files().items()}
    root = EXTRA_FOLDER + '/'
    if not want or any(not path.startswith(root) for path in want):
        return [f'{module.FOLDER}: extra_files의 경로가 비었거나 {root} 밖입니다: {sorted(want)}']
    files = {p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}
    got = {path: data for path, data in files.items() if path.startswith(root)}
    out = [f'{folder.name}/{path}: extra/에 {"없음" if path not in got else "생성기가 정한 것과 다름"}' for path in sorted(want) if got.get(path) != want[path]]
    out += [f'{folder.name}/{path}: 생성기가 정하지 않은 파일이 extra/에 있음' for path in sorted(set(got) - set(want))]
    if not all(any(mark.encode('utf-8') in data for data in want.values()) for mark in EXTRA_MARKS[folder.name]):
        out.append(f'{folder.name}: 표식 {EXTRA_MARKS[folder.name]}이 extra/ 자료에 없습니다 — 자료가 바뀌었으면 EXTRA_MARKS를 다시 고릅니다(표식이 없으면 새어 듦을 재지 못한다).')
    guide = folder.with_name(folder.name + '_guide.html')
    outside = {**{path: data for path, data in files.items() if not path.startswith(root)}, **({guide.name: guide.read_bytes()} if guide.is_file() else {})}
    for mark in EXTRA_MARKS[folder.name]:
        out += [f'{path}: extra/에만 둘 「{mark}」가 extra/ 밖에 있음' for path, data in sorted(outside.items()) if mark.encode('utf-8') in data]
    return out


def make(module, folder, course):
    """그 과정 판 랩 폴더를 짓는다 — 실전반 판을 쓰고, 통합반이면 실전반 몫을 뺀다. → (랩 정의, 단계)."""
    L, steps = module.build(folder)
    if course == '통합반':
        to_integrated(folder, module.share())
    return L, steps


def validate(folder, L, steps, course):
    """구조 검사(project_layout.errors)와 반 검사(실전반 extra_errors · 통합반 integrated_errors)를 본 뒤 ZIP을 묶고, 목록 항목을 만들어 verify_packages로 확인한다."""
    module = next(m for m in LABS.values() if m.FOLDER == folder.name)
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    issues += extra_errors(folder, module) if course == '실전반' else integrated_errors(folder, module.share(), EXTRA_MARKS[folder.name])
    if issues:
        raise ValueError(issues)
    pack(folder, guide=False)
    item = entry(COURSES[course]['prefix'] + '-03-' + folder.name.removesuffix('-lab'), course, '온라인 03회차', L['title'], COURSES[course]['version'], folder,
                 guide_web=WEB[folder.name][course])
    from verify_packages import check_zip, verify_lab
    problem = check_zip(folder.with_suffix('.zip'), folder, guide=False)[0]
    if problem:
        raise ValueError(f'{folder.with_suffix(".zip")}: ZIP이 랩 폴더와 다릅니다 — {problem}')
    verify_lab(item)
    return item


def write_extra_guide(module, where):
    """실전반에만 내는 가이드를 where에 쓰고 → 그 경로. 그 자리에 앞 판의 덧붙임 ZIP이 남아 있으면 지운다(자료는 이제 실습 ZIP의 extra/에 있다)."""
    name = module.FOLDER
    page, more = module.extra_guide()
    where.mkdir(parents=True, exist_ok=True)
    guide = where / (name + ADDON + '_guide.html')
    guide.write_bytes(page.encode('utf-8'))
    old = where / (name + ADDON + '.zip')
    if old.exists():
        old.unlink()
        print(f'{old} — 앞 판의 덧붙임 ZIP을 지움(자료는 실습 ZIP의 extra/에 있다)')
    print(f'{guide} — 실전반에만 내는 가이드 · 절 {", ".join(s["name"] for s in more)}')
    return guide


def replace_generated(source, target, dest):
    """검사가 끝난 사본 하나만 산출물 자리에 바꿔 끼운다(랩 폴더 · 가이드 · ZIP)."""
    target = target.resolve()
    if target.parent != dest.resolve() or target.name != source.name or target.name not in FOLDERS:
        raise ValueError(f'{target}: 3회차 랩 두 자리 밖에는 반영하지 않습니다.')
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    for suffix in ('_guide.html', '.zip'):
        shutil.copyfile(source.parent / (source.name + suffix), target.parent / (target.name + suffix))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=list(LABS))
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', type=Path, help='저장소 작업/ 아래 새 검사 폴더 — 목록은 등록하지 않음')
    where.add_argument('--apply', action='store_true', help='사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록')
    parser.add_argument('--course', choices=list(COURSES), default='통합반')
    args = parser.parse_args()
    module = LABS[args.lab]
    name = module.FOLDER
    practical = args.course == '실전반'
    if args.dest:
        parent = args.dest.resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            parser.error('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        folder = parent / name
        if folder.exists():
            parser.error(f'{folder}: 검사 폴더가 이미 있습니다. 다른 --dest를 씁니다.')
        L, steps = make(module, folder, args.course)
        validate(folder, L, steps, args.course)
        if practical:      # 견줄 통합반 판을 같은 생성기로 따로 지어 실습 ZIP을 견준다
            with tempfile.TemporaryDirectory(dir=parent, prefix='integrated-') as temp:
                twin = Path(temp) / name
                L2, steps2 = make(module, twin, '통합반')
                validate(twin, L2, steps2, '통합반')
                same_zip(folder.with_suffix('.zip'), twin.with_suffix('.zip'), name, module.share())
            write_extra_guide(module, parent / ADDON_DIR)
    else:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
            source = Path(temp).resolve() / name
            L, steps = make(module, source, args.course)
            validate(source, L, steps, args.course)
            dest = COURSES[args.course]['dest']
            if practical:      # 실전반 실습 ZIP에서 실전반 몫을 뺀 것은 이미 바꿔 끼운 통합반 실습 ZIP과 같아야 한다 — 통합반을 먼저 --apply한다
                same_zip(source.with_suffix('.zip'), COURSES['통합반']['dest'] / (name + '.zip'), name, module.share())
            folder = dest / name
            replace_generated(source, folder, dest)
            # 같은 ZIP 자리를 옛 구조 생성기(build_session3_lab.ID)의 id로 가리키던 줄은 지운다 — 남으면 그 줄의 옛 해시로 verify_packages가 멈춘다
            register([validate(folder, L, steps, args.course)], drop=OLD_IDS.get((args.course, args.lab), ()))
            if practical:
                write_extra_guide(module, dest.parent / ADDON_DIR)
    print(folder)


if __name__ == '__main__':
    main()
