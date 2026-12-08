"""통합 3회차 VS Code 랩(05 · 06)을 가이드의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③(가이드 부탁 그대로). 유료(Codex 한도).

언제: 녹화할 판에서 랩마다 한 번. 같은 판에서 다시 돌리지 않는다.
사용: <py> reference/session3_guide_requests_trial.py 05|06|05실전|06실전 --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름>
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING (rehearsal_turn.sh와 같다 — 계정과 모델은 코딩랩 길 6)

강사처럼: 지금 생성기로 랩 폴더를 연습 폴더에 짓고, 부탁을 보내고(rehearsal_turn.sh), 그 사이에 자기 터미널에서 python run.py를 돌린다(학생 조건).
판정은 하지 않는다 — 턴마다 Codex의 답 · 명령 출력을 record.json에 남기고, 끝에 학생 역이 만든 표의 뜻을 숫자로 적는다(summary.json):
- 05: 마지막 표 넷을 강사 판정 기능(reference/session3_judge_answer.JUDGE)으로 기대 답마다 판정해 기대 판정과 같은 줄 수, 넣을 수 없는 줄, SOP와 수행 단계 수,
      「불리한 점은 없나」 규칙 — 표가 매뉴얼의 뜻대로 옮겨졌는지(글자가 강사 표와 달라도 된다).
- 06: 학생 역이 채운 판정 기능으로 기대 답 시험 · 경보 상황 판정 · 원 순위가 강사 참조(reference/session3_trials.py)와 같은지.
사람이 이 기록을 읽고 정한다(코딩랩 K-14 — 결과의 뜻으로).
"""
from pathlib import Path
import argparse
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
import session3_criteria_lab as C      # noqa: E402
import session3_judge_lab as J      # noqa: E402
import session3_judge_answer as REF      # noqa: E402
from session3_trials import STUDENT, verdicts, judged, ranking, table_rows      # noqa: E402

TURN = HERE / 'rehearsal_turn.sh'
NEW, GO = 'new', 'resume'
# 표 읽기가 「한글이 「?」로 바뀌어 저장됐습니다」로 멈추면(학생 역 AI가 PowerShell 파이프로 쓴 표) 강사가 영상에서 하듯 05 02단계 확인 칸의
# 보강 부탁을 보내고 같은 명령을 다시 돌린다 — 두 번까지(감독 2026-12-08 「깨지면 다시 부탁으로 넘긴다」)
GARBLED = re.compile(r'app/features/([\w.]+):\d+ 한글이 「\?」로 바뀌어 저장됐습니다')
RETRIES = 2
# 강사의 길 — (가이드 절, 부탁 또는 명령). 부탁은 가이드 「정답 보기」의 글 그대로(랩 정의의 같은 객체). FIX는 검증에서 고칠 곳이 나왔을 때만 보내는 틀이라 보내지 않는다.
BASE05 = [('02', ('ask', 'EXPECT', NEW)), ('02', ('run',)), ('03', ('ask', 'FIRST', GO)), ('03', ('run',)), ('04', ('run',)),
          ('05', ('ask', 'REST', GO)), ('05', ('run',)), ('07', ('ask', 'TABLE', GO)), ('07', ('run',)),
          ('09', ('ask', 'WIDEN', GO)), ('09', ('ask', 'WIDEN_FIX', GO)), ('09', ('run',))]
BASE06 = [('02', ('ask', 'JUDGE', NEW)), ('03', ('run', 'test')), ('04', ('run',)),
          ('05', ('ask', 'INTERLOCK_EXPECT', GO)), ('05', ('run', 'test')), ('06', ('ask', 'INTERLOCK', GO)), ('06', ('run', 'test')), ('06', ('run',)),
          ('07', ('ask', 'MEASURES', GO)), ('07', ('ask', 'PICK', GO)), ('07', ('run',)),
          ('09', ('run', '--set', '못_만든_개수=500')), ('09', ('run', '--set', '못_만든_개수=3000')), ('09', ('run',))]
# 실전반 판(코딩랩 K-10)은 바탕 길을 같은 대화로 끝낸 뒤 얹은 단계를 잇는다
PATHS = {
    '05': (C, '통합반', BASE05),
    '06': (J, '통합반', BASE06),
    '05실전': (C, '실전반', BASE05 + [('10', ('ask', 'FAN_EXPECT', GO)), ('10', ('ask', 'FAN_REST', GO)), ('10', ('run',)),
                                    ('11', ('ask', 'FAN_DECIDE', GO)), ('11', ('run',))]),
    '06실전': (J, '실전반', BASE06 + [('10', ('ask', 'NEXT_LOOK', GO)), ('10', ('ask', 'NEXT_FIX', GO)), ('10', ('run',)), ('10', ('run', 'next'))]),
}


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
    extra = ['--no-open'] if lab.name == 'judgement-lab' else []
    run = subprocess.run([sys.executable, 'run.py', *args, *extra], cwd=lab, capture_output=True, env=os.environ | STUDENT)
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def meaning05(lab, out):
    """05의 마지막 표를 강사 판정 기능으로 돌려 뜻을 잰다 — 06 랩 폴더를 하나 지어 표 넷을 바꿔 넣는다."""
    probe = out / 'probe-judgement-lab'
    J.build(probe)
    for name in A.COLUMNS:
        shutil.copy(lab / 'app/features' / name, probe / 'app/features' / name)
    (probe / 'app/features/judge.py').write_text(REF.JUDGE, encoding='utf-8', newline='')
    code, text = command(probe, 'test')
    (out / '05_뜻_기대답.txt').write_text(text, encoding='utf-8')
    got = verdicts(text)
    shown = command(lab)[1]
    rules = (lab / 'app/features/rules.csv').read_text(encoding='utf-8')
    return {'기대 답 줄': len(got), '기대 판정과 같은 줄': sum(v[0] == v[1] for v in got.values()),
            '다른 줄': {k: v for k, v in got.items() if v[0] != v[1]},
            '넣을 수 없는 줄 알림': '넣을 수 없는 줄' in shown, '알아 둘 것': '알아 둘 것' in shown,
            'SOP 카드': shown.count('(수행 단계 '), '수행 단계 수': [l.strip() for l in shown.splitlines() if '(수행 단계 ' in l],
            '불리한 점 규칙 줄': [l for l in rules.splitlines() if l.startswith('불리한 점')]}


def meaning06(lab):
    out = {}
    code, text = command(lab, 'test')
    got = verdicts(text)
    out['기대 답'] = {'줄': len(got), '같은 줄': sum(v[0] == v[1] for v in got.values()), '다른 줄': {k: v for k, v in got.items() if v[0] != v[1]}}
    code, text = command(lab)
    out['경보 상황 판정'] = {k: v[0] for k, v in judged(text).items()}
    out['원 순위'] = ranking(text)
    out['강사 참조와 같은 순위'] = [s for s, _ in ranking(text)] == ['SOP-COOL-12', 'SOP-COOL-13', 'SOP-COOL-14']
    if 'next' in (lab / 'run.py').read_text(encoding='utf-8'):      # 실전반 — 2호기 경보
        code, text = command(lab, 'next')
        out['2호기'] = {'경보 상황 판정': {k: v[0] for k, v in judged(text).items()}, '원 순위': ranking(text),
                       '강사 참조와 같은 순위': ranking(text) == [('SOP-COOL-11', 0), ('SOP-COOL-12', 267200), ('SOP-COOL-13', 532800), ('SOP-COOL-14', 1200000)],
                       '셈 내역의 환산값': sorted({r[3] for r in table_rows(text.split('셈 내역')[-1], r'SOP-COOL-\d+') if len(r) >= 5 and r[3]})}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=sorted(PATHS))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    args = parser.parse_args()
    out, practice = args.out.resolve(), args.practice.resolve()
    if out.exists() or practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    module, course, path = PATHS[args.lab]
    out.mkdir(parents=True)
    lab = practice / module.FOLDER
    module.build(lab, course)
    shutil.move(str(practice / f'{module.FOLDER}_guide.html'), str(out / 'guide.html')) if (practice / f'{module.FOLDER}_guide.html').exists() else None
    record, n = [], 0
    for step, item in path:
        if item[0] == 'ask':
            _, name, mode = item
            n += 1
            answer, log = send(lab, out, n, getattr(module, name)['text'], mode)
            record.append({'절': step, '부탁': name, '대화': mode, '답': answer,
                           '모델': [line for line in log.splitlines() if line.startswith(('[모델]', '[추론]', '[토큰]'))]})
        else:
            for _ in range(1 + RETRIES):
                code, text = command(lab, *item[1:])
                record.append({'절': step, '명령': 'python run.py ' + ' '.join(item[1:]), '끝 코드': code, '출력': text.splitlines()[:60]})
                broken = sorted(set(GARBLED.findall(text)))
                if not broken:
                    break
                n += 1
                ask = ' · '.join(f'`{name}`' for name in broken) + '의 한글이 ?로 깨졌어. 파이프 없이 다시 써 줘.'
                answer, log = send(lab, out, n, ask, GO)
                record.append({'절': step, '부탁': '보강 — 한글 깨짐', '대화': GO, '보낸 글': ask, '답': answer})
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for p in sorted((lab / 'app/features').glob('*')):
        if p.is_file():
            shutil.copy(p, out / f'마지막_{p.name}')
    summary = meaning05(lab, out) if module is C else meaning06(lab)
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
