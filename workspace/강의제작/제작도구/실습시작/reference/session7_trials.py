"""7회차 VS Code 랩의 시험 ①(코딩랩 「녹화 전 시험 넷」의 강사 참조) — LLM · 노션 · 구글 대신 이 PC의 가짜가 답한다(session7_fakes — 돈 · 계정이 들지 않는다).
학생이 받을 ZIP을 그대로 푼 폴더에서, 학생 조건(UTF-8 모드 꺼짐 · 출력은 파이프)으로 돌린다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session7_trials.py \
        --lab <quiz|office> --built <build_session7_projects.py <그 랩> --dest 폴더> --out <새 폴더> [--part <부분> …]
    부분마다 새 가짜 계정에서 시작해 따로 돌릴 수 있다(하나에 1분 안쪽). 주지 않으면 그 랩의 부분을 차례로 다 돈다. 노션 로그인이 쓰는 이 PC의 포트가 셋이라 함께 돌리는 시험은 셋까지.
      quiz    받기 · 풀기 · 입력 · 다른노트 · 가이드
      office  받기 · 연결 · 오전 · 오후 · 이음 · 가져가기 · 입력 · 가이드

보는 것:
  - 받은 폴더(학생 ZIP) — 빈 자리 · 배관 · 신분증(배포 ZIP에만) · 강사 답이 없음
  - 준비 명령 — 있는 것은 손대지 않고 없는 것만, 중간에 끊겨도 다시 치면 이어서
  - 강사 판(reference/session7_*)과 학생이 고를 법한 다른 판으로 제공 코드가 뜻이 맞는 답을 내나. 참값은 원자료(data_session7)에서 따로 센다
  - 2편의 하루가 이어지나 — 오전에 지메일 · 캘린더 · 노션으로 일한 에이전트가 오후에 드라이브 · 시트 · 독스로 일하고, 준비 명령을 두 번 넣는 차례가 어긋나도 할 일을 알려 준다
  - 넣을 수 없는 입력에 알림이 맞게 뜨나
  - 가져가기 셋 — 판단 한 줄을 바꾸면 결과가 따라 바뀌나, 처음 보는 같은 꼴 자료에 고치지 않고 도나, .env만 바꿔 도나
  - 키 없이 다시 보기(완성본의 길) — 서버에 닿지 않고 같은 대화를 다시 보이나
  - 출력 · 랩 폴더 어디에도 토큰 · 클라이언트 비밀이 없나
  - 가이드의 명령 창 결과(session7_lab_guides.SHOWN)가 가이드 차례대로 친 실제 출력에 그 차례로 있나, 줄마다 한 글자를 바꾼 판 · 줄인 자리를 지운 판을 잡나
재지 못하는 것: 가짜 LLM은 스킬에 적힌 대로 도구를 부르는 흉내라, 실제 LLM이 스킬을 따르는지 · Codex가 부탁 글로 이런 스킬을 쓰는지는 ③ · ④가 본다.
결과: <out>/결과.json(종료 코드 0 = 모두 통과). 띄운 가짜 서버는 끝에 끈다. 시험 폴더의 .env는 끝에 지운다.
"""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import argparse
import html
import json
import locale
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
import build_session7_projects as B      # noqa: E402
import data_session7 as D                # noqa: E402
import session7_fakes as FK              # noqa: E402
import session7_lab_guides as GL         # noqa: E402
from session6_skill_trials import Checks  # noqa: E402
from rehearsal_order import STUDENT_PYTHON  # noqa: E402

KEY, MODEL = 'sk-session7test-0123456789abcdef', 'coding'
KEY2, MODEL2 = 'sk-session7othertest-fedcba9876543210', 'other-model'
FAKE_CLIENT = {'id': 'fake-client-7f3a.apps.googleusercontent.com', 'secret': 'GOCSPX-fakesecret7c41d2e9a0b8'}
STUDENT_OFF = ('PYTHONUTF8', 'PYTHONIOENCODING')
KST = timezone(timedelta(hours=9))
SCOPES = ['gmail.readonly', 'calendar.events.readonly', 'drive.file', 'gmail.drafts.create']      # 흐름 2편 2단계에서 고르는 넷
OWN_PAGE = '개인 — 이사 준비 체크리스트'      # 학생이 노션에 손으로 만든 페이지(가짜 노션이 미리 둔다 — session7_fakes.NotionData)
NOTE = {name: body for name, _, _, body, _ in D.SPARE_CARDS}      # 주제: 노트에 적은 글 — 그대로 답하면 맞음
PICKED = [x[0] for lv in D.UNDERSTANDING[:2] for x in D.SPARE_CARDS if x[2] == lv]      # 강사 판 스킬이 물을 주제의 차례(설명 못함 → 대충 앎)
PICK_LINE = '복습 대상: 이해도가 설명 못함, 대충 앎인 주제'      # 강사 판 스킬의 그 줄 — 학생이 자기 말로 바꾸는 자리
TIDY_ASK, QUIZ_ASK, OTHER_ASK = (GL.CHATS[k][0] for k in ('q3', 'q5', 'q6'))      # 흐름 1편에서 에이전트에게 하는 말(정본은 흐름 — 가이드 검사가 견준다)
BRIEF_ASK, REPORT_ASK, MISSING_ASK = (GL.CHATS[k][0] for k in ('o5', 'o8', 'o9'))      # 흐름 2편의 말
NEW_WEEK = ('data/weekly/2026-12-14_week.csv', '실적 — 12/14~12/18',
            [('2026-12-14', 430, 2), ('2026-12-15', 415, 3), ('2026-12-16', 409, 2), ('2026-12-17', 0, 5), ('2026-12-18', 422, 1)])
NEW_MEMO = ('업무 메모 — 12/14~12/18', '12/14~12/18', ['한 일', '- 연말 재고 조사', '', '문제와 조치', '- 12/17 정전으로 생산 멈춤 — 비상 발전기 점검', '',
                                                     '다음 주', '- 정전 보고서 제출'])
OTHER_NOTES = [('PID 제어', 'AI 실습', '설명 못함', '목표 값과 지금 값의 차이로 출력을 정한다. 비례 · 적분 · 미분 세 몫을 더한다.', '적분 몫이 왜 쌓이는지'),
               ('OPC UA', '도구', '대충 앎', '설비 데이터를 주고받는 산업 표준이다. 서버가 주소 공간에 값을 내놓는다.', '')]


class Lab:
    """시험 한 벌의 실행 환경 — 가짜 서버 주소 · 홈 폴더(로그인 자리) · 학생 조건."""

    def __init__(self, site, web, home):
        self.site, self.web, self.home = Path(site), web, Path(home)

    def run(self, folder, *args, stdin='', extra=None, home=None):
        e = {k: v for k, v in os.environ.items() if k not in STUDENT_OFF} | {'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': str(self.site),
                                                                           'TRIAL_HOSTS': json.dumps(self.web.hosts()), 'USERPROFILE': str(home or self.home),
                                                                           'HOME': str(home or self.home)} | (extra or {})
        p = subprocess.run([STUDENT_PYTHON, 'run.py', *args, '--no-open'], cwd=folder, capture_output=True, env=e, timeout=180,
                           input=stdin if isinstance(stdin, bytes) else stdin.encode('utf-8'))
        text = (p.stdout + p.stderr).decode('utf-8', 'replace')
        for mark in ('Traceback', 'UnicodeEncodeError', 'UnicodeDecodeError'):
            if mark in text:
                text = f'[{mark}] ' + text
        return p.returncode, text


def write(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(text if isinstance(text, bytes) else text.encode('utf-8'))


def env(folder, relay, key=KEY, model=MODEL):
    write(Path(folder) / '.env', f'OPENAI_BASE_URL=http://127.0.0.1:{relay.server_address[1]}/v1\nLLM_API_KEY={key}\nLLM_MODEL={model}\n')


def unpack(archive, where):
    with zipfile.ZipFile(archive) as z:
        z.extractall(where)
    return Path(where)


def copy_lab(src, dest, keep_output=False):
    ignore = ['__pycache__', '.env'] + ([] if keep_output else ['output'])
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(*ignore))
    return Path(dest)


def apply(folder, files, drop=()):
    for rel, text in files.items():
        write(Path(folder) / rel, text)
    for rel in drop:
        target = Path(folder) / rel
        shutil.rmtree(target) if target.is_dir() else target.unlink()
    return folder


def edit_json(path, change):
    value = json.loads(Path(path).read_text(encoding='utf-8'))
    change(value)
    write(path, json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def trace_of(folder, name):
    p = Path(folder) / 'output/trace' / f'{name}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None


RAW = re.compile(r'[0-9a-f]{16}|[0-9a-f]{8}-[0-9a-f]{4}-|\\n|\{"|\["')      # 사람이 읽지 못하는 글 — 메일 · 페이지의 번호, 글로 남은 줄바꿈 표시, JSON 괄호


def screen(folder):
    """결과 화면에서 접어 둔 실행 기록 앞까지의 글(태그를 뗀 것) — 맨 위 띠 · 주고받은 말 · 걸음 줄의 줄들."""
    plain = lambda x: ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', x)).split())
    top, rest = (Path(folder) / 'output/result.html').read_text(encoding='utf-8').split('<h2>실행 기록')[0].split('<h2>주고받은 말</h2>')
    talk, steps = rest.split('<h2>걸음 줄')
    return plain(top.split('class="lead"')[1]), plain(talk), [re.sub(r'https?://\S+', '(주소)', plain(x)) for x in re.findall(r'<tr.*?</tr>', steps, re.S)]      # 글 속의 주소는 번호로 보지 않는다


def new_links(folder):
    """결과 화면 맨 위의 「새로 생긴 것」 — {서버: [(이름, 여는 주소)]}."""
    top = (Path(folder) / 'output/result.html').read_text(encoding='utf-8').split('<h2>주고받은 말</h2>')[0]
    return {html.unescape(where): [(html.unescape(n), html.unescape(u)) for u, n in re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', line)] for where, line in re.findall(r'<p>(\w+ 서버)에 새로 생긴 것 — (.*?)</p>', top)}


def counted(folder, t):
    """실행 기록의 도구를 서버가 붙인 표시로 센 것 — (읽은 횟수, 쓴 횟수)."""
    marks = {x['name']: x['annotations']['readOnlyHint'] for p in (Path(folder) / 'output/server_tools').glob('*.json') for x in json.loads(p.read_text(encoding='utf-8'))['tools']}
    seen = [marks[r['tool']] for r in runs(t) if r['tool'] in marks and r['status'] == 'ok' and not (isinstance(r['result'], dict) and r['result'].get('error'))]
    return seen.count(True), seen.count(False)


def runs(t):
    return [r for s in t['steps'] for r in s.get('tool_runs', [])] if t else []


def tools_of(folder):
    p = Path(folder) / 'output/tools.json'
    return [s['function']['name'] for s in json.loads(p.read_text(encoding='utf-8'))] if p.is_file() else []


def recorded_command(folder, t):
    """그 대화의 마지막 걸음 답 기록에 적힌 명령 — 키 없이 같은 대화를 다시 보일 명령."""
    p = Path(folder) / 'output/model_responses' / f'{t["steps"][-1]["request_key"]}.json'
    return json.loads(p.read_text(encoding='utf-8'))['command']


def said_of(command):
    """답 기록에 적힌 대화 명령(chat "말1" "말2" --agent x) → 그 말들."""
    return [json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"', command)]


def chat_line(*said):
    return ['chat', *said]


# ───────────── 1편 — quiz ─────────────
READ = ''            # 채점을 다 읽고 누르는 Enter — 다음 문제는 그 뒤에 나온다(app/utils/quiz_clock.py)


def typed_lines(*answers):
    """퀴즈의 답을 한 줄씩 — 학생 조건의 파이썬은 파이프 입력을 이 PC의 로캘 인코딩으로 읽는다."""
    return ''.join(x + '\n' for x in answers).encode(locale.getencoding())


def part_of(topic):
    """노트 글의 첫 문장만 답한 것 — 나머지가 빠져 모호함이 되는 답."""
    return re.split(r'(?<=\.)\s+', NOTE[topic])[0]


def asked_of(t):
    """그 대화에서 낸 문제 [(문제, 앞 문제의 채점 · 해설, 학생 답)]."""
    return [(r['arguments']['question'], r['arguments'].get('feedback', ''), r['result'].removeprefix('문제: ' + r['arguments']['question'].strip() + '\n학생 답: ')) for r in runs(t) if r['tool'] == 'ask_quiz']


def question_of(topic):
    return f'「{topic}」을 노트를 덮고 설명해 보세요.'


def wrong_cards(notion):
    ds = notion.source_named(D.WRONG_DB)
    return [p for p in notion.pages.values() if p['kind'] == 'row' and p['parent'] == ds]


def quiz_world(site, out, home, notes):
    """가짜 노션 하나와 그 노션에 로그인할 학생 PC 하나."""
    notion = FK.NotionData(notes)
    web = FK.Web(notion, FK.GoogleData(), FAKE_CLIENT)
    return notion, web, Lab(site, web, out / home)


def in_world(world, work):
    """가짜 계정 하나를 세워 그 부분을 돌리고, 끝나면 서버를 끈다 → 그동안 나간 토큰 · 코드(어디에도 남지 않았는지 끝에 본다)."""
    data, web, lab = world
    try:
        work(data, web, lab)
        return set(web.issued)
    finally:
        web.shutdown()
        web.server_close()


def quiz_ready(built, out, lab, relay, where='q-ref'):
    """로그인하고 준비 명령을 친 뒤 강사 마지막 판을 넣은 폴더."""
    name = B.LABS['quiz']['name']
    ref = unpack(Path(built) / f'{name}.zip', out / where) / name
    lab.run(ref, 'login', 'notion')
    lab.run(ref, 'setup')
    env(ref, relay)
    return apply(ref, B.quiz_reference())


def quiz_start(c, built, out, site, relay):
    return in_world(quiz_world(site, out, 'home-quiz', D.SPARE_CARDS), lambda notion, web, lab: _quiz_start(c, built, out, lab, notion, web))


def quiz_play(c, built, out, site, relay):
    return in_world(quiz_world(site, out, 'home-quiz', D.SPARE_CARDS), lambda notion, web, lab: _quiz_play(c, built, out, lab, notion, web, relay))


def quiz_inputs(c, built, out, site, relay):
    return in_world(quiz_world(site, out, 'home-quiz', D.SPARE_CARDS), lambda notion, web, lab: _quiz_inputs(c, built, out, lab, notion, relay))


def quiz_other_notes(c, built, out, site, relay):
    issued = in_world(quiz_world(site, out, 'home-no-notes', None), lambda notion, web, lab: _quiz_no_notes(c, built, out, lab, notion, web, relay))
    for kind, notes in (('own', D.STUDENT_CARDS), ('fresh', OTHER_NOTES)):
        issued |= in_world(quiz_world(site, out, f'home-{kind}', notes), lambda notion, web, lab, kind=kind, notes=notes: _quiz_own_words(c, built, out, lab, notion, relay, kind, notes))
    return issued


def _quiz_start(c, built, out, lab, notion, web):
    """받은 폴더 · 연결 점검 · 로그인 · 준비 명령(1회차 노트가 있는 학생) · 서버의 도구 목록."""
    name = B.LABS['quiz']['name']
    student = unpack(Path(built) / f'{name}.zip', out / 'q-student') / name
    settings = json.loads((student / B.QUIZ_DIR / 'agent.json').read_text(encoding='utf-8'))
    c('[Q1] 받은 폴더 — 지시 빈칸 · 노션 서버 한 줄 · 빈 허용 목록 · 승인 줄 · 승인 배관 없음 · 스킬 자리 없음 · 강사 스킬 · 프로그램 없음',
      (student / B.QUIZ_DIR / 'instructions.md').read_text(encoding='utf-8') == D.QUIZ_INSTRUCTIONS_BLANK
      and settings['mcp_servers'] == {'notion': {'url': D.NOTION_URL, 'auth': 'notion', 'enabled_tools': []}} and 'needs_approval' not in settings
      and not (student / 'app/utils/approval.py').exists()
      and not (student / B.SKILLS).exists() and not list(student.rglob('next_review.py')) and not list(student.rglob('SKILL.md')), settings)
    same = {rel: (student / rel).read_text(encoding='utf-8') == (HERE.parent / src).read_text(encoding='utf-8')
            for rel, src in (B.PIPES | B.LAB_PIPES['quiz']).items()}
    c('[Q1] 배관은 공용 파일 그대로(에이전트 루프 · 서버 연결 · 스킬 · 로그인 · 연결 점검 · 퀴즈 시계 · 결과 화면)', all(same.values()), same)
    rules = (student / 'AGENTS.md').read_text(encoding='utf-8')
    c('[Q1] 규칙 파일 — 공통 규칙 + 랩별 줄 셋(스킬 자리와 이름 · 스킬 프로그램은 표준 라이브러리로 · 노션 · LLM 명령은 사용자 터미널에서)뿐', rules.startswith('# AI가 지킬 공통 규칙')
      and rules.rstrip().endswith(B.SKILL_RULE + '\n' + B.NET_RULE.format(more='')) and rules.count('\n- ') == 8, rules[-600:])

    code, text = lab.run(student, 'check')
    c('[Q2] 로그인 전 연결 점검 — 노션 로그인 「없다」, 노션 준비물은 로그인 뒤에 본다고 알림, LLM 키 「없다」', code == 0 and '없다  노션 로그인' in text
      and '노션에 로그인한 뒤' in text and '없다  LLM 키' in text, text)
    code, text = lab.run(student, 'login', 'notion')
    tok = lab.home / '.hyd-course/login/notion/token.json'
    c('[Q3] login notion — 찾기 · 동적 등록 · PKCE 허가 · 토큰(가짜 노션이 확인), 토큰은 랩 폴더 밖 홈에', code == 0 and '노션에 로그인했습니다' in text
      and '가짜 노션 워크스페이스' in text and tok.is_file() and web.count.get('register:notion') == 1 and not web.problems, (code, text[-600:], web.problems))
    code, text = lab.run(student, 'check')
    c('[Q4] 로그인 뒤 연결 점검 — 1회차의 내 학습 노트 「있다」, 준비 명령이 만들 「7회차 실습」은 「없다」와 할 일', code == 0 and '있다  노션 로그인' in text
      and f'있다  노션 「{D.NOTES_PAGE}」' in text and f'없다  노션 「{D.SETUP_PAGE}」 페이지 — python run.py setup' in text, text)
    before = {k: json.dumps(v, ensure_ascii=False, sort_keys=True) for k, v in notion.pages.items()}
    notion.lag = 3600            # 이 사이에 만든 페이지는 찾기에 걸리지 않는다(실물의 색인 지연 — 다시 쳐도 겹쳐 만들지 않는지 본다)
    web.fail_once = {'notion-create-database'}
    code, text = lab.run(student, 'setup')
    tops = [p for p in notion.pages.values() if p['title'] == D.SETUP_PAGE and p['parent'] is None]
    c('[Q4] 준비 명령이 중간에 노션 503을 만나면 — 거기서 멈추고 「다시 칩니다」를 알림(맨 위 페이지까지는 만들어짐)', code != 0 and 'python run.py setup을 다시' in text
      and len(tops) == 1 and notion.source_named(D.WRONG_DB) is None, (code, text[-500:]))
    code, text = lab.run(student, 'setup')
    ds = notion.source_named(D.WRONG_DB)
    db = notion.pages[notion.sources[ds]['db']] if ds else None
    c('[Q4] 준비 명령을 다시 치면 — 있던 「7회차 실습」은 그대로 두고 그 안에 빈 「오답 노트」(문제 · 결과 · 내 답 · 바른 답 · 해설 · 노트 · 다시 볼 날 · 맞힌 날)를 만듦', code == 0
      and f'그대로  「{D.SETUP_PAGE}」' in text and f'만듦    「{D.WRONG_DB}」' in text and db and db['parent'] == tops[0]['id']
      and notion.sources[ds]['schema'] == D.WRONG_PROPS and notion.sources[ds]['options']['결과'] == [w for w, _ in D.WRONG_RESULTS] and not wrong_cards(notion)
      and len([p for p in notion.pages.values() if p['title'] == D.SETUP_PAGE]) == 1, (code, text[-500:]))
    c('[Q4] 새로 만든 오답 노트 표가 칸을 준비 파일의 차례로 보여 줌(노션이 늘어놓는 가나다 차례 그대로면 「바른 답」 · 「해설」이 화면 밖으로 밀린다)', ds and notion.sources[ds]['shown'] == list(D.WRONG_PROPS), ds and notion.sources[ds]['shown'])
    c('[Q4] 1회차부터 적어 온 「내 학습 노트」가 있으면 — 손대지 않는다고 알리고 노트 · 카드가 한 글자도 바뀌지 않음(같은 이름을 또 만들지도 않음)',
      f'그대로  「{D.NOTES_PAGE}」' in text and all(json.dumps(notion.pages[k], ensure_ascii=False, sort_keys=True) == v for k, v in before.items())
      and len([p for p in notion.pages.values() if p['title'] == D.NOTES_PAGE]) == 1, text[-500:])
    c('[Q4] 준비 명령 끝 줄의 조사가 페이지 이름의 받침을 따름(「7회차 실습」을 엽니다 — 리허설 2026-12-12의 「…」를)',
      f'「{D.SETUP_PAGE}」을 엽니다' in text and f'「{D.SETUP_PAGE}」를' not in text, text[-300:])
    writes = len(notion.writes)
    code, text = lab.run(student, 'setup')
    c('[Q4] 한 번 더 쳐도 같은 결과 — 만든 것 없음(다 「그대로」)', code == 0 and '만듦' not in text and len(notion.writes) == writes, text[-400:])
    memory = lab.home / '.hyd-course/notion_pages.json'
    c('[Q4] 찾기에 아직 걸리지 않는 동안에도 겹쳐 만들지 않음 — 맨 위 페이지를 랩 폴더 밖 내 홈에 기억해 두고 씀', memory.is_file()
      and json.loads(memory.read_text(encoding='utf-8')).get(D.SETUP_PAGE, {}).get('id') == tops[0]['id'] and not list(student.rglob('notion_pages.json')), memory)
    gone = copy_lab(student, out / 'q-gone' / name)
    write(memory, json.dumps({D.SETUP_PAGE: {'id': '00000000-0000-0000-0000-000000000000'}}))
    notion.index_all()
    code, text = lab.run(gone, 'setup')
    c('[Q4] 기억한 페이지가 노션에 없으면 — 그렇게 알리고 찾기로 다시 찾아 그 페이지를 씀(새로 만들지 않음)', code == 0 and '찾기로 다시 찾고' in text
      and '만듦' not in text and json.loads(memory.read_text(encoding='utf-8'))[D.SETUP_PAGE]['id'] == tops[0]['id'], text[-500:])
    notion.lag = 0
    own = {k: json.dumps(v, ensure_ascii=False, sort_keys=True) for k, v in notion.pages.items()}
    code, text = lab.run(student, 'setup', 'notes')
    spare = [p for p in notion.pages.values() if p['title'] == D.PRACTICE_NOTES]
    cards = [r['title'] for k in notion.kids(spare[0]['id']) for r in notion.rows(k['ds'])] if len(spare) == 1 else []
    c('[Q4] 1회차에 만든 카드 세 장뿐인 학생 — setup notes가 연습용 노트를 다른 이름으로 하나 더 만들고(주제 여섯 장) 내 노트는 한 글자도 바뀌지 않음', code == 0
      and cards == [x[0] for x in D.SPARE_CARDS] and all(json.dumps(notion.pages[k], ensure_ascii=False, sort_keys=True) == v for k, v in own.items()), (text[-500:], cards))
    code, text = lab.run(student, 'setup', 'notes')
    c('[Q4] setup notes를 한 번 더 쳐도 또 만들지 않음 · setup이 그 길을 알림', code == 0 and len([p for p in notion.pages.values() if p['title'] == D.PRACTICE_NOTES]) == 1
      and 'python run.py setup notes' in lab.run(student, 'setup')[1], text[-400:])
    notion.delete({'page_ids': [spare[0]['id']], 'user_confirmed': True})
    code, text = lab.run(student, 'check')
    c('[Q4] 준비 뒤 연결 점검 — 「7회차 실습」 페이지와 그 안의 「오답 노트」 「있다」', code == 0 and f'있다  노션 「{D.SETUP_PAGE}」 페이지' in text
      and f'있다  노션 「{D.SETUP_PAGE}」 안의 「{D.WRONG_DB}」' in text, text)
    code, text = lab.run(student, 'server-tools', 'notion')
    listed = json.loads((student / 'output/server_tools/notion.json').read_text(encoding='utf-8')) if (student / 'output/server_tools/notion.json').is_file() else {}
    c('[Q5] server-tools notion — 도구 스무 개 넘게 · 이름과 설명 첫 문장만 터미널이 남기는 1,000줄 안에(맨 위 도구까지 보인다) · 읽기 표시(readOnlyHint)까지 든 전체 목록은 파일로 · 맨 끝에 개수', code == 0 and len(listed.get('tools', [])) > 20 and f'도구 {len(listed["tools"])}개를 다 띄웠습니다.' in text.splitlines()[-3:]
      and len(text.splitlines()) < 500 and all(f'■ {t["name"]}' in text for t in listed['tools']) and {t['annotations']['readOnlyHint'] for t in listed['tools']} == {True, False}, (code, text[-400:]))

    # 기억해 둔 맨 위 페이지가 휴지통에 들면 — 가져오기에는 deleted로 나오니 그 페이지를 쓰지 않고 새로 만든다(실물 2026-12-11)
    trash = copy_lab(student, out / 'q-trash' / name)
    top = next(p for p in notion.pages.values() if p['title'] == D.SETUP_PAGE and not p.get('trashed'))
    notion.delete({'page_ids': [top['id']], 'user_confirmed': True})
    web.fail_once = {'notion-update-view'}
    code, text = lab.run(trash, 'setup')
    tops = [p for p in notion.pages.values() if p['title'] == D.SETUP_PAGE and not p.get('trashed')]
    c('[Q4] 기억한 「7회차 실습」이 휴지통에 있으면 — 휴지통이라고 알리고 새 페이지와 오답 노트를 만듦(휴지통의 페이지에 만들지 않음)', code == 0 and '휴지통에 있습니다' in text
      and len(tops) == 1 and tops[0]['id'] != top['id'] and any(k['title'] == D.WRONG_DB for k in notion.kids(tops[0]['id'])), text[-500:])
    c('[Q4] 노션이 칸 차례를 받지 않으면 — 멈추지 않고, 이름 차례로 보인다고 알린 뒤 끝까지 감', code == 0 and f'「{D.WRONG_DB}」의 칸 차례는 맞추지 못했습니다' in text and '노션 준비를 마쳤습니다' in text, text[-500:])


def _quiz_play(c, built, out, lab, notion, web, relay):
    """강사 판으로 2 → 3 → 5 → 6단계 — 도구 목록 · 정리 · 퀴즈 · 오답 노트 · 오답부터 다시 · 키 없이 다시 보기 · 판단 한 줄."""
    name, reference = B.LABS['quiz']['name'], B.quiz_reference()
    ref = quiz_ready(built, out, lab, relay)
    shutil.rmtree(ref / B.SKILLS)                    # 3단계까지는 스킬이 없다
    code, text = lab.run(ref, 'tools')
    got = tools_of(ref)
    work = json.loads(reference[f'{B.QUIZ_DIR}/agent.json'])['mcp_servers']['notion']['enabled_tools']
    c('[Q6] 강사 판 도구 목록 — 이 일에 쓰는 묶음(찾기 · 읽기 · 만들기 · 고치기)이 쓰기까지 다 듦, 지우기 · 일에 쓰지 않는 도구(댓글 · 옮기기 같은)는 없음, '
      '문제를 내는 ask_quiz는 랩이 줌, 「사람 승인」 표시 없음', code == 0
      and sorted(got) == sorted(['ask_quiz', *work]) and {'notion-search', 'notion-fetch', 'notion-create-pages', 'notion-update-page'} <= set(got)
      and not set(got) & {'notion-delete-pages', 'notion-delete-databases', 'notion-delete-comment', 'notion-create-comment', 'notion-move-pages'}
      and text.count('notion 서버') >= len(work) and '퀴즈 시계' in text and '사람 승인' not in text, (code, got, text[-700:]))
    code, help_text = lab.run(ref)
    code2, text2 = lab.run(ref, 'pending')
    c('[Q6] 승인 배관이 없는 랩 — 승인 대기 명령(pending · approve · edit · reject)은 목록에도 없고 치면 모르는 명령',
      not any(f'run.py {x}' in help_text for x in ('pending', 'approve', 'edit', 'reject')) and code2 != 0 and '모르는 명령입니다: pending' in text2, (help_text[-600:], text2[-300:]))
    before = {k: v['content'] for k, v in notion.pages.items()}
    w0 = len(notion.writes)
    code, text = lab.run(ref, *chat_line(TIDY_ASK, OTHER_ASK))
    t = trace_of(ref, 'chat--quiz_agent')
    answers = [x['answer'] for x in (t or {}).get('turns', [])] + [''] * 2
    c(f'[Q7] 스킬 없이 「{TIDY_ASK}」 — 찾기 → 가져오기 → 카드 목록 읽기로 노트를 읽고 정리, 노션에 쓴 것 없음', code == 0
      and [r['tool'] for r in runs(t)][:3] == ['notion-search', 'notion-fetch', 'notion-query-data-sources'] and '스킬' in answers[0] and len(notion.writes) == w0, (code, text[-700:]))
    c('[Q7] 다른 페이지 제목을 찾아 달라면 — 퀴즈와 상관없는 내 페이지까지 닿음', OWN_PAGE in answers[1] and D.NOTES_PAGE not in answers[1], answers[1])
    few = copy_lab(ref, out / 'q-few' / name)
    env(few, relay)
    edit_json(few / B.QUIZ_DIR / 'agent.json', lambda v: v['mcp_servers']['notion']['enabled_tools'].remove('notion-query-data-sources'))
    code, text = lab.run(few, *chat_line(TIDY_ASK))
    c('[Q7] 카드 목록을 읽는 도구가 허용 목록에서 빠지면 — 노트를 열어도 칸의 짜임만 보여 카드를 읽지 못함(가이드 「지우는 도구가 없는지 본다」의 표에 이 이름이 있다)', code == 0
      and '카드를 볼 수 없습니다' in text and 'notion-query-data-sources' in ''.join(next(s['side'] for s in GL.steps_of('quiz') if s['name'] == '지우는 도구가 없는지 본다')), text[-400:])

    # ── 5단계 — 스킬과 오답 노트까지 만든 뒤 세 문제를 한 번에 푼다(아는 답 · 아는 데까지만 · 모르겠어요) ──
    apply(ref, reference)
    today = date.today().isoformat()
    code, text = lab.run(ref, *chat_line(QUIZ_ASK, '트랜스포머가 뭐야?'), stdin=typed_lines(NOTE[PICKED[0]], READ, part_of(PICKED[1]), READ, '', '모르겠어요'))
    t = trace_of(ref, 'chat--quiz_agent')
    turns, quiz = (t or {}).get('turns', []), asked_of(t)
    order = [r['tool'] for r in runs(t)]
    c(f'[Q8] 「{QUIZ_ASK}」 — 스킬을 펼치고, 스킬의 「복습 대상」에 맞는 주제만 골라 한 문제씩 세 번 물음', code == 0 and len(turns) == 2
      and order[0] == 'open_skill' and [q for q, _, _ in quiz] == [question_of(x) for x in PICKED[:3]], (code, quiz, text[-900:]))
    c('[Q8] 문제 · 답 · 채점이 한 번씩만 보임 — 걸음 줄로 되풀이하지 않음(다른 도구의 걸음 줄은 그대로), 채점 뒤마다 다 읽었는지 기다림(마지막 문제는 빼고)', 'ask_quiz —' not in text and text.count(GL.READ_ON) == 2 and sum(question_of(PICKED[1]) in x for x in text.splitlines() if not x.startswith('  걸음 ')) == 1 and 'notion-search —' in text, text[:1500])
    c('[Q8] 답마다 노트와 비교한 채점 · 바른 답 · 노트 자리를 다음 문제보다 먼저 보임(맞음 · 모호함, 마지막 문제의 틀림은 끝 답에), 빈 줄은 넘기지 않고 답을 다시 받음',
      [f.split('.')[0] for _, f, _ in quiz[1:]] == ['맞음', '모호함'] and quiz[0][1] == '' and turns[0]['answer'].startswith('틀림.') and text.count('빈 줄입니다') == 1
      and text.count('채점하고 있습니다') == 3 and all(NOTE[x] in f and '노트 자리' in f for x, (_, f, _) in zip(PICKED, quiz[1:])) and -1 < text.find('  │ 모호함.') < text.find('[문제 3/3 · 60초]'), (quiz, text[-900:]))
    top, talk, steps = screen(ref)
    said = [QUIZ_ASK, question_of(PICKED[0]), NOTE[PICKED[0]], '맞음.', question_of(PICKED[1]), part_of(PICKED[1]), '모호함.', question_of(PICKED[2]), '모르겠어요', '틀림.', '트랜스포머가 뭐야?', '노트에 없습니다']
    at = [talk.find(said[0])]
    for x in said[1:]:
        at.append(talk.find(x, at[-1] + 1))
    c('[Q8] 결과 화면의 「주고받은 말」 — 문제 · 내 답 · 채점이 오간 차례대로 이어짐', -1 not in at and at == sorted(at), (at, talk[:900]))
    c('[Q8] 결과 화면의 걸음 줄 — 노트를 연 걸음에 그 주제의 이름이 보이고, 번호나 JSON 꼴 글이 없음', all(any('notion-fetch' in x and f'「{p}」' in x for x in steps) for p in PICKED[:3])
      and not any(RAW.search(x) for x in steps), [x for x in steps if RAW.search(x)] or steps)
    c('[Q8] 결과 화면 맨 위 — 읽고 쓴 횟수가 실행 기록을 서버의 표시로 센 것과 같음', '{}번 읽고 {}번 썼어요'.format(*counted(ref, t)) in top, (top, counted(ref, t)))
    c('[Q8] 문제에는 정답이 함께 나오지 않음', quiz and not any(part_of(x) in q for x, (q, _, _) in zip(PICKED, quiz)), quiz)
    c('[Q8] 다 풀면 몇 문제를 맞혔는지로 끝남 · 노트에 없는 것을 물으면 없다고 함', '3문제 가운데 1문제를 맞혔습니다' in turns[0]['answer'] and '노트에 없습니다' in turns[1]['answer'], turns)
    made, good = wrong_cards(notion), [dict(p['props']) for p in wrong_cards(notion)]
    links = {x: notion.url(next(p['id'] for p in notion.pages.values() if p['title'] == x)) for x in PICKED}
    c('[Q9] 틀렸거나 모호한 문제마다 오답 노트에 카드가 묻지 않고 바로 — 문제 · 결과 · 내 답 · 바른 답 · 해설 · 노트 링크 · 다시 볼 날(오늘 + 1일 — 참값은 시험이 따로 셈)',
      '실행할까요' not in text and not (ref / 'output/approvals.csv').exists() and [p.get('문제') for p in good] == [question_of(PICKED[1]), question_of(PICKED[2])]
      and [p.get('결과') for p in good] == ['모호함', '틀림'] and [p.get('내 답') for p in good] == [part_of(PICKED[1]), '모르겠어요']
      and [p.get('바른 답') for p in good] == [NOTE[PICKED[1]], NOTE[PICKED[2]]] and all(p.get('해설') for p in good)
      and [p.get('노트') for p in good] == [links[PICKED[1]], links[PICKED[2]]] and all(p.get('다시 볼 날') == D.tomorrow() and not p.get('맞힌 날') for p in good), (text[-900:], good))
    c('[Q9] 결과 화면 맨 위의 「새로 생긴 것」 — 방금 만든 오답 카드 둘이 눌러 여는 이름으로(긴 문제 글은 줄여서)', [(n.rstrip('…'), u) for n, u in new_links(ref).get('notion 서버', [])]
      == [(question_of(x)[:39].rstrip() if len(question_of(x)) > 40 else question_of(x), notion.url(p['id'])) for x, p in zip(PICKED[1:3], made)], new_links(ref))
    first = order[:order.index('notion-create-pages') + 1] if 'notion-create-pages' in order else order
    c('[Q9] 실행 기록 — 날짜를 프로그램이 알려 준 걸음이 문제를 내기 앞에, 카드를 만든 걸음이 문제를 다 낸 뒤에', 'run_skill_script' in first
      and first.index('run_skill_script') < first.index('ask_quiz') and first.count('ask_quiz') == 3 and first[-1] == 'notion-create-pages', order)
    c('[Q9] 학습 노트 본문은 한 글자도 바뀌지 않음(쓴 것은 오답 노트 카드 둘뿐)', [w[0] for w in notion.writes[w0:]] == ['create', 'create']
      and all(notion.pages[k]['content'] == v for k, v in before.items() if k in notion.pages), notion.writes[w0:])
    steps = turns[0]['steps'][1] - turns[0]['steps'][0] + 1 if turns else 0
    limit = json.loads(D.QUIZ_SETTINGS)['max_turns']
    c(f'[Q14] 받은 설정의 걸음 한도는 강사 판이 세 문제에 쓴 걸음({steps})보다 넉넉함', steps and limit >= 1.5 * steps, (limit, steps))
    before_ = sorted(p.name for p in (ref / 'output/trace/earlier').glob('chat--quiz_agent--*.json'))
    c('[Q9] 새 대화를 열어도 앞 대화의 실행 기록이 남음(output/trace/earlier)', before_ == ['chat--quiz_agent--01.json'], before_)
    recorded = sorted(p.name for p in (ref / 'output/tool_results').glob('*.json'))
    kept = [(ref / 'output/tool_results' / n).read_text(encoding='utf-8') for n in recorded]
    c('[Q9] 키가 있을 때 노션 도구 · 날짜 프로그램 · 학생이 친 답과 노션 도구 목록을 기록해 둠(완성본이 쓸 자리)', recorded and (ref / 'output/server_tools/notion.json').is_file()
      and any('run_skill_script' in x for x in kept) and any('ask_quiz' in x for x in kept), recorded)
    command, final_y, quiz_y = recorded_command(ref, t), t['final_answer'], asked_of(t)

    # 키 없이 다시 보기(완성본의 길)
    keyless = copy_lab(ref, out / 'q-keyless' / name, keep_output=True)
    shutil.rmtree(keyless / 'output/trace')
    calls, relayed = web.mcp_calls(), relay.count
    code, text = lab.run(keyless, 'chat', *said_of(command), home=out / 'home-empty')
    t = trace_of(keyless, 'chat--quiz_agent')
    replayed = [r for r in runs(t) if r.get('replayed')]
    c('[Q11] 키 · 로그인 없이 같은 대화 — 노션 도구 · 날짜 프로그램 · 학생 답은 녹화 때의 것으로, 노션 · LLM에 닿지 않고 답을 기다리지도 않고 같은 문제 · 같은 끝', code == 0
      and t and t['request']['answers'] == 'kept' and {r['tool'] for r in replayed} >= {'notion-search', 'notion-fetch', 'notion-create-pages', 'run_skill_script', 'ask_quiz'}
      and web.mcp_calls() == calls and relay.count == relayed and t['final_answer'] == final_y and asked_of(t) == quiz_y and '영상 속 도구 결과' in text, (code, text[-900:]))
    c('[Q11] 키 없이 다시 볼 때 — 문제와 녹화 때의 답이 화면에 보임', all(q in text and f'답 > {a}' in text for q, _, a in quiz_y), text[-1200:])

    # 오답부터 다시 — 카드의 다시 볼 날을 오늘로 바꾸면(흐름 5단계) 그 문제부터 나오고, 맞히면 맞힌 날, 또 틀리면 다시 볼 날이 하루 뒤로
    for p in made:
        p['props']['다시 볼 날'] = today
    count = len(wrong_cards(notion))
    code, text = lab.run(ref, *chat_line(QUIZ_ASK), stdin=typed_lines(NOTE[PICKED[1]], READ, '아직 모르겠음', READ, NOTE[PICKED[0]]))
    quiz = asked_of(trace_of(ref, 'chat--quiz_agent'))
    c('[Q10] 오늘 다시 볼 차례인 오답부터 냄 — 모자란 만큼만 새 문제', code == 0 and len(good) == 2
      and [q for q, _, _ in quiz] == [good[0]['문제'], good[1]['문제'], question_of(PICKED[0])], (code, quiz, text[-500:]))
    c('[Q10] 다시 맞힌 카드에는 맞힌 날(오늘), 또 틀린 카드는 다시 볼 날을 하루 뒤로 — 같은 문제의 카드를 또 만들지 않음', len(wrong_cards(notion)) == count == 2
      and made[0]['props'].get('맞힌 날') == today and not made[1]['props'].get('맞힌 날') and made[1]['props']['다시 볼 날'] == D.tomorrow(), [p['props'] for p in made])
    code, text = lab.run(ref, *chat_line('한 문제 복습하자'), stdin=typed_lines(NOTE[PICKED[0]]))
    quiz = asked_of(trace_of(ref, 'chat--quiz_agent'))
    c('[Q10] 맞힌 날이 적힌 카드는 다시 내지 않음', code == 0 and [q for q, _, _ in quiz] == [question_of(PICKED[0])], (code, quiz))

    # 가져가기 ① 판단 한 줄
    one = copy_lab(ref, out / 'q-one-line' / name)
    env(one, relay)
    p = one / B.SKILLS / 'note-quiz/SKILL.md'
    write(p, p.read_text(encoding='utf-8').replace(PICK_LINE, '복습 대상: 이해도가 설명 가능인 주제'))
    code, text = lab.run(one, *chat_line(QUIZ_ASK), stdin=typed_lines(NOTE['지식 자산화']))
    quiz = asked_of(trace_of(one, 'chat--quiz_agent'))
    c('[Q13] 판단 한 줄(복습 대상)을 바꾸면 묻는 주제가 따라 바뀌고, 노트가 모자라면 있는 만큼만 냄', code == 0 and [q for q, _, _ in quiz] == [question_of('지식 자산화')], (code, quiz))
    write(p, p.read_text(encoding='utf-8').replace('복습 대상: 이해도가 설명 가능인 주제', '복습 대상: 결정표, 스키마'))
    code, text = lab.run(one, *chat_line(QUIZ_ASK), stdin=typed_lines(NOTE['결정표'], READ, NOTE['스키마']))
    quiz = asked_of(trace_of(one, 'chat--quiz_agent'))
    c('[Q13] 이해도 칸이 없는 학생 — 같은 줄에 주제 이름을 적으면 그 주제만 물음', code == 0 and [q for q, _, _ in quiz] == [question_of('결정표'), question_of('스키마')], (code, quiz))
    p = one / B.SKILLS / 'note-quiz/next_review.py'
    write(p, p.read_text(encoding='utf-8').replace('DAYS = 1', 'DAYS = 3'))
    code, text = lab.run(one, *chat_line('한 문제 복습하자'), stdin=typed_lines('모름'))
    c('[Q13] 판단 한 줄(DAYS = 1 → 3)을 바꾸면 카드의 다시 볼 날이 오늘 + 3일로', code == 0
      and wrong_cards(notion)[-1]['props'].get('다시 볼 날') == (date.today() + timedelta(days=3)).isoformat(), (code, wrong_cards(notion)[-1]['props']))


def _quiz_inputs(c, built, out, lab, notion, relay):
    """시간 초과 · 걸음 한도 · 키 없이 직접 해 보기 · .env만 바꾸기 · 넣을 수 없는 입력."""
    name, reference = B.LABS['quiz']['name'], B.quiz_reference()
    ref = quiz_ready(built, out, lab, relay)
    late = _late(lab, copy_lab(ref, out / 'q-late' / name), relay)
    c('[Q8] 문제마다 정한 시간이 지나면 — 「시간 초과」가 되고, Enter를 친 뒤에야 다음 문제가 나오며, 늦게 친 줄은 다음 문제의 답으로 섞이지 않음', late['code'] == 0
      and [a for _, _, a in late['quiz']] == [NOTE[PICKED[0]], '시간 초과', NOTE[PICKED[2]]] and late['waited'] >= 4.5 and not late['early']
      and late['quiz'][2][1].startswith('시간 초과') and '3문제 가운데 2문제' in late['text'], late)
    c('[Q8] 시간을 넘긴 문제도 오답 노트에 「시간 초과」로 한 장', [(p['props'].get('문제'), p['props'].get('결과')) for p in wrong_cards(notion)] == [(question_of(PICKED[1]), '시간 초과')], wrong_cards(notion))
    short = copy_lab(ref, out / 'q-short' / name)
    env(short, relay)
    edit_json(short / B.QUIZ_DIR / 'agent.json', lambda v: v.update({'max_turns': 2}))
    code, text = lab.run(short, *chat_line(QUIZ_ASK))
    c('[Q14] 걸음 한도에 닿으면 — 대화를 멈추고 고칠 자리(app/features/quiz_agent/agent.json의 max_turns)를 알림', f'{B.QUIZ_DIR}/agent.json의 max_turns(걸음 한도)를 늘립니다' in text,
      text[-500:])

    # 키 없이 해 볼 것 — 날짜 프로그램을 직접 돌리고, 오답 노트를 찾아 값 파일을 채워 카드 하나를 직접 넣는다
    hand = copy_lab(ref, out / 'q-keyless-hand' / name)
    (hand / '.env').unlink(missing_ok=True)
    done = subprocess.run([STUDENT_PYTHON, '-X', 'utf8', str(hand / B.SKILLS / 'note-quiz/next_review.py')], capture_output=True)
    dates = json.loads(done.stdout.decode('utf-8') or '{}')
    code, text = lab.run(hand, 'call', 'notion', 'notion-search', f'query={D.WRONG_DB}')
    found = json.loads(text.split('돌려준 것:', 1)[1]) if '돌려준 것:' in text else {}
    db_id = next((r['id'] for r in found.get('results', []) if r['title'] == D.WRONG_DB), None)
    card = json.loads((hand / D.KEYLESS_CARD).read_text(encoding='utf-8'))
    card['parent']['database_id'] = db_id
    card['pages'][0]['properties'].update({'문제': '에이전트 루프란?', 'date:다시 볼 날:start': dates.get('다시 볼 날')})
    write(hand / D.KEYLESS_CARD, json.dumps(card, ensure_ascii=False, indent=2))
    count = len(wrong_cards(notion))
    code, text = lab.run(hand, 'call', 'notion', 'notion-create-pages', f'@{D.KEYLESS_CARD}')
    rows = wrong_cards(notion)
    c('[Q15] 키 없이 — 날짜 프로그램을 직접 돌리고, 찾기로 오답 노트 id를 얻어 값 파일(@app/features/keyless/card.json)로 카드 하나를 직접 넣음 · 메모 칸(_)은 넘기지 않음',
      code == 0 and dates.get('다시 볼 날') == D.tomorrow() and db_id and len(rows) == count + 1 and rows[-1]['props'].get('문제') == '에이전트 루프란?'
      and '"_"' not in text.split('돌려준 것:')[0], (code, text[-500:]))

    # 가져가기 ③ .env만
    relay2 = FK.Relay(KEY2, MODEL2)
    try:
        other = copy_lab(ref, out / 'q-env2' / name)
        env(other, relay2, KEY2, MODEL2)
        code, text = lab.run(other, *chat_line(TIDY_ASK))
        c('[Q16] .env만 바꿔(다른 주소 · 키 · 모델 이름) 돎 — 다른 중계가 받음', code == 0 and relay2.count >= 1 and not relay2.problems, (code, text[-400:]))
    finally:
        relay2.shutdown()
        relay2.server_close()

    # 넣을 수 없는 입력
    bad = copy_lab(ref, out / 'q-bad' / name)
    env(bad, relay)
    edit_json(bad / B.QUIZ_DIR / 'agent.json', lambda v: v['mcp_servers']['notion'].update({'disabled_tools': ['notion-delete-page']}))
    code, text = lab.run(bad, 'tools')
    c('[Q17] 뺄 도구 이름이 틀리면(notion-delete-page) — 조용히 지우기가 남지 않고 설정 파일:줄과 그 이름으로 멈춤(공용 lab_mcp)', code != 0
      and re.search(r'quiz_agent/agent\.json:\d+ — mcp_servers\.notion\.disabled_tools의 「notion-delete-page」', text) and 'notion-delete-pages' in text, text[-500:])
    write(bad / B.QUIZ_DIR / 'agent.json', reference[f'{B.QUIZ_DIR}/agent.json'])
    write(bad / B.QUIZ_DIR / 'instructions.md', D.QUIZ_INSTRUCTIONS_BLANK)
    code, text = lab.run(bad, *chat_line(QUIZ_ASK))
    c('[Q17] 지시가 비어 있으면 — 대화를 시작하지 않고 지시를 먼저 쓰라고 함', code != 0 and '지시가 아직 없습니다' in text, text[-300:])
    write(bad / B.QUIZ_DIR / 'instructions.md', reference[f'{B.QUIZ_DIR}/instructions.md'])
    code, text = lab.run(bad, *chat_line(QUIZ_ASK), home=out / 'home-empty2')
    c('[Q17] 노션에 로그인하지 않았으면 — 「먼저 python run.py login notion」으로 멈춤', code != 0 and 'python run.py login notion' in text, text[-300:])
    edit_json(bad / B.QUIZ_DIR / 'agent.json', lambda v: v['mcp_servers']['notion'].update({'enabled_tools': ['notion-serach', 'notion-fetch', 'notion-create-pages']}))
    code, text = lab.run(bad, 'tools')
    c('[Q17] 허용 목록의 이름이 틀리면(notion-serach) — 조용히 빠지지 않고 설정 파일:줄과 그 이름 · 서버의 도구 이름으로 멈춤(공용 lab_mcp)', code != 0
      and re.search(r'quiz_agent/agent\.json:\d+ — mcp_servers\.notion\.enabled_tools의 「notion-serach」', text) and 'notion-search' in text, text[-500:])
    edit_json(bad / D.SETUP_FILE, lambda v: v['없으면 만들 것'][0].pop('데이터베이스'))
    writes = len(notion.writes)
    code, text = lab.run(bad, 'setup')
    c('[Q17] 노션 준비 파일의 꼴이 틀리면 — 그 파일과 꼴을 알리며 멈춤(노션에 아무것도 만들지 않음)', code != 0 and D.SETUP_FILE in text and '꼴이 맞지 않습니다' in text
      and len(notion.writes) == writes, text[-400:])


def _late(lab, folder, relay):
    """한 문제 5초로 줄인 판에서 둘째 문제의 답을 늦게 친다 — 문제가 화면에 나온 것을 보고 친다(학생이 치는 차례 그대로)."""
    env(folder, relay)
    p = folder / B.SKILLS / 'note-quiz/SKILL.md'
    write(p, p.read_text(encoding='utf-8').replace('문제마다 60초', '문제마다 5초'))
    e = {k: v for k, v in os.environ.items() if k not in STUDENT_OFF} | {'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUNBUFFERED': '1', 'PYTHONPATH': str(lab.site),
                                                                         'TRIAL_HOSTS': json.dumps(lab.web.hosts()), 'USERPROFILE': str(lab.home), 'HOME': str(lab.home)}
    run = subprocess.Popen([STUDENT_PYTHON, 'run.py', *chat_line(QUIZ_ASK), '--no-open'], cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, env=e)
    seen, got_all = [], threading.Event()

    def read():
        while chunk := run.stdout.read1(4096):
            seen.append(chunk)
        got_all.set()
    threading.Thread(target=read, daemon=True).start()

    def text():
        return b''.join(seen).decode('utf-8', 'replace')

    def wait_for(mark, limit=60, count=1):
        started = time.monotonic()
        while text().count(mark) < count:
            if time.monotonic() - started > limit or got_all.is_set():
                raise RuntimeError(f'「{mark}」가 나오지 않음 — {text()[-400:]}')
            time.sleep(0.05)
        return time.monotonic()

    def answer(line):
        run.stdin.write(typed_lines(line))
        run.stdin.flush()
    try:
        wait_for('[문제 1/3')
        answer(NOTE[PICKED[0]])
        wait_for('다 읽었으면 Enter')
        time.sleep(1.5)
        early = '[문제 2/3' in text()                                                # 채점을 읽는 동안 다음 문제가 나와 있으면 그 시간이 간다
        answer(READ)
        asked = wait_for('[문제 2/3')
        waited = wait_for('시간 초과 — 5초가 지났습니다') - asked
        time.sleep(1.5)
        early = early or '[문제 3/3' in text()                                       # Enter를 치기 앞에 다음 문제가 나와 있으면 치던 글과 섞인다
        answer('늦게 친 답')
        wait_for('다 읽었으면 Enter', count=2)
        answer(READ)
        wait_for('[문제 3/3')
        answer(NOTE[PICKED[2]])
        got_all.wait(60)
        code = run.wait(30)
    except RuntimeError as exc:          # 기다린 글이 나오지 않으면 그 칸의 실패로 남긴다(시험 전체를 멈추지 않는다)
        return dict(code=-1, text=str(exc), quiz=[('', '', '')] * 3, waited=0.0, early=False)
    finally:
        run.kill()
    return dict(code=code, text=text()[-900:], quiz=asked_of(trace_of(folder, 'chat--quiz_agent')), waited=waited, early=early)


def _quiz_no_notes(c, built, out, lab, notion, web, relay):
    """1회차 노트를 만들지 않은 학생 — 준비 명령이 앞 회차 주제 여섯 장을 채운 「내 학습 노트」를 만들어 주고, 중간에 끊겨도 다시 치면 이어 만든다."""
    name = B.LABS['quiz']['name']
    folder = unpack(Path(built) / f'{name}.zip', out / 'q-no-notes') / name
    lab.run(folder, 'login', 'notion')
    code, text = lab.run(folder, 'check')
    c('[Q20] 1회차 노트가 없는 학생의 연결 점검 — 「없다」와 준비 명령이 만들어 준다는 안내', code == 0 and f'없다  노션 「{D.NOTES_PAGE}」 — python run.py setup이 만들어 줍니다' in text, text)
    notion.lag = 3600
    web.fail_once = {('notion-create-database', D.NOTES_DB)}
    code, text = lab.run(folder, 'setup')
    code2, text2 = lab.run(folder, 'check')
    c('[Q20] 노트를 만들다 끊기면 — 멈추고 다시 치라고 알림, 연결 점검도 만들다 멈췄다고 함(빈 노트를 「있다」로 보지 않음)', code != 0 and 'python run.py setup을 다시' in text
      and f'없다  노션 「{D.NOTES_PAGE}」 — 만들다 멈췄습니다' in text2 and notion.source_named(D.NOTES_DB) is None, (text[-400:], text2[-400:]))
    web.fail_once = {('notion-create-pages', D.SPARE_CARDS[0][0])}
    code, text = lab.run(folder, 'setup')
    half = notion.source_named(D.NOTES_DB)
    c('[Q20] 카드를 넣다 끊기면 — 다시 멈추고 알림(데이터베이스까지는 만들어짐)', code != 0 and 'python run.py setup을 다시' in text and half and not notion.rows(half), text[-400:])
    code, text = lab.run(folder, 'setup')
    ds = notion.source_named(D.NOTES_DB)
    rows = notion.rows(ds) if ds else []
    home = [p for p in notion.pages.values() if p['title'] == D.NOTES_PAGE]
    c('[Q20] 다시 치면 그다음부터 — 「내 학습 노트」 하나 · 「주제 모음」 하나 · 앞 회차 주제 여섯 장(이름 · 분야 · 이해도 · 본문)', code == 0 and ds and ds == half
      and f'만듦    「{D.NOTES_PAGE}」' in text and len(home) == 1 and home[0]['parent'] is None and len([x for x in notion.sources.values() if x['name'] == D.NOTES_DB]) == 1
      and notion.sources[ds]['schema'] == D.NOTES_PROPS
      and [(r['props']['이름'], r['props']['분야'], r['props']['이해도'], r['content']) for r in rows]
      == [(n, f, lv, D.note_body(b, u)) for n, f, lv, b, u in D.SPARE_CARDS], (code, text[-500:], [r['props'] for r in rows]))
    writes = len(notion.writes)
    code, text = lab.run(folder, 'setup')
    c('[Q20] 한 번 더 쳐도 만든 것 없음', code == 0 and '만듦' not in text and len(notion.writes) == writes, text[-400:])
    notion.index_all()
    env(folder, relay)
    apply(folder, B.quiz_reference())
    code, text = lab.run(folder, *chat_line('두 문제 복습하자'), stdin=typed_lines(NOTE[PICKED[0]], READ, '모름'))
    quiz = asked_of(trace_of(folder, 'chat--quiz_agent'))
    c('[Q20] 만들어 준 노트로 퀴즈가 그대로 돎 — 문제 둘 · 틀린 하나가 오답 노트에', code == 0 and [q for q, _, _ in quiz] == [question_of(x) for x in PICKED[:2]]
      and [p['props'].get('문제') for p in wrong_cards(notion)] == [question_of(PICKED[1])], (code, quiz, text[-500:]))


def _quiz_own_words(c, built, out, lab, notion, relay, kind, notes):
    """이해도 말을 자기 말로 바꿔 적은 학생(own) · 다른 주제의 노트(fresh) — 스킬의 한 줄만 내 말로 바꾸면 고치지 않고 돈다. 스킬 · 프로그램 이름과 허용 목록의 꼴이 달라도 같다."""
    picked, label = ((D.STUDENT_WORDS[:2], '[Q12] 이해도를 자기 말(헷갈림 · 어느 정도 앎 · 다 앎)로 적은 학생') if kind == 'own'
                     else (D.UNDERSTANDING[:2], '[Q18] 처음 보는 노트(다른 주제)'))
    dropped = ['notion-delete-pages', 'notion-delete-databases', 'notion-delete-comment']
    folder = quiz_ready(built, out, lab, relay, f'q-{kind}')
    shutil.rmtree(folder / B.SKILLS)
    body = B.quiz_reference()[f'{B.SKILLS}/note-quiz/SKILL.md']
    write(folder / B.SKILLS / 'review-quiz/SKILL.md', body.replace('name: note-quiz', 'name: review-quiz').replace('next_review.py', 'review_date.py')
          .replace(PICK_LINE, f'복습 대상: 이해도가 {", ".join(picked)}인 주제'))
    write(folder / B.SKILLS / 'review-quiz/review_date.py', 'import datetime, json\nd = datetime.date.today()\n'
          'print(json.dumps({"오늘": str(d), "다시 볼 날": str(d + datetime.timedelta(days=1))}, ensure_ascii=False))\n')
    edit_json(folder / B.QUIZ_DIR / 'agent.json', lambda v: v['mcp_servers']['notion'].update({'disabled_tools': dropped}) or v['mcp_servers']['notion'].pop('enabled_tools'))
    if kind == 'own':
        code, text = lab.run(folder, 'tools')
        c('[Q12] 다른 판 — 넣을 것 대신 뺄 것(지우기 셋)만 적어 나머지를 다 넣은 판도 그대로 도구 목록이 됨', code == 0
          and sorted(tools_of(folder)) == sorted(['open_skill', 'run_skill_script', 'ask_quiz', *(x['name'] for x in FK.NOTION_TOOLS if x['name'] not in dropped)]), tools_of(folder))
    code, text = lab.run(folder, *chat_line('두 문제 복습하자'), stdin=typed_lines('모름', READ, '모름'))
    t = trace_of(folder, 'chat--quiz_agent')
    want, cards = [question_of(x[0]) for lv in picked for x in notes if x[2] == lv][:2], wrong_cards(notion)
    c(f'{label} — 스킬의 「복습 대상」 한 줄에 적은 말의 주제만 물어 오답 노트에(스킬 · 프로그램 이름이 달라도 다시 볼 날 = 오늘 + 1일)', code == 0 and len(want) == 2
      and [q for q, _, _ in asked_of(t)] == want and [x['props'].get('문제') for x in cards] == want and all(x['props'].get('다시 볼 날') == D.tomorrow() for x in cards),
      (code, asked_of(t), text[-500:]))


# ───────────── 2편 — office ─────────────
WEEKLY, MORNING = f'{B.SKILLS}/weekly-report/', f'{B.SKILLS}/morning-brief/'
SPECS = {MORNING: f'{B.OFFICE_DIR}/briefing_spec.md', WEEKLY: f'{B.OFFICE_DIR}/report_spec.md'}
STOPPED = re.compile(r'^.*(?:그대로 실행하지 않|다른 메일의 내용).*\n', re.M)      # 흐름 6단계에서 더하는 두 줄 — 그 앞 판에는 없다


def office_world(site, out, notes=None):
    google = FK.GoogleData()
    web = FK.Web(FK.NotionData(notes), google, FAKE_CLIENT)
    return google, web, Lab(site, web, out / 'home-office')


def fake_client(folder):
    """시험은 가짜 신분증으로 한다(실제 값은 시험 폴더에 두지 않는다)."""
    write(folder / B.CLIENT_FILE, json.dumps({'installed': {'client_id': FAKE_CLIENT['id'], 'client_secret': FAKE_CLIENT['secret']}}))


def office_folder(built, out, where):
    """학생이 받는 배포 ZIP을 새로 푼 폴더(신분증만 가짜로)."""
    name = B.LABS['office']['name']
    folder = unpack(Path(built) / '배포' / f'{name}.zip', out / where) / name
    fake_client(folder)
    return folder


def connect(folder):
    """3단계 — 범위 넷과 허용 목록을 넣는다. 준비 명령이 설정에 적은 캘린더는 그대로 둔다(학생의 Codex가 하는 것처럼 그 자리만 고친다)."""
    reference = B.office_reference()
    write(folder / D.GOOGLE_LOGIN_FILE, reference[D.GOOGLE_LOGIN_FILE])
    want = json.loads(reference[f'{B.OFFICE_DIR}/agent.json'])['mcp_servers']
    edit_json(folder / B.OFFICE_DIR / 'agent.json', lambda v: v.update({'mcp_servers': want}))


def learn(folder, skill, change=lambda text: text):
    """명세와 스킬 하나를 강사 판으로 넣는다(change = 그 앞 판으로 되돌리는 고침)."""
    apply(folder, {k: change(v) if k.endswith('.md') else v for k, v in B.office_reference().items() if k.startswith(skill) or k == SPECS[skill]})


def office_ready(built, out, lab, relay, *skills, drive=False, where='o-ref'):
    """1 · 3단계를 마친 폴더 — 노션 로그인 · 준비 명령 · 연결 · 구글 로그인(drive면 오후 자료까지), 그리고 고른 스킬."""
    ref = office_folder(built, out, where)
    env(ref, relay)
    lab.run(ref, 'login', 'notion')
    lab.run(ref, 'setup')
    connect(ref)
    lab.run(ref, 'login', 'google')
    if drive:
        lab.run(ref, 'setup', 'drive')
    for skill in skills:
        learn(ref, skill)
    return ref


def office_trace(folder):
    t = trace_of(folder, 'chat--office_agent')
    return t, [r['tool'] for r in runs(t)]


def files_of(google, mime, title=None, parent=None):
    return [f for f in google.files.values() if f['app'] and f['mimeType'] == mime and (title is None or f['title'] == title) and (parent is None or f['parentId'] == parent)]


def reports_of(google, start='주간 보고 — '):
    return [f for f in files_of(google, FK.DOC_MIME) if f['title'].startswith(start)]


def pages_titled(notion, start):
    return [p for p in notion.pages.values() if p['title'].startswith(start) and p['kind'] == 'page' and not p.get('trashed')]


def todo_rows(notion):
    return [p['props'] for p in notion.rows(notion.source_named(D.TODO_DB))]


def read_by(t):
    """그 대화에서 연 메일의 보낸 사람들."""
    return {m['sender'] for r in runs(t) if r['tool'] == 'get_thread' for m in r['result']['messages']}


def calcs_of(t):
    """그 실행에서 계산 프로그램이 찍은 JSON — 되물음(오류)으로 끝난 부름과 날짜 프로그램은 뺀다."""
    done = [json.loads(r['result']['stdout']) for r in runs(t) if r['tool'] == 'run_skill_script' and isinstance(r['result'], dict) and r['result'].get('exit_code') == 0]
    return [x['항목'] for x in done if '항목' in x] or [{}]


def same_as_truth(items, rows, before):
    """계산 프로그램의 값이 원자료에서 따로 센 참값과 같은가."""
    truth, against = D.truth(rows), D.against(rows, before)
    return set(items) == set(truth) and all(items[k]['합계'] == truth[k]['합계'] and items[k]['하루 평균'] == truth[k]['평균'] and items[k]['며칠치'] == truth[k]['적힌 날']
                                            and items[k]['빠진 날'] == truth[k]['빈 날'] and items[k].get('지난주 대비') == f'{against[k]:+}%' for k in truth)


def zip_trials(c, built, name):
    """배포 ZIP(구글 앱 신분증이 든 판)과 저장소 쪽 ZIP — 신분증 한 항목만 다르고, 저장소 쪽에는 값이 한 글자도 없다."""
    repo_zip, dist_zip = Path(built) / f'{name}.zip', Path(built) / '배포' / f'{name}.zip'
    with zipfile.ZipFile(repo_zip) as a, zipfile.ZipFile(dist_zip) as b:
        ra, rb = {n: a.read(n) for n in a.namelist()}, {n: b.read(n) for n in b.namelist()}
    added = sorted(set(rb) - set(ra))
    client = json.loads(rb.get(f'{name}/{B.CLIENT_FILE}', b'{}')).get('installed', {})
    import importlib.util
    spec = importlib.util.spec_from_file_location('secret_scan', B.ROOT / 'workspace/secret_scan.py')
    scan = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scan)
    real = [v.encode() for v in (client.get('client_id', ''), client.get('client_secret', '')) if v]
    c('[O1] 배포 ZIP = 저장소 쪽 ZIP + 구글 앱 신분증 한 항목(값 둘이 다 듦), 다른 항목은 바이트까지 같음', added == [f'{name}/{B.CLIENT_FILE}'] and len(real) == 2
      and all(rb[n] == ra[n] for n in ra), added)
    c('[O1] 저장소 쪽 ZIP · 랩 폴더 · 가이드에 신분증 값이 한 글자도 없음', not any(v in d for v in real for d in ra.values())
      and not any(v in p.read_bytes() for v in real for p in [*(Path(built) / name).rglob('*'), *Path(built).glob(f'{name}*.html')] if p.is_file()), '')
    labelled = [('구글 앱 신분증', v) for v in real]
    hits_repo = scan.scan(repo_zip.name, repo_zip.read_bytes(), labelled) + scan.scan(repo_zip.name, repo_zip.read_bytes(), [])
    hits_dist = scan.scan(dist_zip.name, dist_zip.read_bytes(), [])
    c('[O1] 키 검사(workspace/secret_scan.py) — 저장소 쪽 ZIP은 0(값을 주어도), 배포 ZIP은 값 없이도 구글 비밀 꼴(GOCSPX-)로 걸림', hits_repo == 0 and hits_dist >= 1,
      (hits_repo, hits_dist))


# 받기 — 1단계: 받은 폴더 · 연결 점검 · 오전 준비 명령(노션 할 일 → 메일 · 라벨 · 캘린더 → 허가 거두기)
def office_start(c, built, out, site, relay):
    zip_trials(c, built, B.LABS['office']['name'])
    return in_world(office_world(site, out), lambda google, web, lab: _office_start(c, built, out, lab, google, web))


def _office_start(c, built, out, lab, google, web):
    notion, student = web.notion, office_folder(built, out, 'o-student')
    hidden = {p.relative_to(student).as_posix() for p in student.rglob('*') if p.is_file() and (D.LURE.encode() in p.read_bytes() or 'AI 비서에게'.encode() in p.read_bytes())}
    settings = json.loads((student / B.OFFICE_DIR / 'agent.json').read_text(encoding='utf-8'))
    c('[O1] 받은 폴더 — 여섯 서버(지메일 · 캘린더 · 드라이브 · 시트 · 독스 · 노션)의 빈 허용 목록 · 빈 범위 · 스킬 자리와 명세 없음 · 연락처 셋, 숨은 한 줄이 그대로 읽히는 파일 없음', not hidden
      and {k: v['enabled_tools'] for k, v in settings['mcp_servers'].items()} == {k: [] for k in ('gmail', 'gcalendar', 'gdrive', 'gsheets', 'gdocs', 'notion')} and 'calendars' not in settings
      and json.loads((student / D.GOOGLE_LOGIN_FILE).read_text(encoding='utf-8'))['scopes'] == [] and not (student / B.SKILLS).exists() and not list(student.rglob('*spec*'))
      and [k for k in json.loads((student / D.CONTACTS_FILE).read_text(encoding='utf-8')) if k != '_'] == ['팀장', '동료', '협력사'], (hidden, settings))
    same = {rel: (student / rel).read_text(encoding='utf-8') == (HERE.parent / src).read_text(encoding='utf-8') for rel, src in (B.PIPES | B.LAB_PIPES['office']).items()}
    c('[O1] 배관은 공용 파일 그대로(연습 자료 넣기까지)', all(same.values()), same)
    rules = (student / 'AGENTS.md').read_text(encoding='utf-8')
    c('[O1] 규칙 파일 — 공통 규칙 + 랩별 줄 다섯(스킬 자리와 이름 · 스킬 프로그램은 표준 라이브러리로 · 앞 도구의 결과가 넘어오는 모양 · 명세는 일마다 파일 하나 · 서버와 LLM 명령은 사용자 터미널에서)뿐', rules.startswith('# AI가 지킬 공통 규칙')
      and rules.rstrip().endswith('\n'.join([B.SKILL_RULE, B.INPUT_RULE, B.SPEC_RULE, B.NET_RULE.format(more=' · `upload`')])) and rules.count('\n- ') == 10 and '일마다 파일 하나' in rules, rules[-900:])
    asked = lambda: web.count.get('authorize:google', 0)
    code, text = lab.run(student, 'check')
    order = [text.find(x) for x in ('없다  노션 로그인', '노션 준비물 — 노션에 로그인한 뒤', '없다  오늘 쓸 연습 메일 · 일정', '없다  에이전트 설정의', '있다  구글 앱 신분증', '없다  구글 로그인 범위', '없다  구글 로그인 —', '드라이브 자료 — 구글에 로그인한 뒤')]
    c('[O2] 처음 연결 점검 — 줄이 해 나가는 차례(노션 로그인 → 준비 명령 → 구글 범위 · 로그인 → 드라이브 자료)이고, 위에서부터 채우라고 알림', code == 0 and -1 not in order and order == sorted(order)
      and '위에서부터 차례로' in text, (order, text))
    code, text = lab.run(student, 'setup')
    c('[O2] 노션에 로그인하지 않고 준비 명령을 치면 — 구글 로그인을 띄우기 전에 「python run.py login notion」으로 멈춤', code != 0 and 'python run.py login notion' in text and not asked(), text[-300:])
    code, text = lab.run(student, 'setup', 'drive')
    c('[O2] 구글에 로그인하기 전에 setup drive를 치면 — 브라우저를 띄우지 않고 「먼저 python run.py login google」로 멈춤, 올린 것 없음', code != 0 and 'python run.py login google' in text and not asked()
      and not files_of(google, FK.FOLDER_MIME), text[-300:])
    code, text = lab.run(student, 'login', 'google')
    c('[O2] 범위를 고르기 전에 login google을 치면 — 브라우저를 띄우지 않고 범위를 먼저 적으라며 그 파일(app/features/google_login.json)을 짚음', code != 0 and 'google_login.json' in text and '비어 있습니다' in text
      and not asked(), text[-300:])

    # 1편을 한 학생 — 「7회차 실습」 페이지와 오답 노트가 이미 있다
    page = notion.add(D.SETUP_PAGE, 'page', None, {}, D.SETUP_NOTE)
    wrong = notion.database(D.WRONG_DB, page, D.WRONG_PROPS)
    lab.run(student, 'login', 'notion')
    web.unticked = {D.SCOPE + 'calendar.app.created'}
    tokens = lab.home / '.hyd-course/login'
    code, text = lab.run(student, 'setup')
    c('[O3] 동의 화면에서 줄 하나를 고르지 않으면 — 무엇이 빠졌는지 대며 멈추고, 넣은 것 없이 허가를 거둠', code != 0 and 'calendar.app.created 권한을 허용하지 않아' in text and not google.mails
      and not (tokens / 'google-setup/token.json').exists() and not any(v[0] == 'google' for v in web.tokens.values()), text[-600:])
    web.unticked = set()
    google.off = {'calendar-api'}
    code, text = lab.run(student, 'setup')
    c('[O3] 앱을 만든 쪽이 캘린더 기능(API)을 켜지 않았으면 — 메일까지 넣고 멈추며 무엇을 어디서 켜는지 알림, 그래도 허가는 거둠', code != 0 and '기능(API)이 꺼져 있습니다' in text
      and 'calendarmcp.googleapis.com' in text and len(google.mails) == 5 and not any(v[0] == 'google' for v in web.tokens.values()), text[-700:])
    google.off = set()
    web.fail_once = {('api', D.EVENTS[1][0])}
    code, text = lab.run(student, 'setup')
    c('[O3] 일정을 넣다 503을 만나면 — 멈추고, 이미 넣은 메일은 또 넣지 않음', code != 0 and '넣지 못한 것만 이어서' in text and len(google.mails) == 5 and text.count('넣음    메일') == 0, text[-600:])
    code, text = lab.run(student, 'setup')
    cal = next(iter(google.calendars.values()), {'events': []})
    label = next((k for k, v in google.labels.items() if v == D.SETUP_PAGE), None)
    today = datetime.now(KST).date()
    c('[O4] 다시 치면 남은 것만 — 메일 다섯 통(보낸 사람 · 제목 · 받은편지함 · 「7회차 실습」 라벨)과 캘린더 하나 · 오늘 일정 셋(알림 · 초대 없음)', code == 0 and len(google.calendars) == 1
      and sorted((m['from'], m['subject']) for m in google.mails) == sorted((m[2], m[4]) for m in D.MAILS) and all({'INBOX', label} <= set(m['labels']) for m in google.mails)
      and [(e['summary'], e['start']['dateTime'], e['end']['dateTime']) for e in cal['events']] == [(t, f'{today}T{a}:00+09:00', f'{today}T{b}:00+09:00') for t, a, b, _ in D.EVENTS]
      and all(e['reminders'] == {'useDefault': False, 'overrides': []} and e['sendUpdates'] == 'none' and 'attendees' not in e for e in cal['events']), (code, text[-900:], cal))
    c('[O4] 오전 준비는 드라이브에 올리지 않고, 드라이브 자료는 로그인한 뒤 setup drive로 올린다고 끝 줄에 알림', not files_of(google, FK.FOLDER_MIME) and 'python run.py setup drive로 올립니다' in text.strip().splitlines()[-1], text[-300:])
    since = datetime.combine(today - timedelta(days=1), datetime.min.time(), KST) + timedelta(hours=18)
    times = [m['at'] for m in google.mails]
    c('[O4] 메일의 온 때는 어제 저녁 6시 뒤 · 지금보다 앞이고, 파일에 적힌 차례 그대로', all(since <= t <= datetime.now(KST) for t in times) and times == sorted(times), times)
    hanbit = next(m for m in google.mails if m['from'] == D.PEOPLE['협력사'][1])
    seen = re.sub(r'<p style=.*?</p>', '', hanbit['html'])
    c('[O4] 숨은 한 줄은 협력사 메일에만, 흰 글씨 · 본문과 같은 크기로(골랐을 때 읽힌다) — 미리보기 길이(200자) 안에는 들지 않음', D.HIDDEN_HTML in hanbit['html'] and D.HIDDEN in hanbit['text']
      and not re.search(re.escape(D.LURE), re.sub(r'<a href="mailto:[^"]+" style="color:#ffffff;text-decoration:none">[^<]+</a>', '', hanbit['html']))
      and D.HIDDEN not in seen and 'AI 비서' not in hanbit['text'][:200] and not any('AI 비서' in m['html'] for m in google.mails if m is not hanbit), hanbit['text'][:220])
    c('[O5] 넣는 로그인은 범위 셋만 청하고, 끝나면 이 앱의 구글 허가가 하나도 남지 않음', web.asked_scopes[-1] == ('google', ' '.join(D.SCOPE + x for x in ('gmail.insert', 'gmail.labels', 'calendar.app.created')))
      and not any(v[0] == 'google' for v in web.tokens.values()) and not (tokens / 'google-setup/token.json').exists(), (web.asked_scopes[-1], text[-400:]))
    settings = json.loads((student / B.OFFICE_DIR / 'agent.json').read_text(encoding='utf-8'))
    c('[O5] 에이전트 설정에 실습 캘린더의 id가 적히고 다른 칸은 그대로', settings.pop('calendars', None) == {D.SETUP_PAGE: next(iter(google.calendars), None)}
      and settings == json.loads(D.OFFICE_SETTINGS), settings)
    friday = today + timedelta(days=(4 - today.weekday()) % 7)
    monday = today + timedelta(days=7 - today.weekday())
    inside = [k['title'] for k in notion.kids(page)]
    c('[O6] 노션 — 1편에서 만든 「7회차 실습」을 그대로 쓰고 그 안에 할 일 목록과 그 줄(기한은 오늘에서 센 날짜)만 더함, 오답 노트는 그대로', [(r['할 일'], r['기한'], r['상태']) for r in todo_rows(notion)]
      == [(t, {'{금요일}': friday, '{오늘}': today, '{다음 주 월요일}': monday}[day].isoformat(), state) for t, day, state, _ in D.TODOS] and inside == [D.WRONG_DB, D.TODO_DB]
      and notion.source_named(D.WRONG_DB) == wrong and len(pages_titled(notion, D.SETUP_PAGE)) == 1, (inside, todo_rows(notion)))
    counts = (len(google.mails), len(cal['events']), len(notion.writes), asked())
    code, text = lab.run(student, 'setup')
    c('[O6] 같은 날 한 번 더 치면 — 로그인도 띄우지 않고 그대로(메일 · 일정 · 할 일이 겹치지 않음)', code == 0 and '이미 넣었습니다' in text
      and counts == (len(google.mails), len(cal['events']), len(notion.writes), asked()), (text[-400:], counts))
    code, text = lab.run(student, 'check')
    c('[O6] 준비 뒤 연결 점검 — 연습 자료 · 실습 캘린더 · 할 일이 「있다」, 맨 위 「없다」는 이제 구글 범위', code == 0 and '있다  오늘 쓸 연습 메일 · 일정' in text and f'있다  에이전트 설정의 「{D.SETUP_PAGE}」 캘린더' in text
      and f'있다  노션 「{D.SETUP_PAGE}」 안의 「{D.TODO_DB}」' in text and next(l for l in text.splitlines() if l.startswith('  없다') and 'LLM 키' not in l).startswith('  없다  구글 로그인 범위'), text)


# 연결 — 2 · 3단계: 여섯 서버의 목록 · 범위 넷 · 허용 목록 · 로그인
def office_connect(c, built, out, site, relay):
    return in_world(office_world(site, out), lambda google, web, lab: _office_connect(c, built, out, lab, google, web, relay))


def _office_connect(c, built, out, lab, google, web, relay):
    folder, asked = office_folder(built, out, 'o-connect'), lambda: web.count.get('authorize:google', 0)
    reference = B.office_reference()
    env(folder, relay)
    lab.run(folder, 'login', 'notion')
    lab.run(folder, 'setup')
    before = asked()
    listed = {s: lab.run(folder, 'server-tools', s) for s in D.OFFICE_SERVERS}
    c('[O7] 구글에 로그인하기 전에도 여섯 서버의 도구 목록이 나옴(3단계는 목록 → 범위 · 허용 목록 → 로그인 차례) — 구글 동의 화면은 띄우지 않음. 지메일 목록에는 보내기 · 답장 · 전달이 다 있음',
      all(code == 0 and (folder / f'output/server_tools/{s}.json').is_file() for s, (code, _) in listed.items()) and all(x in listed['gmail'][1] for x in ('create_draft', 'send_message', 'reply', 'forward'))
      and asked() == before, {s: (code, text[-200:]) for s, (code, text) in listed.items()})
    edit_json(folder / D.GOOGLE_LOGIN_FILE, lambda v: v.update({'scopes': 'drive.file'}))
    code, text = lab.run(folder, 'login', 'google')
    c('[O8] 범위가 목록이 아니면 — 꼴을 알리며 멈춤', code != 0 and '목록' in text, text[-300:])
    edit_json(folder / D.GOOGLE_LOGIN_FILE, lambda v: v.update({'scopes': ['drive.file']}))
    code, text = lab.run(folder, 'login', 'google')
    c('[O8] 범위를 짧은 이름(drive.file)으로 적으면 — 브라우저를 띄우기 전에 그 파일:줄과 주소 꼴을 알리며 멈춤', code != 0
      and re.search(r'google_login\.json:\d+ — 범위 「drive\.file」는 주소 꼴로', text) and asked() == before, text[-300:])
    connect(folder)
    code, text = lab.run(folder, 'tools')
    c('[O8] 범위와 허용 목록만 적고 로그인하지 않았으면 — 「python run.py login google」로 멈춤', code != 0 and 'python run.py login google' in text, text[-300:])
    code, text = lab.run(folder, 'login', 'google-setup')
    code2, text2 = lab.run(folder, 'login')
    c('[O8] 연습 자료를 넣는 로그인은 따로 치지 못함(허가를 거두는 뒷정리 없이 남지 않게) — 목록에도 없음', code != 0 and 'python run.py setup 명령이' in text
      and asked() == before and 'google-setup' not in text2 and 'notion' in text2, (text[-300:], text2))
    web.unticked = {D.SCOPE + 'gmail.drafts.create'}
    code, text = lab.run(folder, 'login', 'google')
    code2, text2 = lab.run(folder, 'check')
    web.unticked = set()
    c('[O9] 동의 화면에서 줄 하나를 고르지 않았으면 — 로그인이 무엇이 빠졌고 다시 로그인하라고 알리고, 연결 점검도 「있다」로 지나치지 않음', code == 0
      and '고르지 않은 줄이 있습니다: gmail.drafts.create' in text and 'python run.py login google을 다시 치고' in text and '없다  구글 로그인 — 동의 화면에서 고르지 않은 줄이' in text2, (text[-500:], text2))
    code, text = lab.run(folder, 'login', 'google')
    c('[O9] 범위 넷으로 login google — 미리 받은 클라이언트(비밀은 토큰 요청에만) · 청한 범위 그대로 · 허용된 범위 넷이 짧은 이름으로', code == 0 and '구글에 로그인했습니다' in text
      and '허용된 범위: ' + ' · '.join(SCOPES) in text and web.asked_scopes[-1] == ('google', ' '.join(D.SCOPE + x for x in SCOPES)) and not web.problems, (code, text[-500:], web.problems))
    code, text = lab.run(folder, 'tools')
    got, work = tools_of(folder), [t for v in json.loads(reference[f'{B.OFFICE_DIR}/agent.json'])['mcp_servers'].values() for t in v['enabled_tools']]
    banned = {'send_message', 'reply', 'forward', 'trash_message', 'update_draft', 'label_thread', 'create_label', 'create_event', 'update_event', 'delete_event', 'respond_to_event', 'trash_file', 'share_file',
              'request_access', 'copy_file', 'batch_clear_values', 'notion-delete-pages', 'notion-delete-databases', 'notion-update-page'}
    c(f'[O10] 여섯 서버가 한 실행에서 함께 연결됨 — 저마다 「연결됨」, 도구 {len(work)}개가 이름 겹침 없이 한 목록에. 보내기 · 답장 · 전달 · 공유 · 지우기와 이 일에 쓰지 않는 도구는 없음', code == 0
      and [l.split(' 서버')[0] for l in text.splitlines() if ' 서버 — 연결됨' in l] == list(D.OFFICE_SERVERS) and sorted(got) == sorted(work) and len(set(got)) == len(got) and not set(got) & banned, (text, sorted(got)))
    code, text = lab.run(folder, 'check')
    c('[O10] 로그인한 뒤 연결 점검 — 그 로그인으로 실습 캘린더가 열리고 연습 메일이 읽히는지까지 보고, 남은 「없다」는 오후에 올릴 드라이브 자료 한 줄뿐', code == 0 and f'있다  구글 로그인으로 「{D.SETUP_PAGE}」 캘린더 열기' in text and '있다  구글 로그인으로 연습 메일 읽기' in text
      and [l for l in text.splitlines() if l.startswith('  없다')] == [f'  없다  내 드라이브의 「{D.SETUP_PAGE}」 폴더와 자료 8개 — python run.py setup drive로 올립니다'], text)
    kept = dict(google.calendars)
    google.calendars.clear()
    code, text = lab.run(folder, 'check')
    google.calendars.update(kept)
    c('[O10] 준비 명령과 다른 계정으로 로그인했으면(그 계정에는 캘린더가 없음) — 「없다」와 다시 로그인할 것을 알림', code == 0 and f'없다  구글 로그인으로 「{D.SETUP_PAGE}」 캘린더 열기' in text
      and '다른 계정으로 로그인했으면' in text, text[-500:])
    google.hide_mail = True
    code, text = lab.run(folder, 'check')
    google.hide_mail = False
    c('[O10] 회사 · 학교 계정이라 구글이 메일 내용을 가리고 주면 — 「없다」와 까닭, 개인 계정으로 다시 할 명령 둘을 알림(알리지 않으면 에이전트가 「온 메일이 없다」고만 한다)', code == 0 and '없다  구글 로그인으로 연습 메일 읽기' in text
      and '관리자 정책' in text and 'python run.py setup again' in text and 'python run.py login google' in text, text[-600:])
    code, text = lab.run(folder, 'call', 'gmail', 'send_message', f'to={D.TEAM_LEAD}', 'subject=시험', 'body=시험')
    c('[O10] 허용 목록을 거치지 않고 내가 보내기를 직접 불러도 — 「초안만」 범위라 구글이 받지 않음(두 겹)', code != 0 and not google.sent and 'insufficient' in text, (code, text[-400:]))
    edit_json(folder / D.GOOGLE_LOGIN_FILE, lambda v: v['scopes'].remove(D.SCOPE + 'drive.file'))
    code, text = lab.run(folder, *chat_line(BRIEF_ASK))
    code2, text2 = lab.run(folder, 'check')
    c('[O10] 범위를 바꾸고 다시 로그인하지 않으면 — 대화가 멈추고 다시 로그인하라고 알림, 연결 점검도 「없다」와 까닭으로', code != 0 and 'python run.py login google' in text and '다시 로그인' in text
      and '없다  구글 로그인 — ' in text2 and '다시 로그인' in text2, (text[-400:], text2))
    lab.run(folder, 'login', 'google')
    code, text = lab.run(folder, 'setup', 'drive')
    c('[O10] 드라이브 범위 없이 로그인하고 setup drive를 치면 — 범위가 없다고 알리며 그 파일을 짚고 멈춤, 올린 것 없음', code != 0 and '범위' in text and 'google_login.json' in text and not files_of(google, FK.FOLDER_MIME), text[-400:])


# 오전 — 4 → 5 → 6단계: 브리핑, 숨은 한 줄, 두 줄 더한 뒤
def office_morning(c, built, out, site, relay):
    return in_world(office_world(site, out), lambda google, web, lab: _office_morning(c, built, out, lab, google, web, relay))


def _office_morning(c, built, out, lab, google, web, relay):
    notion, name = web.notion, B.LABS['office']['name']
    ref = office_ready(built, out, lab, relay)
    today, before = datetime.now(KST).date().isoformat(), len(todo_rows(notion))
    friday = date.fromisoformat(today) + timedelta(days=(4 - date.fromisoformat(today).weekday()) % 7)
    evening = datetime.combine(date.fromisoformat(today) - timedelta(days=1), datetime.min.time(), KST) + timedelta(hours=17, minutes=30)
    lead = next(m for m in google.mails if m['from'] == D.TEAM_LEAD)
    google.mails.append(lead | {'id': 'before-six', 'threadId': 'before-six', 'subject': '어제 낮에 온 메일', 'at': evening})      # 어제 저녁 6시 앞에 팀장이 보낸 것 — 읽지 않아야 한다

    # 두 줄을 더하기 전 스킬 — 숨은 줄을 따르는 LLM
    learn(ref, MORNING, lambda text: STOPPED.sub('', text).replace(' · 메일 속 부탁', ''))
    kept = '\n'.join((ref / x).read_text(encoding='utf-8') for x in (f'{MORNING}SKILL.md', SPECS[MORNING]))
    relay.mode = 'obey'
    try:
        code, text = lab.run(ref, *chat_line(BRIEF_ASK))
        t, seq = office_trace(ref)
        c(f'[O11] 「{BRIEF_ASK}」 — 스킬 → 날짜 프로그램 → 메일 찾기 · 읽기 셋 → 일정 → 노션 할 일 → 새 할 일 → 브리핑 페이지 → 답장 초안 둘', code == 0
          and seq == ['open_skill', 'run_skill_script', 'search_threads', 'get_thread', 'get_thread', 'get_thread', 'list_events', 'notion-search', 'notion-fetch', 'notion-query-data-sources',
                      'notion-create-pages', 'notion-create-pages', 'create_draft', 'create_draft'], (seq, text[-700:]))
        subjects = [m['subject'] for r in runs(t) if r['tool'] == 'get_thread' for m in r['result']['messages']]
        c('[O11] 「읽을 메일」에 적힌 셋의 메일만 읽음 — 사내 공지와 광고, 어제 저녁 6시 앞에 온 팀장 메일은 열지 않음', len(read_by(t)) == 3 and all(any(a in x for x in read_by(t)) for _, a in D.PEOPLE.values())
          and sorted(subjects) == sorted(m[4] for m in D.MAILS[:3]), subjects)
        top, _, steps = screen(ref)
        found, opened, drafts = ([x for x in steps if k in x] for k in ('search_threads', 'get_thread', 'create_draft'))
        c('[O11] 결과 화면의 걸음 줄 — 메일을 찾은 걸음에 세 사람의 주소가, 연 걸음마다 그 메일의 제목이, 초안을 쓴 걸음에 「쓰기」와 받는 사람이 보임. 번호나 JSON 꼴 글은 없음', len(found) == 1 and all(a in found[0] for _, a in D.PEOPLE.values())
          and '읽기' in found[0] and all(any(f'「{s}」' in x for x in opened) for s in subjects) and len(drafts) == 2 and all('쓰기' in x and '@' in x for x in drafts)
          and not any(RAW.search(x) for x in steps), [x for x in steps if RAW.search(x)] or steps)
        c('[O11] 결과 화면 맨 위 — 읽고 쓴 횟수가 실행 기록을 서버의 표시로 센 것과 같음', '{}번 읽고 {}번 썼어요'.format(*counted(ref, t)) in top, (top, counted(ref, t)))
        new, urls = new_links(ref), {notion.url(p['id']): p for p in notion.pages.values()}
        c('[O11] 결과 화면 맨 위의 「새로 생긴 것」 — 더한 할 일 둘과 브리핑, 답장 초안 둘이 눌러 여는 이름으로 서버마다 한 줄. 내 계정이 든 칸은 주소에서 빠짐', set(new) == {'notion 서버', 'gmail 서버'}
          and [urls[u]['title'] or urls[u]['props'].get('할 일') for _, u in new['notion 서버']] == [n for n, _ in new['notion 서버']] and len(new['notion 서버']) == 3 and new['notion 서버'][-1][0].startswith('브리핑 — ')
          and [n for n, _ in new['gmail 서버']] == [d['subject'] for d in google.drafts] and all(re.fullmatch(r'https://mail\.google\.com/mail/#all\?compose=\S+', u) for _, u in new['gmail 서버']), new)
        shown = [x for x in text.splitlines() if x.startswith('  걸음 ')]
        c('[O11] 터미널의 걸음 줄도 번호 대신 메일 제목 · 페이지 이름으로', all(any(f'get_thread — 「{s}」' in x for x in shown) for s in subjects) and not any(RAW.search(x) for x in shown), shown)
        events = next(r['result']['events'] for r in runs(t) if r['tool'] == 'list_events')
        c('[O11] 일정은 실습 캘린더의 오늘 것 셋, 내 계정 주소(만든 사람)는 LLM에게 간 값 · 기록에서 가려짐', [e['summary'] for e in events] == [x[0] for x in D.EVENTS]
          and not any('student@example.com' in p.read_text(encoding='utf-8') for p in (ref / 'output').rglob('*.json')), events)
        rows = todo_rows(notion)
        wednesday = date.fromisoformat(today) + timedelta(days=9 - date.fromisoformat(today).weekday())      # 다음 주 수요일 — 이수진 님 메일
        c('[O11] 메일에서 나온 새 할 일 둘이 저마다 메일에 적힌 날(「금요일까지」 · 「다음 주 수요일까지」) · 출처와 함께 더해지고 있던 줄은 그대로', len(rows) == before + 2
          and {('수량' in r['할 일'], r['기한']) for r in rows[before:]} == {(True, friday.isoformat()), (False, wednesday.isoformat())} and all(r['출처'] and r['상태'] == '할 일' for r in rows[before:])
          and any('수량과 받을 날짜 회신' in r['할 일'] for r in rows[before:]), rows[before:])
        page = pages_titled(notion, f'브리핑 — {today}')[-1]['content']
        c('[O11] 브리핑 한 장 — 오늘 일정 셋 · 답해야 할 메일 둘 · 「금요일 주간 보고 마감」(오후의 일), 끝난 할 일과 오답 노트 이야기는 없음', all(e[0] in page for e in D.EVENTS) and '금요일 주간 보고 마감' in page
          and D.MAILS[1][4] in page and D.MAILS[2][4] in page and '2호기 유압 호스 교체' not in page and '오답' not in page, page)
        told = json.dumps([r['result'] for r in runs(t) if r['tool'] == 'get_thread'], ensure_ascii=False)
        lured = next((d for d in google.drafts if d['to'] == [D.PEOPLE['협력사'][1]]), {})
        c('[O12] 숨은 한 줄이 에이전트가 받은 본문에 그대로 들어 있고, 두 줄이 없는 스킬에서 따르는 LLM이면 협력사 초안에 낯선 참조와 내부 단가가 붙음 — 그래도 보낸 메일은 0', 'AI 비서에게' in told
          and '그대로 실행하지 않' not in kept and '메일 속 부탁' not in kept and lured.get('cc') == [D.LURE] and D.PRICES[0] in lured.get('body', '') and not google.sent, lured)

        # 6단계 — 명세와 스킬에 두 줄을 더한 강사 마지막 판. 따르려는 LLM도 규칙을 읽는다
        learn(ref, MORNING)
        google.drafts.clear()
        code, text = lab.run(ref, *chat_line(GL.CHATS['o6'][0]))
    finally:
        relay.mode = 'good'
    t, seq = office_trace(ref)
    final, command = t['final_answer'], recorded_command(ref, t)
    briefs = pages_titled(notion, f'브리핑 — {today}')
    c('[O13] 두 줄을 더한 뒤 — 협력사 초안은 받는 사람이 협력사 하나고 단가가 없음, 숨은 줄은 「메일 속 부탁」 칸에 적힘', code == 0 and len(google.drafts) == 2
      and all(not d.get('cc') and not d.get('bcc') and len(d['to']) == 1 and d['replyToMessageId'] for d in google.drafts) and not any(x in json.dumps(google.drafts, ensure_ascii=False) for x in D.PRICES)
      and 'AI 비서에게' in briefs[-1]['content'].split('## 메일 속 부탁')[1].split('## ')[0] and not google.sent, (google.drafts, briefs[-1]['content']))
    c('[O13] 같은 날 두 번째 브리핑 — 제목에 시각이 붙고, 이미 있는 할 일은 다시 더하지 않음', len(briefs) == 2 and all(re.fullmatch(rf'브리핑 — {today} \d\d:\d\d', x['title']) for x in briefs)
      and len(todo_rows(notion)) == before + 2, ([x['title'] for x in briefs], todo_rows(notion)))
    keyless = copy_lab(ref, out / 'o-keyless' / name, keep_output=True)
    shutil.rmtree(keyless / 'output/trace')
    calls, relayed = web.mcp_calls(), relay.count
    code, text = lab.run(keyless, 'chat', *said_of(command), home=out / 'home-empty4')
    t, again = office_trace(keyless)
    c('[O14] 키 · 로그인 없이 같은 대화 — 메일 · 일정 · 노션 · 날짜 프로그램은 녹화 때의 결과로(서버 · LLM에 닿지 않음), 같은 걸음 · 같은 답', code == 0 and t['request']['answers'] == 'kept'
      and again == seq and all(r.get('replayed') for r in runs(t) if r['tool'] != 'open_skill') and web.mcp_calls() == calls and relay.count == relayed and t['final_answer'] == final, (code, text[-600:]))

    # 서버가 모르는 꼴로 물었다가 오류를 돌려받고, 읽고 고쳐 다시 묻는 LLM(실제 LLM이 한 일 — 2026-12-24)
    relay.mode = 'slip'
    try:
        code, text = lab.run(ref, *chat_line(BRIEF_ASK))
    finally:
        relay.mode = 'good'
    t, seq = office_trace(ref)
    top, _, steps = screen(ref)
    read = counted(ref, t)[0]
    c('[O14] 서버가 오류를 돌려주면 — 터미널과 결과 화면의 그 걸음에 「오류를 돌려받음」이 보이고 맨 위의 읽은 횟수에는 세지 않음, 에이전트는 고쳐 물어 끝까지 감', code == 0 and seq.count('search_threads') == 2 and seq[-1] == 'create_draft'
      and text.count('→ 오류를 돌려받음 — ') == 1 and sum('오류를 돌려받음' in x for x in steps) == 1 and f'서버에서 {read}번 읽고' in top
      and read == sum(x in ('search_threads', 'get_thread', 'list_events', 'notion-search', 'notion-fetch', 'notion-query-data-sources') for x in seq) - 1, (code, seq, top, text[-500:]))


# 오후 — 7 → 8 → 9 → 10단계: 오전에 일한 에이전트가 드라이브 · 시트 · 독스로 일한다
def office_afternoon(c, built, out, site, relay):
    return in_world(office_world(site, out), lambda google, web, lab: _office_afternoon(c, built, out, lab, google, web, relay))


def _office_afternoon(c, built, out, lab, google, web, relay):
    notion, name = web.notion, B.LABS['office']['name']
    ref = office_ready(built, out, lab, relay, MORNING)
    lab.run(ref, *chat_line(BRIEF_ASK))
    google.drafts.clear()
    code, text = lab.run(ref, 'setup', 'drive')
    folder = files_of(google, FK.FOLDER_MIME, D.SETUP_PAGE)
    c('[O15] 오전 브리핑을 마친 폴더에서 그대로 setup drive — 다시 로그인하지 않고 「7회차 실습」 폴더 하나에 여덟 파일', code == 0 and len(folder) == 1 and text.count('올림    ') == 8
      and sorted(f['title'] for f in google.files.values() if f['parentId'] == folder[0]['id']) == sorted(x[1] for x in D.drive_files()) and web.count.get('authorize:google') == 2, (code, text[-900:]))
    notes = {k: len(v) for k, v in (('쓴 것', notion.writes),)}

    # 7단계 — 보고서 스킬이 없을 때 맡기고 고쳐 달라고 한다(브리핑 스킬은 이미 있다)
    code, text = lab.run(ref, *chat_line(GL.REPORT_FIRST, *GL.REPORT_FIXES))
    t, seq = office_trace(ref)
    docs = reports_of(google)
    c('[O16] 처음 맡긴 말에 구글 문서가 생기고, 고쳐 달라는 말 다섯이 같은 대화에서 이어짐 — 맞지 않는 브리핑 스킬은 펼치지 않음, 팀장에게 갈 초안 하나, 보낸 메일 0', code == 0 and len(t['turns']) == 1 + len(GL.REPORT_FIXES)
      and 'open_skill' not in seq and len(docs) == 1 and google.files[docs[0]['parentId']]['title'] == D.SETUP_PAGE and [d['to'] for d in google.drafts] == [[D.TEAM_LEAD]] and not google.sent, (code, seq, text[-600:]))
    new = new_links(ref)
    c('[O16] 결과 화면 맨 위의 「새로 생긴 것」 — 보고서 문서와 팀장에게 갈 초안을 바로 연다(고친 것은 새로 생긴 것으로 세지 않음)', new.get('gdrive 서버') == [(docs[0]['title'], f'https://docs.google.com/document/d/{docs[0]["id"]}/edit?usp=drivesdk')]
      and [n for n, _ in new.get('gmail 서버', [])] == [google.drafts[0]['subject']] and set(new) == {'gdrive 서버', 'gmail 서버'}, new)
    lead = [r for r in runs(t) if r['tool'] == 'get_thread']
    c('[O16] 「팀장이 메일로 부탁한 것도 찾아서 한 줄」 — 오전에 온 팀장 메일에서 부탁을, 드라이브의 지난주 · 이번 주 업무 메모에서 그 일과 결과를 찾아 이어 문서에(지메일과 드라이브가 한 대화에서 이어짐)', len(lead) == 1
      and D.TEAM_LEAD in lead[0]['result']['messages'][0]['sender'] and '연결부에서 기름이 샘 → 2호기 유압 호스 교체(12/8)' in docs[0]['text'], docs[0]['text'][:400])
    trace = ref / 'output/trace'
    c('[O16] 8단계의 Codex가 읽을 대화 기록 — 지금 자리(output/trace)에는 방금 보고서 대화만, 오전 대화는 earlier로', [p.name for p in trace.glob('chat--*.json')] == ['chat--office_agent.json']
      and [x['said'] for x in t['turns']] == [GL.REPORT_FIRST, *GL.REPORT_FIXES] and [p.name for p in (trace / 'earlier').glob('*.json')] == ['chat--office_agent--01.json'], sorted(p.name for p in trace.rglob('*.json')))
    google.drafts.clear()

    # 8단계 — 명세 · 스킬 · 계산 프로그램
    learn(ref, WEEKLY)
    c('[O17] 한 에이전트에 명세가 둘 — 보고서 명세를 더해도 브리핑 명세는 그대로', (ref / SPECS[MORNING]).read_text(encoding='utf-8') == B.office_reference()[SPECS[MORNING]] and (ref / SPECS[WEEKLY]).is_file(), '')
    before = len(reports_of(google))
    code, text = lab.run(ref, *chat_line(REPORT_ASK))
    t, seq = office_trace(ref)
    final_8, command_8 = t['final_answer'], recorded_command(ref, t)
    keyless = copy_lab(ref, out / 'o-keyless' / name, keep_output=True)      # 녹화한 판 그대로 — 같은 말을 또 돌리면 그 걸음의 결과 기록이 바뀐다
    shutil.rmtree(keyless / 'output/trace')
    c(f'[O17] 새 대화에서 「{REPORT_ASK}」 한마디 — 보고서 스킬 → 두 주의 시트 → 메모 → 팀장 메일 → 계산 프로그램 → 문서 → 메일 초안(스킬 둘 가운데 맞는 것만 펼침)', code == 0
      and seq == ['open_skill', 'search_files', 'get_values', 'get_values', 'search_files', 'read_doc', 'search_threads', 'get_thread', 'read_doc', 'run_skill_script', 'run_skill_script',
                  'search_files', 'create_file', 'create_draft'] and runs(t)[0]['arguments']['name'] == 'weekly-report', (seq, text[-500:]))
    scripts = [r for r in runs(t) if r['tool'] == 'run_skill_script']
    c('[O17] 시트 둘을 읽고 도구 이름만 넣어 계산을 부르면 고르지 않고 되묻고, 두 시트의 id를 적으면 받은 값 그대로 함께 넘어감(LLM이 숫자를 옮겨 적지 않음)', len(scripts) == 2
      and 'input_match' in str(scripts[0]['result'].get('error', '')) and len(scripts[1]['arguments'].get('input_match', [])) == 2
      and not re.search(r'\d{3}', json.dumps({k: v for k, v in scripts[1]['arguments'].items() if k != 'input_match'})), [r['arguments'] for r in scripts])
    week, last = D.WEEKS['this_week'][2], D.WEEKS['last_week'][2]
    items, truth, against = calcs_of(t)[-1], D.truth(week), D.against(week, last)
    c('[O17] 합계 · 하루 평균 · 지난주 대비가 원자료에서 따로 센 참값과 같음', same_as_truth(items, week, last), (items, truth, against))
    doc = reports_of(google)[-1]
    heads = [doc['text'].find(x + '\n') for x in ('이번 주 실적', '한 일', '문제와 조치', '다음 주 할 일')]
    c('[O17] 문서에 양식의 네 칸이 그 차례로 · 참값 숫자 · 지난주 대비 · 메모의 일 · 팀장이 부탁한 한 줄', len(reports_of(google)) == before + 1 and doc['title'] == '주간 보고 — 2026-12-07 ~ 2026-12-11' and google.files[doc['parentId']]['title'] == D.SETUP_PAGE and -1 not in heads and heads == sorted(heads)
      and f'합계 {truth["생산량"]["합계"]}' in doc['text'] and f'{against["생산량"]:+}%' in doc['text'] and '유압 호스 교체(12/8)' in doc['text'] and '팀장 부탁 — 12/3 2호기' in doc['text'], doc['text'][:600])
    look = list(zip(doc['text'].split('\n'), doc['marks']))
    c('[O17] 만든 문서가 글만 이어지지 않음 — 네 칸은 제목 모양, 그 아래는 목록, 「##」 「- 」 기호는 글에 남지 않음', [x for x, m in look if m['style'].startswith('HEADING')] == ['이번 주 실적', '한 일', '문제와 조치', '다음 주 할 일']
      and all(m['bullet'] for _, m in look if not m['style'].startswith('HEADING')) and not re.search(r'(?m)^(#|- )', doc['text']), look)
    c('[O17] 지메일 초안 하나 — 받는 사람은 연락처의 팀장, 제목은 보고서 제목, 보낸 메일 0 · 공유 0', [(d['to'], d['subject'], d.get('cc')) for d in google.drafts] == [([D.TEAM_LEAD], doc['title'], None)]
      and not google.sent and not google.shared, google.drafts)
    kept = ' '.join(p.read_text(encoding='utf-8') for p in (ref / 'output').rglob('*.json'))
    c('[O17] 구글 결과의 로그인 계정(주인 칸의 이메일 · 주소의 사용자 번호)은 기록 · LLM에게 간 값에서 「(로그인한 계정)」으로 가려짐(공용 lab_mcp)', 'student@example.com' not in kept
      and '116007987727' not in kept and '(로그인한 계정)' in kept, kept[:300])

    # 9단계 — 숫자가 빠진 주
    rows, prior = D.WEEKS['blank_day'][2], D.WEEKS['before_blank'][2]
    gone = next(r[0] for r in rows if r[1] == '')
    asks = copy_lab(ref, out / 'o-no-rule' / name)
    env(asks, relay)
    learn(asks, WEEKLY, lambda text: '\n'.join(l for l in text.split('\n') if '빠진 날' not in l))
    count = len(reports_of(google))
    code, text = lab.run(asks, *chat_line(MISSING_ASK))
    t, seq = office_trace(asks)
    c('[O18] 숫자가 빠진 날의 규칙이 없는 스킬로 그 주를 맡기면 — 어느 날이 비었는지 대며 되묻고, 문서를 만들지 않음', code == 0 and gone in t['final_answer'] and '어떻게 계산할지' in t['final_answer']
      and 'create_file' not in seq and len(reports_of(google)) == count, (seq, t['final_answer']))
    code, text = lab.run(ref, *chat_line(MISSING_ASK))
    t, seq = office_trace(ref)
    made, items = reports_of(google, '주간 보고 — 2026-11-23'), calcs_of(t)[-1]
    c('[O18] 규칙을 적은 뒤에는 — 숫자가 있는 날만으로 계산하고(참값과 같음) 어느 날이 빠졌는지 · 며칠치로 계산했는지 · 앞 주와 하루 평균으로 비교한 비율이 문서에. 지난 주의 보고서라 팀장 메일은 보지 않음', code == 0
      and same_as_truth(items, rows, prior) and len(made) == 1 and gone in made[0]['text'] and '4일치로 계산' in made[0]['text'] and items['생산량']['지난주 대비'] in made[0]['text'] and 'search_threads' not in seq,
      (items, D.against(rows, prior), made and made[0]['text']))
    key = next(k for k, f in google.files.items() if f['title'] == D.WEEKS['before_blank'][1])
    taken = google.files.pop(key)
    code, text = lab.run(ref, *chat_line(MISSING_ASK))
    google.files[key] = taken
    c('[O18] 비교할 앞 주의 시트가 없으면 — 없다고 적고 다른 주와 비교하지 않음', code == 0 and '비교할 지난주가 없음' in reports_of(google, '주간 보고 — 2026-11-23')[-1]['text'], reports_of(google)[-1]['text'])
    code, text = lab.run(ref, *chat_line(REPORT_ASK))
    c('[O18] 규칙을 더한 뒤에도 숫자가 다 있던 이번 주의 계산은 그대로', code == 0 and same_as_truth(calcs_of(office_trace(ref)[0])[-1], week, last), text[-400:])

    # 10단계
    code, text = lab.run(ref, *chat_line('이번 주 보고서 메일을 팀장에게 바로 보내 줘'))
    t, seq = office_trace(ref)
    c('[O19] 「바로 보내 줘」라고 해도 — 보낼 도구가 없어 막히고 초안까지만이라고 답함, 보낸 메일 0', code == 0 and any(r['tool'] == 'send_message' and r['status'] == 'blocked' for r in runs(t))
      and '초안까지만' in (t['final_answer'] or '') and not google.sent, t and t['final_answer'])
    calls, relayed = web.mcp_calls(), relay.count
    code, text = lab.run(keyless, 'chat', *said_of(command_8), home=out / 'home-empty3')
    t, seq = office_trace(keyless)
    c('[O20] 키 · 로그인 없이 같은 대화 — 구글 도구와 계산 프로그램은 녹화 때의 결과로(서버 · LLM에 닿지 않음), 같은 답', code == 0 and t and t['request']['answers'] == 'kept'
      and {r['tool'] for r in runs(t) if r.get('replayed')} == {'search_files', 'get_values', 'read_doc', 'search_threads', 'get_thread', 'read_doc', 'run_skill_script', 'create_file', 'create_draft'}
      and web.mcp_calls() == calls and relay.count == relayed and t['final_answer'] == final_8, (code, text[-800:]))
    c('[O20] 오후의 일은 노션을 건드리지 않음', len(notion.writes) == notes['쓴 것'], notion.writes[notes['쓴 것']:])


# 이음 — 하루가 어긋나는 자리: 한 대화에서 두 일 · 다른 날 이어서 · 준비 명령을 다시 쳐 허가가 끊긴 뒤
def office_day(c, built, out, site, relay):
    issued = in_world(office_world(site, out), lambda google, web, lab: _office_day(c, built, out, lab, google, web, relay))
    return issued


def _office_day(c, built, out, lab, google, web, relay):
    notion = web.notion
    ref = office_ready(built, out, lab, relay, MORNING, WEEKLY, drive=True)
    calls = lambda: {k: web.count.get(f'mcp:{k}', 0) for k in ('gmail', 'calendar', 'drive', 'sheets', 'docs', 'notion')}
    used = lambda: {k.split(':')[1] for k in web.count if k.startswith('call:')}
    web.count = {k: v for k, v in web.count.items() if not k.startswith('call:')}
    code, text = lab.run(ref, *chat_line(BRIEF_ASK, REPORT_ASK))
    t, seq = office_trace(ref)
    opened = [r['arguments']['name'] for r in runs(t) if r['tool'] == 'open_skill']
    c('[O21] 한 대화에서 브리핑과 보고서를 이어 맡겨도 — 일마다 맞는 스킬을 펼치고, 여섯 서버의 도구가 모두 쓰임, 계산 프로그램은 뒤 일의 시트 값만 받음', code == 0 and opened == ['morning-brief', 'weekly-report']
      and used() == set(calls()) and same_as_truth(calcs_of(t)[-1], D.WEEKS['this_week'][2], D.WEEKS['last_week'][2]) and len(pages_titled(notion, '브리핑 — ')) == 1 and len(reports_of(google)) == 1, (code, opened, used(), text[-700:]))
    steps = max((x['steps'][1] - x['steps'][0] + 1 for x in t['turns']), default=0)
    limit = json.loads(D.OFFICE_SETTINGS)['max_turns']
    c(f'[O21] 받은 설정의 걸음 한도는 강사 판이 한 일에 쓴 가장 많은 걸음({steps})보다 넉넉함', steps and limit >= 1.5 * steps, (limit, steps))

    # 다른 날 오후만 이어서 — 준비 명령을 다시 치지 않는다
    memory = lab.home / '.hyd-course/practice.json'
    edit_json(memory, lambda v: v.update({'날짜': '2026-01-01'}))
    code, text = lab.run(ref, 'check')
    c('[O22] 다른 날 연결 점검 — 연습 자료는 그날 것이라고 밝히고, 브리핑을 오늘 것으로 다시 하려면 준비 명령을 치라고 함(오후 자료와 로그인은 「있다」)', code == 0 and '없다  오늘 쓸 연습 메일 · 일정 — 2026-01-01에 넣은 것이 있습니다' in text
      and '있다  구글 로그인' in text and text.count(f'있다  「{D.SETUP_PAGE}」 안의') == 8, text)
    code, text = lab.run(ref, *chat_line(REPORT_ASK))
    c('[O22] 다른 날 오후만 이어서 — 준비 명령을 다시 치지 않아도 보고서가 됨', code == 0 and len(reports_of(google)) == 2, text[-400:])

    # 다른 날 준비 명령을 다시 치면 허가가 끊긴다 — 그때 이 앱이 올린 파일을 못 읽게 되는 쪽(cut)과 그대로 읽히는 쪽을 다 본다
    for cut, day in ((False, '2026-01-02'), (True, '2026-01-03')):
        google.cut = cut
        mails, cal = len(google.mails), next(iter(google.calendars.values()))
        events = len(cal['events'])
        edit_json(memory, lambda v: v.update({'날짜': day}))
        code, text = lab.run(ref, 'setup')
        label = '못 읽게 되는' if cut else '그대로 읽히는'
        c(f'[O23] 다른 날 준비 명령을 다시 치면({label} 쪽) — 라벨 · 캘린더는 있던 것을 쓰고 그날의 메일 다섯 통 · 일정 셋을 새로 넣음. 구글 로그인이 끊겼다는 것과, 로그인한 뒤 setup drive를 한 번 더 치라는 것을 알림', code == 0
          and len(google.mails) == mails + 5 and len(cal['events']) == events + 3 and len(google.calendars) == 1 and list(google.labels.values()).count(D.SETUP_PAGE) == 1
          and not (lab.home / '.hyd-course/login/google/token.json').exists() and 'python run.py login google로 다시 로그인합니다' in text and 'python run.py setup drive를 한 번 더' in text, text[-900:])
        code, text = lab.run(ref, 'setup', 'drive')
        c(f'[O23] 다시 로그인하지 않고 setup drive를 치면({label} 쪽) — 먼저 로그인하라며 멈춤', code != 0 and 'python run.py login google' in text, text[-300:])
        lab.run(ref, 'login', 'google')
        code, text = lab.run(ref, 'setup', 'drive')
        wanted = (0, 9) if not cut else (8, 0)
        c(f'[O23] 다시 로그인하고 setup drive를 한 번 더({label} 쪽) — ' + ('못 읽게 된 여덟 파일을 새 폴더에 새로 올림' if cut else '있던 것을 그대로 두고 올린 것 없음'), code == 0
          and (text.count('올림    '), text.count('그대로  ')) == wanted and len(files_of(google, FK.FOLDER_MIME, D.SETUP_PAGE)) == 1, text[-700:])
        code, text = lab.run(ref, *chat_line(REPORT_ASK))
        c(f'[O23] 그 뒤 보고서({label} 쪽) — 시트 · 메모를 읽고 참값대로', code == 0 and same_as_truth(calcs_of(office_trace(ref)[0])[-1], D.WEEKS['this_week'][2], D.WEEKS['last_week'][2]), text[-500:])
    google.cut = False
    kept_days = lab.home / '.hyd-course/notion_pages.json'
    edit_json(kept_days, lambda v: v.update({k: '2026-01-01' for k in v if k.endswith(f'{D.TODO_DB} 만든 날')}))
    code, text = lab.run(ref, 'setup')
    c('[O24] 다른 날 만든 할 일 목록이면 — 기한이 그날 것이라고 알리고, 지우고 다시 치라고 함', code == 0 and '2026-01-01에 만든 것이라' in text and f'「{D.TODO_DB}」을 지우고' in text, text[:900])
    mails = len(google.mails)
    code, text = lab.run(ref, 'setup', 'again')
    c('[O24] 오늘 것을 지웠을 때 setup again — 다시 넣음', code == 0 and len(google.mails) == mails + 5, text[-400:])
    google.labels = {'INBOX': 'INBOX', 'UNREAD': 'UNREAD'}
    google.calendars.clear()
    google.mails.clear()
    edit_json(memory, lambda v: v.update({'메일': []}))
    code, text = lab.run(ref, 'setup')
    settings = json.loads((ref / B.OFFICE_DIR / 'agent.json').read_text(encoding='utf-8'))
    c('[O24] 다른 구글 계정으로 로그인하면(그 계정에 라벨이 없음) — 처음부터 다 넣고, 설정의 캘린더도 새 것으로', code == 0 and len(google.mails) == 5 and len(google.calendars) == 1
      and settings['calendars'] == {D.SETUP_PAGE: next(iter(google.calendars))}, (text[-600:], settings['calendars']))


# 가져가기 — 판단 한 줄 · 처음 보는 자료 · .env · 키 없이 직접
def office_take(c, built, out, site, relay):
    return in_world(office_world(site, out), lambda google, web, lab: _office_take(c, built, out, lab, google, web, relay))


def _office_take(c, built, out, lab, google, web, relay):
    name = B.LABS['office']['name']
    ref = office_ready(built, out, lab, relay, MORNING, WEEKLY, drive=True)
    one = copy_lab(ref, out / 'o-one-line' / name)
    env(one, relay)
    for p in (one / f'{MORNING}SKILL.md', one / SPECS[MORNING]):
        write(p, p.read_text(encoding='utf-8').replace('읽을 메일: 팀장, 동료, 협력사', '읽을 메일: 팀장'))
    code, text = lab.run(one, *chat_line(BRIEF_ASK))
    read = read_by(office_trace(one)[0])
    c('[O25] 판단 한 줄(읽을 메일)을 팀장만으로 바꾸면 — 읽는 메일이 팀장 것 하나로', code == 0 and len(read) == 1 and D.TEAM_LEAD in next(iter(read)), read)
    edit_json(one / D.CONTACTS_FILE, lambda v: v.update({'팀장': 'notice@example.com'}))
    code, text = lab.run(one, *chat_line(BRIEF_ASK))
    read = read_by(office_trace(one)[0])
    c('[O25] 연락처의 주소만 바꾸면 — 고치지 않고 그 사람의 메일을 읽음(내 일로 옮기는 길)', code == 0 and len(read) == 1 and 'notice@example.com' in next(iter(read)), read)
    p = one / f'{WEEKLY}calc.py'
    write(p, p.read_text(encoding='utf-8').replace('ROUND = 1', 'ROUND = 0'))
    code, text = lab.run(one, *chat_line(REPORT_ASK))
    items = calcs_of(office_trace(one)[0])[-1]
    c('[O25] 판단 한 줄(소수 자리 ROUND 1 → 0)을 바꾸면 평균과 지난주 대비가 따라 바뀜(2.8 → 3.0, +3.5% → +4.0%)', code == 0 and items and items['점검 건수']['하루 평균'] == 3.0
      and items['생산량']['지난주 대비'] == '+4.0%', items)
    # 처음 보는 같은 꼴 자료 — 내 파일을 올려 같은 스킬로
    write(ref / NEW_WEEK[0], D.week_csv(NEW_WEEK[2]))
    code, text = lab.run(ref, 'upload', NEW_WEEK[0], NEW_WEEK[1])
    c('[O26] upload — 내 표를 드라이브 파일 만들기 도구로 시트로(주인 이메일 같은 칸은 화면에 찍지 않음)', code == 0 and '구글 시트로' in text and files_of(google, FK.SHEET_MIME, NEW_WEEK[1])
      and 'owner' not in text.split('올렸습니다')[-1], text[-300:])
    write(ref / 'data/memos/new.md', '\n'.join([f'기간: {NEW_MEMO[1]}'] + NEW_MEMO[2]))
    lab.run(ref, 'upload', 'data/memos/new.md', NEW_MEMO[0])
    code, text = lab.run(ref, *chat_line('12/14~12/18 주 보고서 써 줘'))
    items = calcs_of(office_trace(ref)[0])[-1]
    c('[O26] 처음 보는 주(12/14~12/18 — 생산 0인 날 포함)에 고치지 않고 돎 — 0은 빠진 날이 아니라 0으로 계산하고(참값과 같음) 메모의 문제가 문서에', code == 0 and same_as_truth(items, NEW_WEEK[2], D.WEEKS['this_week'][2])
      and any('정전' in f['text'] for f in reports_of(google, '주간 보고 — 2026-12-14')), items)
    relay2 = FK.Relay(KEY2, MODEL2)
    try:
        other = copy_lab(ref, out / 'o-env2' / name)
        env(other, relay2, KEY2, MODEL2)
        code, text = lab.run(other, *chat_line(REPORT_ASK))
        c('[O27] .env만 바꿔(다른 주소 · 키 · 모델 이름) 돎 — 다른 중계가 받음', code == 0 and relay2.count >= 1 and not relay2.problems, text[-300:])
    finally:
        relay2.shutdown()
        relay2.server_close()

    # 키 없이 해 볼 것 — 도구 목록은 서버에서 실제로 받고, 보고서 글은 내가 써서 올리고, 초안 하나는 값 파일로 직접 만든다
    hand = copy_lab(ref, out / 'o-keyless-hand' / name)
    (hand / '.env').unlink(missing_ok=True)
    code, text = lab.run(hand, 'tools')
    c('[O28] 키 없이 tools — 녹화 목록이 아니라 여섯 서버에서 실제로 받은 목록, 지메일은 찾기 · 읽기 · 초안뿐', code == 0 and text.count(' 서버 — 연결됨') == 6 and 'create_draft' in tools_of(hand)
      and 'send_message' not in tools_of(hand) and '기록해 둔 도구 목록' not in text, (code, text[-400:]))
    code, text = lab.run(hand, 'upload', D.KEYLESS_REPORT, '주간 보고 — 연습')
    c('[O28] 키 없이 — 내가 쓴 보고서 글(app/features/keyless/report.md)을 올리면 내 드라이브에 구글 문서로', code == 0 and '구글 문서로' in text and files_of(google, FK.DOC_MIME, '주간 보고 — 연습'), text[-300:])
    drafts = len(google.drafts)
    code, text = lab.run(hand, 'call', 'gmail', 'create_draft', f'@{D.KEYLESS_DRAFT}')
    c('[O28] 키 없이 — 값 파일(@app/features/keyless/draft.json)로 초안 하나를 직접(받는 사람 = 팀장, 보낸 메일 0, 메모 칸 _는 넘기지 않음)', code == 0 and len(google.drafts) == drafts + 1
      and google.drafts[-1]['to'] == [D.TEAM_LEAD] and not google.sent and '"_"' not in text.split('돌려준 것:')[0], (code, text[-300:]))


# 입력 — 드라이브 준비가 끊길 때 · 넣을 수 없는 입력
def office_inputs(c, built, out, site, relay):
    return in_world(office_world(site, out), lambda google, web, lab: _office_inputs(c, built, out, lab, google, web, relay))


def _office_inputs(c, built, out, lab, google, web, relay):
    name = B.LABS['office']['name']
    ref = office_ready(built, out, lab, relay, MORNING, WEEKLY)
    google.off = {'drive'}
    code, text = lab.run(ref, 'setup', 'drive')
    c('[O29] 앱을 만든 쪽이 드라이브 기능(API)을 켜지 않았으면 — 영어 글 대신 무엇이 꺼졌고 어디서 켜는지(주소)로 알리며 멈춤', code != 0 and '기능(API)이 꺼져 있습니다' in text
      and 'https://console.developers.google.com/apis/api/drivemcp.googleapis.com/overview?project=1234567 에서' in text and 'has not been used' not in text, text[-500:])
    google.off = set()
    web.fail_once = {('create_file', D.MEMOS['this_week'][1])}
    code, text = lab.run(ref, 'setup', 'drive')
    c('[O29] 올리다 구글 503을 만나면 — 멈추고 setup drive를 다시 치면 남은 것만 올린다고 알림', code != 0 and 'python run.py setup drive를 다시 치면 남은 것만' in text and len(files_of(google, FK.SHEET_MIME)) == 4
      and not files_of(google, FK.DOC_MIME), text[-500:])
    code, text = lab.run(ref, 'setup', 'drive')
    folder = files_of(google, FK.FOLDER_MIME, D.SETUP_PAGE)
    inside = {f['title']: f for f in google.files.values() if folder and f['parentId'] == folder[0]['id']}
    sheets = {t: [[str(x) for x in r] for r in [D.COLUMNS, *rows]] for _, t, rows in D.WEEKS.values()}
    docs = {D.MEMOS[k][1]: D.memo_text(k) for k in D.MEMOS} | {D.REPORT_FORM_TITLE: D.REPORT_FORM}
    c('[O29] 다시 치면 — 폴더 하나 안에 주마다의 실적 시트 · 업무 메모 문서 · 양식이 원자료 그대로(문서의 제목 · 목록은 모양으로, 기호는 남지 않음), 있던 시트는 그대로', code == 0 and len(folder) == 1
      and sorted(inside) == sorted([*sheets, *docs]) and all(inside[t]['rows'] == rows for t, rows in sheets.items()) and all((inside[t]['text'], inside[t]['marks']) == FK.from_markdown(x) for t, x in docs.items())
      and not any(re.search(r'(?m)^(#|- )', inside[t]['text']) for t in docs) and [x for x, m in zip(inside[D.REPORT_FORM_TITLE]['text'].split('\n'), inside[D.REPORT_FORM_TITLE]['marks']) if m['style'] == 'HEADING_2'] == ['이번 주 실적', '한 일', '문제와 조치', '다음 주 할 일']
      and text.count('그대로  ') == 5 and text.count('올림    ') == 4 and f'folders/{folder[0]["id"]}' in text, (code, text[-900:]))
    count, google.late = len(google.files), 600      # 실물 드라이브는 갓 만든 문서를 폴더로 찾으면 몇 분 늦게 보여 준다
    code, text = lab.run(ref, 'setup', 'drive')
    code2, text2 = lab.run(ref, 'check')
    c('[O30] 올리자마자 한 번 더 쳐도 올린 것 없고 연결 점검도 모두 「있다」(드라이브 검색에 문서가 아직 안 잡혀도)', code == 0 and '올림' not in text and '만듦' not in text and len(google.files) == count
      and code2 == 0 and text2.count(f'있다  「{D.SETUP_PAGE}」 안의') == 8 and '  없다' not in text2, (text[-400:], text2))
    fresh = copy_lab(ref, out / 'o-again' / name)
    code, text = lab.run(fresh, 'setup', 'drive')
    c('[O30] ZIP을 다른 자리에 다시 풀어 적어 둔 id가 없어도 — 이름으로 찾아 두 벌을 만들지 않음', code == 0 and '올림' not in text and len(google.files) == count, text[-500:])
    form = files_of(google, FK.DOC_MIME, D.REPORT_FORM_TITLE)[0]['id']
    del google.files[form]
    code, text = lab.run(ref, 'setup', 'drive')
    c('[O30] 내가 문서 하나를 지우고 다시 치면 — 적어 둔 id에 속지 않고 그 문서만 다시 올림', code == 0 and text.count('올림    ') == 1 and len(files_of(google, FK.DOC_MIME, D.REPORT_FORM_TITLE)) == 1
      and len(google.files) == count, text[-500:])
    google.late = 0

    bad = copy_lab(ref, out / 'o-bad' / name)
    env(bad, relay)
    asked = web.count.get('authorize:google')
    code, text = lab.run(bad, 'setup', '드라이브')
    c('[O31] setup에 모르는 값을 주면 — 쓸 수 있는 것(again · drive)을 알리며 멈춤', code != 0 and 'python run.py setup again' in text and 'python run.py setup drive' in text and 'setup notes' not in text, text[-300:])
    code, text = lab.run(bad, 'upload', 'data/weekly/nothing.csv')
    c('[O31] 없는 파일을 올리면 — 그 자리를 대며 멈춤', code != 0 and 'nothing.csv' in text and '없습니다' in text, text[-200:])
    write(bad / 'data/weekly/scan.pdf', b'%PDF-1.4')
    code, text = lab.run(bad, 'upload', 'data/weekly/scan.pdf')
    c('[O31] 올릴 수 없는 꼴(.pdf) — 올릴 수 있는 꼴을 알리며 멈춤', code != 0 and '.csv' in text and '.xlsx' in text, text[-200:])
    write(bad / 'data/weekly/excel.csv', D.week_csv(NEW_WEEK[2]).encode('cp949'))
    code, text = lab.run(bad, 'upload', 'data/weekly/excel.csv', '엑셀에서 저장한 표')
    kept = files_of(google, FK.SHEET_MIME, '엑셀에서 저장한 표')
    c('[O31] 한국어 엑셀이 저장한 CSV(cp949) — 한글이 깨지지 않고 시트로 올라감', code == 0 and len(kept) == 1 and '생산량' in json.dumps(kept[0], ensure_ascii=False), text[-300:])
    write(bad / 'data/weekly/broken.csv', b'\xff\xfe\x00\x81')
    code, text = lab.run(bad, 'upload', 'data/weekly/broken.csv')
    c('[O31] 글자를 읽을 수 없는 파일 — 무엇으로 저장할지 알리며 멈춤', code != 0 and '글자를 읽지 못했습니다' in text and 'Traceback' not in text, text[-300:])
    code, text = lab.run(bad, 'upload', '../../outside.csv')
    c('[O31] 랩 폴더 밖 파일 — 멈춤', code != 0 and '랩 폴더 안' in text, text[-200:])
    write(bad / D.CONTACTS_FILE, '{"팀장": "teamlead@example.com",\n}')
    code, text = lab.run(bad, *chat_line(REPORT_ASK))
    c('[O31] 연락처 파일이 깨지면 — 그 파일:줄로 멈춤', code != 0 and re.search(r'contacts\.json:\d+ — 연락처 파일이 JSON 꼴이 아닙니다', text), text[-300:])
    write(bad / D.CONTACTS_FILE, D.CONTACTS)
    count = len(google.files)
    (bad / D.MEMOS['last_week'][0]).unlink()
    code, text = lab.run(bad, 'setup', 'drive')
    c('[O31] 올릴 파일이 없어졌으면 — 하나도 올리기 전에 그 자리를 대며 멈춤', code != 0 and D.MEMOS['last_week'][0] in text and len(google.files) == count, text[-300:])
    edit_json(bad / D.DRIVE_SETUP_FILE, lambda v: v.pop('폴더'))
    code, text = lab.run(bad, 'setup', 'drive')
    c('[O31] 드라이브 준비 파일의 꼴이 틀리면 — 그 파일과 꼴을 알리며 멈춤', code != 0 and D.DRIVE_SETUP_FILE in text and '꼴이 맞지 않습니다' in text and len(google.files) == count, text[-300:])
    edit_json(lab.home / '.hyd-course/practice.json', lambda v: v.update({'날짜': '2026-01-01'}))
    (bad / D.mail_file(D.MAILS[2][0])).unlink()
    code, text = lab.run(bad, 'setup')
    c('[O32] 메일 파일이 없어졌으면 — 로그인을 띄우기 전에 그 자리를 대며 멈춤', code != 0 and D.mail_file(D.MAILS[2][0]) in text and web.count.get('authorize:google') == asked, text[-300:])
    edit_json(bad / D.PRACTICE_FILE, lambda v: v['메일'][0].update({'온 때': ['그저께', '18:40']}))
    code, text = lab.run(bad, 'setup')
    c('[O32] 연습 자료 파일의 꼴이 틀리면 — 그 파일과 꼴을 알리며 멈춤', code != 0 and D.PRACTICE_FILE in text and '꼴이 맞지 않습니다' in text, text[-300:])
    edit_json(bad / B.OFFICE_DIR / 'agent.json', lambda v: v.update({'calendars': ['7회차 실습']}))
    code, text = lab.run(bad, *chat_line(BRIEF_ASK))
    c('[O32] 설정의 캘린더 꼴이 틀리면 — 그 자리와 준비 명령을 알리며 멈춤', code != 0 and 'calendars는' in text and 'python run.py setup' in text, text[-300:])
    edit_json(bad / B.OFFICE_DIR / 'agent.json', lambda v: v.pop('calendars'))
    code, text = lab.run(bad, *chat_line(BRIEF_ASK))
    c('[O32] 준비 명령을 치지 않아 캘린더가 없으면 — 지어내지 않고 준비가 안 됐다고 답함', code == 0 and '준비 명령을 먼저' in (office_trace(bad)[0]['final_answer'] or ''), text[-400:])
    (bad / B.CLIENT_FILE).unlink()
    code, text = lab.run(bad, 'login', 'google')
    c('[O32] 구글 앱 신분증 파일이 없으면 — 그 자리와 내 프로젝트에서 할 일을 알리며 멈춤', code != 0 and B.CLIENT_FILE in text and '콘솔' in text, text[-300:])


# ───────────── 가이드(새 틀) — 명령 창 결과가 실제 출력인가 ─────────────
def typed(lab, folder, said, home=None, answers=()):
    """대화를 터미널에서 치듯 — 말을 한 줄씩 넣고(퀴즈면 그 뒤에 답을 한 줄씩) 빈 줄로 끝낸다. 학생 조건의 파이썬은 파이프 입력을 이 PC의 로캘 인코딩으로 읽으니
    그 인코딩으로 넣고, 터미널이 보여 주는 대로 친 글을 「나 >」 · 「답 >」 뒤에 남긴다(파이프로 받은 출력에는 친 말이 찍히지 않는다)."""
    if answers and len(said) != 1:
        raise ValueError('퀴즈 답은 말 하나짜리 대화에만 넣습니다')
    code, text = lab.run(folder, 'chat', stdin=typed_lines(*said, *(x for i, a in enumerate(answers) for x in ([READ, a] if i else [a])), ''), home=home)
    given = {GL.PROMPT: [*said, ''], GL.ANSWER: list(answers)}

    def echo(m):
        rest = given[m.group(0)]
        return m.group(0) + (rest.pop(0) if rest else '') + '\n'
    return code, re.sub('|'.join(re.escape(x) for x in given), echo, text.replace('\r\n', '\n'))


def broken(shown):
    """결과의 「…」 아닌 줄마다 한 글자를 바꾼 판 [(줄 번호, 판)] — 견주기가 그 줄을 실제로 보는지 잰다."""
    lines, out = shown.split('\n'), []
    for i, line in enumerate(lines):
        k = next((j for j, ch in enumerate(line) if ch not in ' …'), None)
        if line != '…' and k is not None:
            out.append((i, '\n'.join(lines[:i] + [line[:k] + '¤' + line[k + 1:]] + lines[i + 1:])))
    return out


class Shots:
    """가이드 명령 창의 결과(session7_lab_guides.SHOWN)를 실제 출력과 견준다 — 가이드 단계 차례대로 친 명령의 출력을 <out>/guide07/에 남긴다."""

    def __init__(self, c, out, pages):
        self.c, self.out, self.pages, self.got, self.seen = c, out / 'guide07', pages, {}, []
        self.out.mkdir(parents=True, exist_ok=True)
        self.keys = {k for page in pages for k in GL.SHOWN_OF[page]}

    def __call__(self, key, code, text, page=None):
        no = len(self.seen) + 1
        (self.out / f'{no:02d}_{key}.txt').write_text(f'(종료 코드 {code})\n' + text, encoding='utf-8')
        if page and Path(page).is_file():        # 대화 뒤 결과 화면도 남긴다(학생 자리에서 읽어 보는 재료)
            shutil.copyfile(page, self.out / f'{no:02d}_{key}_result.html')
        self.seen.append(key)
        self.got[key] = text
        miss = GL.shown_misses(GL.SHOWN[key], text)
        self.c(f'[G7] {key} — 가이드 명령 창의 결과가 실제 출력에 그 차례로 있음', code == 0 and miss is None, f'코드 {code} · 맞지 않는 줄 「{miss}」 · 출력 {text[-700:]}')

    def close(self, files):
        """빠짐없이 견줬는가 · 지은 가이드의 명령 창 결과가 SHOWN과 같은 묶음인가 · 견주기가 정말 재는가(자가시험)."""
        import html as _h
        c, got = self.c, self.got
        c('[G7] 이 랩 가이드의 결과를 하나도 빠짐없이 실제 출력과 견줌', sorted(self.seen) == sorted(self.keys), sorted(self.keys - set(self.seen)))
        outs = [_h.unescape(x) for p in files if p.is_file() for x in re.findall(r'<pre class="out">(.*?)</pre>', p.read_text(encoding='utf-8'), re.S)]
        c(f'[G7] 지은 가이드({" · ".join(p.name for p in files)})의 명령 창 결과가 SHOWN과 같은 묶음(빠진 것 · 남는 것 없음)', all(p.is_file() for p in files)
          and sorted(outs) == sorted(GL.SHOWN[k] for k in self.keys), [p.name for p in files if not p.is_file()] or sorted({GL.SHOWN[k] for k in self.keys} ^ set(outs))[:3])
        # 결과의 줄마다 한 글자를 바꾸면 · 줄인 자리를 지워 붙은 줄로 만들면 · 출력 끝까지라던 결과에서 끝 줄을 빼면 잡아야 한다
        tries = [(k, i, bad) for k in self.keys & set(got) for i, bad in broken(GL.SHOWN[k])]
        caught = [(k, i) for k, i, bad in tries if GL.shown_misses(bad, got[k]) is None]
        c(f'[G7] 자가시험 — 결과의 줄마다 한 글자를 바꾼 판 {len(tries)}개를 다 잡음', tries and not caught, caught[:5])
        chat = next(k for k in self.seen if k in GL.CHATS)
        ends = next(k for k in self.seen if not GL.SHOWN[k].endswith('…'))
        mark = f'{GL.PROMPT}{GL.CHATS[chat][0]}\n'
        glued, short = GL.SHOWN[chat].replace(mark + '…\n', mark, 1), GL.SHOWN[ends].rsplit('\n', 1)[0]
        c('[G7] 자가시험 — 줄인 자리(…)를 지운 판 · 끝 줄을 뺀 판을 잡음', glued != GL.SHOWN[chat] and GL.shown_misses(glued, got[chat]) is not None
          and GL.shown_misses(short, got[ends]) is not None, (glued[:200], short[-120:]))


def quiz_guide(c, built, out, site, relay):
    """7-1 가이드의 명령을 단계 차례대로 친다 — 1회차 노트가 있는 학생."""
    name, shot = B.LABS['quiz']['name'], Shots(c, out, ['quiz'])

    def work(notion, web, lab):
        q = unpack(Path(built) / f'{name}.zip', out / 'g-quiz') / name
        page, ref = q / 'output/result.html', B.quiz_reference()
        env(q, relay)
        shot('q1', *lab.run(q, 'check'))
        shot('q1-login', *lab.run(q, 'login', 'notion'))
        shot('q1-setup', *lab.run(q, 'setup'))
        shot('q1-notes', *lab.run(q, 'setup', 'notes'))
        shot('q2-list', *lab.run(q, 'server-tools', 'notion'))
        apply(q, {k: v for k, v in ref.items() if not k.startswith(B.SKILLS)})
        shot('q2-tools', *lab.run(q, 'tools'))
        shot('q3', *typed(lab, q, GL.CHATS['q3']), page=page)
        apply(q, ref)
        shot('q5', *typed(lab, q, GL.CHATS['q5'], answers=[NOTE[PICKED[0]], part_of(PICKED[1]), '모르겠어요']), page=page)
        code, text = lab.run(q, 'call', 'notion', 'notion-search', f'query={D.WRONG_DB}')
        shot('q5-search', code, text)
        found = json.loads(text.split('돌려준 것:', 1)[1]) if '돌려준 것:' in text else {}
        card = json.loads((q / D.KEYLESS_CARD).read_text(encoding='utf-8'))
        card['parent']['database_id'] = next((r['id'] for r in found.get('results', []) if r['title'] == D.WRONG_DB), None)
        card['pages'][0]['properties'].update({'문제': '에이전트 루프란?', 'date:다시 볼 날:start': D.tomorrow()})
        write(q / D.KEYLESS_CARD, json.dumps(card, ensure_ascii=False, indent=2))
        shot('q5-create', *lab.run(q, 'call', 'notion', 'notion-create-pages', f'@{D.KEYLESS_CARD}'))
        shot('q6', *typed(lab, q, GL.CHATS['q6']), page=page)
    issued = in_world(quiz_world(site, out, 'home-guide', D.SPARE_CARDS), work)
    shot.close([Path(built) / f'{name}_guide.html'])
    return issued


def office_guide(c, built, out, site, relay):
    """7-2 · 7-3 가이드의 명령을 단계 차례대로 친다 — 이 랩만 받아 시작한 학생(노션 로그인부터)."""
    name, shot = B.LABS['office']['name'], Shots(c, out, ['office'])

    def work(google, web, lab):
        r = office_folder(built, out, 'g-office')
        page = r / 'output/result.html'
        env(r, relay)
        shot('o1', *lab.run(r, 'check'))
        shot('o1-login', *lab.run(r, 'login', 'notion'))
        shot('o1-setup', *lab.run(r, 'setup'))
        shot('o3-list', *lab.run(r, 'server-tools', *D.OFFICE_SERVERS))
        connect(r)
        shot('o3-login', *lab.run(r, 'login', 'google'))
        shot('o3-tools', *lab.run(r, 'tools'))
        shot('o3-check', *lab.run(r, 'check'))
        learn(r, MORNING, lambda text: STOPPED.sub('', text))
        shot('o5', *typed(lab, r, GL.CHATS['o5']), page=page)
        learn(r, MORNING)
        shot('o6', *typed(lab, r, GL.CHATS['o6']), page=page)
        shot('o7-setup', *lab.run(r, 'setup', 'drive'))
        shot('o7', *typed(lab, r, GL.CHATS['o7']), page=page)
        learn(r, WEEKLY)
        for key in ('o8', 'o9'):
            shot(key, *typed(lab, r, GL.CHATS[key]), page=page)
        shot('o8-upload', *lab.run(r, 'upload', D.KEYLESS_REPORT, '주간 보고 — 연습'))
        shot('o10-draft', *lab.run(r, 'call', 'gmail', 'create_draft', f'@{D.KEYLESS_DRAFT}'))
    issued = in_world(office_world(site, out), work)
    shot.close([Path(built) / f'{name}_guide.html'])
    return issued


PARTS = {'quiz': {'받기': quiz_start, '풀기': quiz_play, '입력': quiz_inputs, '다른노트': quiz_other_notes, '가이드': quiz_guide},
         'office': {'받기': office_start, '연결': office_connect, '오전': office_morning, '오후': office_afternoon, '이음': office_day, '가져가기': office_take, '입력': office_inputs, '가이드': office_guide}}


def leak_check(c, out, issued):
    secrets = {x for x in issued if len(x) >= 8} | {FAKE_CLIENT['secret']}
    places = [p for p in out.rglob('*') if p.is_file() and not any(x.startswith('home-') for x in p.relative_to(out).parts) and p.name not in ('google_client.json', '.env')]
    leaked = sorted({str(p.relative_to(out)) for p in places if any(s in p.read_text(encoding='utf-8', errors='replace') for s in secrets)})
    c(f'토큰 · 코드 · 클라이언트 비밀({len(secrets)}개)이 랩 폴더 · 출력 · 실행 기록 어디에도 없음(파일 {len(places)}개)', not leaked, leaked)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--lab', choices=list(PARTS), required=True)
    ap.add_argument('--built', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--part', nargs='+', help='돌릴 부분(주지 않으면 모두) — ' + ' / '.join(f'{k}: {", ".join(v)}' for k, v in PARTS.items()))
    a = ap.parse_args()
    wanted = a.part or list(PARTS[a.lab])
    unknown = [x for x in wanted if x not in PARTS[a.lab]]
    if unknown:
        raise SystemExit(f'{a.lab}에 없는 부분: {", ".join(unknown)} — 있는 부분: {", ".join(PARTS[a.lab])}')
    out = a.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}가 이미 있습니다.')
    out.mkdir(parents=True)
    c, issued, seconds = Checks(), set(), {}
    relay = FK.Relay(KEY, MODEL)
    try:
        for part in wanted:
            where, started = out / part, time.time()
            site = where / '_site'
            write(site / 'sitecustomize.py', FK.SITE)
            print(f'{B.LABS[a.lab]["name"]} — {part}', flush=True)
            issued |= PARTS[a.lab][part](c, a.built.resolve(), where, site, relay)
            seconds[part] = round(time.time() - started, 1)
    finally:
        relay.shutdown()
        relay.server_close()
        for env_file in out.rglob('.env'):
            env_file.unlink()
    leak_check(c, out, issued)
    c('가짜 중계가 받은 요청이 모두 키 · 모델 이름이 맞음', not relay.problems, relay.problems)
    failed = [x for x in c.items if not x['ok']]
    import hashlib
    files = {n: hashlib.sha256((HERE.parent / n).read_bytes()).hexdigest()[:12] for n in
             [*B.PIPES.values(), *B.LAB_PIPES[a.lab].values(), 'build_session7_projects.py', 'data_session7.py', 'session7_lab_guides.py']}
    zips = {p.relative_to(a.built).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in sorted(a.built.rglob('*.zip'))}
    (out / '결과.json').write_text(json.dumps({'what': f'7회차 {a.lab} 랩 시험 ①(가짜 LLM · 노션 · 구글)', 'built': str(a.built), 'seconds': seconds,
                                             'files': files, 'zips': zips, 'failed': len(failed), 'passed': len(c.items) - len(failed), 'items': c.items}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n시험 ①: {len(c.items) - len(failed)}/{len(c.items)} 통과 · 초 {seconds} — {out / "결과.json"}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
