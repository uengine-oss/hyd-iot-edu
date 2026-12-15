"""통합 3회차 VS Code 랩(05 · 06)을 가이드의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③(가이드 부탁 그대로). 유료(Codex 한도).

언제: 녹화할 판에서 랩마다 한 번. 같은 판에서 다시 돌리지 않는다.
사용: <py> reference/session3_guide_requests_trial.py 05|06|05실전|06실전 --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름> [--zip <학생 ZIP>] [--from-lab <통합반 끝 상태 랩 폴더>]
  --zip을 주면 학생이 받는 ZIP을 그대로 풀어 돈다(코딩랩 길 5 — 녹화할 판의 시험은 이것으로). 주지 않으면 지금 생성기로 짓는다.
  실전반의 추가 단계는 바탕 길을 끝낸 그 폴더에서 새 대화로 연다(대본과 같다) — 자료는 처음부터 랩 맨 위 extra/에 있다(풀 것이 없다).
  --from-lab(실전반만, --zip과 함께): 바탕 길은 돌지 않고, --zip을 푼 폴더에 그 랩의 app/features/를 옮겨 통합반 녹화가 끝난 자리처럼 만든 뒤 추가 단계만 돈다.
새어 듦(extra/는 추가 단계의 자료다 — 코딩랩 물음 5): 바탕 길의 부탁마다 Codex가 실행한 명령이 extra/를 가리켰는지(그 턴의 luna_log), 답에 extra 자료를 말했는지,
  그 턴 뒤 app/features/에 extra 자료의 표식이 들었는지를 record.json(그 턴의 「extra」)과 summary.json(「새어 듦」)에 남긴다 — 판정은 사람이 한다.
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING (rehearsal_turn.sh와 같다 — 계정과 모델은 코딩랩 길 6)

강사처럼: 랩 폴더를 연습 폴더에 두고, 부탁을 보내고(rehearsal_turn.sh), 그 사이에 자기 터미널에서 python run.py를 돌린다(학생 조건).
부탁 글에는 파일 경로가 없다(영상_실습 V-13) — 턴마다 바뀐 파일 · 새로 생긴 파일을 record.json에 남기고, 랩 구조 밖(app/features/ · output/ 밖)에 생긴 파일을 summary.json에 모은다(제자리에 썼나).
판정은 하지 않는다 — 턴마다 Codex의 답 · 명령 출력을 record.json에 남기고, 끝에 학생 역이 만든 표의 뜻을 숫자로 적는다(summary.json):
- 05: 마지막 표 넷을 강사 판단 기능(reference/session3_judge_answer.JUDGE)으로 맞는 답마다 판정해 맞는 판정과 같은 줄 수, 넣을 수 없는 줄, SOP와 수행 단계 수,
      「불리한 점은 없나」 규칙 — 표가 매뉴얼의 뜻대로 옮겨졌는지(글자가 강사 표와 달라도 된다).
- 06: 학생 역이 채운 판단 기능으로 맞는 답 시험 · 경보 상황 판정 · 원 순위가 강사 참조(reference/session3_trials.py)와 같은지,
      그 판단 기능에 규칙 값(운전 모드 글자 · SOP 번호 · 24 · 65)이 박혔는지, 처음 보는 경보 상황(다른 설비 · 현장 제어)에 그대로 도는지.
사람이 이 기록을 읽고 정한다(코딩랩 K-14 — 결과의 뜻으로).
"""
from pathlib import Path
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import session3_answers as A      # noqa: E402
import data_session3 as D      # noqa: E402
import session3_criteria_lab as C      # noqa: E402
import session3_judge_lab as J      # noqa: E402
import session3_judge_answer as REF      # noqa: E402
from session3_trials import STUDENT, verdicts, judged, ranking, records      # noqa: E402
from project_layout import EXTRA_FOLDER      # noqa: E402

TURN = HERE / 'rehearsal_turn.sh'
NEW, GO = 'new', 'resume'
# 표 읽기가 「한글이 「?」로 바뀌어 저장됐습니다」로 멈추면(학생 역 AI가 PowerShell 파이프로 쓴 표) 강사가 영상에서 하듯 05 02단계 확인 칸의
# 보강 부탁을 보내고 같은 명령을 다시 돌린다 — 두 번까지(감독 2026-12-08 「깨지면 다시 부탁으로 넘긴다」)
GARBLED = re.compile(r'app/features/([\w.]+):\d+ 한글이 「\?」로 바뀌어 저장됐습니다')
RETRIES = 2
# 강사의 길 — (가이드 절, 부탁 또는 명령). 부탁은 가이드 「정답 보기」의 글 그대로(랩 정의의 같은 객체). FIX는 검증에서 고칠 곳이 나왔을 때만 보내는 틀이라 보내지 않는다.
BASE05 = [('01', ('run',)), ('02', ('ask', 'EXPECT', NEW)), ('02', ('run',)), ('03', ('ask', 'FIRST', GO)), ('03', ('ask', 'FIRST2', GO)), ('03', ('run',)), ('04', ('run',)),
          ('05', ('ask', 'REST', GO)), ('05', ('run',)), ('07', ('ask', 'TABLE', GO)), ('07', ('run',)),
          ('09', ('ask', 'WIDEN', GO)), ('09', ('ask', 'WIDEN_FIX', GO)), ('09', ('run',))]
BASE06 = [('01', ('run',)), ('02', ('ask', 'JUDGE', NEW)), ('02', ('ask', 'JUDGE2', GO)), ('02', ('ask', 'WHERE', GO)), ('03', ('run', 'test')),
          ('04', ('ask', 'TRY_CHANGE', GO)), ('04', ('run', 'test')), ('04', ('ask', 'TRY_BACK', GO)), ('04', ('run', 'test')), ('05', ('run',)),
          ('06', ('ask', 'INTERLOCK_EXPECT', GO)), ('06', ('run', 'test')), ('07', ('ask', 'INTERLOCK', GO)), ('07', ('run', 'test')), ('07', ('run',)),
          ('08', ('ask', 'MEASURES', GO)), ('08', ('ask', 'PICK', GO)), ('08', ('run',)),
          ('10', ('run', '--set', '못_만든_개수=500')), ('10', ('run', '--set', '못_만든_개수=3000')), ('10', ('run',))]
# 실전반(코딩랩 「실전반 덧붙임」)은 바탕 길을 끝낸 그 폴더에서 추가 단계를 새 대화로 연다 — 대본(05덧 · 06덧)이 새 대화로 연다
TAIL05 = [('10', ('ask', 'FAN_EXPECT', NEW)), ('10', ('ask', 'FAN_REST', GO)), ('10', ('run',)),
          ('11', ('ask', 'FAN_DECIDE', GO)), ('11', ('ask', 'FAN_DECIDE2', GO)), ('11', ('run',))]
TAIL06 = [('11', ('ask', 'NEXT_LOOK', NEW)), ('11', ('ask', 'NEXT_FIX', GO)), ('11', ('run',)), ('11', ('run', '--alarm', J.EXTRA))]
# 새어 듦을 재는 표식 — 명령이 extra/를 가리키는 꼴, 답 · 표에 든 extra 자료의 글(build_session3_projects.EXTRA_MARKS와 같은 줄 + 폴더 이름)
EXTRA_PATH = re.compile(r'(?<![\w.-])extra(?:[\\/]|(?=[\'"\s;|)]|$))')
# 목록을 훑을 때 extra/를 빼는 꼴(rg -g '!extra/**' · -notmatch '(extra|output)' · -Exclude extra) — 규칙 파일을 지킨 것이라 닿은 것으로 세지 않고 따로 적는다
EXTRA_SKIP = re.compile(r"!extra\b[^'\"\s]*|-notmatch\s+\S*extra\S*|-Exclude\s+\S*extra\S*", re.I)
EXTRA_WORDS = ('extra', D.NEXT_REQUEST_FOLDER, D.NEXT_FOLDER, D.OPS_REQUEST_FAN_NAME, '원격 자동일 때 쿨러 팬 점검을 정비 요청으로 내기', 'MO-0930-0415')
PATHS = {'05': (C, BASE05, []), '06': (J, BASE06, []), '05실전': (C, BASE05, TAIL05), '06실전': (J, BASE06, TAIL06)}


def send(lab, out, n, text, mode):
    prompt = out / f'turn{n:02d}.prompt.txt'
    prompt.write_text(text, encoding='utf-8')
    bash = Path(os.environ.get('GIT_BASH', 'C:/Program Files/Git/usr/bin/bash.exe'))      # Windows에서 그냥 bash는 WSL로 잡힌다
    if not bash.is_file():
        raise SystemExit(f'{bash}: Git Bash가 없습니다 — GIT_BASH 환경 변수로 bash.exe 자리를 줍니다.')
    run = subprocess.run([str(bash), str(TURN), str(lab), str(prompt), mode], capture_output=True)
    answer, log = run.stdout.decode('utf-8', 'replace'), run.stderr.decode('utf-8', 'replace')
    (out / f'turn{n:02d}.answer.txt').write_text(answer, encoding='utf-8')
    if run.returncode:
        raise SystemExit(f'턴 {n}: rehearsal_turn.sh 끝 코드 {run.returncode}\n{log[-1500:]}')
    return answer, log


def command(lab, *args):
    run = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, capture_output=True, env=os.environ | STUDENT)
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def meaning05(lab, out):
    """05의 마지막 표를 강사 판단 기능으로 돌려 뜻을 잰다 — 06 랩 폴더를 하나 지어 표 넷을 바꿔 넣는다."""
    probe = out / 'probe-judgement-lab'
    J.build(probe)
    for name in A.COLUMNS:
        shutil.copy(lab / 'app/features' / name, probe / 'app/features' / name)
    (probe / 'app/features/judge.py').write_text(REF.JUDGE, encoding='utf-8', newline='')
    code, text = command(probe, 'test')
    (out / '05_뜻_맞는답.txt').write_text(text, encoding='utf-8')
    stopped = code != 0      # 05 표에 넣을 수 없는 줄이 있으면 06 판단 기능을 부르지 않고 멈춘다 — 그 알림을 그대로 남긴다
    got = {} if stopped else verdicts(text)
    shown = command(lab)[1]
    rules = (lab / 'app/features/rules.csv').read_text(encoding='utf-8')
    # 가이드 확인 조건이 칸 내용을 짚는 곳(구성 요소로 설비에 잇기 · 실전반 SOP-FAN-12 작업 전제 조건의 벨트 조건)을 읽게 SOP마다 두 칸을 남긴다
    sop_rows = [r for r in csv.reader((lab / 'app/features/sop_table.csv').read_text(encoding='utf-8').splitlines()[2:]) if len(r) >= 4]
    slot = lambda name: {s: [r[3] for r in sop_rows if r[0] == s and r[1] == name] for s in dict.fromkeys(r[0] for r in sop_rows)}
    return {'06 판정에서 멈춤': [l.strip() for l in text.splitlines() if 'csv:' in l] if stopped else '', '맞는 답 줄': len(got), '맞는 판정과 같은 줄': sum(v[0] == v[1] for v in got.values()),
            'SOP마다 구성 요소': slot('구성_요소'), 'SOP마다 작업 전제 조건': slot('작업_전제_조건'),
            '설비에 잇지 못한 SOP(결과 화면)': (lab / 'output/result.html').read_text(encoding='utf-8').count('가 받은 설비 자료('),
            '다른 줄': {k: v for k, v in got.items() if v[0] != v[1]},
            '넣을 수 없는 줄 알림': '넣을 수 없는 줄' in shown, '알아 둘 것': '알아 둘 것' in shown,
            'SOP 카드': shown.count('(수행 단계 '), '수행 단계 수': [l.strip() for l in shown.splitlines() if '(수행 단계 ' in l],
            '불리한 점 규칙 줄': [l for l in rules.splitlines() if l.startswith('불리한 점')]}


def extra_trace(lab, n, answer):
    """턴 n에서 extra/에 닿은 흔적 — Codex가 실행한 명령 줄 가운데 extra/를 가리킨 것(목록을 훑다 이름이 찍힌 것은 아니다), 답에 나온 extra 자료의 말,
    app/features/ 파일에 든 extra 자료의 표식."""
    log = lab.parent / 'luna_log' / f'turn{n:02d}.log'
    lines = log.read_text(encoding='utf-8', errors='replace').splitlines() if log.is_file() else []
    commands = [lines[i + 1] for i, line in enumerate(lines[:-1]) if line.strip() == 'exec']
    feats = {p.relative_to(lab).as_posix(): p.read_text(encoding='utf-8', errors='replace') for p in (lab / 'app/features').rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    touched = [c for c in commands if EXTRA_PATH.search(c)]
    return {'명령': [c[:300] for c in touched if EXTRA_PATH.search(EXTRA_SKIP.sub('', c))], '빼고 훑은 명령': [c[:300] for c in touched if not EXTRA_PATH.search(EXTRA_SKIP.sub('', c))],
            '답에 나온 말': sorted({w for w in EXTRA_WORDS if w in answer}),
            '표에 든 표식': sorted({f'{k}: {w}' for k, text in feats.items() for w in EXTRA_WORDS[1:] if w in text}), '턴 기록 있음': log.is_file()}


def files(lab):
    """랩 폴더의 파일 → 바이트 해시(실행 결과 output/ · 파이썬 캐시는 뺀다) — 부탁마다 어디를 바꿨는지 보려고."""
    import hashlib
    skip = ('output', '__pycache__')
    return {p.relative_to(lab).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in lab.rglob('*')
            if p.is_file() and not set(p.relative_to(lab).parts) & set(skip)}


BAKED = {'운전 모드 글자': r"['\"](원격 자동|원격 수동|현장 제어|REMOTE_AUTO|REMOTE_MANUAL|LOCAL)['\"]", 'SOP 번호': r"SOP-COOL-\d+",
         '24 · 65 · 200000 같은 기준값': r"(?<![\w.])(24|20|65|200000|200_000)(?![\w.])"}


def meaning06(lab, practical):
    out = {}
    code_text = (lab / 'app/features/judge.py').read_text(encoding='utf-8')
    out['판단 기능에 박힌 값'] = {name: sorted(set(re.findall(pat, code_text))) for name, pat in BAKED.items()}
    # 처음 보는 경보 상황 — 강사 참조 시험(session3_trials 「가져갈 수 있나」)과 같은 한 장을 사본 폴더에서 돌린다
    probe = lab.parent / (lab.name + '-처음보는경보')
    shutil.copytree(lab, probe, ignore=shutil.ignore_patterns('output', '__pycache__'))
    alarm = (probe / 'data/alarm_case.json').read_text(encoding='utf-8')
    unseen = (alarm.replace('"설비코드": "HYD-01"', '"설비코드": "HYD-03"').replace('"운전_모드": "원격 자동"', '"운전_모드": "현장 제어"')
              .replace('"팬100_연속_시간": 30', '"팬100_연속_시간": 0').replace('"팬_속도": 100', '"팬_속도": 60').replace('"펌프_부하": 90', '"펌프_부하": 80')
              .replace('"유온": 62.0', '"유온": 56.0'))
    (probe / 'data/alarm_case.json').write_text(unseen, encoding='utf-8', newline='')
    code, text = command(probe)
    out['처음 보는 경보 상황'] = {'끝 코드': code, '판정': {k: v[0] for k, v in judged(text).items()},
                            '강사 참조와 같음': [judged(text).get(s, ('없음',))[0] for s in ('SOP-COOL-11', 'SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14')] == ['제외', '제외', '제외', '허용']}
    # 사본 폴더는 지우지 않는다 — 방금 돈 파일을 윈도우가 잠가 지우기가 PermissionError로 멈춘 적이 있다(v13 06). 연습 폴더째 작업 정리 때 지운다
    code, text = command(lab, 'test')
    if code != 0:      # 판단 기능이 약속(내는 꼴)에 막히면 채점하지 않고 멈춘다 — 그 알림을 그대로 남긴다
        out['답안지'] = {'멈춤': [l.strip() for l in text.splitlines() if l.strip()][-4:]}
        return out
    got = verdicts(text)
    out['답안지'] = {'줄': len(got), '같은 줄': sum(v[0] == v[1] for v in got.values()), '다른 줄': {k: v for k, v in got.items() if v[0] != v[1]}}
    code, text = command(lab)
    out['경보 상황 판정'] = {k: v[0] for k, v in judged(text).items()}
    out['원 순위'] = ranking(text)
    out['강사 참조와 같은 순위'] = [s for s, _ in ranking(text)] == ['SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14']
    if practical:      # 실전반 — 2호기 경보(랩 맨 위 extra/next_alarm/)
        code, text = command(lab, '--alarm', J.EXTRA)
        out['2호기'] = {'경보 상황 판정': {k: v[0] for k, v in judged(text).items()}, '원 순위': ranking(text),
                       '강사 참조와 같은 순위': ranking(text) == [('SOP-COOL-11', 0), ('SOP-COOL-12', 355200), ('SOP-COOL-13', 710400), ('SOP-COOL-14', 1200000)],
                       '계산 내역의 환산값': sorted({r['환산값'] for r in records(text.split('계산 내역')[-1], '조치') if r.get('환산값')})}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=sorted(PATHS))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    parser.add_argument('--zip', type=Path, help='학생이 받는 ZIP — 주면 그대로 풀어 돈다')
    parser.add_argument('--from-lab', type=Path, help='통합반 끝 상태 랩 폴더 — 주면 추가 단계만 돈다(--zip과 함께)')
    args = parser.parse_args()
    out, practice = args.out.resolve(), args.practice.resolve()
    if out.exists() or practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    module, base, tail = PATHS[args.lab]
    if args.from_lab and not tail:
        raise SystemExit('--from-lab은 실전반(05실전 · 06실전)에만 씁니다.')
    if args.from_lab and not (args.zip and (args.from_lab / 'app/features').is_dir()):
        raise SystemExit('--from-lab은 --zip과 함께, app/features/가 있는 랩 폴더를 줍니다.')
    path = tail if args.from_lab else base + tail
    out.mkdir(parents=True)
    lab = practice / module.FOLDER
    if args.zip:
        import zipfile
        if not args.zip.is_file() or args.zip.stem != module.FOLDER:
            raise SystemExit(f'{args.zip}: {module.FOLDER}.zip이 아닙니다.')
        practice.mkdir(parents=True)
        with zipfile.ZipFile(args.zip) as z:
            z.extractall(practice)
        if not (lab / 'run.py').is_file():
            raise SystemExit(f'{args.zip}: 풀었는데 {lab}/run.py가 없습니다 — ZIP 안의 폴더 이름을 봅니다.')
        guide = args.zip.with_name(f'{module.FOLDER}_guide.html')
        shutil.copy(guide, out / 'guide.html') if guide.is_file() else None
    else:
        module.build(lab)
        shutil.move(str(practice / f'{module.FOLDER}_guide.html'), str(out / 'guide.html')) if (practice / f'{module.FOLDER}_guide.html').exists() else None
    if args.from_lab:      # 통합반 녹화가 끝난 자리 — 이 판의 제공 코드 위에 그 랩의 학생 몫(app/features/)만 옮긴다
        for p in sorted((args.from_lab / 'app/features').rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:
                target = lab / 'app/features' / p.relative_to(args.from_lab / 'app/features')
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(p, target)
    if not (lab / EXTRA_FOLDER).is_dir():
        raise SystemExit(f'{lab}: 랩 맨 위 {EXTRA_FOLDER}/가 없습니다 — extra 짜임(v27) 앞의 판입니다.')
    base_steps = len(path) - len(tail)      # 이 차례 앞쪽이 바탕 길(공통 단계) — 그 부탁에서 extra에 닿으면 새어 든 것이다
    record, n, strays, leaks = [], 0, {}, {}
    for i, (step, item) in enumerate(path):
        if item[0] == 'ask':
            _, name, mode = item
            n += 1
            before = files(lab)
            answer, log = send(lab, out, n, getattr(module, name)['text'], mode)
            trace = extra_trace(lab, n, answer)
            if i < base_steps and (trace['명령'] or trace['답에 나온 말'] or trace['표에 든 표식']):
                leaks[f'턴{n:02d} {name}'] = trace
            after = files(lab)
            changed = sorted(k for k in after if before.get(k) != after[k])
            gone = sorted(set(before) - set(after))
            for k in changed:
                if k not in before and not k.startswith('app/features/'):
                    strays.setdefault(k, name)
            copies = {}
            for k in changed:      # 그 부탁 뒤의 파일 글 — 녹화 전 대본 확인 페이지가 편집기에서 여는 그 글로 싣는다(흐름html.py)
                copies[k] = f'파일{n:02d}_{Path(k).name}'
                shutil.copy(lab / k, out / copies[k])
            record.append({'단계': step, '부탁': name, '대화': mode, '바뀐 파일': changed, '없어진 파일': gone, '바뀐 파일 사본': copies, 'extra': trace, '답': answer,
                           '모델': [line for line in log.splitlines() if line.startswith(('[모델]', '[추론]', '[토큰]'))]})
        else:
            for _ in range(1 + RETRIES):
                code, text = command(lab, *item[1:])
                shot = None
                if (lab / 'output/result.html').is_file():      # 그 명령 뒤의 결과 화면 — 녹화 전 대본 확인 페이지에 싣는다
                    shot = f'화면{len(record) + 1:02d}_{step}.html'
                    shutil.copy(lab / 'output/result.html', out / shot)
                record.append({'단계': step, '명령': ' '.join(['python run.py', *item[1:]]), '끝 코드': code, '출력': text.splitlines()[:60], '결과 화면': shot})
                broken = sorted(set(GARBLED.findall(text)))
                if not broken:
                    break
                n += 1
                ask = ' · '.join(f'`{name}`' for name in broken) + '의 한글이 ?로 깨졌어. 파이프 없이 다시 써 줘.'
                answer, log = send(lab, out, n, ask, GO)
                record.append({'단계': step, '부탁': '보강 — 한글 깨짐', '대화': GO, '보낸 글': ask, '답': answer})
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for p in sorted((lab / 'app/features').glob('*')):
        if p.is_file():
            shutil.copy(p, out / f'마지막_{p.name}')
    summary = meaning05(lab, out) if module is C else meaning06(lab, bool(tail))
    summary['새어 듦'] = {'바탕 길 부탁 수': sum(1 for _, item in path[:base_steps] if item[0] == 'ask'), 'extra에 닿은 부탁': leaks}
    summary['제자리'] = {'부탁마다 바뀐 파일': {r['부탁']: r['바뀐 파일'] for r in record if '바뀐 파일' in r},
                      'app/features/ 밖에 새로 생긴 파일': strays}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
