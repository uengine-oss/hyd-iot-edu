"""2회차 VS Code 랩 하나(설계 랩 ontology-lab 또는 그래프 랩 graph-lab)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session2_projects.py ontology --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session2_projects.py graph --apply [--course 실전반]

- 랩의 내용은 session2_design_lab(06-1 · 06-2) · session2_graph_lab(07)이 갖고, 07이 받는 06-2 강사 완성본은 reference/session2_feature_answers 한 곳에 있다.
- 두 반은 공통 과정이 같고 반마다 실습 ZIP을 받는다(코딩랩 「실전반 덧붙임」 — 사용자 「공통만 공통인 것만 공통으로 하지」 · 「반으로 나누셈」, 2026-12-16).
  랩 모듈의 build는 실전반 판을 쓰고, 통합반 판은 그 폴더에서 실전반 몫(그 랩의 share — 랩 맨 위 extra/, 규칙 파일의 extra 줄, 가이드 폴더 표의 extra 줄,
  그래프 랩은 추가 단계에서만 치는 `python run.py add`)을 뺀다(project_layout.to_integrated). 실전반을 만들 때 그 실습 ZIP에서 실전반 몫을 뺀 것이
  통합반 실습 ZIP과 바이트까지 같은지 보고, 다르면 다른 항목을 대며 멈춘다(project_layout.same_zip).
  실전반이 랩 끝에 더 하는 단계의 자료는 실전반 ZIP 안 랩 맨 위 extra/에 든다(그 랩의 extra_files — 설계 랩은 새 설비 자료 extra/new_unit/, 그래프 랩은
  그것과 06-2 이어서 넓힌 판 extra/model/ · questions.md · expected.csv). 받은 원자료(data/)와 학생이 채우는 곳(app/)에는 섞지 않는다 — 8호기 자료를 data/new_unit/에,
  다섯 번째 질문을 app/features/에 처음부터 둔 판은 공통 단계가 그것까지 읽어 두 반에서 달라졌다(코딩랩 물음 5). 실전반 판은 extra/가 생성기가 정한 그대로이고
  extra/ 밖에 새 설비 코드 · 새 질문이 하나도 없는지(extra_errors), 통합반 판은 실전반 몫이 하나도 남지 않았는지(project_layout.integrated_errors) 묶기 전에 본다.
  그 단계의 가이드(<랩>_실전반덧붙임_guide.html — 그 랩의 extra_guide)는 실전반에만 따로 내고, 실전반 산출물의 덧붙임/ 자리(verify_packages가 보는 랩/ 밖)에 둔다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고 목록(package-index.json)은 건드리지 않는다(실전반이면 견줄 통합반 판도 같은 생성기로 따로 지어 견준다).
  --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다 — 통합반을 먼저 하고, 실전반은 이미 바꿔 끼운 통합반 실습 ZIP과 견준다.
- 학생용 완성본(코딩랩 「완성본」)은 06-2 · 07 녹화 뒤 그 촬영 폴더에서 session2_completed.py가 만든다.

판(VERSIONS): v105 — v104(v103 기능 만드는 랩 — 흐름 사용자 OK 2026-12-08 「ㅇㅋ 이대로」 · 「ㅇㅇ 이게 완벽 ㅇㅇ」 — 에 extra/를 더한 판, 2026-12-15 시험 ③ · ④ 판)에서
LLM에 보내는 것을 부르는 화면 글만 「부탁」에서 「글 · 요청」으로 바꾼 판(2026-12-16 — 터미널 · 결과 화면 · 멈춤 글, 동작 · 부탁 글은 그대로). 실전반은 이 판 그대로다.
v106(통합반만) — v105에서 실전반 몫을 뺀 판(2026-12-16 반마다 나눔 — workspace 269e041d). 공통 과정의 파일은 v105와 바이트까지 같다.
v107 — 2026-12-17 사용자가 확정한 판(두 반 모두). 부탁 글을 대본과 함께 다듬고, 초안을 받는 기능이 질문 목록도 돌릴 때마다 새로 읽게 부탁(04-2)하고, 식별자를 바꿔 보는 부탁(04-1 · 04-2)에
설치위치 열과 되돌릴 줄을 밝혔다(v105 녹화에서 Codex가 MONITORED_BY 한 줄을 빠뜨리고 한 줄만 되돌려, 보강 부탁이 둘 붙었다). 빈 틀의 안내는 600자 한 줄이 편집기 밖으로 나가 여러 줄로 나눴다. 두 랩 가이드의 Codex를 처음 쓰는 단계에는 사용 한도에 닿았을 때 할 일을 적었다.
v108 — 2026-12-24 ZIP에서 가이드를 뺐다. 가이드는 웹 하나다(랩 폴더는 v107과 같다).
v109 — 2026-12-28 현장 2회 수업의 리허설에서 학생이 스스로 빠져나오지 못한 자리를 고친 판(두 반 모두). ① 쓸 수 없는 초안(표에 읽을 수 없는 줄 · 깨진 JSON · 답할 길이 없는 질문 · 잘린 답)을
받은 뒤 같은 명령을 다시 치면 새로 받는다 — 앞 판은 그 틀린 답을 「받아 둔 답」으로 끝없이 되풀이했다(draft.py forget_bad_answer, 같은 글은 두 번까지). 읽을 수 없는 표는 output/schema/에 두지
않아 다음 부탁의 「직전 초안」과 그래프 랩의 load에 새지 않고, 자료형을 「글」로 적은 답은 글자로 읽는다. ② 첫 화면이 다섯 줄까지인 표는 다 보인다 — 네 줄짜리 설비 대장에서 4호기 한 줄만 빠져 설비가
세 대인 줄 알았다. ③ 답안지와 매핑 표의 첫 줄 끝에 「이 # 줄들은 지우지 않고 …」 — 약한 모델로 쓴 Codex가 안내를 통째로 지웠다(줄 수는 그대로. 잰 것과 규칙 파일에는 두지 않는 까닭은 data_session2_design.EXPECTED_HEAD).
④ .csv를 열 때 뜨는 확장 설치 알림을 끈다(project_layout.EDITOR). ⑤ 반 전체가 한꺼번에 초안을 불러 몇 사람이 거절당하면(429 · 5xx) 저절로 쉬었다 다시 보낸다 — 앞 판은 멈춰서 학생이 1분 뒤 다시 쳐야 했다
(lab_llm.py WAITS). ⑥ 질문 쿼리 끝의 ;를 빠뜨리거나 쿼리 앞에 딴 글이 섞여도 「// 질문 N」 줄마다 나눠 보내고, 번호 줄이 없으면 무엇을 부탁할지 알린다(graphlab.py statements).
녹화는 그대로 쓴다 — 영상이 짚는 「draft.py의 218번째 줄」은 이 판에서도 그 줄이고(강사 참조 시험이 본다), 멀쩡한 초안의 화면은 앞 판과 글자까지 같다. 영상과 달라진 화면은 첫 화면의 설비 대장(세 줄 → 네 줄)과 두 표의 첫 줄이다.
설계 랩은 원자료와 질문을 주면 수업 모델이 스키마 초안을 내는 기능(draft_schema.py · criteria.md)을 학생이 짓고 `python run.py draft`로 돌린다. 그래프 랩은 06-2 강사
완성본과 그 스키마를 받아 매핑 표를 짓고, 틀이 그 표로 유일 제약 · MERGE 쿼리를 지어 넣으며(`load`), 질문 쿼리를 물을 값마다 보낸다(`ask`).
옛 판(v102까지)의 손 설계 · 손 적재 흐름과 그 실행기는 git 이력에 있다.
"""
from pathlib import Path
import argparse
import shutil
import tempfile

from lab_package import ROOT, pack, entry, register, student_files
from project_layout import errors, integrated_errors, same_zip, to_integrated
import data_session2_design as DD
import session2_design_lab as DL
import session2_graph_lab as GL

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/02회차/랩', prefix='integrated', version='v109-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/02회차/랩', prefix='practical', version='v109-practical')}
LABS = {'ontology': DL, 'graph': GL}
WEB = {'ontology': {'통합반': '2-4', '실전반': '2-4'}, 'graph': {'통합반': '2-8', '실전반': '2-8-plus'}}      # 랩마다 학생이 여는 웹 가이드의 번호(가이드/웹에낼것.txt) — ZIP에는 가이드를 넣지 않는다. 옆에 짓는 옛 꼴 가이드는 녹화 도구와 시험이 읽는다
ADDON = '_실전반덧붙임'      # 실전반에만 내는 가이드의 이름 꼬리 — <랩>_실전반덧붙임_guide.html
ADDON_DIR = '덧붙임'          # 실전반 산출물에서 그 가이드를 두는 자리 — 랩/ 옆(<과정>/실습/02회차/덧붙임/)
WORK = ROOT / '작업/검사/session2-projects'      # --apply가 사본을 짓는 자리(끝나면 지운다)
MARKS = (DD.NEW_UNIT['설비코드'], DD.NEW_QUESTION)      # extra/에만 둘 자료의 표식 — 새 설비 코드와 새 질문 글


def write_extra_guide(lab, where):
    """실전반에만 내는 가이드를 where에 쓰고 → 그 경로. 그 자리에 앞 판의 덧붙임 ZIP이 남아 있으면 지운다(자료는 이제 실습 ZIP의 extra/에 있다)."""
    name = lab + '-lab'
    page, more = LABS[lab].extra_guide()
    where.mkdir(parents=True, exist_ok=True)
    guide = where / (name + ADDON + '_guide.html')
    guide.write_bytes(page.encode('utf-8'))
    old = where / (name + ADDON + '.zip')
    if old.exists():
        old.unlink()
        print(f'{old} — 앞 판의 덧붙임 ZIP을 지움(자료는 실습 ZIP의 extra/에 있다)')
    print(f'{guide} — 실전반에만 내는 가이드 · 절 {", ".join(s["name"] for s in more)}')
    return guide


def extra_errors(folder, module):
    """실전반 판 랩 폴더의 extra/가 생성기가 정한 그대로인가, 그 자료가 extra/ 밖(받은 원자료 · 앱 · 규칙 · 가이드)에 새어 있지 않은가 → 걸린 것 목록.
    새어 있음은 새 설비 코드와 새 질문 글이 extra/ 밖 학생 파일(ZIP에 드는 랩 폴더 옆 가이드까지)에 한 번이라도 나오는지로 잰다."""
    want = {path: text.encode('utf-8') for path, text in module.extra_files().items()}
    root = DD.EXTRA_FOLDER + '/'
    if any(not path.startswith(root) for path in want):
        return [f'extra_files의 경로가 {root} 밖입니다: {sorted(p for p in want if not p.startswith(root))}']
    files = {p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}
    got = {path: data for path, data in files.items() if path.startswith(root)}
    out = [f'{folder.name}/{path}: extra/에 {"없음" if path not in got else "생성기가 정한 것과 다름"}' for path in sorted(want) if got.get(path) != want[path]]
    out += [f'{folder.name}/{path}: 생성기가 정하지 않은 파일이 extra/에 있음' for path in sorted(set(got) - set(want))]
    guide = folder.with_name(folder.name + '_guide.html')
    outside = {**{path: data for path, data in files.items() if not path.startswith(root)}, **({guide.name: guide.read_bytes()} if guide.is_file() else {})}
    for mark in MARKS:
        out += [f'{path}: extra/에만 둘 「{mark}」가 extra/ 밖에 있음' for path, data in sorted(outside.items()) if mark.encode('utf-8') in data]
    return out


def make(module, folder, course):
    """그 과정 판 랩 폴더를 짓는다 — 실전반 판을 쓰고, 통합반이면 실전반 몫을 뺀다. → (랩 정의, 단계)."""
    L, steps = module.build(folder)
    if course == '통합반':
        to_integrated(folder, module.share())
    return L, steps


def validate(folder, L, steps, course, module):
    """구조 검사(project_layout.errors)와 반 검사(실전반 extra_errors · 통합반 integrated_errors)를 본 뒤 ZIP을 묶고, 목록 항목을 만들어 verify_packages로 확인한다."""
    issues = errors({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    issues += extra_errors(folder, module) if course == '실전반' else integrated_errors(folder, module.share(), MARKS)
    if issues:
        raise ValueError(issues)
    pack(folder, guide=False)
    item = entry(COURSES[course]['prefix'] + '-02-' + folder.name.removesuffix('-lab'), course, '온라인 02회차', L['title'], COURSES[course]['version'], folder,
                 guide_web=WEB[folder.name.removesuffix('-lab')][course])
    from verify_packages import check_zip, verify_lab
    problem = check_zip(folder.with_suffix('.zip'), folder, guide=False)[0]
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
        L, steps = make(module, folder, args.course)
        validate(folder, L, steps, args.course, module)
        if practical:      # 견줄 통합반 판을 같은 생성기로 따로 지어 실습 ZIP을 견준다
            with tempfile.TemporaryDirectory(dir=parent, prefix='integrated-') as temp:
                twin = Path(temp) / name
                L2, steps2 = make(module, twin, '통합반')
                validate(twin, L2, steps2, '통합반', module)
                same_zip(folder.with_suffix('.zip'), twin.with_suffix('.zip'), name, module.share())
            write_extra_guide(args.lab, parent / ADDON_DIR)
    else:
        WORK.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK, prefix='publish-') as temp:
            source = Path(temp).resolve() / name
            L, steps = make(module, source, args.course)
            validate(source, L, steps, args.course, module)
            dest = COURSES[args.course]['dest']
            if practical:      # 실전반 실습 ZIP에서 실전반 몫을 뺀 것은 이미 바꿔 끼운 통합반 실습 ZIP과 같아야 한다 — 통합반을 먼저 --apply한다
                same_zip(source.with_suffix('.zip'), COURSES['통합반']['dest'] / (name + '.zip'), name, module.share())
            folder = dest / name
            replace_generated(source, folder, dest)
            register([validate(folder, L, steps, args.course, module)])
            if practical:
                write_extra_guide(args.lab, dest.parent / ADDON_DIR)
    print(folder)


if __name__ == '__main__':
    main()
