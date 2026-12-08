"""2회차 VS Code 랩 하나(설계 랩 ontology-lab 또는 그래프 랩 graph-lab)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session2_projects.py ontology --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session2_projects.py graph --apply [--course 실전반]

- 랩의 내용은 session2_design_lab(06-1 · 06-2) · session2_graph_lab(07)이 갖고, 07이 받는 06-2 강사 완성본은 reference/session2_feature_answers 한 곳에 있다.
- 실전반은 같은 생성 길 끝에 한 단계를 얹은 판이다(코딩랩 K-10) — 설계 랩은 새 설비와 현장의 새 질문을 맞는 답에 먼저 더하고 같은 기능을 다시 돌리기,
  그래프 랩은 같은 매핑 표로 새 설비만 돌아가는 랩 DB에 더하고 기존 질문 · 새 질문 묻기. 두 단계는 같은 새 설비 자료 한 벌(data_session2_design.write_new_unit)을 쓴다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고 목록(package-index.json)은 건드리지 않는다. --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다.
- 학생용 완성본(코딩랩 K-4)은 06-2 · 07 녹화 뒤 녹화에서 지은 파일로 만든다 — 아직 없다.

판(VERSIONS): v103 — 기능 만드는 랩으로 다시 지은 판(흐름 사용자 OK 2026-12-08 「ㅇㅋ 이대로」 · 「ㅇㅇ 이게 완벽 ㅇㅇ」). 설계 랩은 원자료와 질문을 주면 수업 모델이
스키마 초안을 내는 기능(draft_schema.py · criteria.md)을 학생이 짓고 `python run.py draft`로 돌린다. 그래프 랩은 06-2 강사 완성본과 그 스키마를 받아 매핑 표를 짓고,
틀이 그 표로 유일 제약 · MERGE 쿼리를 지어 넣으며(`load`), 질문 쿼리를 물을 값마다 보낸다(`ask`). 옛 판(v102까지)의 손 설계 · 손 적재 흐름과 그 실행기는 git 이력에 있다.
"""
from pathlib import Path
import argparse
import shutil
import tempfile

from lab_package import ROOT, pack, entry, register, student_files
from project_layout import errors
import session2_design_lab as DL
import session2_graph_lab as GL

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/02회차/랩', prefix='integrated', version='v103-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/02회차/랩', prefix='practical', version='v103-practical')}
LABS = {'ontology': DL.build, 'graph': GL.build}
WORK = ROOT / '작업/검사/session2-projects'      # --apply가 사본을 짓는 자리(끝나면 지운다)


def practical_files(lab):
    """실전반 끝 단계(코딩랩 K-10)가 쓰는 파일 — 새 설비 자료 한 벌은 두 랩이 같이 쓴다."""
    return [f'data/{DL.DD.NEW_FOLDER}/{name}' for name in ('equipment.csv', 'components.csv', 'sensors.csv', 'field_notes.md')]


def validate(folder, L, steps, course):
    """구조 검사(project_layout.errors)와 실전반 끝 단계 파일을 본 뒤 ZIP을 묶고, 목록 항목을 만들어 verify_packages로 확인한다."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    if course == '실전반':
        issues += [f'{folder / name}: 실전반 끝 단계가 쓰는 파일이 없습니다.' for name in practical_files(folder.name) if not (folder / name).is_file()]
    if issues:
        raise ValueError(issues)
    pack(folder)
    item = entry(COURSES[course]['prefix'] + '-02-' + folder.name.removesuffix('-lab'), course, '온라인 02회차', L['title'], COURSES[course]['version'], folder,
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
    if target.parent != dest.resolve() or target.name != source.name or target.name not in ('ontology-lab', 'graph-lab'):
        raise ValueError(f'{target}: 2회차 랩 두 자리 밖에는 반영하지 않습니다.')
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
    build = LABS[args.lab]
    name = args.lab + '-lab'
    if args.dest:
        parent = args.dest.resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            parser.error('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        folder = parent / name
        if folder.exists():
            parser.error(f'{folder}: 검사 폴더가 이미 있습니다. 다른 --dest를 씁니다.')
        L, steps = build(folder, args.course)
        validate(folder, L, steps, args.course)
    else:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
            source = Path(temp).resolve() / name
            L, steps = build(source, args.course)
            validate(source, L, steps, args.course)
            dest = COURSES[args.course]['dest']
            folder = dest / name
            replace_generated(source, folder, dest)
            register([validate(folder, L, steps, args.course)])
    print(folder)


if __name__ == '__main__':
    main()
