"""2회차 VS Code 랩 하나(설계 랩 ontology-lab 또는 그래프 랩 graph-lab)를 한 과정으로 만든다. 다른 과정 · 회차 · 강사 참조는 만들지 않는다.

python build_session2_projects.py ontology --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반]
python build_session2_projects.py graph --apply [--course 실전반]

- 랩의 내용은 session2_design_lab(06-1 · 06-2) · session2_graph_lab(07)이 갖고, 강사가 06-2 끝에 고른 표는 session2_schema 한 곳에 있다.
- 실전반은 같은 생성 길 끝에 한 단계를 얹은 판이다(코딩랩 K-10) — 설계 랩은 새 설비 한 대를 내 표 그대로 넣고 새 질문 하나로 넓히기,
  그래프 랩은 같은 새 설비를 돌아가는 랩 DB에 더하고 기존 질문 · 새 질문 묻기. 두 단계는 같은 새 설비 자료 한 벌(data_session2_design.write_new_unit)을 쓴다.
- --dest는 검사용 사본을 저장소 작업/ 아래에 만들고 목록(package-index.json)은 건드리지 않는다. --apply는 사본을 검사한 뒤 산출물의 그 랩 하나만 바꿔 끼우고 목록에 등록한다.
- 학생용 완성본(코딩랩 K-4)은 06-2 녹화 뒤 강사의 마지막 표(session2_schema)로 만든다 — 아직 없다.

판(VERSIONS): v91 — 감독 멈춤 ① 판정(2026-12-08)을 고친 판. 공통 규칙 셋째 줄(부탁받은 것만, 다음 단계로 넘어가지 않기), 넓히기는 기대 답 → 넓히기 → 질문 줄의 따로 된 부탁,
넣기 화면은 그림 하나, 질문 답은 기대 답과 같은 차례로 나란히, 07 모델은 session2_schema. 옛 판(v83 · v84 · v90)의 기록은 git 이력에 있다.
v92 — 멈춤 ② 시험에서 고친 판: 공통 규칙 다섯째 줄(PowerShell 파이프가 한글을 ?로 바꾼다 — 감독 결정), 기대 답 부탁에 한 줄의 단위 · 원자료 글자 그대로 · | 나눔을 분명히,
표의 머리 줄 한글이 ?로 바뀌었을 때 그렇다고 알림.
v101 — 두 랩의 실행기만(가이드 · 빈 표는 v99 · v100과 같은 바이트, 2026-12-08 감독 지시): 표(머리 줄 · 설명 줄 · 값 칸)나 쿼리 파일 어디든 한글은 없고 ?가 이어진
자리가 있으면 「한글이 ?로 바뀌어 저장됐어요」를 그 파일:줄과 함께 내고 멈춘다(design.broken_korean — v92의 머리 줄 검사를 합침). 06-2 · 06-2덧 녹화에서 Codex가 기대 답 본문을
파이프로 붙여 깨뜨렸는데, 머리 줄만 보던 실행기는 그 표로도 돌아 짝 없는 기대 답만 나란히 보였다.
v102 — 공통 규칙 다섯째 줄만(project_layout.AI_RULES, 2026-12-08 감독 지시 — 모든 랩 공통): 「파일을 만들거나 고칠 때는 파일 편집 도구로 쓰고, 파이프로 넘겨 쓰지
않는다」. 옛 문장(파이썬 코드는 파일로 써서 실행하거나 python -c로)은 3회차 시험에서 같은 부탁 넷 가운데 셋이 어겼다. 실행기 · 가이드 · 빈 표는 v101과 같다.
v100 — 그래프 랩 가이드 글만(07 녹화 2026-12-08, 랩 폴더는 v98과 같은 바이트 · 설계 랩은 v99 그대로): 06 그림 쿼리가 관계에도 변수를 붙여 돌려받는다
(`RETURN a, r1, c, r2, s`) — 이 판 Neo4j Browser는 결과 노드 사이 관계를 저절로 잇지 않아(설정 autoConnectResultNodes 기본 꺼짐) 노드만 돌려받으면 선 없는 점만 그렸다.
v99 — 설계 랩 가이드 글만(감독 멈춤 ③ 판정 2026-12-08, 랩 폴더는 v98과 같은 바이트 · 그래프 랩은 v98 그대로): 07 PICK에 이름 꼴의 까닭(질문 1 때 지은 것과
같은 꼴 — 다음 실습에서 그래프 DB에 그대로 들어간다), 02의 막연한 부탁은 연습용 규칙 때문에 Codex가 되묻고 규칙이 없는 곳이면 짐작한 정리가 온다는 것을 그대로.
v98 — 감독 멈춤 ② 판정(2026-12-08): 한계에 방향(한계구분 — 상한 · 하한, 글자, 필수 아님)을 함께 둔다. 06-2 속성 고르기 부탁과 넷째 질문(넓히기)에 강사가 원자료의
한계구분 칸을 보고 「상한인지 하한인지 같이 있어야 한계가 뜻이 있다」를 말하며 받고, 질문 2 · 4의 볼 것과 기대 답에 한계구분, 07 모델(session2_schema)과 질문 2 · 4 조회에 limitType.
v97 — 스키마 · 질문 · 기대 답 표의 맨 끝 자유 글 칸(까닭 · 근거)에 큰따옴표 없이 쉼표가 들어 칸이 늘면, 실행기가 그 칸의 글로 이어 읽고 「알아 둘 것」에
파일:줄로 밝힘(v96 가이드 부탁 그대로 시험에서 Codex가 relations.csv 까닭에 쉼표를 감싸지 않아 넣기가 멈춤 — 감독 「부탁을 고치지 말고 실행기가 뜻으로 알아듣게」).
v96 — 공통 규칙 넷째 줄은 감독이 준 문장(「… 정할 것을 정하지 않고 넘기면, 그 결과를 만들지 않고 …」)으로 — v93 · v94에서 장난감 시험이 「묻지 말고 다 만들어 줘」 ·
「권장안대로」로 비켜 갈 때마다 늘린 문장은 코딩랩 K-6 · 감독 지시(2026-12-08)대로 되돌림. 가이드에 감독이 되살리게 한 두 습관(넣지 못했다는 알림이 뜨면 짚은 줄을 열고 Codex에게
묻기 · 답이 다르면 원자료로 어느 쪽이 맞는지 보기)을 처음 쓰는 단계에 한 줄씩(설계 05, 그래프 05 · 07).
기대 답 부탁에 「data 폴더 바로 아래 표 넷에서」(실전반에서 Codex가 나중에 받은 설비 자료까지 섞음), 질문 표의 출발에 < · >가 없고 질문 글에 「먼저 · 이전 · 이하」 같은 말이
있으면 실행기가 그 뜻으로 읽고 그렇게 읽었다고 보임(바꾼 부탁 시험에서 Codex가 출발에 Asset.installed만 적음). 학생 역 리허설 v91에서 고친 것: 기대 답 한 줄의 값들이 꺼낸 답 한 줄의
값들을 모두 품으면(물은 설비 코드를 더 적은 줄) 서로만 맞을 때 한 줄에 나란히, 설계 02 힌트의 개수는 코드로 센 값 · 예 줄은 찾는 값으로, 설계 03 물을 값은 결과 화면의 표에서도,
그래프 04는 초안이 처음부터 맞으면 그대로 적게, 그래프 05 확인에 설비는 앞 단계에서 남긴 HYD-01을 찾아 써서 3개.
옛 3회차 생성기(build_session3_lab.py)가 쓰던 옛 2회차 함수(NOT_DECIDED · design_model · result_sources · run_source)는 3회차를 통째로 새로 짤 예정이라 지웠다 — 그 생성기는 지금 돌지 않는다.
"""
from pathlib import Path
import argparse
import shutil
import tempfile

from lab_package import ROOT, pack, entry, register, student_files
from project_layout import errors
import session2_design_lab as DL
import session2_graph_lab as GL

COURSES = {'통합반': dict(dest=ROOT / 'workspace/강의제작/산출물/통합반/실습/02회차/랩', prefix='integrated', version='v102-lab'),
           '실전반': dict(dest=ROOT / 'workspace/강의제작/산출물/실전반/실습/02회차/랩', prefix='practical', version='v102-practical')}
LABS = {'ontology': DL.build, 'graph': GL.build}
WORK = ROOT / '작업/검사/session2-projects'      # --apply가 사본을 짓는 자리(끝나면 지운다)


def practical_files(lab):
    """실전반 끝 단계(코딩랩 K-10)가 쓰는 파일 — 새 설비 자료 한 벌은 두 랩이 같이 쓰고, 그래프 랩은 더하는 쿼리 빈 틀이 더 있다."""
    unit = [f'data/{DL.DD.NEW_FOLDER}/{name}' for name in ('equipment.csv', 'components.csv', 'sensors.csv', 'field_notes.md')]
    return unit + (['app/features/add_unit.cypher'] if lab == 'graph-lab' else [])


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
