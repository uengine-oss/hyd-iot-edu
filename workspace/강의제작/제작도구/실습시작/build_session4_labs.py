"""4회차 VS Code 랩 하나(ingest-extract · ingest-load · ingest-update)를 한 과정으로 만든다. 다른 회차 · 강사 참조는 만들지 않는다.

python build_session4_labs.py extract --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session4_labs.py load --apply [--course 실전반]

- 랩의 내용은 session4_labs, 자료는 data_session4, 미리 주는 코드는 session4_shared/, 강사 판 기능은 reference/session4_answers 한 곳에 있다.
- 두 반은 공통 과정이 같고 반마다 실습 ZIP을 받는다(코딩랩 「실전반 덧붙임」, 사용자 「반으로 나누셈」 2026-12-16). session4_labs.build는 실전반 판을 쓰고, 통합반 판은
  그 폴더에서 실전반 몫(session4_labs.share — extra/, 규칙 파일 끝 줄, 가이드 폴더 표의 extra 줄, VS Code 2 · 3의 `python run.py add`)을 뺀다(project_layout.to_integrated).
  실전반을 만들 때 그 실습 ZIP에서 실전반 몫을 뺀 것이 통합반 실습 ZIP과 바이트까지 같은지 보고 다르면 멈춘다(project_layout.same_zip — 2 · 3회차와 한 함수).
  실전반이 랩 끝에 더 하는 단계(추가 단계)의 자료는 실전반 ZIP 안 랩 맨 위 extra/에 든다(session4_labs.extra_files — extra/ 안의 자리는 data/ 안의 같은 자리이고,
  추가 단계에서 학생이 Codex에게 data/의 그 자리에 넣게 한다). 받은 원자료(data/)와 학생이 채우는 곳(app/)에는 섞지 않는다 — 2회차 실전반 설계 랩이 8호기 자료를
  처음부터 data/에 품었다가 공통 단계 코드가 8호기 표까지 LLM에 보냈다(코딩랩 물음 5). 실전반 판은 extra/가 생성기가 정한 그대로이고 extra/ 밖(랩 폴더 옆 가이드까지)에
  그 자료의 표식이 새어 있지 않은지(extra_errors), 통합반 판은 실전반 몫이 하나도 남지 않았는지(project_layout.integrated_errors) 묶기 전에 본다. 2 · 3회차와 같은 짜임이다(사용자 「옮김 (2회차처럼)」 2026-12-15 — build_session2_projects 머리).
  그 단계의 가이드(<랩>_실전반덧붙임_guide.html — session4_labs.extra_guide)는 실전반에만 따로 내고, 실전반 산출물의 덧붙임/ 자리(verify_packages가 보는 랩/ 밖)에 둔다.
  앞 판(v2)의 실전반 덧붙임 ZIP(<랩>_실전반덧붙임.zip — 학생이 받아 실습 ZIP을 풀었던 자리에 겹쳐 풀던 것)은 없앴다 — --apply가 그 자리에 남은 옛 ZIP을 지운다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고(랩 폴더 · 가이드 · ZIP, 실전반이면 덧붙임/에 실전반 가이드까지) 목록(package-index.json)은 건드리지 않는다
  — 녹화 전 시험(코딩랩 길 5)은 이 ZIP을 그대로 푼 폴더로 한다. --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다
  (옛 4회차 랩 두 폴더 knowledge-extract-lab · knowledge-graph-lab은 새 판이 들어가는 커밋에서 지운다). 실전반 --apply는 통합반을 먼저 --apply한 뒤 한다.
- 학생용 완성본(코딩랩 K-4)은 session4_completed.py가 만든다.

판: v5(실전반 v4) — 2026-12-24 실습 ZIP에서 가이드를 뺌: 학생 가이드는 웹 하나다(제작도구/가이드의 4-4 ~ 4-7, 지침 「가이드」). 랩 폴더 옆과 덧붙임/에 짓는 `_guide.html`은
녹화 단계표가 부탁 글을 찾는 옛 꼴이라 학생에게 내지 않는다. 다른 파일은 앞 판과 바이트까지 같다.
v4 — 2026-12-16 반마다 나눔: 통합반 판은 v3에서 실전반 몫을 뺀 판(실전반 판은 v3 그대로 — workspace 269e041d).
v3 — 2026-12-15 추가 단계 자료를 덧붙임 ZIP에서 실습 ZIP 안 랩 맨 위 extra/로(위 둘째 줄), 규칙 파일 끝에 extra 줄(session4_labs.EXTRA_RULE4),
추가 단계 부탁 글 셋(HX_ADD · HX_PLACE(새로) · RETIRE)에 「extra 폴더에 와 있어」와 지금 쓰는 자리에 넣는 말.
v2 — 2026-12-10 실전반 실습 ZIP = 통합반 실습 ZIP, 덧붙임 ZIP 따로(사용자 「실전반 실습 ZIP = 통합반 실습 ZIP, 덧붙임 자료는 따로 된 덧붙임 ZIP」).
"""
from pathlib import Path
import argparse
import shutil
import tempfile

from lab_package import ROOT, pack, entry, register, student_files
from project_layout import EXTRA_FOLDER, errors, integrated_errors, same_zip, to_integrated
import session4_labs as L4

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/04회차/랩', prefix='integrated', version='v5-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/04회차/랩', prefix='practical', version='v4-practical')}
# 랩마다 학생이 여는 웹 가이드의 번호(가이드/<N-M>_*.py). load 랩은 4-5에서 받아 4-6까지 이어 쓰므로 받는 편의 번호를 적는다 — 추가 단계는 4-6 끝(4-6-plus)에 있어 4-5는 두 반이 같은 쪽이다
WEB = {'extract': {'통합반': '4-4', '실전반': '4-4-plus'}, 'load': {'통합반': '4-5', '실전반': '4-5'}, 'update': {'통합반': '4-7', '실전반': '4-7-plus'}}
ADDON = '_실전반덧붙임'      # 실전반에만 내는 가이드의 이름 꼬리 — <랩>_실전반덧붙임_guide.html
ADDON_DIR = '덧붙임'          # 실전반 산출물에서 그 가이드를 두는 자리 — 랩/ 옆(<과정>/실습/04회차/덧붙임/)
WORK = ROOT / '작업/검사/session4-labs'      # --apply가 사본을 짓는 자리(끝나면 지운다)
# extra/에만 둘 자료의 표식 — extra/ 밖 학생 파일(랩 폴더 옆 가이드까지)에 한 번이라도 나오면 새어 든 것이다(extra_errors).
# 열교환기 매뉴얼의 SOP 번호 · 대장의 제목(설비 모델 이름 HPP-45B는 2회차 그래프 data/graph/에 원래 있어 표식이 되지 못한다), 8호기 설비 코드(load),
# 정기 점검표가 폐기로 바뀐 대장 줄(update — 「폐기」 한 낱말은 공통 단계의 글 · 미리 준 코드에도 나올 수 있어 줄째로 본다).
EXTRA_MARKS = {'extract': ('SOP-HX-11', 'HPP-45B 수냉 열교환기 정비 매뉴얼'),
               'load': ('SOP-HX-11', 'HPP-45B 수냉 열교환기 정비 매뉴얼', 'HYD-08'),
               'update': ('PM-02,유압 파워팩 정기 점검표와 시행 기준,1,2025-09-01,폐기',)}


def extra_errors(folder, lab):
    """실전반 판 랩 폴더의 extra/가 생성기가 정한 그대로인가, 그 자료가 extra/ 밖(받은 원자료 · 앱 · 규칙 · 랩 폴더 옆 가이드)에 새어 있지 않은가 → 걸린 것 목록.
    2 · 3회차 extra_errors(build_session2_projects · build_session3_projects)와 같은 검사를 4회차 랩의 자료와 표식으로 한다."""
    want = {path: text.encode('utf-8') for path, text in L4.extra_files(lab).items()}
    root = EXTRA_FOLDER + '/'
    if not want or any(not path.startswith(root) for path in want):
        return [f'{lab}: extra_files의 경로가 비었거나 {root} 밖입니다: {sorted(want)}']
    files = {p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}
    got = {path: data for path, data in files.items() if path.startswith(root)}
    out = [f'{folder.name}/{path}: extra/에 {"없음" if path not in got else "생성기가 정한 것과 다름"}' for path in sorted(want) if got.get(path) != want[path]]
    out += [f'{folder.name}/{path}: 생성기가 정하지 않은 파일이 extra/에 있음' for path in sorted(set(got) - set(want))]
    marks = EXTRA_MARKS[lab]
    if not all(any(mark.encode('utf-8') in data for data in want.values()) for mark in marks):
        out.append(f'{folder.name}: 표식 {marks}이 extra/ 자료에 없습니다 — 자료가 바뀌었으면 EXTRA_MARKS를 다시 고릅니다(표식이 없으면 새어 듦을 재지 못한다).')
    guide = folder.with_name(folder.name + '_guide.html')
    outside = {**{path: data for path, data in files.items() if not path.startswith(root)}, **({guide.name: guide.read_bytes()} if guide.is_file() else {})}
    for mark in marks:
        out += [f'{path}: extra/에만 둘 「{mark}」가 extra/ 밖에 있음' for path, data in sorted(outside.items()) if mark.encode('utf-8') in data]
    return out


# 새 설비를 더하는 add는 VS Code 2 실전반 추가 단계에서만 친다 — 그 밖의 판(통합반 판 셋 · 실전반 VS Code 1 · 3)의 학생 파일과 옆 가이드에 add를 가리키는 글이 남으면
# 학생 AI가 없는 명령을 가리킨다(랩 검토 2026-12-17 — 규칙 줄 · run.py 설명 · graph_shape.txt 머리가 「db · load · add」로 남았다. project_layout.integrated_errors는
# Share 조각만 찾아 글 속 낱말을 잡지 못한다).
ADD_MARKS = ('run.py add', '`add`', 'load · add', 'def add(', "'add'")


def add_errors(folder):
    """그 판 랩 폴더(옆 가이드까지)에 add를 가리키는 글이 있나 → 걸린 것 목록."""
    files = {p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}
    guide = folder.with_name(folder.name + '_guide.html')
    if guide.is_file():
        files[guide.name] = guide.read_bytes()
    return [f'{path}: add를 가리키는 「{mark}」가 있음(add는 VS Code 2 실전반 추가 단계에만 있다)' for path, data in sorted(files.items()) for mark in ADD_MARKS if mark.encode('utf-8') in data]


def write_extra_guide(lab, where):
    """실전반에만 내는 가이드를 where에 쓰고 → 그 경로. 그 자리에 앞 판의 덧붙임 ZIP이 남아 있으면 지운다(자료는 이제 실습 ZIP의 extra/에 있다)."""
    name = L4.LABS[lab][0]
    page, more = L4.extra_guide(lab)
    where.mkdir(parents=True, exist_ok=True)
    guide = where / (name + ADDON + '_guide.html')
    guide.write_bytes(page.encode('utf-8'))
    old = where / (name + ADDON + '.zip')
    if old.exists():
        old.unlink()
        print(f'{old} — 앞 판의 덧붙임 ZIP을 지움(자료는 실습 ZIP의 extra/에 있다)')
    print(f'{guide} — 실전반에만 내는 가이드 · 단계 {", ".join(s["name"] for s in more)}')
    return guide


def make(lab, folder, course):
    """그 과정 판 랩 폴더를 짓는다 — 실전반 판을 쓰고, 통합반이면 실전반 몫을 뺀다. → (랩 정의, 단계)."""
    L, steps = L4.build(lab, folder)
    if course == '통합반':
        to_integrated(folder, L4.share(lab))
    return L, steps


def validate(folder, L, steps, course):
    """구조 검사(project_layout.errors)와 반 검사(실전반 extra_errors · 통합반 integrated_errors)를 본 뒤 ZIP을 묶고, 목록 항목을 만들어 verify_packages로 확인한다."""
    lab = next(key for key, (name, _) in L4.LABS.items() if name == folder.name)
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    issues += extra_errors(folder, lab) if course == '실전반' else integrated_errors(folder, L4.share(lab), EXTRA_MARKS[lab])
    if not (lab == 'load' and course == '실전반'):
        issues += add_errors(folder)
    if issues:
        raise ValueError(issues)
    pack(folder, guide=False)
    item = entry(COURSES[course]['prefix'] + '-04-' + folder.name.removesuffix('-lab'), course, '온라인 04회차', L['title'], COURSES[course]['version'], folder,
                 guide_web=WEB[lab][course])
    from verify_packages import check_zip, verify_lab
    problem = check_zip(folder.with_suffix('.zip'), folder, guide=False)[0]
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
    practical = args.course == '실전반'
    if args.dest:
        parent = args.dest.resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            parser.error('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        folder = parent / name
        if folder.exists():
            parser.error(f'{folder}: 검사 폴더가 이미 있습니다. 다른 --dest를 씁니다.')
        L, steps = make(args.lab, folder, args.course)
        validate(folder, L, steps, args.course)
        if practical:      # 견줄 통합반 판을 같은 생성기로 따로 지어 실습 ZIP을 견준다
            with tempfile.TemporaryDirectory(dir=parent, prefix='integrated-') as temp:
                twin = Path(temp) / name
                L2, steps2 = make(args.lab, twin, '통합반')
                validate(twin, L2, steps2, '통합반')
                same_zip(folder.with_suffix('.zip'), twin.with_suffix('.zip'), name, L4.share(args.lab))
            write_extra_guide(args.lab, parent / ADDON_DIR)
    else:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
            source = Path(temp).resolve() / name
            L, steps = make(args.lab, source, args.course)
            validate(source, L, steps, args.course)
            dest = COURSES[args.course]['dest']
            if practical:      # 실전반 실습 ZIP에서 실전반 몫을 뺀 것은 이미 바꿔 끼운 통합반 실습 ZIP과 같아야 한다 — 통합반을 먼저 --apply한다
                same_zip(source.with_suffix('.zip'), COURSES['통합반']['dest'] / (name + '.zip'), name, L4.share(args.lab))
            folder = dest / name
            replace_generated(source, folder, dest)
            register([validate(folder, L, steps, args.course)])
            if practical:
                write_extra_guide(args.lab, dest.parent / ADDON_DIR)
    print(folder)


if __name__ == '__main__':
    main()
