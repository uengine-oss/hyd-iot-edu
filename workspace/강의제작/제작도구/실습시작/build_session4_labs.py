"""4회차 VS Code 랩 하나(ingest-extract · ingest-load · ingest-update)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session4_labs.py extract --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session4_labs.py load --apply [--course 실전반]

- 랩의 내용은 session4_labs, 자료는 data_session4, 미리 주는 코드는 session4_shared/, 강사 판 기능은 reference/session4_answers 한 곳에 있다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고(랩 폴더 · 가이드 · ZIP) 목록(package-index.json)은 건드리지 않는다 — 녹화 전 시험(코딩랩 길 5)은 이 ZIP을 그대로 푼 폴더로 한다.
  --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다(옛 4회차 랩 두 폴더 knowledge-extract-lab · knowledge-graph-lab은 새 판이 들어가는 커밋에서 지운다).
- 학생용 완성본(코딩랩 K-4)은 녹화 뒤 강사의 마지막 판으로 만든다 — 아직 없다.

판: v1 — 2026-12-09 처음부터 새로 지은 판. 옛 4회차 생성기(build_session4_projects.py)의 내용은 쓰지 않는다(공통 C-1).
"""
from pathlib import Path
import argparse
import shutil
import tempfile

from lab_package import ROOT, pack, entry, register, student_files
from project_layout import errors
import session4_labs as L4

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/04회차/랩', prefix='integrated', version='v1-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/04회차/랩', prefix='practical', version='v1-practical')}
WORK = ROOT / '작업/검사/session4-labs'      # --apply가 사본을 짓는 자리(끝나면 지운다)
# 실전반 끝 단계(코딩랩 K-10)가 쓰는 입력
PRACTICAL_FILES = {'ingest-extract-lab': ['data/manuals/hx45_heat_exchanger_manual.md']}


def validate(folder, L, steps, course):
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    want = PRACTICAL_FILES.get(folder.name, [])
    if course == '실전반':
        issues += [f'{folder / name}: 실전반 끝 단계가 쓰는 파일이 없습니다.' for name in want if not (folder / name).is_file()]
    else:
        issues += [f'{folder / name}: 통합반 판에 실전반 끝 단계의 파일이 있습니다.' for name in want if (folder / name).exists()]
    if issues:
        raise ValueError(issues)
    pack(folder)
    item = entry(COURSES[course]['prefix'] + '-04-' + folder.name.removesuffix('-lab'), course, '온라인 04회차', L['title'], COURSES[course]['version'], folder,
                 guide_steps=[s['name'] for s in steps])
    from verify_packages import check_zip, verify_lab
    problem = check_zip(folder.with_suffix('.zip'), folder)[0]
    if problem:
        raise ValueError(f'{folder.with_suffix(".zip")}: ZIP이 랩 폴더와 다릅니다 — {problem}')
    verify_lab(item)
    return item


def replace_generated(source, target, dest):
    target = target.resolve()
    if target.parent != dest.resolve() or target.name != source.name or target.name not in {f for f, _ in L4.LABS.values()}:
        raise ValueError(f'{target}: 4회차 랩 자리 밖에는 반영하지 않습니다.')
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    for suffix in ('_guide.html', '.zip'):
        shutil.copyfile(source.parent / (source.name + suffix), target.parent / (target.name + suffix))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=list(L4.LABS))
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', type=Path, help='저장소 작업/ 아래 새 검사 폴더 — 목록은 등록하지 않음')
    where.add_argument('--apply', action='store_true', help='사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록')
    parser.add_argument('--course', choices=list(COURSES), default='통합반')
    args = parser.parse_args()
    name = L4.LABS[args.lab][0]
    if args.dest:
        parent = args.dest.resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            parser.error('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        folder = parent / name
        if folder.exists():
            parser.error(f'{folder}: 검사 폴더가 이미 있습니다. 다른 --dest를 씁니다.')
        L, steps = L4.build(args.lab, folder, args.course)
        validate(folder, L, steps, args.course)
    else:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
            source = Path(temp).resolve() / name
            L, steps = L4.build(args.lab, source, args.course)
            validate(source, L, steps, args.course)
            dest = COURSES[args.course]['dest']
            folder = dest / name
            replace_generated(source, folder, dest)
            register([validate(folder, L, steps, args.course)])
    print(folder)


if __name__ == '__main__':
    main()
