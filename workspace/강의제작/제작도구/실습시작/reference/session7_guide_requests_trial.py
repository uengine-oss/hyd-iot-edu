"""통합 7회차 VS Code 랩의 에이전트 둘(quiz · office)을 실습 흐름의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다
— 코딩랩 「녹화 전 시험 넷」 ③(가이드 부탁 그대로). Codex 한도와 수업 중계를 쓰고, 실제 노션 · 구글 계정에 쓴다.

부탁 글의 정본은 흐름(`구성/통합반/07회차/실습흐름.md`) 한 곳이다 — 그 편 절의 「> 「…」」 줄을 차례로 읽어 글자 그대로 보낸다(5회차 도구의 asks_of).
에이전트에게 하는 말은 가이드 생성기의 CHATS(흐름과 글자까지 같은지 생성기가 본다)를 사람처럼 한 줄씩 친다. 퀴즈 문제에는 quiz_answer의 차례로 답한다 —
맞는 답 · 모자란 답 · 모르겠다.

한 사람의 PC처럼 둘이 홈 폴더 하나(<자리>/home — 로그인 · 기억 파일)를 함께 쓴다. 그래서 차례는 로그인 → quiz → office → 치우기다.

쓰는 법(저장소 루트에서, PYTHONUTF8=1, $T = 이 파일):
  <py> $T 로그인 --built <지은 폴더> --at <자리>
       사람이 동의 화면에서 세 번 누른다: ① 노션 ② 준비 명령(연습 메일 · 일정 넣기 — 끝나면 이 앱의 허가를 모두 거둔다) ③ 업무 에이전트의 범위 넷으로 구글 로그인.
       브라우저를 띄우지 않고 누를 주소를 <자리>/로그인주소.txt에 쓴다(줄마다 「번호 주소」). 연습 메일은 넣은 그날의 것이라, 같은 날 안에 office까지 돈다.
       그 계정에 지난 시험이 남긴 라벨의 메일 · 드라이브 「7회차 실습」 폴더 · 노션 페이지가 있으면 먼저 치운다(제목이 같아 새 자료가 올라가지 않는다).
  <py> $T <quiz|office> --built <지은 폴더> --at <자리> --out 작업/<작업 폴더>/판정/<새 이름> [--이어] [--보여줄것 <노션 맨 위 페이지 제목> …] [--메일은원본]
       --이어는 멈춘 차례부터 잇는다(<out>/state.json). 실제 계정에서는 늘 칸막이(session7_guard)를 끼운다 — 에이전트에게 연습 메일 · 일정 · 실습 페이지만 보이고,
       무엇을 막았는지는 <out>/칸막이.log에 남는다. 다른 페이지를 찾는 장면(q6)에 보일 연습용 페이지는 --보여줄것으로 더한다.
       회사 계정처럼 구글이 메일 내용을 가리고 주는 계정이면 --메일은원본 — 메일 읽기만 랩의 연습 메일 원본이 답하고, 초안과 나머지는 실제 계정이다.
  <py> $T <quiz|office> --built <지은 폴더> --at <새 자리> --out <새 폴더> --가짜계정
       계정만 가짜다 — Codex와 LLM은 진짜고, 노션 · 구글로 가는 요청은 이 프로세스가 띄운 가짜 서버(session7_fakes)로 간다. 로그인할 것도 치울 것도 없다.
       부탁 글 · 스킬 · LLM이 하는 일을 볼 때 쓴다(로그인 화면, 노션 · 구글 독스에 그려진 모양은 실제 계정으로만 본다). 끝나면 가짜 계정에 남은 것을 <out>/가짜계정.json에
       적는다. 서버가 이 프로세스 안에 있어 --이어는 되지 않는다.
  <py> $T 치우기 --at <자리>
       노션에 이 시험이 만든 페이지를 휴지통으로 보내고(전부터 있던 「내 학습 노트」는 건드리지 않는다) 두 로그인의 허가를 거둔다. 구글 쪽에 남은 것은 목록으로 알린다 — 이 앱은 지우지 못한다.
  <py> $T <quiz|office> --plan        — 차례만 찍는다(아무것도 부르지 않는다)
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
from rehearsal_order import STUDENT_PYTHON, student_env      # noqa: E402
import build_session7_projects as B      # noqa: E402
import data_session7 as D      # noqa: E402
import session7_guard as G      # noqa: E402
import session7_lab_guides as L      # noqa: E402
from session7_trials import FAKE_CLIENT      # noqa: E402

NOTE = {name: body for name, _, _, body, _ in D.SPARE_CARDS}
SCOPES = ['gmail.readonly', 'calendar.events.readonly', 'drive.file', 'gmail.drafts.create']
CHAT = L.CHATS

QUIZ = [('01', ('env',)), ('01', ('run', 'check')), ('01', ('run', 'setup')), ('01', ('run', 'check')), ('02', ('run', 'server-tools', 'notion')), ('02', ('ask', 1, NEW)), ('02', ('run', 'tools')),
        ('03', ('ask', 1, GO)), ('03', ('chat', CHAT['q3'])), ('04', ('ask', 1, GO)), ('04', ('ask', 2, GO)), ('05', ('chat', CHAT['q5'])), ('06', ('chat', CHAT['q6']))]
OFFICE = [('01', ('env',)), ('01', ('run', 'check')), ('01', ('run', 'setup')), ('02', ('ask', 1, NEW)), ('03', ('run', 'server-tools', *D.OFFICE_SERVERS)), ('03', ('ask', 1, GO)),
          ('03', ('login',)), ('03', ('run', 'tools')), ('03', ('run', 'check')), ('04', ('ask', 1, GO)), ('05', ('chat', CHAT['o5'])), ('06', ('ask', 1, GO)), ('06', ('chat', CHAT['o6'])),
          ('07', ('run', 'setup', 'drive')), ('07', ('chat', CHAT['o7'])), ('08', ('ask', 1, GO)), ('08', ('chat', CHAT['o8'])), ('09', ('chat', CHAT['o9'])), ('09', ('ask', 1, GO)),
          ('09', ('chat', CHAT['o9'])), ('09', ('chat', CHAT['o8']))]
STEPS = {'quiz': QUIZ, 'office': OFFICE}


# ───────────── 차례 ─────────────
def plan(key):
    """흐름의 부탁 글을 차례에 끼운다 — 흐름에 있는데 차례에 없는 부탁이 있으면 멈춘다."""
    (_, flow), used, items = L.flow(key), set(), []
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
WORLD = {}      # 학생 명령과 Codex가 돌리는 명령에 얹는 환경 — 실제 계정이면 칸막이(session7_guard), --가짜계정이면 노션 · 구글로 가는 요청을 가짜 서버로 돌리는 것(session7_fakes SITE)


def fake_accounts(at):
    """1회차부터 노트를 적어 온 학생의 가짜 노션과 빈 가짜 구글을 띄운다."""
    import session7_fakes as FK
    (at / 'site').mkdir(parents=True)
    (at / 'site/sitecustomize.py').write_text(FK.SITE, encoding='utf-8', newline='\n')
    web = FK.Web(FK.NotionData(D.SPARE_CARDS), FK.GoogleData(), FAKE_CLIENT)
    WORLD.update({'PYTHONPATH': str(at / 'site'), 'TRIAL_HOSTS': json.dumps(web.hosts()), 'PYTHONDONTWRITEBYTECODE': '1'})
    os.environ.update(WORLD)
    return web


def left_in(web):
    """가짜 계정에 남은 것 — 노션 페이지와 줄, 드라이브의 문서 · 시트, 메일 초안, 보낸 메일(없어야 한다), 서버가 짚은 문제."""
    n, g = web.notion, web.google
    return {'노션': [{k: v.get(k) for k in ('title', 'kind', 'props', 'content')} for v in n.pages.values()], '드라이브': [{k: v.get(k) for k in ('title', 'mimeType', 'text', 'marks', 'rows', 'charts')} for v in g.files.values()],
            '초안': g.drafts, '보낸 메일': g.sent, '공유': g.shared, '문제': web.problems}


def env_for(home):
    return student_env() | {'USERPROFILE': str(home), 'HOME': str(home), 'PYTHONIOENCODING': 'utf-8', 'PYTHONUNBUFFERED': '1'} | WORLD      # 파이프로 주고받는 글자표만 맞춘다


def command(lab, home, *args, stdin=''):
    run = subprocess.run([STUDENT_PYTHON, 'run.py', *args, '--no-open'], cwd=lab, input=stdin.encode('utf-8'), capture_output=True, env=env_for(home), timeout=3600)
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def unpack(built, key, where):
    """학생이 받는 ZIP 그대로 — 구글 랩은 앱 신분증이 든 배포 ZIP."""
    name = B.LABS[key]['name']
    with zipfile.ZipFile(Path(built) / ('배포' if key in B.GOOGLE_LABS else '') / f'{name}.zip') as z:
        z.extractall(where)
    return Path(where) / name


def scopes_into(lab):
    p = lab / D.GOOGLE_LOGIN_FILE
    v = json.loads(p.read_text(encoding='utf-8')) | {'scopes': [D.SCOPE + x for x in SCOPES]}
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def human(lab, home, at, number, *args):
    """사람이 동의 화면에서 누르는 명령 — 누를 주소를 <자리>/로그인주소.txt에 더하고 끝날 때까지 기다린다. 명령이 찍은 줄들을 준다."""
    run = subprocess.Popen([STUDENT_PYTHON, 'run.py', *args, '--no-open'], cwd=lab, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env_for(home))
    text = []
    for raw in run.stdout:
        line = raw.decode('utf-8', 'replace').rstrip()
        text.append(line)
        found = re.search(r'https://(?:accounts\.google\.com|mcp\.notion\.com/authorize)\S+', line)
        if found:
            with (at / '로그인주소.txt').open('a', encoding='utf-8', newline='\n') as f:
                f.write(f'{number} {found.group(0)}\n')
        else:
            print(f'  {line}', flush=True)
    if run.wait():
        raise SystemExit(f'{number}번 로그인 명령이 끝 코드 {run.returncode}로 멈췄습니다.')
    return text


def note_made(at, lines):
    """준비 명령이 「만듦」이라고 알린 이름 — 치우기가 이 시험이 만든 것만 치우게 적어 둔다."""
    with (at / '만든것.txt').open('a', encoding='utf-8', newline='\n') as f:
        f.writelines(m.group(1) + '\n' for m in (re.match(r'  만듦    「(.+?)」', x) for x in lines) if m)


def login(built, at):
    home, kept = at / 'home', at / 'google'
    course = home / '.hyd-course'
    lab = at / 'login-lab' / B.LABS['office']['name']
    if not lab.exists():
        unpack(built, 'office', at / 'login-lab')
        p = lab / 'app/utils/oauth.py'                 # 이 시험 사본만 — 사람이 다른 일을 하다 와도 되게 기다리는 시간을 늘린다
        s = p.read_text(encoding='utf-8')
        assert s.count('WAIT_S = 300') == 1
        p.write_text(s.replace('WAIT_S = 300', 'WAIT_S = 7200'), encoding='utf-8', newline='\n')
    (at / '로그인주소.txt').unlink(missing_ok=True)
    if not (course / 'login' / 'notion' / 'token.json').is_file():
        human(lab, home, at, 1, 'login', 'notion')
    note_made(at, human(lab, home, at, 2, 'setup'))
    scopes_into(lab)
    human(lab, home, at, 3, 'login', 'google')
    shutil.rmtree(kept, ignore_errors=True)
    shutil.copytree(course / 'login' / 'google', kept)
    print('로그인을 마쳤습니다.')


# ───────────── 대화 ─────────────
def quiz_answer(question, number):
    """퀴즈 문제 하나의 답 — 차례대로 맞는 답 · 모자란 답 · 모르겠다(흐름 5단계). 문제의 주제가 연습용 노트에 있으면 그 글로 답한다."""
    body = next((b for n, b in NOTE.items() if n in question), '')
    first = re.split(r'(?<=\.)\s+', body)[0] if body else '대강은 알겠는데 정확히는 기억이 안 나요'
    return [body or '노트에 적은 대로 이해하고 있어요', first, '모르겠어요'][(number - 1) % 3]


def chat(lab, home, lines, wait=3600):
    """사람처럼 주고받는다 — 「나 >」에는 할 말을 차례로(다 하면 빈 줄), 「답 >」에는 퀴즈 답을, 채점을 다 읽었으면 Enter를."""
    run = subprocess.Popen([STUDENT_PYTHON, 'run.py', 'chat', '--no-open'], cwd=lab, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env_for(home))
    buf, left, pos, asked = bytearray(), list(lines), 0, 0
    threading.Thread(target=lambda: [buf.extend(x) for x in iter(lambda: os.read(run.stdout.fileno(), 4096), b'')], daemon=True).start()

    def put(line):
        run.stdin.write((line + '\n').encode('utf-8'))
        run.stdin.flush()
    end = time.monotonic() + wait
    while run.poll() is None and time.monotonic() < end:
        text = buf.decode('utf-8', 'replace')
        tail = text[pos:]
        if tail.endswith(L.ANSWER):
            asked += 1
            pos = len(text)
            time.sleep(2)
            put(quiz_answer(tail[tail.rfind('[문제'):], asked))
        elif tail.endswith(L.READ_ON):
            put('')
            pos = len(text)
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
        elif item[0] == 'ask':
            n += 1
            before = T5.files(lab)
            got = T5.ask_record(lab, out, n, step, item[1], item[2])
            got['부탁'] = f'{step}단계 부탁 {n}'
            got['새 파일 — app/features 밖'] = [k for k in got['바뀐 파일'] if k not in before and not k.startswith('app/features/')]
            record.append(got)
        elif item[0] == 'login':
            written = sorted(json.loads((lab / D.GOOGLE_LOGIN_FILE).read_text(encoding='utf-8')).get('scopes') or [])
            want = sorted(D.SCOPE + x for x in SCOPES)
            if written != want:
                record.append({'단계': step, '멈춤': f'Codex가 적은 범위가 흐름과 다릅니다 — {written}'})
                save(out, record, state)
                raise SystemExit(f'{step}: 로그인 설정의 범위 {written} ≠ {want}')
            if 'TRIAL_HOSTS' in WORLD:
                code, text = command(lab, home, 'login', 'google')
                record.append({'단계': step, '명령': 'python run.py login google', '끝 코드': code, '출력': text.splitlines()[:40]})
                if code:
                    raise SystemExit(f'{step}단계 로그인이 끝 코드 {code}로 멈췄습니다.\n{text[-800:]}')
                continue
            google = home / '.hyd-course' / 'login' / 'google'
            shutil.rmtree(google, ignore_errors=True)
            shutil.copytree(at / 'google', google)
            record.append({'단계': step, '대신한 것': f'python run.py login google — 앞에서 사람이 그 범위({SCOPES})로 한 로그인을 씀'})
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


L_AGENT = {'quiz': D.QUIZ_AGENT, 'office': D.OFFICE_AGENT}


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
    lab = at / 'login-lab' / B.LABS['office']['name']      # 구글 앱 신분증이 든 사본 — 없는 폴더에서 로그아웃하면 이 PC의 토큰만 지워지고 구글 쪽 허가가 남는다
    if not (course := home / '.hyd-course/login/google').is_dir() or not any(course.iterdir()):
        shutil.copytree(at / 'google', course, dirs_exist_ok=True)
    if ids:
        values = at / '지울것.json'
        values.write_text(json.dumps({'page_ids': ids, 'user_confirmed': True}), encoding='utf-8')
        shutil.copy(values, lab / 'data' / 'trash.json')
        print(command(lab, home, 'call', 'notion', 'notion-delete-pages', '@data/trash.json')[1][-600:])
    print(f'노션 휴지통으로 {len(ids)}쪽. 구글 쪽에 남은 것(사람이 지운다 — 가이드 7-2 · 7-3의 11단계): 「{D.SETUP_PAGE}」 라벨의 메일 · 캘린더, 드라이브 「{D.SETUP_PAGE}」 폴더 · 「주간 보고」 문서, 지메일 초안')
    for service in ('google', 'notion'):
        print(command(lab, home, 'logout', service)[1].strip()[-300:])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=['로그인', *STEPS, '치우기'])
    p.add_argument('--plan', action='store_true')
    p.add_argument('--built', type=Path)
    p.add_argument('--at', type=Path)
    p.add_argument('--out', type=Path)
    p.add_argument('--보여줄것', dest='shown', nargs='*', default=[])
    p.add_argument('--메일은원본', dest='own_mail', action='store_true')
    p.add_argument('--이어', dest='resume', action='store_true')
    p.add_argument('--가짜계정', dest='fake', action='store_true')
    a = p.parse_args()
    if a.plan:
        for step, item in plan(a.what):
            print(step, item[0], *(str(x)[:90] for x in item[1:]))
        return 0
    at = a.at.resolve()
    at.mkdir(parents=True, exist_ok=True)
    if not a.fake:
        WORLD.update(G.env(at, at / 'home', roots=a.shown))
        os.environ.update(WORLD)
    if a.what == '로그인':
        login(a.built, at)
        return 0
    if a.what == '치우기':
        tidy(at)
        return 0
    items, home, out, web = plan(a.what), at / 'home', a.out.resolve(), None
    if a.resume:
        if a.fake:
            raise SystemExit('--가짜계정은 이어 돌리지 못합니다 — 가짜 서버가 앞 프로세스와 함께 끝났습니다.')
        record, state = (json.loads((out / x).read_text(encoding='utf-8')) for x in ('record.json', 'state.json'))
        lab = at / a.what / B.LABS[a.what]['name']
        if not (lab / '.env').exists() and state['다음'] > 0:
            T5.fill_env(lab)
    else:
        if out.exists() or (at / a.what).exists():
            raise SystemExit(f'{out} · {at / a.what}는 새 폴더여야 합니다.')
        out.mkdir(parents=True)
        lab = unpack(a.built, a.what, at / a.what)
        if not a.fake:
            G.lock(lab)
        record, state = [], {'다음': 0}
        if a.fake:
            web = fake_accounts(at)
            if a.what in B.GOOGLE_LABS:
                (lab / B.CLIENT_FILE).write_text(json.dumps({'installed': {'client_id': FAKE_CLIENT['id'], 'client_secret': FAKE_CLIENT['secret']}}), encoding='utf-8')
            code, text = command(lab, home, 'login', 'notion')
            if code:
                raise SystemExit(f'가짜 노션 로그인이 끝 코드 {code}로 멈췄습니다.\n{text[-800:]}')
    if a.own_mail and not a.fake:
        box, address = G.mailbox(lab)      # 이 프로세스가 도는 동안만 답한다
        G.env(at, home, roots=a.shown, mailbox=address)
    try:
        go(a.what, items, lab, home, at, out, record, state)
    finally:
        save(out, record, state)
        (lab / '.env').unlink(missing_ok=True)
        if web:
            (out / '가짜계정.json').write_text(json.dumps(left_in(web), ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8', newline='')
        else:
            note_made(at, [x for r in record if r.get('명령', '').endswith('setup') for x in r.get('출력', [])])
            if (at / '칸막이.log').is_file():
                shutil.copy(at / '칸막이.log', out / '칸막이.log')
    print(json.dumps(summary(out, record), ensure_ascii=False, indent=1)[:6000])
    return 0


if __name__ == '__main__':
    sys.exit(main())
