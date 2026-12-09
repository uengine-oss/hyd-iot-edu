"""2회차 VS Code 랩 하나(설계 랩 ontology-lab 또는 그래프 랩 graph-lab)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session2_projects.py ontology --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session2_projects.py graph --apply [--course 실전반]

- 랩의 내용은 session2_design_lab(06-1 · 06-2) · session2_graph_lab(07)이 갖고, 07이 받는 06-2 강사 완성본은 reference/session2_feature_answers 한 곳에 있다.
- 실전반은 통합반과 같은 실습 ZIP 한 벌에, 그 랩 끝에 얹는 단계의 자료를 따로 묶은 「실전반 덧붙임 ZIP」을 더 받는다(코딩랩 K-10).
  실습 ZIP은 두 반이 바이트까지 같아야 한다 — 실전반을 만들 때 통합반 실습 ZIP과 견줘 다르면 멈춘다(same_zip). 덧붙임 ZIP(<랩>_실전반덧붙임.zip)은
  실전반 산출물의 덧붙임/ 자리에 두고(verify_packages가 보는 랩/ 밖 — 랩 폴더가 아니라 랩 폴더에 합칠 조각이다), 안의 경로는 랩 폴더 이름부터 시작해
  실습 ZIP을 풀었던 자리에 풀면 랩 폴더에 합쳐진다. 설계 랩 덧붙임은 새 설비 자료(new_unit/)와 09 · 10절 가이드, 그래프 랩 덧붙임은 새 설비 자료와
  06-2 덧붙임에서 넓힌 판(스키마 표 둘 · 질문 목록 · 답안지)과 09절 가이드다. 덧붙임 자료를 실습 ZIP에 미리 두면 공통 단계에서 Codex가 그것까지 읽어
  공통 단계가 두 반에서 달라졌다(설계 랩의 data/new_unit/ · 그래프 랩의 다섯째 질문 — 코딩랩 K-10).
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

from lab_package import ROOT, pack, entry, register, student_files, write_zip
from project_layout import errors
import session2_design_lab as DL
import session2_graph_lab as GL

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/02회차/랩', prefix='integrated', version='v103-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/02회차/랩', prefix='practical', version='v103-practical')}
LABS = {'ontology': DL, 'graph': GL}
ADDON = '_실전반덧붙임'      # 실전반 덧붙임 ZIP · 가이드 이름 꼬리 — <랩>_실전반덧붙임.zip, 그 안과 옆의 <랩>_실전반덧붙임_guide.html
ADDON_DIR = '덧붙임'          # 실전반 산출물에서 덧붙임 ZIP을 두는 자리 — 랩/ 옆(<과정>/실습/02회차/덧붙임/)
WORK = ROOT / '작업/검사/session2-projects'      # --apply가 사본을 짓는 자리(끝나면 지운다)


def same_zip(practical, integrated):
    """실전반 실습 ZIP이 통합반 실습 ZIP과 바이트까지 같은지(코딩랩 K-10) — 다르면 다른 항목을 대며 멈춘다."""
    if not Path(integrated).is_file():
        raise ValueError(f'{integrated}: 견줄 통합반 실습 ZIP이 없습니다 — 통합반을 먼저 만듭니다.')
    if Path(practical).read_bytes() == Path(integrated).read_bytes():
        return
    import zipfile
    with zipfile.ZipFile(practical) as a, zipfile.ZipFile(integrated) as b:
        mine, theirs = {n: a.read(n) for n in a.namelist()}, {n: b.read(n) for n in b.namelist()}
    differ = sorted(n for n in mine.keys() | theirs.keys() if mine.get(n) != theirs.get(n))
    raise ValueError(f'{practical}: 실전반 실습 ZIP이 통합반 실습 ZIP({integrated})과 다릅니다 — 다른 항목 {differ or "(항목은 같고 묶음 바이트만 다름)"}. '
                     '실전반 몫은 실습 ZIP이 아니라 덧붙임 ZIP에 둡니다(코딩랩 K-10).')


def write_addon(lab, where):
    """실전반 덧붙임 ZIP과 그 가이드를 where에 쓴다 → ZIP 경로. 다 쓴 뒤 ZIP을 다시 읽어 생성기가 낸 것과 같은지 본다."""
    import zipfile
    module, name = LABS[lab], lab + '-lab'
    files, page, extra = module.addon()
    guide = name + ADDON + '_guide.html'
    if any(not path.startswith(name + '/') for path in files):
        raise ValueError(f'{lab}: 덧붙임 ZIP 안 경로는 랩 폴더 이름({name}/)부터 시작해야 합니다 — 실습 ZIP을 풀었던 자리에 풀면 합쳐지게.')
    where.mkdir(parents=True, exist_ok=True)
    (where / guide).write_bytes(page.encode('utf-8'))
    archive = write_zip(where / (name + ADDON + '.zip'), [*files.items(), (guide, page.encode('utf-8'))])
    with zipfile.ZipFile(archive) as z:
        got = {n: z.read(n) for n in z.namelist()}
    if got != {**files, guide: page.encode('utf-8')}:
        raise ValueError(f'{archive}: 덧붙임 ZIP을 다시 읽은 것이 생성기가 낸 것과 다릅니다.')
    print(f'{archive} — 덧붙임 {len(files)}개 파일 · 가이드 절 {", ".join(s["name"] for s in extra)}')
    return archive


def validate(folder, L, steps, course):
    """구조 검사(project_layout.errors)를 본 뒤 ZIP을 묶고, 목록 항목을 만들어 verify_packages로 확인한다."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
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
    module = LABS[args.lab]
    name = args.lab + '-lab'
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
            write_addon(args.lab, parent / ADDON_DIR)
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
                write_addon(args.lab, dest.parent / ADDON_DIR)
    print(folder)


if __name__ == '__main__':
    main()
