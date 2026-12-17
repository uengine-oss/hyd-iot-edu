"""3회차 VS Code 랩(조치 기준 action-criteria-lab · 판단 기능 judgement-lab)의 학생용 완성본(코딩랩 「완성본」) — 녹화를 마친 강사의 마지막 표 · 판단 기능을
받은 랩 폴더에 얹어, Codex 없이 가이드의 명령만으로 강사와 같은 결과를 보는 ZIP으로 묶는다.

python session3_completed.py <criteria|judge> --from <녹화 끝의 랩 사본> [--course 실전반] (--dest 작업/<작업 폴더>/<새 폴더> | --apply)

- 바탕은 산출물의 그 과정 랩 폴더(학생이 받는 실습 ZIP의 판)이고, --from에서 가져오는 것은 학생 몫 app/features/뿐이다. 두 랩 모두 LLM을 부르지 않아(판정은 표와
  판단 기능이 한다) 받아 둔 답도 키도 없다 — 완성본에 .env가 들면 멈춘다.
- --from은 그 편 녹화의 마지막 take가 남긴 랩 사본(작업/촬영/vscode/<take>/랩사본 — app/features/와 그 take 끝 화면 output/result.html)이다. 실전반 덧붙임 편은
  통합반 편을 찍은 같은 폴더에 이어 찍어 그 폴더가 덧붙임 끝 상태이므로, 통합반 완성본은 공통 편 마지막 take의 사본에서 짓는다. 2026-12-17 녹화의 네 자리:
    criteria 통합반 p1217-ca-10 · 실전반 p1217-xa-02d,  judge 통합반 p1217-cj-11 · 실전반 p1217-xj-01f
  녹화 폴더(촬영도구/segs/lab-common.mjs의 ca · cj)의 받은 파일은 v37과 AGENTS.md의 실전반 extra 줄(v35)만 다르다(작업/2026-12-16_실습-화면윤문/3회차/완성본_만든것.md).
- 확인: 묶은 ZIP을 새 폴더에 풀어 .env 없이 학생 조건(UTF-8 모드 꺼짐)으로 가이드의 명령 차례(COMMANDS)를 돌려 끝 코드가 모두 0이고, 마지막 명령이 쓴 결과 화면이
  녹화 마지막 화면(--from의 output/result.html)과 바이트까지 같은지 본다 — 「방금 실행한 명령」 줄까지 같으므로 녹화 끝이 가이드 끝 명령이었는지도 함께 잰다.
  판단 기능 랩은 python run.py test의 답안지 줄마다 판단 기능의 답이 답안지와 같은지도 본다. 반이 맞는 사본인지도 본다 — 통합반 완성본에는 실전반 몫
  (project_layout.integrated_errors와 build_session3_projects.EXTRA_MARKS)이 없어야 하고, 실전반 조치 기준 완성본의 답안지에는 다음 요청의 상황이 들어 있어야 한다
  (판단 기능 랩은 끝 명령 --alarm이 가른다).
- --apply는 산출물 <과정>/실습/03회차/완성본/<랩>-completed.zip을 바꿔 끼운다(package-index에는 올리지 않는다 — 2회차 session2_completed와 같다).
"""
from pathlib import Path
import argparse
import re
import shutil
import tempfile
import zipfile

from build_session3_projects import COURSES, EXTRA_MARKS, LABS, ROOT
from build_session5_projects import run_lab
from lab_package import student_files, write_zip
from project_layout import integrated_errors

FEATURES, RESULT = 'app/features/', 'output/result.html'
# 가이드의 명령 차례(session3_criteria_lab.steps · fan_steps, session3_judge_lab.steps · next_steps의 run) — 같은 명령이 잇달아 나오는 곳은 한 번만 둔다.
# 마지막 명령이 녹화 마지막 화면을 쓴 명령이다.
COMMANDS = {
    ('criteria', '통합반'): [()],
    ('criteria', '실전반'): [()],
    ('judge', '통합반'): [(), ('test',), (), ('test',), (), ('--set', '못_만든_개수=500'), ('--set', '못_만든_개수=3000'), ()],
    ('judge', '실전반'): [(), ('test',), (), ('test',), (), ('--set', '못_만든_개수=500'), ('--set', '못_만든_개수=3000'), (), ('--alarm', 'extra/next_alarm')],
}
SHOWN_COMMAND = re.compile(r'방금 실행한 명령: ([^<\n]+)')
SCORE = re.compile(r'답안지 (\d+)줄 가운데 (\d+)줄이 판단 기능의 답과 같아요')      # python run.py test 첫 줄(session3_judge/actions.test)


def stop(text):
    raise SystemExit(text)


def features_of(folder):
    """랩 폴더의 학생 몫 {경로: 바이트}."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder) if p.relative_to(folder).as_posix().startswith(FEATURES)}


def student_part(starter, source):
    """--from에서 가져올 학생 몫 {경로: 바이트} — 받은 틀 파일이 다 있고, 하나라도 받은 것과 달라야 한다(06의 SOP 표처럼 받은 그대로 쓰는 표도 있다)."""
    if not (source / FEATURES).is_dir() or not (source / RESULT).is_file():
        stop(f'{source}: {FEATURES}와 {RESULT}(녹화 마지막 화면)가 든 랩 사본이 아닙니다.')
    given, part = features_of(starter), features_of(source)
    missing = sorted(set(given) - set(part))
    if missing:
        stop(f'{source}: 받은 빈 틀 가운데 {missing}이 없습니다 — 그 랩을 녹화한 사본이 아닙니다.')
    if all(given.get(n) == data for n, data in part.items()):
        stop(f'{source}: {FEATURES}가 받은 그대로입니다 — 녹화를 마친 사본이 아닙니다.')
    return part


def shown_command(html):
    found = SHOWN_COMMAND.findall(html)
    if len(found) != 1:
        stop(f'결과 화면에서 「방금 실행한 명령」 줄을 하나로 찾지 못했습니다: {found}')
    return found[0].strip()


def fresh_check(kind, course, archive, source, where):
    """새 폴더에 풀어 .env 없이 가이드의 명령을 돌린다 → [(명령, 끝 코드, 화면)]."""
    with zipfile.ZipFile(archive) as z:
        z.extractall(where)
    folder = where / LABS[kind].FOLDER
    if any(p.name == '.env' for p in folder.rglob('*')):
        stop(f'{archive}: .env가 들었습니다.')
    if (folder / 'output').exists():
        stop(f'{archive}: output/이 들었습니다 — 결과 화면은 학생이 명령을 돌려 만듭니다.')
    done = []
    for args in COMMANDS[kind, course]:
        code, text = run_lab(folder, *args, '--no-open')
        command = ' '.join(('python run.py',) + args)
        done.append((command, code, text))
        if code:
            stop(f'완성본 새 폴더에서 {command}가 실패했습니다(끝 코드 {code})\n{text[-3000:]}')
        if args == ('test',):
            score = SCORE.findall(text)
            if len(score) != 1 or score[0][0] != score[0][1]:
                stop(f'완성본 새 폴더의 {command}에서 판단 기능의 답이 답안지와 다른 줄이 있습니다(채점 줄 {score})\n{text[-3000:]}')
    mine, recorded = (folder / RESULT).read_bytes(), (source / RESULT).read_bytes()
    want = shown_command(recorded.decode('utf-8'))
    if want != done[-1][0]:
        stop(f'{source / RESULT}: 녹화 마지막 화면의 명령({want})이 가이드 끝 명령({done[-1][0]})과 다릅니다 — 그 편의 마지막 take 사본이 아닙니다.')
    if mine != recorded:
        stop(f'완성본 새 폴더의 {done[-1][0]} 결과 화면이 녹화 마지막 화면({source / RESULT})과 다릅니다\n{done[-1][2][-3000:]}')
    return done


def completed(kind, course, source, archive):
    """완성본 ZIP 하나를 archive에 만든다 → 새 폴더에서 돈 명령들."""
    source = Path(source).resolve()
    starter = COURSES[course]['dest'] / LABS[kind].FOLDER
    with tempfile.TemporaryDirectory(prefix='completed-') as temp:
        folder = Path(temp) / 'lab' / starter.name
        shutil.copytree(starter, folder, ignore=shutil.ignore_patterns('__pycache__', 'output'))
        part = student_part(starter, source)
        for name, data in part.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(data)
        marks = EXTRA_MARKS[starter.name]
        if course == '통합반':      # 덧붙임 편까지 찍은 사본으로 통합반 완성본을 지으면 추가 단계 자료의 표식이 표에 남는다
            issues = integrated_errors(folder, LABS[kind].share(), marks)
            if issues:
                stop(f'{source}: 통합반 완성본에 실전반 추가 단계의 몫이 들었습니다 — 공통 편 마지막 take의 사본으로 짓습니다\n' + '\n'.join(issues))
        elif kind == 'criteria' and not any(m.encode('utf-8') in data for m in marks for data in part.values()):
            # 조치 기준 랩은 끝 명령이 두 반 같아(python run.py) 녹화 끝 화면의 명령으로 가르지 못한다 — 추가 단계의 첫 부탁이 다음 요청의 상황을 답안지에 적는다
            stop(f'{source}: 답안지에 다음 요청의 상황({marks})이 없습니다 — 실전반 완성본은 덧붙임 편 마지막 take의 사본으로 짓습니다.')
        made = write_zip(Path(temp) / archive.name, [(f'{folder.name}/{p.relative_to(folder).as_posix()}', p.read_bytes()) for p in student_files(folder)])
        done = fresh_check(kind, course, made, source, Path(temp) / 'fresh')
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(made, archive)
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=list(LABS))
    parser.add_argument('--from', dest='source', type=Path, required=True, help='녹화 마지막 take의 랩 사본(app/features/ · output/result.html)')
    parser.add_argument('--course', choices=list(COURSES), default='통합반')
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', type=Path, help='저장소 작업/ 아래 새 폴더')
    where.add_argument('--apply', action='store_true', help='산출물의 완성본 자리에 바꿔 끼움')
    args = parser.parse_args()
    if args.dest and not args.dest.resolve().is_relative_to((ROOT / '작업').resolve()):
        parser.error('--dest는 저장소 작업/ 아래 새 폴더입니다.')
    folder = args.dest.resolve() if args.dest else COURSES[args.course]['dest'].parent / '완성본'
    archive = folder / f'{LABS[args.lab].FOLDER}-completed.zip'
    if args.dest and archive.exists():
        parser.error(f'{archive}가 이미 있습니다.')
    for command, code, text in completed(args.lab, args.course, args.source, archive):
        print(f'── {command} (끝 코드 {code})\n' + '\n'.join(text.splitlines()[:4]))
    print(archive)


if __name__ == '__main__':
    main()
