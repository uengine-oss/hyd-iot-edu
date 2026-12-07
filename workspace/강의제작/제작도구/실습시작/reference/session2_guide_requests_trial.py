"""2회차 설계 랩(실전반 판 — 통합반 단계를 모두 품는다)을 가이드의 부탁 글 그대로 Codex에 보내며 강사의 길을 끝까지 돈다(코딩랩 길 11의 「가이드 글 그대로 한 번,
같은 내용을 낱말 · 순서만 바꾼 꼴로 한두 번」, 감독 멈춤 ① 판정의 「Codex가 적은 질문 표를 실행기가 알아듣나」).

강사처럼: 부탁을 보내고(rehearsal_turn.sh — 학생 역 Codex 계정 · 녹화와 같은 모델), 그 사이에 자기 터미널에서 build · ask를 돌린다(학생 조건).
판정은 하지 않는다 — 턴마다 Codex의 답, 바뀐 표, 명령 출력을 기록에 남기고, 끝에 실행기가 질문 표를 읽었는지(못 읽은 질문) · 넣기가 됐는지 · 질문마다
꺼낸 답이 원자료에서 따로 센 참값과 뜻이 같은지를 숫자로 적는다(사람이 그 기록을 읽고 정한다).

python reference/session2_guide_requests_trial.py <학생 ZIP(실전반 ontology-lab)> --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더>/<새 이름>
      [--reworded]   # 같은 내용을 낱말 · 순서만 바꾼 부탁 글(REWORDED)로
      [--look]       # 06-1 몫(02단계 — 막연한 부탁 · 갖춘 부탁 · 더 묻기)만 새 폴더에서: 답과 그 턴에 바뀐 랩 파일을 적는다(알아보기만 하는 부탁이라 바뀐 파일이 없어야 한다)
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING (rehearsal_turn.sh와 같다)
"""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import session2_design_lab as DL      # noqa: E402
import session2_design_trials as T      # noqa: E402
from session2_project_trials import STUDENT      # noqa: E402
import os      # noqa: E402

TURN = HERE / 'rehearsal_turn.sh'
NEW, GO = 'new', 'resume'
# 강사의 길 — (가이드 단계, 부탁 또는 명령). 부탁은 가이드 「정답 보기」의 글 그대로(DL의 같은 객체), 새 대화는 가이드의 note대로.
PATH = [('03', ('ask', DL.EXPECT, NEW)), ('04', ('ask', DL.FIRST, GO)), ('05', ('run', 'build')), ('05', ('run', 'ask', '1')),
        ('06', ('ask', DL.ADD, GO)), ('07', ('ask', DL.PICK, GO)), ('07', ('run', 'build')), ('07', ('run', 'ask')),
        ('08', ('ask', DL.FOURTH_EXPECT, GO)), ('08', ('ask', DL.FOURTH_WIDEN, GO)), ('08', ('ask', DL.FOURTH_ROW, GO)), ('08', ('run', 'build')), ('08', ('run', 'ask')),
        ('09', ('ask', DL.UNIT_EXPECT, GO)), ('09', ('run', 'add')), ('09', ('run', 'build')), ('09', ('run', 'ask')),
        ('10', ('ask', DL.UNIT_QUESTION, GO)), ('10', ('ask', DL.UNIT_WIDEN, GO)), ('10', ('ask', DL.UNIT_ROW, GO)), ('10', ('run', 'build')), ('10', ('run', 'ask', '5'))]

# 같은 내용 · 같은 결정을 낱말과 차례만 바꿔 쓴 부탁(가이드 글을 그대로 베끼지 않은 학생 꼴). 키는 DL의 부탁 이름.
REWORDED = {
    'EXPECT': '보전팀 질문에 답하는 설비 지식을 만들 건데, 다 짓고 나서 답이 맞는지 견주려고 기대 답을 원자료에서 먼저 찾아 두려고 해. '
              '현장 메모 끝에 있는 질문 셋이야. 질문 1은 설비 HYD-01, HYD-04 두 대로 묻고 답은 구성 요소 이름과 센서 태그로, '
              '질문 2는 재는 것이 유온, 토출 압력인 두 경우로 묻고 답은 설비 코드, 설비 모델, 센서 태그, 정상값, 한계, 한계구분으로 — 한계는 상한인지 하한인지 같이 봐야 뜻이 있으니까 — '
              '질문 3은 부품 커플링 탄성체와 펌프 축 씰 키트(고온형 FKM)로 묻고 답은 설비 코드와 구성 요소 이름으로 받을게. '
              'expected.csv에는 답 하나를 한 줄에 적어 줘 — 질문 1은 구성 요소·센서 한 쌍, 질문 2는 센서 하나, 질문 3은 구성 요소 하나씩. 값은 원자료 글자를 고치지 말고 그대로, 여러 값은 | 로 구분해 줘. 줄마다 어느 파일에서 찾았는지를 설비 코드나 태그 같은 찾는 값으로 붙여 줘(줄 번호는 말고). 몇 줄은 내가 직접 열어 볼게.',
    'FIRST': '이제 질문 1에 답할 표만 먼저 지어 볼게. 클래스는 셋이고 이름은 Asset(설비), Component(구성 요소), Sensor(센서)야. '
             'Asset은 equipment.csv의 한 줄이 하나이고 식별자는 설비코드. Component는 components.csv 한 줄이 하나인데 이름이 설비마다 겹치니까 식별자는 설비코드랑 구성요소 둘을 같이 쓰고, '
             'Sensor는 sensors.csv 한 줄이 하나인데 태그가 설비마다 같으니까 식별자는 설비코드랑 태그를 같이 써. '
             '속성은 질문 1에 필요한 것만: Asset의 code(설비코드), Component의 name(구성요소), Sensor의 tag(태그), 셋 다 글자이고 꼭 있어야 해. '
             '관계는 둘이야. HAS_COMPONENT는 Asset에서 Component로, components.csv 한 줄마다 하나씩 1:N. HAS_SENSOR는 Component에서 Sensor로, sensors.csv 한 줄마다 하나씩 1:N이고 센서가 붙은 구성 요소는 붙은곳 칸으로 찾아. '
             '질문 표 첫 줄은 출발이 Asset.code, 따라갈 관계는 HAS_COMPONENT와 HAS_SENSOR, 볼 것은 Component.name과 Sensor.tag, 물을 값은 기대 답의 두 설비야. '
             '까닭 칸엔 내가 말한 까닭을 짧게 넣고, classes.csv, properties.csv, relations.csv, questions.csv에 그대로 적어 줘.',
    'ADD': '질문 1은 기대 답이랑 같게 나왔어. 질문 2와 3까지 답하려면 지금 표에 무엇을 더해야 하는지 초안만 보여 줘. 지금 표는 그대로 두고 두 질문에 필요한 것만, 내가 한 줄씩 따질 수 있을 만큼만 보태 줘. '
           '나눌 때 기준은, 따로 가리켜서 다른 것과 이어야 하면 클래스, 그 대상에 적는 값이면 속성, 두 대상의 이어짐이면 관계야. '
           '클래스엔 식별자, 속성엔 자료형과 꼭 있어야 하는지, 관계엔 방향과 카디널리티를 같이 적고, 클래스로도 속성으로도 둘 수 있어서 갈리는 곳은 두 판을 나란히 놓고 판마다 질문에 어떻게 답하게 되는지 말해 줘. '
           '질문 표에 보탤 두 줄(출발, 따라갈 관계, 볼 것)도 같이 짜 주고, 보탠 줄마다 어느 질문에 쓰이는지와 자료 어디서 왔는지 붙여 줘. 고르는 건 내가 할 거라 파일에는 아직 적지 마.',
    'PICK': '봤어. 모델은 클래스로 둘게 — 질문 2가 모델끼리 정상값을 견주니까 따로 가리켜 이어 가야 해. 재는 것은 센서의 속성으로 두고. '
            '이름은 클래스 Model, Part, 관계 HAS_MODEL(설비 → 모델), USES_PART(구성 요소 → 부품), 속성은 센서의 measures, normal, limit, limitType, 모델의 name, 부품의 partNo, name으로 해 줘. '
            '정상값과 한계는 수로, 한계구분은 상한 · 하한 글자니 글자로 두고, 한계와 한계구분은 빈 줄이 꽤 있다고 했으니 꼭 있어야 하는 값이 아니게 해 줘. 한계가 없는 센서가 있는 게 자료 그대로니까. '
            '나머지는 초안대로 해서 스키마 표와 질문 표에 보태 적고, 까닭 칸엔 내가 말한 까닭을 넣어 줘.',
    'FOURTH_EXPECT': '질문 셋은 다 기대 답대로 나왔어. 질문을 하나 더 해 볼게 — 설치한 지 오래된 설비부터 보려고, 어느 날짜보다 먼저 설치된 설비에서 한계가 적힌 센서와 그 한계, 상한인지 하한인지까지 알고 싶어. '
                     '물을 값은 2020-01-01과 2021-01-01 두 가지이고 답은 설비 코드, 센서 태그, 한계, 한계구분으로 받을게. 원자료에서 답을 찾아 expected.csv에 넷째 질문으로 적어 줘. 앞에서처럼 센서 하나가 한 줄, 원자료 글자 그대로 | 로 구분하고, 찾는 값도 붙여 줘.',
    'FOURTH_WIDEN': '지금 표는 질문 셋에 쓰는 것만 넣어서 properties.csv를 보면 설비에 설치일이 없어. Asset에 installed 속성을 더해 줘 — 원자료는 equipment.csv의 설치일 칸이야. '
                    '물을 값보다 먼저인지 견줘야 하니 날짜로 하고, 네 대 다 설치일이 있고 비면 그 설비가 답에서 말없이 빠지니까 꼭 있어야 하는 값으로 해 줘. 까닭도 그렇게 적고 다른 줄은 건드리지 마.',
    'FOURTH_ROW': '질문 표에 넷째 줄을 보태 줘. 출발은 Asset.installed이고 물을 값보다 이른 설비를 고르는 거야. 따라갈 관계는 HAS_COMPONENT, HAS_SENSOR이고, 그중 한계가 적혀 있는 센서만 남겨. '
                  '볼 것은 Asset.code, Sensor.tag, Sensor.limit, Sensor.limitType, 물을 값은 2020-01-01과 2021-01-01.',
    'UNIT_EXPECT': None, 'UNIT_QUESTION': None, 'UNIT_WIDEN': None, 'UNIT_ROW': None,      # 실전반 끝 단계는 가이드 글 그대로 둔다(같은 꼴의 넓히기를 08에서 바꿔 썼다)
}
NAMES = {id(getattr(DL, name)): name for name in REWORDED}
LOOK = [('02', DL.LOOK_VAGUE, NEW), ('02', DL.LOOK_FULL, NEW), ('02', DL.LOOK_MORE, GO)]      # 06-1 — 막연한 부탁 뒤 새 대화에서 갖춘 부탁(가이드 note), 더 묻기는 이어서


def snapshot(lab):
    import hashlib
    return {str(p.relative_to(lab)): hashlib.sha256(p.read_bytes()).hexdigest() for p in lab.rglob('*') if p.is_file() and '__pycache__' not in p.parts}


def look(lab, out):
    """06-1 몫만 — 부탁 셋을 가이드 글 그대로 보내고, 턴마다 바뀐 랩 파일(생김 · 바뀜 · 지워짐)을 적는다."""
    record = []
    for n, (step, request, mode) in enumerate(LOOK, 1):
        before = snapshot(lab)
        answer, log = send(lab, out, n, request['text'], mode)
        after = snapshot(lab)
        changed = sorted(f'{k} — ' + ('생김' if k not in before else '지워짐' if k not in after else '바뀜') for k in set(before) | set(after) if before.get(k) != after.get(k))
        record.append({'단계': step, '부탁': next(k for k in ('LOOK_VAGUE', 'LOOK_FULL', 'LOOK_MORE') if getattr(DL, k) is request), '대화': mode,
                       '바뀐 랩 파일': changed, '답': answer, '모델': [line for line in log.splitlines() if line.startswith(('[모델]', '[추론]', '[토큰]'))]})
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps([{k: v for k, v in r.items() if k != '답'} for r in record], ensure_ascii=False, indent=1))


def unzip(archive, practice):
    practice.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        z.extractall(practice)
    labs = [p for p in practice.iterdir() if p.is_dir()]
    if len(labs) != 1:
        raise SystemExit(f'{archive}: 랩 폴더가 하나가 아닙니다 — {labs}')
    return labs[0]


def send(lab, out, n, text, mode):
    prompt = out / f'turn{n:02d}.prompt.txt'
    prompt.write_text(text, encoding='utf-8')
    bash = Path(os.environ.get('GIT_BASH', 'C:/Program Files/Git/usr/bin/bash.exe'))      # Windows에서 그냥 bash는 WSL로 잡힌다 — Git Bash를 짚는다
    if not bash.is_file():
        raise SystemExit(f'{bash}: Git Bash가 없습니다 — GIT_BASH 환경 변수로 bash.exe 자리를 줍니다.')
    run = subprocess.run([str(bash), str(TURN), str(lab), str(prompt), mode], capture_output=True)
    answer = run.stdout.decode('utf-8', 'replace')
    log = run.stderr.decode('utf-8', 'replace')
    (out / f'turn{n:02d}.answer.txt').write_text(answer, encoding='utf-8')
    if run.returncode:
        raise SystemExit(f'턴 {n}: rehearsal_turn.sh 끝 코드 {run.returncode}\n{log[-1500:]}')
    return answer, log


def tables(lab):
    return {p.name: p.read_text(encoding='utf-8') for p in sorted((lab / 'app/features').glob('*.csv'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    parser.add_argument('--reworded', action='store_true')
    parser.add_argument('--look', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or args.practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    out.mkdir(parents=True)
    lab = unzip(args.zip, args.practice.resolve())
    if args.look:
        return look(lab, out)
    record, n = [], 0
    for step, item in PATH:
        if item[0] == 'ask':
            _, request, mode = item
            name = NAMES[id(request)]
            text = (REWORDED.get(name) if args.reworded else None) or request['text']
            n += 1
            answer, log = send(lab, out, n, text, mode)
            record.append({'단계': step, '부탁': name, '바꿔 씀': text != request['text'], '대화': mode, '답 앞부분': answer[:600],
                           '모델': [line for line in log.splitlines() if line.startswith(('[모델]', '[추론]', '[토큰]'))]})
        else:
            run = subprocess.run([sys.executable, 'run.py', *item[1:], '--no-open'], cwd=lab, capture_output=True, env=os.environ | STUDENT)
            output = (run.stdout + run.stderr).decode('utf-8', 'replace')      # 학생 조건 — 끝 코드는 기록만 한다(넣지 못함도 강사가 보는 결과다)
            record.append({'단계': step, '명령': 'python run.py ' + ' '.join(item[1:]), '끝 코드': run.returncode, '출력': output.splitlines()[:40]})
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for name, text in tables(lab).items():
        (out / f'마지막_{name}').write_text(text, encoding='utf-8')
    try:
        got, problems = T.answers_of(lab)
    except AssertionError as e:      # 끝 표로 넣지 못하면 답도 없다 — 그 출력을 남긴다
        got, problems = {}, {'넣지 못함': str(e)[-1500:]}
    expect = T.truth(lab, True)
    summary = {'못 읽은 질문': problems,
               '질문마다': {f'{k[0]} · {k[1]}': {'참값 줄': len(v), '꺼낸 줄': len(got.get(k, [])), '뜻이 같음': got.get(k) == v} for k, v in sorted(expect.items())}}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
