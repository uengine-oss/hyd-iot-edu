"""통합 7회차 VS Code 랩 셋(quiz · report · briefing)을 실습 흐름의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다
— 코딩랩 「녹화 전 시험 넷」 ③(가이드 부탁 그대로). Codex 한도와 수업 중계를 쓰고, 실제 노션 · 구글 계정에 쓴다.

부탁 글의 정본은 흐름(`구성/통합반/07회차/실습흐름.md`) 한 곳이다 — 그 실습 절의 「> 「…」」 줄을 차례로 읽어 글자 그대로 보낸다(5회차 도구의 asks_of).
에이전트에게 하는 말은 가이드 생성기의 CHATS(흐름과 글자까지 같은지 생성기가 본다)를 사람처럼 한 줄씩 친다. 퀴즈 문제에는 QUIZ_ANSWERS의 차례로 답한다 —
맞는 답 · 모자란 답 · 1분을 넘김 · 모르겠다.

한 사람의 PC처럼 셋이 홈 폴더 하나(<자리>/home — 로그인 · 기억 파일)를 함께 쓴다. 그래서 차례는 로그인 → quiz → report → briefing → 치우기다.

쓰는 법(저장소 루트에서, PYTHONUTF8=1, $T = 이 파일):
  <py> $T 로그인 --built <지은 폴더> --at <자리>
       사람이 동의 화면에서 세 번 누른다: ① 브리핑 준비 명령(연습 메일 · 일정 넣기 — 끝나면 이 앱의 허가를 모두 거둔다) ② 보고서 범위로 로그인 ③ 브리핑 범위로 로그인.
       브라우저를 띄우지 않고 누를 주소를 <자리>/로그인주소.txt에 쓴다(줄마다 「번호 주소」). 노션은 받아 둔 로그인(--notion-login)에 접속점으로 잇는다 —
       노션은 리프레시 토큰을 돌려 써서 사본을 쓰면 원래 폴더의 로그인이 끊긴다. 연습 메일은 넣은 그날의 것이라, 같은 날 안에 briefing까지 돈다.
  <py> $T <quiz|report|briefing> --built <지은 폴더> --at <자리> --out 작업/<작업 폴더>/판정/<새 이름> [--이어]
       --이어는 멈춘 차례부터 잇는다(<out>/state.json).
  <py> $T 치우기 --at <자리> [--남김 <out> …]
       노션에 이 시험이 만든 페이지를 휴지통으로 보내고(전부터 있던 「내 학습 노트」는 건드리지 않는다), 구글 쪽에 남은 것은 목록으로 알린다 — 이 앱은 지우지 못한다.
  <py> $T <quiz|report|briefing> --plan        — 차례만 찍는다(아무것도 부르지 않는다)
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh), KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다).
기록: <out>/record.json(부탁마다 보낸 글 · Codex 답 · 바뀐 파일, 명령마다 출력, 대화마다 말 하나의 걸음 수 · 멈춘 까닭), <out>/summary.json(제자리 · 걸음 수).
"""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import session5_guide_requests_trial as T5      # noqa: E402 — 부탁 보내기 · 파일 해시 · 키 넣기
from session5_guide_requests_trial import GO, NEW      # noqa: E402
from rehearsal_order import student_env      # noqa: E402
import build_session7_projects as B      # noqa: E402
import data_session7 as D      # noqa: E402
import session7_lab_guides as L      # noqa: E402

NOTION_LOGIN = Path('D:/HYD-Practice/2026-12-11_통합78-새로짓기/notion-login')
SAY_SCOPES = '고른 두 범위를 구글 로그인 설정에 적어 줘'      # 가이드 7-2의 2단계 — Codex에게 해도 된다고 적은 말
NOTE = {name: body for name, _, _, body, _ in D.SPARE_CARDS}
SCOPES = {'report': ['drive.file', 'gmail.drafts.create'], 'briefing': ['gmail.readonly', 'calendar.events.readonly', 'gmail.drafts.create']}
CHAT = L.CHATS

QUIZ = [('01', ('env',)), ('01', ('run', 'check')), ('02', ('run', 'setup')), ('02', ('run', 'check')), ('03', ('run', 'server-tools', 'notion')),
        ('03', ('ask', 1, NEW)), ('03', ('ask', 2, GO)), ('03', ('run', 'tools')), ('04', ('ask', 1, GO)), ('04', ('chat', CHAT['q4'])), ('05', ('chat', CHAT['q5'])),
        ('06', ('ask', 1, GO)), ('07', ('chat', [*CHAT['q7'], '트랜스포머가 뭐야?'])), ('08', ('ask', 1, GO)), ('08', ('chat', CHAT['q8'])), ('09', ('chat', CHAT['q9']))]
REPORT = [('01', ('env',)), ('01', ('run', 'check')), ('02', ('ask', 1, NEW)), ('02', ('say', SAY_SCOPES, GO)), ('02', ('login', 'report')), ('03', ('run', 'setup')), ('03', ('run', 'check')),
          *(('04', ('run', 'server-tools', s)) for s in D.GOOGLE_SERVERS), ('04', ('ask', 1, GO)), ('04', ('run', 'tools')), ('05', ('chat', CHAT['r5'])),
          ('06', ('ask', 1, GO)), ('07', ('ask', 1, GO)), ('07', ('chat', CHAT['r7'])), ('08', ('chat', CHAT['r8'])), ('08', ('ask', 1, GO)), ('08', ('chat', CHAT['r8'])), ('08', ('chat', CHAT['r7'])),
          ('09', ('chat', CHAT['r9']))]
BRIEFING = [('01', ('env',)), ('01', ('run', 'check')), ('02', ('run', 'setup')), *(('03', ('run', 'server-tools', s)) for s in D.BRIEF_SERVERS), ('03', ('ask', 1, NEW)),
            ('03', ('login', 'briefing')), ('03', ('run', 'tools')), ('04', ('ask', 1, GO)), ('05', ('chat', CHAT['b5'])), ('07', ('ask', 1, GO)), ('07', ('chat', CHAT['b7']))]
STEPS = {'quiz': QUIZ, 'report': REPORT, 'briefing': BRIEFING}


# ───────────── 차례 ─────────────
def plan(key):
    """흐름의 부탁 글을 차례에 끼운다 — 흐름에 있는데 차례에 없는 부탁이 있으면 멈춘다."""
    T5.FLOW = L.FLOW
    flow, used, items = T5.asks_of(L.SECTIONS[key][0]), set(), []
    for step, item in STEPS[key]:
        if item[0] == 'ask':
            used.add((step, item[1]))
            item = ('ask', flow[step][item[1] - 1], item[2])
        items.append((step, item))
    left = [(s, k + 1) for s, texts in flow.items() for k in range(len(texts)) if (s, k + 1) not in used]
    if left:
        raise SystemExit(f'흐름의 부탁 가운데 차례에 넣지 않은 것: {left}')
    return items


# ───────────── 학생의 PC ─────────────
def env_for(home):
    return student_env() | {'USERPROFILE': str(home), 'HOME': str(home), 'PYTHONIOENCODING': 'utf-8', 'PYTHONUNBUFFERED': '1'}      # 파이프로 주고받는 글자표만 맞춘다


def command(lab, home, *args, stdin=''):
    run = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, input=stdin.encode('utf-8'), capture_output=True, env=env_for(home), timeout=3600)
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def unpack(built, key, where):
    """학생이 받는 ZIP 그대로 — 구글 랩은 앱 신분증이 든 배포 ZIP."""
    name = B.LABS[key]['name']
    with zipfile.ZipFile(Path(built) / ('배포' if key in B.GOOGLE_LABS else '') / f'{name}.zip') as z:
        z.extractall(where)
    return Path(where) / name


def scopes_into(lab, key):
    p = lab / D.GOOGLE_LOGIN_FILE
    v = json.loads(p.read_text(encoding='utf-8')) | {'scopes': [D.SCOPE + x for x in SCOPES[key]]}
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def human(lab, home, at, number, *args):
    """사람이 동의 화면에서 누르는 명령 — 누를 주소를 <자리>/로그인주소.txt에 더하고 끝날 때까지 기다린다."""
    run = subprocess.Popen([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env_for(home))
    text = []
    for raw in run.stdout:
        line = raw.decode('utf-8', 'replace').rstrip()
        text.append(line)
        found = re.search(r'https://accounts\.google\.com/\S+', line)
        if found:
            with (at / '로그인주소.txt').open('a', encoding='utf-8', newline='\n') as f:
                f.write(f'{number} {found.group(0)}\n')
        else:
            print(f'  {line}', flush=True)
    if run.wait():
        raise SystemExit(f'{number}번 로그인 명령이 끝 코드 {run.returncode}로 멈췄습니다.')
    return text


def login(built, at, notion_login):
    home, kept = at / 'home', at / 'google'
    course = home / '.hyd-course'
    if not (course / 'login' / 'notion').exists():
        (course / 'login').mkdir(parents=True, exist_ok=True)
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(course / 'login' / 'notion'), str(notion_login / 'notion')], check=True, capture_output=True)
    lab = at / 'login-lab' / B.LABS['briefing']['name']
    if not lab.exists():
        unpack(built, 'briefing', at / 'login-lab')
        p = lab / 'app/utils/oauth.py'                 # 이 시험 사본만 — 사람이 다른 일을 하다 와도 되게 기다리는 시간을 늘린다
        s = p.read_text(encoding='utf-8')
        assert s.count('WAIT_S = 300') == 1
        p.write_text(s.replace('WAIT_S = 300', 'WAIT_S = 7200'), encoding='utf-8', newline='\n')
    (at / '로그인주소.txt').unlink(missing_ok=True)
    human(lab, home, at, 1, 'setup')
    for number, key in ((2, 'report'), (3, 'briefing')):
        scopes_into(lab, key)
        human(lab, home, at, number, 'login', 'google')
        shutil.rmtree(kept / key, ignore_errors=True)
        shutil.copytree(course / 'login' / 'google', kept / key)
    print('로그인 셋을 마쳤습니다.')


# ───────────── 대화 ─────────────
def quiz_answer(question, number):
    """퀴즈 문제 하나의 답 — 차례대로 맞는 답 · 모자란 답 · 시간 넘김(None) · 모르겠다. 문제의 주제가 연습용 노트에 있으면 그 글로 답한다."""
    body = next((b for n, b in NOTE.items() if n in question), '')
    first = re.split(r'(?<=\.)\s+', body)[0] if body else '대강은 알겠는데 정확히는 기억이 안 나요'
    return [body or '노트에 적은 대로 이해하고 있어요', first, None, '잘 모르겠어요'][(number - 1) % 4]


def chat(lab, home, lines, wait=3600):
    """사람처럼 주고받는다 — 「나 >」에는 할 말을 차례로(다 하면 빈 줄), 「답 >」에는 퀴즈 답을. 시간을 넘기는 문제는 「시간 초과」가 뜬 뒤에 Enter를 친다."""
    run = subprocess.Popen([sys.executable, 'run.py', 'chat', '--no-open'], cwd=lab, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env_for(home))
    buf, left, pos, asked, late = bytearray(), list(lines), 0, 0, False
    threading.Thread(target=lambda: [buf.extend(x) for x in iter(lambda: os.read(run.stdout.fileno(), 4096), b'')], daemon=True).start()

    def put(line):
        run.stdin.write((line + '\n').encode('utf-8'))
        run.stdin.flush()
    end = time.monotonic() + wait
    while run.poll() is None and time.monotonic() < end:
        text = buf.decode('utf-8', 'replace')
        tail = text[pos:]
        if late and '시간 초과 — ' in tail:
            put('')
            pos, late = len(text), False
        elif not late and tail.endswith(L.ANSWER):
            asked += 1
            line = quiz_answer(tail[tail.rfind('[문제'):], asked)
            pos, late = len(text), line is None
            if line is not None:
                time.sleep(2)
                put(line)
        elif tail.endswith(L.PROMPT):
            put(left.pop(0) if left else '')
            pos = len(text)
        time.sleep(0.3)
    if run.poll() is None:
        run.kill()
        raise SystemExit(f'대화가 {wait}초 안에 끝나지 않았습니다: {lines}')
    time.sleep(0.5)
    return run.returncode, buf.decode('utf-8', 'replace')


def keep_chat(lab, out, record, step, agent, lines, code, text):
    trace = lab / f'output/trace/chat--{agent}.json'
    t = json.loads(trace.read_text(encoding='utf-8')) if trace.is_file() else {}
    n = len([r for r in record if '대화' in r and '말마다 걸음' in r]) + 1
    for source, name in ((trace, f'대화{n:02d}_{step}.json'), (lab / 'output/result.html', f'대화{n:02d}_{step}.html')):
        if source.is_file():
            shutil.copy(source, out / name)
    (out / f'대화{n:02d}_{step}.txt').write_text(text, encoding='utf-8', newline='\n')
    turns = t.get('turns', [])
    record.append({'단계': step, '대화': lines, '끝 코드': code, '한도': (t.get('request') or {}).get('max_turns'), '멈춘 까닭': t.get('stopped'),
                   '말마다 걸음': [{'말': x['said'][:40], '걸음': x['steps'][1] - x['steps'][0] + 1} for x in turns], '말마다 답': [x['answer'] for x in turns],
                   '토큰': t.get('totals'), '도구': [[r['tool'] + ' → ' + r['status'] for r in s.get('tool_runs', [])] for s in t.get('steps', [])]})


# ───────────── 한 바퀴 ─────────────
def save(out, record, state):
    for name, value in (('record.json', record), ('state.json', state)):
        (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')


def go(key, items, lab, home, at, out, record, state):
    agent, n = L_AGENT[key], len(list(out.glob('turn*.prompt.txt')))
    for i in range(state['다음'], len(items)):
        step, item = items[i]
        state['다음'] = i
        save(out, record, state)
        print(f'{key} {step} {item[0]} {str(item[1])[:60] if len(item) > 1 else ""}', flush=True)
        if item[0] == 'env':
            T5.fill_env(lab)
            record.append({'단계': step, '키': '.env.example을 .env로 복사하고 LLM_API_KEY 한 줄을 채움(값은 남기지 않는다)'})
        elif item[0] in ('ask', 'say'):
            n += 1
            before = T5.files(lab)
            got = T5.ask_record(lab, out, n, step, item[1], item[2])
            got['부탁'] = f'{step}단계 ' + ('부탁' if item[0] == 'ask' else '가이드의 말') + f' {n}'
            got['새 파일 — app/features 밖'] = [k for k in got['바뀐 파일'] if k not in before and not k.startswith('app/features/')]
            record.append(got)
        elif item[0] == 'login':
            written = sorted(json.loads((lab / D.GOOGLE_LOGIN_FILE).read_text(encoding='utf-8')).get('scopes') or [])
            want = sorted(D.SCOPE + x for x in SCOPES[item[1]])
            if written != want:
                record.append({'단계': step, '멈춤': f'Codex가 적은 범위가 흐름과 다릅니다 — {written}'})
                save(out, record, state)
                raise SystemExit(f'{step}: 로그인 설정의 범위 {written} ≠ {want}')
            google = home / '.hyd-course' / 'login' / 'google'
            shutil.rmtree(google, ignore_errors=True)
            shutil.copytree(at / 'google' / item[1], google)
            record.append({'단계': step, '대신한 것': f'python run.py login google — 앞에서 사람이 그 범위({SCOPES[item[1]]})로 한 로그인을 씀'})
        elif item[0] == 'chat':
            code, text = chat(lab, home, item[1])
            keep_chat(lab, out, record, step, agent, item[1], code, text)
            if code:
                save(out, record, state)
                raise SystemExit(f'{step}단계 대화가 끝 코드 {code}로 멈췄습니다.\n' + '\n'.join(text.splitlines()[-10:]))
        else:
            code, text = command(lab, home, *item[1:])
            record.append({'단계': step, '명령': ' '.join(['python run.py', *item[1:]]), '끝 코드': code, '출력': text.splitlines()[:150]})
            if code:
                save(out, record, state)
                raise SystemExit(f'{step}단계 python run.py {" ".join(item[1:])}가 끝 코드 {code}로 멈췄습니다.\n' + '\n'.join(text.splitlines()[-8:]))
    state['다음'] = len(items)
    save(out, record, state)


L_AGENT = {'quiz': D.QUIZ_AGENT, 'report': D.REPORT_AGENT, 'briefing': D.BRIEF_AGENT}


def summary(out, record):
    chats = [r for r in record if '말마다 걸음' in r]
    s = {'제자리': {r['부탁']: {'바뀐 파일': r['바뀐 파일'], 'app/features 밖 새 파일': r['새 파일 — app/features 밖']} for r in record if '부탁' in r},
         '대화마다 걸음': [{'단계': r['단계'], '한도': r['한도'], '말마다 걸음': r['말마다 걸음'], '멈춘 까닭': (r['멈춘 까닭'] or {}).get('reason'), '토큰': r['토큰']} for r in chats],
         '가장 많이 쓴 걸음': max([x['걸음'] for r in chats for x in r['말마다 걸음']] or [0])}
    (out / 'summary.json').write_text(json.dumps(s, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    return s


def tidy(at):
    """노션에 이 시험이 만든 페이지(준비 명령이 「만듦」이라고 알린 것)를 휴지통으로 — 전부터 있던 것은 건드리지 않는다."""
    home = at / 'home'
    memory = home / '.hyd-course' / 'notion_pages.json'
    known = json.loads(memory.read_text(encoding='utf-8')) if memory.is_file() else {}
    made = (at / '만든것.txt').read_text(encoding='utf-8').splitlines() if (at / '만든것.txt').is_file() else []
    ids = [known[name]['id'] for name in (D.SETUP_PAGE, D.NOTES_PAGE) if name in made and isinstance(known.get(name), dict)]
    lab = next((p for p in (at / 'quiz', at / 'login-lab') if p.is_dir()))
    lab = next(p for p in lab.iterdir() if (p / 'run.py').is_file())
    if ids:
        values = at / '지울것.json'
        values.write_text(json.dumps({'page_ids': ids, 'user_confirmed': True}), encoding='utf-8')
        shutil.copy(values, lab / 'data' / 'trash.json')
        print(command(lab, home, 'call', 'notion', 'notion-delete-pages', '@data/trash.json')[1][-600:])
    print(f'노션 휴지통으로 {len(ids)}쪽. 구글 쪽에 남은 것(사람이 지운다 — 가이드 7-3의 8단계): 「{D.SETUP_PAGE}」 라벨의 메일 · 캘린더, 드라이브 「{D.SETUP_PAGE}」 · 「주간 보고」 폴더, 지메일 초안')
    link = home / '.hyd-course' / 'login' / 'notion'
    if link.exists():
        os.rmdir(link)                                # 접속점만 끊는다 — 받아 둔 노션 로그인 폴더는 그대로


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=['로그인', *STEPS, '치우기'])
    p.add_argument('--plan', action='store_true')
    p.add_argument('--built', type=Path)
    p.add_argument('--at', type=Path)
    p.add_argument('--out', type=Path)
    p.add_argument('--notion-login', type=Path, default=NOTION_LOGIN)
    p.add_argument('--이어', dest='resume', action='store_true')
    a = p.parse_args()
    if a.plan:
        for step, item in plan(a.what):
            print(step, item[0], *(str(x)[:90] for x in item[1:]))
        return 0
    at = a.at.resolve()
    at.mkdir(parents=True, exist_ok=True)
    if a.what == '로그인':
        login(a.built, at, a.notion_login)
        return 0
    if a.what == '치우기':
        tidy(at)
        return 0
    items, home, out = plan(a.what), at / 'home', a.out.resolve()
    if a.resume:
        record, state = (json.loads((out / x).read_text(encoding='utf-8')) for x in ('record.json', 'state.json'))
        lab = at / a.what / B.LABS[a.what]['name']
        if not (lab / '.env').exists() and state['다음'] > 0:
            T5.fill_env(lab)
    else:
        if out.exists() or (at / a.what).exists():
            raise SystemExit(f'{out} · {at / a.what}는 새 폴더여야 합니다.')
        out.mkdir(parents=True)
        lab = unpack(a.built, a.what, at / a.what)
        record, state = [], {'다음': 0}
    try:
        go(a.what, items, lab, home, at, out, record, state)
    finally:
        save(out, record, state)
        (lab / '.env').unlink(missing_ok=True)
        with (at / '만든것.txt').open('a', encoding='utf-8', newline='\n') as f:
            for r in record:
                for line in r.get('출력', []) if r.get('명령', '').endswith('setup') else []:
                    found = re.match(r'  만듦    「(.+?)」', line)
                    if found:
                        f.write(found.group(1) + '\n')
    print(json.dumps(summary(out, record), ensure_ascii=False, indent=1)[:6000])
    return 0


if __name__ == '__main__':
    sys.exit(main())
