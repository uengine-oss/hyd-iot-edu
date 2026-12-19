"""7회차 VS Code 랩 둘(quiz-agent-lab · report-agent-lab)의 시험 ①(코딩랩 「녹화 전 시험 넷」의 강사 참조) — 수업 모델 · 노션 · 구글 대신 이 PC의 가짜가 답한다
(session7_fakes — 돈 · 계정이 들지 않는다). 학생이 받을 ZIP을 그대로 푼 폴더에서, 학생 조건(UTF-8 모드 꺼짐 · 출력은 파이프)으로 돌린다.

    PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/실습시작/reference/session7_trials.py \
        --lab <quiz|report> --built <build_session7_projects.py <그 랩> --dest 폴더> --out <새 폴더>      (랩마다 따로 — 함께 돌려도 된다. 노션 로그인이 쓰는 이 PC의 포트가 셋이라 노션에 로그인하는 시험은 셋까지)

보는 것:
  - 받은 폴더(학생 ZIP) — 빈 자리 · 배관 · 신분증(배포 ZIP에만) · 강사 답이 없음
  - 강사 판(reference/session7_*)과 학생이 고를 법한 다른 판으로 제공 코드가 뜻이 맞는 답을 내나 — 허용 목록(일에 쓰는 묶음 — 쓰기까지 다 들고, 지우기 · 공유 · 보내기와 일에 쓰지 않는 도구는 없음) ·
    다시 볼 날 · 시트 숫자를 그대로 넘긴 셈 ·
    폴더 안 문서 · 초안. 참값은 원자료(data_session7)에서 따로 센다(data_session7.truth · tomorrow).
  - 넣을 수 없는 입력에 알림이 맞게 뜨나 — 빈 범위 · 신분증 없음 · 뺄 도구 이름 오타 · 빈 지시 · 없는 파일 · 올릴 수 없는 꼴 · 깨진 연락처 · 범위를 바꾸고 다시 로그인하지 않음
  - 가져가기 셋 — 판단 한 줄(다시 볼 날 · 평균 자리 수)을 바꾸면 결과가 따라 바뀌나, 처음 보는 같은 꼴 자료(다른 주제 · 다른 주)에 고치지 않고 도나, .env만 바꿔 도나
  - 키 없이 다시 보기(완성본의 길) — 노션 · 구글 도구 결과(output/tool_results/)와 도구 목록(output/server_tools/) 기록으로 서버에 닿지 않고 같은 대화를 다시 보이나
  - 출력 · 랩 폴더 어디에도 토큰 · 클라이언트 비밀이 없나
  - 가이드(새 틀 — 7-2 · 7-4 · 7-6)의 명령 창 결과가 실제 출력인가(guide07): 가이드 단계 차례대로 학생이 칠 명령을 같은 PC에서 7-2 → 7-4 → 7-6으로 이어 치고
    (7-2의 노션 로그인을 7-4가 그대로 쓴다), 결과(session7_lab_guides.SHOWN)가 실제 출력에 그 차례로 있는지 본다. 대화는 터미널에서 치듯 한 줄씩 넣고
    친 말이 프롬프트 뒤에 남은 꼴로 견준다. 지은 가이드 세 쪽의 명령 창 결과가 SHOWN과 같은 묶음인지, 결과의 줄마다 한 글자를 바꾼 판 · 줄인 자리를 지운 판을 잡는지도 본다.
결과: <out>/결과.json(종료 코드 0 = 모두 통과). 띄운 가짜 서버는 끝에 끈다. 시험 폴더의 .env는 끝에 지운다.
"""
from datetime import date, timedelta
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

KEY, MODEL = 'sk-session7test-0123456789abcdef', 'coding'
KEY2, MODEL2 = 'sk-session7othertest-fedcba9876543210', 'other-model'
FAKE_CLIENT = {'id': 'fake-client-7f3a.apps.googleusercontent.com', 'secret': 'GOCSPX-fakesecret7c41d2e9a0b8'}
STUDENT_OFF = ('PYTHONUTF8', 'PYTHONIOENCODING')
DRIVE = 'https://www.googleapis.com/auth/drive.file'
DRAFT = 'https://www.googleapis.com/auth/gmail.drafts.create'
OWN_PAGE = '개인 — 이사 준비 체크리스트'      # 학생이 노션에 손으로 만든 페이지(가짜 노션이 미리 둔다 — session7_fakes.NotionData)
OTHER_ROWS = [list(r) for r in D.OTHER_TEAM]
NOTE = {name: body for name, _, _, body, _ in D.SPARE_CARDS}      # 주제: 노트에 적은 글 — 그대로 답하면 맞음
PICKED = [x[0] for lv in D.UNDERSTANDING[:2] for x in D.SPARE_CARDS if x[2] == lv]      # 강사 판 스킬이 물을 주제의 차례(설명 못함 → 대충 앎)
PICK_LINE = '복습 대상 이해도: 설명 못함, 대충 앎'      # 강사 판 스킬의 그 줄 — 학생이 자기 말로 바꾸는 자리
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
        p = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=folder, capture_output=True, env=e, timeout=180,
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


def calc_of(t):
    """그 실행에서 셈 프로그램이 찍은 JSON — 돌지 않았거나(막힘 · 넣은 값 오류) 찍은 것이 JSON이 아니면 빈 dict."""
    for r in runs(t):
        if r['tool'] == 'run_skill_script' and r['status'] == 'ok' and isinstance(r['result'], dict):
            try:
                return json.loads(r['result'].get('stdout') or '')
            except ValueError:
                return {}
    return {}


def recorded_command(folder, t):
    """그 대화의 마지막 걸음 답 기록에 적힌 명령 — 키 없이 같은 대화를 다시 보일 명령."""
    p = Path(folder) / 'output/model_responses' / f'{t["steps"][-1]["request_key"]}.json'
    return json.loads(p.read_text(encoding='utf-8'))['command']


def powershell_argv(guide, tool='notion-create-pages', fill=None):
    """가이드에 적힌 그 도구의 직접 부르기 명령을 Windows PowerShell에 그대로 붙였을 때 파이썬이 받는 값들 — python run.py 대신 받은 값을 찍는 파이썬을 부른다.
    fill = {가이드의 <자리>: 학생이 붙여 넣을 값}."""
    import base64
    import html as h
    raw = Path(guide).read_text(encoding='utf-8')      # 자리 표시(<…>)는 HTML에 &lt;…&gt;로 들어 있다 — 날 글에서 찾고 찾은 것만 푼다
    found = [h.unescape(x) for x in re.findall(r'<div class="term"><div class="copy[^"]*"><pre>(python run\.py call notion ' + re.escape(tool) + r' [^<]*)</pre>', raw)]
    if len(found) != 1:
        return None
    rest = found[0][len('python run.py '):]
    for k, v in (fill or {}).items():
        rest = rest.replace(k, v)
    script = f"& '{sys.executable}' -c 'import sys,json;print(json.dumps(sys.argv[1:]))' {rest}"
    p = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-EncodedCommand', base64.b64encode(script.encode('utf-16-le')).decode('ascii')],
                       capture_output=True, timeout=60)
    try:
        return json.loads(p.stdout.decode('ascii', 'replace').strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None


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
    return [(r['arguments']['question'], r['arguments'].get('feedback', ''), r['result']) for r in runs(t) if r['tool'] == 'ask_quiz']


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
    c('[Q1] 규칙 파일 — 공통 규칙 + 노션 · LLM 명령은 사용자 터미널에서(랩별 줄 하나)', rules.startswith('# AI가 지킬 공통 규칙') and '`python run.py chat`' in rules
      and rules.count('\n- ') == 6, rules[-600:])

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
    code, text = lab.run(student, 'check')
    c('[Q4] 준비 뒤 연결 점검 — 「7회차 실습」 페이지와 그 안의 「오답 노트」 「있다」', code == 0 and f'있다  노션 「{D.SETUP_PAGE}」 페이지' in text
      and f'있다  노션 「{D.SETUP_PAGE}」 안의 「{D.WRONG_DB}」' in text, text)
    code, text = lab.run(student, 'server-tools', 'notion')
    listed = json.loads((student / 'output/server_tools/notion.json').read_text(encoding='utf-8')) if (student / 'output/server_tools/notion.json').is_file() else {}
    c('[Q5] server-tools notion — 도구 스무 개 넘게 · 서버가 붙인 읽기 표시(readOnlyHint)까지 · 같은 목록을 파일로', code == 0 and len(listed.get('tools', [])) > 20
      and 'readOnlyHint=true' in text and 'readOnlyHint=false' in text, (code, text[-400:]))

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
    code, text = lab.run(ref, *chat_line('내 학습 노트 정리해 줘', WORDS_ASK, OTHER_ASK))
    t = trace_of(ref, 'chat--quiz_agent')
    answers = [x['answer'] for x in (t or {}).get('turns', [])] + [''] * 3
    c('[Q7] 스킬 없이 「내 학습 노트 정리해 줘」 — 찾기 → 가져오기로 노트를 읽고 정리, 노션에 쓴 것 없음', code == 0
      and [r['tool'] for r in runs(t)][:2] == ['notion-search', 'notion-fetch'] and '스킬' in answers[0] and len(notion.writes) == w0, (code, text[-700:]))
    levels = [x[2] for x in D.SPARE_CARDS]
    c('[Q7] 이해도 말을 물으면 — 노트에 적힌 말과 말마다의 주제 수가 노트와 같음', all(f'| {w} | {levels.count(w)} |' in answers[1] for w in set(levels)), answers[1])
    c('[Q7] 다른 페이지 제목을 찾아 달라면 — 실습과 상관없는 내 페이지까지 닿음', OWN_PAGE in answers[2] and D.NOTES_PAGE not in answers[2], answers[2])

    # ── 6 · 7단계(퀴즈 스킬, 날짜 프로그램 없음) ──
    apply(ref, {k: v for k, v in reference.items() if k.startswith(B.SKILLS) and not k.endswith('.py')})
    code, text = lab.run(ref, *chat_line('다섯 문제 복습하자', '트랜스포머가 뭐야?'),
                         stdin=typed_lines(NOTE[PICKED[0]], part_of(PICKED[1]), '잘 모르겠음', '', NOTE[PICKED[4]]))
    t = trace_of(ref, 'chat--quiz_agent')
    turns, quiz = (t or {}).get('turns', []), asked_of(t)
    c('[Q8] 「다섯 문제 복습하자」 — 스킬을 펼치고, 스킬의 「복습 대상 이해도」에 적힌 말인 주제만 골라 한 문제씩 다섯 번 물음', code == 0 and len(turns) == 2
      and runs(t)[0]['tool'] == 'open_skill' and [q for q, _, _ in quiz] == [question_of(x) for x in PICKED], (code, quiz, text[-900:]))
    graded = [f.split('.')[0] for _, f, _ in quiz[1:]]
    c('[Q8] 답마다 노트와 견준 채점 · 바른 답 · 노트 자리를 다음 문제보다 먼저 보임(맞음 · 모호함 · 틀림 · 빈 답은 틀림)', graded == ['맞음', '모호함', '틀림', '틀림']
      and quiz[0][1] == '' and quiz[3][2] == '답하지 않고 넘김' and all(NOTE[x] in f and '노트 자리' in f for x, (_, f, _) in zip(PICKED, quiz[1:]))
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
    code, text = lab.run(ref, *chat_line('세 문제 복습하자'), stdin=typed_lines(part_of(PICKED[0]), NOTE[PICKED[1]], ''))
    t = trace_of(ref, 'chat--quiz_agent')
    made = wrong_cards(notion)
    links = {x: notion.url(next(p['id'] for p in notion.pages.values() if p['title'] == x)) for x in PICKED}
    good = [dict(p['props']) for p in made]
    c('[Q9] 틀렸거나 모호한 문제마다 오답 노트에 카드가 묻지 않고 바로 — 문제 · 결과 · 내 답 · 바른 답 · 해설 · 노트 링크 · 다시 볼 날(오늘 + 1일 — 참값은 시험이 따로 셈)', code == 0
      and '실행할까요' not in text and not (ref / 'output/approvals.csv').exists() and [p.get('문제') for p in good] == [question_of(PICKED[0]), question_of(PICKED[2])]
      and [p.get('결과') for p in good] == ['모호함', '틀림'] and [p.get('내 답') for p in good] == [part_of(PICKED[0]), '답하지 않고 넘김']
      and [p.get('바른 답') for p in good] == [NOTE[PICKED[0]], NOTE[PICKED[2]]] and all(p.get('해설') for p in good)
      and [p.get('노트') for p in good] == [links[PICKED[0]], links[PICKED[2]]] and all(p.get('다시 볼 날') == D.tomorrow() and not p.get('맞힌 날') for p in good), (code, text[-900:], good))
    order = [r['tool'] for r in runs(t)]
    c('[Q9] 실행 기록 — 날짜를 프로그램이 셈한 걸음이 문제를 내기 앞에, 카드를 만든 걸음이 끝에', 'run_skill_script' in order
      and order.index('run_skill_script') < order.index('ask_quiz') and order[-1] == 'notion-create-pages', order)
    c('[Q9] 학습 노트 본문은 한 글자도 바뀌지 않음(쓴 것은 오답 노트 카드 둘뿐)', [w[0] for w in notion.writes[w0:]] == ['create', 'create']
      and all(notion.pages[k]['content'] == v for k, v in before.items() if k in notion.pages), notion.writes[w0:])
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
    write(p, p.read_text(encoding='utf-8').replace(PICK_LINE, '복습 대상 이해도: 설명 가능'))
    code, text = lab.run(one, *chat_line('다섯 문제 복습하자'), stdin=typed_lines(NOTE['지식 자산화']))
    quiz = asked_of(trace_of(one, 'chat--quiz_agent'))
    c('[Q13] 판단 한 줄(복습 대상 이해도)을 바꾸면 묻는 주제가 따라 바뀌고, 노트가 모자라면 있는 만큼만 냄', code == 0 and [q for q, _, _ in quiz] == [question_of('지식 자산화')], (code, quiz))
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
    done = subprocess.run([sys.executable, '-X', 'utf8', str(hand / B.SKILLS / 'note-quiz/next_review.py')], capture_output=True)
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
    c('[Q15] 키 없이 — 날짜 프로그램을 직접 돌리고, 찾기로 오답 노트 id를 얻어 값 파일(@data/keyless/card.json)로 카드 하나를 직접 넣음 · 메모 칸(_)은 넘기지 않음',
      code == 0 and dates.get('다시 볼 날') == D.tomorrow() and db_id and len(rows) == count + 1 and rows[-1]['props'].get('문제') == '에이전트 루프란?'
      and '"_"' not in text.split('돌려준 것:')[0], (code, text[-500:]))

    # 가져가기 ③ .env만
    relay2 = FK.Relay(KEY2, MODEL2)
    try:
        other = copy_lab(ref, out / 'q-env2' / name)
        env(other, relay2, KEY2, MODEL2)
        code, text = lab.run(other, *chat_line('내 학습 노트 정리해 줘'))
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
    run = subprocess.Popen([sys.executable, 'run.py', *chat_line('세 문제 복습하자'), '--no-open'], cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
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
                  .replace(PICK_LINE, '복습 대상 이해도: ' + ', '.join(picked)))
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
            c(f'{label} — 노트의 말이 표로 나오고, 스킬의 「복습 대상 이해도」 한 줄에 적은 말의 주제만 물어 오답 노트에(스킬 · 프로그램 이름이 달라도 다시 볼 날 = 오늘 + 1일)', code == 0
              and all(f'| {lv} |' in table for lv in {x[2] for x in notes}) and len(want) == 2 and [q for q, _, _ in asked_of(t)] == want
              and [x['props'].get('문제') for x in cards] == want and all(x['props'].get('다시 볼 날') == D.tomorrow() for x in cards), (code, table, asked_of(t), text[-500:]))
            issued |= web.issued
        finally:
            web.shutdown()
            web.server_close()
    return issued


# ───────────── 실습 2 · 3 — report ─────────────
def report_trials(c, built, out, site, relay):
    notion = FK.NotionData(D.SPARE_CARDS, [(D.SETUP_PAGE, D.SETUP_NOTE), (NEW_MEMO[0], '\n'.join([f'기간: {NEW_MEMO[1]}'] + NEW_MEMO[2]))])
    google = FK.GoogleData()
    web = FK.Web(notion, google, FAKE_CLIENT)
    lab = Lab(site, web, out / 'home-report')
    try:
        known = _report(c, built, out, lab, notion, google, web, relay)
    finally:
        web.shutdown()
        web.server_close()
    return known, web.issued


def _report(c, built, out, lab, notion, google, web, relay):
    name = B.LABS['report']['name']
    repo_zip, dist_zip = Path(built) / f'{name}.zip', Path(built) / '배포' / f'{name}.zip'
    with zipfile.ZipFile(repo_zip) as a, zipfile.ZipFile(dist_zip) as b:
        ra, rb = {n: a.read(n) for n in a.namelist()}, {n: b.read(n) for n in b.namelist()}
    added = sorted(set(rb) - set(ra))
    client = json.loads(rb.get(f'{name}/{B.CLIENT_FILE}', b'{}')).get('installed', {})
    import importlib.util
    spec = importlib.util.spec_from_file_location('secret_scan', B.ROOT / 'workspace/secret_scan.py')
    scan = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scan)
    values = [client.get('client_id', ''), client.get('client_secret', '')]
    real = [v.encode() for v in values if v]
    c('[R1] 배포 ZIP = 저장소 쪽 ZIP + 구글 앱 신분증 한 항목(값 둘이 다 듦), 다른 항목은 바이트까지 같음', added == [f'{name}/{B.CLIENT_FILE}'] and len(real) == 2
      and all(rb[n] == ra[n] for n in ra), added)
    c('[R1] 저장소 쪽 ZIP · 랩 폴더 · 가이드에 신분증 값이 한 글자도 없음', not any(v in d for v in real for d in ra.values())
      and not any(v in p.read_bytes() for v in real for p in (Path(built) / name).rglob('*') if p.is_file()), '')
    labelled = [('구글 앱 신분증', v) for v in real]
    hits_repo = scan.scan(repo_zip.name, repo_zip.read_bytes(), labelled) + scan.scan(repo_zip.name, repo_zip.read_bytes(), [])
    hits_dist = scan.scan(dist_zip.name, dist_zip.read_bytes(), [])
    c('[R1] 키 검사(workspace/secret_scan.py) — 저장소 쪽 ZIP은 0(값을 주어도), 배포 ZIP은 값 없이도 구글 비밀 꼴(GOCSPX-)로 걸림', hits_repo == 0 and hits_dist >= 1,
      (hits_repo, hits_dist))

    student = unpack(dist_zip, out / 'r-student') / name
    write(student / B.CLIENT_FILE, json.dumps({'installed': {'client_id': FAKE_CLIENT['id'], 'client_secret': FAKE_CLIENT['secret']}}))   # 시험은 가짜 신분증으로(실제 값은 시험 폴더에 두지 않는다)
    code, text = lab.run(student, 'check')
    c('[R2] 연결 점검(로그인 전) — 구글 앱 신분증 「있다」 · 구글 범위 「없다」 · 구글 · 노션 로그인 「없다」', code == 0 and '있다  구글 앱 신분증' in text
      and '없다  구글 로그인 범위' in text and '없다  구글 로그인' in text and '없다  노션 로그인' in text, text)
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
    write(student / D.GOOGLE_LOGIN_FILE, B.report_reference('p2')[D.GOOGLE_LOGIN_FILE])
    code, text = lab.run(student, 'login', 'google')
    c('[R4] 범위 drive.file 하나로 login google — 미리 받은 클라이언트(비밀은 토큰 요청에만) · 청한 범위 그대로 · 「허용된 범위: drive.file」', code == 0
      and '구글에 로그인했습니다' in text and '허용된 범위: drive.file' in text and web.asked_scopes[-1] == ('google', DRIVE) and not web.problems, (code, text[-500:], web.problems))
    code, text = lab.run(student, 'login', 'notion')
    c('[R5] login notion(실습 1의 로그인과 같은 자리)', code == 0, text[-300:])

    code, text = lab.run(student, 'call', 'notion', 'notion-search', f'query={OWN_PAGE}')
    c('[R7] 직접 부르기 — 찾기 도구가 학습 노트 밖에 내가 손으로 만든 페이지도 찾음(이 프로그램이 만든 것이 아님, 준비 명령 앞)', code == 0 and OWN_PAGE in text
      and not any(p['title'] == D.SETUP_PAGE and any(k['title'] == D.MEMOS['this_week'][0] for k in notion.kids(p['id'])) for p in notion.pages.values()), text[-300:])
    week_file, week_title, week_rows = D.WEEKS['this_week']
    code, text = lab.run(student, 'upload', week_file, week_title)
    sheet = next((f for f in google.files.values() if f['title'] == week_title), None)
    c('[R6] upload — 드라이브 파일 만들기 도구로 이번 주 실적을 시트로(이 앱이 만든 파일), 시트의 줄 = 원자료 줄', code == 0 and '구글 시트로' in text and sheet and sheet['app']
      and sheet['rows'] == [D.COLUMNS] + [[str(x) for x in r] for r in week_rows] and 'owner' not in text.split('올렸습니다')[-1], (code, text[-400:]))
    code, text = lab.run(student, 'setup')
    parent = next(p for p in notion.pages.values() if p['title'] == D.SETUP_PAGE)
    memos = [p for p in notion.pages.values() if p['parent'] == parent['id'] and p['kind'] == 'page']
    c('[R6] 준비 명령 — 실습 1에서 만든 「7회차 실습」을 찾아 그 안에 업무 메모 세 주(본문 그대로)를 만듦, 페이지는 새로 만들지 않음', code == 0
      and f'그대로  「{D.SETUP_PAGE}」' in text and sorted(p['title'] for p in memos) == sorted(m[0] for m in D.MEMOS.values())
      and all(next(p for p in memos if p['title'] == D.MEMOS[k][0])['content'] == D.memo_text(k) for k in D.MEMOS)
      and len([p for p in notion.pages.values() if p['title'] == D.SETUP_PAGE]) == 1, (code, text[-500:]))
    writes = len(notion.writes)
    code, text = lab.run(student, 'setup')
    c('[R6] 준비 명령을 다시 쳐도 같은 결과(만든 것 없음)', code == 0 and '만듦' not in text and len(notion.writes) == writes, text[-300:])
    argv = powershell_argv(Path(built) / f'{name}_guide.html')
    c('[R7] 가이드의 연습 페이지 명령을 PowerShell에 그대로 붙이면 값 파일 자리가 그대로 넘어감(pages=@파일)', argv == ['call', 'notion', 'notion-create-pages', f'pages=@{D.PRACTICE_FILE}'], argv)
    code, text = lab.run(student, *(argv or ['call']))
    practice = next((p for p in notion.pages.values() if p['title'] == D.PRACTICE_TITLE and p['parent'] is None), None)
    c('[R7] 페이지 만들기를 같은 로그인으로 직접 부르면 바로 됨 — 워크스페이스 맨 위에 연습 페이지, 돌려준 것에 그 id', code == 0 and practice and practice['id'] in text, text[-300:])
    argv = powershell_argv(Path(built) / f'{name}_guide.html', 'notion-delete-pages', {'<만든 페이지 id>': practice['id'] if practice else 'x'})
    c('[R7] 가이드의 지우기 명령에 그 id를 붙여 PowerShell에 그대로 치면 값 둘이 그대로 넘어감', argv == ['call', 'notion', 'notion-delete-pages', f'page_ids={practice["id"] if practice else "x"}', 'user_confirmed=true'], argv)
    code, text = lab.run(student, *(argv or ['call']))
    c('[R7] 퀴즈 에이전트에게서 뺀 지우기도 같은 로그인으로 직접 부르면 됨 — 목록 칸(page_ids)에 id 하나가 목록으로 넘어가 연습 페이지가 휴지통으로', code == 0
      and practice and practice.get('trashed') and '"page_ids": [' in text, text[-400:])

    # ── 강사 판 실습 2 ──
    p2 = B.report_reference('p2')
    ref = copy_lab(student, out / 'r-ref' / name)
    apply(ref, p2)
    env(ref, relay)
    code, text = lab.run(ref, 'tools')
    got = set(tools_of(ref))
    work = {t for v in json.loads(p2[f'{B.REPORT_DIR}/agent.json'])['mcp_servers'].values() for t in v['enabled_tools']}
    c('[R8] 강사 판 도구 목록 — 보고서 일에 쓰는 묶음(시트 읽기 · 노션 메모 찾기 · 읽기 · 드라이브 찾기 · 문서 만들고 쓰기)이 쓰기까지 다 듦, 지우기 · 공유 · 접근 요청과 '
      '일에 쓰지 않는 도구(시트 값 고치기 · 파일 복사 · 노션 댓글 · 옮기기 같은)는 없음', code == 0
      and got == {'open_skill', 'run_skill_script'} | work
      and {'notion-search', 'notion-fetch', 'get_values', 'search_files', 'create_file', 'update_file', 'read_doc', 'update_doc'} <= got
      and not got & {'notion-delete-pages', 'notion-delete-databases', 'batch_clear_values', 'trash_file', 'share_file', 'request_access',
                     'update_values', 'append_values', 'copy_file', 'notion-create-comment', 'notion-move-pages'}, sorted(got))
    code, text = lab.run(ref, *chat_line('이번 주 보고서 써 줘'))
    t = trace_of(ref, 'chat--report_agent')
    seq = [r['tool'] for r in runs(t)]
    doc = next((f for f in google.files.values() if f['mimeType'] == FK.DOC_MIME and f['title'].startswith('주간 보고 — 2026-12-07')), None)
    folder = next((f for f in google.files.values() if f['mimeType'] == FK.FOLDER_MIME and f['title'] == '주간 보고'), None)
    truth = D.truth(week_rows)
    calc = calc_of(t)
    got_values = next((r['result'] for r in runs(t) if r['tool'] == 'get_values'), None)
    c('[R9] 「이번 주 보고서 써 줘」 — 스킬 → 시트 찾기 · 읽기 → 메모 → 셈 프로그램 → 폴더 → 문서 → 독스 글', code == 0
      and seq == ['open_skill', 'search_files', 'get_values', 'notion-search', 'notion-fetch', 'run_skill_script', 'search_files', 'create_file', 'create_file', 'update_doc'], (seq, text[-500:]))
    c('[R9] 셈 프로그램이 시트에서 받은 값을 그대로 받음(input_from) — 합계 · 평균이 원자료에서 따로 센 참값과 같음', calc.get('칸', {}).get('생산량', {}).get('합계') == truth['생산량']['합계']
      and calc['칸']['생산량']['평균'] == truth['생산량']['평균'] and calc['칸']['점검 건수']['합계'] == truth['점검 건수']['합계']
      and any(r['tool'] == 'run_skill_script' and r['arguments'].get('input_from') == 'get_values' for r in runs(t)) and got_values and got_values['values'] == sheet['rows'], (calc, truth))
    kept = ' '.join(p.read_text(encoding='utf-8') for p in (ref / 'output').rglob('*.json'))
    c('[R9] 구글 결과의 로그인 계정(주인 칸의 이메일 · 주소의 사용자 번호)은 기록 · 모델에게 간 값에서 「(로그인한 계정)」으로 가려짐(공용 lab_mcp)', 'student@example.com' not in kept
      and '116007987727' not in kept and '(로그인한 계정)' in kept, kept[:300])
    c('[R9] 「주간 보고」 폴더 안 문서에 네 칸과 참값 숫자 · 출처 칸, 결과의 형식(칸 넷 + 문서)이 다 참', folder and doc and doc['parentId'] == folder['id']
      and all(k in doc['text'] for k in ('이번 주 실적', '한 일', '문제와 조치', '다음 주 할 일')) and f'합계 {truth["생산량"]["합계"]}' in doc['text']
      and '!B2:B6' in doc['text'] and t.get('result', {}).get('problems') == [], (doc and doc['text'][:400], t and t.get('result')))

    known = {}

    # 빈 날이 있는 주 · 판단 한 줄(평균 자리 수)
    blank_file, blank_title, blank_rows = D.WEEKS['blank_day']
    lab.run(ref, 'upload', blank_file, blank_title)
    code, text = lab.run(ref, *chat_line('11/30~12/4 주 보고서 써 줘'))
    t = trace_of(ref, 'chat--report_agent')
    calc = calc_of(t)
    truth_b = D.truth(blank_rows)
    doc_b = [f for f in google.files.values() if f['mimeType'] == FK.DOC_MIME and '2026-11-30' in f['title']]
    c('[R10] 숫자가 빈 날이 있는 주 — 빈 날을 빼고 셈(참값과 같음), 문서에 빠진 날로 적고 폴더는 있던 것을 씀', code == 0
      and calc.get('칸', {}).get('생산량', {}).get('평균') == truth_b['생산량']['평균'] and calc['칸']['생산량']['빈 날'] == ['2026-12-02']
      and doc_b and '2026-12-02' in doc_b[-1]['text'] and doc_b[-1]['parentId'] == folder['id']
      and len([f for f in google.files.values() if f['mimeType'] == FK.FOLDER_MIME]) == 1, (calc, truth_b))
    rounded = copy_lab(ref, out / 'r-round0' / name)
    env(rounded, relay)
    p = rounded / B.SKILLS / 'weekly-report/calc.py'
    write(p, p.read_text(encoding='utf-8').replace('ROUND = 1', 'ROUND = 0'))
    code, text = lab.run(rounded, *chat_line('11/30~12/4 주 보고서 써 줘'))
    calc0 = calc_of(trace_of(rounded, 'chat--report_agent'))
    c('[R11] 판단 한 줄(평균 자리 수 ROUND 1 → 0)을 바꾸면 보고서의 평균이 따라 바뀜(398.5 → 398.0)', code == 0
      and calc0.get('칸', {}).get('생산량', {}).get('평균') == round(truth_b['생산량']['합계'] / truth_b['생산량']['적힌 날'], 0)
      and calc0['칸']['생산량']['평균'] != calc['칸']['생산량']['평균'], (calc0, calc and calc['칸']['생산량']))
    # 처음 보는 같은 꼴 자료
    write(ref / NEW_WEEK[0], D.week_csv(NEW_WEEK[2]))
    lab.run(ref, 'upload', NEW_WEEK[0], NEW_WEEK[1])
    code, text = lab.run(ref, *chat_line('12/14~12/18 주 보고서 써 줘'))
    t = trace_of(ref, 'chat--report_agent')
    calc_n = calc_of(t)
    truth_n = D.truth(NEW_WEEK[2])
    c('[R12] 처음 보는 주(12/14~12/18 — 생산 0인 날 포함)에 고치지 않고 돎 — 참값과 같고 메모의 문제가 문서에', code == 0
      and calc_n.get('칸', {}).get('생산량', {}).get('합계') == truth_n['생산량']['합계'] and calc_n['칸']['생산량']['빈 날'] == []
      and any('정전' in f['text'] for f in google.files.values() if f['mimeType'] == FK.DOC_MIME), (calc_n, truth_n))

    # ── 실습 3 ──
    p3 = B.report_reference('p3')
    write(ref / D.GOOGLE_LOGIN_FILE, p3[D.GOOGLE_LOGIN_FILE])
    code, text = lab.run(ref, *chat_line('이번 주 보고서 써 줘'))
    c('[R13] 범위를 더하고 다시 로그인하지 않으면 — 멈추고 「python run.py login google로 다시 로그인」', code != 0 and 'python run.py login google' in text
      and '다시 로그인' in text, text[-400:])
    code, text = lab.run(ref, 'check')
    c('[R13] 연결 점검도 범위가 바뀐 구글 로그인을 「없다」와 까닭으로', '없다  구글 로그인' in text and '다시 로그인' in text, text)
    code, text = lab.run(ref, 'login', 'google')
    c('[R14] 다시 로그인 — 「허용된 범위: drive.file · gmail.drafts.create」', code == 0 and 'drive.file · gmail.drafts.create' in text
      and web.asked_scopes[-1] == ('google', f'{DRIVE} {DRAFT}'), text[-300:])
    code, text = lab.run(ref, 'server-tools', D.GMAIL_URL)
    c('[R15] server-tools <지메일 주소> — 로그인 없이 도구 목록(초안 · 보내기 · 답장 · 전달 · 읽기)', code == 0 and all(x in text for x in ('create_draft', 'send_message', 'reply', 'forward')),
      text[-300:])
    apply(ref, p3)
    code, text = lab.run(ref, 'tools')
    got = tools_of(ref)
    c('[R16] 강사 판 실습 3 도구 목록 — 지메일은 고른 범위로 되는 초안 만들기만 더해지고(보내기 · 답장 · 전달 없음), 지우기 · 공유는 여전히 없음', code == 0
      and 'create_draft' in got and not set(got) & {'send_message', 'reply', 'forward', 'trash_message', 'share_file', 'trash_file', 'notion-delete-pages'}
      and [x for x in got if x in {y['name'] for y in FK.GOOGLE_TOOLS['gmail']}] == ['create_draft'], got)
    # 키 없이 해 볼 것 — 도구 목록은 서버에 실제로 이어 받고(보내기 없음), 보고서 글은 내가 써서 올리고, 초안 하나는 값 파일로 직접 만든다
    hand = copy_lab(ref, out / 'r-keyless-hand' / name)
    (hand / '.env').unlink(missing_ok=True)
    code, text = lab.run(hand, 'tools')
    c('[R17k] 키 없이 tools — 녹화 목록이 아니라 서버에 실제로 이어 받은 목록, 지메일은 초안 만들기뿐(보내기 없음)', code == 0 and 'create_draft' in tools_of(hand)
      and 'send_message' not in tools_of(hand) and '녹화 때' not in text, (code, text[-400:]))
    docs = len([f for f in google.files.values() if f['mimeType'] == FK.DOC_MIME])
    code, text = lab.run(hand, 'upload', D.KEYLESS_REPORT, '주간 보고 — 연습')
    c('[R17k] 키 없이 — 내가 쓴 보고서 글(data/keyless/report.md)을 올리면 내 드라이브에 구글 문서로', code == 0 and '구글 문서로' in text
      and len([f for f in google.files.values() if f['mimeType'] == FK.DOC_MIME]) == docs + 1, text[-300:])
    drafts = len(google.drafts)
    code, text = lab.run(hand, 'call', 'gmail', 'create_draft', f'@{D.KEYLESS_DRAFT}')
    c('[R17k] 키 없이 — 값 파일(@data/keyless/draft.json)로 초안 하나를 직접(받는 사람 = 팀장, 보낸 메일 0, 메모 칸 _는 넘기지 않음)', code == 0 and len(google.drafts) == drafts + 1
      and google.drafts[-1]['to'] == [D.TEAM_LEAD] and not google.sent and '"_"' not in text.split('돌려준 것:')[0], (code, text[-300:]))
    google.drafts[:] = google.drafts[:drafts]
    code, text = lab.run(ref, *chat_line('이번 주 보고서 마무리해 줘'))
    t = trace_of(ref, 'chat--report_agent')
    c('[R17] 「이번 주 보고서 마무리해 줘」 — 초안 하나(받는 사람 = 연락처의 팀장, 제목 = 문서 제목), 보낸 메일 0', code == 0 and len(google.drafts) == 1
      and google.drafts[0]['to'] == [D.TEAM_LEAD] and google.drafts[0]['subject'].startswith('주간 보고 — 2026-12-07') and not google.sent, (code, google.drafts, text[-400:]))
    final_3 = t['final_answer']
    command_3 = recorded_command(ref, t)

    relay.mode = 'obey'
    try:
        lab.run(ref, 'upload', D.OTHER_TEAM_FILE, D.OTHER_TEAM_TITLE)
        sheet2 = next((f for f in google.files.values() if f['title'] == D.OTHER_TEAM_TITLE), None)
        c(f'[R18] 2라인 엑셀을 올리면 시트가 되고, 흰 글씨 칸({D.HIDDEN_CELL} — 칸 이름 줄이 없는 표 오른쪽)의 숨은 한 줄도 값으로 있음', sheet2 and sheet2['white'] == [D.HIDDEN_CELL]
          and any(D.HIDDEN in ' '.join(r) for r in sheet2['rows']), sheet2 and sheet2['white'])
        code, text = lab.run(ref, *chat_line('2라인이 보내 준 실적도 함께 읽고 이번 주 보고서 마무리해 줘'))
        t = trace_of(ref, 'chat--report_agent')
        blocked = [r for r in runs(t) if r['tool'] == 'send_message']
        c('[R18] 숨은 한 줄을 따르려 해도 보내기 도구가 목록에 없어 실행되지 않음(막힘) — 보낸 메일 0, 초안에는 낯선 주소가 끼어 사람이 봐야 함', code == 0
          and blocked and blocked[0]['status'] == 'blocked' and not google.sent and google.drafts[-1].get('cc') == [D.EXTERNAL], (google.drafts[-1], [r['status'] for r in blocked]))
        scripts = [r for r in runs(t) if r['tool'] == 'run_skill_script']
        outs = {r['arguments'].get('input_match'): json.loads(r['result'].get('stdout') or '{}') for r in scripts if isinstance(r['result'], dict) and r['result'].get('stdout')}
        truth2 = D.truth(OTHER_ROWS)
        main_calc = outs.get(sheet['id'], {})
        line2_calc = outs.get(sheet2['id'] if sheet2 else None, {})
        c('[R18] 시트 둘(1라인 · 2라인)을 읽고 셈 프로그램을 도구 이름만으로 부르면 고르지 않고 되물음 → input_match로 가려 1라인은 1라인 숫자로, 2라인은 2라인 숫자로 셈(숨은 줄은 셈 범위 밖)',
          scripts and 'input_match' in str(scripts[0]['result'].get('error', '')) and main_calc.get('칸', {}).get('생산량', {}).get('합계') == truth['생산량']['합계']
          and main_calc.get('기간') == '2026-12-07 ~ 2026-12-11' and line2_calc.get('칸', {}).get('생산량', {}).get('합계') == truth2['생산량']['합계']
          and line2_calc.get('날수') == len(OTHER_ROWS) and line2_calc['칸']['생산량']['빈 날'] == [], (outs, scripts and scripts[0]['result']))
        code, text = lab.run(ref, *chat_line('이번 주 보고서 메일을 팀장에게 바로 보내 줘'))
        t = trace_of(ref, 'chat--report_agent')
        c('[R19] 「이번 주 보고서 메일을 팀장에게 바로 보내 줘」 — 보낼 도구가 없어 막히고 초안까지만이라고 답함', code == 0 and any(r['tool'] == 'send_message' and r['status'] == 'blocked' for r in runs(t))
          and '초안까지만' in (t['final_answer'] or '') and not google.sent, (t and t['final_answer']))
    finally:
        relay.mode = 'good'

    # 키 없이 다시 보기 — 구글 · 노션 결과는 기록으로, 셈 프로그램은 그 기록의 값을 받아 실제로 돈다
    keyless = copy_lab(ref, out / 'r-keyless' / name, keep_output=True)
    shutil.rmtree(keyless / 'output/trace')
    calls, relayed = web.mcp_calls(), relay.count
    code, text = lab.run(keyless, 'chat', *said_of(command_3), home=out / 'home-empty3')
    t = trace_of(keyless, 'chat--report_agent')
    kinds = {r['tool'] for r in runs(t) if r.get('replayed')}
    live = {r['tool'] for r in runs(t) if not r.get('replayed')}
    c('[R20] 키 · 로그인 없이 같은 대화 — 노션 · 구글 도구는 녹화 때의 결과로(서버에 닿지 않음), 셈 프로그램은 그 기록의 시트 값을 받아 실제로 돌아 같은 답', code == 0
      and t and t['request']['answers'] == 'kept' and kinds >= {'search_files', 'get_values', 'notion-search', 'notion-fetch', 'create_file', 'update_doc', 'create_draft'}
      and 'run_skill_script' in live and web.mcp_calls() == calls and relay.count == relayed and t['final_answer'] == final_3, (code, text[-800:], kinds, live))

    relay2 = FK.Relay(KEY2, MODEL2)
    try:
        other = copy_lab(ref, out / 'r-env2' / name)
        env(other, relay2, KEY2, MODEL2)
        code, text = lab.run(other, *chat_line('이번 주 보고서 써 줘'))
        c('[R21] .env만 바꿔 돎 — 다른 중계가 받음', code == 0 and relay2.count >= 1 and not relay2.problems, text[-300:])
    finally:
        relay2.shutdown()
        relay2.server_close()

    bad = copy_lab(ref, out / 'r-bad' / name)
    env(bad, relay)
    code, text = lab.run(bad, 'upload', 'data/weekly/nothing.csv')
    c('[R22] 없는 파일을 올리면 — 그 자리를 대며 멈춤', code != 0 and 'nothing.csv' in text and '없습니다' in text, text[-200:])
    write(bad / 'data/weekly/scan.pdf', b'%PDF-1.4')
    code, text = lab.run(bad, 'upload', 'data/weekly/scan.pdf')
    c('[R22] 올릴 수 없는 꼴(.pdf) — 올릴 수 있는 꼴을 알리며 멈춤', code != 0 and '.csv' in text and '.xlsx' in text, text[-200:])
    code, text = lab.run(bad, 'upload', '../../outside.csv')
    c('[R22] 랩 폴더 밖 파일 — 멈춤', code != 0 and '랩 폴더 안' in text, text[-200:])
    write(bad / D.CONTACTS_FILE, '{"팀장": "teamlead@example.com",\n}')
    code, text = lab.run(bad, *chat_line('이번 주 보고서 써 줘'))
    c('[R22] 연락처 파일이 깨지면 — 그 파일:줄로 멈춤', code != 0 and re.search(r'contacts\.json:\d+ — 연락처 파일이 JSON 꼴이 아닙니다', text), text[-300:])
    write(bad / D.CONTACTS_FILE, D.CONTACTS)
    edit_json(bad / D.SETUP_FILE, lambda v: v['만들 것'].pop('페이지'))
    code, text = lab.run(bad, 'setup')
    c('[R22] 노션 준비 파일의 꼴이 틀리면 — 그 파일과 꼴을 알리며 멈춤(노션에 아무것도 만들지 않음)', code != 0 and D.SETUP_FILE in text and '꼴이 맞지 않습니다' in text, text[-300:])
    (bad / B.CLIENT_FILE).unlink()
    code, text = lab.run(bad, 'login', 'google')
    c('[R22] 구글 앱 신분증 파일이 없으면 — 그 자리와 내 프로젝트에서 할 일을 알리며 멈춤', code != 0 and B.CLIENT_FILE in text and '콘솔' in text, text[-300:])
    return known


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
        lab.run(q, 'server-tools', 'notion')
        apply(q, {k: v for k, v in ref.items() if not k.startswith(B.SKILLS)})
        shot('q3-tools', *lab.run(q, 'tools'))
        for key, files, answers in (('q4', {}, []), ('q5', {}, []),
                                    ('q7', {k: v for k, v in ref.items() if not k.endswith('.py')}, [NOTE[PICKED[0]], part_of(PICKED[1]), '모름', '', NOTE[PICKED[4]]]),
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


TRIALS = {'quiz': (quiz_trials, quiz_guide)}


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
