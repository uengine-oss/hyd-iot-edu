"""통합 5회차 VS Code 랩을 실습 흐름의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③(가이드 부탁 그대로). 유료(Codex 한도 · 수업 모델).

언제: 최종 HTML(단계마다 시험 때 찍은 화면 위 · 대본 아래 — 영상_실습 길 13)에 실을 답을 받는 시험 한 바퀴에서 랩마다 한 번. 같은 판에서 다시 돌리지 않는다.
      수업 모델을 부르므로 견적을 승인받은 뒤에만 돌린다(공통 C-5). VS Code 1(cause) · VS Code 2(handover)마다 --course 실전반 --addon <덧붙임 ZIP>을 주면
      바탕 길을 끝낸 같은 폴더 · 같은 Codex 대화에서 그 절의 「실전반 덧붙임」 길(PRACTICAL)을 잇는다 — 실전반은 통합반과 같은 실습 ZIP으로 시작해 덧붙임 단계에서
      덧붙임 ZIP을 풀어 넣기 때문이다(코딩랩 K-10 · 영상 「실전반 덧붙임은 통합반 녹화가 끝난 상태에서 이어」). 그래서 실전반 한 바퀴의 앞부분이 통합반 한 바퀴다.
사용(저장소 루트에서, PYTHONUTF8=1):
  <py> reference/session5_guide_requests_trial.py cause|handover [--course 실전반 --addon <덧붙임 ZIP>] --zip <학생 ZIP> --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름>
  <py> reference/session5_guide_requests_trial.py cause|handover [--course 실전반] --plan     — 보낼 부탁과 칠 명령의 차례만 찍고 끝낸다(Codex · 수업 모델 · Docker를 쓰지 않는다)
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh와 같다 — 계정과 모델은 코딩랩 길 6),
                  KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다. 수업 모델을 부르는 첫 명령 앞에 .env를 채운다), Docker Desktop(랩 DB).

부탁 글의 정본은 실습 흐름(`구성/통합반/05회차/실습흐름.md`) 한 곳이다. 그 실습 절의 단계(「### N.」)마다 「> 「…」」 줄을 차례로 읽어 글자 그대로 보내고, 사본을 두지 않는다.
강사가 결과를 보고 붙여 쓰는 부탁(「…」나 「붙인다)」가 든 글 — 두 랩의 10단계 · VS Code 1 실전반 둘째)은 보내지 않고 기록에 「강사가 채울 부탁」으로 남긴다. 10단계는 결론이 맞는 답과
어긋날 때만 하는 단계라, 사람이 이 기록을 읽고 정한다. 흐름의 그 절에서 길(PATHS)에 넣지 않은 부탁이 있으면 멈춘다(흐름이 바뀌었는데 길을 맞추지 않은 때).
강사처럼: 학생 ZIP을 연습 폴더에 풀고, 부탁을 보내고(rehearsal_turn.sh), 수업 모델과 랩 DB를 쓰는 실행은 Codex가 아니라 학생 터미널(이 도구)이 한다(규칙 파일).
VS Code 1 11단계 도구 빼기는 6단계 부탁 뒤 app/features/tools.py에 새로 생긴 공개 함수(값 도구)를 뺀다 — 이름은 Codex가 짓기 때문이다. 새로 생긴 함수가 하나가 아니면 멈춘다.
학생 터미널의 명령(python run.py …)이 실패하면 그 기록을 남기고 멈춘다(이어 보내면 Codex 한도만 쓴다). 판정은 하지 않는다 — 턴마다 Codex의 답 · 바뀐 파일 · 명령 출력 · 결과 화면 사본을 record.json에(흐름html.py --대본이 읽는 꼴), 끝에 제자리 · 기능에 박힌 이 자료의 값 ·
경보마다 결론과 멈춘 까닭 · 토큰을 summary.json에 남긴다. 사람이 이 기록을 읽고 정한다(코딩랩 K-14 — 결과의 뜻으로). 끝나면 .env와 랩 DB 컨테이너를 지운다.
"""
from pathlib import Path
import argparse
import ast
import hashlib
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
from rehearsal_order import git_bash, student_env      # noqa: E402

FLOW = HERE.parents[1] / '구성/통합반/05회차/실습흐름.md'
TURN = HERE / 'rehearsal_turn.sh'
NEW, GO = 'new', 'resume'
VALUE_TOOL = '<값 도구>'       # 6단계 부탁 뒤에 새로 생긴 공개 함수 이름으로 바뀐다
# 강사의 길 — (흐름의 단계 번호, 할 일). ('ask', n, 대화) = 그 단계의 n째 부탁 글, ('run', …) = 학생 터미널의 python run.py …, ('env',) = 키 한 줄 넣기
CAUSE = [('02', ('env',)), ('02', ('run', 'load')),
         ('03', ('ask', 1, NEW)), ('03', ('ask', 2, GO)), ('04', ('ask', 1, GO)), ('05', ('ask', 1, GO)),
         ('06', ('ask', 1, GO)), ('06', ('run', 'tools')),
         ('07', ('ask', 1, GO)), ('07', ('ask', 2, GO)), ('07', ('ask', 3, GO)),
         ('08', ('run', 'agent', 'all')), ('09', ('ask', 1, GO)), ('10', ('ask', 1, GO)),
         ('11', ('run', 'agent', '1', '--without', VALUE_TOOL)),
         ('12', ('run', 'agent', '--asset', 'HYD-01', '--at', '2026-11-24T02:00:00+09:00'))]      # 경보도 값 기록도 없는 새벽 — 무엇이 나올지 정하지 않는다
HANDOVER = [('02', ('env',)), ('02', ('run', 'load')),
            ('03', ('ask', 1, NEW)), ('04', ('ask', 1, GO)), ('04', ('ask', 2, GO)), ('05', ('ask', 1, GO)),
            ('06', ('ask', 1, GO)), ('06', ('run', 'tools')), ('07', ('ask', 1, GO)),
            ('08', ('ask', 1, GO)), ('08', ('ask', 2, GO)), ('08', ('ask', 3, GO)),
            ('09', ('run', 'agent', 'all')), ('10', ('ask', 1, GO))]
# 랩 → (흐름의 절 머리, 랩 폴더 이름, 길, 값 도구가 새로 생기는 단계 — 그 단계 뒤 새 공개 함수를 VALUE_TOOL 자리에 넣는다. 없으면 None)
PATHS = {'cause': ('## 3. VS Code 1', 'cause-agent-lab', CAUSE, '06'),
         'handover': ('## 5. VS Code 2', 'handover-agent-lab', HANDOVER, None)}
# 실전반 덧붙임 — 바탕 길 뒤에 같은 폴더 · 같은 대화로 잇는다. ('addon',) = 덧붙임 ZIP을 실습 ZIP을 풀었던 자리에 풀어 넣기(학생이 하는 그대로)
ADD = '실전반 덧붙임'
PRACTICAL = {'cause': [(ADD, ('addon',)), (ADD, ('run', 'add-unit')), (ADD, ('ask', 1, GO)), (ADD, ('run', 'agent', '6')), (ADD, ('ask', 2, GO))],      # 6 = 8호기 경보
             'handover': [(ADD, ('addon',)), (ADD, ('ask', 1, GO)), (ADD, ('ask', 2, GO)), (ADD, ('ask', 3, GO)), (ADD, ('run', 'agent', '4'))]}      # 4 = 오늘 밤 경보
# 기능에 이 자료의 값이 박혔는지 — 다른 설비 · 다른 경보에 그대로 가져가지 못하는 꼴(코딩랩 K-3, 흐름 VS Code 1 6단계 「기준 숫자는 코드에 적지 말고」)
BAKED = {'설비 번호': r"['\"]HYD-\d+['\"]", '값 이름': r"['\"](?:CE|VS1|TS1|TS4)['\"]", '기준 숫자 70': r'(?<![\d.])70(?:\.0)?(?![\d.])',
         'SOP 번호': r'SOP-[A-Z]+-\d+'}
ASK = re.compile(r'^> 「(.+)」\s*$')


def asks_of(section):
    """실습 흐름에서 그 실습 절의 부탁 글 → {단계(두 자리 번호 또는 「실전반 덧붙임」): [부탁 글, …]}. 절이나 부탁이 없으면 그 자리를 대며 멈춘다."""
    lines = FLOW.read_text(encoding='utf-8').splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith(section)), None)
    if start is None:
        raise SystemExit(f'{FLOW}: 「{section}」 절이 없습니다.')
    asks, step = {}, None
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if line.startswith('## '):
            break
        head = re.match(r'^### (\d+)\. ', line)
        if head:
            step = f'{int(head.group(1)):02d}'
        elif line.startswith('### '):
            step = line[4:].split(' — ')[0].strip()
        m = ASK.match(line)
        if m:
            if step is None:
                raise SystemExit(f'{FLOW}:{i + 1}: 단계 머리(### N.) 앞에 부탁 글이 있습니다.')
            asks.setdefault(step, []).append(m.group(1))
    if not asks:
        raise SystemExit(f'{FLOW}: 「{section}」 절에 부탁 글(> 「…」)이 없습니다.')
    return asks


def needs_instructor(text):
    """강사가 결과를 보고 붙여 쓰는 부탁인가(「맞는 답은 '…'인데」 · 「(결과를 붙인다)」)."""
    return '…' in text or '붙인다)' in text


def plan(name, course='통합반'):
    """그 랩의 길 → (랩 폴더 이름, [(단계, 할 일)]). 부탁은 흐름에서 읽은 글로 바꾸고, 강사가 채울 부탁은 'fill'로 가른다."""
    section, folder, path, _ = PATHS[name]
    path = path + (PRACTICAL[name] if course == '실전반' else [])
    asks = asks_of(section)
    items = []
    for step, item in path:
        if item[0] == 'ask':
            got = asks.get(step, [])
            if len(got) < item[1]:
                raise SystemExit(f'{FLOW}: {section} {step}단계에 {item[1]}째 부탁 글이 없습니다(있는 수 {len(got)}).')
            text = got[item[1] - 1]
            items.append((step, ('fill' if needs_instructor(text) else 'ask', text, item[2])))
        else:
            items.append((step, item))
    used = {(s, i[1]) for s, i in path if i[0] == 'ask'}
    left = [(s, k + 1) for s, texts in asks.items() for k in range(len(texts)) if (s.isdigit() or course == '실전반') and (s, k + 1) not in used]
    if left:
        raise SystemExit(f'{FLOW}: {section}의 부탁 글 가운데 길에 넣지 않은 것이 있습니다 — {left} (PATHS를 흐름에 맞춘다)')
    return folder, items


def send(lab, out, n, text, mode):
    prompt = out / f'turn{n:02d}.prompt.txt'
    prompt.write_text(text, encoding='utf-8', newline='')
    run = subprocess.run([git_bash(), str(TURN), str(lab), str(prompt), mode], capture_output=True)
    answer, log = run.stdout.decode('utf-8', 'replace'), run.stderr.decode('utf-8', 'replace')
    (out / f'turn{n:02d}.answer.txt').write_text(answer, encoding='utf-8', newline='')
    if run.returncode:
        raise SystemExit(f'턴 {n}: rehearsal_turn.sh 끝 코드 {run.returncode}\n{log[-1500:]}')
    return answer, log


def command(lab, *args):
    run = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, capture_output=True, env=student_env())
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def files(lab):
    """랩 폴더의 파일 → 바이트 해시(실행 결과 output/ · 파이썬 캐시 · .env · 랩 DB 연결 파일은 뺀다) — 부탁마다 어디를 바꿨는지 보려고."""
    skip = {'output', '__pycache__'}
    return {p.relative_to(lab).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in lab.rglob('*')
            if p.is_file() and not set(p.relative_to(lab).parts) & skip and p.name not in ('.env', '.lab_connection.json')}


def public_functions(lab):
    """app/features/tools.py의 공개 함수 이름(배관이 도구로 쓰는 것 — 밑줄로 시작하지 않는 맨 위 def)."""
    path = lab / 'app/features/tools.py'
    if not path.is_file():
        return set()
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith('_')}


def fill_env(lab):
    key = os.environ.get('KEY_FILE')
    if not key:
        raise SystemExit('KEY_FILE이 없습니다 — LLM_API_KEY= 줄이 든 저장소 밖 파일을 KEY_FILE로 줍니다.')
    if not (lab / '.env').exists():
        shutil.copyfile(lab / '.env.example', lab / '.env')
    subprocess.run([git_bash(), str(HERE / 'fill_lab_env.sh'), str(lab)], check=True, env=dict(os.environ, KEY_FILE=key))


def baked(lab):
    found = {}
    for p in (lab / 'app/features/tools.py', lab / 'app/features/instructions.md'):
        if not p.is_file():
            continue
        text = p.read_text(encoding='utf-8', errors='replace')
        hits = {name: sorted(set(re.findall(pat, text))) for name, pat in BAKED.items()}
        hits = {k: v for k, v in hits.items() if v}
        if hits:
            found[p.name] = hits
    return found


def runs(lab):
    """경보마다 마지막 실행 기록 → 멈춘 까닭 · 결론 · 합계(모델 · 도구 수, 토큰 — 생각 몫 포함, 초) · 걸음마다 도구와 상태."""
    out = {}
    for p in sorted((lab / 'output/trace').glob('*.json')):
        t = json.loads(p.read_text(encoding='utf-8'))
        out[p.stem] = {'멈춘 까닭': t['stopped'], '결론': t['final_answer'], '합계': t['totals'],
                       '걸음': [[f'{r["tool"]} → {r["status"]}' for r in s.get('tool_runs', [])] for s in t['steps']]}
    return out


def show_plan(items):
    for step, item in items:
        if item[0] in ('ask', 'fill'):
            print(f'{step} {"부탁" if item[0] == "ask" else "강사가 채울 부탁(보내지 않음)"} [{item[2]}] {item[1][:70]}…')
        elif item[0] == 'env':
            print(f'{step} 키 한 줄 넣기(.env)')
        elif item[0] == 'addon':
            print(f'{step} 실전반 덧붙임 ZIP을 실습 ZIP을 풀었던 자리에 풀어 넣기')
        else:
            print(f'{step} python run.py {" ".join(item[1:])}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=sorted(PATHS))
    parser.add_argument('--course', choices=('통합반', '실전반'), default='통합반')
    parser.add_argument('--plan', action='store_true', help='차례만 찍는다(아무것도 부르지 않는다)')
    parser.add_argument('--zip', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--practice', type=Path)
    parser.add_argument('--addon', type=Path, help='실전반 덧붙임 ZIP(--course 실전반일 때)')
    args = parser.parse_args()
    folder, items = plan(args.lab, args.course)
    if args.plan:
        show_plan(items)
        return 0
    if not (args.zip and args.out and args.practice):
        raise SystemExit('--zip · --out · --practice를 줍니다(차례만 볼 때는 --plan).')
    out, practice = args.out.resolve(), args.practice.resolve()
    if out.exists() or practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    if not args.zip.is_file() or args.zip.stem != folder:
        raise SystemExit(f'{args.zip}: {folder}.zip이 아닙니다.')
    if (args.course == '실전반') != bool(args.addon) or (args.addon and (not args.addon.is_file() or not args.addon.stem.startswith(folder + '_'))):
        raise SystemExit(f'실전반은 --addon <{folder}_실전반덧붙임.zip>과 함께, 통합반은 --addon 없이 돌립니다.')
    out.mkdir(parents=True)
    practice.mkdir(parents=True)
    with zipfile.ZipFile(args.zip) as z:
        z.extractall(practice)
    lab = practice / folder
    if not (lab / 'run.py').is_file():
        raise SystemExit(f'{args.zip}: 풀었는데 {lab}/run.py가 없습니다.')
    record, n, strays, value_tool = [], 0, {}, None
    try:
        for step, item in items:
            if item[0] == 'env':
                fill_env(lab)
                record.append({'단계': step, '키': '.env.example을 .env로 복사하고 LLM_API_KEY 한 줄을 채움(값은 남기지 않는다)'})
            elif item[0] == 'addon':
                before = files(lab)
                with zipfile.ZipFile(args.addon) as z:
                    z.extractall(practice)
                after = files(lab)
                record.append({'단계': step, '덧붙임': args.addon.name, '바뀐 파일': sorted(k for k in after if before.get(k) != after[k])})
            elif item[0] == 'fill':
                record.append({'단계': step, '강사가 채울 부탁': item[1],
                               '까닭': '결과를 보고 강사가 붙여 쓰는 부탁이라 보내지 않았다 — 결론이 맞는 답과 어긋났을 때만 한다'})
            elif item[0] == 'ask':
                _, text, mode = item
                n += 1
                before, tools_before = files(lab), public_functions(lab)
                answer, log = send(lab, out, n, text, mode)
                after = files(lab)
                changed = sorted(k for k in after if before.get(k) != after[k])
                for k in changed:
                    if k not in before and not k.startswith('app/features/'):
                        strays.setdefault(k, f'{step}단계')
                copies = {}
                for k in changed:      # 그 부탁 뒤의 파일 글 — 확인 페이지가 편집기에서 여는 그 글로 싣는다(흐름html.py)
                    copies[k] = f'파일{n:02d}_{Path(k).name}'
                    shutil.copy(lab / k, out / copies[k])
                if step == PATHS[args.lab][3]:
                    new = sorted(public_functions(lab) - tools_before)
                    if len(new) != 1:
                        raise SystemExit(f'{step}단계 부탁 뒤 tools.py에 새로 생긴 공개 함수가 하나가 아닙니다 — {new}. 뺄 값 도구를 정하지 못해 멈춥니다.')
                    value_tool = new[0]
                record.append({'단계': step, '부탁': f'{step}단계 부탁', '보낸 글': text, '대화': mode, '바뀐 파일': changed,
                               '없어진 파일': sorted(set(before) - set(after)), '바뀐 파일 사본': copies, '답': answer,
                               '모델': [l for l in log.splitlines() if l.startswith(('[모델]', '[추론]', '[토큰]'))]})
            else:
                words = [value_tool if w == VALUE_TOOL else w for w in item[1:]]
                if None in words:
                    raise SystemExit(f'{step}단계: 뺄 값 도구를 아직 모릅니다(값 도구를 만드는 부탁이 먼저 와야 한다).')
                code, text = command(lab, *words)
                shot = None
                if (lab / 'output/result.html').is_file():      # 그 명령 뒤의 결과 화면 — 확인 페이지에 싣는다
                    shot = f'화면{len(record) + 1:02d}_{step}.html'
                    shutil.copy(lab / 'output/result.html', out / shot)
                record.append({'단계': step, '명령': ' '.join(['python run.py', *words]), '끝 코드': code, '출력': text.splitlines()[:80], '결과 화면': shot})
                if code:      # 명령이 실패한 채 부탁을 이어 보내면 Codex 한도만 쓰고 쓸 수 없는 기록이 남는다(2026-12-10 — Docker가 멈춰 load가 실패한 뒤 부탁 여덟을 보냈다)
                    (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
                    raise SystemExit(f'{step}단계 python run.py {" ".join(words)}가 끝 코드 {code}로 실패해 멈춥니다 — 원인을 고친 뒤 새 --out · --practice로 다시 돌립니다.\n'
                                     + '\n'.join(text.splitlines()[-8:]))
            (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    finally:
        for p in sorted((lab / 'app/features').glob('*')):
            if p.is_file():
                shutil.copy(p, out / f'마지막_{p.name}')
        if (lab / 'output/trace').is_dir():
            shutil.copytree(lab / 'output/trace', out / 'trace', dirs_exist_ok=True)
        (lab / '.env').unlink(missing_ok=True)
        import build_session5_projects as B      # 랩 DB 컨테이너를 익명 볼륨째 지운다(CLAUDE.md 4절) — 생성기가 가진 한 벌을 쓴다
        gone = B.remove_lab_db(lab)
        summary = {'제자리': {'부탁마다 바뀐 파일': {r['부탁']: r['바뀐 파일'] for r in record if '부탁' in r},
                             'app/features/ 밖에 새로 생긴 파일': strays},
                   '뺀 값 도구': value_tool, '기능에 박힌 이 자료의 값': baked(lab), '경보마다': runs(lab),
                   '보내지 않은 부탁': [r['단계'] for r in record if '강사가 채울 부탁' in r],
                   '멈춘 명령': [{'단계': r['단계'], '명령': r['명령'], '끝 코드': r['끝 코드']} for r in record if r.get('끝 코드')],
                   '지운 것': ['.env'] + ([f'랩 DB 컨테이너 {gone}'] if gone else [])}
        (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:4000])
    return 0


if __name__ == '__main__':
    sys.exit(main())
