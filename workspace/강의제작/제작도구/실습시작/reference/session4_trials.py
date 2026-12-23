"""언제: 4회차 VS Code 랩(ingest-extract · ingest-load · ingest-update)의 강사 참조 시험(코딩랩 길 5 표 ①) — 강사 판 기능(reference/session4_answers)으로
미리 준 코드가 끝까지 도는지, 판단 한 줄을 바꾸면 결과가 따라 바뀌는지, 처음 보는 문서에 그대로 도는지를 본다. LLM(중계)와 랩 DB(Docker)를 실제로 부른다.

python reference/session4_trials.py extract <학생 랩 폴더> <연습 폴더 자리> [--course 실전반]
python reference/session4_trials.py load <학생 랩 폴더> <연습 폴더 자리> [--course 실전반] [--steps db,link,pick]
python reference/session4_trials.py load <학생 랩 폴더> <연습 폴더 자리> --reuse --review <판정 표.csv> --steps load,ask
python reference/session4_trials.py update <학생 랩 폴더> <연습 폴더 자리>
python reference/session4_trials.py extract|load|update <학생 랩 폴더> <연습 폴더 자리> --course 실전반   (추가 단계까지 마친 강사 판)
python reference/session4_trials.py rows <연습 폴더 자리>   (LLM · 랩 DB 없이 — 근거 절과 빈 내용, 이름을 고친 구성 요소, 개체 연결 결과)
python reference/session4_trials.py named <연습 폴더 자리>   (랩 DB만 — 이름을 고친 구성 요소가 개체 연결과 같은 노드에 이어지는지, 랩 DB를 지웠다 다시 켠 뒤)
python reference/session4_trials.py guide extract|load|update <연습 폴더 자리> [--course 실전반] [--replay <답 기록이 든 랩 폴더>] [--review <판정 표>] [--capture <json>] [--shots <폴더>]

- 학생 랩 폴더(build_session4_labs.py --dest가 만든 것)를 연습 폴더 자리(CLAUDE.md 1절 — 저장소 밖)에 복사하고, app/features/에 강사 판을 넣고,
  .env를 KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다)로 채운 뒤 명령을 학생 조건(PYTHONUTF8 없이)으로 차례로 돌린다.
- 명령마다 터미널 출력을 <연습 폴더>/trial_log.txt에 남긴다. extract(통합반)는 --ship일 때만 뽑은 줄(output/sop_rows.csv)을 reference/session4/통합반/extract_sop_rows.csv로
  옮겨 뒤 편 실습 ZIP이 받게 한다(load의 판정 표 review_log.csv는 강사가 고른 줄을 보고 정해 같은 자리에 둔다 — 이 도구가 만들지 않는다).
- 반마다 실습 ZIP이다(build_session4_labs 머리) — 통합반 판은 실전반 판에서 실전반 몫(extra/ · 규칙 끝 줄 · 가이드 폴더 표의 extra 줄 · VS Code 2 · 3의 add)을 뺀 것이라,
  통합반 시험에는 통합반 판 폴더를, 실전반 시험에는 실전반 판 폴더를 준다(guide는 --course대로 짓는다).
- 실전반(--course 실전반): 추가 단계의 자료는 실전반 실습 ZIP의 랩 맨 위 extra/에 처음부터 든다. 추가 단계에서 학생이 Codex에게 시키는 일과 같게
  extra/의 파일을 data/의 같은 자리로 복사하고(take_extra — 같은 이름 파일은 바뀐다) 추가 단계까지 마친 강사 판(extract_files(addon=True) · load_addon_files ·
  update_addon_files)을 넣는다. extract 실전반은 끝에 열교환기 매뉴얼을 뽑아, 통합반이 받는 뽑은 줄(reference/session4/통합반/)에 그 줄만 더한 것을
  reference/session4/실전반/extract_sop_rows.csv로 둔다 — VS Code 2 랩의 extra/extracted/가 받는 것이고, 쿨러 · 정기 점검표 줄은 통합반 판과 글자까지 같아야
  앞 편 판정이 그대로 쓰인다.
- rows: 같은 문장이 여러 절에 있을 때 강사 판 추출 · section_of가 그 줄의 절을 적는지, 빈 내용이 「매뉴얼에 없음」으로 적히고 넣기에서 빠지며 제공 코드가 빈 줄을 알리는지 본다.
  판정에서 이름을 고친 구성 요소를 고치기 전 노드에 잇지 않는지, 이어지지 않은 줄의 알림이 할 일을 바로 말하는지, 갱신 랩의 db가 다시 뽑은 줄로 개체 연결 결과를 적는지도 본다.
  답을 정해 둔 가짜 ask로 부르므로 돈 · DB가 들지 않는다(학생 자료 자체의 검사는 session4_labs.row_errors — 랩을 지을 때마다 돈다).
- named: 학생 자료에는 이름을 고친 구성 요소가 없어, 판정 표의 구성 요소 다섯 줄을 일부러 고쳐(표기만 다름 · 일부만 맞음 · 여럿이 걸림 · 그래프에 없음 · 모델이 다른 설비에만 있음)
  실제로 넣고, 이은 노드가 강사 판 개체 연결(link_rows)에 그 이름을 준 결과와 같은지 본다. 갱신 랩은 다시 뽑은 뒤 랩 DB를 지우고 db → load만 해도 이어지는지 본다.
- guide(새 틀 가이드의 명령 창 대조): 지금 생성기로 그 반 판 랩을 연습 폴더 자리에 새로 짓고(build_session4_labs.make), 강사 판을 가이드 단계 차례대로 app/features/에 넣으며 그 단계의 명령을
  학생 조건으로 돌려, 가이드 명령 창의 「나온 결과」(session4_labs.SHOWN — 줄 「…」는 줄인 자리, 줄 안의 「…」는 LLM 답 · 랩 DB 포트처럼 볼 때마다 다른 자리)가
  실제 출력에 그 차례로 있는지 본다. 실전반이면 공통 단계를 마친 뒤 extra/를 data/에 넣고(take_extra) 추가 단계까지 돈다. 랩 DB는 끝에 지운다.
  LLM을 부르는 명령은 --replay로 앞서 강사 판으로 돈 랩 폴더의 답 기록(output/model_responses · .folder_mark)을 옮겨 키 없이 다시 쓴다 — 기록에 없는 요청이면
  보내지 않고 멈춘다(돈이 들지 않는다). --replay가 없으면 KEY_FILE의 키로 실제로 보낸다(유료). --capture는 출력을 json으로 남기고(가이드에 실을 줄을 고를 때),
  --shots는 명령마다의 결과 화면(output/result.html)을 그 이름으로 옮겨 둔다(녹화 크기 캡처 · 학생 자리 읽기). update의 새로 뽑힌 줄 판정은 다시 뽑은 글에 묶여 있어,
  --replay로 다른 실행의 답을 쓰면 그 실행의 판정 표를 --review로 준다(없으면 reference/session4/통합반/review_log_update.csv — 그 판정 표가 판정한 실행의 답일 때만 맞는다).
"""
from pathlib import Path
import argparse
import importlib.util
import os
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('session4_answers', HERE / 'session4_answers.py')
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
SHIPPED = HERE / 'session4'
# Windows에서 PATH의 bash는 WSL일 수 있어 Git Bash를 쓴다(이 PC). 다른 곳은 BASH_EXE로 준다
BASH = os.environ.get('BASH_EXE') or next((p for p in ('C:/Program Files/Git/bin/bash.exe',) if Path(p).exists()), 'bash')


def student_env():
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')}
    return env


def run(folder, log, *args):
    cmd = [sys.executable, 'run.py', *args, '--no-open']
    done = subprocess.run(cmd, cwd=folder, capture_output=True, env=student_env())
    text = done.stdout.decode('utf-8', errors='replace') + done.stderr.decode('utf-8', errors='replace')
    with open(log, 'a', encoding='utf-8', newline='') as f:
        f.write(f'\n$ python run.py {" ".join(args)}  (끝 코드 {done.returncode})\n{text}')
    print(f'$ python run.py {" ".join(args)} → {done.returncode}')
    return done.returncode, text


def take_extra(folder):
    """추가 단계 앞에서 학생이 Codex에게 시키는 일과 같게 — 랩 맨 위 extra/의 파일을 data/의 같은 자리로 복사한다(같은 이름 파일은 바뀐다, 규칙 파일 끝 줄).
    → 넣은 파일(extra/ 안 경로) 목록. extra/가 없으면(extra 짜임 앞의 옛 판) 멈춘다."""
    extra = Path(folder) / 'extra'
    if not extra.is_dir():
        raise SystemExit(f'{folder}: 랩 맨 위 extra/가 없습니다 — extra 짜임(build_session4_labs v3) 앞의 판입니다.')
    placed = []
    for path in sorted(extra.rglob('*')):
        if path.is_file():
            rel = path.relative_to(extra)
            target = Path(folder) / 'data' / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            placed.append(rel.as_posix())
    print(f'extra/ → data/: {", ".join(placed)}')
    return placed


def prepare(source, place, files, practical=False):
    target = Path(place) / Path(source).name
    if target.exists():
        raise SystemExit(f'{target}: 이미 있습니다 — 새 자리를 씁니다.')
    shutil.copytree(source, target)
    if practical:      # 추가 단계까지 마친 강사 판 — extra/의 자료를 data/에 넣은 폴더
        take_extra(target)
    for name, text in files.items():
        (target / 'app/features' / name).write_text(text, encoding='utf-8', newline='')
    shutil.copyfile(target / '.env.example', target / '.env')
    key = os.environ.get('KEY_FILE')
    if not key:
        raise SystemExit('KEY_FILE이 없습니다 — LLM_API_KEY= 줄이 든 저장소 밖 파일을 KEY_FILE로 줍니다.')
    subprocess.run([BASH, str(HERE / 'fill_lab_env.sh'), str(target)], check=True, env=dict(os.environ, KEY_FILE=key))
    return target


def extract(folder, log, course, ship):
    for args in (('sources',), ('chunks',), ('extract', 'HM-8'), ('extract',)):
        code, _ = run(folder, log, *args)
        if code:
            raise SystemExit(f'{" ".join(args)}가 실패했습니다 — {log}')
    if course == '실전반':      # 추가 단계 — 처음 보는 열교환기 매뉴얼을 고치지 않은 기능으로 뽑는다
        code, _ = run(folder, log, 'extract', 'HX-45')
        if code:
            raise SystemExit(f'extract HX-45가 실패했습니다 — {log}')
        import csv
        import io
        base = (SHIPPED / '통합반' / 'extract_sop_rows.csv').read_text(encoding='utf-8')
        mine = list(csv.DictReader(io.StringIO((folder / 'output/sop_rows.csv').read_text(encoding='utf-8'))))
        head = next(csv.reader(io.StringIO(base)))
        out = io.StringIO()
        w = csv.writer(out, lineterminator='\n')
        for r in mine:
            if r.get('문서_번호') == 'HX-45':
                w.writerow([r.get(k, '') for k in head])
        dest = SHIPPED / '실전반' / 'extract_sop_rows.csv'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(base + out.getvalue(), encoding='utf-8', newline='')
        print(f'VS Code 2 랩의 extra/extracted/가 받을 뽑은 줄(통합반 줄 + 열교환기 매뉴얼 줄) → {dest}')
        return
    if ship:
        dest = SHIPPED / course / 'extract_sop_rows.csv'
        dest.write_text((folder / 'output/sop_rows.csv').read_text(encoding='utf-8'), encoding='utf-8', newline='')
        print(f'뒤 편이 받을 뽑은 줄 → {dest}')


# ───────────────────── 근거 절과 빈 내용(rows) — LLM · 랩 DB 없이 ─────────────────────
ROWS_CHILD = r"""
import json, sys
sys.path.insert(0, '.')
from app.features import extract as E, load as LO
from app.utils import actions as LA, docs as D, extract_actions as EX
chunks = [c for c in EX.chunks_now(('PM-02',))]
title = {c['절'].split()[0]: c['절'] for c in chunks}
says = [('SOP-PM-22', '수행_단계', '4', '잠금을 풀고 PM-2.9 시운전 확인을 한다', '잠금을 풀고 PM-2.9 시운전 확인을 한다.'),      # 제 청크에도 앞 절(PM-2.6)에도 있는 문장
        ('SOP-PM-22', '담당_역할', '', '설비보전팀장', '승인: 설비보전팀장.'),
        ('SOP-PM-22', '안전_조건', '', '잔압 해제를 확인한다', '압력계 PS1이 0 bar인지 확인한 뒤에만 배관을 연다.'),      # 제 청크에는 없고 다른 절에만 있는 문장
        ('SOP-PM-22', '없애는_원인', '', '', ''),
        ('SOP-PM-22', '금지_사항', '', '', '허용 오차 상한을 넘기는 일정은 잡지 않는다.')]      # 근거는 있는데 내용을 빠뜨린 줄 — 없다고 적으면 거짓이 된다
def ask(prompt, form):
    if '같이_읽을_절' in form['properties']:
        return json.dumps({'SOP': ['SOP-PM-22'], '같이_읽을_절': [title['PM-2.6']]}, ensure_ascii=False)
    return json.dumps({'줄': [dict(zip(('SOP', '항목', '순서', '내용', '근거_문장'), s)) for s in says]}, ensure_ascii=False)
picked = [dict(c, 뽑음=c['절'] == title['PM-2.7']) for c in chunks]
rows = EX.numbered(EX.placed(E.extract(picked, ask), chunks))
got = {r['항목']: (r['내용'], r['근거_절'].split()[0]) if r['근거_절'] else (r['내용'], '') for r in rows}
verdicts = [{'줄': r['줄'], '판정': '채택', '내용': r['내용']} for r in rows]
fixed = [dict(v, 판정='수정', 고친_내용='점검을 마치면 잠금을 푼다', 근거_문장='잠금을 풀고 PM-2.9 시운전 확인을 한다.') if v['줄'].startswith('SOP-PM-22:안전_조건') else v for v in verdicts]
put = {p['prov']['line']: (p['text'], p['prov']['section'].split()[0]) for _, p in LO.build_statements(rows, [], fixed) if isinstance(p, dict) and 'prov' in p and 'text' in p}
note = [b for b in EX.blank_lines(rows, EX.BLANK_READ)]
both = '승인: 설비보전팀장.'
part = lambda n, item, text: {'줄': n, 'SOP': n.split(':')[0], '항목': item, '순서': '', '내용': text, '근거_문장': '', '문서_번호': 'HM-8', '판': '2', '절': ''}
three = [part('SOP-COOL-14:구성_요소:1', '구성_요소', '오일 쿨러'), part('SOP-COOL-15:구성_요소:1', '구성_요소', '오일 쿨러'), part('SOP-COOL-11:구성_요소:1', '구성_요소', '오일 쿨러')]
links = [{'줄': r['줄'], 'SOP': r['SOP'], '항목': '구성_요소', '이름': '오일 쿨러', '노드': 'HYD-01:오일 쿨러', '레이블': 'Component'} for r in three[:2]]      # 셋째 줄은 개체 연결 결과에 없다
said = [{'줄': r['줄'], '판정': '채택', '내용': r['내용']} for r in three]
said[0].update(판정='수정', 고친_내용='주 펌프 A')
sent = LO.build_statements(three, links, said)
moved = [{k: p[k] for k in ('sop', 'key', 'model')} for q, p in sent if isinstance(p, dict) and 'key' in p]
old = [p['sop'] for q, p in sent if isinstance(p, dict) and p.get('node') == 'HYD-01:오일 쿨러']
LA.GR.rows = lambda url, query, params: (None, [{'line': l['line'], 'name': l['name'], 'ok': [], 'missing': l['ids']} for l in params['lines']])
alarm = LA.unlinked_lines('', three, links, said)[0]
only = LA.unlinked_lines('', three[2:], links, said[2:])[0]
print(json.dumps({'고친 구성 요소': moved, '처음 노드에 이은 SOP': old, '이어지지 않은 줄': [list(i) for i in alarm['items']], '할 일': [k for k in ('run.py link', '넣는 기능이') if k in alarm['title']] + ['|'] + [k for k in ('run.py link', '넣는 기능이') if k in only['title']],
                  '뽑은 줄': got, '넣는 줄': put, '빈 줄 알림': [i[0] for b in note for i in b['items']],
                  'section_of': [LA.section_of(both, 'PM-02', '1', title['PM-2.9']).split()[0], LA.section_of(both, 'PM-02', '1', title['PM-2.8']).split()[0], LA.section_of(both, 'PM-02', '1', title['PM-2.9'], title['PM-2.7']).split()[0], LA.section_of('원문에 없는 문장이다.', 'PM-02', '1', title['PM-2.8'])]}, ensure_ascii=False))
"""


def quoted_check():
    """근거 문장이 원문에 있는지 보는 검사(session4_shared/docs.py quoted) — LLM이 문장 사이를 띄우지 않거나 표의 줄 둘을 한 줄로 이어 적어도 맞다고 하고(2026-12-23 녹화에서
    맞는 줄 셋을 「원문에 없음」으로 띄웠다), 말 하나 · 값 하나를 바꾼 것은 잡는지 본다."""
    spec = importlib.util.spec_from_file_location('session4_docs', HERE.parent / 'session4_shared' / 'docs.py')
    text = spec.loader.get_source('session4_docs')
    part, scope = text[text.index('def squash'):text.index('def read_json')], {}
    exec('import re\n' + part, scope)
    source = ('배관을 열기 전에 잠금을 확인한다. 확인하기 전에는 배관을 열지 않는다.\n압력계 PS1이 0 bar인지 확인한다.\n'
              '| 2,000 h | 씰 교체 | 씰 키트 1 |\n| 4,000 h | 오일 분석 | 같음 |\n| 8,000 h | 펌프 분해 점검 | 작동유 |\n')
    right = ('확인하기 전에는 배관을 열지 않는다.압력계 PS1이 0 bar인지 확인한다.', '2,000 h | 씰 교체 | 씰 키트 1 | 8,000 h | 펌프 분해 점검 | 작동유')
    wrong = ('확인하기 전에는 배관을 연다.압력계 PS1이 0 bar인지 확인한다.', '압력계 PS1이 1 bar인지 확인한다.', '2,000 h | 씰 교체 | 씰 키트 3 | 8,000 h | 펌프 분해 점검 | 작동유')
    missed = [s for s in right if not scope['quoted'](s, source)] + [s for s in wrong if scope['quoted'](s, source)]
    if missed:
        raise SystemExit('근거 문장 검사가 어긋남\n  ' + '\n  '.join(missed))


def rows_check(place):
    """적재 랩(통합반 판)에 강사 판 추출 · 넣기를 넣고 정해 둔 답으로 돌린다 → 어긋나면 그 이름과 값을 대며 멈춘다."""
    import json
    import build_session4_labs as B4
    import session4_labs as L4
    folder = Path(place) / L4.LABS['load'][0]
    if folder.exists():
        raise SystemExit(f'{folder}: 이미 있습니다 — 새 자리를 씁니다.')
    B4.make('load', folder, '통합반')      # 여기서 학생 자료도 row_errors를 거친다
    put(folder, {**A.extract_files(), **A.load_files()})
    done = subprocess.run([sys.executable, '-X', 'utf8', '-c', ROWS_CHILD], cwd=folder, capture_output=True)
    if done.returncode:
        raise SystemExit(done.stderr.decode('utf-8', errors='replace')[-1500:])
    got = json.loads(done.stdout.decode('utf-8').strip().splitlines()[-1])
    want = {'뽑은 줄': {'수행_단계': ['잠금을 풀고 PM-2.9 시운전 확인을 한다', 'PM-2.7'], '담당_역할': ['설비보전팀장', 'PM-2.7'], '안전_조건': ['잔압 해제를 확인한다', 'PM-2.6'],
                      '없애는_원인': ['매뉴얼에 없음', ''], '금지_사항': ['', 'PM-2.3']},
            '넣는 줄': {'SOP-PM-22:수행_단계:4': ['잠금을 풀고 PM-2.9 시운전 확인을 한다', 'PM-2.7'], 'SOP-PM-22:담당_역할:1': ['설비보전팀장', 'PM-2.7'],
                      'SOP-PM-22:안전_조건:1': ['점검을 마치면 잠금을 푼다', 'PM-2.7']},
            '고친 구성 요소': [{'sop': 'SOP-COOL-14', 'key': '주펌프a', 'model': 'HPP-45A'}], '처음 노드에 이은 SOP': ['SOP-COOL-15'],
            '이어지지 않은 줄': [['SOP-COOL-14:구성_요소:1', '「주 펌프 A」 — 이어진 노드가 없어요'], ['SOP-COOL-15:구성_요소:1', '「오일 쿨러」 — 이어진 노드가 없어요'],
                          ['SOP-COOL-11:구성_요소:1', '「오일 쿨러」 — 개체 연결 결과에 이 줄이 없어요']], '할 일': ['run.py link', '넣는 기능이', '|', 'run.py link'],
            '빈 줄 알림': ['SOP-PM-22:금지_사항:1'], 'section_of': ['PM-2.5', 'PM-2.8', 'PM-2.7', '']}
    wrong = [f'{key} {k}: {g.get(k)} — {w.get(k)}이어야 함' for key, value in want.items() for w, g in [tuple(v if isinstance(v, dict) else dict(enumerate(v)) for v in (value, got[key]))]
             for k in {**w, **g} if w.get(k) != g.get(k)]
    if wrong:
        raise SystemExit('근거 절 · 빈 내용 · 구성 요소가 어긋남\n  ' + '\n  '.join(wrong))
    update = Path(place) / L4.LABS['update'][0]      # 다시 뽑은 줄(output/sop_rows.csv)이 있는 갱신 랩에서 빈 랩 DB를 채운다
    B4.make('update', update, '통합반')
    done = subprocess.run([sys.executable, '-X', 'utf8', '-c', REBUILD_CHILD], cwd=update, capture_output=True)
    if done.returncode or done.stdout.decode('utf-8').strip().splitlines()[-1] != '있음':
        raise SystemExit('갱신 랩: 랩 DB를 새로 채우자 다시 뽑은 줄이 개체 연결 결과(output/links.csv)에서 빠졌습니다\n' + done.stderr.decode('utf-8', errors='replace')[-900:])
    quoted_check()
    print('근거 절 · 빈 내용 · 구성 요소 확인 —', ' · '.join(f'{k} {len(v)}' for k, v in want.items()), '· 갱신 랩의 개체 연결 결과 있음')


REBUILD_CHILD = r"""
import sys
sys.path.insert(0, '.')
from app.utils import actions as UA, docs as D, load_actions as LA
rows = [r for _, r in D.table(LA.EXTRACTED)]
fresh = dict(next(r for r in rows if r['항목'] == '구성_요소'), 줄='SOP-COOL-11:구성_요소:9')      # 새 판에서 다시 뽑혀 이름이 새로 붙은 줄
D.write_table(LA.ROWS_FILE, list(rows[0]), rows + [fresh])
UA.GR.nodes = lambda url: {'Component': [{'id': 'HYD-01:주 펌프 (A)', 'name': '주 펌프 (A)', 'asset': 'HYD-01'}], 'Asset': [{'id': 'HYD-01', 'model': 'HPP-45A'}], 'Part': []}
UA.GR.send = lambda url, query, params=None: ({}, None)
UA.rebuild('')
print('있음' if any(l['줄'] == fresh['줄'] for l in LA.links_now()) else '없음')
"""


# ───────────────────── 이름을 고친 구성 요소(named) — 랩 DB만 ─────────────────────
RENAME = {'SOP-COOL-14:구성_요소:1': '주 펌프 A', 'SOP-COOL-15:구성_요소:1': '흡입 스트레이너 망', 'SOP-FAN-11:구성_요소:1': '쿨러', 'SOP-PM-11:구성_요소:1': '축 씰부', 'SOP-PM-12:구성_요소:1': '수냉 열교환기'}
NAMED_CHILD = r"""
import csv, json, sys
sys.path.insert(0, '.')
from app.features import link as K
from app.utils import actions as LA, docs as D
rename = json.loads(sys.argv[1]); url = LA.GR.ready(); nodes = json.loads(open('output/nodes_before.json', encoding='utf-8').read())
rows = [dict(r, 내용=rename[r['줄']]) for r in LA.current_rows() if r['줄'] in rename]
want = {}
for l in K.link_rows(rows, nodes): want.setdefault(l['SOP'], set()).update({l['노드']} - {''})      # 같은 이름을 개체 연결에 주면 잇는 노드
_, got = LA.GR.rows(url, 'MATCH (p:Skill)-[:WORKS_ON]->(c:Component) RETURN p.id AS sop, collect(c.id) AS ids')
got = {r['sop']: set(r['ids']) for r in got}
print(json.dumps({r['SOP']: [r['내용'], sorted(want.get(r['SOP'], [])), sorted(got.get(r['SOP'], []))] for r in rows}, ensure_ascii=False))
"""


def named_check(place):
    """판정 표의 구성 요소 이름을 일부러 고쳐 실제로 넣고, 이은 노드가 개체 연결의 기준과 같은지 본다. 이어 갱신 랩에서 랩 DB를 지웠다 다시 켠 길을 본다 → 어긋나면 멈춘다."""
    import csv
    import io
    import json
    import build_session4_labs as B4
    import session4_labs as L4
    place = Path(place); lab, again = place / L4.LABS['load'][0], place / L4.LABS['update'][0]
    if lab.exists() or again.exists():
        raise SystemExit(f'{place}: 이미 있습니다 — 새 자리를 씁니다.')

    def go(folder, *args):
        code, text = run(folder, folder / 'trial_log.txt', *args)
        if code:
            raise SystemExit(f'python run.py {" ".join(args)}가 멈췄습니다 — {folder / "trial_log.txt"}')
        return text

    def reviews(folder, change):
        text = (SHIPPED / '통합반' / 'review_log.csv').read_text(encoding='utf-8')
        rows = list(csv.DictReader(l for l in text.splitlines(True) if not l.startswith('#')))
        for r in rows:
            if r['줄'] in change:
                r.update(판정='수정', 고친_내용=change[r['줄']], 까닭='시험 — 구성 요소 이름을 고침')
        out = io.StringIO()
        w = csv.DictWriter(out, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        (folder / 'app/features/review_log.csv').write_text(out.getvalue(), encoding='utf-8', newline='')

    try:
        B4.make('load', lab, '통합반')
        put(lab, A.load_files())
        reviews(lab, RENAME)
        go(lab, 'db')
        subprocess.run([sys.executable, '-X', 'utf8', '-c', "import json, sys; sys.path.insert(0, '.')\nfrom app.utils import actions as LA\n"
                        "open('output/nodes_before.json', 'w', encoding='utf-8').write(json.dumps(LA.GR.nodes(LA.GR.ready()), ensure_ascii=False))"], cwd=lab, check=True)
        go(lab, 'link')
        code, held = run(lab, lab / 'trial_log.txt', 'load')
        if not code or '아직 넣지 않았어요' not in held or 'SOP-FAN-11:구성_요소:1 — ' not in held:
            raise SystemExit('빠지는 줄이 있는데 넣기가 멈추지 않았습니다 — ' + held[:600])
        text = go(lab, 'load', '--anyway')
        done = subprocess.run([sys.executable, '-X', 'utf8', '-c', NAMED_CHILD, json.dumps(RENAME, ensure_ascii=False)], cwd=lab, capture_output=True)
        if done.returncode:
            raise SystemExit(done.stderr.decode('utf-8', errors='replace')[-1500:])
        got = json.loads(done.stdout.decode('utf-8').strip().splitlines()[-1])
        for sop, (name, want, have) in got.items():
            print(f'  {sop} 「{name}」 → {have or "잇지 않음"}')
        wrong = [f'{sop} 「{name}」: 이은 노드 {have} — 개체 연결은 {want}' for sop, (name, want, have) in got.items() if want != have]
        told = [line for line in RENAME if f'{line} — ' in text]      # 여럿이 걸려 잇지 않은 줄만 알려야 한다
        if wrong or told != ['SOP-FAN-11:구성_요소:1']:
            raise SystemExit('이름을 고친 구성 요소가 어긋남\n  ' + '\n  '.join(wrong + [f'알린 줄 {told} — SOP-FAN-11:구성_요소:1만이어야 함']))
        again_text = go(lab, 'load', '--anyway')
        if '새로 생긴 노드' in again_text or '새로 생긴 관계' in again_text:
            raise SystemExit('다시 넣자 노드 · 관계가 또 생겼습니다 — ' + again_text.splitlines()[0])
        drop_db(lab)
        go(lab, 'db')      # 랩 DB를 지웠다 다시 켠 학생 — 개체 연결 결과는 폴더에 남아 있어 load만 하면 된다
        back = go(lab, 'load', '--anyway')
        told = [line for line in back.splitlines() if '— 이어진 노드가 없어요' in line or '이 줄이 없어요' in line]
        if len(told) != 1:
            raise SystemExit('적재 랩: 랩 DB를 다시 켠 뒤 넣자 이어지지 않은 줄이 달라졌습니다\n' + '\n'.join(told[:6]))
    finally:
        drop_db(lab)
    try:
        B4.make('update', again, '통합반')
        rows = list(csv.DictReader(io.StringIO((again / 'data/extracted/sop_rows.csv').read_text(encoding='utf-8'))))
        for r in rows:      # 새 판에서 다시 뽑혀 줄 이름이 바뀐 것처럼 — 앞 편 줄의 개체 연결 결과에는 없는 이름이다
            if r['SOP'] == 'SOP-COOL-11' and r['항목'] == '구성_요소':
                r['줄'] = 'SOP-COOL-11:구성_요소:2'
        (again / 'output').mkdir(exist_ok=True)
        for path, items in ((again / 'output/sop_rows.csv', rows),):
            with open(path, 'w', encoding='utf-8', newline='') as f:
                w = csv.DictWriter(f, list(items[0]), lineterminator='\n')
                w.writeheader()
                w.writerows(items)
        log = again / 'app/features/review_log.csv'
        log.write_text(log.read_text(encoding='utf-8').replace('SOP-COOL-11:구성_요소:1,', 'SOP-COOL-11:구성_요소:2,'), encoding='utf-8', newline='')
        go(again, 'db')
        text = go(again, 'load')
        if '넣은 지식과 이어지지 않았어요' in text:
            raise SystemExit('갱신 랩: 다시 뽑은 뒤 랩 DB를 새로 켜면 이어지지 않는 줄이 생깁니다\n' + '\n'.join(l for l in text.splitlines() if '이어지지' in l or '없어요' in l))
    finally:
        drop_db(again)
    print('이름을 고친 구성 요소 다섯이 개체 연결과 같은 노드에 이어졌고, 랩 DB를 다시 켠 뒤에도 이어짐(적재 · 갱신)')


# ───────────────────── 새 틀 가이드의 명령 창 대조(guide) ─────────────────────
def put(folder, files):
    for name, text in files.items():
        (folder / 'app/features' / name).write_text(text, encoding='utf-8', newline='')


def drop_db(folder):
    """그 폴더의 랩 DB 컨테이너를 익명 볼륨째 지우고 지워졌는지 본다."""
    import json
    state = folder / '.lab_connection.json'
    if not state.is_file():
        return
    name = json.loads(state.read_text(encoding='utf-8'))['container']
    subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True)
    if subprocess.run(['docker', 'inspect', name], capture_output=True).returncode == 0:
        raise SystemExit(f'{name}: 랩 DB 컨테이너가 지워지지 않았습니다.')
    print(f'랩 DB {name} 지움')


def trace(folder, query):
    """넣어 둔 지식 따라가기 쿼리(Neo4j Browser에 넣는 글)를 이 폴더의 랩 DB에 보내 → (열 이름, 줄들). 오류면 멈춘다."""
    import json
    import urllib.request
    state = json.loads((folder / '.lab_connection.json').read_text(encoding='utf-8'))
    info = json.loads(subprocess.run(['docker', 'inspect', state['container']], capture_output=True, text=True).stdout)[0]
    url = 'http://127.0.0.1:' + info['NetworkSettings']['Ports']['7474/tcp'][0]['HostPort'] + '/db/neo4j/tx/commit'
    body = json.dumps({'statements': [{'statement': query}]}).encode()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(urllib.request.Request(url, body, {'Content-Type': 'application/json'}), timeout=60) as r:
        data = json.loads(r.read())
    if data.get('errors'):
        raise SystemExit(f'따라가기 쿼리가 돌지 않았습니다 — {data["errors"][0].get("message")}')
    result = data['results'][0]
    return result['columns'], [row['row'] for row in result['data']]


def guide(lab, place, course, replay, shots=None, review=None, out=None):
    """가이드 단계 차례대로 강사 판을 넣고 학생 조건으로 돌린 출력 → {명령 창 이름: 출력 글}. 이름은 session4_labs.SHOWN의 이름과 같다.
    out을 주면 돈 명령마다 거기에 채운다 — 중간에 멈춰도(LLM 답 기록이 없는 요청 같은) 그때까지의 출력을 대조할 수 있게."""
    import session4_labs as L4
    import build_session4_labs as B4
    name = L4.LABS[lab][0]
    folder = Path(place) / name
    if folder.exists():
        raise SystemExit(f'{folder}: 이미 있습니다 — 새 자리를 씁니다.')
    B4.make(lab, folder, course)      # 그 반 판 — 통합반은 실전반 몫(extra/ · add 등)을 뺀 판
    shutil.copyfile(folder / '.env.example', folder / '.env')      # 키 칸은 빈 채 — 키는 아래에서 KEY_FILE로만
    if replay:
        source = Path(replay) / 'output'
        (folder / 'output').mkdir(exist_ok=True)
        shutil.copytree(source / 'model_responses', folder / 'output/model_responses')
        shutil.copyfile(source / '.folder_mark', folder / 'output/.folder_mark')
    elif lab in ('extract', 'update'):
        key = os.environ.get('KEY_FILE')
        if not key:
            raise SystemExit('LLM을 부르는 편입니다 — --replay(앞선 강사 판 실행의 답 기록) 또는 KEY_FILE(유료)을 줍니다.')
        subprocess.run([BASH, str(HERE / 'fill_lab_env.sh'), str(folder)], check=True, env=dict(os.environ, KEY_FILE=key))
    log = folder / 'trial_log.txt'
    out = {} if out is None else out

    def go(key, *args, files=None, code=0):
        if files:
            put(folder, files)
        got, text = run(folder, log, *args)
        if got != code:
            raise SystemExit(f'{key}: python run.py {" ".join(args)}의 끝 코드가 {got}입니다({code}이어야 함) — {log}')
        if args[:1] == ('load',) and ('그래프에 남지 않았어요' in text or '넣은 지식과 이어지지 않았어요' in text):
            raise SystemExit(f'{key}: 넣기는 끝났지만 승인한 줄이 모두 그래프에 있지 않습니다(강사 판이면 헛알림인지부터 봅니다) — {log}')
        out[key] = '\n'.join(text.splitlines())
        if shots:
            Path(shots).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / 'output/result.html', Path(shots) / f'{lab}-{key}.html')

    E = A.extract_files()
    try:
        if lab == 'extract':
            go('01')
            go('03', 'sources', files={'source_choice.csv': E['source_choice.csv'], 'sources.py': E['sources.py']})
            go('04', 'chunks', files={'chunks.py': E['chunks.py']})
            go('08', 'extract', 'HM-8', files={k: E[k] for k in ('extract.py', 'extract_prompt.md', 'context_prompt.md')})
            go('08b', 'extract')
            go('09', 'extract', 'PM-02')
            go('09b', 'extract')      # 지시를 다 고친 뒤 두 문서를 다시 — 쿨러도 마지막 기능으로
            if course == '실전반':
                take_extra(folder)
                go('10', 'extract', 'HX-45', files={'source_choice.csv': A.extract_files(addon=True)['source_choice.csv']})
        elif lab == 'load':
            go('01')
            go('02', 'db')
            go('03', 'link', files={'link.py': A.LINK})
            go('04', 'pick', files={'review_pick.py': A.PICK})
            go('05', 'pick', files={'review_log.csv': (SHIPPED / '통합반' / 'review_log.csv').read_text(encoding='utf-8')})
            put(folder, {'expected_answers.csv': A.EXPECTED})      # 6단계 — 답안지는 판정 뒤, 넣기 앞에 만든다
            go('08', 'load', files={'load.py': A.LOAD})
            go('09', 'ask', files={'questions.cypher': A.QUESTIONS})
            if course == '실전반':
                take_extra(folder)
                go('10a', 'link')
                go('10b', 'pick', files={'review_log.csv': (SHIPPED / '실전반' / 'review_log.csv').read_text(encoding='utf-8')})
                go('10c', 'load', files=A.load_addon_files())
                go('10d', 'add')
                go('10e', 'ask')
        else:
            go('01')
            go('02', 'db')
            columns, rows = trace(folder, L4.TRACE_QUERY)
            assert rows and columns == ['항목', '내용', '근거_문장', '절', '문서와_판', '판정', '까닭', '판정한_사람', '판정한_때'], ('따라가기 쿼리', columns, rows[:2])
            out['02-trace'] = '\n'.join(' | '.join('' if v is None else str(v) for v in row) for row in rows)
            go('03a', 'diff')
            go('03b', 'changed', files={'changed.cypher': A.CHANGED})
            go('05', 'reextract')
            go('06a', 'pick')
            verdicts = Path(review) if review else SHIPPED / '통합반' / 'review_log_update.csv'
            go('06b', 'load', files={'review_log.csv': verdicts.read_text(encoding='utf-8'), 'load.py': A.LOAD_V2})
            go('07', 'ask', files={'expected_answers.csv': A.EXPECTED_UPDATE})      # 답안지 질문 2를 새 판으로 고친 뒤 같은 질문을 다시 묻는다 — 가이드 7단계(부탁 OURS)의 차례
            if course == '실전반':
                take_extra(folder)
                go('08a', 'load', files=A.update_addon_files())
                go('08b', 'ask')
    finally:
        drop_db(folder)
    return out


def shown_in(shown, text, label):
    """가이드 명령 창의 결과가 실제 출력에 그 차례로 있는가 — 줄 「…」는 건너뛴 줄들이고, 줄 안의 「…」는 볼 때마다 다른 자리(LLM 답의 수 · 랩 DB 포트)다.
    「…」 밖의 글은 글자까지 같아야 한다 — 실제 출력 줄에서 차례대로 찾는다."""
    import re
    lines, i = text.splitlines(), 0
    for want in (l for l in shown.split('\n') if l != '…'):
        pattern = re.compile('.*?'.join(map(re.escape, want.split('…'))))
        while i < len(lines) and not pattern.fullmatch(lines[i]):
            i += 1
        assert i < len(lines), (label, '가이드 명령 창의 줄이 실제 출력에 없거나 차례가 다름', want)
        i += 1


def verify(lab, out, course, stopped=None):
    """session4_labs.SHOWN(실습 가이드)과, 실전반이면 EXTRA_SHOWN(추가 단계 가이드)의 그 편 결과가 실제 출력에 있는지 — 실은 명령 창을 돌리지 않았으면 멈춘다.
    stopped = 명령 차례가 중간에 멈춘 까닭 — 그때까지 돈 명령 창만 대조하고, 돌리지 못한 것을 대며 실패로 끝낸다."""
    import session4_labs as L4
    shown = dict(L4.SHOWN[lab], **(L4.EXTRA_SHOWN[lab] if course == '실전반' else {}))
    lacking = sorted(k for k in shown if k not in out)
    if stopped:
        for key in (k for k in shown if k in out):
            shown_in(shown[key], out[key], f'{lab} 가이드 {key}')
        raise SystemExit(f'가이드 {lab}: 돈 명령 창 {sorted(k for k in shown if k in out)}은 실제 출력에 있음. 돌리지 못한 명령 창 {lacking} — {stopped}')
    if lacking:
        raise SystemExit(f'가이드에 실었는데 돌리지 않은 명령 창: {lacking}')
    for key, text in shown.items():
        shown_in(text, out[key], f'{lab} 가이드 {key}')
    skipped = '' if course == '실전반' else f' — 추가 단계 가이드의 {len(L4.EXTRA_SHOWN[lab])}곳은 --course 실전반으로 본다'
    print(f'가이드 {lab}: 명령 창의 결과 {len(shown)}곳({", ".join(shown)})이 실제 출력에 그 차례로 있음{skipped}')


def main():
    sys.path.insert(0, str(HERE.parent))      # session4_labs(실습시작/) — guide가 쓴다
    if sys.argv[1:2] == ['rows'] and len(sys.argv) == 3:
        rows_check(sys.argv[2])
        return
    if sys.argv[1:2] == ['named'] and len(sys.argv) == 3:
        named_check(sys.argv[2])
        return
    if sys.argv[1:2] == ['guide']:
        parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        parser.add_argument('guide')
        parser.add_argument('lab', choices=('extract', 'load', 'update'))
        parser.add_argument('place', type=Path)
        parser.add_argument('--course', default='통합반', choices=('통합반', '실전반'))
        parser.add_argument('--replay', type=Path, help='LLM 답 기록(output/model_responses · .folder_mark)이 든, 앞서 강사 판으로 돈 랩 폴더 — 키 없이 다시 쓴다')
        parser.add_argument('--review', type=Path, help='update만: 새로 뽑힌 줄까지 판정한 판정 표 — --replay로 쓴 실행의 판정 표')
        parser.add_argument('--capture', type=Path, help='명령 창 이름마다의 실제 출력을 이 json에 남긴다')
        parser.add_argument('--shots', type=Path, help='명령마다의 결과 화면을 이 폴더에 <편>-<이름>.html로 옮겨 둔다')
        args = parser.parse_args()
        out = {}
        try:
            guide(args.lab, args.place, args.course, args.replay, args.shots, args.review, out)
        except SystemExit as stop:
            if args.capture:
                raise
            verify(args.lab, out, args.course, stopped=str(stop))
        if args.capture:
            import json
            args.capture.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8', newline='')
            print(f'출력: {args.capture}')
            return
        verify(args.lab, out, args.course)
        return
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('lab', choices=('extract', 'load', 'update'))
    parser.add_argument('folder', type=Path)
    parser.add_argument('place', type=Path)
    parser.add_argument('--course', default='통합반', choices=('통합반', '실전반'))
    parser.add_argument('--steps', help='load · update만: 돌릴 명령을 쉼표로(기본은 모두). 판정 표를 쓰기 전에 pick까지 돌리고, 판정 표를 둔 뒤 load부터 다시 부른다')
    parser.add_argument('--reuse', action='store_true', help='연습 폴더 자리에 이미 만든 폴더를 그대로 쓴다(--steps로 나눠 돌릴 때)')
    parser.add_argument('--review', type=Path, help='판정 표(review_log.csv)를 app/features/에 두고 돌린다 — 강사가 고른 줄을 보고 정한 판정')
    parser.add_argument('--ship', action='store_true', help='extract 통합반만: 뽑은 줄을 뒤 편 실습 ZIP이 받는 자리에 둔다')
    args = parser.parse_args()
    practical = args.course == '실전반'
    files = {'extract': A.extract_files(addon=practical),
             'load': A.load_addon_files() if practical else A.load_files(),
             'update': {**A.update_files(), **A.update_addon_files()} if practical else A.update_files()}[args.lab]
    folder = Path(args.place) / Path(args.folder).name if args.reuse else prepare(args.folder, args.place, files, practical)
    if not folder.exists():
        raise SystemExit(f'{folder}: 없습니다 — --reuse는 앞서 만든 폴더에만 씁니다.')
    if args.review:
        shutil.copyfile(args.review, folder / 'app/features/review_log.csv')
    log = folder / 'trial_log.txt'
    if args.lab == 'extract':
        extract(folder, log, args.course, args.ship)
    else:
        steps = (('db', 'link', 'pick', 'load') + (('add',) if practical else ()) + ('ask',)) if args.lab == 'load' else \
                ('db', 'diff', 'changed', 'reextract', 'pick', 'load', 'ask')
        if args.steps:
            asked = args.steps.split(',')
            unknown = [s for s in asked if s not in steps]
            if unknown:
                raise SystemExit(f'--steps: 이 편에 없는 명령 {", ".join(unknown)} — 있는 것: {", ".join(steps)}')
            steps = asked
        for step in steps:
            code, _ = run(folder, log, step)
            if code:
                raise SystemExit(f'{step}가 실패했습니다 — {log}')
    print(f'기록: {log}')


if __name__ == '__main__':
    main()
