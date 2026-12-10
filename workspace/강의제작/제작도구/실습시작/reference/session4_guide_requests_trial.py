"""통합 4회차 VS Code 랩 셋(뽑기 · 넣기 · 고친 판)을 가이드의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③(가이드 부탁 그대로). 유료(Codex 한도 · LLM).

언제: 녹화할 판에서 랩마다 한 번. 같은 판에서 다시 돌리지 않는다.
사용: <py> reference/session4_guide_requests_trial.py extract|load|update --zip <학생 ZIP> --out 작업/<작업 폴더>/판정/<새 이름>
          --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름> [--resume]
      실전반 덧붙임: 통합반 시험을 끝낸 같은 --out · --practice에 --course 실전반 --resume --addon <덧붙임 ZIP>을 붙여 잇는다 — 실전반은 통합반과 똑같이
      가다가 끝에 한 단계를 더하므로(코딩랩 K-10), 덧붙임은 통합반 시험이 끝난 폴더 · 같은 Codex 대화에서 덧붙임 ZIP을 풀어 합친 뒤 이어 간다.
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh와 같다 — 계정과 모델은 코딩랩 길 6),
                  KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다. LLM을 부르는 첫 명령 앞에 .env를 채운다), 넣기 · 고친 판은 Docker Desktop.

강사처럼: 학생 ZIP을 연습 폴더에 풀고, 부탁을 보내고(rehearsal_turn.sh), 그 사이에 자기 터미널에서 python run.py를 돌린다(학생 조건 — LLM과 랩 DB를 쓰는
실행은 Codex가 아니라 학생 터미널이 한다, 규칙 파일). 강사가 판정을 말하는 자리(넣기 06 · 고친 판 04)에 오면 멈춘다 — 이 시험의 Codex가 고른 줄은
강사 참조와 다르므로, 강사가 그 결과 화면을 보고 말할 판정을 --out의 「판정말_<이름>」 파일에 쓴 뒤 같은 명령에 --resume을 붙여 잇는다(그 글을 그대로 보낸다).
판정은 하지 않는다 — 턴마다 Codex의 답 · 바뀐 파일 · 명령 출력 · 결과 화면 사본을 record.json에 남기고(흐름html.py --대본이 읽는 꼴), 끝에 뜻을 숫자로 적는다(summary.json):
- 부탁마다 바뀐 파일과 app/features/ · output/ 밖에 새로 생긴 파일(경로를 적지 않은 부탁에도 제자리에 두나 — 영상_실습 V-13)
- 학생 역이 만든 기능에 이 자료의 절 번호 · SOP 번호가 박혔나(처음 보는 문서에도 통하나 — 코딩랩 K-3)
- 뽑기: 문서마다 SOP · 줄 수, 근거 문장이 원문에 없는 줄, 쿨러 SOP의 적용 대상 · 완료 확인 기준이 3회차 표와 같은 뜻인가(글자가 같은지는 보지 않고 사람이 읽는다)
사람이 이 기록을 읽고 정한다(코딩랩 K-14 — 결과의 뜻으로).
"""
from pathlib import Path
import argparse
import csv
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
import session4_labs as L      # noqa: E402
from session4_trials import BASH, student_env      # noqa: E402

TURN = HERE / 'rehearsal_turn.sh'
NEW, GO = 'new', 'resume'
# 강사의 길 — (가이드 절, 할 일). 부탁은 랩 정의의 부탁 글 그대로, 'say'는 강사가 그 자리에서 말하는 글(판정 말), 'env'는 키 한 줄 넣기.
EXTRACT = [('01', ('run',)), ('02', ('ask', 'LOOK', NEW)), ('03', ('ask', 'CHOOSE', GO)), ('03', ('run', 'sources')),
           ('04', ('ask', 'CHUNK', GO)), ('04', ('run', 'chunks')),
           ('05', ('ask', 'EXTRACT', GO)), ('06', ('ask', 'WHERE', GO)), ('07', ('env',)),
           ('08', ('run', 'extract', 'HM-8')), ('08', ('ask', 'CONTEXT', GO)), ('08', ('run', 'extract', 'HM-8')),
           ('08', ('ask', 'TUNE', GO)), ('08', ('run', 'extract', 'HM-8')), ('08', ('run', 'extract')),
           ('09', ('ask', 'PREVENT', GO)), ('09', ('run', 'extract', 'PM-02'))]
# 결과를 보고 강사가 그 자리에서 잇는 말(질문 결과가 맞는 답과 다를 때 짚어 고쳐 달라는 말 같은 것)은 결과마다 달라 여기 적지 않는다 —
# 시험이 그 결과를 보인 뒤 끝나면, 판정말_<이름>.txt를 쓰고 이 표에 ('NN', ('say', '<이름>.txt', GO))와 뒤 명령을 더해 --resume으로 잇는다.
LOAD = [('01', ('run',)), ('02', ('run', 'db')), ('03', ('ask', 'EXPECT', NEW)), ('04', ('ask', 'LINK', GO)), ('04', ('run', 'link')),
        # 잇기 결과를 본 자리 — 강사가 결과를 보고 그 자리에서 고쳐 달라는 말(결과마다 달라 시험이 멈춘다. 고칠 것이 없으면 이 두 줄을 빼고 잇는다)
        ('04', ('say', 'link_fix.txt', GO)), ('04', ('run', 'link')),
        ('05', ('ask', 'PICK', GO)), ('05', ('run', 'pick')), ('06', ('ask', 'REVIEW', GO)),
        # 고른 줄을 본 자리 — 고를 것을 고르지 못했으면 고쳐 달라는 말과 다시 잇기 · 고르기를 여기 더한다(결과마다 다르다 — v2y · v3b는 들었고,
        # 개체 연결 부탁 글을 분명히 한 v3c는 들지 않았다): ('05', ('say', 'pick_fix.txt', GO)), ('05', ('run', 'link')), ('05', ('run', 'pick')),
        ('06', ('say', 'verdicts_load.txt', GO)), ('06', ('run', 'pick')),
        ('07', ('ask', 'SHAPE', NEW)), ('08', ('ask', 'INSERT', GO)), ('08', ('run', 'load')), ('09', ('ask', 'ASK', GO)),
        # 질문 쿼리를 쓰며 넣는 기능의 출처 칸까지 고치고 넣기부터 다시 하라고 한다(시험 v2u · v2y 둘 다) — 강사도 넣기부터 다시 하고 묻는다. 고치지 않았으면 넣기는 바뀐 것 없이 지나간다
        ('09', ('run', 'load')), ('09', ('run', 'ask')),
        # 질문 결과를 맞는 답과 견준 자리 — 틀린 답의 자리(쿼리 · 넣기 · 뽑기 · 잇기 · 맞는 답)를 짚어 고쳐 달라는 말(결과마다 달라 멈춘다. 고칠 것이 없으면 이 세 줄을 뺀다)
        ('09', ('say', 'ask_fix.txt', GO)), ('09', ('run', 'load')), ('09', ('run', 'ask'))]
UPDATE = [('01', ('run',)), ('02', ('run', 'db')), ('02', ('browser', 'TRACE_QUERY')), ('03', ('env',)),
          ('04', ('run', 'diff')), ('04', ('ask', 'FIND', NEW)), ('04', ('run', 'changed')), ('04', ('run', 'reextract')),
          ('05', ('run', 'pick')), ('05', ('say', 'verdicts_update.txt', GO)), ('05', ('ask', 'KEEP', GO)), ('05', ('run', 'load')),
          ('06', ('ask', 'AGAIN', GO)), ('06', ('run', 'ask')),
          # 넣기 · 질문 결과를 보고 고쳐 달라는 말(결과마다 달라 멈춘다 — 결과에 맞는 말만 둔다). v2u는 넣기가 조치 방법을 두 벌로 만들어
          # 「keep_fix」(있던 노드를 그대로 쓰게)가 먼저 들었고, v3은 두 벌이 생기지 않아 출처 절 고침만 남았다 — 두 벌이 생기면
          # ('06', ('say', 'keep_fix.txt', GO)), ('06', ('run', 'load')), ('06', ('run', 'ask'))를 이 앞에 더한다
          ('06', ('say', 'source_fix.txt', GO)), ('06', ('run', 'load')), ('06', ('run', 'ask'))]
# 실전반 덧붙임 — 통합반 길이 끝난 자리에서 덧붙임 ZIP을 풀어 합치고('unzip') 그 단계의 부탁 · 명령을 잇는다(가이드 덧붙임 절과 같은 차례)
PATHS = {
    ('extract', '통합반'): (L.EXTRACT_FOLDER, EXTRACT),
    ('extract', '실전반'): (L.EXTRACT_FOLDER, EXTRACT + [('10', ('unzip',)), ('10', ('ask', 'HX_ADD', GO)), ('10', ('run', 'extract', 'HX-45')),
                                                    ('10', ('ask', 'HX_CHECK', GO)),
                                                    # 견준 답을 보고 강사가 원문을 열어 확인한 뒤 지시를 고쳐 달라는 말(결과마다 달라 시험이 멈춘다 — 가이드 「안 맞는 데가 있으면 기능의 지시를 고친다」)
                                                    ('10', ('say', 'hx_fix.txt', GO)), ('10', ('run', 'extract', 'HX-45'))]),
    ('load', '통합반'): (L.LOAD_FOLDER, LOAD),
    ('load', '실전반'): (L.LOAD_FOLDER, LOAD + [('10', ('unzip',)), ('10', ('run', 'link')), ('10', ('run', 'pick')), ('10', ('say', 'verdicts_hx.txt', GO)),
                                              ('10', ('ask', 'MODEL', GO)), ('10', ('run', 'load')), ('10', ('run', 'add')), ('10', ('run', 'ask'))]),
    ('update', '통합반'): (L.UPDATE_FOLDER, UPDATE),
    ('update', '실전반'): (L.UPDATE_FOLDER, UPDATE + [('07', ('unzip',)), ('07', ('ask', 'RETIRE', GO)), ('07', ('run', 'load')), ('07', ('run', 'ask'))]),
}
# 기능에 이 자료의 이름이 박혔는지 — 처음 보는 문서에 그대로 가져가지 못하는 꼴(코딩랩 K-3)
# 설비 번호는 넣기 시험 넷째 판에서 잇기 코드가 「PM-02 문서는 HYD-01~03」을 표로 박은 꼴이다(문서 번호만 보면 같은 꼴의 설비 표를 놓친다)
BAKED = {'절 번호': r'\b(?:HM-8|PM-2|HX-45?)\.\d+', 'SOP 번호': r'SOP-[A-Z]+-\d+', '문서 번호': r"['\"](?:HM-8|PM-02|PR-07|HI-01|HX-45)['\"]",
         '설비 번호': r"['\"]HYD-\d+['\"]",
         '부품 번호': r"['\"]P-[A-Z]+(?:-[A-Z]+)*['\"]"}


def send(lab, out, n, text, mode):
    prompt = out / f'turn{n:02d}.prompt.txt'
    prompt.write_text(text, encoding='utf-8', newline='')
    run = subprocess.run([BASH, str(TURN), str(lab), str(prompt), mode], capture_output=True)
    answer, log = run.stdout.decode('utf-8', 'replace'), run.stderr.decode('utf-8', 'replace')
    (out / f'turn{n:02d}.answer.txt').write_text(answer, encoding='utf-8', newline='')
    if run.returncode:
        raise SystemExit(f'턴 {n}: rehearsal_turn.sh 끝 코드 {run.returncode}\n{log[-1500:]}')
    return answer, log


# 가이드의 Neo4j Browser 칸 쿼리를 학생이 Browser에서 돌리듯 그 폴더의 랩 DB에 돌린다(랩의 app/utils/graph — 같은 연결) — 확인 HTML이 그 결과 표를 싣는다
PROBE = ('import json, sys\nfrom app.utils import graph as GR\nresult, error = GR.send(GR.endpoint(), sys.argv[1], {})\n'
         'print(json.dumps({"cols": (result or {}).get("columns"), "rows": [x["row"] for x in (result or {}).get("data", [])], '
         '"error": (error or {}).get("message") if error else None}, ensure_ascii=False, default=str))\n')


def browser(lab, query):
    """{'쿼리', '결과'(맨 윗줄은 칸 이름), '줄 수', '오류'} — 흐름html.py가 읽는 「Browser」 꼴."""
    run = subprocess.run([sys.executable, '-X', 'utf8', '-c', PROBE, query], cwd=lab, capture_output=True, env=student_env())
    text = (run.stdout + run.stderr).decode('utf-8', 'replace')
    if run.returncode:
        raise SystemExit(f'Browser 쿼리를 돌리다 멈춤:\n{text[-2000:]}')
    got = json.loads(text.strip().splitlines()[-1])
    rows = got['rows'] or []
    return {'쿼리': query, '결과': ([got['cols']] + rows[:12]) if got['cols'] else None, '줄 수': len(rows), '오류': got['error']}


def command(lab, *args):
    run = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, capture_output=True, env=student_env())
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def files(lab):
    """랩 폴더의 파일 → 바이트 해시(실행 결과 output/ · 파이썬 캐시 · .env는 뺀다) — 부탁마다 어디를 바꿨는지 보려고."""
    skip = {'output', '__pycache__'}
    return {p.relative_to(lab).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in lab.rglob('*')
            if p.is_file() and not set(p.relative_to(lab).parts) & skip and p.name != '.env'}


def stop_lines(text):
    """멈춘 명령이 짚은 자리와 까닭 — 학생이 그대로 붙여 보강 부탁에 쓰는 줄. 미리 준 코드의 멈춤(「자리와 까닭」 아래 「- 」 줄)과
    학생 기능을 부르다 난 오류(app/features/ … 멈췄어요) 둘 다. 둘 다 아니면(키 · 랩 DB 같은 배관) 빈 목록 — 그때는 보강하지 않고 기록만 한다."""
    lines = text.splitlines()
    at = next((i for i, l in enumerate(lines) if '자리와 까닭' in l), None)
    found = [l.strip() for l in lines[at + 1:] if l.strip().startswith('- ')] if at is not None else []
    return found or [l.strip() for l in lines if 'app/features/' in l and '멈췄어요' in l]


def fill_env(lab):
    key = os.environ.get('KEY_FILE')
    if not key:
        raise SystemExit('KEY_FILE이 없습니다 — LLM_API_KEY= 줄이 든 저장소 밖 파일을 KEY_FILE로 줍니다.')
    if not (lab / '.env').exists():
        shutil.copyfile(lab / '.env.example', lab / '.env')
    subprocess.run([BASH, str(HERE / 'fill_lab_env.sh'), str(lab)], check=True, env=dict(os.environ, KEY_FILE=key))


def baked(lab):
    found = {}
    for p in sorted((lab / 'app/features').glob('*.py')):
        text = p.read_text(encoding='utf-8', errors='replace')
        hits = {name: sorted(set(re.findall(pat, text))) for name, pat in BAKED.items()}
        hits = {k: v for k, v in hits.items() if v}
        if hits:
            found[p.name] = hits
    return found


def table(path):
    lines = [l for l in Path(path).read_text(encoding='utf-8-sig').splitlines() if not l.startswith('#')]
    return list(csv.DictReader(lines))


def meaning_extract(lab):
    rows = table(lab / 'output/sop_rows.csv') if (lab / 'output/sop_rows.csv').is_file() else []
    s3 = {(r['SOP'], r['항목']): r['내용'] for r in table(lab / 'data/session3_sop_table.csv') if r['항목'] in ('적용_대상', '구성_요소', '완료_확인_기준')}
    mine = {}
    for r in rows:
        if (r['SOP'], r['항목']) in s3:
            mine.setdefault((r['SOP'], r['항목']), []).append(r['내용'])
    docs = {}
    for r in rows:
        d = docs.setdefault(r.get('문서_번호', '?'), {'SOP': set(), '줄': 0})
        d['SOP'].add(r['SOP'])
        d['줄'] += 1
    return {'문서마다': {k: {'SOP': sorted(v['SOP']), '줄': v['줄']} for k, v in docs.items()},
            '근거 문장이 원문에 없는 줄': [r.get('줄') for r in rows if r.get('원문') == '원문에 없음'],
            '쿨러 SOP — 3회차 표와 나란히': {f'{s} {k}': {'3회차': v, '지금': mine.get((s, k), ['(없음)'])} for (s, k), v in sorted(s3.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=('extract', 'load', 'update'))
    parser.add_argument('--course', choices=('통합반', '실전반'), default='통합반')
    parser.add_argument('--zip', type=Path, required=True, help='학생이 받는 ZIP — 그대로 풀어 돈다(코딩랩 길 5)')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    parser.add_argument('--resume', action='store_true', help='판정 말을 기다리며 멈춘 시험 · 실전반 덧붙임을 같은 --out · --practice에서 잇는다')
    parser.add_argument('--addon', type=Path, help='실전반 덧붙임 ZIP(<랩>_실전반덧붙임.zip) — --course 실전반에서 덧붙임 단계 앞에 연습 폴더 자리에 풀어 랩 폴더에 합친다')
    parser.add_argument('--probe', metavar='절=이름', help='이미 돈 시험(--out · --practice)에 그 절의 Browser 쿼리(session4_labs의 이름) 결과만 덧붙여 남긴다 — 랩 DB가 떠 있어야 한다')
    args = parser.parse_args()
    if args.probe:
        step, name = args.probe.split('=', 1)
        out = args.out.resolve()
        lab = args.practice.resolve() / PATHS[(args.lab, args.course)][0]
        record = json.loads((out / 'record.json').read_text(encoding='utf-8'))
        record.append({'단계': step, 'Browser': [browser(lab, getattr(L, name))]})
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
        print(f'{out / "record.json"}에 {step}절 Browser 결과를 덧붙였습니다: {record[-1]["Browser"][0]["줄 수"]}줄')
        return
    if (args.course == '실전반') != bool(args.addon):
        raise SystemExit('--addon은 --course 실전반과 함께 씁니다(실전반 덧붙임 ZIP).')
    out, practice = args.out.resolve(), args.practice.resolve()
    folder, path = PATHS[(args.lab, args.course)]
    lab = practice / folder
    if args.resume:
        if not (out / 'progress.json').is_file() or not (lab / 'run.py').is_file():
            raise SystemExit(f'{out}: 멈춘 시험이 없습니다 — --resume은 판정 말을 기다리며 멈춘 시험에만 씁니다.')
        progress = json.loads((out / 'progress.json').read_text(encoding='utf-8'))
        record = json.loads((out / 'record.json').read_text(encoding='utf-8'))
        strays, done = progress['strays'], progress['done']
        turns = [len(list(out.glob('turn*.prompt.txt')))]
    else:
        if out.exists() or practice.exists():
            raise SystemExit('--out · --practice는 새 폴더입니다(멈춘 시험을 이을 때는 --resume).')
        if not args.zip.is_file() or args.zip.stem != folder:
            raise SystemExit(f'{args.zip}: {folder}.zip이 아닙니다.')
        out.mkdir(parents=True)
        practice.mkdir(parents=True)
        with zipfile.ZipFile(args.zip) as z:
            z.extractall(practice)
        if not (lab / 'run.py').is_file():
            raise SystemExit(f'{args.zip}: 풀었는데 {lab}/run.py가 없습니다.')
        guide = args.zip.with_name(f'{folder}_guide.html')
        if guide.is_file():
            shutil.copy(guide, out / 'guide.html')
        record, strays, done = [], {}, 0
        turns = [0]

    def save(k):
        (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
        (out / 'progress.json').write_text(json.dumps({'done': k, 'strays': strays}, ensure_ascii=False) + '\n', encoding='utf-8', newline='')

    def turn(step, kind, name, mode, text):
        turns[0] += 1
        n = turns[0]
        before = files(lab)
        answer, log = send(lab, out, n, text, mode)
        after = files(lab)
        changed = sorted(k for k in after if before.get(k) != after[k])
        gone = sorted(set(before) - set(after))
        for k in changed:
            if k not in before and not k.startswith('app/features/'):
                strays.setdefault(k, name)
        copies = {}
        for k in changed:      # 그 부탁 뒤의 파일 글 — 확인 페이지가 편집기에서 여는 그 글로 싣는다(흐름html.py)
            copies[k] = f'파일{n:02d}_{Path(k).name}'
            shutil.copy(lab / k, out / copies[k])
        entry = {'단계': step, '부탁': {'ask': name, 'say': f'판정 말 — {name}', 'fix': '보강 — 멈춘 곳'}[kind], '대화': mode, '바뀐 파일': changed,
                 '없어진 파일': gone, '바뀐 파일 사본': copies, '답': answer, '모델': [l for l in log.splitlines() if l.startswith(('[모델]', '[추론]', '[토큰]'))]}
        if kind != 'ask':
            entry['보낸 글'] = text
        record.append(entry)

    def run_step(step, args):
        code, text = command(lab, *args)
        shot = None
        if (lab / 'output/result.html').is_file():      # 그 명령 뒤의 결과 화면 — 확인 페이지에 싣는다
            shot = f'화면{len(record) + 1:02d}_{step}.html'
            shutil.copy(lab / 'output/result.html', out / shot)
        record.append({'단계': step, '명령': ' '.join(['python run.py', *args]), '끝 코드': code, '출력': text.splitlines()[:80], '결과 화면': shot})
        return code, text

    for k, (step, item) in enumerate(path):
        if k < done:
            continue
        if item[0] == 'say' and not (out / f'판정말_{item[1]}').is_file():
            save(k)
            raise SystemExit(f'판정 말을 기다립니다 — 이 시험이 고른 줄(그 앞 명령의 결과 화면)을 보고 강사가 말할 판정을 {out / ("판정말_" + item[1])}에 쓴 뒤, '
                             '같은 명령에 --resume을 붙여 잇습니다.')
        if item[0] == 'unzip':
            with zipfile.ZipFile(args.addon) as z:
                names = z.namelist()
                if any(not n.startswith(folder + '/') and not n.endswith('_guide.html') for n in names):
                    raise SystemExit(f'{args.addon}: 덧붙임 ZIP 안 경로가 {folder}/로 시작하지 않습니다.')
                for n in names:
                    if n.startswith(folder + '/'):
                        target = practice / n
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(z.read(n))
                    else:
                        (out / 'addon_guide.html').write_bytes(z.read(n))
            record.append({'단계': step, '덧붙임': f'{args.addon.name}을 풀어 랩 폴더에 합침', '들어온 파일': [n for n in names if n.startswith(folder + '/')]})
        elif item[0] == 'browser':
            record.append({'단계': step, 'Browser': [browser(lab, getattr(L, item[1]))]})
        elif item[0] == 'env':
            fill_env(lab)
            record.append({'단계': step, '키': '.env.example을 .env로 복사하고 LLM_API_KEY 한 줄을 채움(값은 남기지 않는다)'})
        elif item[0] in ('ask', 'say'):
            kind, name, mode = item
            turn(step, kind, name, mode, getattr(L, name)['text'] if kind == 'ask' else (out / f'판정말_{name}').read_text(encoding='utf-8').strip())
        else:
            code, text = run_step(step, item[1:])
            for _ in range(2):      # 학생이 하듯 멈춘 자리를 붙여 보강 부탁하고 같은 명령을 다시 돌린다 — 두 번까지(코딩랩 K-3 요령: 두 번 고쳐도 안 되면 새 대화)
                stuck = stop_lines(text) if code else []
                if not stuck:
                    break
                ask = (f'python run.py {" ".join(item[1:])}를 돌렸더니 이렇게 멈췄어. 왜 멈췄는지 보고 고쳐 줘.\n\n' + '\n'.join(stuck[:3]))
                turn(step, 'fix', '보강', GO, ask)
                code, text = run_step(step, item[1:])
        save(k + 1)
    for p in sorted((lab / 'app/features').glob('*')):
        if p.is_file():
            shutil.copy(p, out / f'마지막_{p.name}')
    summary = {'제자리': {'부탁마다 바뀐 파일': {r['부탁']: r['바뀐 파일'] for r in record if '바뀐 파일' in r},
                         'app/features/ 밖에 새로 생긴 파일': strays},
               '기능에 박힌 이름': baked(lab),
               '멈춘 명령': [{'단계': r['단계'], '명령': r['명령'], '끝 코드': r['끝 코드']} for r in record if r.get('끝 코드')]}
    if args.lab == 'extract':
        summary['뽑기'] = meaning_extract(lab)
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:4000])


if __name__ == '__main__':
    main()
