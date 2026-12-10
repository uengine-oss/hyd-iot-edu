"""3회차 VS Code 랩 하나(조치 기준 만들기 action-criteria-lab 또는 판단 기능 만들기 judgement-lab)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session3_projects.py criteria --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session3_projects.py judge --apply [--course 실전반]

- 랩의 내용은 session3_criteria_lab(05) · session3_judge_lab(06)이 갖고, 강사가 05 끝에 고른 표 넷은 session3_answers 한 곳에 있다(06이 app/features/에 넣는다).
- 실전반은 통합반과 같은 실습 ZIP 한 벌에, 그 랩 끝에 얹는 단계의 자료를 따로 묶은 「실전반 덧붙임 ZIP」을 더 받는다(코딩랩 「실전반 덧붙임」 —
  2회차 build_session2_projects와 같은 꼴). 실습 ZIP은 두 반이 바이트까지 같아야 한다 — 실전반을 만들 때 통합반 실습 ZIP과 견줘 다르면 멈춘다
  (build_session2_projects.same_zip). 덧붙임 ZIP(<랩>_실전반덧붙임.zip)은 실전반 산출물의 덧붙임/ 자리(verify_packages가 보는 랩/ 밖)에 두고,
  안의 경로는 랩 폴더 이름부터 시작해 실습 ZIP을 풀었던 자리에 풀면 랩 폴더 맨 위에 합쳐진다. 05 덧붙임은 운전팀의 다음 요청(next_request/)과
  10 · 11절 가이드, 06 덧붙임은 2호기 경보(next_alarm/)와 11절 가이드다. 덧붙임을 푼 폴더가 뜻대로 도는지는 reference/session3_trials.py가 잰다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고(랩 폴더 · 가이드 · ZIP) 목록(package-index.json)은 건드리지 않는다 — 녹화 전 시험(코딩랩 길 5)은 이 ZIP을 그대로 푼 폴더로 한다.
  --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다.
- 학생용 완성본(코딩랩 K-4)은 녹화 뒤 강사의 마지막 판으로 만든다 — 아직 없다.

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
"""
from pathlib import Path
import argparse
import shutil
import tempfile
import zipfile

from lab_package import ROOT, pack, entry, register, student_files, write_zip
from project_layout import errors
import data_session3 as D
import session3_criteria_lab as CL
import session3_judge_lab as JL
from build_session2_projects import same_zip      # 두 반의 실습 ZIP 바이트 견주기 — 2회차와 한 함수

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/03회차/랩', prefix='integrated', version='v26-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/03회차/랩', prefix='practical', version='v26-practical')}
LABS = {'criteria': CL, 'judge': JL}
FOLDERS = {module.FOLDER for module in LABS.values()}
# 덧붙임 자료가 풀리는 랩 맨 위 폴더 — 실습 ZIP에 있으면 공통 단계에 새어 든다(validate가 막는다)
ADDON_TOPS = {CL.FOLDER: D.NEXT_REQUEST_FOLDER, JL.FOLDER: D.NEXT_FOLDER}
ADDON = '_실전반덧붙임'      # 실전반 덧붙임 ZIP · 가이드 이름 꼬리 — <랩>_실전반덧붙임.zip, 그 안과 옆의 <랩>_실전반덧붙임_guide.html
ADDON_DIR = '덧붙임'          # 실전반 산출물에서 덧붙임 ZIP을 두는 자리 — 랩/ 옆(<과정>/실습/03회차/덧붙임/)
WORK = ROOT / '작업/검사/session3-projects'      # --apply가 사본을 짓는 자리(끝나면 지운다)


def validate(folder, L, steps, course):
    """구조 검사(project_layout.errors)를 보고 실습 폴더에 덧붙임 자료가 없는지 본 뒤 ZIP을 묶고, 목록 항목을 만들어 verify_packages로 확인한다."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    top = folder / ADDON_TOPS[folder.name]
    if top.exists():
        issues.append(f'{top}: 실습 폴더에 덧붙임 자료가 있습니다 — 덧붙임 자료는 실전반 덧붙임 ZIP에만 둡니다.')
    if issues:
        raise ValueError(issues)
    pack(folder)
    item = entry(COURSES[course]['prefix'] + '-03-' + folder.name.removesuffix('-lab'), course, '온라인 03회차', L['title'], COURSES[course]['version'], folder,
                 guide_steps=[s['name'] for s in steps])
    from verify_packages import check_zip, verify_lab
    problem = check_zip(folder.with_suffix('.zip'), folder)[0]
    if problem:
        raise ValueError(f'{folder.with_suffix(".zip")}: ZIP이 랩 폴더와 다릅니다 — {problem}')
    verify_lab(item)
    return item


def write_addon(module, where):
    """실전반 덧붙임 ZIP과 그 가이드를 where에 쓴다 → ZIP 경로. 다 쓴 뒤 ZIP을 다시 읽어 생성기가 낸 것과 같은지 본다."""
    files, page, extra = module.addon()
    name = module.FOLDER
    guide = name + ADDON + '_guide.html'
    if any(not path.startswith(f'{name}/{ADDON_TOPS[name]}/') for path in files):
        raise ValueError(f'{name}: 덧붙임 ZIP 안 경로는 {name}/{ADDON_TOPS[name]}/부터 시작해야 합니다 — 실습 ZIP을 풀었던 자리에 풀면 랩 폴더 맨 위에 합쳐지게.')
    where.mkdir(parents=True, exist_ok=True)
    (where / guide).write_bytes(page.encode('utf-8'))
    archive = write_zip(where / (name + ADDON + '.zip'), [*files.items(), (guide, page.encode('utf-8'))])
    with zipfile.ZipFile(archive) as z:
        got = {n: z.read(n) for n in z.namelist()}
    if got != {**files, guide: page.encode('utf-8')}:
        raise ValueError(f'{archive}: 덧붙임 ZIP을 다시 읽은 것이 생성기가 낸 것과 다릅니다.')
    print(f'{archive} — 덧붙임 {len(files)}개 파일 · 가이드 절 {", ".join(s["name"] for s in extra)}')
    return archive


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
        L, steps = module.build(folder)
        validate(folder, L, steps, args.course)
        if practical:      # 견줄 통합반 판을 같은 생성기로 따로 지어 실습 ZIP을 바이트로 견준다
            with tempfile.TemporaryDirectory(dir=parent, prefix='integrated-') as temp:
                twin = Path(temp) / name
                L2, steps2 = module.build(twin)
                validate(twin, L2, steps2, '통합반')
                same_zip(folder.with_suffix('.zip'), twin.with_suffix('.zip'))
            write_addon(module, parent / ADDON_DIR)
    else:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
            source = Path(temp).resolve() / name
            L, steps = module.build(source)
            validate(source, L, steps, args.course)
            dest = COURSES[args.course]['dest']
            if practical:      # 실전반 실습 ZIP은 이미 바꿔 끼운 통합반 실습 ZIP과 같아야 한다 — 통합반을 먼저 --apply한다
                same_zip(source.with_suffix('.zip'), COURSES['통합반']['dest'] / (name + '.zip'))
            folder = dest / name
            replace_generated(source, folder, dest)
            register([validate(folder, L, steps, args.course)])
            if practical:
                write_addon(module, dest.parent / ADDON_DIR)
    print(folder)


if __name__ == '__main__':
    main()
