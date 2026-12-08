"""3회차 VS Code 랩 하나(조치 기준 만들기 action-criteria-lab 또는 판단 기능 만들기 judgement-lab)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session3_projects.py criteria --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session3_projects.py judge --apply [--course 실전반]

- 랩의 내용은 session3_criteria_lab(05) · session3_judge_lab(06)이 갖고, 강사가 05 끝에 고른 표 넷은 session3_answers 한 곳에 있다(06이 app/features/에 넣는다).
- 실전반은 같은 생성 길 끝에 한 단계를 얹은 판이다(코딩랩 K-10) — 05는 운전팀의 다음 요청(data/ops_request_fan.md)으로 SOP 둘을 같은 기준으로 더하고,
  06은 2호기 경보(data/next_alarm/)에 같은 판단 기능을 쓴다. 두 판이 얹은 몫 말고 같은지는 reference/session3_trials.py가 잰다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고(랩 폴더 · 가이드 · ZIP) 목록(package-index.json)은 건드리지 않는다 — 녹화 전 시험(코딩랩 길 5)은 이 ZIP을 그대로 푼 폴더로 한다.
  --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다.
- 학생용 완성본(코딩랩 K-4)은 녹화 뒤 강사의 마지막 판으로 만든다 — 아직 없다.

판: v14 — 2026-12-08 처음부터 새로 지은 판(v11, 독립 검토 고침까지)에, 사용자가 확정한 흐름 HTML 4판의 부탁 글 · 06 「표 한 줄 바꿔 보기」 단계와 공용 규칙 파일 줄(project_layout.AI_RULES)을 더한 v12(강사 참조 시험 reference/session3_trials.py v12 통과)에, 06 판정 기능 단계의 둘째 부탁(결정표 규칙을 읽어 오는 곳을 Codex에 물어 파일 링크로 찾아간다 — 영상_실습 V-15)을 더한 v13에, 판정 기능 부탁의 「값을 모르는 규칙은 다른 규칙이 맞았더라도 건너뛰지 않는다」를 분명히 한 판(v13 가이드 부탁 그대로 시험에서 Codex 한 번이 그 규칙을 건너뛰어 기대 답 8이 감점으로 나왔다 — 코딩랩 길 11), 실전반 05 마지막 부탁 「셋째」를 「작업 전제 조건 줄로 둬」로(v12 시험에서 Codex가 이미 있던 벨트 조건 줄을 지웠다), 06 판정 기능 단계의 할 일에 「정한 것을 기대 답 한두 줄에 대어 본다」(학생 역 리허설 v13 — 두 결정 모두 「판정할 수 없음」 추천을 받으면 시험 세 줄이 어긋난다), 05 할 일 줄에 학생 역 리허설 v13이 가이드 밖 지식으로 메운 정할 거리(제외와 감점은 8.8 문장으로 · 구성 요소 기준 · 「매뉴얼에 없음」을 적는 자리 · 안전 조건과 금지 사항 · Hit Policy를 고르는 물음)와 카드 머리의 설비 잇기 알림 보기. 옛 3회차 생성기(build_session3_lab.py)의 판은 쓰지 않는다.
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

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/03회차/랩', prefix='integrated', version='v14-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/03회차/랩', prefix='practical', version='v14-practical')}
LABS = {'criteria': CL, 'judge': JL}
# 실전반 끝 단계(코딩랩 K-10)가 쓰는 입력 — 두 판의 다른 차이는 reference/session3_trials.practical이 잰다
PRACTICAL_FILES = {CL.FOLDER: ['data/' + D.OPS_REQUEST_FAN_NAME],
                   JL.FOLDER: [f'data/{D.NEXT_FOLDER}/alarm_case.json', f'data/{D.NEXT_FOLDER}/business_values.csv']}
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
