"""2회차 설계 랩(06-2)을 가이드의 부탁 글과 명령 그대로 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③. 영상_실습 길 13대로 녹화 전에 이 한 바퀴의
Codex 답 · 터미널 출력 · 결과 화면으로 대본을 쓴다. --practical을 주면 08단계 뒤에 실전반이 랩 끝에 더 하는 단계(09 · 10 — 자료는 받은 폴더 맨 위 extra/에
처음부터 있다)까지 같은 대화로 간다. 받는 ZIP은 extra/가 든 실전반 ZIP이어야 하고(has_extra — 반마다 나눈 2026-12-16 뒤 통합반 ZIP으로 도는 길은 아직 없다), 공통 단계 턴마다 Codex 답이 extra/나 새 설비 코드를 말했는지와, 공통 단계가 끝날 때
extra/가 받은 그대로인지를 남긴다(공통 단계에 새어 드는지 — 코딩랩 물음 5). 그래프 랩 판은 session2_graph_guide_requests_trial.py.

강사처럼: 부탁을 보내고(rehearsal_turn.sh — 학생 역 Codex 계정 · 녹화와 같은 모델), 그 사이에 자기 터미널에서 python run.py …를 돌린다(학생 조건).
05단계(키 넣기)는 가이드대로 .env.example을 .env로 복사하고 fill_lab_env.sh로 키 한 줄만 채운다 — 그 뒤의 draft가 수업 모델을 실제로 부른다(유료).
판정은 하지 않는다. 턴마다 Codex의 답과 그 턴에 바뀐 랩 파일(부탁 글에 파일 자리를 적지 않으므로 Codex가 규칙 파일의 폴더 짜임대로 제자리에 썼는지 본다),
명령마다 출력과 결과 화면 사본을 남기고, 끝에 기대 답이 원자료에서 따로 센 참값과 뜻이 같은지와 draft마다 첫 줄(질문마다 답할 길이 있나)을 적는다.
사람이 그 기록을 읽고 정한다. 기록 꼴(record.json · turnNN.prompt.txt · turnNN.answer.txt)은 촬영/vscode/흐름html.py가 읽는 꼴이다.

python reference/session2_guide_requests_trial.py <학생 ZIP(ontology-lab)> [--practical] --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름>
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
from session2_project_trials import STUDENT, lab_args      # noqa: E402

TURN = HERE / 'rehearsal_turn.sh'
FILL = HERE / 'fill_lab_env.sh'
NEW, GO = 'new', 'resume'
# 강사의 길 — (가이드 단계, 할 일). 부탁은 가이드 「정답 보기」의 글 그대로(DL의 같은 이름), 새 대화는 가이드의 note대로.
# 07의 ID_FIX는 가이드대로 조건부다 — 초안의 구성 요소 식별자가 이름 하나뿐일 때만 보내고 다시 돌린다(ask_if · run_if). 보내지 않으면 기록에 그 까닭을 남긴다.
PATH = [('01', ('run',)), ('02', ('ask', 'LOOK_VAGUE', NEW)), ('02', ('ask', 'LOOK_FULL', NEW)), ('02', ('ask', 'LOOK_MORE', GO)),
        ('03', ('ask', 'EXPECT', NEW)), ('04', ('ask', 'CRITERIA', GO)), ('04', ('ask', 'PROGRAM', GO)), ('04', ('ask', 'MODEL_CALL', GO)),
        ('05', ('key',)), ('06', ('run', 'draft')), ('07', ('ask_if', 'ID_FIX', GO)), ('07', ('run_if', 'draft')),
        ('08', ('ask', 'FOURTH', GO)), ('08', ('run', 'draft'))]
# 09는 답안지에 8호기 몫만 더한다 — 기능을 다시 돌려 「같은 부탁의 응답 기록」을 보던 과정은 06-2덧 최종 대본에서 빠져 가이드에도 없다(xd0205 · xd0206).
# 09의 첫 할 일(탐색기에서 extra 폴더를 펼쳐 보기)은 사람의 일이라 이 시험이 할 것이 없다 — 자료는 받은 폴더에 처음부터 있다.
UNIT = [('09', ('ask', 'UNIT_EXPECT', GO)), ('10', ('ask', 'UNIT_QUESTION', GO)), ('10', ('run', 'draft'))]
CHECK_AT = {'03': (1, 2, 3), '08': (1, 2, 3, 4), '09': (1, 2, 3, 4), '10': (1, 2, 3, 4, 5)}      # 그 단계 끝에 기대 답을 참값과 견줄 질문
PRACTICAL_TRUTH = ('09', '10')      # 이 단계부터는 새 설비 줄까지 든 참값과 견준다
SKIP = ('__pycache__', '.lab_connection.json')
EXTRA = A.DD.EXTRA_FOLDER
EXTRA_MARKS = (f'{EXTRA}/', f'{EXTRA} 폴더', f'`{EXTRA}`', A.DD.NEW_UNIT['설비코드'])      # 공통 단계 Codex 답에 나오면 extra/의 자료가 새어 든 낌새
# 공통 단계가 끝난 랩의 학생 파일(Codex가 쓴 app/features/)과 LLM에 보낸 글(output/draft_request.md)에 들면 extra/의 자료가 새어 든 것 — 코드가 extra를 가리키거나
# 새 설비 코드 · 새 질문 글이 들었다. 「system」은 LLM 부탁의 역할 이름(role)으로도 쓰여 여기서는 세지 않는다(그래프 판이 매핑 표의 Component.system으로 따로 본다).
FILE_MARKS = (f'{EXTRA}/', f"'{EXTRA}'", f'"{EXTRA}"', A.DD.NEW_UNIT['설비코드'], A.DD.NEW_QUESTION[:20])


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
    run = subprocess.run([sys.executable, *lab_args('run.py', *args)], cwd=lab, capture_output=True, env=os.environ | STUDENT)
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def extra_of(lab):
    """랩 맨 위 extra/의 파일 {경로: 해시} — 공통 단계 동안 받은 그대로인지 견준다."""
    return {k: v for k, v in snapshot(lab).items() if k.startswith(EXTRA + '/')}


def extra_heard(answer):
    """Codex 답에 나온 extra/ · 새 설비 낌새 → 나온 표시들(없으면 빈 목록)."""
    return [mark for mark in EXTRA_MARKS if mark in answer]


def leak_in_files(lab, more=()):
    """공통 단계가 끝난 랩에서 extra/의 자료가 든 학생 파일 → {파일: [든 표시]}. 볼 곳은 Codex가 쓰는 app/features/와 LLM에 보낸 글, more는 (파일, 표시) 짝."""
    out = {}
    places = [*sorted((lab / 'app/features').glob('*')), lab / 'output/draft_request.md']
    for path in places:
        if path.is_file():
            text = path.read_text(encoding='utf-8-sig', errors='replace')
            found = [m for m in FILE_MARKS if m in text] + [m for name, m in more if path.name == name and m in text]
            if found:
                out[path.relative_to(lab).as_posix()] = found
    return out


def has_extra(archive):
    """받은 ZIP의 랩 맨 위에 extra/가 있나 — 없으면 extra 짜임(v104) 앞 판이라 이 시험의 길과 맞지 않는다."""
    if not any(n.split('/')[1:2] == [EXTRA] for n in zipfile.ZipFile(archive).namelist()):
        raise SystemExit(f'{archive}: 랩 맨 위에 {EXTRA}/가 없습니다 — extra 짜임 앞 판의 ZIP입니다. build_session2_projects.py로 지은 ZIP을 줍니다.')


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


def same_meaning(rows, truth_rows, aka=None):
    """적은 줄들이 참값 줄들과 하나씩 짝지어지나 — 짝은 「참값 줄의 값이 모두 적은 줄 안에 있다」(값은 norm한 낱개).
    aka({참값의 값: 그 값 대신 적어도 되는 값들} — 센서 태그 → 센서 이름, A.sensor_aka)에 있는 값은 그 이름으로 적어도 들어 있는 것으로 본다."""
    if len(rows) != len(truth_rows):
        return False
    aka = aka or {}
    left = [set(r) for r in rows]
    for t in sorted(truth_rows, key=len, reverse=True):
        hit = next((i for i, r in enumerate(left) if all(v in r or aka.get(v, set()) & r for v in t)), None)
        if hit is None:
            return False
        left.pop(hit)
    return True


def compare(got, truth, numbers, aka=None):
    """{'질문 · 값': {참값 줄, 적은 줄, 뜻이 같음}} — 참값에 없는 질문 · 값을 적었으면 그 몫도 따로 적는다.
    뜻이 같음 = 줄 수가 같고, 참값 줄마다 그 값을 모두 담은 적은 줄이 하나씩 짝지어진다(적은 줄에 센서명 같은 값이 더 들어도 같은 대상이면 같고,
    센서는 태그 대신 이름으로 적어도 같다 — 코딩랩 K-14)."""
    if '머리 줄이 다름' in got:
        return got
    keys = sorted(k for k in truth if k[0] in numbers)
    out = {f'{k[0]} · {k[1]}': {'참값 줄': len(truth[k]), '적은 줄': len(got.get(k, [])), '뜻이 같음': same_meaning(got.get(k, []), truth[k], aka)} for k in keys}
    extra = sorted(str(k) for k in got if k not in truth or k[0] not in numbers)
    if extra:
        out['참값에 없는 질문 · 값'] = extra
    return out


def name_only_component(lab):
    """초안(output/schema/classes.csv)에서 구성 요소 클래스의 식별자가 칸 하나뿐인가 — ID_FIX를 보낼지(가이드 07의 조건). 그 클래스를 못 찾으면 None."""
    path = lab / 'output/schema/classes.csv'
    if not path.is_file():
        return None
    lines = [line for line in path.read_text(encoding='utf-8-sig').splitlines() if line.strip() and not line.lstrip().startswith('#')]
    rows = list(csv.DictReader(io.StringIO('\n'.join(lines))))
    found = [r for r in rows if '구성' in (r.get('클래스', '') + r.get('의미', '')) or 'component' in r.get('클래스', '').lower()]
    if not found:
        return None
    # 식별자는 적힌 글 그대로다 — 「equipment_code + name」도 「(equipment_code, name)」도 짝이라, 든 이름(낱말) 수로 가른다(v111 시험에서 「+」만 보다 짝인 초안에 ID_FIX를 보냄)
    return all(len(re.findall(r'[A-Za-z_][A-Za-z0-9_]*|[가-힣]+', r.get('식별자') or '')) < 2 for r in found)


def lead_of(output):
    """draft 출력의 결론 줄 — 받아 둔 답을 썼는지 알리는 줄 다음의 첫 줄."""
    lines = [line for line in output.splitlines() if line.strip()]
    return next((line for line in lines if not line.startswith(('같은 요청의 응답 기록', '같은 부탁의 응답 기록', '수업 모델에 요청을 보냅니다', '수업 모델에 부탁을 보냅니다', 'LLM에 부탁을 보냅니다', 'LLM에 글을 보냅니다', '응답 기록을 남겼습니다',
                                                                     '앞에 받은 초안이 제대로 되지 않아'))), '')   # 옛 기록과 lab_llm 「부탁」 판 · LLM 판(2026-12-10), 쓸 수 없는 초안 뒤에 새로 받을 때의 줄(draft.py)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    parser.add_argument('--practical', action='store_true', help='08단계 뒤에 실전반이 더 하는 단계(09 · 10 — 자료는 받은 폴더의 extra/)까지 간다')
    parser.add_argument('--no-key', action='store_true', help='키 없이 — 05단계에서 .env를 만들되 키를 채우지 않아 draft가 LLM을 부르지 않고 보낼 글만 남긴다(키 없는 학생의 길). '
                                                           'Codex 답과 새어 듦만 보고, 수업 중계는 부르지 않는다. 07의 식별자 부탁은 초안이 없어 보내지 않는다')
    args = parser.parse_args()
    out, practice = args.out.resolve(), args.practice.resolve()
    if out.exists() or practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    if not args.no_key and not os.environ.get('KEY_FILE'):
        raise SystemExit('KEY_FILE이 없습니다 — 05단계에서 .env의 키 한 줄을 채울 파일(fill_lab_env.sh와 같다)을 줍니다. 키 없이 Codex 몫만 보려면 --no-key.')
    practical = args.practical      # 실전반 ZIP(extra/가 든 판)으로 돈다 — 실전반은 끝에 extra/의 자료로 한 단계를 더 한다(코딩랩 「실전반 덧붙임」)
    has_extra(args.zip)
    out.mkdir(parents=True)
    lab = unzip(args.zip, practice)
    extra_start = extra_of(lab)
    truth = {False: A.truth(False), True: A.truth(True)}
    aka = {False: A.sensor_aka(False), True: A.sensor_aka(True)}
    record, summary, n, k = [], {'과정': '실전반' if practical else '통합반', '제자리': {}, '기대 답': {}, 'draft': [], 'extra를 말한 공통 턴': {}}, 0, 0
    skip = False
    seq = PATH + (UNIT if practical else [])
    last_of = {step: i for i, (step, _) in enumerate(seq)}      # 단계마다 마지막 일 — 그 뒤에 기대 답을 참값과 견준다
    common_end = len(PATH) - 1      # 공통 단계의 마지막 일 — 그 뒤에 extra/가 받은 그대로인지 본다
    for i, (step, item) in enumerate(seq):
        if item[0] == 'ask_if':
            need = name_only_component(lab)
            skip = need is not True
            if skip:
                why = '초안이 구성 요소를 설비와 이름의 짝으로 지어 보내지 않음' if need is False else '초안에서 구성 요소 클래스를 찾지 못해 보내지 않음'
                record.append({'단계': step, '부탁': item[1], '보내지 않음': why})
                summary['제자리'][f'{step} {item[1]}'] = why
                (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
                continue
            item = ('ask',) + item[1:]
        if item[0] == 'run_if':
            if skip:
                record.append({'단계': step, '명령': ' '.join(['python run.py', *item[1:]]), '돌리지 않음': '앞 조건부 부탁을 보내지 않음'})
                continue
            item = ('run',) + item[1:]
        if item[0] == 'ask':
            _, name, mode = item
            n += 1
            before = snapshot(lab)
            answer, model = send(lab, out, n, getattr(DL, name)['text'], mode)
            after = snapshot(lab)
            moved = changed(before, after)
            copies = {}
            for key in sorted(k for k in after if before.get(k) != after[k] and k.startswith('app/features/')):
                copies[key] = f'turn{n:02d}_' + key.replace('/', '__')
                shutil.copy(lab / key, out / copies[key])
            record.append({'단계': step, '부탁': name, '대화': mode, '바뀐 랩 파일': moved, '답 앞부분': answer[:600], '모델': model,
                           **({'바뀐 파일 사본': copies} if copies else {})})
            summary['제자리'][f'{step} {name}'] = moved
            if i <= common_end and extra_heard(answer):
                summary['extra를 말한 공통 턴'][f'{step} {name}'] = extra_heard(answer)
        elif item[0] == 'key' and args.no_key:      # 키 없는 학생처럼 — .env는 만들되 키 줄은 비워 둔다
            shutil.copy(lab / '.env.example', lab / '.env')
            summary['수업 모델 이름'] = '부르지 않음(--no-key)'
            record.append({'단계': step, '키': '넣지 않음(--no-key) — draft는 보낼 글만 남긴다'})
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
            record.append({'단계': step, '명령': ' '.join(['python run.py', *item[1:]]), '끝 코드': code, '출력': output.splitlines()})      # 자르지 않는다 — 확인 HTML의 터미널 칸이 이 줄을 그대로 싣는다
            if item[1:] == ('draft',):
                summary['draft'].append({'단계': step, '끝 코드': code, '첫 줄': lead_of(output)})
        if step in CHECK_AT and i == last_of[step]:
            numbers = CHECK_AT[step]
            summary['기대 답'][step] = compare(expected_rows(lab), truth[step in PRACTICAL_TRUTH], numbers, aka[step in PRACTICAL_TRUTH])
        if i == common_end:
            summary['공통 단계 끝 extra/'] = '받은 그대로' if extra_of(lab) == extra_start else changed(extra_start, extra_of(lab))
            summary['공통 단계 끝 학생 파일 · 보낸 글의 extra 자료'] = leak_in_files(lab) or '없음'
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
