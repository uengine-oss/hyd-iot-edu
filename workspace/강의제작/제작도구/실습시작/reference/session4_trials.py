"""언제: 4회차 VS Code 랩(ingest-extract · ingest-load · ingest-update)의 강사 참조 시험(코딩랩 길 5 표 ①) — 강사 판 기능(reference/session4_answers)으로
미리 준 코드가 끝까지 도는지, 판단 한 줄을 바꾸면 결과가 따라 바뀌는지, 처음 보는 문서에 그대로 도는지를 본다. 수업 AI(중계)와 랩 DB(Docker)를 실제로 부른다.

python reference/session4_trials.py extract <학생 랩 폴더> <연습 폴더 자리> [--course 실전반]
python reference/session4_trials.py load <학생 랩 폴더> <연습 폴더 자리> [--course 실전반] [--steps db,link,pick]
python reference/session4_trials.py load <학생 랩 폴더> <연습 폴더 자리> --reuse --review <판정 표.csv> --steps load,ask
python reference/session4_trials.py update <학생 랩 폴더> <연습 폴더 자리>
python reference/session4_trials.py extract|load|update <학생 랩 폴더> <연습 폴더 자리> --course 실전반 --addon <덧붙임 ZIP>   (덧붙임까지 마친 강사 판)

- 학생 랩 폴더(build_session4_labs.py --dest가 만든 것)를 연습 폴더 자리(CLAUDE.md 1절 — 저장소 밖)에 복사하고, app/features/에 강사 판을 넣고,
  .env를 KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다)로 채운 뒤 명령을 학생 조건(PYTHONUTF8 없이)으로 차례로 돌린다.
- 명령마다 터미널 출력을 <연습 폴더>/trial_log.txt에 남긴다. extract(통합반)는 --ship일 때만 뽑은 줄(output/sop_rows.csv)을 reference/session4/통합반/extract_sop_rows.csv로
  옮겨 뒤 편 실습 ZIP이 받게 한다(load의 판정 표 review_log.csv는 강사가 고른 줄을 보고 정해 같은 자리에 둔다 — 이 도구가 만들지 않는다).
- 실전반(--addon): 실습 ZIP 폴더에 덧붙임 ZIP을 합치고 덧붙임까지 마친 강사 판(extract_files(addon=True) · load_addon_files · update_addon_files)을 넣는다.
  extract 실전반은 끝에 열교환기 매뉴얼을 뽑아, 통합반이 받는 뽑은 줄(reference/session4/통합반/)에 그 줄만 더한 것을 reference/session4/실전반/extract_sop_rows.csv로
  둔다 — VS Code 2 덧붙임 ZIP이 받는 것이고, 쿨러 · 정기 점검표 줄은 통합반 판과 글자까지 같아야 앞 편 판정이 그대로 쓰인다.
"""
from pathlib import Path
import argparse
import importlib.util
import os
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('session4_answers', HERE / 'session4_answers.py')
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
SHIPPED = HERE / 'session4'
# Windows에서 PATH의 bash는 WSL일 수 있어 Git Bash를 쓴다(이 PC). 다른 곳은 BASH_EXE로 준다
BASH = os.environ.get('BASH_EXE') or next((p for p in ('C:/Program Files/Git/bin/bash.exe',) if Path(p).exists()), 'bash')


def student_env():
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')}
    return env


def run(folder, log, *args):
    cmd = [sys.executable, 'run.py', *args, '--no-open']
    done = subprocess.run(cmd, cwd=folder, capture_output=True, env=student_env())
    text = done.stdout.decode('utf-8', errors='replace') + done.stderr.decode('utf-8', errors='replace')
    with open(log, 'a', encoding='utf-8', newline='') as f:
        f.write(f'\n$ python run.py {" ".join(args)}  (끝 코드 {done.returncode})\n{text}')
    print(f'$ python run.py {" ".join(args)} → {done.returncode}')
    return done.returncode, text


def prepare(source, place, files, addon=None):
    target = Path(place) / Path(source).name
    if target.exists():
        raise SystemExit(f'{target}: 이미 있습니다 — 새 자리를 씁니다.')
    shutil.copytree(source, target)
    if addon:      # 덧붙임 ZIP을 실습 ZIP을 풀었던 자리에 풀면 랩 폴더에 합쳐진다(같은 이름의 파일은 바꾼다)
        import zipfile
        with zipfile.ZipFile(addon) as z:
            for n in z.namelist():
                if n.startswith(target.name + '/'):
                    (Path(place) / n).parent.mkdir(parents=True, exist_ok=True)
                    (Path(place) / n).write_bytes(z.read(n))
    for name, text in files.items():
        (target / 'app/features' / name).write_text(text, encoding='utf-8', newline='')
    shutil.copyfile(target / '.env.example', target / '.env')
    key = os.environ.get('KEY_FILE')
    if not key:
        raise SystemExit('KEY_FILE이 없습니다 — LLM_API_KEY= 줄이 든 저장소 밖 파일을 KEY_FILE로 줍니다.')
    subprocess.run([BASH, str(HERE / 'fill_lab_env.sh'), str(target)], check=True, env=dict(os.environ, KEY_FILE=key))
    return target


def extract(folder, log, course, ship):
    for args in (('sources',), ('chunks',), ('extract', 'HM-8'), ('extract',)):
        code, _ = run(folder, log, *args)
        if code:
            raise SystemExit(f'{" ".join(args)}가 실패했습니다 — {log}')
    if course == '실전반':      # 덧붙임 — 처음 보는 열교환기 매뉴얼을 고치지 않은 기능으로 뽑는다
        code, _ = run(folder, log, 'extract', 'HX-45')
        if code:
            raise SystemExit(f'extract HX-45가 실패했습니다 — {log}')
        import csv
        import io
        base = (SHIPPED / '통합반' / 'extract_sop_rows.csv').read_text(encoding='utf-8')
        mine = list(csv.DictReader(io.StringIO((folder / 'output/sop_rows.csv').read_text(encoding='utf-8'))))
        head = next(csv.reader(io.StringIO(base)))
        out = io.StringIO()
        w = csv.writer(out, lineterminator='\n')
        for r in mine:
            if r.get('문서_번호') == 'HX-45':
                w.writerow([r.get(k, '') for k in head])
        dest = SHIPPED / '실전반' / 'extract_sop_rows.csv'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(base + out.getvalue(), encoding='utf-8', newline='')
        print(f'VS Code 2 덧붙임 ZIP이 받을 뽑은 줄(통합반 줄 + 열교환기 매뉴얼 줄) → {dest}')
        return
    if ship:
        dest = SHIPPED / course / 'extract_sop_rows.csv'
        dest.write_text((folder / 'output/sop_rows.csv').read_text(encoding='utf-8'), encoding='utf-8', newline='')
        print(f'뒤 편이 받을 뽑은 줄 → {dest}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=('extract', 'load', 'update'))
    parser.add_argument('folder', type=Path)
    parser.add_argument('place', type=Path)
    parser.add_argument('--course', default='통합반', choices=('통합반', '실전반'))
    parser.add_argument('--steps', help='load · update만: 돌릴 명령을 쉼표로(기본은 모두). 판정 표를 쓰기 전에 pick까지 돌리고, 판정 표를 둔 뒤 load부터 다시 부른다')
    parser.add_argument('--reuse', action='store_true', help='연습 폴더 자리에 이미 만든 폴더를 그대로 쓴다(--steps로 나눠 돌릴 때)')
    parser.add_argument('--review', type=Path, help='판정 표(review_log.csv)를 app/features/에 두고 돌린다 — 강사가 고른 줄을 보고 정한 판정')
    parser.add_argument('--addon', type=Path, help='실전반 덧붙임 ZIP — --course 실전반과 함께')
    parser.add_argument('--ship', action='store_true', help='extract 통합반만: 뽑은 줄을 뒤 편 실습 ZIP이 받는 자리에 둔다')
    args = parser.parse_args()
    practical = args.course == '실전반'
    if practical != bool(args.addon):
        raise SystemExit('--addon은 --course 실전반과 함께 씁니다(실전반 덧붙임 ZIP).')
    files = {'extract': A.extract_files(addon=practical),
             'load': A.load_addon_files() if practical else A.load_files(),
             'update': {**A.update_files(), **A.update_addon_files()} if practical else A.update_files()}[args.lab]
    folder = Path(args.place) / Path(args.folder).name if args.reuse else prepare(args.folder, args.place, files, args.addon)
    if not folder.exists():
        raise SystemExit(f'{folder}: 없습니다 — --reuse는 앞서 만든 폴더에만 씁니다.')
    if args.review:
        shutil.copyfile(args.review, folder / 'app/features/review_log.csv')
    log = folder / 'trial_log.txt'
    if args.lab == 'extract':
        extract(folder, log, args.course, args.ship)
    else:
        steps = (('db', 'link', 'pick', 'load') + (('add',) if practical else ()) + ('ask',)) if args.lab == 'load' else \
                ('db', 'diff', 'changed', 'reextract', 'pick', 'load', 'ask')
        if args.steps:
            asked = args.steps.split(',')
            unknown = [s for s in asked if s not in steps]
            if unknown:
                raise SystemExit(f'--steps: 이 편에 없는 명령 {", ".join(unknown)} — 있는 것: {", ".join(steps)}')
            steps = asked
        for step in steps:
            code, _ = run(folder, log, step)
            if code:
                raise SystemExit(f'{step}가 실패했습니다 — {log}')
    print(f'기록: {log}')


if __name__ == '__main__':
    main()
