"""2회차 VS Code 랩의 학생용 완성본(코딩랩 「완성본」) — 녹화를 마친 촬영 폴더의 학생 몫을 받은 랩 폴더에 얹어, 키 없이 같은 명령이 같은 결과를 내는 ZIP으로 묶는다.

python session2_completed.py <ontology|graph> --from <녹화를 마친 랩 폴더> [--course 실전반] (--dest 작업/<작업 폴더>/<새 폴더> | --apply)

- 바탕은 산출물의 그 과정 랩 폴더(학생이 받는 판)이고, 녹화 폴더에서 가져오는 것은 학생이 채운 app/features/와 실전반 그래프 랩이 바꿔 넣은 스키마 표 data/model/뿐이다.
  그 밖의 받은 파일이 녹화 폴더에서 다르면 그 파일을 대며 멈춘다 — 녹화가 다른 판의 랩으로 찍혔거나 Codex가 제공 코드를 고친 것이다.
  실전반 녹화는 통합반 편을 마친 같은 폴더에서 이어 찍으므로, 통합반 완성본은 덧붙임을 찍기 전에 떠 둔 사본에서 짓는다.
- 설계 랩은 녹화에서 받은 LLM의 답을 함께 싣는다. 키가 없는 폴더는 .env가 없어 모델 이름이 비고 요청 열쇠(요청 해시)가 녹화 때와 달라지므로, 그 폴더가 셀 열쇠로 이름만 바꾼다
  (답과 요청 내용은 받은 그대로다). 스키마 표 자리(output/schema/)에는 마지막 초안이 아니라 그 바로 전 초안을 둔다 — 완성본에서 draft를 처음 돌리면 영상처럼
  「직전 초안과 달라진 곳」에 질문을 더해 새로 생긴 것이 보인다.
- 녹화한 뒤 랩만 고쳤으면(다시 찍지 않는 고침) 녹화 폴더의 받은 파일이 지금 판과 달라 위에서 멈춘다. 그때는 지금 판 랩 폴더의 사본에 녹화의 학생 몫(app/features/ · output/, 실전반 그래프 랩은
  data/model/까지)을 얹은 폴더를 --from으로 준다. 학생이 채운 표의 안내 줄(맨 위 #)이 지금 판에서 바뀌었으면 그 줄도 지금 판으로 맞춘다. 2026-12-17 녹화의 네 자리(작업/촬영/vscode/<take>/랩사본):
    ontology 통합반 p1217-wd-09 · 실전반 p1217-xd-04,  graph 통합반 n1217-wn-07b · 실전반 n1217-xg-05(data/model/은 D:/HYD-Practice/wnp-60033586/graph-lab)
- 묶은 ZIP을 새 폴더에 풀어 키 없이 가이드의 명령을 돌려 본 뒤에만 제자리에 둔다. 그래프 랩은 랩 DB를 실제로 띄우고 끝나면 지운다. LLM은 부르지 않는다.
- --apply는 산출물 <과정>/실습/02회차/완성본/<랩>-completed.zip을 바꿔 끼운다(package-index에는 올리지 않는다).
"""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import lab_llm
from build_session2_projects import COURSES, DD, LABS, ROOT
from build_session5_projects import remove_lab_db, run_lab
from lab_package import student_files, write_zip

RECORDS, MARK, SENT, SCHEMA = 'output/model_responses', 'output/.folder_mark', 'output/draft_sent.json', 'output/schema'
REUSED = '같은 요청의 응답 기록을 씁니다'      # 받아 둔 답을 다시 썼다는 터미널 줄(lab_llm.ask — 이 랩은 WORD가 「요청」)
TO_TABLES = ("import sys; from pathlib import Path; from app.utils import schema as S; "      # 받은 답 하나를 그 랩의 제공 코드로 스키마 표에 옮긴다
             "S.write_tables(S.rows_from_reply(sys.stdin.buffer.read().decode('utf-8'), 'reply'), Path(sys.argv[1]))")
COMMANDS = {('ontology', False): [['draft']], ('ontology', True): [['draft']],
            ('graph', False): [['db'], ['load'], ['ask']], ('graph', True): [['db'], ['load'], ['add'], ['ask']]}


def stop(text):
    raise SystemExit(text)


def files_of(folder):
    """랩 폴더의 학생 파일 {경로: 바이트} — 실행 결과(output/)와 이 PC의 키 · 랩 DB 연결은 뺀다."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder) if p.relative_to(folder).parts[0] != 'output'}


def student_part(kind, practical, starter, source):
    """녹화 폴더에서 가져올 파일 {경로: 바이트} — 받은 파일이 달라진 곳은 학생이 바꾸는 자리뿐이어야 한다."""
    mine = ('app/features/',) + (('data/model/',) if kind == 'graph' and practical else ())
    given, found = files_of(starter), files_of(source)
    wrong = sorted(n for n in given.keys() | found.keys() if given.get(n) != found.get(n) and not n.startswith(mine))
    if wrong:
        stop(f'{source}: 학생이 바꾸는 자리 밖의 파일이 {starter}와 다릅니다 — {wrong}')
    part = {n: data for n, data in found.items() if n.startswith(mine)}
    same = sorted(n for n in part if n.startswith('app/features/') and given.get(n) == part[n])
    if len(same) == sum(n.startswith('app/features/') for n in part):
        stop(f'{source}: app/features/가 받은 그대로입니다 — 녹화를 마친 폴더가 아닙니다.')
    return part


def replies(source, folder):
    """설계 랩 — 마지막에 쓴 답은 키 없는 폴더의 요청 열쇠로 싣고, 그 바로 전 초안은 스키마 표로 둔다."""
    sent = json.loads((source / SENT).read_text(encoding='utf-8'))
    records = [json.loads(p.read_text(encoding='utf-8')) for p in (source / RECORDS).glob('*.json')]
    records = sorted((r for r in records if lab_llm.usable(r)), key=lambda r: r['received_at'])
    messages = lab_llm.as_messages(sent['request'])
    last = [r for r in records if r['request']['messages'] == messages]
    if not last:
        stop(f'{source / SENT}: 마지막에 보낸 글의 응답 기록이 {RECORDS}/에 없습니다.')
    last = last[-1]
    before = [r for r in records if r['request']['messages'] != messages]      # 마지막에 보낸 글 앞에 받은 답들 — 받은 차례
    if not before:
        stop(f'{source / RECORDS}: 마지막 초안 앞에 받은 초안이 없습니다 — 질문을 더해 다시 돌린 단계까지 녹화한 폴더에서 짓습니다.')
    digest = lab_llm.request_hash(dict(last['request'], model=''))
    write(folder / RECORDS / f'{digest}.json', json.dumps(dict(last, request_hash=digest), ensure_ascii=False, indent=2) + '\n')
    for name in (MARK, SENT):
        write(folder / name, (source / name).read_text(encoding='utf-8'))
    subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', TO_TABLES, SCHEMA], cwd=folder, input=before[-1]['response_text'].encode('utf-8'), check=True)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def fresh_check(kind, practical, archive, source, where):
    """새 폴더에 풀어 키 없이 학생 명령을 돌린다 → 명령마다 마지막 화면."""
    with zipfile.ZipFile(archive) as z:
        z.extractall(where)
    folder = where / (kind + '-lab')
    if (folder / '.env').exists():
        stop(f'{archive}: .env가 들었습니다.')
    count = lambda: len(list((folder / RECORDS).glob('*.json')))
    before, screens = count(), {}
    try:
        for args in COMMANDS[kind, practical]:
            code, text = run_lab(folder, *args, '--no-open')
            screens[' '.join(args)] = text
            if code:
                stop(f'완성본 새 폴더에서 python run.py {" ".join(args)}가 실패했습니다(끝 코드 {code})\n{text[-3000:]}')
    finally:
        if kind == 'graph':
            remove_lab_db(folder)
    if kind == 'ontology':
        tables = lambda root: {p.name: p.read_bytes() for p in (root / SCHEMA).glob('*.csv')}
        if REUSED not in screens['draft'] or count() != before or tables(folder) != tables(source):
            stop(f'완성본 새 폴더의 draft가 녹화에서 받은 초안과 다릅니다(답 기록 {before} → {count()})\n{screens["draft"][-3000:]}')
        if '직전 초안과 달라진 곳' not in screens['draft']:
            stop(f'완성본 새 폴더의 draft가 달라진 곳을 보이지 않습니다\n{screens["draft"][-3000:]}')
    else:
        pairs = re.findall(r'답안지 (\d+)줄 · 랩 DB가 돌려준 줄 (\d+)줄', screens['ask'])
        if not pairs or any(a != b for a, b in pairs):
            stop(f'완성본 새 폴더의 ask에서 답안지와 그래프의 줄 수가 다릅니다: {pairs}\n{screens["ask"][-3000:]}')
    return screens


def completed(kind, course, source, archive):
    """완성본 ZIP 하나를 archive에 만든다 → 새 폴더에서 돈 화면들."""
    practical, source = course == '실전반', Path(source).resolve()
    starter = COURSES[course]['dest'] / (kind + '-lab')
    if source.name != starter.name or (source / DD.EXTRA_FOLDER).is_dir() != practical:
        stop(f'{source}: {course} {starter.name}을 녹화한 랩 폴더가 아닙니다(맨 위 {DD.EXTRA_FOLDER}/는 실전반 폴더에만 있습니다).')
    with tempfile.TemporaryDirectory(prefix='completed-') as temp:
        folder = Path(temp) / 'lab' / starter.name
        shutil.copytree(starter, folder, ignore=shutil.ignore_patterns('__pycache__', 'output'))
        for name, data in student_part(kind, practical, starter, source).items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(data)
        if kind == 'ontology':
            replies(source, folder)
        made = write_zip(Path(temp) / archive.name, [(f'{folder.name}/{p.relative_to(folder).as_posix()}', p.read_bytes()) for p in student_files(folder)])
        screens = fresh_check(kind, practical, made, source, Path(temp) / 'fresh')
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(made, archive)
    return screens


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=list(LABS))
    parser.add_argument('--from', dest='source', type=Path, required=True, help='녹화를 마친 랩 폴더')
    parser.add_argument('--course', choices=list(COURSES), default='통합반')
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', type=Path, help='저장소 작업/ 아래 새 폴더')
    where.add_argument('--apply', action='store_true', help='산출물의 완성본 자리에 바꿔 끼움')
    args = parser.parse_args()
    if args.dest and not args.dest.resolve().is_relative_to((ROOT / '작업').resolve()):
        parser.error('--dest는 저장소 작업/ 아래 새 폴더입니다.')
    folder = args.dest.resolve() if args.dest else COURSES[args.course]['dest'].parent / '완성본'
    archive = folder / f'{args.lab}-lab-completed.zip'
    if args.dest and archive.exists():
        parser.error(f'{archive}가 이미 있습니다.')
    screens = completed(args.lab, args.course, args.source, archive)
    for command, text in screens.items():
        print(f'── python run.py {command}\n' + '\n'.join(text.splitlines()[:6]))
    print(archive)


if __name__ == '__main__':
    main()
