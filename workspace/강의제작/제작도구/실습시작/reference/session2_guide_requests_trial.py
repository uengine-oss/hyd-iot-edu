"""2회차 설계 랩(06-2)을 가이드의 부탁 글과 명령 그대로 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③. 영상_실습 길 13대로 녹화 전에 이 한 바퀴의
Codex 답 · 터미널 출력 · 결과 화면으로 대본을 쓴다. 실전반 ZIP이면 끝 단계(08)까지 간다. 그래프 랩 판은 session2_graph_guide_requests_trial.py.

강사처럼: 부탁을 보내고(rehearsal_turn.sh — 학생 역 Codex 계정 · 녹화와 같은 모델), 그 사이에 자기 터미널에서 python run.py …를 돌린다(학생 조건).
05단계(키 넣기)는 가이드대로 .env.example을 .env로 복사하고 fill_lab_env.sh로 키 한 줄만 채운다 — 그 뒤의 draft가 수업 모델을 실제로 부른다(유료, 승인 뒤).
판정은 하지 않는다. 턴마다 Codex의 답과 그 턴에 바뀐 랩 파일(부탁 글에 파일 자리를 적지 않으므로 Codex가 규칙 파일의 폴더 짜임대로 제자리에 썼는지 본다),
명령마다 출력과 결과 화면 사본을 남기고, 끝에 기대 답이 원자료에서 따로 센 참값과 뜻이 같은지와 draft마다 첫 줄(질문마다 답할 길이 있나)을 적는다.
사람이 그 기록을 읽고 정한다. 기록 꼴(record.json · turnNN.prompt.txt · turnNN.answer.txt)은 촬영/vscode/흐름html.py가 읽는 꼴이다.

python reference/session2_guide_requests_trial.py <학생 ZIP(ontology-lab)> --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름>
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh와 같다), KEY_FILE(fill_lab_env.sh와 같다)
고를 수 있는 환경 변수: LAB_LLM_MODEL — 주면 05단계에서 시험 폴더 .env의 LLM_MODEL 줄만 그 이름으로 바꾼다(중계의 다른 수업 모델로 시험할 때)
"""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import session2_design_lab as DL      # noqa: E402
import session2_feature_answers as A      # noqa: E402
from session2_project_trials import STUDENT      # noqa: E402

TURN = HERE / 'rehearsal_turn.sh'
FILL = HERE / 'fill_lab_env.sh'
NEW, GO = 'new', 'resume'
# 강사의 길 — (가이드 단계, 할 일). 부탁은 가이드 「정답 보기」의 글 그대로(DL의 같은 이름), 새 대화는 가이드의 note대로.
PATH = [('01', ('run',)), ('03', ('ask', 'EXPECT', NEW)), ('04', ('ask', 'PROGRAM', GO)), ('05', ('key',)), ('06', ('run', 'draft')),
        ('07', ('ask', 'FOURTH', GO)), ('07', ('run', 'draft'))]
UNIT = [('08', ('ask', 'UNIT_EXPECT', GO)), ('08', ('ask', 'UNIT_QUESTION', GO)), ('08', ('run', 'draft'))]
CHECK_AT = {'03': (1, 2, 3), '07': (1, 2, 3, 4), '08': (1, 2, 3, 4, 5)}      # 그 단계 끝에 기대 답을 참값과 견줄 질문
SKIP = ('__pycache__', '.lab_connection.json')


def bash():
    path = Path(os.environ.get('GIT_BASH', 'C:/Program Files/Git/usr/bin/bash.exe'))      # Windows에서 그냥 bash는 WSL로 잡힌다 — Git Bash를 짚는다
    if not path.is_file():
        raise SystemExit(f'{path}: Git Bash가 없습니다 — GIT_BASH 환경 변수로 bash.exe 자리를 줍니다.')
    return str(path)


def unzip(archive, practice):
    practice.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        z.extractall(practice)
    labs = [p for p in practice.iterdir() if p.is_dir()]
    if len(labs) != 1:
        raise SystemExit(f'{archive}: 랩 폴더가 하나가 아닙니다 — {labs}')
    return labs[0]


def snapshot(lab):
    return {p.relative_to(lab).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in lab.rglob('*')
            if p.is_file() and not any(s in p.parts or p.name == s for s in SKIP)}


def changed(before, after):
    return sorted(f'{k} — ' + ('생김' if k not in before else '지워짐' if k not in after else '바뀜') for k in set(before) | set(after) if before.get(k) != after.get(k))


def send(lab, out, n, text, mode):
    prompt = out / f'turn{n:02d}.prompt.txt'
    prompt.write_text(text, encoding='utf-8')
    run = subprocess.run([bash(), str(TURN), str(lab), str(prompt), mode], capture_output=True)
    answer, log = run.stdout.decode('utf-8', 'replace'), run.stderr.decode('utf-8', 'replace')
    (out / f'turn{n:02d}.answer.txt').write_text(answer, encoding='utf-8')
    if run.returncode:
        raise SystemExit(f'턴 {n}: rehearsal_turn.sh 끝 코드 {run.returncode}\n{log[-1500:]}')
    return answer, [line for line in log.splitlines() if line.startswith(('[모델]', '[추론]', '[토큰]'))]


def run_lab(lab, *args):
    """학생 조건으로 python run.py … — 끝 코드는 기록만 한다(멈춤도 강사가 보는 결과다)."""
    run = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, capture_output=True, env=os.environ | STUDENT)
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def expected_rows(lab):
    """expected.csv → {(질문 번호, 물을 값): 정렬한 답 줄들(값마다 norm)} — # 줄은 설명. 머리 줄이 다르면 {'머리 줄이 다름': 머리 줄}."""
    text = (lab / 'app/features/expected.csv').read_text(encoding='utf-8-sig')
    lines = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith('#')]
    reader = csv.reader(io.StringIO('\n'.join(lines)))
    header = next(reader, [])
    if [h.strip() for h in header[:3]] != ['번호', '물을_값', '답']:
        return {'머리 줄이 다름': header}
    out = {}
    for row in reader:
        if len(row) < 3 or not row[0].strip():
            continue
        number = re.sub(r'\D', '', row[0])
        key = (int(number) if number else row[0], row[1].strip())
        out.setdefault(key, []).append(tuple(sorted(A.norm(v) for v in row[2].split('|'))))
    return {k: sorted(v) for k, v in out.items()}


def compare(got, truth, numbers):
    """{'질문 · 값': {참값 줄, 적은 줄, 뜻이 같음}} — 참값에 없는 질문 · 값을 적었으면 그 몫도 따로 적는다."""
    if '머리 줄이 다름' in got:
        return got
    keys = sorted(k for k in truth if k[0] in numbers)
    out = {f'{k[0]} · {k[1]}': {'참값 줄': len(truth[k]), '적은 줄': len(got.get(k, [])), '뜻이 같음': got.get(k) == truth[k]} for k in keys}
    extra = sorted(str(k) for k in got if k not in truth or k[0] not in numbers)
    if extra:
        out['참값에 없는 질문 · 값'] = extra
    return out


def lead_of(output):
    """draft 출력의 결론 줄 — 받아 둔 답을 썼는지 알리는 줄 다음의 첫 줄."""
    lines = [line for line in output.splitlines() if line.strip()]
    return next((line for line in lines if not line.startswith(('같은 요청의 응답 기록', '수업 모델에 요청을 보냅니다', '응답 기록을 남겼습니다'))), '')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    args = parser.parse_args()
    out, practice = args.out.resolve(), args.practice.resolve()
    if out.exists() or practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    if not os.environ.get('KEY_FILE'):
        raise SystemExit('KEY_FILE이 없습니다 — 05단계에서 .env의 키 한 줄을 채울 파일(fill_lab_env.sh와 같다)을 줍니다.')
    practical = any('/data/new_unit/' in n for n in zipfile.ZipFile(args.zip).namelist())
    out.mkdir(parents=True)
    lab = unzip(args.zip, practice)
    truth = {False: A.truth(False), True: A.truth(True)}
    record, summary, n, k = [], {'과정': '실전반' if practical else '통합반', '제자리': {}, '기대 답': {}, 'draft': []}, 0, 0
    for step, item in PATH + (UNIT if practical else []):
        if item[0] == 'ask':
            _, name, mode = item
            n += 1
            before = snapshot(lab)
            answer, model = send(lab, out, n, getattr(DL, name)['text'], mode)
            moved = changed(before, snapshot(lab))
            record.append({'단계': step, '부탁': name, '대화': mode, '바뀐 랩 파일': moved, '답 앞부분': answer[:600], '모델': model})
            summary['제자리'][f'{step} {name}'] = moved
        elif item[0] == 'key':
            shutil.copy(lab / '.env.example', lab / '.env')
            fill = subprocess.run([bash(), str(FILL), str(lab)], capture_output=True)
            note = (fill.stdout + fill.stderr).decode('utf-8', 'replace').strip()
            if fill.returncode:
                raise SystemExit(f'05단계: fill_lab_env.sh 끝 코드 {fill.returncode} — {note}')
            model = os.environ.get('LAB_LLM_MODEL', '').strip()
            if model:      # 시험만 다른 수업 모델로 — 학생이 받는 .env.example의 모델 이름은 그대로 둔다
                env = (lab / '.env').read_text(encoding='utf-8')
                if len(re.findall(r'(?m)^LLM_MODEL=.*$', env)) != 1:
                    raise SystemExit('05단계: .env에 LLM_MODEL= 줄이 하나가 아닙니다 — LAB_LLM_MODEL로 바꿀 줄을 찾지 못했습니다.')
                (lab / '.env').write_bytes(re.sub(r'(?m)^LLM_MODEL=.*$', f'LLM_MODEL={model}', env).encode('utf-8'))
                note += f' · 시험 모델 LLM_MODEL={model}(LAB_LLM_MODEL)'
            summary['수업 모델 이름'] = model or '(.env.example 그대로)'
            record.append({'단계': step, '키': note})
        else:
            k += 1
            code, output = run_lab(lab, *item[1:])
            for name in ('result.html', 'draft_request.md'):
                if (lab / 'output' / name).is_file():
                    shutil.copy(lab / 'output' / name, out / f'run{k:02d}_{name}')
            record.append({'단계': step, '명령': ' '.join(['python run.py', *item[1:]]), '끝 코드': code, '출력': output.splitlines()[:60]})
            if item[1:] == ('draft',):
                summary['draft'].append({'단계': step, '끝 코드': code, '첫 줄': lead_of(output)})
        if step in CHECK_AT and (step, item) == [x for x in PATH + UNIT if x[0] == step][-1]:
            numbers = CHECK_AT[step]
            summary['기대 답'][step] = compare(expected_rows(lab), truth[step == '08'], numbers)
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for path in sorted((lab / 'app/features').glob('*')):
        if path.is_file():
            (out / f'마지막_{path.name}').write_text(path.read_text(encoding='utf-8-sig'), encoding='utf-8')
    sent = [json.loads(p.read_text(encoding='utf-8')) for p in sorted((lab / 'output/model_responses').glob('*.json'))]
    summary['수업 모델'] = {'부른 수': sum(1 for d in sent if d.get('method') == '모델 서버'), '토큰': [d.get('usage', {}) and d['usage'].get('total_tokens') for d in sent]}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
