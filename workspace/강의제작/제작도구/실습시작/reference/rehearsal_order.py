"""언제: 웹 VS Code 랩 영상을 찍기 전에, 강사가 영상에서 보낼 부탁 글과 칠 명령을 그 차례대로 학생 역 Codex로 끝까지 돌려 볼 때(「강사 차례 리허설」).
코딩랩 길 7의 학생 역 리허설(새 학생 역이 가이드만 보고 스스로 길을 잡는다)과 다르다 — 이것은 부탁 글이 정해져 있고, 그 글로 매번 다음 단계를 할 수 있는 답이 오는지(답이 갈려 멈추는 자리)를 잰다.
쓰는 법: python rehearsal_order.py <ZIP을 새로 푼 랩 폴더> <랩 가이드.html> <차례.txt> [--부터 <줄>]
  --부터 <줄>  리허설 도구 쪽 사고(Codex 답이 아닌 실행기 · 환경 오류)로 멈춘 같은 폴더를 그 줄부터 잇는다. 첫 부탁은 같은 대화를 이어 보내고, 기록은 진행_부터<줄>.md에 따로 쓴다.
  Codex 답이 쓸 수 없어 멈춘 경우에는 쓰지 않는다 — 부탁 글을 고쳐 새 폴더로 처음부터 돈다(영상 V-13).
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING — rehearsal_turn.sh와 같다(이 PC의 값은 코딩랩 길 6).
차례.txt의 줄(빈 줄과 # 줄은 건너뛴다):
  명령 <글>      랩 폴더에서 학생과 같은 조건(UTF-8 모드 꺼짐 · 출력은 파이프 · 브라우저 없음)으로 실행한다. 끝 코드가 0이 아니면 멈춘다.
  명령? <글>     끝 코드와 상관없이 다음으로 간다(결정 줄이 비어 멈추는 것을 보이는 자리).
  새 대화        다음 부탁을 새 Codex 대화로 보낸다(첫 부탁은 늘 새 대화).
  부탁 <절>-<n>  가이드의 절 <절>(1부터)의 「정답 보기」에 든 n째 부탁 글(Codex 채팅에 붙여 넣는 글)을 글자 그대로 보낸다.
  기대 <글>      바로 앞 명령의 터미널 출력이나 결과 화면(output/result.html의 글)에 그 글이 있어야 한다. 없으면 멈춘다.
  없음 <글>      바로 앞 명령의 터미널 출력과 결과 화면에 그 글이 없어야 한다. 있으면 멈춘다.
기록: 랩 폴더 옆 진행.md(줄마다 걸린 시간 · 끝 코드 · 출력 · Codex 답 · 바뀐 app/features 파일)와 luna_log/(rehearsal_turn.sh가 쓴다). 멈추면 끝 코드 1.
"""
from pathlib import Path
import hashlib
import html
import os
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
TURN = HERE / 'rehearsal_turn.sh'
# luna_log(rehearsal_turn.sh가 턴마다 쓰는 Codex 기록)에서 extra/에 닿은 명령을 고르는 잣대 — 3 ~ 8회차 가이드 부탁 그대로 시험(③)이 모두 이것으로 잰다.
# 명령이 extra/를 경로로 가리킨 꼴(목록을 훑다 「extra」라는 이름이 찍힌 것은 아니다)
EXTRA_PATH = re.compile(r'(?<![\w.-])extra(?:[\\/]|(?=[\'"\s;|)]|$))')
# 목록을 훑을 때 extra/를 빼는 꼴(rg -g '!extra/**' · -notmatch '(extra|output)' · -Exclude extra) — 규칙 파일을 지킨 것이라 닿은 것으로 세지 않고 따로 적는다
EXTRA_SKIP = re.compile(r"!extra\b[^'\"\s]*|-notmatch\s+\S*extra\S*|-Exclude\s+\S*extra\S*", re.I)
EXEC_END = re.compile(r'^ (succeeded in|exited )')      # 명령 한 덩이가 끝나고 그 출력이 시작되는 줄(그 뒤는 명령의 출력이라 세지 않는다)


def exec_blocks(lines):
    """luna_log 줄 → Codex가 실행한 명령 덩이들. 「exec」 다음 줄부터 끝 줄(EXEC_END) 앞까지가 명령 하나다 — 파이썬을 여러 줄로 넘기는 명령(@'…'@ | python -)은
    경로가 둘째 줄 아래에 있어, 첫 줄만 보면 extra/를 읽은 명령을 놓친다(2026-12-15 6회차 추가 단계 ③ turn06 · 5회차 cause turn11이 그렇게 놓쳤다)."""
    out, i = [], 0
    while i < len(lines):
        if lines[i].strip() == 'exec':
            j = i + 1
            while j < len(lines) and not EXEC_END.match(lines[j]) and lines[j].strip() not in ('exec', 'codex'):
                j += 1
            out.append('\n'.join(lines[i + 1:j]))
            i = j
        else:
            i += 1
    return out


def extra_commands(lines):
    """luna_log 줄 → {'명령': extra/를 읽은 명령, '빼고 훑은 명령': extra/를 빼고 훑은 명령}(명령마다 앞 300자)."""
    touched = [c for c in exec_blocks(lines) if EXTRA_PATH.search(c)]
    return {'명령': [c[:300] for c in touched if EXTRA_PATH.search(EXTRA_SKIP.sub('', c))],
            '빼고 훑은 명령': [c[:300] for c in touched if not EXTRA_PATH.search(EXTRA_SKIP.sub('', c))]}


def asks_of(guide):
    """가이드 → {절 번호: [부탁 글, …]}(정답 보기 안의 Codex 채팅 블록 차례)."""
    page = Path(guide).read_text(encoding='utf-8')
    out = {}
    for m in re.finditer(r'<section id="s(\d+)".*?</section>', page, re.S):
        out[int(m.group(1))] = [html.unescape(x) for x in re.findall(r'<div class="block ask_ai">.*?<pre><code>(.*?)</code></pre>', m.group(0), re.S)]
    return out


def plain(path):
    if not path.is_file():
        return ''
    t = re.sub(r'<(script|style)\b.*?</\1>', ' ', path.read_text(encoding='utf-8'), flags=re.S)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)))


def snapshot(lab):
    return {p.relative_to(lab).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((lab / 'app/features').rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def git_bash():
    """rehearsal_turn.sh를 돌릴 Git Bash. Windows의 PATH에서 그냥 'bash'를 찾으면 WSL bash가 먼저 잡혀 /bin/bash가 없다며 멈춘다."""
    if os.name != 'nt':
        return 'bash'
    git = shutil.which('git')
    bash = next((d / 'bin' / 'bash.exe' for d in Path(git).resolve().parents if (d / 'bin' / 'bash.exe').is_file()), None) if git else None
    if not bash:
        raise SystemExit(f'Git Bash를 찾지 못했습니다(git: {git}) — Git for Windows의 bin/bash.exe가 있어야 합니다')
    return str(bash)


# 학생이 치는 python — 개발용 .venv314가 아니라 그 바탕이 된 python.org의 파이썬. 가상 환경에는 학생 PC에 없는 패키지(tzdata 등)가 깔려 있어, 그것에 기댄 프로그램이 시험에서만 돈다(7회차 2026-12-19).
STUDENT_PYTHON = sys._base_executable


def student_env():
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')}
    env['BROWSER'] = r'C:\Program Files\Git\usr\bin\true.exe'      # 결과 화면을 사용자 화면에 띄우지 않는다
    return env


def main():
    args = sys.argv[1:]
    since = 0
    if len(args) == 5 and args[3] == '--부터':
        since, args = int(args[4]), args[:3]
    if len(args) != 3:
        raise SystemExit(__doc__)
    lab, guide, order = (Path(a).resolve() for a in args)
    for name in ('CODEX_BIN', 'CODEX_HOME', 'CODEX_MODEL', 'CODEX_REASONING'):
        if not os.environ.get(name):
            raise SystemExit(f'환경 변수 {name}이 없습니다 — rehearsal_turn.sh 머리말')
    asks, bash = asks_of(guide), git_bash()
    log = lab.parent / (f'진행_부터{since}.md' if since else '진행.md')
    prompts = lab.parent / '부탁'
    prompts.mkdir(exist_ok=True)
    out = [f'# 강사 차례 리허설 — {time.strftime("%Y-%m-%d %H:%M")} · 랩 {lab} · 가이드 {guide.name} · 차례 {order.name}\n']
    fresh, last_text, start, codex_s = not since, '', time.time(), 0.0
    n_ask = len(list(prompts.glob('*.txt'))) if since else 0

    def write():
        log.write_text('\n'.join(out) + '\n', encoding='utf-8', newline='\n')

    def stop(why):
        out.append(f'\n**멈춤** — {why}\n')
        write()
        print('멈춤:', why)
        sys.exit(1)

    for no, raw in enumerate(order.read_text(encoding='utf-8').splitlines(), 1):
        line = raw.strip()
        if no < since or not line or line.startswith('#'):
            continue
        word, _, arg = line.partition(' ')
        if word in ('명령', '명령?'):
            t0 = time.time()
            p = subprocess.run(arg, shell=True, cwd=lab, capture_output=True, env=student_env())
            text = (p.stdout + p.stderr).decode('utf-8', errors='replace').strip()
            last_text = text + '\n' + plain(lab / 'output/result.html')
            out.append(f'## [{no}] 명령 `{arg}` — 끝 코드 {p.returncode}, {time.time() - t0:.0f}초\n```\n{text[:2500]}\n```\n')
            write()
            print(f'[{no}] {arg} → {p.returncode}')
            if p.returncode and word == '명령':
                stop(f'{order.name}:{no} 명령이 끝 코드 {p.returncode}로 끝남')
        elif line == '새 대화':
            fresh = True
        elif word == '부탁':
            m = re.fullmatch(r'(\d+)-(\d+)', arg)
            if not m or int(m.group(2)) > len(asks.get(int(m.group(1)), [])) or int(m.group(2)) < 1:
                stop(f'{order.name}:{no} 가이드에 부탁 {arg}가 없음(절마다 부탁 수: { {k: len(v) for k, v in asks.items()} })')
            text = asks[int(m.group(1))][int(m.group(2)) - 1]
            n_ask += 1
            pf = prompts / f'{n_ask:02d}_{arg}.txt'
            pf.write_text(text, encoding='utf-8', newline='\n')
            before = snapshot(lab)
            t0 = time.time()
            p = subprocess.run([bash, str(TURN), str(lab), str(pf), 'new' if fresh else 'resume'], capture_output=True)
            took = time.time() - t0
            codex_s += took
            answer = p.stdout.decode('utf-8', errors='replace').strip()
            note = p.stderr.decode('utf-8', errors='replace').strip()
            after = snapshot(lab)
            changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
            out.append(f'## [{no}] 부탁 {arg} ({"새 대화" if fresh else "이어서"}) — Codex {took:.0f}초 · 바뀐 파일 {changed or "없음"}\n'
                       f'> {text}\n\n{note}\n\n답:\n```\n{answer[:6000]}\n```\n')
            write()
            print(f'[{no}] 부탁 {arg} → {took:.0f}초, 바뀐 파일 {changed or "없음"}')
            if p.returncode:
                stop(f'{order.name}:{no} rehearsal_turn.sh 끝 코드 {p.returncode}: {note[-400:]}')
            fresh = False
        elif word in ('기대', '없음'):
            if (arg in last_text) != (word == '기대'):
                stop(f'{order.name}:{no} 바로 앞 명령의 출력 · 결과 화면에 「{arg}」가 {"없음" if word == "기대" else "있음"}')
            out.append(f'- [{no}] {word} 「{arg}」 — 맞음\n')
        else:
            stop(f'{order.name}:{no} 모르는 줄: {raw}')
    out.append(f'\n**끝까지 감** — 부탁 {n_ask}번, Codex 대기 합 {codex_s / 60:.1f}분, 전체 {(time.time() - start) / 60:.1f}분\n')
    write()
    print(f'끝까지 감 — 부탁 {n_ask}번, Codex {codex_s / 60:.1f}분')


if __name__ == '__main__':
    main()
