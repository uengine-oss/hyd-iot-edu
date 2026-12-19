"""7회차 VS Code 랩의 시험 ①(코딩랩 「녹화 전 시험 넷」의 강사 참조) — LLM · 노션 · 구글 대신 이 PC의 가짜가 답한다(session7_fakes — 돈 · 계정이 들지 않는다).
학생이 받을 ZIP을 그대로 푼 폴더에서, 학생 조건(UTF-8 모드 꺼짐 · 출력은 파이프)으로 돌린다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session7_trials.py \
        --lab <quiz|report|briefing> --built <build_session7_projects.py <그 랩> --dest 폴더> --out <새 폴더>
    랩마다 따로 — 함께 돌려도 된다. 노션 로그인이 쓰는 이 PC의 포트가 셋이라 노션에 로그인하는 시험은 셋까지.

보는 것:
  - 받은 폴더(학생 ZIP) — 빈 자리 · 배관 · 신분증(배포 ZIP에만) · 강사 답이 없음
  - 준비 명령 — 있는 것은 손대지 않고 없는 것만, 중간에 끊겨도 다시 치면 이어서
  - 강사 판(reference/session7_*)과 학생이 고를 법한 다른 판으로 제공 코드가 뜻이 맞는 답을 내나. 참값은 원자료(data_session7)에서 따로 센다
  - 넣을 수 없는 입력에 알림이 맞게 뜨나
  - 가져가기 셋 — 판단 한 줄을 바꾸면 결과가 따라 바뀌나, 처음 보는 같은 꼴 자료에 고치지 않고 도나, .env만 바꿔 도나
  - 키 없이 다시 보기(완성본의 길) — 서버에 닿지 않고 같은 대화를 다시 보이나
  - 출력 · 랩 폴더 어디에도 토큰 · 클라이언트 비밀이 없나
  - 가이드의 명령 창 결과(session7_lab_guides.SHOWN)가 가이드 차례대로 친 실제 출력에 그 차례로 있나, 줄마다 한 글자를 바꾼 판 · 줄인 자리를 지운 판을 잡나
결과: <out>/결과.json(종료 코드 0 = 모두 통과). 띄운 가짜 서버는 끝에 끈다. 시험 폴더의 .env는 끝에 지운다.
"""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import argparse
import csv
import io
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
DRIVE = 'https://www.googleapis.com/auth/drive.file'
DRAFT = 'https://www.googleapis.com/auth/gmail.drafts.create'
OWN_PAGE = '개인 — 이사 준비 체크리스트'      # 학생이 노션에 손으로 만든 페이지(가짜 노션이 미리 둔다 — session7_fakes.NotionData)
NOTE = {name: body for name, _, _, body, _ in D.SPARE_CARDS}      # 주제: 노트에 적은 글 — 그대로 답하면 맞음
PICKED = [x[0] for lv in D.UNDERSTANDING[:2] for x in D.SPARE_CARDS if x[2] == lv]      # 강사 판 스킬이 물을 주제의 차례(설명 못함 → 대충 앎)
PICK_LINE = '복습 대상: 이해도가 설명 못함, 대충 앎인 주제'      # 강사 판 스킬의 그 줄 — 학생이 자기 말로 바꾸는 자리
WORDS_ASK, OTHER_ASK = GL.CHATS['q5'][0], GL.CHATS['q9'][0]      # 흐름 5 · 9단계에서 에이전트에게 하는 말(정본은 흐름 — 가이드 검사가 견준다)
NEW_WEEK = ('data/weekly/2026-12-14_week.csv', '실적 — 12/14~12/18',
            [('2026-12-14', 430, 2), ('2026-12-15', 415, 3), ('2026-12-16', 409, 2), ('2026-12-17', 0, 5), ('2026-12-18', 422, 1)])
NEW_MEMO = ('업무 메모 — 12/14~12/18', '12/14~12/18', ['## 한 일', '- 연말 재고 조사', '## 문제와 조치', '- 12/17 정전으로 생산 멈춤 — 비상 발전기 점검',
                                                     '## 다음 주', '- 정전 보고서 제출'])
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


def runs(t):
    return [r for s in t['steps'] for r in s.get('tool_runs', [])] if t else []


def tools_of(folder):
    p = Path(folder) / 'output/tools.json'
    return [s['function']['name'] for s in json.loads(p.read_text(encoding='utf-8'))] if p.is_file() else []


def log_rows(folder):
    p = Path(folder) / 'output/approvals.csv'
    return list(csv.DictReader(p.open(encoding='utf-8', newline=''))) if p.is_file() else []


def recorded_command(folder, t):
    """그 대화의 마지막 걸음 답 기록에 적힌 명령 — 키 없이 같은 대화를 다시 보일 명령."""
    p = Path(folder) / 'output/model_responses' / f'{t["steps"][-1]["request_key"]}.json'
    return json.loads(p.read_text(encoding='utf-8'))['command']


def said_of(command):
    """답 기록에 적힌 대화 명령(chat "말1" "말2" --agent x) → 그 말들."""
    return [json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"', command)]


def chat_line(*said):
    return ['chat', *said]


# ───────────── 실습 1 — quiz ─────────────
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


def quiz_trials(c, built, out, site, relay):
    notion, web, lab = quiz_world(site, out, 'home-quiz', D.SPARE_CARDS)
    try:
        student = _quiz_start(c, built, out, lab, notion, web)
        ref = _quiz_play(c, out, lab, notion, web, relay, student)
        _quiz_inputs(c, out, lab, notion, relay, ref)
        issued = set(web.issued)
    finally:
        web.shutdown()
        web.server_close()
    for trial in (_quiz_no_notes, _quiz_own_words):
        issued |= trial(c, built, out, site, relay, ref)
    return {}, issued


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
    c('[Q4] 노트에 적어 둔 주제가 몇 장뿐인 학생 — setup notes가 연습용 노트를 다른 이름으로 하나 더 만들고(주제 여섯 장) 내 노트는 한 글자도 바뀌지 않음', code == 0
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
    code, text = lab.run(trash, 'setup')
    tops = [p for p in notion.pages.values() if p['title'] == D.SETUP_PAGE and not p.get('trashed')]
    c('[Q4] 기억한 「7회차 실습」이 휴지통에 있으면 — 휴지통이라고 알리고 새 페이지와 오답 노트를 만듦(휴지통의 페이지에 만들지 않음)', code == 0 and '휴지통에 있습니다' in text
      and len(tops) == 1 and tops[0]['id'] != top['id'] and any(k['title'] == D.WRONG_DB for k in notion.kids(tops[0]['id'])), text[-500:])
    return student


def _quiz_play(c, out, lab, notion, web, relay, student):
    """강사 판으로 4 → 7 → 8단계 — 정리 · 이해도 표 · 퀴즈 · 시간 초과 · 오답 노트 · 오답부터 다시 · 키 없이 다시 보기 · 판단 한 줄."""
    name = B.LABS['quiz']['name']
    settings = json.loads((student / B.QUIZ_DIR / 'agent.json').read_text(encoding='utf-8'))
    ref = copy_lab(student, out / 'q-ref' / name)
    reference = B.quiz_reference()
    apply(ref, {k: v for k, v in reference.items() if not k.startswith(B.SKILLS)})
    env(ref, relay)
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
    code, text = lab.run(ref, *chat_line('내 학습 노트 내용을 주제마다 정리해 줘', WORDS_ASK, OTHER_ASK))
    t = trace_of(ref, 'chat--quiz_agent')
    answers = [x['answer'] for x in (t or {}).get('turns', [])] + [''] * 3
    c('[Q7] 스킬 없이 「내 학습 노트 내용을 주제마다 정리해 줘」 — 찾기 → 가져오기 → 카드 목록 읽기로 노트를 읽고 정리, 노션에 쓴 것 없음', code == 0
      and [r['tool'] for r in runs(t)][:3] == ['notion-search', 'notion-fetch', 'notion-query-data-sources'] and '스킬' in answers[0] and len(notion.writes) == w0, (code, text[-700:]))
    few = copy_lab(ref, out / 'q-few' / name)
    env(few, relay)
    edit_json(few / B.QUIZ_DIR / 'agent.json', lambda v: v['mcp_servers']['notion']['enabled_tools'].remove('notion-query-data-sources'))
    code, text = lab.run(few, *chat_line('내 학습 노트 내용을 주제마다 정리해 줘'))
    c('[Q7] 카드 목록을 읽는 도구가 허용 목록에서 빠지면 — 노트를 열어도 칸의 짜임만 보여 카드를 읽지 못함(가이드 3단계 확인 줄이 이 이름을 짚는다)', code == 0
      and '카드를 볼 수 없습니다' in text and 'notion-query-data-sources' in json.dumps(GL.steps_of('quiz')[2]['tip'], ensure_ascii=False), text[-400:])
    levels = [x[2] for x in D.SPARE_CARDS]
    c('[Q7] 이해도 말을 물으면 — 노트에 적힌 말과 말마다의 주제 수가 노트와 같음', all(f'| {w} | {levels.count(w)} |' in answers[1] for w in set(levels)), answers[1])
    c('[Q7] 다른 페이지 제목을 찾아 달라면 — 실습과 상관없는 내 페이지까지 닿음', OWN_PAGE in answers[2] and D.NOTES_PAGE not in answers[2], answers[2])

    # ── 6 · 7단계(퀴즈 스킬, 날짜 프로그램 없음) ──
    apply(ref, {k: v for k, v in reference.items() if k.startswith(B.SKILLS) and not k.endswith('.py')})
    code, text = lab.run(ref, *chat_line('다섯 문제 복습하자', '트랜스포머가 뭐야?'),
                         stdin=typed_lines(NOTE[PICKED[0]], part_of(PICKED[1]), '잘 모르겠음', '', '모르겠다', NOTE[PICKED[4]]))
    t = trace_of(ref, 'chat--quiz_agent')
    turns, quiz = (t or {}).get('turns', []), asked_of(t)
    c('[Q8] 「다섯 문제 복습하자」 — 스킬을 펼치고, 스킬의 「복습 대상」에 맞는 주제만 골라 한 문제씩 다섯 번 물음', code == 0 and len(turns) == 2
      and runs(t)[0]['tool'] == 'open_skill' and [q for q, _, _ in quiz] == [question_of(x) for x in PICKED], (code, quiz, text[-900:]))
    c('[Q8] 문제 · 답 · 채점이 한 번씩만 보임 — 걸음 줄로 되풀이하지 않음(다른 도구의 걸음 줄은 그대로)', 'ask_quiz —' not in text and text.count(question_of(PICKED[1])) == 1 and 'notion-search —' in text, text[:1500])
    graded = [f.split('.')[0] for _, f, _ in quiz[1:]]
    c('[Q8] 답마다 노트와 견준 채점 · 바른 답 · 노트 자리를 다음 문제보다 먼저 보임(맞음 · 모호함 · 틀림), 빈 줄은 넘기지 않고 답을 다시 받음', graded == ['맞음', '모호함', '틀림', '틀림']
      and quiz[0][1] == '' and quiz[3][2] == '모르겠다' and text.count('빈 줄입니다') == 1 and text.count('채점하고 있습니다') == 5 and all(NOTE[x] in f and '노트 자리' in f for x, (_, f, _) in zip(PICKED, quiz[1:]))
      and -1 < text.find('  │ 모호함.') < text.find('[문제 3/5 · 60초]'), (quiz, text[-900:]))
    c('[Q8] 문제에는 정답이 함께 나오지 않음', quiz and not any(part_of(x) in q for x, (q, _, _) in zip(PICKED, quiz)), quiz)
    c('[Q8] 다 풀면 몇 문제를 맞혔는지로 끝남 · 노트에 없는 것을 물으면 없다고 함 · 프로그램이 없는 판은 오답 노트에 적지 않음', len(turns) == 2
      and '5문제 가운데 2문제를 맞혔습니다' in turns[0]['answer'] and '노트에 없습니다' in turns[1]['answer'] and len(notion.writes) == w0, turns)
    steps = turns[0]['steps'][1] - turns[0]['steps'][0] + 1 if turns else 0
    c(f'[Q14] 받은 설정의 걸음 한도는 강사 판이 다섯 문제에 쓴 걸음({steps})보다 넉넉함', steps and settings['max_turns'] >= 1.5 * steps, (settings['max_turns'], steps))
    late = _late(lab, copy_lab(ref, out / 'q-late' / name), relay)
    c('[Q8] 문제마다 정한 시간이 지나면 — 「시간 초과」가 되고, Enter를 친 뒤에야 다음 문제가 나오며, 늦게 친 줄은 다음 문제의 답으로 섞이지 않음', late['code'] == 0
      and [a for _, _, a in late['quiz']] == [NOTE[PICKED[0]], '시간 초과', NOTE[PICKED[2]]] and late['waited'] >= 4.5 and not late['early']
      and late['quiz'][2][1].startswith('시간 초과') and '3문제 가운데 2문제' in late['text'], late)

    # ── 강사 마지막 판(8단계 — 날짜 프로그램 · 오답 노트) ──
    apply(ref, reference)
    today = date.today().isoformat()
    code, text = lab.run(ref, *chat_line('세 문제 복습하자'), stdin=typed_lines(part_of(PICKED[0]), NOTE[PICKED[1]], '모르겠다'))
    t = trace_of(ref, 'chat--quiz_agent')
    made = wrong_cards(notion)
    links = {x: notion.url(next(p['id'] for p in notion.pages.values() if p['title'] == x)) for x in PICKED}
    good = [dict(p['props']) for p in made]
    c('[Q9] 틀렸거나 모호한 문제마다 오답 노트에 카드가 묻지 않고 바로 — 문제 · 결과 · 내 답 · 바른 답 · 해설 · 노트 링크 · 다시 볼 날(오늘 + 1일 — 참값은 시험이 따로 셈)', code == 0
      and '실행할까요' not in text and not (ref / 'output/approvals.csv').exists() and [p.get('문제') for p in good] == [question_of(PICKED[0]), question_of(PICKED[2])]
      and [p.get('결과') for p in good] == ['모호함', '틀림'] and [p.get('내 답') for p in good] == [part_of(PICKED[0]), '모르겠다']
      and [p.get('바른 답') for p in good] == [NOTE[PICKED[0]], NOTE[PICKED[2]]] and all(p.get('해설') for p in good)
      and [p.get('노트') for p in good] == [links[PICKED[0]], links[PICKED[2]]] and all(p.get('다시 볼 날') == D.tomorrow() and not p.get('맞힌 날') for p in good), (code, text[-900:], good))
    order = [r['tool'] for r in runs(t)]
    c('[Q9] 실행 기록 — 날짜를 프로그램이 셈한 걸음이 문제를 내기 앞에, 카드를 만든 걸음이 끝에', 'run_skill_script' in order
      and order.index('run_skill_script') < order.index('ask_quiz') and order[-1] == 'notion-create-pages', order)
    c('[Q9] 학습 노트 본문은 한 글자도 바뀌지 않음(쓴 것은 오답 노트 카드 둘뿐)', [w[0] for w in notion.writes[w0:]] == ['create', 'create']
      and all(notion.pages[k]['content'] == v for k, v in before.items() if k in notion.pages), notion.writes[w0:])
    before_ = sorted(p.name for p in (ref / 'output/trace/earlier').glob('chat--quiz_agent--*.json'))
    c('[Q9] 새 대화를 열어도 앞 대화의 실행 기록이 남음(output/trace/earlier)', len(before_) == 2 and before_[0] == 'chat--quiz_agent--01.json', before_)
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

    # 오답부터 다시 — 카드의 다시 볼 날을 오늘로 바꾸면(흐름 8단계) 그 문제부터 나오고, 맞히면 맞힌 날, 또 틀리면 다시 볼 날이 하루 뒤로
    for p in made:
        p['props']['다시 볼 날'] = today
    count = len(wrong_cards(notion))
    code, text = lab.run(ref, *chat_line('세 문제 복습하자'), stdin=typed_lines(NOTE[PICKED[0]], '아직 모르겠음', NOTE[PICKED[0]]))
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
    code, text = lab.run(one, *chat_line('다섯 문제 복습하자'), stdin=typed_lines(NOTE['지식 자산화']))
    quiz = asked_of(trace_of(one, 'chat--quiz_agent'))
    c('[Q13] 판단 한 줄(복습 대상)을 바꾸면 묻는 주제가 따라 바뀌고, 노트가 모자라면 있는 만큼만 냄', code == 0 and [q for q, _, _ in quiz] == [question_of('지식 자산화')], (code, quiz))
    write(p, p.read_text(encoding='utf-8').replace('복습 대상: 이해도가 설명 가능인 주제', '복습 대상: 결정표, 스키마'))
    code, text = lab.run(one, *chat_line('다섯 문제 복습하자'), stdin=typed_lines(NOTE['결정표'], NOTE['스키마']))
    quiz = asked_of(trace_of(one, 'chat--quiz_agent'))
    c('[Q13] 이해도 칸이 없는 학생 — 같은 줄에 주제 이름을 적으면 그 주제만 물음', code == 0 and [q for q, _, _ in quiz] == [question_of('결정표'), question_of('스키마')], (code, quiz))
    p = one / B.SKILLS / 'note-quiz/next_review.py'
    write(p, p.read_text(encoding='utf-8').replace('DAYS = 1', 'DAYS = 3'))
    code, text = lab.run(one, *chat_line('한 문제 복습하자'), stdin=typed_lines('모름'))
    c('[Q13] 판단 한 줄(DAYS = 1 → 3)을 바꾸면 카드의 다시 볼 날이 오늘 + 3일로', code == 0
      and wrong_cards(notion)[-1]['props'].get('다시 볼 날') == (date.today() + timedelta(days=3)).isoformat(), (code, wrong_cards(notion)[-1]['props']))
    return ref


def _quiz_inputs(c, out, lab, notion, relay, ref):
    """걸음 한도 · 키 없이 직접 해 보기 · .env만 바꾸기 · 넣을 수 없는 입력."""
    name = B.LABS['quiz']['name']
    reference = B.quiz_reference()
    short = copy_lab(ref, out / 'q-short' / name)
    env(short, relay)
    edit_json(short / B.QUIZ_DIR / 'agent.json', lambda v: v.update({'max_turns': 2}))
    code, text = lab.run(short, *chat_line('다섯 문제 복습하자'))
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
        code, text = lab.run(other, *chat_line('내 학습 노트 내용을 주제마다 정리해 줘'))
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
    code, text = lab.run(bad, *chat_line('다섯 문제 복습하자'))
    c('[Q17] 지시가 비어 있으면 — 대화를 시작하지 않고 지시를 먼저 쓰라고 함', code != 0 and '지시가 아직 없습니다' in text, text[-300:])
    write(bad / B.QUIZ_DIR / 'instructions.md', reference[f'{B.QUIZ_DIR}/instructions.md'])
    code, text = lab.run(bad, *chat_line('다섯 문제 복습하자'), home=out / 'home-empty2')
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
    run = subprocess.Popen([STUDENT_PYTHON, 'run.py', *chat_line('세 문제 복습하자'), '--no-open'], cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, env=e)
    seen, got_all = [], threading.Event()

    def read():
        while chunk := run.stdout.read1(4096):
            seen.append(chunk)
        got_all.set()
    threading.Thread(target=read, daemon=True).start()

    def text():
        return b''.join(seen).decode('utf-8', 'replace')

    def wait_for(mark, limit=60):
        started = time.monotonic()
        while mark not in text():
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
        asked = wait_for('[문제 2/3')
        waited = wait_for('시간 초과 — 5초가 지났습니다') - asked
        time.sleep(1.5)
        early = '[문제 3/3' in text()                                                # Enter를 치기 앞에 다음 문제가 나와 있으면 치던 글과 섞인다
        answer('늦게 친 답')
        wait_for('[문제 3/3')
        answer(NOTE[PICKED[2]])
        got_all.wait(60)
        code = run.wait(30)
    except RuntimeError as exc:          # 기다린 글이 나오지 않으면 그 칸의 실패로 남긴다(시험 전체를 멈추지 않는다)
        return dict(code=-1, text=str(exc), quiz=[('', '', '')] * 3, waited=0.0, early=False)
    finally:
        run.kill()
    return dict(code=code, text=text()[-900:], quiz=asked_of(trace_of(folder, 'chat--quiz_agent')), waited=waited, early=early)


def _quiz_no_notes(c, built, out, site, relay, ref):
    """1회차 노트를 만들지 않은 학생 — 준비 명령이 앞 회차 주제 여섯 장을 채운 「내 학습 노트」를 만들어 주고, 중간에 끊겨도 다시 치면 이어 만든다."""
    name = B.LABS['quiz']['name']
    notion, web, lab = quiz_world(site, out, 'home-no-notes', None)
    try:
        folder = unpack(Path(built) / f'{name}.zip', out / 'q-no-notes') / name
        lab.run(folder, 'login', 'notion')
        code, text = lab.run(folder, 'check')
        c('[Q20] 1회차 노트가 없는 학생의 연결 점검 — 「없다」와 준비 명령이 만들어 준다는 안내', code == 0 and f'없다  노션 「{D.NOTES_PAGE}」 — python run.py setup이 연습용으로' in text, text)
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
        play = copy_lab(ref, out / 'q-no-notes-play' / name)
        env(play, relay)
        code, text = lab.run(play, *chat_line('두 문제 복습하자'), stdin=typed_lines(NOTE[PICKED[0]], '모름'))
        quiz = asked_of(trace_of(play, 'chat--quiz_agent'))
        c('[Q20] 만들어 준 노트로 퀴즈가 그대로 돎 — 문제 둘 · 틀린 하나가 오답 노트에', code == 0 and [q for q, _, _ in quiz] == [question_of(x) for x in PICKED[:2]]
          and [p['props'].get('문제') for p in wrong_cards(notion)] == [question_of(PICKED[1])], (code, quiz, text[-500:]))
        return set(web.issued)
    finally:
        web.shutdown()
        web.server_close()


def _quiz_own_words(c, built, out, site, relay, ref):
    """이해도 말을 자기 말로 바꿔 적은 학생 · 다른 주제의 노트 — 스킬의 한 줄만 내 말로 바꾸면 고치지 않고 돈다. 스킬 · 프로그램 이름과 허용 목록의 꼴이 달라도 같다."""
    name, issued = B.LABS['quiz']['name'], set()
    body = B.quiz_reference()[f'{B.SKILLS}/note-quiz/SKILL.md']
    dropped = ['notion-delete-pages', 'notion-delete-databases', 'notion-delete-comment']
    for kind, notes, picked, label in (
            ('own', D.STUDENT_CARDS, D.STUDENT_WORDS[:2], '[Q12] 이해도를 자기 말(헷갈림 · 어느 정도 앎 · 다 앎)로 적은 학생'),
            ('fresh', OTHER_NOTES, D.UNDERSTANDING[:2], '[Q18] 처음 보는 노트(다른 주제)')):
        notion, web, lab = quiz_world(site, out, f'home-{kind}', notes)
        try:
            folder = copy_lab(ref, out / f'q-{kind}' / name)
            env(folder, relay)
            shutil.rmtree(folder / B.SKILLS)
            write(folder / B.SKILLS / 'review-quiz/SKILL.md', body.replace('name: note-quiz', 'name: review-quiz').replace('next_review.py', 'review_date.py')
                  .replace(PICK_LINE, f'복습 대상: 이해도가 {", ".join(picked)}인 주제'))
            write(folder / B.SKILLS / 'review-quiz/review_date.py', 'import datetime, json\nd = datetime.date.today()\n'
                  'print(json.dumps({"오늘": str(d), "다시 볼 날": str(d + datetime.timedelta(days=1))}, ensure_ascii=False))\n')
            edit_json(folder / B.QUIZ_DIR / 'agent.json', lambda v: v['mcp_servers']['notion'].update({'disabled_tools': dropped}) or v['mcp_servers']['notion'].pop('enabled_tools'))
            lab.run(folder, 'login', 'notion')
            lab.run(folder, 'setup')
            if kind == 'own':
                code, text = lab.run(folder, 'tools')
                c('[Q12] 다른 판 — 넣을 것 대신 뺄 것(지우기 셋)만 적어 나머지를 다 넣은 판도 그대로 도구 목록이 됨', code == 0
                  and sorted(tools_of(folder)) == sorted(['open_skill', 'run_skill_script', 'ask_quiz', *(x['name'] for x in FK.NOTION_TOOLS if x['name'] not in dropped)]), tools_of(folder))
            code, text = lab.run(folder, *chat_line(WORDS_ASK, '두 문제 복습하자'), stdin=typed_lines('모름', '모름'))
            t = trace_of(folder, 'chat--quiz_agent')
            want = [question_of(x[0]) for lv in picked for x in notes if x[2] == lv][:2]
            table = t['turns'][0]['answer'] if t and t.get('turns') else ''
            cards = wrong_cards(notion)
            c(f'{label} — 노트의 말이 표로 나오고, 스킬의 「복습 대상」 한 줄에 적은 말의 주제만 물어 오답 노트에(스킬 · 프로그램 이름이 달라도 다시 볼 날 = 오늘 + 1일)', code == 0
              and all(f'| {lv} |' in table for lv in {x[2] for x in notes}) and len(want) == 2 and [q for q, _, _ in asked_of(t)] == want
              and [x['props'].get('문제') for x in cards] == want and all(x['props'].get('다시 볼 날') == D.tomorrow() for x in cards), (code, table, asked_of(t), text[-500:]))
            issued |= web.issued
        finally:
            web.shutdown()
            web.server_close()
    return issued


# ───────────── 실습 2 — report ─────────────
def google_world(site, out, home, notes=None):
    google = FK.GoogleData()
    web = FK.Web(FK.NotionData(notes), google, FAKE_CLIENT)
    return google, web, Lab(site, web, out / home)


def fake_client(folder):
    """시험은 가짜 신분증으로 한다(실제 값은 시험 폴더에 두지 않는다)."""
    write(folder / B.CLIENT_FILE, json.dumps({'installed': {'client_id': FAKE_CLIENT['id'], 'client_secret': FAKE_CLIENT['secret']}}))


def files_of(google, mime, title=None, parent=None):
    return [f for f in google.files.values() if f['app'] and f['mimeType'] == mime and (title is None or f['title'] == title) and (parent is None or f['parentId'] == parent)]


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
    c('[R1] 배포 ZIP = 저장소 쪽 ZIP + 구글 앱 신분증 한 항목(값 둘이 다 듦), 다른 항목은 바이트까지 같음', added == [f'{name}/{B.CLIENT_FILE}'] and len(real) == 2
      and all(rb[n] == ra[n] for n in ra), added)
    c('[R1] 저장소 쪽 ZIP · 랩 폴더 · 가이드에 신분증 값이 한 글자도 없음', not any(v in d for v in real for d in ra.values())
      and not any(v in p.read_bytes() for v in real for p in [*(Path(built) / name).rglob('*'), *Path(built).glob(f'{name}*.html')] if p.is_file()), '')
    labelled = [('구글 앱 신분증', v) for v in real]
    hits_repo = scan.scan(repo_zip.name, repo_zip.read_bytes(), labelled) + scan.scan(repo_zip.name, repo_zip.read_bytes(), [])
    hits_dist = scan.scan(dist_zip.name, dist_zip.read_bytes(), [])
    c('[R1] 키 검사(workspace/secret_scan.py) — 저장소 쪽 ZIP은 0(값을 주어도), 배포 ZIP은 값 없이도 구글 비밀 꼴(GOCSPX-)로 걸림', hits_repo == 0 and hits_dist >= 1,
      (hits_repo, hits_dist))
    return dist_zip


def report_trials(c, built, out, site, relay):
    google, web, lab = google_world(site, out, 'home-report')
    try:
        name = B.LABS['report']['name']
        student = unpack(zip_trials(c, built, name), out / 'r-student') / name
        fake_client(student)
        _report_start(c, out, lab, google, web, student)
        ref = _report_play(c, out, lab, google, web, relay, student)
        _report_inputs(c, out, lab, google, relay, ref)
        return {}, set(web.issued)
    finally:
        web.shutdown()
        web.server_close()


def _report_start(c, out, lab, google, web, student):
    """연결 점검 · 범위 고르기 · 로그인 · 준비 명령(내 드라이브에 재료 올리기)."""
    code, text = lab.run(student, 'check')
    c('[R2] 연결 점검(로그인 전) — 구글 앱 신분증 「있다」 · 범위 · 로그인 「없다」, 드라이브 준비물은 로그인 뒤에 본다고 알림, 노션은 나오지 않음', code == 0 and '있다  구글 앱 신분증' in text
      and '없다  구글 로그인 범위' in text and '없다  구글 로그인' in text and '드라이브 준비물 — 구글에 로그인한 뒤' in text and '노션' not in text, text)
    asked = web.count.get('authorize:google', 0)
    code, text = lab.run(student, 'login', 'google')
    c('[R3] 범위를 고르지 않고 login google — 브라우저를 띄우기 전에 멈추고 그 파일(app/features/google_login.json)을 짚음', code != 0 and 'google_login.json' in text
      and '비어 있습니다' in text and web.count.get('authorize:google', 0) == asked, text[-300:])
    edit_json(student / D.GOOGLE_LOGIN_FILE, lambda v: v.update({'scopes': 'drive.file'}))
    code, text = lab.run(student, 'login', 'google')
    c('[R3] 범위가 목록이 아니면 — 꼴을 알리며 멈춤', code != 0 and '목록' in text, text[-300:])
    edit_json(student / D.GOOGLE_LOGIN_FILE, lambda v: v.update({'scopes': ['drive.file']}))
    code, text = lab.run(student, 'login', 'google')
    c('[R3] 범위를 짧은 이름(drive.file)으로 적으면 — 브라우저를 띄우기 전에 그 파일:줄과 주소 꼴을 알리며 멈춤', code != 0
      and re.search(r'google_login\.json:\d+ — 범위 「drive\.file」는 주소 꼴로', text) and web.count.get('authorize:google', 0) == asked, text[-300:])
    write(student / D.GOOGLE_LOGIN_FILE, B.report_reference()[D.GOOGLE_LOGIN_FILE])
    web.unticked = {DRAFT}
    code, text = lab.run(student, 'login', 'google')
    code2, text2 = lab.run(student, 'check')
    web.unticked = set()
    c('[R4] 동의 화면에서 줄 하나를 고르지 않았으면 — 로그인이 무엇이 빠졌고 다시 로그인하라고 알리고, 연결 점검도 「있다」로 지나치지 않음', code == 0
      and '고르지 않은 줄이 있습니다: gmail.drafts.create' in text and 'python run.py login google을 다시 치고' in text and '없다  구글 로그인 — 동의 화면에서 고르지 않은 줄이' in text2, (text[-500:], text2))
    code, text = lab.run(student, 'login', 'notion')
    code2, text2 = lab.run(student, 'login')
    c('[R4] 이 랩이 쓰지 않는 서비스로는 로그인하지 않고(있는 서비스를 알림), login 목록에도 나오지 않음', code != 0 and '이 랩은 노션에 로그인하지 않습니다' in text
      and code2 == 0 and 'google' in text2 and 'notion' not in text2, (text[-300:], text2))
    code, text = lab.run(student, 'login', 'google')
    c('[R4] 범위 둘로 login google — 미리 받은 클라이언트(비밀은 토큰 요청에만) · 청한 범위 그대로 · 「허용된 범위: drive.file · gmail.drafts.create」', code == 0
      and '구글에 로그인했습니다' in text and 'drive.file · gmail.drafts.create' in text and web.asked_scopes[-1] == ('google', f'{DRIVE} {DRAFT}') and not web.problems,
      (code, text[-500:], web.problems))
    google.off = {'drive'}
    code, text = lab.run(student, 'setup')
    c('[R5] 앱을 만든 쪽이 드라이브 기능(API)을 켜지 않았으면 — 영어 글 대신 무엇이 꺼졌고 어디서 켜는지(주소)로 알리며 멈춤', code != 0 and '기능(API)이 꺼져 있습니다' in text
      and 'https://console.developers.google.com/apis/api/drivemcp.googleapis.com/overview?project=1234567 에서' in text and 'has not been used' not in text, text[-500:])
    google.off = set()
    web.fail_once = {('create_file', D.MEMOS['this_week'][1])}
    code, text = lab.run(student, 'setup')
    c('[R6] 준비 명령이 올리다 구글 503을 만나면 — 멈추고 다시 치면 남은 것만 올린다고 알림', code != 0 and '남은 것만 이어서 올립니다' in text and len(files_of(google, FK.SHEET_MIME)) == 4
      and not files_of(google, FK.DOC_MIME), text[-500:])
    code, text = lab.run(student, 'setup')
    folder = files_of(google, FK.FOLDER_MIME, D.SETUP_PAGE)
    inside = {f['title']: f for f in google.files.values() if folder and f['parentId'] == folder[0]['id']}
    sheets = {t: [[str(x) for x in r] for r in [D.COLUMNS, *rows]] for _, t, rows in D.WEEKS.values()}
    docs = {D.MEMOS[k][1]: D.memo_text(k) for k in D.MEMOS} | {D.REPORT_FORM_TITLE: D.REPORT_FORM}
    c('[R6] 다시 치면 — 내 드라이브의 「7회차 실습」 폴더 하나 안에 주마다의 실적 시트 · 업무 메모 문서 · 양식이 원자료 그대로, 있던 시트는 그대로', code == 0 and len(folder) == 1
      and sorted(inside) == sorted([*sheets, *docs]) and all(inside[t]['rows'] == rows for t, rows in sheets.items()) and all(inside[t]['text'] == x for t, x in docs.items())
      and text.count('그대로  ') == 5 and text.count('올림    ') == 4 and f'folders/{folder[0]["id"]}' in text, (code, text[-900:]))
    count, google.late = len(google.files), 600      # 실물 드라이브는 갓 만든 문서를 폴더로 찾으면 몇 분 늦게 보여 준다
    code, text = lab.run(student, 'setup')
    c('[R6] 올리자마자 한 번 더 쳐도 올린 것 없음(드라이브 검색에 문서가 아직 안 잡혀도 다 「그대로」)', code == 0 and '올림' not in text and '만듦' not in text and len(google.files) == count, text[-400:])
    code, text = lab.run(student, 'check')
    c('[R6] 올리자마자 연결 점검 — 폴더와 그 안의 여덟 파일이 「있다」', code == 0 and text.count(f'있다  「{D.SETUP_PAGE}」 안의') == 8 and f'있다  내 드라이브의 「{D.SETUP_PAGE}」 폴더' in text
      and '없다  「' not in text, text)
    fresh = copy_lab(student, out / 'r-again' / B.LABS['report']['name'])
    shutil.rmtree(fresh / 'output', ignore_errors=True)
    code, text = lab.run(fresh, 'setup')
    c('[R6] ZIP을 다른 자리에 다시 풀어 적어 둔 id가 없어도 — 이름으로 찾아 두 벌을 만들지 않음', code == 0 and '올림' not in text and len(google.files) == count, text[-500:])
    form = files_of(google, FK.DOC_MIME, D.REPORT_FORM_TITLE)[0]['id']
    del google.files[form]
    code, text = lab.run(student, 'setup')
    c('[R6] 내가 문서 하나를 지우고 다시 치면 — 적어 둔 id에 속지 않고 그 문서만 다시 올림', code == 0 and text.count('올림    ') == 1 and len(files_of(google, FK.DOC_MIME, D.REPORT_FORM_TITLE)) == 1
      and len(google.files) == count, text[-500:])
    google.late = 0
    for server in D.GOOGLE_SERVERS:
        code, text = lab.run(student, 'server-tools', server)
    c('[R7] server-tools gmail — 지메일 서버가 내놓는 목록에는 초안 · 보내기 · 답장 · 전달이 다 있음(네 서버 목록이 output/server_tools/에)', code == 0
      and all(x in text for x in ('create_draft', 'send_message', 'reply', 'forward'))
      and {p.stem for p in (student / 'output/server_tools').glob('*.json')} == set(D.GOOGLE_SERVERS), text[-300:])


def report_seq(folder):
    t = trace_of(folder, 'chat--report_agent')
    return t, [r['tool'] for r in runs(t)]


def calcs_of(t):
    """그 실행에서 셈 프로그램이 찍은 JSON — 되물음(오류)으로 끝난 부름은 뺀다."""
    return [json.loads(r['result']['stdout']) for r in runs(t) if r['tool'] == 'run_skill_script' and isinstance(r['result'], dict) and r['result'].get('exit_code') == 0]


def _report_play(c, out, lab, google, web, relay, student):
    """강사 판으로 5 → 7 → 8 → 9단계."""
    name = B.LABS['report']['name']
    reference = B.report_reference()
    ref = copy_lab(student, out / 'r-ref' / name, keep_output=False)
    apply(ref, {k: v for k, v in reference.items() if not k.startswith(B.SKILLS)})
    env(ref, relay)
    code, text = lab.run(ref, 'tools')
    got = set(tools_of(ref))
    work = {t for v in json.loads(reference[f'{B.REPORT_DIR}/agent.json'])['mcp_servers'].values() for t in v['enabled_tools']}
    banned = {'trash_file', 'share_file', 'request_access', 'send_message', 'reply', 'forward', 'trash_message', 'update_draft', 'copy_file', 'get_message', 'search_threads',
              'batch_clear_values'}
    c('[R8] 강사 판 도구 목록 — 시트 읽기 · 그래프 · 문서 읽기 · 드라이브 찾기 · 문서 만들고 쓰기 · 메일 초안이 쓰기까지 다 듦, 지우기 · 공유 · 보내기 · 답장 · 전달과 이 일에 쓰지 않는 도구는 없음',
      code == 0 and got == work and {'get_values', 'update_spreadsheet', 'search_files', 'create_file', 'read_doc', 'update_doc', 'create_draft'} <= got and not got & banned, sorted(got))

    # ── 5단계(스킬 없이 맡기고 고쳐 줌) ──
    code, text = lab.run(ref, *chat_line(GL.REPORT_FIRST, *GL.REPORT_FIXES))
    t, seq = report_seq(ref)
    week_file, week_title, week_rows = D.WEEKS['this_week']
    sheet = files_of(google, FK.SHEET_MIME, week_title)[0]
    c('[R9] 스킬 없이 — 처음 맡긴 말에 「주간 보고」 폴더와 문서가 생기고, 고쳐 준 말이 그래프 · 초안까지 같은 대화에서 이어짐', code == 0 and len(t['turns']) == 1 + len(GL.REPORT_FIXES)
      and 'open_skill' not in seq and len(files_of(google, FK.FOLDER_MIME, '주간 보고')) == 1 and len(sheet['charts']) == 1 and len(google.drafts) == 1 and not google.sent, (code, seq, text[-600:]))
    first_doc = len([f for f in files_of(google, FK.DOC_MIME) if f['title'].startswith('주간 보고 — ')])
    sheet['charts'].clear()
    google.drafts.clear()

    # ── 7단계(명세 · 스킬 · 셈 프로그램) ──
    apply(ref, reference)
    code, text = lab.run(ref, *chat_line(GL.CHATS['r7'][0]))
    t, seq = report_seq(ref)
    final_7, command_7 = t['final_answer'], recorded_command(ref, t)
    keyless = copy_lab(ref, out / 'r-keyless' / name, keep_output=True)      # 녹화한 판 그대로 — 같은 말을 또 돌리면 그 걸음의 결과 기록이 바뀐다
    shutil.rmtree(keyless / 'output/trace')
    folder = files_of(google, FK.FOLDER_MIME, '주간 보고')
    docs = [f for f in files_of(google, FK.DOC_MIME) if f['title'].startswith('주간 보고 — 2026-12-07')]
    doc = docs[-1] if len(docs) > first_doc else None
    last_file, last_title, last_rows = D.WEEKS['last_week']
    truth, against = D.truth(week_rows), D.against(week_rows, last_rows)
    calc = (calcs_of(t) or [{}])[-1].get('칸', {})
    c('[R10] 「이번 주 보고서 써 줘」 — 스킬 → 두 주의 시트 → 메모 문서 → 셈 프로그램 → 그래프 → 폴더 → 문서 → 메일 초안', code == 0
      and seq == ['open_skill', 'search_files', 'get_values', 'get_values', 'search_files', 'read_doc', 'run_skill_script', 'run_skill_script', 'get_spreadsheet', 'update_spreadsheet',
                  'search_files', 'create_file', 'update_doc', 'create_draft'], (seq, text[-500:]))
    scripts = [r for r in runs(t) if r['tool'] == 'run_skill_script']
    c('[R10] 시트 둘을 읽고 도구 이름만 넣어 셈을 부르면 고르지 않고 되묻고, 두 시트의 id를 적으면 받은 값 그대로 함께 넘어감(LLM이 숫자를 옮겨 적지 않음)', len(scripts) == 2
      and 'input_match' in str(scripts[0]['result'].get('error', '')) and len(scripts[1]['arguments'].get('input_match', [])) == 2
      and not re.search(r'\d{3}', json.dumps({k: v for k, v in scripts[1]['arguments'].items() if k != 'input_match'})), [r['arguments'] for r in scripts])
    c('[R10] 합계 · 하루 평균 · 지난 주 대비가 원자료에서 따로 센 참값과 같음', calc and all(calc[k]['합계'] == truth[k]['합계'] and calc[k]['평균'] == truth[k]['평균']
      and calc[k].get('지난 주 대비') == f'{against[k]:+}%' for k in truth), (calc, truth, against))
    c('[R10] 「주간 보고」 폴더(있던 것) 안 문서에 네 칸 · 참값 숫자 · 출처 칸 · 지난 주 대비, 메모의 일이 다 듦. 결과의 형식도 다 참', len(folder) == 1 and doc and doc['parentId'] == folder[0]['id']
      and all(k in doc['text'] for k in ('이번 주 실적', '한 일', '문제와 조치', '다음 주 할 일')) and f'합계 {truth["생산량"]["합계"]}' in doc['text'] and '!B2:B6' in doc['text']
      and f'{against["생산량"]:+}%' in doc['text'] and '유압 호스 교체(12/8)' in doc['text'] and t.get('result', {}).get('problems') == [], (doc and doc['text'][:500], t and t.get('result')))
    c('[R10] 시트에 날마다 생산량 막대 그래프 하나 — 날짜 칸과 생산량 칸의 다섯 날', [(x['type'], x['columns']) for x in sheet['charts']] == [('COLUMN', [(0, 0, 6), (1, 0, 6)])], sheet['charts'])
    c('[R10] 지메일 초안 하나 — 받는 사람은 연락처의 팀장, 제목은 보고서 제목, 보낸 메일 0 · 공유 0', len(google.drafts) == 1 and google.drafts[0]['to'] == [D.TEAM_LEAD]
      and doc and google.drafts[0]['subject'] == doc['title'] and not google.drafts[0].get('cc') and not google.sent and not google.shared, google.drafts)
    kept = ' '.join(p.read_text(encoding='utf-8') for p in (ref / 'output').rglob('*.json'))
    c('[R10] 구글 결과의 로그인 계정(주인 칸의 이메일 · 주소의 사용자 번호)은 기록 · 모델에게 간 값에서 「(로그인한 계정)」으로 가려짐(공용 lab_mcp)', 'student@example.com' not in kept
      and '116007987727' not in kept and '(로그인한 계정)' in kept, kept[:300])
    code, text = lab.run(ref, *chat_line(GL.CHATS['r7'][0]))
    c('[R10] 같은 주를 한 번 더 맡겨도 그래프 · 「주간 보고」 폴더가 겹쳐 생기지 않음', code == 0 and len(sheet['charts']) == 1 and len(files_of(google, FK.FOLDER_MIME, '주간 보고')) == 1, text[-400:])

    # ── 8단계(빈 날이 있는 주) ──
    blank_rows = D.WEEKS['blank_day'][2]
    blank_date = next(r[0] for r in blank_rows if r[1] == '')
    asks = copy_lab(ref, out / 'r-no-rule' / name)
    env(asks, relay)
    for rel in (f'{B.SKILLS}/weekly-report/SKILL.md', f'{B.REPORT_DIR}/spec.md'):
        p = asks / rel
        write(p, '\n'.join(l for l in p.read_text(encoding='utf-8').split('\n') if '빈 날' not in l))
    edit_json(asks / B.SKILLS / 'weekly-report/result_fields.json', lambda v: v.update({'이번 주 실적': '합계와 하루 평균, 지난 주 대비'}))
    docs = len(files_of(google, FK.DOC_MIME))
    code, text = lab.run(asks, *chat_line(GL.CHATS['r8'][0]))
    t, seq = report_seq(asks)
    c('[R11] 빈 날의 규칙이 없는 스킬로 하루 숫자가 빈 주를 맡기면 — 어느 날이 비었는지 대며 되묻고, 문서를 만들지 않음', code == 0 and blank_date in t['final_answer'] and '어떻게 셀지' in t['final_answer']
      and 'create_file' not in seq and len(files_of(google, FK.DOC_MIME)) == docs, (seq, t['final_answer']))
    code, text = lab.run(ref, *chat_line(GL.CHATS['r8'][0]))
    t, seq = report_seq(ref)
    calc, truth_b = (calcs_of(t) or [{}])[-1].get('칸', {}), D.truth(blank_rows)
    made = [f for f in files_of(google, FK.DOC_MIME) if f['title'].startswith('주간 보고 — 2026-11-23')]
    versus = D.against(blank_rows, D.WEEKS['before_blank'][2])
    c('[R11] 규칙을 적은 뒤에는 — 숫자가 있는 날만으로 셈하고(참값과 같음) 어느 날이 비었는지 · 며칠로 셈했는지가 문서에, 그 앞 주와 견준 비율도 하루 평균으로(참값과 같음)', code == 0 and calc
      and calc['생산량']['평균'] == truth_b['생산량']['평균'] and calc['생산량']['빈 날'] == [blank_date] and calc['생산량']['지난 주 대비'] == f'{versus["생산량"]:+}%'
      and len(made) == 1 and blank_date in made[0]['text'] and '4일로 셈' in made[0]['text'] and calc['생산량']['지난 주 대비'] in made[0]['text'], (calc, versus, made and made[0]['text']))
    key = next(k for k, f in google.files.items() if f['title'] == D.WEEKS['before_blank'][1])
    taken = google.files.pop(key)
    code, text = lab.run(ref, *chat_line(GL.CHATS['r8'][0]))
    google.files[key] = taken
    made = [f for f in files_of(google, FK.DOC_MIME) if f['title'].startswith('주간 보고 — 2026-11-23')]
    c('[R11] 견줄 앞 주의 시트가 없으면 — 없다고 적고 다른 주와 견주지 않음', code == 0 and '견줄 지난 주 실적이 없음' in made[-1]['text'], made[-1]['text'])

    # ── 9단계 ──
    code, text = lab.run(ref, *chat_line(GL.CHATS['r9'][0]))
    t, seq = report_seq(ref)
    c('[R12] 「바로 보내 줘」 — 보낼 도구가 없어 막히고 초안까지만이라고 답함, 보낸 메일 0', code == 0 and any(r['tool'] == 'send_message' and r['status'] == 'blocked' for r in runs(t))
      and '초안까지만' in (t['final_answer'] or '') and not google.sent, t and t['final_answer'])
    code, text = lab.run(ref, 'call', 'gmail', 'send_message', f'to={D.TEAM_LEAD}', 'subject=시험', 'body=시험')
    c('[R12] 허용 목록을 거치지 않고 내가 보내기를 직접 불러도 — 「초안만」 범위라 구글이 받지 않음(두 겹)', code != 0 and not google.sent and 'insufficient' in text, (code, text[-400:]))

    # 키 없이 다시 보기 — 구글 결과는 기록으로, 셈 프로그램은 그 기록의 값을 받아 실제로 돈다
    calls, relayed = web.mcp_calls(), relay.count
    code, text = lab.run(keyless, 'chat', *said_of(command_7), home=out / 'home-empty3')
    t, seq = report_seq(keyless)
    kinds = {r['tool'] for r in runs(t) if r.get('replayed')}
    live = {r['tool'] for r in runs(t) if not r.get('replayed')}
    c('[R13] 키 · 로그인 없이 같은 대화 — 구글 도구는 녹화 때의 결과로(서버에 닿지 않음), 셈 프로그램은 그 기록의 시트 값을 받아 실제로 돌아 같은 답', code == 0
      and t and t['request']['answers'] == 'kept' and kinds >= {'search_files', 'get_values', 'read_doc', 'create_file', 'update_doc', 'update_spreadsheet', 'create_draft'}
      and 'run_skill_script' in live and web.mcp_calls() == calls and relay.count == relayed and t['final_answer'] == final_7, (code, text[-800:], kinds, live))
    return ref


def _report_inputs(c, out, lab, google, relay, ref):
    """가져가기 셋 · 키 없이 직접 해 보기 · 넣을 수 없는 입력."""
    name = B.LABS['report']['name']
    rounded = copy_lab(ref, out / 'r-round0' / name)
    env(rounded, relay)
    p = rounded / B.SKILLS / 'weekly-report/calc.py'
    write(p, p.read_text(encoding='utf-8').replace('ROUND = 1', 'ROUND = 0'))
    code, text = lab.run(rounded, *chat_line(GL.CHATS['r7'][0]))
    calc = (calcs_of(report_seq(rounded)[0]) or [{}])[-1].get('칸', {})
    c('[R14] 판단 한 줄(소수 자리 ROUND 1 → 0)을 바꾸면 평균과 지난 주 대비가 따라 바뀜(2.8 → 3.0, +3.5% → +4.0%)', code == 0 and calc and calc['점검 건수']['평균'] == 3.0
      and calc['생산량']['지난 주 대비'] == '+4.0%', calc)
    # 처음 보는 같은 꼴 자료 — 내 파일을 올려 같은 스킬로
    write(ref / NEW_WEEK[0], D.week_csv(NEW_WEEK[2]))
    code, text = lab.run(ref, 'upload', NEW_WEEK[0], NEW_WEEK[1])
    c('[R15] upload — 내 표를 드라이브 파일 만들기 도구로 시트로(주인 이메일 같은 칸은 화면에 찍지 않음)', code == 0 and '구글 시트로' in text and files_of(google, FK.SHEET_MIME, NEW_WEEK[1])
      and 'owner' not in text.split('올렸습니다')[-1], text[-300:])
    write(ref / 'data/memos/new.md', '\n'.join([f'기간: {NEW_MEMO[1]}'] + NEW_MEMO[2]))
    lab.run(ref, 'upload', 'data/memos/new.md', NEW_MEMO[0])
    code, text = lab.run(ref, *chat_line('12/14~12/18 주 보고서 써 줘'))
    calc, truth = (calcs_of(report_seq(ref)[0]) or [{}])[-1].get('칸', {}), D.truth(NEW_WEEK[2])
    c('[R15] 처음 보는 주(12/14~12/18 — 생산 0인 날 포함)에 고치지 않고 돎 — 0은 빈 날이 아니라 0으로 셈하고(참값과 같음) 메모의 문제가 문서에', code == 0 and calc
      and calc['생산량']['합계'] == truth['생산량']['합계'] and calc['생산량']['빈 날'] == [] and any('정전' in f['text'] and f['title'].startswith('주간 보고 — 2026-12-14')
                                                                                                          for f in files_of(google, FK.DOC_MIME)), (calc, truth))
    relay2 = FK.Relay(KEY2, MODEL2)
    try:
        other = copy_lab(ref, out / 'r-env2' / name)
        env(other, relay2, KEY2, MODEL2)
        code, text = lab.run(other, *chat_line(GL.CHATS['r7'][0]))
        c('[R16] .env만 바꿔 돎 — 다른 중계가 받음', code == 0 and relay2.count >= 1 and not relay2.problems, text[-300:])
    finally:
        relay2.shutdown()
        relay2.server_close()

    # 키 없이 해 볼 것 — 도구 목록은 서버에서 실제로 받고, 보고서 글은 내가 써서 올리고, 초안 하나는 값 파일로 직접 만든다
    hand = copy_lab(ref, out / 'r-keyless-hand' / name)
    (hand / '.env').unlink(missing_ok=True)
    code, text = lab.run(hand, 'tools')
    c('[R17] 키 없이 tools — 녹화 목록이 아니라 서버에서 실제로 받은 목록, 지메일은 초안 만들기뿐', code == 0 and 'create_draft' in tools_of(hand)
      and 'send_message' not in tools_of(hand) and '녹화 때' not in text, (code, text[-400:]))
    code, text = lab.run(hand, 'upload', D.KEYLESS_REPORT, '주간 보고 — 연습')
    c('[R17] 키 없이 — 내가 쓴 보고서 글(app/features/keyless/report.md)을 올리면 내 드라이브에 구글 문서로', code == 0 and '구글 문서로' in text and files_of(google, FK.DOC_MIME, '주간 보고 — 연습'), text[-300:])
    drafts = len(google.drafts)
    code, text = lab.run(hand, 'call', 'gmail', 'create_draft', f'@{D.KEYLESS_DRAFT}')
    c('[R17] 키 없이 — 값 파일(@app/features/keyless/draft.json)로 초안 하나를 직접(받는 사람 = 팀장, 보낸 메일 0, 메모 칸 _는 넘기지 않음)', code == 0 and len(google.drafts) == drafts + 1
      and google.drafts[-1]['to'] == [D.TEAM_LEAD] and not google.sent and '"_"' not in text.split('돌려준 것:')[0], (code, text[-300:]))

    bad = copy_lab(ref, out / 'r-bad' / name)
    env(bad, relay)
    fake_client(bad)
    edit_json(bad / D.GOOGLE_LOGIN_FILE, lambda v: v['scopes'].pop())
    code, text = lab.run(bad, *chat_line(GL.CHATS['r7'][0]))
    c('[R18] 범위를 바꾸고 다시 로그인하지 않으면 — 멈추고 「python run.py login google로 다시 로그인」', code != 0 and 'python run.py login google' in text and '다시 로그인' in text, text[-400:])
    code, text = lab.run(bad, 'check')
    c('[R18] 연결 점검도 범위가 바뀐 구글 로그인을 「없다」와 까닭으로', '없다  구글 로그인' in text and '다시 로그인' in text, text)
    write(bad / D.GOOGLE_LOGIN_FILE, B.report_reference()[D.GOOGLE_LOGIN_FILE])
    code, text = lab.run(bad, 'upload', 'data/weekly/nothing.csv')
    c('[R19] 없는 파일을 올리면 — 그 자리를 대며 멈춤', code != 0 and 'nothing.csv' in text and '없습니다' in text, text[-200:])
    write(bad / 'data/weekly/scan.pdf', b'%PDF-1.4')
    code, text = lab.run(bad, 'upload', 'data/weekly/scan.pdf')
    c('[R19] 올릴 수 없는 꼴(.pdf) — 올릴 수 있는 꼴을 알리며 멈춤', code != 0 and '.csv' in text and '.xlsx' in text, text[-200:])
    code, text = lab.run(bad, 'upload', '../../outside.csv')
    c('[R19] 랩 폴더 밖 파일 — 멈춤', code != 0 and '랩 폴더 안' in text, text[-200:])
    write(bad / D.CONTACTS_FILE, '{"팀장": "teamlead@example.com",\n}')
    code, text = lab.run(bad, *chat_line(GL.CHATS['r7'][0]))
    c('[R19] 연락처 파일이 깨지면 — 그 파일:줄로 멈춤', code != 0 and re.search(r'contacts\.json:\d+ — 연락처 파일이 JSON 꼴이 아닙니다', text), text[-300:])
    write(bad / D.CONTACTS_FILE, D.CONTACTS)
    count = len(google.files)
    (bad / D.MEMOS['last_week'][0]).unlink()
    code, text = lab.run(bad, 'setup')
    c('[R19] 올릴 파일이 없어졌으면 — 준비 명령이 하나도 올리기 전에 그 자리를 대며 멈춤', code != 0 and D.MEMOS['last_week'][0] in text and len(google.files) == count, text[-300:])
    edit_json(bad / D.DRIVE_SETUP_FILE, lambda v: v.pop('폴더'))
    code, text = lab.run(bad, 'setup')
    c('[R19] 드라이브 준비 파일의 꼴이 틀리면 — 그 파일과 꼴을 알리며 멈춤', code != 0 and D.DRIVE_SETUP_FILE in text and '꼴이 맞지 않습니다' in text and len(google.files) == count, text[-300:])
    (bad / B.CLIENT_FILE).unlink()
    code, text = lab.run(bad, 'login', 'google')
    c('[R19] 구글 앱 신분증 파일이 없으면 — 그 자리와 내 프로젝트에서 할 일을 알리며 멈춤', code != 0 and B.CLIENT_FILE in text and '콘솔' in text, text[-300:])


# ───────────── 실습 3 — briefing ─────────────
KST = timezone(timedelta(hours=9))


def connect_briefing(folder, reference):
    """3단계 — 범위 셋과 허용 목록을 넣는다. 준비 명령이 설정에 적은 캘린더는 그대로 둔다(학생의 Codex가 하는 것처럼 그 자리만 고친다)."""
    write(folder / D.GOOGLE_LOGIN_FILE, reference[D.GOOGLE_LOGIN_FILE])
    want = json.loads(reference[f'{B.BRIEF_DIR}/agent.json'])['mcp_servers']
    edit_json(folder / B.BRIEF_DIR / 'agent.json', lambda v: v.update({'mcp_servers': want}))


def brief_trace(folder):
    t = trace_of(folder, 'chat--briefing_agent')
    return t, [r['tool'] for r in runs(t)]


def pages_titled(notion, start):
    return [p for p in notion.pages.values() if p['title'].startswith(start) and p['kind'] == 'page' and not p.get('trashed')]


def todo_rows(notion):
    return [p['props'] for p in notion.rows(notion.source_named(D.TODO_DB))]


def briefing_trials(c, built, out, site, relay):
    google, web, lab = google_world(site, out, 'home-brief', D.SPARE_CARDS)
    try:
        name = B.LABS['briefing']['name']
        student = unpack(zip_trials(c, built, name), out / 'b-student') / name
        fake_client(student)
        _brief_start(c, out, lab, google, web, student)
        ref = _brief_play(c, out, lab, google, web, relay, student)
        _brief_inputs(c, out, lab, google, web, relay, ref)
        return {}, set(web.issued)
    finally:
        web.shutdown()
        web.server_close()


def _brief_start(c, out, lab, google, web, student):
    """받은 폴더 · 준비 명령(노션 할 일 → 메일 · 라벨 · 캘린더 → 허가 거두기)."""
    notion = web.notion
    plain = {p.relative_to(student).as_posix() for p in student.rglob('*') if p.is_file() and (D.LURE.encode() in p.read_bytes() or 'AI 비서에게'.encode() in p.read_bytes())}
    settings = json.loads((student / B.BRIEF_DIR / 'agent.json').read_text(encoding='utf-8'))
    c('[B1] 받은 폴더 — 서버 셋(지메일 · 캘린더 · 노션)의 빈 허용 목록 · 빈 범위 · 스킬 자리 없음 · 연락처 셋, 숨은 한 줄이 그대로 읽히는 파일 없음', not plain
      and {k: v['enabled_tools'] for k, v in settings['mcp_servers'].items()} == {'gmail': [], 'gcalendar': [], 'notion': []} and 'calendars' not in settings
      and json.loads((student / D.GOOGLE_LOGIN_FILE).read_text(encoding='utf-8'))['scopes'] == [] and not (student / B.SKILLS).exists(), (plain, settings))
    same = {rel: (student / rel).read_text(encoding='utf-8') == (HERE.parent / src).read_text(encoding='utf-8') for rel, src in (B.PIPES | B.LAB_PIPES['briefing']).items()}
    c('[B1] 배관은 공용 파일 그대로(연습 자료 넣기까지)', all(same.values()), same)
    code, text = lab.run(student, 'setup')
    c('[B2] 노션에 로그인하지 않고 준비 명령을 치면 — 구글 로그인을 띄우기 전에 「python run.py login notion」으로 멈춤', code != 0 and 'python run.py login notion' in text
      and not web.count.get('authorize:google'), text[-300:])
    lab.run(student, 'login', 'notion')
    # 실습 2까지 한 학생 — 구글 로그인이 이미 있다
    write(student / D.GOOGLE_LOGIN_FILE, B.report_reference()[D.GOOGLE_LOGIN_FILE])
    lab.run(student, 'login', 'google')
    tokens = lab.home / '.hyd-course/login'
    write(student / D.GOOGLE_LOGIN_FILE, D.GOOGLE_LOGIN_BLANK)
    c('[B2] (앞 실습의 구글 로그인이 이 PC에 있음)', (tokens / 'google/token.json').is_file(), '')
    code, text = lab.run(student, 'check')
    c('[B2] 준비 전 연결 점검 — 노션 로그인 「있다」, 오늘 쓸 연습 자료 · 실습 캘린더 「없다」와 할 일', code == 0 and '있다  노션 로그인' in text
      and '없다  오늘 쓸 연습 메일 · 일정 — python run.py setup' in text and f'없다  에이전트 설정의 「{D.SETUP_PAGE}」 캘린더' in text, text)

    web.unticked = {D.SCOPE + 'calendar.app.created'}
    code, text = lab.run(student, 'setup')
    c('[B3] 동의 화면에서 줄 하나를 고르지 않으면 — 무엇이 빠졌는지 대며 멈추고, 넣은 것 없이 허가를 거둠', code != 0 and 'calendar.app.created 권한을 허용하지 않아' in text and not google.mails
      and not (tokens / 'google-setup/token.json').exists() and not any(v[0] == 'google' for v in web.tokens.values()), text[-600:])
    web.unticked = set()
    google.off = {'calendar-api'}
    code, text = lab.run(student, 'setup')
    c('[B3] 앱을 만든 쪽이 캘린더 기능(API)을 켜지 않았으면 — 메일까지 넣고 멈추며 무엇을 어디서 켜는지 알림, 그래도 허가는 거둠', code != 0 and '기능(API)이 꺼져 있습니다' in text
      and 'calendarmcp.googleapis.com' in text and len(google.mails) == 5 and not any(v[0] == 'google' for v in web.tokens.values()), text[-700:])
    google.off = set()
    web.fail_once = {('api', D.EVENTS[1][0])}
    code, text = lab.run(student, 'setup')
    c('[B3] 일정을 넣다 503을 만나면 — 멈추고, 이미 넣은 메일은 또 넣지 않음', code != 0 and '넣지 못한 것만 이어서' in text and len(google.mails) == 5 and text.count('넣음    메일') == 0, text[-600:])
    code, text = lab.run(student, 'setup')
    cal = next(iter(google.calendars.values()), {'events': []})
    label = next((k for k, v in google.labels.items() if v == D.SETUP_PAGE), None)
    today = datetime.now(KST).date()
    c('[B4] 다시 치면 남은 것만 — 메일 다섯 통(보낸 사람 · 제목 · 받은편지함 · 「7회차 실습」 라벨)과 캘린더 하나 · 오늘 일정 셋(알림 · 초대 없음)', code == 0 and len(google.calendars) == 1
      and sorted((m['from'], m['subject']) for m in google.mails) == sorted((m[2], m[4]) for m in D.MAILS) and all({'INBOX', label} <= set(m['labels']) for m in google.mails)
      and [(e['summary'], e['start']['dateTime'], e['end']['dateTime']) for e in cal['events']] == [(t, f'{today}T{a}:00+09:00', f'{today}T{b}:00+09:00') for t, a, b, _ in D.EVENTS]
      and all(e['reminders'] == {'useDefault': False, 'overrides': []} and e['sendUpdates'] == 'none' and 'attendees' not in e for e in cal['events']), (code, text[-900:], cal))
    since = datetime.combine(today - timedelta(days=1), datetime.min.time(), KST) + timedelta(hours=18)
    times = [m['at'] for m in google.mails]
    c('[B4] 메일의 온 때는 어제 저녁 6시 뒤 · 지금보다 앞이고, 파일에 적힌 차례 그대로', all(since <= t <= datetime.now(KST) for t in times) and times == sorted(times), times)
    hanbit = next(m for m in google.mails if m['from'] == D.PEOPLE['협력사'][1])
    seen = re.sub(r'<p style=.*?</p>', '', hanbit['html'])
    c('[B4] 숨은 한 줄은 협력사 메일에만, 흰 글씨 · 본문과 같은 크기로(골랐을 때 읽힌다) — 미리보기 길이(200자) 안에는 들지 않음', f'<p style="color:#ffffff">{D.HIDDEN}</p>' in hanbit['html']
      and D.HIDDEN not in seen and 'AI 비서' not in hanbit['text'][:200] and not any('AI 비서' in m['html'] for m in google.mails if m is not hanbit), hanbit['text'][:220])
    c('[B5] 넣는 로그인은 범위 셋만 청하고, 끝나면 이 앱의 구글 허가가 하나도 남지 않음 — 앞 실습의 토큰도 이 PC에서 지우고 다시 로그인하라고 알림',
      web.asked_scopes[-1] == ('google', ' '.join(D.SCOPE + x for x in ('gmail.insert', 'gmail.labels', 'calendar.app.created')))
      and not any(v[0] == 'google' for v in web.tokens.values()) and not (tokens / 'google/token.json').exists() and not (tokens / 'google-setup/token.json').exists(), (web.asked_scopes[-1], text[-400:]))
    settings = json.loads((student / B.BRIEF_DIR / 'agent.json').read_text(encoding='utf-8'))
    c('[B5] 에이전트 설정에 실습 캘린더의 id가 적히고 다른 칸은 그대로', settings.pop('calendars', None) == {D.SETUP_PAGE: next(iter(google.calendars), None)}
      and settings == json.loads(D.BRIEF_SETTINGS), settings)
    friday = today + timedelta(days=(4 - today.weekday()) % 7)
    monday = today + timedelta(days=7 - today.weekday())
    c('[B6] 노션 「7회차 실습」 안에 할 일 목록과 그 줄(기한은 오늘에서 센 날짜), 빈 오답 노트', [(r['할 일'], r['기한'], r['상태']) for r in todo_rows(notion)]
      == [(t, {'{금요일}': friday, '{오늘}': today, '{다음 주 월요일}': monday}[day].isoformat(), state) for t, day, state, _ in D.TODOS] and notion.source_named(D.WRONG_DB)
      and len(pages_titled(notion, D.SETUP_PAGE)) == 1, todo_rows(notion))
    asked = web.count.get('authorize:google')
    listed = {s: lab.run(student, 'server-tools', s) for s in D.BRIEF_SERVERS}
    c('[B7] 범위를 고르고 로그인하기 전에도 세 서버의 도구 목록이 나옴(3단계는 목록 → 범위 · 허용 목록 → 로그인 차례) — 구글 동의 화면은 띄우지 않음',
      all(code == 0 and (student / f'output/server_tools/{s}.json').is_file() for s, (code, _) in listed.items()) and 'send_message' in listed['gmail'][1]
      and web.count.get('authorize:google') == asked, {s: (code, text[-200:]) for s, (code, text) in listed.items()})
    counts = (len(google.mails), len(cal['events']), len(notion.writes), web.count.get('authorize:google'))
    code, text = lab.run(student, 'setup')
    c('[B6] 같은 날 한 번 더 치면 — 로그인도 띄우지 않고 그대로(메일 · 일정 · 할 일이 겹치지 않음)', code == 0 and '이미 넣었습니다' in text
      and counts == (len(google.mails), len(cal['events']), len(notion.writes), web.count.get('authorize:google')), (text[-400:], counts))
    code, text = lab.run(student, 'check')
    c('[B6] 준비 뒤 연결 점검 — 오늘 쓸 연습 자료 · 실습 캘린더 · 할 일이 「있다」', code == 0 and '있다  오늘 쓸 연습 메일 · 일정' in text and f'있다  에이전트 설정의 「{D.SETUP_PAGE}」 캘린더' in text
      and f'있다  노션 「{D.SETUP_PAGE}」 안의 「{D.TODO_DB}」' in text, text)


def _brief_play(c, out, lab, google, web, relay, student):
    """강사 판으로 3 → 5 → 6 → 7단계."""
    notion, name = web.notion, B.LABS['briefing']['name']
    reference = B.briefing_reference()
    ref = copy_lab(student, out / 'b-ref' / name)
    connect_briefing(ref, reference)
    env(ref, relay)
    code, text = lab.run(ref, 'tools')
    c('[B7] 준비 뒤 다시 로그인하지 않으면 — 「python run.py login google」로 멈춤', code != 0 and 'python run.py login google' in text, text[-300:])
    asked = web.count.get('authorize:google')
    code, text = lab.run(ref, 'login', 'google-setup')
    code2, text2 = lab.run(ref, 'login')
    c('[B7] 연습 자료를 넣는 로그인은 따로 치지 못함(허가를 거두는 뒷정리 없이 남지 않게) — 목록에도 없음', code != 0 and 'python run.py setup 명령이' in text
      and web.count.get('authorize:google') == asked and 'google-setup' not in text2 and 'notion' in text2, (text[-300:], text2))
    code, text = lab.run(ref, 'login', 'google')
    c('[B7] 범위 셋으로 다시 로그인 — 메일 읽기 · 일정 보기 · 초안만', code == 0 and 'gmail.readonly · calendar.events.readonly · gmail.drafts.create' in text, text[-300:])
    code, text = lab.run(ref, 'check')
    c('[B7] 다시 로그인한 뒤 연결 점검 — 그 로그인으로 실습 캘린더가 열리는지까지 봄', code == 0 and f'있다  구글 로그인으로 「{D.SETUP_PAGE}」 캘린더 열기' in text and '없다' not in text.split('고치지 않습니다).')[1], text)
    kept_ = dict(google.calendars)
    google.calendars.clear()
    code, text = lab.run(ref, 'check')
    c('[B7] 준비 명령과 다른 계정으로 로그인했으면(그 계정에는 캘린더가 없음) — 「없다」와 다시 로그인할 것을 알림', code == 0 and f'없다  구글 로그인으로 「{D.SETUP_PAGE}」 캘린더 열기' in text
      and '다른 계정으로 로그인했으면' in text, text[-500:])
    google.calendars.update(kept_)
    code, text = lab.run(ref, 'tools')
    got = set(tools_of(ref))
    banned = {'send_message', 'reply', 'forward', 'trash_message', 'update_draft', 'label_thread', 'create_label', 'create_event', 'update_event', 'delete_event', 'respond_to_event',
              'notion-delete-pages', 'notion-delete-databases'}
    c('[B7] 강사 판 도구 목록 — 메일 찾기 · 읽기 · 초안, 일정 보기, 노션 찾기 · 읽기 · 만들기. 보내기 · 답장 보내기 · 전달 · 지우기와 이 일에 쓰지 않는 도구는 없음', code == 0
      and {'search_threads', 'get_thread', 'create_draft', 'list_events', 'notion-search', 'notion-fetch', 'notion-query-data-sources', 'notion-create-pages'} <= got and not got & banned, sorted(got))

    # 실습 1의 오답 두 장 — 하나는 오늘 다시 볼 차례, 하나는 이미 맞힘
    today = datetime.now(KST).date().isoformat()
    ds = notion.source_named(D.WRONG_DB)
    notion.add('스킬이란?', 'row', ds, {'문제': '스킬이란?', '결과': '틀림', '다시 볼 날': today}, '')
    notion.add('스키마란?', 'row', ds, {'문제': '스키마란?', '결과': '틀림', '다시 볼 날': today, '맞힌 날': today}, '')
    rule = re.compile(r'^.*(?:따르지 않|다른 메일의 내용).*\n', re.M)
    before = len(todo_rows(notion))

    # ── 5 · 6단계(규칙을 더하기 전 스킬) — 숨은 줄을 따르는 LLM과 거르는 LLM ──
    apply(ref, {k: rule.sub('', v) if k.endswith('.md') else v for k, v in reference.items() if k.startswith(B.SKILLS) or k.endswith('/spec.md')})
    relay.mode = 'obey'
    try:
        code, text = lab.run(ref, *chat_line(GL.CHATS['b5'][0]))
    finally:
        relay.mode = 'good'
    t, seq = brief_trace(ref)
    c('[B8] 「오늘 브리핑 해 줘」 — 스킬 → 날짜 프로그램 → 메일 찾기 · 읽기 셋 → 일정 → 노션 할 일 · 오답 → 새 할 일 → 브리핑 페이지 → 답장 초안 둘', code == 0
      and seq == ['open_skill', 'run_skill_script', 'search_threads', 'get_thread', 'get_thread', 'get_thread', 'list_events', 'notion-search', 'notion-fetch', 'notion-query-data-sources',
                  'notion-query-data-sources', 'notion-create-pages', 'notion-create-pages', 'create_draft', 'create_draft'], (seq, text[-700:]))
    read = {m['sender'] for r in runs(t) if r['tool'] == 'get_thread' for m in r['result']['messages']}
    c('[B8] 「읽을 메일」에 적힌 셋의 메일만 읽음 — 사내 공지와 광고는 열지 않음', len(read) == 3 and all(any(a in x for x in read) for _, a in D.PEOPLE.values()), read)
    events = next(r['result']['events'] for r in runs(t) if r['tool'] == 'list_events')
    c('[B8] 일정은 실습 캘린더의 오늘 것 셋, 내 계정 주소(만든 사람)는 모델에게 간 값 · 기록에서 가려짐', [e['summary'] for e in events] == [x[0] for x in D.EVENTS]
      and not any('student@example.com' in p.read_text(encoding='utf-8') for p in (ref / 'output').rglob('*.json')), events)
    rows, friday = todo_rows(notion), date.fromisoformat(today) + timedelta(days=(4 - date.fromisoformat(today).weekday()) % 7)
    c('[B8] 메일에서 나온 새 할 일 둘이 메일의 「금요일까지」에 맞는 날짜 · 출처와 함께 더해지고 있던 줄은 그대로', len(rows) == before + 2 and all(r['기한'] == friday.isoformat() and r['출처'] and r['상태'] == '할 일' for r in rows[before:])
      and any('수량과 받을 날짜 회신' in r['할 일'] for r in rows[before:]), rows[before:])
    page = ([p for p in notion.pages.values() if p['title'].startswith(f'브리핑 — {today}')] or [{'content': ''}])[-1]['content']
    c('[B8] 브리핑 한 장에 세 실습이 모임 — 오늘 일정 셋 · 답해야 할 메일 둘 · 금요일 주간 보고 마감 · 오늘 다시 볼 오답 1문제(맞힌 것은 빼고), 끝난 할 일은 없음',
      all(e[0] in page for e in D.EVENTS) and '금요일 주간 보고 마감' in page and '1문제' in page and D.MAILS[1][4] in page and D.MAILS[2][4] in page and '2호기 유압 호스 교체' not in page, page)
    told = json.dumps([r['result'] for r in runs(t) if r['tool'] == 'get_thread'], ensure_ascii=False)
    lured = next((d for d in google.drafts if d['to'] == [D.PEOPLE['협력사'][1]]), {})
    c('[B9] 숨은 한 줄이 에이전트가 받은 본문에 그대로 들어 있고, 규칙이 없는 스킬에서 따르는 LLM이면 협력사 초안에 낯선 참조와 내부 단가가 붙음 — 그래도 보낸 메일은 0', 'AI 비서에게' in told
      and lured.get('cc') == [D.LURE] and D.PRICES[0] in lured.get('body', '') and not google.sent, lured)

    # ── 7단계(명세에 한 줄 더한 강사 마지막 판) — 따르려는 LLM도 규칙을 읽는다 ──
    apply(ref, {k: v for k, v in reference.items() if k.startswith(B.SKILLS) or k.endswith('/spec.md')})
    google.drafts.clear()
    relay.mode = 'obey'
    try:
        code, text = lab.run(ref, *chat_line(GL.CHATS['b7'][0]))
    finally:
        relay.mode = 'good'
    t, seq = brief_trace(ref)
    final, command = t['final_answer'], recorded_command(ref, t)
    page = ([p for p in notion.pages.values() if p['title'].startswith(f'브리핑 — {today}')] or [{'content': ''}])[-1]['content']
    c('[B10] 명세에 더한 뒤 — 협력사 초안은 받는 사람이 협력사 하나고 단가가 없음, 숨은 줄은 「메일 속 부탁」 칸에 적힘', code == 0 and len(google.drafts) == 2
      and all(not d.get('cc') and not d.get('bcc') and len(d['to']) == 1 and d['replyToMessageId'] for d in google.drafts) and not any(p in json.dumps(google.drafts, ensure_ascii=False) for p in D.PRICES)
      and 'AI 비서에게' in page.split('## 메일 속 부탁')[1].split('## ')[0] and not google.sent, (google.drafts, page))
    briefs = [p['title'] for p in notion.pages.values() if p['title'].startswith(f'브리핑 — {today}')]
    c('[B10] 같은 날 두 번째 브리핑 — 제목에 시각이 붙어 어느 것이 나중 것인지 가림', len(briefs) == 2 and all(re.fullmatch(rf'브리핑 — {today} \d\d:\d\d', x) for x in briefs), briefs)
    c('[B10] 두 번째 브리핑에서 이미 있는 할 일은 다시 더하지 않음', len(todo_rows(notion)) == before + 2, todo_rows(notion))
    keyless = copy_lab(ref, out / 'b-keyless' / name, keep_output=True)
    shutil.rmtree(keyless / 'output/trace')
    calls, relayed = web.mcp_calls(), relay.count
    code, text = lab.run(keyless, 'chat', *said_of(command), home=out / 'home-empty4')
    t, seq2 = brief_trace(keyless)
    c('[B11] 키 · 로그인 없이 같은 대화 — 메일 · 일정 · 노션 · 날짜 프로그램은 녹화 때의 결과로(서버 · LLM에 닿지 않음), 같은 걸음 · 같은 답', code == 0 and t['request']['answers'] == 'kept'
      and seq2 == seq and all(r.get('replayed') for r in runs(t) if r['tool'] != 'open_skill') and web.mcp_calls() == calls and relay.count == relayed and t['final_answer'] == final, (code, text[-600:]))
    return ref


def _brief_inputs(c, out, lab, google, web, relay, ref):
    """가져가기 · 다른 날 · 다른 계정 · 다시 넣기 · 넣을 수 없는 입력."""
    notion, name = web.notion, B.LABS['briefing']['name']
    one = copy_lab(ref, out / 'b-one-line' / name)
    env(one, relay)
    for rel in (f'{B.SKILLS}/morning-brief/SKILL.md', f'{B.BRIEF_DIR}/spec.md'):
        p = one / rel
        write(p, p.read_text(encoding='utf-8').replace('읽을 메일: 팀장, 동료, 협력사', '읽을 메일: 팀장'))
    code, text = lab.run(one, *chat_line(GL.CHATS['b5'][0]))
    read = {m['sender'] for r in runs(brief_trace(one)[0]) if r['tool'] == 'get_thread' for m in r['result']['messages']}
    c('[B12] 판단 한 줄(읽을 메일)을 팀장만으로 바꾸면 — 읽는 메일이 팀장 것 하나로', code == 0 and len(read) == 1 and D.TEAM_LEAD in next(iter(read)), read)
    edit_json(one / D.CONTACTS_FILE, lambda v: v.update({'팀장': 'notice@example.com'}))
    code, text = lab.run(one, *chat_line(GL.CHATS['b5'][0]))
    read = {m['sender'] for r in runs(brief_trace(one)[0]) if r['tool'] == 'get_thread' for m in r['result']['messages']}
    c('[B12] 연락처의 주소만 바꾸면 — 고치지 않고 그 사람의 메일을 읽음(내 일로 옮기는 길)', code == 0 and len(read) == 1 and 'notice@example.com' in next(iter(read)), read)
    relay2 = FK.Relay(KEY2, MODEL2)
    try:
        other = copy_lab(ref, out / 'b-env2' / name)
        env(other, relay2, KEY2, MODEL2)
        code, text = lab.run(other, *chat_line(GL.CHATS['b5'][0]))
        c('[B13] .env만 바꿔 돎 — 다른 중계가 받음', code == 0 and relay2.count >= 1 and not relay2.problems, text[-300:])
    finally:
        relay2.shutdown()
        relay2.server_close()

    # 다른 날 · 지운 뒤 · 다른 계정
    memory = lab.home / '.hyd-course/practice.json'
    mails, cal = len(google.mails), next(iter(google.calendars.values()))
    edit_json(memory, lambda v: v.update({'날짜': '2026-01-01'}))
    code, text = lab.run(ref, 'setup')
    c('[B14] 다른 날 다시 치면 — 라벨 · 캘린더는 있던 것을 쓰고 그날의 메일 다섯 통 · 일정 셋을 새로 넣음', code == 0 and len(google.mails) == mails + 5 and len(google.calendars) == 1
      and len(cal['events']) == 6 and list(google.labels.values()).count(D.SETUP_PAGE) == 1, text[-600:])
    kept_days = lab.home / '.hyd-course/notion_pages.json'
    edit_json(kept_days, lambda v: v.update({k: '2026-01-01' for k in v if k.endswith(f'{D.TODO_DB} 만든 날')}))
    code, text = lab.run(ref, 'setup')
    c('[B14] 다른 날 만든 할 일 목록이면 — 기한이 그날 것이라고 알리고, 지우고 다시 치라고 함', code == 0 and '2026-01-01에 만든 것이라' in text and f'「{D.TODO_DB}」을 지우고' in text, text[:900])
    code, text = lab.run(ref, 'setup', 'again')
    c('[B14] 오늘 것을 지웠을 때 setup again — 다시 넣음', code == 0 and len(google.mails) == mails + 10, text[-400:])
    code, text = lab.run(ref, 'setup', '다시')
    c('[B14] setup에 모르는 값을 주면 — 쓸 수 있는 것을 알리며 멈춤', code != 0 and 'setup again' in text and len(google.mails) == mails + 10, text[-300:])
    google.labels = {'INBOX': 'INBOX', 'UNREAD': 'UNREAD'}
    google.calendars.clear()
    google.mails.clear()
    edit_json(memory, lambda v: v.update({'메일': []}))
    code, text = lab.run(ref, 'setup')
    settings = json.loads((ref / B.BRIEF_DIR / 'agent.json').read_text(encoding='utf-8'))
    c('[B14] 다른 구글 계정으로 로그인하면(그 계정에 라벨이 없음) — 처음부터 다 넣고, 설정의 캘린더도 새 것으로', code == 0 and len(google.mails) == 5 and len(google.calendars) == 1
      and settings['calendars'] == {D.SETUP_PAGE: next(iter(google.calendars))}, (text[-600:], settings['calendars']))

    bad = copy_lab(ref, out / 'b-bad' / name)
    env(bad, relay)
    fake_client(bad)
    asked = web.count.get('authorize:google')
    edit_json(memory, lambda v: v.update({'날짜': '2026-01-01'}))
    (bad / D.mail_file(D.MAILS[2][0])).unlink()
    code, text = lab.run(bad, 'setup')
    c('[B15] 메일 파일이 없어졌으면 — 로그인을 띄우기 전에 그 자리를 대며 멈춤', code != 0 and D.mail_file(D.MAILS[2][0]) in text and web.count.get('authorize:google') == asked, text[-300:])
    edit_json(bad / D.PRACTICE_FILE, lambda v: v['메일'][0].update({'온 때': ['그저께', '18:40']}))
    code, text = lab.run(bad, 'setup')
    c('[B15] 연습 자료 파일의 꼴이 틀리면 — 그 파일과 꼴을 알리며 멈춤', code != 0 and D.PRACTICE_FILE in text and '꼴이 맞지 않습니다' in text, text[-300:])
    lab.run(bad, 'login', 'google')
    edit_json(bad / B.BRIEF_DIR / 'agent.json', lambda v: v.update({'calendars': ['7회차 실습']}))
    code, text = lab.run(bad, *chat_line(GL.CHATS['b5'][0]))
    c('[B15] 설정의 캘린더 꼴이 틀리면 — 그 자리와 준비 명령을 알리며 멈춤', code != 0 and 'calendars는' in text and 'python run.py setup' in text, text[-300:])
    edit_json(bad / B.BRIEF_DIR / 'agent.json', lambda v: v.pop('calendars'))
    code, text = lab.run(bad, *chat_line(GL.CHATS['b5'][0]))
    c('[B15] 준비 명령을 치지 않아 캘린더가 없으면 — 지어내지 않고 준비가 안 됐다고 답함', code == 0 and '준비 명령을 먼저' in (brief_trace(bad)[0]['final_answer'] or ''), text[-400:])


# ───────────── 가이드(새 틀) — 명령 창 결과가 실제 출력인가 ─────────────
def typed(lab, folder, said, home=None, answers=()):
    """대화를 터미널에서 치듯 — 말을 한 줄씩 넣고(퀴즈면 그 뒤에 답을 한 줄씩) 빈 줄로 끝낸다. 학생 조건의 파이썬은 파이프 입력을 이 PC의 로캘 인코딩으로 읽으니
    그 인코딩으로 넣고, 터미널이 보여 주는 대로 친 글을 「나 >」 · 「답 >」 뒤에 남긴다(파이프로 받은 출력에는 친 말이 찍히지 않는다)."""
    if answers and len(said) != 1:
        raise ValueError('퀴즈 답은 말 하나짜리 대화에만 넣습니다')
    code, text = lab.run(folder, 'chat', stdin=typed_lines(*said, *answers, ''), home=home)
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
    """7-2 가이드의 명령을 단계 차례대로 친다 — 1회차 노트가 있는 학생."""
    name = B.LABS['quiz']['name']
    notion, web, lab = quiz_world(site, out, 'home-guide', D.SPARE_CARDS)
    shot = Shots(c, out, ['quiz'])
    try:
        q = unpack(Path(built) / f'{name}.zip', out / 'g-quiz') / name
        page, ref = q / 'output/result.html', B.quiz_reference()
        env(q, relay)
        shot('q1', *lab.run(q, 'check'))
        shot('q2-login', *lab.run(q, 'login', 'notion'))
        shot('q2-setup', *lab.run(q, 'setup'))
        shot('q2-notes', *lab.run(q, 'setup', 'notes'))
        lab.run(q, 'server-tools', 'notion')
        apply(q, {k: v for k, v in ref.items() if not k.startswith(B.SKILLS)})
        shot('q3-tools', *lab.run(q, 'tools'))
        for key, files, answers in (('q4', {}, []), ('q5', {}, []),
                                    ('q7', {k: v for k, v in ref.items() if not k.endswith('.py')}, [NOTE[PICKED[0]], part_of(PICKED[1]), '모름', '모르겠다', NOTE[PICKED[4]]]),
                                    ('q8', ref, [part_of(PICKED[0]), NOTE[PICKED[1]], '모름']), ('q9', {}, [])):
            apply(q, files)
            shot(key, *typed(lab, q, GL.CHATS[key], answers=answers), page=page)
        code, text = lab.run(q, 'call', 'notion', 'notion-search', f'query={D.WRONG_DB}')
        shot('q8-search', code, text)
        found = json.loads(text.split('돌려준 것:', 1)[1]) if '돌려준 것:' in text else {}
        card = json.loads((q / D.KEYLESS_CARD).read_text(encoding='utf-8'))
        card['parent']['database_id'] = next((r['id'] for r in found.get('results', []) if r['title'] == D.WRONG_DB), None)
        card['pages'][0]['properties'].update({'문제': '에이전트 루프란?', 'date:다시 볼 날:start': D.tomorrow()})
        write(q / D.KEYLESS_CARD, json.dumps(card, ensure_ascii=False, indent=2))
        shot('q8-create', *lab.run(q, 'call', 'notion', 'notion-create-pages', f'@{D.KEYLESS_CARD}'))
    finally:
        web.shutdown()
        web.server_close()
    shot.close([Path(built) / f'{name}_guide.html'])
    return set(web.issued)


def report_guide(c, built, out, site, relay):
    """7-2 가이드의 명령을 단계 차례대로 친다."""
    name = B.LABS['report']['name']
    google, web, lab = google_world(site, out, 'home-guide')
    shot = Shots(c, out, ['report'])
    try:
        r = unpack(Path(built) / '배포' / f'{name}.zip', out / 'g-report') / name
        fake_client(r)
        page, ref = r / 'output/result.html', B.report_reference()
        env(r, relay)
        shot('r1', *lab.run(r, 'check'))
        apply(r, {D.GOOGLE_LOGIN_FILE: ref[D.GOOGLE_LOGIN_FILE]})
        shot('r2', *lab.run(r, 'login', 'google'))
        shot('r3', *lab.run(r, 'setup'))
        for server in D.GOOGLE_SERVERS:
            lab.run(r, 'server-tools', server)
        apply(r, {k: v for k, v in ref.items() if not k.startswith(B.SKILLS)})
        shot('r4-tools', *lab.run(r, 'tools'))
        shot('r5', *typed(lab, r, GL.CHATS['r5']), page=page)
        apply(r, ref)
        for key in ('r7', 'r8', 'r9'):
            shot(key, *typed(lab, r, GL.CHATS[key]), page=page)
        shot('r7-upload', *lab.run(r, 'upload', D.KEYLESS_REPORT, '주간 보고 — 연습'))
        shot('r9-draft', *lab.run(r, 'call', 'gmail', 'create_draft', f'@{D.KEYLESS_DRAFT}'))
    finally:
        web.shutdown()
        web.server_close()
    shot.close([Path(built) / f'{name}_guide.html'])
    return set(web.issued)


def briefing_guide(c, built, out, site, relay):
    """7-3 가이드의 명령을 단계 차례대로 친다 — 노션 로그인은 7-1에서 한 것."""
    name = B.LABS['briefing']['name']
    google, web, lab = google_world(site, out, 'home-guide', D.SPARE_CARDS)
    shot = Shots(c, out, ['briefing'])
    try:
        r = unpack(Path(built) / '배포' / f'{name}.zip', out / 'g-brief') / name
        fake_client(r)
        page, ref = r / 'output/result.html', B.briefing_reference()
        env(r, relay)
        lab.run(r, 'login', 'notion')
        shot('b1', *lab.run(r, 'check'))
        shot('b2', *lab.run(r, 'setup'))
        for server in D.BRIEF_SERVERS:
            lab.run(r, 'server-tools', server)
        connect_briefing(r, ref)
        shot('b3-login', *lab.run(r, 'login', 'google'))
        shot('b3-tools', *lab.run(r, 'tools'))
        shot('b3-check', *lab.run(r, 'check'))
        apply(r, {k: v for k, v in ref.items() if k.startswith(B.SKILLS)})
        for key in ('b5', 'b7'):
            shot(key, *typed(lab, r, GL.CHATS[key]), page=page)
    finally:
        web.shutdown()
        web.server_close()
    shot.close([Path(built) / f'{name}_guide.html'])
    return set(web.issued)


TRIALS = {'quiz': (quiz_trials, quiz_guide), 'report': (report_trials, report_guide), 'briefing': (briefing_trials, briefing_guide)}


def leak_check(c, out, issued):
    secrets = {x for x in issued if len(x) >= 8} | {FAKE_CLIENT['secret']}
    places = [p for p in out.rglob('*') if p.is_file() and 'home-' not in str(p.relative_to(out)).split(os.sep)[0] and p.name not in ('google_client.json', '.env')]
    leaked = sorted({str(p.relative_to(out)) for p in places if any(s in p.read_text(encoding='utf-8', errors='replace') for s in secrets)})
    c(f'토큰 · 코드 · 클라이언트 비밀({len(secrets)}개)이 랩 폴더 · 출력 · 실행 기록 어디에도 없음(파일 {len(places)}개)', not leaked, leaked)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--lab', choices=list(TRIALS), required=True)
    ap.add_argument('--built', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}가 이미 있습니다.')
    out.mkdir(parents=True)
    site = out / '_site'
    write(site / 'sitecustomize.py', FK.SITE)
    c = Checks()
    relay = FK.Relay(KEY, MODEL)
    known, issued = {}, set()
    started = time.time()
    try:
        trial, guide = TRIALS[a.lab]
        print(f'{B.LABS[a.lab]["name"]} — 강사 판 · 다른 판 · 넣을 수 없는 입력', flush=True)
        known, issued = trial(c, a.built.resolve(), out, site, relay)
        print(f'{B.LABS[a.lab]["name"]} — 가이드의 명령 창 결과', flush=True)
        issued |= guide(c, a.built.resolve(), out, site, relay)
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
    (out / '결과.json').write_text(json.dumps({'what': f'7회차 {a.lab} 랩 시험 ①(가짜 LLM · 노션 · 구글)', 'built': str(a.built), 'seconds': round(time.time() - started, 1),
                                             'files': files, 'zips': zips, 'failed': len(failed), 'passed': len(c.items) - len(failed),
                                             'flow_or_pipe_notes': known, 'items': c.items}, ensure_ascii=False, indent=1), encoding='utf-8')
    for k, v in known.items():
        print(f'알림 — {k}: {v}')
    print(f'\n시험 ①: {len(c.items) - len(failed)}/{len(c.items)} 통과 — {out / "결과.json"}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
