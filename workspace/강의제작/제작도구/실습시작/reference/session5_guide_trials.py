"""5회차 학생 가이드(session5_lab_guides — 새 틀)의 강사 참조 시험 — 명령 창에 실은 결과가 지금 판 배관의 실제 출력인가(3회차 reference/session3_trials의 guide05 · guide06과
같은 뜻). LLM을 부르지 않는다(돈이 들지 않는다) — 에이전트를 부르는 명령은 이 PC의 가짜 중계(reference/session5_completed_trials.Relay)로 돌린다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session5_guide_trials.py --out <작업 아래 새 폴더>

- 지금 생성기로 두 랩의 두 반 판(실전반 판은 추가 단계 자료가 랩 맨 위 extra/에, 통합반 판은 실전반 몫을 뺀 것)과 실전반에만 내는 추가 단계 가이드를
  --out/built/<과정>에 짓는다(build_course · write_extra_guide).
- 랩 · 과정마다 학생 폴더 사본(--out/run/<과정>/<랩>)에서 학생 조건(UTF-8 모드 꺼짐 · cp949 파이프)으로 가이드 차례대로 명령을 친다: load → 강사 판 기능을 얹고 tools →
  .env를 가짜 중계로 채워 agent 명령들 → 실전반만 추가 단계의 명령(extra/는 처음부터 있어 풀 것이 없다). 명령마다 가이드 명령 창의 결과
  (session5_lab_guides.SHOWN)에서 「…」 밖의 줄이 실제 출력에 그 차례로 있는지 본다. 가이드가 싣는 결과는 LLM의 답과 상관없이 늘 같은 줄(경보 줄 · 결과 화면 줄 ·
  랩 DB 줄)뿐이라 가짜 중계로 재도 학생 화면과 같다 — 경보 줄의 「LLM」은 키가 있을 때의 말이고, 가짜 중계도 키를 채워 부른다.
- 지은 가이드에서: 절 이름이 단계 이름과 같고(lab_guide.headings), 「정답 보기」의 부탁 글이 흐름 정본의 그 단계 글과 차례까지 같고, 명령 창의 명령이 COMMANDS와 같으며,
  추가 단계 가이드는 실습 가이드 다음 번호부터 센다. 실습 ZIP에는 실습 가이드가 들고(실전반은 extra/도 생성기가 정한 그대로, 통합반은 extra/가 없다) 추가 단계 가이드는 들지 않는다.
- 제공 코드가 extra/를 읽지 않는지(코딩랩 물음 5 — extra/가 있는 실전반 판에서 잰다): 가짜 중계가 받은 글(LLM에 가는 지시 · 도구 목록 · 경보 · 도구 결과)을 명령마다 모아, 공통 단계 명령이 보낸 글에
  추가 단계 자료의 표식(EXTRA_MARKS)이 하나도 없는지 본다. 검사가 잡는지는 추가 단계에서 8호기 경보(agent 6)를 돌린 글에 8호기 표식이 잡히는 것으로 본다.
- 검사가 실제로 잡는지: 가이드 결과의 숫자 하나(노드 248개)와 경보 줄 하나(걸음 한도)를 일부러 틀리게 바꾼 글을 같은 출력에 대면 멈춰야 한다.
- 띄운 랩 DB 컨테이너는 끝에 docker rm -f -v로 지우고(생성기 remove_lab_db) 지워졌는지 본다.
결과: --out/결과.json(항목마다 통과 · 실패), --out/출력/<과정>_<랩>_<명령>.txt(실제 출력 전부). 실패가 있으면 종료 1.
"""
from pathlib import Path
import argparse
from http.server import ThreadingHTTPServer
import html
import io
import json
import re
import shutil
import sys
import threading
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_session5_projects as B      # noqa: E402
import lab_guide as L                     # noqa: E402
import session5_completed_trials as CT    # noqa: E402 — 가짜 중계(Relay · KEY · MODEL)
import session5_lab_guides as G           # noqa: E402
import data_session5_practical as DP      # noqa: E402 — 추가 단계 자료의 표식(MARKS)
from project_layout import EXTRA_FOLDER   # noqa: E402

STUDENT = {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp949', 'PYTHONWARNDEFAULTENCODING': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
# 가이드 차례대로 칠 명령 — (SHOWN 이름, 그 앞에 할 일). 'features' = 강사 판 기능을 얹는다(학생이 Codex와 만든 자리), 'env' = .env를 가짜 중계로,
# ('turns', n) · ('cypher', 쿼리) = 학생이 손으로 바꾸는 것(걸음 한도 · Neo4j Browser에서 그래프의 기준 — session5_guide_requests_trial.edit_record),
# 'extra' = 여기부터 추가 단계(실전반 판에만 — extra/는 처음부터 있다. 그 앞의 명령이 공통 단계이고 통합반 판은 거기까지 친다)
PLAN = {'cause': [('load', ()), ('tools', ('features',)), ('all', ('env',)), ('three', (('turns', 3),)), ('one', (('turns', 10), ('cypher', G.LOWER))),
                  ('without', ()), ('asset', ()), ('add-unit', ('extra',)), ('alarm6', ()), ('all+6', ())],
        'handover': [('load', ()), ('first', ('env',)), ('tools', ('features',)), ('all', ()), ('again', ()), ('again', ('extra',))]}
# 가짜 중계가 받은 글에서 찾을 추가 단계 자료의 표식 — 생성기 extra_errors의 표식(DP.MARKS)에 그 자료에만 있는 이름(8호기 열교환기 지식 · 정비 표준 작업)과 자리 이름을 더한다
EXTRA_MARKS = {'cause': (*DP.MARKS['cause'], 'fm:hx-cooling-loss', 'SOP-HX-', 'new_unit', EXTRA_FOLDER + '/'),
               'handover': (*DP.MARKS['handover'], 'task_standards', 'stop_h', EXTRA_FOLDER + '/')}


class Recorder(CT.Relay):
    """가짜 중계(CT.Relay와 같은 답)에 받은 요청 글을 차례대로 남기는 것을 더한다 — 그 글이 곧 LLM에 가는 글이다."""
    def __init__(self):
        ThreadingHTTPServer.__init__(self, ('127.0.0.1', 0), Keep)
        self.count, self.problems, self.bodies = 0, [], []


class Keep(CT.Handler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        self.server.bodies.append(raw.decode('utf-8'))
        self.rfile = io.BytesIO(raw)
        self.headers.replace_header('Content-Length', str(len(raw)))
        super().do_POST()


def marks_in(bodies, marks):
    """받은 글 묶음 → {표식: 그 표식이 든 글 수}(든 것만)."""
    return {m: n for m in marks if (n := sum(m in b for b in bodies))}


class Checks(CT.Checks):
    pass


def run(folder, command, out, label):
    """학생 조건으로 python run.py … → 출력(실행 기록 파일에도 남긴다). --no-open은 결과 화면을 띄우지 않으려고 붙인다(출력 줄은 같다)."""
    import os
    import subprocess
    args = command.split()[2:] + (['--no-open'] if command.split()[2] == 'agent' else [])
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')} | STUDENT
    p = subprocess.run([sys.executable, 'run.py', *args], cwd=folder, capture_output=True, env=env, timeout=600)
    text = (p.stdout + p.stderr).decode('utf-8', 'replace').replace('\r\n', '\n')
    (out / '출력').mkdir(parents=True, exist_ok=True)
    (out / '출력' / f'{label}.txt').write_text(f'$ {command}\n(끝 코드 {p.returncode})\n{text}', encoding='utf-8', newline='\n')
    return p.returncode, text


def shown_in(shown, text):
    """가이드 명령 창의 결과(「…」는 줄인 자리)가 실제 출력에 그 차례로 있는가 → 없는 줄(없으면 None). 「…」 밖의 줄을 실제 출력 줄에서 차례대로 찾는다.
    줄 끝의 「…」는 PC마다 다른 뒤를 줄인 것이다(Browser: http://127.0.0.1:…) — 그 앞까지가 같은지 본다."""
    lines, i = text.splitlines(), 0
    for want in (l for l in shown.split('\n') if l != '…'):
        while i < len(lines) and not (lines[i].startswith(want[:-1]) if want.endswith('…') else lines[i] == want):
            i += 1
        if i == len(lines):
            return want
        i += 1
    return None


def answers_by_step(page_html):
    """지은 가이드 → {단계 번호: [정답 보기의 글 …]}."""
    out = {}
    for no, body in re.findall(r'<section class="step" id="s(\d+)"[^>]*>(.*?)</section>', page_html, re.S):
        m = re.search(r'<details class="answer">(.*?)</details>', body, re.S)
        if m:
            out[int(no)] = [html.unescape(x) for x in re.findall(r'<pre>(.*?)</pre>', m[1], re.S)]
    return out


def commands_by_step(page_html):
    return {int(no): [html.unescape(x) for x in re.findall(r'<div class="term"><div class="copy[^"]*"><pre>(.*?)</pre>', body, re.S)]
            for no, body in re.findall(r'<section class="step" id="s(\d+)"[^>]*>(.*?)</section>', page_html, re.S)}


def check_page(c, course, key, page_html, steps, start):
    """절 이름 · 정답 보기의 부탁 글(흐름 정본) · 명령 창의 명령."""
    label = f'{course} {key}{" 추가 단계" if start > 1 else ""}'
    c(f'{label} 가이드 — 절 이름이 단계 이름과 같다', L.headings(page_html) == [s['name'] for s in steps], (L.headings(page_html), [s['name'] for s in steps]))
    c(f'{label} 가이드 — 첫 번호 {start}', L.first_number(page_html) == start, L.first_number(page_html))
    flow = G.flow_asks(key)
    got = answers_by_step(page_html)
    want = {start + i: [a for a in s['answer']] for i, s in enumerate(steps) if s['answer']}
    c(f'{label} 가이드 — 정답 보기의 글이 지은 단계와 같다(그린 HTML에서 읽음)', got == want, (sorted(got), sorted(want)))
    texts = [t for no in sorted(got) for t in got[no]]
    pool = [t for k, v in flow.items() if (k == G.ADD) == (start > 1) for t in v]
    c(f'{label} 가이드 — 정답 보기의 글이 흐름 정본의 그 절 부탁 글과 차례까지 같다({len(pool)}개)', texts == pool, (len(texts), len(pool)))
    cmds = [x for no in sorted(commands_by_step(page_html)) for x in commands_by_step(page_html)[no]]
    known = {*G.COMMANDS.values(), G.LOWER}
    c(f'{label} 가이드 — 명령 창의 명령이 가이드 명령표 안의 것', cmds and set(cmds) <= known, sorted(set(cmds) - known))


def lab_trial(c, key, course, built, out, relay):
    """한 과정 판 랩 하나를 가이드 차례대로 돈다(통합반은 추가 단계 앞까지) → (명령 출력 {SHOWN 이름: 출력},
    가짜 중계가 받은 글 {'공통' | '추가': [글 …], 명령마다 {SHOWN 이름: [글 …]}})."""
    name, port = B.LABS[key]['name'], relay.server_address[1]
    folder = out / 'run' / course / name
    shutil.copytree(built / course / name, folder, ignore=shutil.ignore_patterns('__pycache__'))
    outputs, sent, phase = {}, {'공통': [], '추가': [], '명령마다': {}}, '공통'
    plan = PLAN[key] if course == '실전반' else PLAN[key][:next(i for i, (_, before) in enumerate(PLAN[key]) if 'extra' in before)]
    try:
        for shown_name, before in plan:
            if 'features' in before:
                for file, text in B.reference_files(key, '통합반').items():
                    B.write(folder / 'app/features' / file, text)
            if 'env' in before:
                B.write(folder / '.env', f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={CT.KEY}\nLLM_MODEL={CT.MODEL}\n')
            for hand in (b for b in before if isinstance(b, tuple)):
                G.T5.edit_record(folder, [], shown_name, hand)
            if 'extra' in before:
                phase = '추가'
            command, shown = (x.replace(G.VALUE_TOOL, 'compare_evidence') for x in G.shown(key, shown_name))      # 가이드는 영상의 도구 이름, 여기서 도는 강사 참조 판은 제 이름
            seen = len(relay.bodies)
            code, text = run(folder, command, out, f'{course}_{key}_{shown_name}')
            got = relay.bodies[seen:]
            sent[phase] += got
            sent['명령마다'][shown_name] = got
            outputs[shown_name] = text
            miss = shown_in(shown, text)
            c(f'{course} {key} {command} — 끝 코드 0, 가이드 명령 창의 결과가 실제 출력에 그 차례로 있음', code == 0 and miss is None, f'끝 코드 {code}, 없는 줄 {miss!r}\n{text[-800:]}')
    finally:
        (folder / '.env').unlink(missing_ok=True)
        gone = B.remove_lab_db(folder)
    c(f'{course} {key} 랩 DB 컨테이너를 지움', gone is not None, gone)
    return outputs, sent


def self_test(c, outputs):
    """검사가 잡는지 — 실제 출력은 그대로 두고 가이드의 결과를 일부러 틀리게 바꾼다."""
    load, alls = G.SHOWN['cause', 'load'], G.SHOWN['cause', 'all']
    c('검사가 잡는지 — 가이드의 노드 수를 248개 → 247개로 바꾸면 그 줄을 대며 잡음',
      '노드 248개' in load and shown_in(load.replace('노드 248개', '노드 247개'), outputs['load']) is not None)
    c('검사가 잡는지 — 경보 줄의 걸음 한도를 10 → 12로 바꾸면 잡음',
      '걸음 한도 10' in alls and shown_in(alls.replace('걸음 한도 10', '걸음 한도 12', 1), outputs['all']) is not None)
    c('검사가 잡는지 — 경보 줄의 차례를 바꾸면(경보 2를 경보 1 앞에) 잡음',
      shown_in(alls.replace('경보 1 —', '경보 X —').replace('경보 2 —', '경보 1 —').replace('경보 X —', '경보 2 —'), outputs['all']) is not None)


def trials(out):
    c = Checks()
    built = out / 'built'
    for key in B.LABS:
        folders = {course: B.build_course(key, built / course, course, B.D.BASE_GRAPH)[:2] for course in B.COURSES}
        folder, extra = folders['실전반']
        B.write_extra_guide(key, folder, built / '실전반' / B.ADDON_DIR)
        extra_name = folder.name + B.ADDON + '_guide.html'
        for course, (where, _) in folders.items():
            page_html = (where.parent / (where.name + '_guide.html')).read_text(encoding='utf-8')
            check_page(c, course, key, page_html, G.page(key, where)[1], 1)
            with zipfile.ZipFile(where.parent / (where.name + '.zip')) as z:
                names = z.namelist()
                c(f'{course} {key} 실습 ZIP 맨 위에 실습 가이드가 같은 바이트로 듦', z.read(where.name + '_guide.html') == (where.parent / (where.name + '_guide.html')).read_bytes())
                inside = {n.removeprefix(where.name + '/'): z.read(n).decode('utf-8') for n in names if n.startswith(f'{where.name}/{EXTRA_FOLDER}/')}
            if course == '실전반':
                c(f'{course} {key} 실습 ZIP의 {EXTRA_FOLDER}/는 생성기가 정한 추가 단계 자료 그대로({len(extra)}개)', inside == extra, sorted(set(inside) ^ set(extra)))
            else:
                c(f'{course} {key} 실습 ZIP에 {EXTRA_FOLDER}/가 없음', not inside, sorted(inside))
            c(f'{course} {key} 실습 ZIP에 추가 단계 가이드가 들지 않음(실전반에만 따로 낸다)', not any(n.endswith(extra_name) for n in names), [n for n in names if 'guide' in n])
        extra_html = (built / '실전반' / B.ADDON_DIR / extra_name).read_text(encoding='utf-8')
        check_page(c, '실전반', key, extra_html, G.extra_page(key, folder)[1], G.LAST[key] + 1)
    relay = Recorder()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    try:
        runs = {(course, key): lab_trial(c, key, course, built, out, relay) for key in B.LABS for course in B.COURSES}
    finally:
        relay.shutdown()
    c('가짜 중계가 받은 요청이 모두 키 · 모델 이름이 맞음', not relay.problems, relay.problems)
    leak = {}
    for (course, key), (_, sent) in runs.items():
        found = marks_in(sent['공통'], EXTRA_MARKS[key])
        leak[f'{course} {key}'] = {'공통 단계 글 수': len(sent['공통']), '공통 단계에 든 표식': found, '추가 단계 글 수': len(sent['추가']),
                                   '추가 단계에 든 표식': marks_in(sent['추가'], EXTRA_MARKS[key])}
        why = '제공 코드가 extra/를 읽지 않음' if course == '실전반' else '통합반 판에는 그 자료가 없음'
        c(f'{course} {key} 공통 단계 명령이 LLM에 보낸 글 {len(sent["공통"])}개에 추가 단계 자료의 표식이 없음({why})', sent['공통'] and not found, found)
    six = runs['실전반', 'cause'][1]['명령마다']['alarm6']
    c('검사가 잡는지 — 추가 단계에서 8호기 경보(agent 6)를 돌린 글에는 8호기 표식(HYD-08)이 잡힘', marks_in(six, EXTRA_MARKS['cause']).get(DP.UNIT), marks_in(six, EXTRA_MARKS['cause']))
    (out / '중계에_간_글.json').write_text(json.dumps(leak, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    self_test(c, runs['실전반', 'cause'][0])
    return c.items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}가 이미 있습니다 — 새 폴더를 줍니다.')
    out.mkdir(parents=True)
    items = trials(out)
    failed = sum(not x['ok'] for x in items)
    (out / '결과.json').write_text(json.dumps({'failed': failed, 'items': items}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'\n5회차 가이드 시험: {len(items) - failed}/{len(items)} 통과 — {out / "결과.json"}')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
