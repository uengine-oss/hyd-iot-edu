"""언제: 7회차 VS Code 랩의 학생용 완성본(코딩랩 「완성본」)을 지을 때 — 녹화를 끝까지 돈 랩 폴더의 기능(app/features)과 기록(LLM의 답 · 도구가 돌려준 결과 · 서버의 도구 목록)으로,
키도 노션 · 구글 로그인도 없이 영상과 같은 대화를 다시 보이는 묶음을 만들고, 새 폴더에 풀어 학생이 치는 그대로 다시 돌려 확인한다.

    python session7_completed.py <quiz|skill> --from <다 돈 랩 폴더> --starter <실습 랩 폴더> --dest 작업/<작업 폴더>/<새 폴더>
    python session7_completed.py <quiz|skill> --from <다 돈 랩 폴더> --apply      (바탕은 정본 자리의 실습 랩이다 — build_session7_projects.py --apply 뒤에 한다)

- 대화는 웹 가이드에 적힌 말 그대로다(RUNS). 학생은 대화마다 새로 여니 하나씩 따로 돌린다.
- 지시 · 스킬 · 도구 설명이 답을 받을 때와 한 글자라도 다르면 요청 열쇠가 달라져 그 걸음에서 멈춘다(app/utils/lab_agent.py 맨 위 「키가 없을 때」). 그래서 다 만들기 앞에 나눈 대화는
  다 만든 폴더에서 한 번 더 받아 두어야 한다 — 퀴즈 랩의 「정리해 줘」는 영상에서 스킬을 만들기 앞에 한 대화라, 2026-12-25에 연습용 노션의 이해도를 영상과 같게 돌려 두고 키로 한 번 더 받았다.
  업무 랩도 브리핑과 「이번 주 보고서 써 줘」는 뒤에 명세와 스킬이 더 바뀌어, 2026-12-26 녹화를 마친 폴더에서 한 번씩 더 받았다(회사 계정이라 메일은 연습 원본이 답했다).
- skill(7-4 · 7-5)은 LLM 키를 쓰지 않는 랩이라 답 기록이 없다. 영상이 끝났을 때의 폴더 그대로(고친 스킬 · 만든 문서와 그 내용 파일)이고, 받은 자료가 그대로인지와 내용 파일마다 문서가
  다시 만들어지는지를 새 폴더에서 본다(python-pptx 같은 문서 묶음이 있는 파이썬으로 돌린다 — 이 PC는 .venv314).
- 완성본에는 그 대화들이 쓴 기록만 남긴다. 기록이나 문서 파일 안에 이 PC의 사용자 이름 · 폴더 길이나 랩에 없던 이메일이 있으면 멈춘다.
"""
from pathlib import Path
import argparse
import json
import locale
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import build_session5_projects as B5
import build_session7_projects as B7
import session7_lab_guides as GD
from lab_package import PRIVATE, ROOT, student_files, write_zip
from project_layout import write_metadata

RUNS = {'quiz': [GD.CHATS['q3'], GD.CHATS['q5'], ['한 문제 복습하자'], GD.CHATS['q6']],
        'office': [GD.CHATS['o6'], GD.CHATS['o8'], GD.CHATS['o9']]}      # 7-3의 첫 보고서와 고쳐 달라고 한 대화는 스킬이 생기기 앞의 일이라 다 만든 폴더에서는 다르게 나온다 — 가이드가 사진으로 보인다
KEPT = ('output/model_responses', 'output/tool_results')      # 걸음의 요청 열쇠가 파일 이름인 기록
SERVERS = 'output/server_tools'
SKILL = 'make-document'
EMAIL = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+')


def talk(folder, lines, home, typed=False):
    """학생 조건(UTF-8 모드 꺼짐 · 키와 로그인 없음)으로 대화 하나 → (끝 코드, 출력, 실행 기록). typed면 `python run.py chat`만 치고 할 말을 한 줄씩 넣는다(학생이 하는 그대로)."""
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')} | {'PYTHONDONTWRITEBYTECODE': '1', 'USERPROFILE': str(home), 'HOME': str(home)}
    said = ('\n'.join(lines) + '\n\n').encode(locale.getencoding()) if typed else b''
    p = subprocess.run([sys.executable, 'run.py', 'chat', *([] if typed else lines), '--no-open'], cwd=folder, capture_output=True, env=env, input=said)
    found = sorted((folder / 'output/trace').glob('chat*.json'))
    if len(found) > 1:
        raise RuntimeError(f'{folder}/output/trace: 대화 기록이 여럿입니다 — {[f.name for f in found]}')
    return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace'), json.loads(found[0].read_text(encoding='utf-8')) if found else None


def talk_all(folder, key, home, typed=False):
    """표의 대화를 차례로 → {말: 견줄 몫}. 한 대화라도 기록에서 끝까지 나오지 않으면 멈춘다."""
    out = {}
    for lines in RUNS[key]:
        shutil.rmtree(folder / 'output/trace', ignore_errors=True)
        code, text, trace = talk(folder, lines, home, typed)
        if code or trace is None or trace['request']['answers'] != 'kept':
            raise RuntimeError(f'「{" / ".join(lines)}」가 키 없이 끝까지 나오지 않습니다(끝 코드 {code}).\n{text[-2500:]}')
        out[' / '.join(lines)] = B5.fingerprint(trace)
    return out


def texts(path):
    """그 파일에 든 글 — 문서 파일(.pptx · .docx · .xlsx · .hwpx)은 풀어서 안의 글까지 본다."""
    if not zipfile.is_zipfile(path):
        return path.read_text(encoding='utf-8', errors='replace')
    with zipfile.ZipFile(path) as z:
        return '\n'.join(z.read(n).decode('utf-8', 'replace') for n in z.namelist())


def private_words(folder, starter):
    """기록에 남으면 안 되는 글 — 이 PC의 사용자 이름 · git에 적힌 이름과 이메일 · 폴더 길 · 실습 랩과 서버의 도구 설명에 없던 이메일 → [(파일, 무엇)]. 값은 찍지 않는다."""
    git = lambda k: subprocess.run(['git', 'config', k], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout.strip()
    words = {'사용자 이름': os.environ.get('USERNAME', ''), 'git 이름': git('user.name'), 'git 이메일': git('user.email').split('@')[0], '폴더 길': 'HYD-Practice'}
    known = {m.lower() for root in (starter, folder / SERVERS) for p in root.rglob('*') if p.is_file() for m in EMAIL.findall(texts(p))}
    hits = []
    for p in student_files(folder, PRIVATE):
        text = texts(p).lower()
        hits += [(p.relative_to(folder).as_posix(), name) for name, word in words.items() if len(word) > 1 and word.lower() in text]
        hits += [(p.relative_to(folder).as_posix(), '랩에 없던 이메일') for m in set(EMAIL.findall(text)) - known if not m.endswith(('example.com', 'example.org', 'example.net', '@group.calendar.google.com'))]      # 뒤의 것은 구글이 지은 연습 캘린더의 번호다 — 계정 주소가 아니고, 요청 열쇠에 들어 있어 바꾸면 답이 나오지 않는다
    return hits


def completed(key, starter, source, place):
    """완성본 하나 → (ZIP, 확인 기록)."""
    lab, starter, source, place = B7.LABS[key], Path(starter), Path(source), Path(place)
    folder = place / lab['name']
    if folder.exists():
        raise SystemExit(f'{folder}가 이미 있습니다. 다른 --dest를 씁니다.')
    skip = shutil.ignore_patterns('__pycache__')
    shutil.copytree(starter, folder, ignore=skip)
    shutil.rmtree(folder / 'app/features')
    shutil.copytree(source / 'app/features', folder / 'app/features', ignore=skip)
    write_metadata(folder, lab['title'] + ' · 완성본', '', extra_rules=lab['rules'], readme_file=False)
    for part in (*KEPT, SERVERS):
        shutil.copytree(source / part, folder / part)
    if (folder / '.env').exists():
        raise SystemExit(f'{starter}: 실습 랩 폴더에 .env가 있습니다.')
    with tempfile.TemporaryDirectory(dir=place, prefix='home-') as home:
        runs = talk_all(folder, key, home)
        used = {s['key'] for r in runs.values() for s in r['steps']}
        for part in KEPT:
            for p in (folder / part).glob('*.json'):
                if p.stem not in used:
                    p.unlink()
        for p in (folder / 'output').iterdir():      # 돌리며 생긴 것(결과 화면 · 실행 기록 · 도구 목록)은 싣지 않는다
            if p.name not in {Path(x).name for x in (*KEPT, SERVERS)}:
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        hits = private_words(folder, starter)
        if hits:
            raise RuntimeError(f'완성본에 남으면 안 되는 글이 있습니다 — {hits}')
        archive = write_zip(place / (lab['name'] + '-completed.zip'), [(f'{lab["name"]}/{p.relative_to(folder).as_posix()}', p.read_bytes()) for p in student_files(folder, PRIVATE)])
        fresh = place / 'fresh'
        with zipfile.ZipFile(archive) as z:
            z.extractall(fresh)
        names = lambda: sorted(p.name for part in KEPT for p in (fresh / lab['name'] / part).glob('*.json'))
        before = names()
        again = talk_all(fresh / lab['name'], key, home, typed=True)
        if again != runs or names() != before:
            raise RuntimeError(f'새 폴더에 풀어 친 대화가 지을 때와 다릅니다 — 다른 대화 {[k for k in runs if again.get(k) != runs[k]]}, 기록 {len(before)} → {len(names())}')
        shutil.rmtree(fresh)
    log = {'바탕': str(starter), '기능 · 기록': str(source), '대화': {k: {'걸음': len(r['steps']), '도구': sum(len(s['tools']) for s in r['steps']), '끝 답': r['final'][:200]} for k, r in runs.items()},
           '답 기록': len(used), '도구 결과 기록': len(list((folder / KEPT[1]).glob('*.json'))), '새 폴더에서 친 그대로 다시': '같음'}
    B7.write(archive.with_name(archive.stem + '-execution.json'), json.dumps(log, ensure_ascii=False, indent=1) + '\n')
    return archive, log


def completed_skill(starter, source, place):
    """문서 스킬 랩의 완성본 → (ZIP, 확인 기록)."""
    name, starter, source, place = B7.LABS['skill']['name'], Path(starter), Path(source), Path(place)
    files = lambda root: {p.relative_to(root).as_posix(): p.read_bytes() for p in student_files(root, PRIVATE)}
    given, done = files(starter), files(source)
    missing = [n for n in given if n not in done]
    if missing:
        raise RuntimeError(f'{source}: 받은 것이 없어졌습니다 — {missing}')
    theirs = lambda n: n.startswith(SKILL + '/') and not n.startswith(SKILL + '/scripts/')      # 학생이 고치는 것은 스킬의 디자인 · 틀 · 글투뿐이다. 받은 자료와 코드는 실습 랩의 지금 판을 쓴다
    touched = [n for n, data in given.items() if theirs(n) and done[n] != data]
    renewed = [n for n, data in given.items() if not theirs(n) and done[n] != data]
    done |= {n: given[n] for n in renewed}
    hits = private_words(source, starter)
    if hits:
        raise RuntimeError(f'완성본에 남으면 안 되는 글이 있습니다 — {hits}')
    archive = write_zip(place / (name + '-completed.zip'), [(f'{name}/{n}', done[n]) for n in sorted(done, key=lambda n: [x.lower() for x in n.split('/')])])
    with tempfile.TemporaryDirectory(dir=place, prefix='fresh-') as fresh:
        with zipfile.ZipFile(archive) as z:
            z.extractall(fresh)
        folder, made = Path(fresh) / name, {}
        for content in sorted(folder.glob('*.json')):
            if '틀' not in json.loads(content.read_text(encoding='utf-8-sig')):      # 받은 양식을 채운 값(values.json)은 내용 파일이 아니다
                continue
            for kind in ('.pptx', '.xlsx', '.hwpx'):      # 틀마다 만들 수 있는 파일이 다르다 — 맞지 않으면 make.py가 멈춘다
                p = subprocess.run([sys.executable, '-X', 'utf8', f'{SKILL}/scripts/make.py', 'make', content.name, f'_다시{kind}'], cwd=folder, capture_output=True)
                if p.returncode == 0 and (folder / f'_다시{kind}').is_file():
                    made[content.name] = kind
                    break
            else:
                raise RuntimeError(f'{content.name}로 문서를 다시 만들지 못합니다.\n{(p.stdout + p.stderr).decode("utf-8", "replace")[-1500:]}')
    log = {'바탕': str(starter), '가져온 폴더': str(source), '고친 스킬 파일': touched, '녹화 뒤 실습 랩에서 바뀐 것(지금 판으로 넣음)': renewed, '더해진 것': [n for n in done if n not in given], '내용 파일로 다시 만든 문서': made}
    B7.write(archive.with_name(archive.stem + '-execution.json'), json.dumps(log, ensure_ascii=False, indent=1) + '\n')
    return archive, log


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('lab', choices=[*RUNS, 'skill'])
    parser.add_argument('--from', dest='source', type=Path, required=True, help='녹화를 끝까지 돈 랩 폴더(기능과 기록을 가져온다)')
    parser.add_argument('--starter', type=Path, help='바탕이 될 실습 랩 폴더(--dest일 때)')
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', type=Path, help='작업/ 아래 새 폴더')
    where.add_argument('--apply', action='store_true', help='정본 자리(산출물/통합반/실습/07회차/완성본)에 바꿔 끼운다')
    args = parser.parse_args(argv)
    name = B7.LABS[args.lab]['name']
    build = completed_skill if args.lab == 'skill' else lambda *rest: completed(args.lab, *rest)
    if args.dest:
        place = args.dest.resolve()
        if not place.is_relative_to((ROOT / '작업').resolve()) or not args.starter:
            parser.error('--dest는 저장소 작업/ 아래 새 폴더이고, --starter와 함께 씁니다.')
        place.mkdir(parents=True, exist_ok=True)
        archive, log = build(args.starter, args.source, place)
    else:
        work = ROOT / '작업/검사/session7-projects'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work, prefix='completed-') as temp:
            made, log = build(B7.COURSES['통합반']['home'] / '랩' / name, args.source, temp)
            for info in B7.COURSES.values():
                home = info['home'] / '완성본'
                home.mkdir(parents=True, exist_ok=True)
                archive = Path(shutil.copyfile(made, home / made.name))
    print(archive)
    print(json.dumps(log, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
