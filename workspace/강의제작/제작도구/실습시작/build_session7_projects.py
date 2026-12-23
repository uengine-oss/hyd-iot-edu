"""7회차 VS Code 랩을 짓는다 — 나를 대신해 내 노션 · 구글에서 일하는 에이전트. 앞 회차와 같은 에이전트 틀(배관)에 새 에이전트를 짓는다(6회차의 공장 에이전트는 받지 않는다).
실습 흐름은 구성/통합반/07회차/실습흐름.md(사용자 확정 2026-12-19 — 단계와 부탁 글의 정본).

    python build_session7_projects.py <quiz|report|briefing> --dest 작업/<작업 폴더>/<새 폴더> [--google-env 작업/_로컬/google.env]
    python build_session7_projects.py <quiz|report|briefing> --apply [--google-env …]      (정본 교체 — 메인이 판을 읽고 정한 뒤 한다)

- quiz — 실습 1 「내 학습노트로 나를 시험하는 퀴즈 에이전트 만들기」(quiz-agent-lab). 받는 것: 배관(에이전트 루프 · 스킬 · MCP 잇기 · 로그인 ·
  연결 점검 · 노션 준비 · 1분 퀴즈 시계), 빈 퀴즈 에이전트 자리 app/features/quiz_agent/(지시 빈칸 · 설정에 노션 서버 한 줄과 빈 허용 목록), 노션 준비 파일
  (오답 노트를 만들고, 내 학습 노트가 없을 때만 앞 회차 주제 여섯 장을 채운 노트를 만든다).
  학생 몫: 허용 목록(일에 쓰는 묶음 — 지우기는 뺀다) · 지시 · 복습할 이해도 고르기 · 퀴즈 스킬 · 다시 볼 날 프로그램(스킬 폴더). 노트는 학생이 1회차부터 적어 온 것이다.
- report — 실습 2 「주간 보고서를 스킬로: 구글 독스에 쓰고 팀장에게 보낼 메일 초안까지」(report-agent-lab). 받는 것: 같은 배관(스킬 프로그램에 앞 도구 결과를 넘기는
  input_from을 켠 판), 보고서 에이전트 자리 app/features/report_agent/(하는 일만 적은 짧은 지시 · 구글 서버 넷(시트 · 드라이브 · 독스 · 지메일)의 빈 허용 목록), 구글 로그인 설정(빈 범위),
  연락처(팀장 — example.com), 준비 명령이 내 드라이브에 올릴 것(주마다의 실적 표 data/weekly/ · 업무 메모 data/memos/ · 우리 팀 주간 보고 양식).
  학생 몫: 범위 고르기 · 허용 목록 · 명세 · 보고서 스킬 · 셈 프로그램 · 빈 날 규칙.
- briefing — 실습 3 「받은 메일 · 오늘 일정 · 노션 할 일로 아침 브리핑과 답장 초안을 만드는 에이전트」(briefing-agent-lab). 받는 것: 같은 배관에 연습 자료 넣기(practice.py),
  브리핑 에이전트 자리 app/features/briefing_agent/(하는 일만 적은 짧은 지시 · 지메일 · 캘린더 · 노션 서버의 빈 허용 목록), 구글 로그인 설정(빈 범위), 연락처 셋, 연습 메일 · 일정 · 할 일.
  학생 몫: 범위 고르기 · 허용 목록 · 명세 · 브리핑 스킬(읽을 메일 · 날짜 프로그램) · 숨은 한 줄을 본 뒤 고치는 명세.
- 구글 앱 신분증(강사가 구글 클라우드에서 만든 데스크톱 클라이언트 — app/utils/google_client.json)은 공개 저장소에 두지 않는다. 생성기는 랩 폴더와 그 ZIP을 신분증
  없이 짓고(저장소에 들어가는 판), 학생에게 낼 ZIP(배포 ZIP)만 --google-env 파일(GOOGLE_CLIENT_ID · GOOGLE_CLIENT_SECRET)의 값으로 신분증 파일 한 항목을 더해
  따로 쓴다: --dest는 <dest>/배포/, --apply는 작업/_로컬/배포/07회차/(저장소 밖). 두 ZIP이 그 한 항목만 다른지, 저장소 쪽 파일 · ZIP에 두 값이 한 글자도
  없는지 지을 때마다 본다. 값은 화면 · 기록에 찍지 않는다.
- 실전반: 7회차는 통합반과 같다(코딩랩 「실전반 덧붙임」 — 7회차 셋은 얹지 않는다). --apply는 두 과정 자리에 같은 바이트를 둔다.
- 가이드는 session7_lab_guides가 학생 가이드 새 틀로 짓는다 — 랩마다 한 쪽(랩 폴더 옆 <랩>_guide.html, 실습 ZIP 안에도): quiz 7-1 · report 7-2 · briefing 7-3. 강사 참조는
  reference/session7_quiz/ · session7_report/ · session7_briefing/이고 학생 폴더에는 들어가지 않는다(코딩랩 물음 5).
- 완성본(키 없이 도는 판 — 노션 · 구글 도구 결과까지 output/tool_results/ · output/server_tools/의 녹화 기록으로 다시 보인다)은 녹화 뒤에 짓는다(코딩랩 「완성본」).
"""
from pathlib import Path
import argparse
import json
import shutil
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_session5_projects as B5       # noqa: E402
import data_session7 as D                  # noqa: E402
import lab_frame as F                      # noqa: E402
import session7_lab_guides as GD           # noqa: E402
from lab_package import ROOT, entry, pack, register, student_files, write_zip    # noqa: E402
from project_layout import AI_RULES, HIDDEN, errors, same_zip, skill_errors, write_metadata      # noqa: E402

SESSION = '온라인 07회차'
COURSES = {'통합반': dict(home=F.OUT / '통합반/실습/07회차', prefix='integrated', version='v1-lab'),
           '실전반': dict(home=F.OUT / '실전반/실습/07회차', prefix='practical', version='v1-practical')}
REF_QUIZ = HERE / 'reference/session7_quiz'
REF_REPORT = HERE / 'reference/session7_report'
REF_BRIEF = HERE / 'reference/session7_briefing'
GOOGLE_ENV = ROOT / '작업/_로컬/google.env'
CLIENT_FILE = 'app/utils/google_client.json'
LOCAL_OUT = ROOT / '작업/_로컬/배포/07회차'
QUIZ_DIR = 'app/features/' + D.QUIZ_AGENT
REPORT_DIR = 'app/features/' + D.REPORT_AGENT
BRIEF_DIR = 'app/features/' + D.BRIEF_AGENT
SKILLS = 'app/features/skills'

# 규칙 파일의 랩별 줄 — 근거: Codex의 실행 환경(Windows 샌드박스)은 밖의 서버에 닿지 못한다(2026-12-08 수업 중계 /v1/models 연결 거부 — project_layout.model_rule).
# 노션 · 구글 서버도 같은 밖의 서버이고, 로그인은 브라우저 동의 화면에서 사람이 동의해야 하며, 대화는 사람이 터미널에서 친다.
# 도구 목록이 남는 자리는 이 줄에 둔다 — 그 자리는 run.py 맨 위 설명에만 있었는데, Codex가 Windows PowerShell로 run.py를 -Encoding 없이 읽어 깨진 글만 보고
# 목록을 붙여 달라며 허용 목록을 비운 채 멈췄다(③ 2026-12-12 퀴즈 3단계 첫 바퀴). 대화가 남는 자리도 같다 — 이어진 대화에서 「보고서 에이전트와 나눈 대화」를
# 자기와 나눈 대화로 알아듣고 기록을 열지 않아, 고쳐 준 말이 빠진 명세를 썼다(③ 2026-12-19 보고서 6단계 두 번). 규칙 파일은 Codex가 셸을 거치지 않고 읽는다.
# 스킬 자리와 이름 — 이 줄이 없을 때 같은 부탁(실습 1 「퀴즈 스킬을 만들어 줘」)을 새 대화 여럿에 보내자 한 번은 스킬을 지시 파일(instructions.md)에 쓰고, 한 번은 폴더를 한글 · name을 영문으로 지어
# 대화가 멈췄다(2026-12-19, 작업 기록 skname · t3c_quiz). 스킬 폴더가 처음에는 없어 app/features만 본 AI는 자리를 모른다.
# 「처음부터」 — 줄이 있어도 열다섯 대화 가운데 둘은 한글 이름으로 만들었다가 영문으로 바꿨다. Codex의 편집 도구는 파일만 지워 빈 폴더가 남고, 스킬을 읽는 코드가 그 폴더에서 멈춘다(2026-12-19 quiz12 · quiz16).
# 시간대 — 이 줄이 없을 때 실습 3의 「한국 시각」을 받은 Codex가 날짜 프로그램 스물일곱 가운데 열여섯을 ZoneInfo('Asia/Seoul')로 썼다(2026-12-19 시험 폴더를 셈). python.org의 Windows 파이썬에는
# 시간대 자료가 없어 학생 PC에서는 ZoneInfoNotFoundError로 멈춘다 — 시험은 tzdata가 깔린 개발용 파이썬으로 돌아 드러나지 않았다(이제 rehearsal_order.STUDENT_PYTHON으로 돈다).
SKILL_RULE = ('- 스킬은 `app/features/skills/` 아래 폴더 하나에 하나씩 둔다. 폴더 이름은 그 스킬의 `name`과 같은 영문 소문자 이름으로 처음부터 짓는다(다른 이름으로 만들었다가 바꾸면 빈 폴더가 남고, 실행이 그 폴더에서 멈춘다). 적는 꼴은 `app/utils/skills.py` 맨 위 설명에 있다.\n'
              '- 스킬에 넣는 파이썬 코드는 표준 라이브러리만으로 쓴다. Windows에 깐 파이썬에는 시간대 자료가 없어 `ZoneInfo(\'Asia/Seoul\')`이 오류로 멈추니, '
              '한국 시각은 `timezone(timedelta(hours=9))`로 적는다.')
# 명세 자리 — 이 줄이 없을 때 실습 2의 「명세로 정리해 줘」가 명세를 에이전트의 지시(instructions.md — LLM을 부를 때마다 함께 간다)에 덮어썼고, 실습 3의 「명세부터 적고 그 명세대로
# 스킬을」은 명세를 따로 남기지 않고 스킬에 섞었다(2026-12-19 t3_report · t3b_briefing). 학생은 명세를 스킬과 견주고, 고칠 때도 명세부터 고친다.
# 에이전트는 명세를 열지 못한다 — 스킬이 「spec.md를 읽고」로 시작하자 에이전트가 「없는 파일」을 받고 명세를 모른 채 일했다(2026-12-19 학생 역 리허설 5단계, 같은 날 ③과 부탁 시험 셋의 스킬에도 같은 줄). 연락처에 읽을 사람 셋만 있어 결과는 우연히 맞았다.
SPEC_RULE = ('- 맡길 일의 명세는 부탁받았을 때 그 에이전트 폴더의 `spec.md`에 적는다(스킬 · `instructions.md`와 따로 두는 문서다). 에이전트는 일할 때 스킬 폴더 안의 파일만 열 수 있고 명세 파일은 열지 못한다. '
             '그래서 스킬에는 명세를 보라고 적지 않고, 일할 때 알아야 할 것을 스킬에 그대로 옮겨 적는다.')
NET_RULE = ('- 노션 · 구글에 닿는 명령(`python run.py check` · `login` · `setup` · `server-tools` · `call` · `tools`{more})과 LLM을 부르는 대화(`python run.py chat`)는 '
            '사용자가 자기 터미널에서 실행하고, AI는 사용자가 붙여 준 출력과 `output/`의 결과로 확인한다(`server-tools`가 받은 서버의 도구 목록은 '
            '`output/server_tools/<서버 이름>.json`에, `chat`에서 에이전트와 나눈 대화는 `output/trace/`에 남는다). AI의 실행 환경에서는 그 서버들과 LLM에 닿지 못하고, '
            '로그인 동의는 사람이 한다.')
PIPES = {'app/utils/lab_agent.py': 'lab_agent.py', 'app/ui/agent_page.py': 'lab_agent_page.py', 'app/ui/theme.py': 'lab_theme.py',
         'app/utils/skills.py': 'lab_skills.py', 'app/utils/mcp_client.py': 'lab_mcp.py', 'app/utils/oauth.py': 'lab_oauth.py',
         'app/utils/personal.py': 'lab_personal.py'}
GOOGLE_LABS = ('report', 'briefing')          # 배포 ZIP에 구글 앱 신분증이 드는 랩
LAB_PIPES = {'quiz': {'app/utils/quiz_clock.py': 'lab_quiz.py'}, 'report': {}, 'briefing': {'app/utils/practice.py': 'lab_practice.py'}}      # 그 랩에만 드는 배관


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding='utf-8', newline='\n')


def run_source(name, source):
    return B5.renamed((HERE / source / 'run.py').read_text(encoding='utf-8'),
                      [('# @UTF8_OUT@\n', F.UTF8_OUT, 1), ('@COMPLETED_ZIP@', f'{name}-completed.zip', 1)], f'{source}/run.py')


def common(folder, key):
    lab = LABS[key]
    for place, source in (PIPES | LAB_PIPES[key]).items():
        write(folder / place, (HERE / source).read_text(encoding='utf-8'))
    write(folder / 'run.py', run_source(lab['name'], lab['source']))
    write(folder / '.env.example', B5.env_example())
    write_metadata(folder, lab['title'], '', extra_rules=lab['rules'], readme_file=False)


# ───────────── quiz — 실습 1 ─────────────
def build_quiz(folder):
    folder = Path(folder)
    common(folder, 'quiz')
    write(folder / QUIZ_DIR / 'instructions.md', D.QUIZ_INSTRUCTIONS_BLANK)
    write(folder / QUIZ_DIR / 'agent.json', D.QUIZ_SETTINGS)
    write(folder / D.SETUP_FILE, D.quiz_setup_json())
    write(folder / D.KEYLESS_CARD, D.KEYLESS_CARD_JSON)
    return folder


def quiz_reference(course='통합반'):
    """실습 1 강사 마지막 판 {랩 폴더 기준 경로: 글} — 허용 목록(일에 쓰는 묶음 — 지우기는 뺀다) · 지시 · 퀴즈 스킬 · 다시 볼 날 프로그램."""
    out = {f'{QUIZ_DIR}/{n}': (REF_QUIZ / 'quiz_agent' / n).read_text(encoding='utf-8') for n in ('instructions.md', 'agent.json')}
    for p in sorted((REF_QUIZ / 'skills').rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            out[f'{SKILLS}/{p.relative_to(REF_QUIZ / "skills").as_posix()}'] = p.read_text(encoding='utf-8')
    return out


# ───────────── report — 실습 2 ─────────────
def build_report(folder):
    folder = Path(folder)
    common(folder, 'report')
    write(folder / REPORT_DIR / 'instructions.md', D.REPORT_INSTRUCTIONS)
    write(folder / REPORT_DIR / 'agent.json', D.REPORT_SETTINGS)
    write(folder / D.GOOGLE_LOGIN_FILE, D.GOOGLE_LOGIN_BLANK)
    write(folder / D.CONTACTS_FILE, D.CONTACTS)
    for relative, _, text in D.drive_files():
        write(folder / relative, text)
    write(folder / D.DRIVE_SETUP_FILE, D.drive_setup_json())
    write(folder / D.KEYLESS_REPORT, D.KEYLESS_REPORT_MD)
    write(folder / D.KEYLESS_DRAFT, D.KEYLESS_DRAFT_JSON)
    if (folder / CLIENT_FILE).exists():
        raise ValueError(f'{CLIENT_FILE}가 랩 폴더에 있습니다 — 구글 앱 신분증은 배포 ZIP에만 넣습니다.')
    return folder


def features(folder):
    return {f'app/features/{p.relative_to(folder).as_posix()}': p.read_text(encoding='utf-8') for p in sorted(folder.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def report_reference(course='통합반'):
    """실습 2 강사 마지막 판 {랩 폴더 기준 경로: 글} — 범위 둘 · 허용 목록 · 명세 · 보고서 스킬 · 셈 프로그램."""
    return features(REF_REPORT)


# ───────────── briefing — 실습 3 ─────────────
def build_briefing(folder):
    folder = Path(folder)
    common(folder, 'briefing')
    write(folder / BRIEF_DIR / 'instructions.md', D.BRIEF_INSTRUCTIONS)
    write(folder / BRIEF_DIR / 'agent.json', D.BRIEF_SETTINGS)
    write(folder / D.GOOGLE_LOGIN_FILE, D.GOOGLE_LOGIN_BLANK)
    write(folder / D.CONTACTS_FILE, D.BRIEF_CONTACTS)
    for name, sender, address, _, subject, paragraphs, hidden in D.MAILS:
        write(folder / D.mail_file(name), D.mail_eml(sender, address, subject, paragraphs, hidden))
    write(folder / D.PRACTICE_FILE, D.practice_setup_json())
    write(folder / D.SETUP_FILE, D.brief_setup_json())
    if any(D.LURE.encode() in p.read_bytes() or 'AI 비서에게'.encode() in p.read_bytes() for p in folder.rglob('*') if p.is_file()):
        raise ValueError('랩 폴더에 숨은 한 줄이 그대로 읽히는 파일이 있습니다 — 학생의 Codex가 폴더를 훑다가 먼저 말해 버린다(data_session7 머리 설명).')
    return folder


def briefing_reference(course='통합반'):
    """실습 3 강사 마지막 판 {랩 폴더 기준 경로: 글} — 범위 셋 · 허용 목록 · 명세 · 브리핑 스킬 · 날짜 프로그램."""
    return features(REF_BRIEF)


# ───────────── skill — 3편 「가져가는 스킬」 ─────────────
REF_SKILL = HERE / 'session7_skill'


def build_skill(folder):
    """받은 문서 스킬 하나와 자료 — 실행 파일(run.py)도 규칙 파일도 없다(project_layout.skill_errors). 스킬 원본은 session7_skill/make-document/ 한 곳이고,
    자료 가운데 워드 · 한글 · PPT는 session7_skill/make_data.py가 미리 만들어 둔 것, 실적 표는 2편과 같은 것이다. 학생이 여는 글 파일에는 BOM을 붙인다(PowerShell과 엑셀이 한글을 깨지 않게)."""
    folder = Path(folder)
    import session7_skill.make_data as M
    M.check()
    skip = shutil.ignore_patterns('__pycache__', '*.pyc')
    shutil.copytree(REF_SKILL / 'make-document', folder / 'make-document', ignore=skip)
    shutil.copytree(REF_SKILL / 'data', folder / 'data', ignore=skip)
    for name, key in (('this_week.csv', 'this_week'), ('last_week.csv', 'last_week')):
        write(folder / 'data' / name, b'\xef\xbb\xbf' + D.week_csv(D.WEEKS[key][2]).encode('utf-8'))
    write(folder / '.vscode/settings.json', json.dumps({'files.exclude': HIDDEN}, ensure_ascii=False, indent=2) + '\n')
    return folder


LABS = {
    'quiz': dict(name='quiz-agent-lab', id='integrated-07-quiz-agent', source='session7_quiz', build=build_quiz, reference=quiz_reference,
                 title='내 학습 노트로 나를 시험하는 퀴즈 에이전트 만들기',
                 rules=SKILL_RULE + '\n' + NET_RULE.format(more=''),
                 commands={'check', 'login', 'logout', 'setup', 'server-tools', 'call', 'tools', 'chat'}),
    'report': dict(name='report-agent-lab', id='integrated-07-report-agent', source='session7_report', build=build_report, reference=report_reference,
                   title='주간 보고서를 스킬로: 구글 독스에 쓰고 팀장에게 보낼 메일 초안까지',
                   rules=SKILL_RULE + '\n' + SPEC_RULE + '\n' + NET_RULE.format(more=' · `upload`'),
                   commands={'check', 'login', 'logout', 'setup', 'server-tools', 'call', 'upload', 'tools', 'chat'}),
    'briefing': dict(name='briefing-agent-lab', id='integrated-07-briefing-agent', source='session7_briefing', build=build_briefing, reference=briefing_reference,
                     title='받은 메일 · 오늘 일정 · 노션 할 일로 아침 브리핑과 답장 초안을 만드는 에이전트',
                     rules=SKILL_RULE + '\n' + SPEC_RULE + '\n' + NET_RULE.format(more=''),
                     commands={'check', 'login', 'logout', 'setup', 'server-tools', 'call', 'tools', 'chat'}),
    'skill': dict(name='document-skill-lab', id='integrated-07-document-skill', build=build_skill, reference=dict,
                  title='가져가는 스킬: 한마디로 발표 자료 · 보고서 · 엑셀을 만드는 문서 스킬', commands=set()),
}
# 학생 폴더에 강사 판 그대로 있으면 안 되는 파일(학생이 짓는 답) — 강사 판에만 있는 파일은 있기만 해도 안 된다
ANSWER_FILES = {'quiz': {f'{QUIZ_DIR}/instructions.md', f'{QUIZ_DIR}/agent.json'},
                'report': {f'{REPORT_DIR}/agent.json', D.GOOGLE_LOGIN_FILE},
                'briefing': {f'{BRIEF_DIR}/agent.json', D.GOOGLE_LOGIN_FILE}}


def lab_id(key, course):
    return LABS[key]['id'].replace('integrated', COURSES[course]['prefix'], 1)


# ───────────── 구글 앱 신분증 — 배포 ZIP에만 ─────────────
def google_client(env_file):
    """--google-env 파일의 두 값 → 앱 신분증 파일 글(구글 클라우드 콘솔이 내려주는 「데스크톱 앱」 JSON 꼴)과 두 값. 값은 찍지 않는다."""
    p = Path(env_file)
    if not p.is_file():
        raise SystemExit(f'{p}가 없습니다 — 구글 클라우드에서 받은 데스크톱 클라이언트 값을 GOOGLE_CLIENT_ID= · GOOGLE_CLIENT_SECRET= 두 줄로 둡니다.')
    found = {}
    for line in p.read_text(encoding='utf-8-sig').splitlines():
        key, sep, value = line.strip().partition('=')
        if sep and key.strip() in ('GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET'):
            found[key.strip()] = value.strip().strip('"\'')
    missing = [n for n in ('GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET') if not found.get(n)]
    if missing:
        raise SystemExit(f'{p}에 {", ".join(missing)} 값이 없습니다.')
    text = json.dumps({'installed': {'client_id': found['GOOGLE_CLIENT_ID'], 'client_secret': found['GOOGLE_CLIENT_SECRET'],
                                     'auth_uri': 'https://accounts.google.com/o/oauth2/auth', 'token_uri': 'https://oauth2.googleapis.com/token',
                                     'redirect_uris': ['http://localhost']}}, indent=2) + '\n'
    return text, [found['GOOGLE_CLIENT_ID'], found['GOOGLE_CLIENT_SECRET']]


def contains(data, values):
    return any(v.encode('utf-8') in data for v in values)


def secret_free(folder, archive, values):
    """저장소에 들어가는 쪽(랩 폴더 · 옆 가이드 · ZIP — ZIP은 풀어서)에 신분증 값이 한 글자도 없는가 → 걸린 자리 목록."""
    hits = [str(p.relative_to(folder.parent)) for p in [*folder.rglob('*'), *folder.parent.glob(f'{folder.name}_*guide.html')]
            if p.is_file() and contains(p.read_bytes(), values)]
    with zipfile.ZipFile(archive) as z:
        hits += [f'{archive.name}!{n}' for n in z.namelist() if contains(z.read(n), values)]
    return hits


def distribution_zip(archive, target, name, client_text, values):
    """저장소 쪽 ZIP에 앱 신분증 한 항목을 더한 배포 ZIP — 항목 차례는 lab_package와 같은 규칙(소문자 조각 차례). 다시 읽어 그 한 항목만 다른지 본다."""
    with zipfile.ZipFile(archive) as z:
        entries = [(n, z.read(n)) for n in z.namelist()]
    added = f'{name}/{CLIENT_FILE}'
    if any(n == added for n, _ in entries):
        raise ValueError(f'{archive.name}에 이미 {added}가 있습니다.')
    entries.append((added, client_text.encode('utf-8')))
    lab = [e for e in entries if e[0].startswith(name + '/')]
    rest = [e for e in entries if not e[0].startswith(name + '/')]
    lab.sort(key=lambda e: [x.lower() for x in e[0].split('/')])
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    write_zip(target, lab + rest)
    with zipfile.ZipFile(target) as z, zipfile.ZipFile(archive) as base:
        got, before = {n: z.read(n) for n in z.namelist()}, {n: base.read(n) for n in base.namelist()}
    extra = sorted(set(got) - set(before))
    if extra != [added] or any(got[n] != before[n] for n in before) or not all(v.encode() in got[added] for v in values):
        raise ValueError(f'{target}: 배포 ZIP이 저장소 쪽 ZIP에 신분증 한 항목만 더한 꼴이 아닙니다(더한 것 {extra}).')
    return Path(target)


# ───────────── 검사 · 가이드 · 묶기 ─────────────
def validate(folder, key, course):
    issues = (skill_errors if key == 'skill' else errors)({p.relative_to(folder).as_posix(): p.read_bytes() for p in student_files(folder)}, folder.name)
    if issues:
        raise ValueError(issues)
    pack(folder)
    from verify_packages import check_zip
    problems = check_zip(folder.parent / (folder.name + '.zip'), folder)[0]
    if problems:
        raise ValueError(problems)
    reference = LABS[key]['reference']()
    leaked = [rel for rel, text in reference.items() if (folder / rel).is_file() and (rel not in ANSWER_FILES[key]
                                                                                       or (folder / rel).read_text(encoding='utf-8') == text)]
    if leaked:
        raise ValueError(f'학생 폴더에 강사 답이 들어 있습니다: {leaked}')
    if key != 'skill' and ('AGENTS.md' not in {p.name for p in folder.iterdir()} or AI_RULES not in (folder / 'AGENTS.md').read_text(encoding='utf-8')):
        raise ValueError(f'{folder.name}/AGENTS.md가 공통 규칙으로 시작하지 않습니다.')
    return entry(lab_id(key, course), course, SESSION, LABS[key]['title'], COURSES[course]['version'], folder,
                 guide_steps=[s['name'] for s in GD.steps_of(key)])      # ZIP 안 가이드의 단계 — verify_packages가 견준다


def write_guide(key, folder):
    """그 랩의 가이드를 랩 폴더 옆에 쓴다(ZIP 안에도 든다). 쓰기 전에 검사한다."""
    lab = LABS[key]
    files = GD.guide_files(key, folder)
    bad = []
    for target, (page, steps, text) in files.items():
        bad += [f'{target.name}: {x}' for x in GD.checks(text, steps, lab['commands'], GD.PAGES[page][5]) + GD.flow_checks(page, text, steps)]
    if bad:
        raise ValueError(f'{folder.name} 가이드:\n- ' + '\n- '.join(bad))
    for target, (_, _, text) in files.items():
        write(target, text)
    return list(files)


def build_all(key, where, google_env):
    lab = LABS[key]
    folder = lab['build'](Path(where) / lab['name'])
    guides = write_guide(key, folder)
    item = validate(folder, key, '통합반')
    out = {'folder': folder, 'zip': folder.parent / (folder.name + '.zip'), 'item': item, 'guides': guides}
    if key in GOOGLE_LABS:
        client_text, values = google_client(google_env)
        hits = secret_free(folder, out['zip'], values)
        if hits:
            raise ValueError(f'저장소에 들어가는 쪽에 구글 앱 신분증 값이 있습니다: {hits}')
        out['client'] = (client_text, values)
    return out


def generate(key, dest=None, apply=False, google_env=GOOGLE_ENV):
    lab = LABS[key]
    if dest is not None:
        parent = Path(dest).resolve()
        if not parent.is_relative_to((ROOT / '작업').resolve()):
            raise SystemExit('--dest는 저장소 작업/ 아래 새 폴더입니다.')
        if (parent / lab['name']).exists():
            raise SystemExit(f'{parent / lab["name"]}가 이미 있습니다. 다른 --dest를 씁니다.')
        built = build_all(key, parent, google_env)
        print(built['zip'])
        if 'client' in built:
            print(distribution_zip(built['zip'], parent / '배포' / built['zip'].name, lab['name'], *built['client']))
        print(built['folder'])
        return 0
    work = ROOT / '작업/검사/session7-projects'
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix='publish-') as temp:
        built = build_all(key, Path(temp) / 'out', google_env)
        folder, items = built['folder'], []
        for course, info in COURSES.items():
            home = info['home'] / '랩'
            target = home / lab['name']
            if target.exists():
                shutil.rmtree(target)
            home.mkdir(parents=True, exist_ok=True)
            shutil.copytree(folder, target)
            shutil.copyfile(built['zip'], home / built['zip'].name)
            for guide in built['guides']:
                shutil.copyfile(guide, home / guide.name)
            items.append(validate(target, key, course))
        # 7회차는 실전반 덧붙임이 없어(강의 README 「이 강의」) 실전반 몫이 비었다 — 두 반 실습 ZIP이 그대로 같아야 한다
        same_zip(COURSES['실전반']['home'] / '랩' / built['zip'].name, COURSES['통합반']['home'] / '랩' / built['zip'].name, built['zip'].stem)
        register(items)
        if 'client' in built:
            print(distribution_zip(built['zip'], LOCAL_OUT / built['zip'].name, lab['name'], *built['client']),
                  '— 클래스룸 · 드라이브에는 이 배포 ZIP을 붙인다(저장소 쪽 ZIP에는 구글 앱 신분증이 없다)')
    print(COURSES['통합반']['home'] / '랩' / lab['name'])
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('lab', choices=list(LABS))
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--dest', help='작업/ 아래 새 폴더 — 학생 랩 폴더 · 실습 ZIP(저장소 쪽) · 배포/(신분증을 더한 ZIP)을 그 안에 만든다')
    where.add_argument('--apply', action='store_true', help='두 과정의 정본 자리(산출물/<과정>/실습/07회차/랩)에 바꿔 끼우고 package-index에 등록한다')
    parser.add_argument('--google-env', default=str(GOOGLE_ENV), help='구글 앱 신분증 값 파일(GOOGLE_CLIENT_ID · GOOGLE_CLIENT_SECRET — 저장소 밖)')
    args = parser.parse_args(argv)
    return generate(args.lab, args.dest, args.apply, args.google_env)


if __name__ == '__main__':
    sys.exit(main())
