"""대본 윤문 묶음을 아스트라(OpenAI gpt-6.3-astra — `CLAUDE.md` 4절)에 보낸다. API 키가 아니라 사용자의 Codex 계정(구독 한도, 돈이 들지 않는다)으로,
VS Code Codex 확장에 든 `codex.exe exec`를 부른다(사용자 「apikey로말고 효율ㅈ거으 보내는거」, 2026-12-16).
언제: 의뢰 틀 `검사/의뢰/의뢰_대본윤문.md`(일하는방식 3 · 9)의 칸을 채워 묶은 부탁을 보낼 때. 아스트라는 파일을 열지 못하니 묶음에 말 · 그림 · 맞대 볼 자료를 다 담는다.
쓰는 법(저장소 루트):
  <py> workspace/강의제작/제작도구/검사/아스트라보내기.py <묶음 폴더> [<묶음 폴더> …] [--글 <부탁.md>] [--기다림] [--계정 D:/HYD-Practice/_codex_luna4] [--생각 xhigh] [--시간 3600] [--저장소] [--보기]
- --기다림: 준 차례대로 보내고, 5시간 한도에 걸리면 Codex가 알려 준 풀리는 시각까지 기다렸다가 걸린 묶음부터 다시 보낸다(사용자 「5시간 한도가 초기화되면 그떄마다 알아서」,
  2026-12-17). 몇 시간씩 도니 백그라운드로 띄운다. `결과.md`가 있는 묶음은 건너뛰므로 끊겨도 같은 명령을 다시 치면 이어진다. 주간 한도처럼 WAIT_MAX시간보다
  오래 걸리면 기다리지 않고 멈춘다. 걸린 실행의 기록은 `실패N_아스트라_events.jsonl`로 남긴다.
- 묶음: --글을 주면 그 MD(이름만 주면 묶음 폴더 안의 그 파일. 글 속 `![이름](파일)`이 그림 — 묶음 폴더 기준 경로, `바깥검토.py`의 보낸글.md 꼴)를, 없으면 묶음 폴더의 `요청.json`
  (OpenAI Responses 꼴 — input[0].content에 input_text · input_image(data URL))을 보낸다. 글은 차례대로 한 프롬프트로 잇고 그림은 `-i`로 붙이며,
  그림 자리에는 「[그림 N]」을 남긴다(붙인 차례와 같은 번호).
- 저장소 밖 임시 폴더에서 읽기 전용 · 셸 도구 끔으로 돈다 — 규칙 파일 · 저장소 파일을 읽지 않고 글로만 답하게. 끝나면 그 폴더를 지운다.
- --저장소: 저장소 루트에서 읽기 전용 · 셸 켬으로 돈다 — `AGENTS.md` · 지침 · 이론 · 랩을 스스로 열어 판단하게(쓰기는 막힌 그대로). 기본이 아니다:
  파일을 열 때마다 그림까지 든 앞 대화를 다시 읽어 점검 한 편에 749만 토큰이 들었다(2026-12-17). 열어 봤을 파일을 묶음에 넣어 한 번에 읽게 한다(`CLAUDE.md` 4절).
- 쓰는 것(묶음 폴더): `결과.md`(마지막 답), `아스트라_기록.json`(모델 · 생각 · 계정 · 종료 · 분 · 토큰 · 도구 사용 · 그림 수), `아스트라_events.jsonl` · `아스트라_stderr.log`.
  `결과.md`가 이미 있으면 멈춘다 — 같은 판을 다시 보내지 않는다(대목만 다듬기는 새 묶음 폴더로). 답이 비거나 끝나지 않으면 까닭을 대며 멈춘다.
- --보기는 보내지 않고 글자 수 · 그림 수만 낸다. 인증 파일(auth.json)은 열지 않는다(있는지만 본다). 한 묶음이 쓰는 한도는 입력 22만 토큰에 5시간 한도의 약 16%였다(2026-12-16).
"""
import base64
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
MODEL = 'gpt-6.3-astra'
REPO = Path(__file__).resolve().parents[4]   # 저장소 루트(workspace/강의제작/제작도구/검사/ 위)
EXT = Path(os.environ.get('USERPROFILE', '')) / '.vscode/extensions'
WAIT_MAX = 6      # 시간 — 5시간 한도는 이 안에 풀린다. 더 길면 주간 한도라 사용자에게 알리고 멈춘다
LIMIT_TRIES = 3   # 한 묶음이 기다린 뒤에도 잇달아 걸리면 멈추는 횟수
AGAIN = re.compile(r'usage limit.*?try again at ((?:([A-Z][a-z]{2}) (\d{1,2})(?:st|nd|rd|th), (\d{4}) )?(\d{1,2}:\d{2} [AP]M))', re.S)


class Limited(Exception):
    """한도에 걸렸다 — until은 풀리는 때(이 PC 시각)."""
    def __init__(self, until):
        super().__init__(f'{until:%m-%d %H:%M}에 풀린다')
        self.until = until


def die(msg):
    sys.exit(f'멈춤: {msg} (검사/아스트라보내기.py)')


def limit_until(text, now):
    """Codex가 남긴 「try again at 12:51 AM」(다른 날이면 「Dec 24th, 2026 3:04 AM」) → 풀리는 때. 한도 글이 아니면 None."""
    if 'usage limit' not in text:
        return None
    m = AGAIN.search(text)
    if not m:
        die(f'한도에 걸렸는데 풀리는 시각을 읽지 못했다 — {text[text.index("usage limit"):][:300]}')
    if m[2]:
        return datetime.datetime.strptime(f'{m[2]} {m[3]} {m[4]} {m[5]}', '%b %d %Y %I:%M %p')
    return datetime.datetime.combine(now.date(), datetime.datetime.strptime(m[5], '%I:%M %p').time())


def codex_bin():
    found = sorted(EXT.glob('openai.chatgpt-*-win32-x64/bin/windows-x86_64/codex.exe'))
    if not found:
        die(f'{EXT}에 VS Code Codex 확장의 codex.exe가 없다')
    return found[-1]


def from_request(path, run):
    """요청.json → (글 조각, 그림 경로)."""
    body = json.loads(path.read_text(encoding='utf-8'))
    parts, images = [], []
    for c in body['input'][0]['content']:
        if c['type'] == 'input_text':
            parts.append(c['text'])
        elif c['type'] == 'input_image':
            p = run / f'{len(images) + 1:03d}.jpg'
            p.write_bytes(base64.b64decode(c['image_url'].split(',', 1)[1]))
            images.append(p)
            parts.append(f'[그림 {len(images)}]')
        else:
            die(f'{path}: 모르는 칸 {c["type"]}')
    return parts, images


def from_markdown(path, base, run):
    """부탁 MD → (글 조각, 그림 경로). `![이름](파일)`을 그림으로 떼어 붙인다."""
    parts, images, last = [], [], 0
    text = path.read_text(encoding='utf-8')
    for m in re.finditer(r'!\[([^\]]*)\]\(([^)]+)\)', text):
        f = (base / m.group(2)).resolve()
        if not f.is_file():
            die(f'{path}: 그림 {m.group(2)}이 없다 — {f}')
        parts.append(text[last:m.start()])
        p = run / f'{len(images) + 1:03d}{f.suffix}'
        shutil.copyfile(f, p)
        images.append(p)
        parts.append(f'[그림 {len(images)}: {m.group(1) or f.name}]')
        last = m.end()
    parts.append(text[last:])
    return parts, images


def ask(out, text, repo, run):
    """묶음 폴더 → (보낼 글, 그림 경로)."""
    if text:
        src = out / text if Path(text).name == text else Path(text).resolve()
        if not src.is_file():
            die(f'부탁 글이 없다 — {src}')
        parts, images = from_markdown(src, out, run)
    elif (out / '요청.json').is_file():
        parts, images = from_request(out / '요청.json', run)
    else:
        die(f'{out}에 요청.json이 없고 --글도 없다')
    head = (('이 대화는 저장소 안에서 하는 부탁이야. 판단에 필요한 저장소 파일은 스스로 열어 읽되, 어떤 파일도 고치지 말고 답은 글로 돌려줘.' if repo
             else '필요한 자료는 아래에 다 붙어 있어. 파일을 읽거나 명령을 돌리지 말고, 아래 부탁에 답만 글로 돌려줘.')
            + (f' 붙인 그림 {len(images)}장은 붙인 차례대로 번호가 있고, 글 속 「[그림 N]」이 그 그림이야.' if images else '') + '\n\n')
    return head + '\n\n'.join(p.strip('\n') for p in parts if p.strip()), images


def send(out, opt, repo, look):
    """묶음 하나를 보내고 결과.md를 받는다. 한도에 걸리면 Limited."""
    home, effort, limit = Path(opt['계정']), opt['생각'], int(opt['시간'])
    run = Path(tempfile.mkdtemp(prefix='astra-'))
    try:
        prompt, images = ask(out, opt.get('글'), repo, run)
        print(f'{out.name}: 글 {len(prompt):,}자 · 그림 {len(images)}장 · {MODEL} · 생각 {effort} · 계정 {home.name}'
              + (' · 저장소 안(읽기 전용 · 셸 켬)' if repo else ''), flush=True)
        if look:
            return
        cmd = [str(codex_bin()), 'exec', '--skip-git-repo-check', '-s', 'read-only', '--json',
               '-m', MODEL, '-c', f'model_reasoning_effort="{effort}"'] + ([] if repo else ['-c', 'features.shell_tool=false']) + ['-o', str(out / '결과.md')]
        for p in images:
            cmd += ['-i', str(p)]
        cmd.append('-')
        env = dict(os.environ, CODEX_HOME=str(home.resolve()), PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
        t0 = time.time()
        try:
            p = subprocess.run(cmd, cwd=REPO if repo else run, env=env, input=prompt.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=limit)
            raw, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as e:
            raw, err, code = e.stdout or b'', e.stderr or b'', 'timeout'
    finally:
        shutil.rmtree(run, ignore_errors=True)
    usage, tools, said = None, [], []
    for ln in raw.decode('utf-8', 'replace').splitlines():
        try:
            ev = json.loads(ln)
        except ValueError:
            continue
        if ev.get('type') == 'turn.completed':
            usage = ev.get('usage')
        if ev.get('type') == 'item.completed' and ev.get('item', {}).get('type') not in ('reasoning', 'agent_message'):
            tools.append(ev['item'].get('type'))
        if ev.get('type') in ('error', 'turn.failed'):   # 한도 · 접속 오류는 stderr가 아니라 이 줄에 온다
            said.append(ev.get('message') or (ev.get('error') or {}).get('message') or ln)
    rec = {'모델': MODEL, '생각': effort, '계정': home.name, '종료': code, '분': round((time.time() - t0) / 60, 1),
           '토큰': usage, '도구 사용': tools, '그림': len(images)}
    res = out / '결과.md'
    got = code == 0 and res.exists() and res.read_text(encoding='utf-8').strip()
    until = None if got else limit_until('\n'.join(said), datetime.datetime.now())
    if until:
        res.unlink(missing_ok=True)   # 걸린 실행이 남긴 빈 답 — 남으면 다음에 「이미 받음」으로 건너뛴다
        n = 1 + len(list(out.glob('실패*_아스트라_events.jsonl')))
        (out / f'실패{n}_아스트라_events.jsonl').write_bytes(raw)
        raise Limited(until)
    (out / '아스트라_events.jsonl').write_bytes(raw)
    (out / '아스트라_stderr.log').write_bytes(err)
    (out / '아스트라_기록.json').write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')
    if not got:
        die(f'{out.name}: 답을 받지 못했다(종료 {code}) — {" / ".join(dict.fromkeys(said)) or err.decode("utf-8", "replace")[-400:]}')
    if tools:
        print(f'  주의: 글 말고 도구를 썼다 — {tools} (답은 받음, 그 줄을 읽어 본다)')
    print(f'{out.name}: 결과.md {len(res.read_text(encoding="utf-8")):,}자 · {rec["분"]}분 · 토큰 {usage}', flush=True)


def wait(until):
    """풀리는 때 1분 뒤까지. PC가 잠들었다 깨도 맞게 벽시계로 잰다."""
    until = max(until, datetime.datetime.now()) + datetime.timedelta(minutes=1)
    while (left := (until - datetime.datetime.now()).total_seconds()) > 0:
        time.sleep(min(30, left))


def main():
    a = sys.argv[1:]
    outs = []
    while a and not a[0].startswith('--'):
        outs.append(Path(a.pop(0)).resolve())
    if not outs:
        die(next(ln for ln in __doc__.split('\n') if '아스트라보내기.py <묶음 폴더>' in ln).strip())
    look, repo, queue = '--보기' in a, '--저장소' in a, '--기다림' in a
    a = [x for x in a if x not in ('--보기', '--저장소', '--기다림')]
    if len(a) % 2:
        die(f'인자 짝이 맞지 않는다 — {a}')
    opt = {'계정': 'D:/HYD-Practice/_codex_luna4', '생각': 'xhigh', '시간': '3600'} | {a[i][2:]: a[i + 1] for i in range(0, len(a), 2)}
    unknown = set(opt) - {'글', '계정', '생각', '시간'}
    if unknown:
        die(f'모르는 인자 {sorted(unknown)}')
    if len(outs) > 1 and opt.get('글') and Path(opt['글']).name != opt['글']:
        die('묶음이 여럿이면 --글에는 묶음 폴더마다 있는 파일 이름만 준다')
    if not (Path(opt['계정']) / 'auth.json').is_file():
        die(f'{opt["계정"]}에 로그인 파일이 없다 — 그 계정 폴더로 `codex login --device-auth`(로그인은 사용자가 한다)')
    for out in outs:
        if not out.is_dir():
            die(f'묶음 폴더가 없다 — {out}')
    done = [o for o in outs if (o / '결과.md').exists()]
    if done and not look and not queue:
        die(f'{done[0] / "결과.md"}가 이미 있다 — 같은 판을 다시 보내지 않는다(대목만 다듬기는 새 묶음 폴더로)')
    if not look:   # 뒤 묶음의 빠진 그림을 몇 시간 뒤에 알지 않게, 보내기 전에 다 풀어 본다
        for out in (o for o in outs if o not in done):
            with tempfile.TemporaryDirectory(prefix='astra-') as d:
                ask(out, opt.get('글'), repo, Path(d))
    for out in outs:
        if out in done and not look:
            print(f'{out.name}: 결과.md가 이미 있다 — 건너뛴다', flush=True)
            continue
        for turn in range(1, LIMIT_TRIES + 1):
            try:
                send(out, opt, repo, look)
                break
            except Limited as e:
                hours = (e.until - datetime.datetime.now()).total_seconds() / 3600
                if not queue:
                    die(f'{out.name}: Codex 한도에 걸렸다 — {e}(--기다림이면 그때 이어 보낸다)')
                if hours > WAIT_MAX:
                    die(f'{out.name}: {e} — {hours:.0f}시간 뒤라 5시간 한도가 아니다. 사용자에게 알린다')
                if turn == LIMIT_TRIES:
                    die(f'{out.name}: 기다린 뒤에도 {LIMIT_TRIES}번 잇달아 한도에 걸렸다 — {e}')
                print(f'{out.name}: 한도에 걸렸다 — {e}. 그때 이어 보낸다', flush=True)
                wait(e.until)


if __name__ == '__main__':
    main()
