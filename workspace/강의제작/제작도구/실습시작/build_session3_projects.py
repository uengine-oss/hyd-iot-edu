"""3회차 VS Code 랩 하나(조치 기준 만들기 action-criteria-lab 또는 판단 기능 만들기 judgement-lab)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session3_projects.py criteria --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session3_projects.py judge --apply [--course 실전반]

- 랩의 내용은 session3_criteria_lab(05) · session3_judge_lab(06)이 갖고, 강사가 05 끝에 고른 표 넷은 session3_answers 한 곳에 있다(06이 app/features/에 넣는다).
- 실전반은 같은 생성 길 끝에 한 단계를 얹은 판이다(코딩랩 K-10) — 05는 운전팀의 다음 요청(next_request/ops_request_fan.md)으로 SOP 둘을 같은 기준으로 더하고,
  06은 2호기 경보(next_alarm/)에 같은 판단 기능을 쓴다. 얹은 단계의 자료는 공통 단계가 읽는 data/ 밖, 랩 맨 위의 따로 된 폴더에 있고, 제공 코드는
  두 과정이 같다. 두 판이 얹은 몫 말고 같은지는 reference/session3_trials.py가 잰다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고(랩 폴더 · 가이드 · ZIP) 목록(package-index.json)은 건드리지 않는다 — 녹화 전 시험(코딩랩 길 5)은 이 ZIP을 그대로 푼 폴더로 한다.
  --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다.
- 학생용 완성본(코딩랩 K-4)은 녹화 뒤 강사의 마지막 판으로 만든다 — 아직 없다.

판: v15 — 2026-12-08 처음부터 새로 지은 판(v11)에 사용자가 확정한 흐름 HTML 4판의 부탁 글과 단계를 넣고(v12), 녹화 전 시험 넷에서 드러난 곳을 고친 판(v13 · v14 — 경위는 git 이력)에, 한 부탁에 지시를 몰아넣지 않는 부탁 글 규칙(영상_실습 V-13 — 「프롬포트가 너무 과하게 긴데요」)대로 긴 부탁 셋(05 첫 SOP · 06 판정 기능 · 실전반 05 애매한 줄 정하기)을 둘로 나누고, 기대 답 상황 목록을 부탁 글에서 운전팀 요청 글(data/ops_request.md · ops_request_fan.md)로 옮긴 판. 나눈 06 판정 부탁의 시험에서 감점액 문장이 모든 판정에 걸려 「제외 200,000원」이 나와 「그때」로 감점일 때만으로 좁혔고, Codex가 여러_규칙이_맞을_때 글을 짐작해 견주다 틀려 빈 판정 기능 머리와 tables.policy에 그 글을 읽는 법을 적었으며, 결과 화면을 모든 랩이 함께 쓰는 모양(lab_theme.py — 판정 꼬리표, 기대 답 시험은 「✓ 같음」)으로 바꿨다. 옛 3회차 생성기(build_session3_lab.py)의 판은 쓰지 않는다.
v16 — 부탁 글을 학생이 화면에서 본 것과 강사에게 들은 것만 딛고 서게 다시 쓴 판(영상_실습 V-15 — 흐름 원고만 읽은 학생 역이 멈칫한 자리 · 「정말 그래도 되나」를 짚은 곳: 4번 상황의 까닭, 첫 SOP 구성 요소 칸의 뜻, 24시간이 금지가 아닌 까닭(8.8 감점), Priority를 고르는 까닭, 판정할 수 없음이 사람에게 넘기는 것, 50 ℃를 채우는 까닭, 벨트 조건과 진단 문장의 차이). 「기대 답」을 화면 · 빈 표 · 부탁 글 모두 「맞는 답」으로(칸 맞는_판정), 결과 화면의 맞은 규칙 칸은 「지금 해도 되나 1」 대신 그 규칙의 조건과 판정을 읽은 말(tables.rule_words)로.
v17 — 견줄 성과 표의 환산값에 천 단위 쉼표를 따옴표 없이 적은 줄(v16 실전반 시험에서 Codex가 쓴 「1,667원/개」)을 예전 판은 환산값 「1」로 읽고
알리지 않아 1등이 바뀌었다. 표 읽기(tables.read numbers)가 갈린 수를 한 수로 잇고, 견주기(actions.compare)가 그 줄을 어떻게 읽었는지 「알아 둘 것」으로 보인다.
"""
from pathlib import Path
import argparse
import shutil
import tempfile

from lab_package import ROOT, pack, entry, register, student_files
from project_layout import errors
import data_session3 as D
import session3_criteria_lab as CL
import session3_judge_lab as JL

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/03회차/랩', prefix='integrated', version='v16-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/03회차/랩', prefix='practical', version='v16-practical')}
LABS = {'criteria': CL, 'judge': JL}
# 실전반 끝 단계(코딩랩 K-10)가 쓰는 입력 — 두 판의 다른 차이는 reference/session3_trials.practical이 잰다
PRACTICAL_FILES = {CL.FOLDER: [f'{D.NEXT_REQUEST_FOLDER}/{D.OPS_REQUEST_FAN_NAME}'],
                   JL.FOLDER: [f'{D.NEXT_FOLDER}/alarm_case.json', f'{D.NEXT_FOLDER}/business_values.csv']}
WORK = ROOT / '작업/검사/session3-projects'      # --apply가 사본을 짓는 자리(끝나면 지운다)


def validate(folder, L, steps, course):
    """구조 검사(project_layout.errors)와 실전반 끝 단계 파일을 본 뒤 ZIP을 묶고, 목록 항목을 만들어 verify_packages로 확인한다."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    want = PRACTICAL_FILES[folder.name]
    if course == '실전반':
        issues += [f'{folder / name}: 실전반 끝 단계가 쓰는 파일이 없습니다.' for name in want if not (folder / name).is_file()]
    else:
        issues += [f'{folder / name}: 통합반 판에 실전반 끝 단계의 파일이 있습니다.' for name in want if (folder / name).exists()]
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


def replace_generated(source, target, dest):
    """검사가 끝난 사본 하나만 산출물 자리에 바꿔 끼운다(랩 폴더 · 가이드 · ZIP)."""
    target = target.resolve()
    if target.parent != dest.resolve() or target.name != source.name or target.name not in PRACTICAL_FILES:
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
    if args.dest:
        parent = args.dest.resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            parser.error('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        folder = parent / name
        if folder.exists():
            parser.error(f'{folder}: 검사 폴더가 이미 있습니다. 다른 --dest를 씁니다.')
        L, steps = module.build(folder, args.course)
        validate(folder, L, steps, args.course)
    else:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
            source = Path(temp).resolve() / name
            L, steps = module.build(source, args.course)
            validate(source, L, steps, args.course)
            dest = COURSES[args.course]['dest']
            folder = dest / name
            replace_generated(source, folder, dest)
            register([validate(folder, L, steps, args.course)])
    print(folder)


if __name__ == '__main__':
    main()
