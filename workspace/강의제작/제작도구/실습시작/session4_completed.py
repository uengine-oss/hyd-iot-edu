"""언제: 4회차 VS Code 랩(ingest-extract · ingest-load · ingest-update)의 학생용 완성본(코딩랩 K-4)을 만들 때 — 녹화(또는 녹화 전 가이드 부탁 그대로 시험)를
끝까지 돈 랩 폴더에서, 키 없이 같은 명령이 같은 결과를 내는 묶음을 만들고 새 폴더에 풀어 키 없이 다시 돌려 확인한다.

python session4_completed.py <extract|load|update> --from <다 돈 랩 폴더> --dest 작업/<작업 폴더>/검사/<새 이름> [--course 실전반] [--fill]
python session4_completed.py <extract|load|update> --from <다 돈 랩 폴더> --apply [--course 실전반] [--fill]

- 바탕은 그 랩의 실습 ZIP(두 반 같은 한 벌 — 산출물 자리, --dest면 --zip으로 줄 수 있다). 실전반이면 추가 단계에서 학생이 하는 것과 같게 랩 맨 위 extra/의
  파일을 data/의 같은 자리에 넣는다(실전반 = 통합반 + 추가 단계 한 단계 — 그 자료는 실습 ZIP의 extra/에 처음부터 든다, build_session4_labs v3).
- --from 폴더에서 가져오는 것: app/features/ 전부(Codex와 만든 기능 · 기준 · 표), output/model_responses/와 output/.folder_mark(LLM 답 기록 — 폴더 표지가 같아야
  다시 쓰인다, lab_llm.mine). 키는 가져오지 않는다 — .env는 .env.example을 그대로 옮겨 키 칸이 빈 채로 둔다(모델 이름이 있어야 같은 부탁으로 알아본다).
- --fill: 마지막 기능으로 명령 차례를 처음부터 돌릴 때 기록에 없는 부탁이 있으면 KEY_FILE의 키로 한 번 돌려 채운다(유료 — LLM 호출 수를 찍는다). 채운 기록도 강사 실행에서
  받은 답이다(K-4). VS Code 1은 가이드 9단계 끝에 마지막 기능으로 두 문서를 다시 돌리므로(2026-12-17부터), 녹화가 가이드 차례를 끝까지 돌았으면 채울 것이 없다 —
  그 앞 판은 정기 점검표만 다시 뽑고 끝나 쿨러 매뉴얼을 마지막 기능으로 뽑은 답이 기록에 없었다.
- 확인: 새 폴더에 풀어 키 없이 명령 차례를 돌려 끝 코드가 모두 0이고, LLM 답 기록 수가 늘지 않으며, 결과(output/의 결과 파일)가 채우기 실행과 같은지 본다.
  랩 DB를 띄웠으면 끝에 docker rm -f -v로 지운다. 확인 기록은 ZIP 옆 <랩>-completed-execution.json.
- 정본 자리: 산출물 <과정>/실습/04회차/완성본/<랩>-completed.zip(실전반은 추가 단계까지 마친 판).
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

from lab_package import ROOT, write_zip
import session4_labs as L4

HERE = Path(__file__).resolve().parent
BASH = os.environ.get('BASH_EXE') or next((p for p in ('C:/Program Files/Git/bin/bash.exe',) if Path(p).exists()), 'bash')
OUT = {'통합반': ROOT / 'workspace/강의제작/산출물/통합반/실습/04회차', '실전반': ROOT / 'workspace/강의제작/산출물/실전반/실습/04회차'}
# 완성본에서 키 없이 도는 명령 차례 — 가이드의 차례(앞 명령의 결과를 뒤 명령이 읽는다). 실전반은 추가 단계의 명령을 더한다.
COMMANDS = {
    ('extract', '통합반'): [('sources',), ('chunks',), ('extract',)],
    ('extract', '실전반'): [('sources',), ('chunks',), ('extract',)],
    ('load', '통합반'): [('db',), ('link',), ('pick',), ('load',), ('ask',)],
    ('load', '실전반'): [('db',), ('link',), ('pick',), ('load',), ('add',), ('ask',)],
    ('update', '통합반'): [('db',), ('diff',), ('changed',), ('reextract',), ('pick',), ('load',), ('ask',)],
    ('update', '실전반'): [('db',), ('diff',), ('changed',), ('reextract',), ('pick',), ('load',), ('ask',)],
}
RESULTS = {'extract': ('output/sop_rows.csv',), 'load': ('output/links.csv', 'output/review_list.csv', 'output/load.cypher'),
           'update': ('output/changes.json', 'output/changed.json', 'output/sop_rows.csv', 'output/load.cypher')}
DB_LABS = ('load', 'update')


def student_env():
    return {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')}


def run(folder, *args):
    done = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=folder, capture_output=True, env=student_env())
    return done.returncode, (done.stdout + done.stderr).decode('utf-8', 'replace')


def responses(folder):
    return sorted(p.name for p in (folder / 'output/model_responses').glob('*.json')) if (folder / 'output/model_responses').is_dir() else []


def digest(folder, names):
    return {n: hashlib.sha256((folder / n).read_bytes()).hexdigest()[:16] if (folder / n).is_file() else None for n in names}


def drop_db(folder):
    """그 폴더의 랩 DB 컨테이너를 익명 볼륨째 지운다 — 지운 컨테이너 이름(없으면 None)."""
    state = folder / '.lab_connection.json'
    if not state.is_file():
        return None
    name = json.loads(state.read_text(encoding='utf-8'))['container']
    subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True)
    gone = subprocess.run(['docker', 'inspect', name], capture_output=True).returncode != 0
    if not gone:
        raise RuntimeError(f'{name}: 랩 DB 컨테이너가 지워지지 않았습니다.')
    return name


def unpack(archive, where, prefix=None):
    with zipfile.ZipFile(archive) as z:
        for n in z.namelist():
            if prefix and not n.startswith(prefix):
                continue
            target = where / n
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(n))


def place_extra(folder):
    """추가 단계에서 학생이 Codex에게 시키는 일과 같게 — 랩 맨 위 extra/의 파일을 data/의 같은 자리로 복사한다(같은 이름 파일은 바뀐다). 없으면 멈춘다."""
    extra = folder / 'extra'
    if not extra.is_dir():
        raise SystemExit(f'{folder}: 랩 맨 위 extra/가 없습니다 — extra 짜임(build_session4_labs v3) 앞의 실습 ZIP입니다.')
    for path in sorted(extra.rglob('*')):
        if path.is_file():
            target = folder / 'data' / path.relative_to(extra)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)


def assemble(lab, course, base_zip, source, place):
    """완성본 폴더를 짓는다 → 랩 폴더 경로. 실습 ZIP을 풀고(실전반이면 extra/의 자료를 data/에 넣고) --from의 기능 · 답 기록 · 폴더 표지를 넣는다."""
    name = L4.LABS[lab][0]
    unpack(base_zip, place, prefix=name + '/')
    folder = place / name
    if course == '실전반':
        place_extra(folder)
    features = folder / 'app/features'
    shutil.rmtree(features)
    shutil.copytree(source / 'app/features', features, ignore=shutil.ignore_patterns('__pycache__'))
    (folder / 'output').mkdir(exist_ok=True)
    if (source / 'output/model_responses').is_dir():
        shutil.copytree(source / 'output/model_responses', folder / 'output/model_responses')
        shutil.copyfile(source / 'output/.folder_mark', folder / 'output/.folder_mark')
    shutil.copyfile(folder / '.env.example', folder / '.env')      # 키 칸은 비운 채 — 모델 이름 · 중계 주소만 있다
    return folder


def go(folder, order):
    log = []
    for args in order:
        code, text = run(folder, *args)
        log.append({'명령': 'python run.py ' + ' '.join(args), '끝 코드': code, '출력 끝': text.strip().splitlines()[-6:]})
        if code:
            return log, False
    return log, True


def build(lab, course, base_zip, source, work, fill):
    """채우기 실행(필요하면 키로) → 키를 지운 완성본 ZIP → 새 폴더에서 키 없이 다시 돌려 확인 → (ZIP, 확인 기록)."""
    name = L4.LABS[lab][0]
    order = COMMANDS[(lab, course)]
    stage = assemble(lab, course, base_zip, source, work / 'stage')
    record = {'랩': name, '과정': course, '바탕 실습 ZIP': base_zip.name, '추가 단계 자료': 'extra/ → data/' if course == '실전반' else None, '기능을 가져온 폴더': str(source),
              '명령 차례': ['python run.py ' + ' '.join(a) for a in order]}
    try:
        before = responses(stage)
        log, ok = go(stage, order)
        if not ok and fill:
            key = os.environ.get('KEY_FILE')
            if not key:
                raise SystemExit('--fill에는 KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일)이 필요합니다.')
            subprocess.run([BASH, str(HERE / 'reference/fill_lab_env.sh'), str(stage)], check=True, env=dict(os.environ, KEY_FILE=key))
            log, ok = go(stage, order)
            shutil.copyfile(stage / '.env.example', stage / '.env')      # 키를 지운다
        if not ok:
            raise SystemExit(f'{name}: 완성본 명령 차례가 키 없이 끝까지 돌지 않습니다 — {log[-1]}. 답 기록이 모자라면 --fill로 한 번 채웁니다.')
        record['채우기 실행'] = log
        record['채운 답 기록'] = len(responses(stage)) - len(before)
        record['결과'] = digest(stage, RESULTS[lab])
        if lab in DB_LABS:
            record['채우기 랩 DB 지움'] = drop_db(stage)
        for rel in ('.lab_connection.json', 'trial_log.txt'):
            (stage / rel).unlink(missing_ok=True)
        keep = {'output/model_responses', 'output/.folder_mark'}
        for p in sorted((stage / 'output').iterdir()):
            if 'output/' + p.name not in keep:
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        key_line = next(l for l in (stage / '.env').read_text(encoding='utf-8').splitlines() if l.startswith('LLM_API_KEY'))
        if key_line.split('=', 1)[1].strip():
            raise SystemExit(f'{stage / ".env"}: 키가 남았습니다 — 완성본에 키를 넣지 않습니다.')
        archive = work / (name + '-completed.zip')
        files = sorted(p for p in stage.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        write_zip(archive, [(name + '/' + p.relative_to(stage).as_posix(), p.read_bytes()) for p in files])
        fresh = work / 'fresh'
        unpack(archive, fresh)
        again = fresh / name
        n = len(responses(again))
        log2, ok2 = go(again, order)
        record['새 폴더 키 없이'] = log2
        record['새 폴더 답 기록 수 그대로'] = len(responses(again)) == n
        record['새 폴더 결과 같음'] = digest(again, RESULTS[lab]) == record['결과']
        if lab in DB_LABS:
            record['새 폴더 랩 DB 지움'] = drop_db(again)
        if not (ok2 and record['새 폴더 답 기록 수 그대로'] and record['새 폴더 결과 같음']):
            raise SystemExit(f'{name}: 완성본을 새 폴더에서 키 없이 다시 돌린 결과가 다릅니다 — {json.dumps(record, ensure_ascii=False)[:1500]}')
        return archive, record
    finally:
        if lab in DB_LABS:
            for f in (stage, work / 'fresh' / name):
                if (f / '.lab_connection.json').is_file():
                    drop_db(f)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=list(L4.LABS))
    parser.add_argument('--from', dest='source', type=Path, required=True, help='녹화 · 시험을 끝까지 돈 랩 폴더(연습 폴더 자리)')
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', type=Path, help='저장소 작업/ 아래 새 검사 폴더')
    where.add_argument('--apply', action='store_true', help='산출물 <과정>/실습/04회차/완성본/에 바꿔 끼운다')
    parser.add_argument('--zip', type=Path, help='바탕 실습 ZIP(--dest에서 검사 사본을 쓸 때) — 없으면 산출물 자리의 실습 ZIP')
    parser.add_argument('--course', choices=('통합반', '실전반'), default='통합반')
    parser.add_argument('--fill', action='store_true', help='기록에 없는 부탁을 KEY_FILE의 키로 한 번 채운다(유료)')
    args = parser.parse_args()
    name = L4.LABS[args.lab][0]
    base_zip = args.zip or OUT['통합반'] / '랩' / (name + '.zip')
    if not base_zip.is_file():
        parser.error(f'{base_zip}: 바탕 실습 ZIP이 없습니다.')
    source = args.source.resolve()
    if not (source / 'app/features').is_dir():
        parser.error(f'{source}: 다 돈 랩 폴더가 아닙니다(app/features/ 없음).')
    if args.dest:
        parent = args.dest.resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()) or parent.exists():
            parser.error('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        parent.mkdir(parents=True)
        archive, record = build(args.lab, args.course, base_zip, source, parent, args.fill)
    else:
        work = ROOT / '작업/검사/session4-completed'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work, prefix='publish-') as temp:
            built, record = build(args.lab, args.course, base_zip, source, Path(temp), args.fill)
            target = OUT[args.course] / '완성본'
            target.mkdir(parents=True, exist_ok=True)
            archive = target / built.name
            shutil.copyfile(built, archive)
    archive.with_name(archive.stem + '-execution.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    print(archive)
    print(json.dumps({k: record[k] for k in ('채운 답 기록', '새 폴더 답 기록 수 그대로', '새 폴더 결과 같음')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
