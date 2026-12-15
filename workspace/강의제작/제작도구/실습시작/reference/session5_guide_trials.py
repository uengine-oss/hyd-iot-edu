"""5회차 학생 가이드(session5_lab_guides — 새 틀)의 강사 참조 시험 — 명령 창에 실은 결과가 지금 판 배관의 실제 출력인가(3회차 reference/session3_trials의 guide05 · guide06과
같은 뜻). LLM을 부르지 않는다(돈이 들지 않는다) — 에이전트를 부르는 명령은 이 PC의 가짜 중계(reference/session5_completed_trials.Relay)로 돌린다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session5_guide_trials.py --out <작업 아래 새 폴더>

- 지금 생성기로 두 랩과 추가 단계 자료를 --out/built에 짓는다(build_all · write_addon — 가이드까지 쓴다).
- 랩마다 학생 폴더 사본(--out/run/<랩>)에서 학생 조건(UTF-8 모드 꺼짐 · cp949 파이프)으로 가이드 차례대로 명령을 친다: load → 강사 판 기능을 얹고 tools →
  .env를 가짜 중계로 채워 agent 명령들 → 추가 단계 자료 ZIP을 실습 ZIP을 풀었던 자리에 풀고 그 단계의 명령. 명령마다 가이드 명령 창의 결과
  (session5_lab_guides.SHOWN)에서 「…」 밖의 줄이 실제 출력에 그 차례로 있는지 본다. 가이드가 싣는 결과는 LLM의 답과 상관없이 늘 같은 줄(경보 줄 · 결과 화면 줄 ·
  랩 DB 줄)뿐이라 가짜 중계로 재도 학생 화면과 같다 — 경보 줄의 「LLM」은 키가 있을 때의 말이고, 가짜 중계도 키를 채워 부른다.
- 지은 가이드에서: 절 이름이 단계 이름과 같고(lab_guide.headings), 「정답 보기」의 부탁 글이 흐름 정본의 그 단계 글과 차례까지 같고, 명령 창의 명령이 COMMANDS와 같으며,
  추가 단계 가이드는 실습 가이드 다음 번호부터 센다.
- 검사가 실제로 잡는지: 가이드 결과의 숫자 하나(노드 248개)와 경보 줄 하나(걸음 한도)를 일부러 틀리게 바꾼 글을 같은 출력에 대면 멈춰야 한다.
- 띄운 랩 DB 컨테이너는 끝에 docker rm -f -v로 지우고(생성기 remove_lab_db) 지워졌는지 본다.
결과: --out/결과.json(항목마다 통과 · 실패), --out/출력/<랩>_<명령>.txt(실제 출력 전부). 실패가 있으면 종료 1.
"""
from pathlib import Path
import argparse
import html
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

STUDENT = {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp949', 'PYTHONWARNDEFAULTENCODING': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
# 가이드 차례대로 칠 명령 — (SHOWN 이름, 그 앞에 할 일). 'features' = 강사 판 기능을 얹는다(학생이 Codex와 만든 자리), 'env' = .env를 가짜 중계로, 'addon' = 추가 단계 자료 풀기
PLAN = {'cause': [('load', ()), ('tools', ('features',)), ('all', ('env',)), ('without', ()), ('asset', ()), ('add-unit', ('addon',)), ('alarm6', ()), ('all+6', ())],
        'handover': [('load', ()), ('tools', ('features',)), ('all', ('env',)), ('again', ()), ('alarm4', ('addon',))]}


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
    """가이드 명령 창의 결과(「…」는 줄인 자리)가 실제 출력에 그 차례로 있는가 → 없는 줄(없으면 None). 「…」 밖의 줄을 실제 출력 줄에서 차례대로 찾는다."""
    lines, i = text.splitlines(), 0
    for want in (l for l in shown.split('\n') if l != '…'):
        while i < len(lines) and lines[i] != want:
            i += 1
        if i == len(lines):
            return want
        i += 1
    return None


def answers_by_step(page_html):
    """지은 가이드 → {단계 번호: [정답 보기의 글 …]}."""
    out = {}
    for no, body in re.findall(r'<section class="step" id="s(\d+)">(.*?)</section>', page_html, re.S):
        m = re.search(r'<details class="answer">(.*?)</details>', body, re.S)
        if m:
            out[int(no)] = [html.unescape(x) for x in re.findall(r'<pre>(.*?)</pre>', m[1], re.S)]
    return out


def commands_by_step(page_html):
    return {int(no): [html.unescape(x) for x in re.findall(r'<div class="term"><div class="copy[^"]*"><pre>(.*?)</pre>', body, re.S)]
            for no, body in re.findall(r'<section class="step" id="s(\d+)">(.*?)</section>', page_html, re.S)}


def check_page(c, key, page_html, steps, start):
    """절 이름 · 정답 보기의 부탁 글(흐름 정본) · 명령 창의 명령."""
    label = f'{key}{" 추가 단계" if start > 1 else ""}'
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
    known = set(G.COMMANDS.values()) | {G.COPY_ENV}
    c(f'{label} 가이드 — 명령 창의 명령이 가이드 명령표 안의 것', cmds and set(cmds) <= known, sorted(set(cmds) - known))


def lab_trial(c, key, built, out, port):
    name = B.LABS[key]['name']
    folder = out / 'run' / name
    shutil.copytree(built / name, folder, ignore=shutil.ignore_patterns('__pycache__'))
    outputs = {}
    try:
        for shown_name, before in PLAN[key]:
            if 'features' in before:
                for file, text in B.reference_files(key, '통합반').items():
                    B.write(folder / 'app/features' / file, text)
            if 'env' in before:
                B.write(folder / '.env', f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={CT.KEY}\nLLM_MODEL={CT.MODEL}\n')
            if 'addon' in before:
                with zipfile.ZipFile(built / B.ADDON_DIR / (name + B.ADDON + '.zip')) as z:
                    z.extractall(folder.parent)
            command, shown = G.shown(key, shown_name)
            code, text = run(folder, command, out, f'{key}_{shown_name}')
            outputs[shown_name] = text
            miss = shown_in(shown, text)
            c(f'{key} {command} — 끝 코드 0, 가이드 명령 창의 결과가 실제 출력에 그 차례로 있음', code == 0 and miss is None, f'끝 코드 {code}, 없는 줄 {miss!r}\n{text[-800:]}')
    finally:
        (folder / '.env').unlink(missing_ok=True)
        gone = B.remove_lab_db(folder)
    c(f'{key} 랩 DB 컨테이너를 지움', gone is not None, gone)
    return outputs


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
        folder, addon, _ = B.build_all(key, built, B.D.BASE_GRAPH)
        B.write_addon(key, addon, built / B.ADDON_DIR)
        page_html = (built / (folder.name + '_guide.html')).read_text(encoding='utf-8')
        check_page(c, key, page_html, G.page(key, folder)[1], 1)
        with zipfile.ZipFile(built / (folder.name + '.zip')) as z:
            c(f'{key} 실습 ZIP 맨 위에 실습 가이드가 같은 바이트로 듦', z.read(folder.name + '_guide.html') == (built / (folder.name + '_guide.html')).read_bytes())
        extra_name = folder.name + B.ADDON + '_guide.html'
        extra_html = (built / B.ADDON_DIR / extra_name).read_text(encoding='utf-8')
        check_page(c, key, extra_html, G.extra_page(key, folder, addon)[1], G.LAST[key] + 1)
        with zipfile.ZipFile(built / B.ADDON_DIR / (folder.name + B.ADDON + '.zip')) as z:
            c(f'{key} 추가 단계 ZIP 맨 위에 그 단계의 가이드가 같은 바이트로 듦', z.read(extra_name) == extra_html.encode('utf-8'))
    relay = CT.Relay()
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    try:
        outputs = {key: lab_trial(c, key, built, out, relay.server_address[1]) for key in B.LABS}
    finally:
        relay.shutdown()
    c('가짜 중계가 받은 요청이 모두 키 · 모델 이름이 맞음', not relay.problems, relay.problems)
    self_test(c, outputs['cause'])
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
