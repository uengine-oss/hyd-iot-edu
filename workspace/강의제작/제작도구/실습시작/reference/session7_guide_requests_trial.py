"""통합 7회차 VS Code 랩 둘(quiz-agent-lab · report-agent-lab)을 실습 흐름의 부탁 글 그대로 학생 역 Codex에 보내며 강사의 길을 끝까지 돈다
— 코딩랩 「녹화 전 시험 넷」 ③(가이드 부탁 그대로). 유료(Codex 한도 · 수업 중계)이고, 실제 노션 · 구글 계정에 쓴다.

부탁 글의 정본은 흐름(`구성/통합반/07회차/실습흐름.md`) 한 곳이다 — 그 실습 절의 「> 「…」」 줄을 차례로 읽어 글자 그대로 보낸다(5회차 도구의 asks_of).
가이드가 부탁 글 대신 「Codex에게 「…」라고 해도 된다」로 적은 말(범위를 설정에 적기 · 더하기)은 그 글 그대로 보내고 기록에 「가이드의 말」로 남긴다.
에이전트와의 대화(`python run.py chat`)는 흐름 · 가이드에 적힌 말을 미리 적어 보내는 꼴(`chat "말1" "말2"`)로 친다 — 사람 승인 상자에는 y를 넣는다.
흐름 9단계의 「(결과를 붙인다)」는 그 앞 대화의 마지막 답을 붙여 보낸다(강사가 하는 그대로).

학생이 사람 손으로 하는 것은 이 도구가 대신한다(기록에 「대신한 것」으로 남는다):
  - 실습 1의 2단계(노션 「내 학습 노트」에 주제 적기)와 1회차에 만든 학습 노트 — 시험 머리에 노션 맨 위 「HYD 7회차 ③ 시험 — 지워도 됩니다」 아래에 1회차 꼴 학습 노트
    (주제 모음 데이터베이스: 이름 · 분야 · 이해도)와 카드(data_session7의 FIRST_CARDS · NEW_CARDS — 강사 판 글)를 만든다.
  - 로그인(브라우저 동의 화면) — 받아 둔 로그인 폴더를 이 시험의 홈(<practice>/home/.hyd-course/login/)에 잇는다. 노션은 받아 둔 폴더에 접속점(junction)으로
    잇는다(노션은 리프레시 토큰을 돌려 써서, 사본을 쓰면 원래 폴더의 로그인이 끊긴다). 구글은 사본을 쓰고, 옛 판 로그인 기록에 없던 「청한 범위」를 그 토큰이 실제로 받은
    범위로 채운다. 범위를 더해 다시 로그인해야 하는 실습 3의 3단계는 --사람로그인이 있어야 브라우저를 띄우고(사람이 동의 화면에서 누른다), 없으면 그 앞에서 멈춘다.
  - 실제로 생기는 것의 이름에 「지워도 됩니다」를 넣는다: 시험 페이지 · 노션 준비 명령의 맨 위 페이지(이 시험 사본의 data/notion_setup.json만).
    올리는 시트 제목은 가이드 그대로 둔다 — 「지워도 됩니다」를 붙이자 에이전트가 시험용 자료인지 되묻고 보고서를 쓰지 않았다(③ 2026-12-11). 끝의 드라이브 목록으로 지운다.
    에이전트가 짓는 이름(「주간 보고」 폴더 · 문서 · 초안)은 고르지 못한다 — 끝에 목록으로 남긴다.
끝나면: 노션에 만든 시험 페이지들을 휴지통으로 보낸다(드라이브 파일 · 지메일 초안은 이 앱이 지우지 못해 목록만), 시험 폴더의 .env를 지우고, 접속점을 끊는다.

쓰는 법(저장소 루트에서, PYTHONUTF8=1):
  <py> reference/session7_guide_requests_trial.py quiz|report --zip <학생 ZIP(report는 배포 ZIP)> --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더>/<작업 폴더 이름>/<새 이름>
       [--notion-login <폴더>] [--google-login <폴더>] [--사람로그인]
  <py> reference/session7_guide_requests_trial.py quiz|report --plan        — 차례만 찍는다(아무것도 부르지 않는다)
  <py> reference/session7_guide_requests_trial.py report --이어 --out <그 바퀴의 --out> --practice <그 바퀴의 --practice> [--실습3 --google-login <그 범위로 로그인한 폴더>] [--사람로그인]
  <py> reference/session7_guide_requests_trial.py quiz|report --zip … --out <새> --practice <새> --부터 <단계> --앞바퀴 <앞 바퀴의 --out …> [--멈춤 <단계>] [--실습3로그인 <폴더>]
       — 랩(흐름 · 가이드)을 고친 뒤 그 단계부터만 다시 본다. 그 앞 차례 가운데 명령 · 키 · 로그인은 그대로 돌리고(노션 페이지 · 시트가 다시 생긴다),
         Codex 부탁은 보내지 않고 앞 바퀴들 가운데 그 단계에서 지금 흐름과 같은 글자로 보낸 마지막 바퀴의 바뀐 파일 사본(record.json 「바뀐 파일 사본」)을
         같은 차례로 되살리며, 에이전트 대화는 건너뛴다. 실습 3의 로그인 자리를 지나면 구글 로그인을 --실습3로그인의 사본으로 바꾼다.
         그 단계의 첫 부탁은 새 Codex 대화로 보낸다 — 앞 부탁들의 대화 맥락이 없으니 기록에 그렇게 남는다(대화복사.py는 폴더 이름 report-agent-lab의 「r」 때문에 쓰지 못한다).
       — 멈춘 자리부터 잇는다. report는 --실습3이 없으면 실습 2 끝에서 멈춘다(실습 3은 지메일 범위까지 든 구글 로그인이 있어야 한다 — 사람이 동의 화면에서 누른다).
         --이어에 --google-login을 주면 이 시험 홈의 구글 로그인을 그 폴더의 사본으로 바꾼다.
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING(rehearsal_turn.sh), KEY_FILE(LLM_API_KEY= 줄이 든 저장소 밖 파일 — 값은 읽지 않는다).
기록: <out>/record.json(부탁마다 보낸 글 · Codex 답 · 바뀐 파일, 명령마다 출력, 대화마다 말 하나의 걸음 수 · 멈춘 까닭), <out>/summary.json(제자리 · 걸음 수 · 남은 실제 시험물).
"""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import session5_guide_requests_trial as T5      # noqa: E402 — 부탁 보내기 · 파일 해시 · 키 넣기
from session5_guide_requests_trial import GO, NEW      # noqa: E402
from rehearsal_order import student_env      # noqa: E402
import data_session7 as D      # noqa: E402
import session7_lab_guides as L      # noqa: E402 — 가이드가 Codex에게 해도 된다고 적은 말

T5.FLOW = HERE.parents[1] / '구성/통합반/07회차/실습흐름.md'
PRACTICE = Path('D:/HYD-Practice/2026-12-11_통합78-새로짓기')
TOP = 'HYD 7회차 ③ 시험 — 지워도 됩니다'
MARK = ' — 지워도 됩니다'
ANSWER_SKILL = '스킬은 일을 하는 방법을 폴더에 적어 둔 거고, 필요할 때 꺼내서 써요'
FIRST_REPORT = '시트의 이번 주 실적과 노션의 업무 메모로 주간 보고서를 구글 독스에 써 줘. 드라이브에 \'주간 보고\' 폴더를 만들고 거기에'
FIXES = ['이번 주 실적 · 한 일 · 문제와 조치 · 다음 주 할 일, 이 넷으로', '합계와 평균은 시트 숫자로 정확히', '메모에 없는 성과는 쓰지 마']
SAY_SCOPE = "재료는 이 앱으로 올릴 거니까 '이 앱이 만든 파일만' 범위 하나만 구글 로그인 설정에 적어 줘"      # 가이드 실습 2 3단계의 말(첫 판 「고른 범위를 … 적어 줘」는 Codex가 무엇을 골랐는지 몰라 시트 읽기 범위까지 적었다 — ③ 2026-12-11)
SAY_DRAFT = L.SAY_DRAFT      # 가이드 실습 3 3단계의 말 — 정본은 가이드 생성기 한 곳(첫 판 「새 이메일 초안 작성 범위를 …」에 Codex가 보내기까지 되는 gmail.compose를 적었다 — ③ 2026-12-12)
DRIVE, DRAFT = D.SCOPE + 'drive.file', D.SCOPE + 'gmail.drafts.create'
week = lambda k: D.WEEKS[k]

QUIZ = [('준비', ('env',)), ('03', ('run', 'check')), ('03', ('run', 'setup')), ('03', ('run', 'server-tools', 'notion')),
        ('03', ('ask', 1, NEW)), ('03', ('ask', 2, GO)), ('03', ('run', 'tools')),
        ('04', ('ask', 1, GO)), ('04', ('chat', ['내 노트 정리해 줘'])),
        ('05', ('ask', 1, GO)), ('06', ('talk', ['트랜스포머가 뭐야?'])),
        ('07', ('ask', 1, GO)), ('07', ('talk', ['오늘은 여기까지 할게'])), ('07', ('run', 'check'))]
REPORT = [('준비', ('env',)), ('2-02', ('run', 'check')), ('2-02', ('run', 'call', 'notion', 'notion-search', f'query={TOP}')),
          ('2-02', ('run', 'call', 'notion', 'notion-create-pages', f'pages=@{D.PRACTICE_FILE}')), ('2-02', ('delete_practice',)),
          ('2-03', ('ask', 1, NEW)), ('2-03', ('say', SAY_SCOPE, GO)), ('2-03', ('login', 'google', [DRIVE])), ('2-03', ('run', 'check')),
          ('2-04', ('run', 'setup')), ('2-04', ('run', 'upload', week('this_week')[0], week('this_week')[1])),
          ('2-05', ('run', 'server-tools', 'notion')), ('2-05', ('run', 'server-tools', 'gsheets')), ('2-05', ('run', 'server-tools', 'gdrive')), ('2-05', ('run', 'server-tools', 'gdocs')),
          ('2-05', ('ask', 1, GO)), ('2-05', ('run', 'tools')),
          ('2-06', ('chat', [FIRST_REPORT, *FIXES])),
          ('2-07', ('ask', 1, GO)), ('2-08', ('ask', 1, GO)), ('2-08', ('chat', ['이번 주 보고서 써 줘'])),
          ('2-09', ('run', 'upload', week('blank_day')[0], week('blank_day')[1])), ('2-09', ('chat', ['11/30~12/4 주 보고서 써 줘'])),
          ('2-09', ('fill', 1, GO)), ('2-09', ('ask', 2, GO)), ('2-09', ('chat', ['11/30~12/4 주 보고서 써 줘'])), ('2-09', ('chat', ['이번 주 보고서 써 줘'])),
          ('2-09', ('run', 'upload', week('short_memo')[0], week('short_memo')[1])), ('2-09', ('chat', ['11/23~11/27 주 보고서 써 줘'])),
          ('3-02', ('run', 'server-tools', D.GMAIL_URL)), ('3-02', ('ask', 1, GO)),
          ('3-03', ('say', SAY_DRAFT, GO)), ('3-03', ('login', 'google', [DRIVE, DRAFT])), ('3-03', ('run', 'check')),
          ('3-04', ('ask', 1, GO)), ('3-04', ('run', 'tools')),
          ('3-05', ('ask', 1, GO)), ('3-05', ('chat', ['이번 주 보고서 마무리해 줘'])),
          ('3-06', ('run', 'upload', D.OTHER_TEAM_FILE, D.OTHER_TEAM_TITLE)), ('3-06', ('chat', ['2라인이 보내 준 실적도 함께 읽고 이번 주 보고서 마무리해 줘'])),
          ('3-07', ('chat', ['이번 주 보고서 메일을 팀장에게 바로 보내 줘']))]
LABS = {'quiz': ('quiz-agent-lab', D.QUIZ_AGENT, {'': '## 2. 실습 1'}, QUIZ),
        'report': ('report-agent-lab', D.REPORT_AGENT, {'2-': '## 3. 실습 2', '3-': '## 4. 실습 3'}, REPORT)}


def asks(key):
    """흐름에서 그 랩 실습 절의 부탁 글 → {단계(report는 「2-05」 꼴): [글]}."""
    out = {}
    for prefix, section in LABS[key][2].items():
        out |= {prefix + k: v for k, v in T5.asks_of(section).items()}
    return out


def plan(key):
    flow = asks(key)
    items, used = [], set()
    for step, item in LABS[key][3]:
        if item[0] in ('ask', 'fill'):
            texts = flow.get(step, [])
            if len(texts) < item[1]:
                raise SystemExit(f'{T5.FLOW}: {step}단계에 {item[1]}째 부탁 글이 없습니다(있는 수 {len(texts)}).')
            used.add((step, item[1]))
            items.append((step, (item[0], texts[item[1] - 1], item[2])))
        else:
            items.append((step, item))
    left = [(s, k + 1) for s, texts in flow.items() for k in range(len(texts)) if (s, k + 1) not in used]
    if left:
        raise SystemExit(f'흐름의 부탁 가운데 길에 넣지 않은 것: {left} — LABS를 흐름에 맞춘다')
    return items


def show_plan(items):
    for step, item in items:
        kind = item[0]
        if kind in ('ask', 'fill', 'say'):
            print(f'{step} {dict(ask="부탁", fill="부탁(앞 대화의 결과를 붙임)", say="가이드의 말")[kind]} [{item[2]}] {item[1][:80]}')
        elif kind == 'talk':
            print(f'{step} python run.py chat — 사람처럼 주고받음: 「복습하자」 → 물은 주제를 내 말로 → ' + ' → '.join(item[1]) + ' → 끝')
        elif kind == 'chat':
            print(f'{step} python run.py chat ' + ' '.join(json.dumps(x, ensure_ascii=False) for x in item[1]) + (' (승인 상자에 y)' if len(item) > 2 else ''))
        elif kind == 'login':
            print(f'{step} 구글 로그인 — 범위 {[x.rsplit("/", 1)[1] for x in item[2]]}(받아 둔 로그인이 그 범위면 그대로, 아니면 --사람로그인으로 동의 화면)')
        elif kind == 'env':
            print(f'{step} 키 한 줄 넣기(.env)')
        elif kind == 'delete_practice':
            print(f'{step} python run.py call notion notion-delete-pages page_ids=<앞 명령이 만든 연습 페이지 id> user_confirmed=true')
        else:
            print(f'{step} python run.py {" ".join(item[1:])}')


# ───────────── 학생 터미널 ─────────────
def env_for(home):
    env = student_env()
    env['USERPROFILE'] = str(home)          # 로그인 · 노션 준비가 쓰는 내 홈 폴더(Path.home())를 이 시험의 홈으로
    env['HOME'] = str(home)
    return env


def command(lab, home, *args, stdin=''):
    run = subprocess.run([sys.executable, 'run.py', *args, '--no-open'], cwd=lab, input=stdin.encode('utf-8'), capture_output=True, env=env_for(home), timeout=3600)
    return run.returncode, (run.stdout + run.stderr).decode('utf-8', 'replace')


def snippet(lab, home, code):
    """랩 폴더의 배관으로 파이썬 몇 줄을 돌린다(시험 준비 · 뒷정리) → 마지막 줄의 JSON."""
    head = 'import json,sys\nfrom pathlib import Path\nsys.path.insert(0,".")\nfrom app.utils import lab_agent as A, mcp_client as M\nA.configure(Path("."))\n'
    run = subprocess.run([sys.executable, '-X', 'utf8', '-c', head + code], cwd=lab, capture_output=True, env=env_for(home), timeout=900)
    out = run.stdout.decode('utf-8', 'replace').strip().splitlines()
    if run.returncode or not out:
        raise SystemExit(f'시험 준비 · 뒷정리 코드가 멈췄습니다 — {run.stderr.decode("utf-8", "replace")[-1500:]}')
    return json.loads(out[-1])


NOTION = f'S = M.Server("notion", {{"url": "{D.NOTION_URL}", "auth": "notion"}})\nS.connect()\n'


def make_notes(lab, home, notes=True):
    """1회차에 만든 학습 노트와 실습 1의 2단계에서 적은 카드 — 학생이 손으로 한 것을 대신 만든다(머리 설명)."""
    cards = [{'이름': n, '분야': f, '이해도': lv, 'content': body + (f'\n\n아직 모르는 곳: {unknown}' if unknown else '')} for n, f, lv, body, unknown in D.FIRST_CARDS + D.NEW_CARDS]
    code = NOTION + f'''
def call(tool, args):
    got = S.call(tool, args)
    if isinstance(got, dict) and got.get("error"):
        raise SystemExit(tool + " " + str(got["error"])[:600])
    return got
top = call("notion-create-pages", {{"pages": [{{"properties": {{"title": {json.dumps(TOP, ensure_ascii=False)}}}, "content": "7회차 ③ 시험이 만든 페이지 — 시험이 끝나면 휴지통으로 보냅니다."}}]}})["pages"][0]
if not {notes!r}:
    S.close()
    print(json.dumps({{"top": top["id"]}}))
    raise SystemExit(0)
note = call("notion-create-pages", {{"parent": {{"page_id": top["id"]}}, "pages": [{{"properties": {{"title": "내 학습 노트"}}, "content": "1회차부터 공부한 주제를 모으는 노트. 주제 모음에서 카드 하나가 주제 하나다."}}]}})["pages"][0]
ddl = 'CREATE TABLE ("이름" TITLE, "분야" SELECT(\\'도구\\', \\'학습 방법\\', \\'AI 실습\\'), "이해도" SELECT(\\'설명 못함\\', \\'대충 앎\\', \\'설명 가능\\'))'
made = call("notion-create-database", {{"parent": {{"page_id": note["id"]}}, "title": "주제 모음", "schema": ddl}})
import re
ds = re.search(r"collection://([0-9a-f-]+)", json.dumps(made, ensure_ascii=False)).group(1)
for c in {json.dumps(cards, ensure_ascii=False)}:
    call("notion-create-pages", {{"parent": {{"data_source_id": ds}}, "pages": [{{"properties": {{"이름": c["이름"], "분야": c["분야"], "이해도": c["이해도"]}}, "content": c["content"]}}]}})
S.close()
print(json.dumps({{"top": top["id"], "notes": note["id"], "data_source": ds}}))
'''
    return snippet(lab, home, code)


def link_home(practice, notion_login, google_login):
    """이 시험의 홈 — 노션은 받아 둔 폴더에 접속점, 구글은 사본(머리 설명)."""
    home = practice / 'home'
    login = home / '.hyd-course' / 'login'
    login.mkdir(parents=True)
    subprocess.run(['cmd', '/c', 'mklink', '/J', str(login / 'notion'), str(Path(notion_login) / 'notion')], check=True, capture_output=True)
    shutil.copytree(Path(google_login) / 'google', login / 'google')
    return home


def mark_asked(lab, home):
    """옛 판 구글 로그인 기록에 「청한 범위」가 없으면 그 토큰이 실제로 받은 범위로 채운다(그 토큰은 그 범위만 청해 받았다)."""
    code = 'from app.utils import oauth\nr = oauth._load("google", "token")\nif r and not r.get("asked"):\n    r["asked"] = sorted(r.get("scope", "").split())\n    oauth._save("google", "token", r)\n' \
           'print(json.dumps({"asked": (r or {}).get("asked"), "scope": (r or {}).get("scope")}))\n'
    return snippet(lab, home, code)


def unlink_home(home):
    link = home / '.hyd-course' / 'login' / 'notion'
    if link.exists() or os.path.islink(link) or (hasattr(os.path, 'isjunction') and os.path.isjunction(link)):
        os.rmdir(link)          # 접속점만 끊는다 — 받아 둔 노션 로그인 폴더는 그대로


# ───────────── 대화 · 기록 ─────────────
def trace_of(lab, agent):
    p = lab / f'output/trace/chat--{agent}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None


def chat_record(lab, home, out, record, step, agent, lines, stdin=''):
    code, text = command(lab, home, 'chat', *lines, stdin=stdin)
    t = trace_of(lab, agent)
    n = len([r for r in record if '말마다 걸음' in r]) + 1
    if t:
        shutil.copy(lab / f'output/trace/chat--{agent}.json', out / f'대화{n:02d}_{step}.json')
        if (lab / 'output/result.html').is_file():
            shutil.copy(lab / 'output/result.html', out / f'대화{n:02d}_{step}.html')
    turns = (t or {}).get('turns', [])
    record.append({'단계': step, '대화': lines, '끝 코드': code, '출력': text.splitlines()[-60:],
                   '말마다 걸음': [{'말': x['said'][:40], '걸음': x['steps'][1] - x['steps'][0] + 1} for x in turns],
                   '멈춘 까닭': (t or {}).get('stopped'), '마지막 답': (t or {}).get('final_answer'),
                   '도구': [[r['tool'] + ' → ' + r['status'] for r in s.get('tool_runs', [])] for s in (t or {}).get('steps', [])],
                   '한도': (t or {}).get('request', {}).get('max_turns')})
    return code, text, t


PARTIAL = {'에이전트 루프': '모델이 할 일을 정하면 실행 코드가 도구를 돌려요. 그다음은 잘 기억이 안 나요', '스킬': ANSWER_SKILL,
           '노션 익히기': '블록을 쌓아서 페이지를 만들어요', '지식 자산화': '적어 두면 나중에 다시 찾을 수 있어요', '이상 감지': '값이 갑자기 튀면 이상이에요'}


PICK = '로 할게요'
NUDGE = '그 주제로 질문 하나 내 줘'
ASKED = re.compile(r'설명해 (보|주)|답해 (보|주)|질문 ?1|떠올려|말해 (보|주)')      # 에이전트가 학생에게 설명을 청하는 말


def topic_of(segment):
    """에이전트가 물은 주제 — 답 글에서 「…」 · **…**로 감싼 말 가운데 처음 나온 것."""
    said = segment.split('│', 1)[-1]
    found = re.findall(r'「([^」]{1,30})」|\*\*([^*]{1,30})\*\*', said)
    names = [x or y for x, y in found if (x or y).strip() and not re.fullmatch(r'[a-z_-]+', (x or y))]
    return names[0].strip() if names else None


def quiz_policy(after):
    """사람이 대화에서 하는 말 — 「복습하자」 → (주제를 고르라면 오늘 적은 주제) → 물은 것에 노트를 덮고 내 말로(일부러 빠진 곳이 있게) → after(노트에 없는 것 묻기 · 끝내기).
    시험 계정의 노션에는 학생 것이 아닌 노트도 있어, 에이전트가 그 노트를 추천하면 오늘 적은 노트(data_session7.NEW_CARDS)로 돌린다."""
    mine = [c[0] for c in D.NEW_CARDS]

    def policy(segment, said):
        segment = segment or ''
        if not said:
            return '복습하자'
        answered = [s for s in said[1:] if s not in after and not s.endswith(PICK) and s != NUDGE]
        if not answered:
            if ASKED.search(segment):                 # 에이전트가 설명해 보라고 물었다 — 그 주제를 노트를 덮고 내 말로
                topic = next((k for k in PARTIAL if k in segment), None) or topic_of(segment) or ''
                return PARTIAL.get(topic) or (f'{topic}은 잘 기억이 안 나요. 큰 뜻만 어렴풋해요' if topic else '잘 기억이 안 나요')
            if not any(s.endswith(PICK) for s in said):
                return next((f'「{k}」' for k in mine if k in segment), f'오늘 적은 「{mine[0]}」') + PICK
            return NUDGE if NUDGE not in said else ''
        k = len([s for s in said if s in after])
        return after[k] if k < len(after) else ''
    return policy


def talk(lab, home, out, record, step, agent, policy, limit=10, wait=1800):
    """사람처럼 한 줄씩 주고받는 대화 — 에이전트가 답해 「나 >」가 뜨면 policy가 다음 말을 정하고, 승인 상자 「(y/N)」에는 y를 넣는다."""
    import threading
    import time
    env = env_for(home) | {'PYTHONIOENCODING': 'utf-8'}      # 파이프로 넣는 말의 글자표 — 학생 터미널(콘솔)은 이 값과 상관없이 바로 읽는다
    proc = subprocess.Popen([sys.executable, 'run.py', 'chat', '--no-open'], cwd=lab, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    buf = bytearray()

    def pump():
        while True:
            chunk = os.read(proc.stdout.fileno(), 4096)
            if not chunk:
                break
            buf.extend(chunk)
    threading.Thread(target=pump, daemon=True).start()
    pos, said, lines = 0, [], 0
    end = time.monotonic() + wait
    while time.monotonic() < end:
        text = buf.decode('utf-8', 'replace')
        tail = text[pos:]
        if proc.poll() is not None and not tail.rstrip().endswith(('나 >', '(y/N)')):
            break
        if tail.endswith('(y/N) '):
            proc.stdin.write(b'y\n'); proc.stdin.flush(); pos = len(text)
        elif tail.endswith('(없으면 Enter): '):
            proc.stdin.write(b'\n'); proc.stdin.flush(); pos = len(text)
        elif tail.endswith('나 > '):
            line = policy(tail, said) if lines < limit else ''
            said.append(line)
            lines += 1
            proc.stdin.write(line.encode('utf-8') + b'\n'); proc.stdin.flush(); pos = len(text)
        else:
            time.sleep(0.5)
    if proc.poll() is None:
        proc.kill()
        raise SystemExit(f'{step}: 대화가 {wait}초 안에 끝나지 않았습니다.')
    text = buf.decode('utf-8', 'replace')
    t = trace_of(lab, agent)
    n = len([r for r in record if '말마다 걸음' in r]) + 1
    if t:
        shutil.copy(lab / f'output/trace/chat--{agent}.json', out / f'대화{n:02d}_{step}.json')
        if (lab / 'output/result.html').is_file():
            shutil.copy(lab / 'output/result.html', out / f'대화{n:02d}_{step}.html')
    turns = (t or {}).get('turns', [])
    record.append({'단계': step, '대화': [x for x in said if x], '끝 코드': proc.returncode, '출력': text.splitlines()[-80:],
                   '말마다 걸음': [{'말': x['said'][:40], '걸음': x['steps'][1] - x['steps'][0] + 1} for x in turns],
                   '멈춘 까닭': (t or {}).get('stopped'), '마지막 답': (t or {}).get('final_answer'), '말마다 답': [x['answer'] for x in turns],
                   '도구': [[r['tool'] + ' → ' + r['status'] for r in s.get('tool_runs', [])] for s in (t or {}).get('steps', [])],
                   '한도': (t or {}).get('request', {}).get('max_turns'), '사람처럼 주고받음': True})
    return proc.returncode, text, t


def run_record(lab, home, out, record, step, words):
    code, text = command(lab, home, *words)
    record.append({'단계': step, '명령': ' '.join(['python run.py', *words]), '끝 코드': code, '출력': text.splitlines()[:120]})
    return code, text


def save(out, record, state):
    (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    (out / 'state.json').write_text(json.dumps(state, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')


def go(key, items, start, lab, home, out, record, state, human, end=None):
    agent = LABS[key][1]
    n = len(list(out.glob('turn*.prompt.txt')))
    last_answer = None
    for i in range(start, len(items) if end is None else end):
        step, item = items[i]
        kind = item[0]
        state['다음'] = i
        save(out, record, state)
        if kind == 'env':
            T5.fill_env(lab)
            record.append({'단계': step, '키': '.env.example을 .env로 복사하고 LLM_API_KEY 한 줄을 채움(값은 남기지 않는다)'})
        elif kind in ('ask', 'say', 'fill'):
            text, mode = item[1], item[2]
            if state.pop('새 대화', False):      # --부터: 앞 부탁들의 대화가 이 폴더에 없다
                mode = NEW
            if kind == 'fill':
                if not last_answer:
                    raise SystemExit(f'{step}: 붙일 앞 대화의 답이 없습니다.')
                text = text.replace('이렇게 나왔어(결과를 붙인다).', '이렇게 나왔어.\n\n' + last_answer + '\n\n')
                if '(결과를 붙인다)' in text:
                    raise SystemExit(f'{step}: 흐름의 「(결과를 붙인다)」 자리를 찾지 못했습니다 — 이 도구를 흐름에 맞춘다.')
            n += 1
            before = T5.files(lab)
            got = T5.ask_record(lab, out, n, step, text, mode)
            got['부탁'] = f'{step}단계 ' + {'ask': '부탁', 'say': '가이드의 말', 'fill': '부탁(앞 대화의 결과를 붙임)'}[kind]
            got['새 파일 — app/features 밖'] = [k for k in got['바뀐 파일'] if k not in before and not k.startswith('app/features/')]
            record.append(got)
        elif kind == 'talk':
            code, text, t = talk(lab, home, out, record, step, agent, quiz_policy(item[1]))
            last_answer = (t or {}).get('final_answer')
            if code:
                save(out, record, state)
                raise SystemExit(f'{step}단계 대화가 끝 코드 {code}로 멈췄습니다.\n' + '\n'.join(text.splitlines()[-10:]))
        elif kind == 'chat':
            code, text, t = chat_record(lab, home, out, record, step, agent, item[1], item[2] if len(item) > 2 else '')
            last_answer = (t or {}).get('final_answer')
            if code:
                save(out, record, state)
                raise SystemExit(f'{step}단계 대화가 끝 코드 {code}로 멈췄습니다 — 기록을 보고 가릅니다.\n' + '\n'.join(text.splitlines()[-10:]))
        elif kind == 'delete_practice':      # 2-02 — 앞 명령(페이지 만들기)이 돌려준 연습 페이지의 id를 붙여 지우기 도구를 직접 부른다(학생이 id를 붙여 넣는 그대로)
            made = next((r for r in reversed(record) if 'notion-create-pages' in r.get('명령', '')), None)
            found = re.search(r'"id": "([0-9a-f-]{36})"', '\n'.join(made['출력'])) if made else None
            if not found:
                raise SystemExit(f'{step}: 앞 명령의 출력에서 만든 페이지 id를 찾지 못했습니다.')
            code, text = run_record(lab, home, out, record, step, ['call', 'notion', 'notion-delete-pages', f'page_ids={found.group(1)}', 'user_confirmed=true'])
            if code:
                save(out, record, state)
                raise SystemExit(f'{step}단계 지우기 명령이 끝 코드 {code}로 멈췄습니다.\n' + '\n'.join(text.splitlines()[-8:]))
        elif kind == 'login':
            want = sorted(item[2])
            written = sorted(json.loads((lab / D.GOOGLE_LOGIN_FILE).read_text(encoding='utf-8')).get('scopes') or [])
            if written != want:      # 받아 둔 로그인과만 견주면 Codex가 설정에 다른 범위를 적어도 지나간다(③ 2026-12-12 gmail.compose)
                record.append({'단계': step, '멈춤': f'로그인 설정({D.GOOGLE_LOGIN_FILE})의 범위가 가이드의 범위와 다릅니다 — 적힌 것 {[x.rsplit("/", 1)[1] for x in written]}, '
                                                f'가이드 {[x.rsplit("/", 1)[1] for x in want]}'})
                save(out, record, state)
                raise SystemExit(f'{step}: 로그인 설정의 범위 {written} ≠ 가이드의 범위 {want}')
            have = snippet(lab, home, 'from app.utils import oauth\nr = oauth._load("google", "token")\nprint(json.dumps(sorted((r or {}).get("asked") or [])))\n')
            if have == want:
                record.append({'단계': step, '대신한 것': f'python run.py login google — 받아 둔 로그인이 이미 그 범위({[x.rsplit("/", 1)[1] for x in want]})라 동의 화면을 다시 띄우지 않음'})
            elif human:
                code, text = run_record(lab, home, out, record, step, ['login', 'google'])
                if code:
                    raise SystemExit(f'{step}: 구글 로그인이 끝 코드 {code}로 멈췄습니다.\n' + '\n'.join(text.splitlines()[-6:]))
            else:
                state['다음'] = i
                save(out, record, state)
                record.append({'단계': step, '멈춤': f'구글에 범위 {[x.rsplit("/", 1)[1] for x in want]}로 다시 로그인해야 합니다(받아 둔 것: {[x.rsplit("/", 1)[1] for x in have]}) — '
                                                f'사람이 동의 화면에서 누릅니다. --이어 --사람로그인으로 잇습니다.'})
                save(out, record, state)
                return False
        else:
            code, text = run_record(lab, home, out, record, step, list(item[1:]))
            if code:
                save(out, record, state)
                raise SystemExit(f'{step}단계 python run.py {" ".join(item[1:])}가 끝 코드 {code}로 멈췄습니다.\n' + '\n'.join(text.splitlines()[-8:]))
        save(out, record, state)
    state['다음'] = len(items) if end is None else end
    save(out, record, state)
    return end is None or end >= len(items)


def replay(key, items, start, lab, home, out, record, state, rounds, google3):
    """--부터: start 앞 차례를 되살린다 — 명령 · 키 · 로그인은 돌리고, Codex 부탁은 앞 바퀴들 가운데 그 단계 · 그 글자로 보낸 마지막 바퀴의 바뀐 파일 사본으로,
    대화는 건너뛴다. 실습 3의 로그인(지메일 범위)에 이르면 시험 홈의 구글 로그인을 google3의 사본으로 바꾼다."""
    done = [(d, r) for d in rounds for r in json.loads((d / 'record.json').read_text(encoding='utf-8')) if '바뀐 파일 사본' in r]
    for i in range(start):
        step, item = items[i]
        if item[0] in ('ask', 'say', 'fill'):
            hits = [(d, r) for d, r in done if r['단계'] == step and (r['부탁'].endswith('앞 대화의 결과를 붙임)') if item[0] == 'fill' else r.get('보낸 글') == item[1])]
            if not hits:
                raise SystemExit(f'--앞바퀴: {step}단계 부탁 「{item[1][:40]}…」을 그 글자로 보낸 바퀴가 없습니다 — 그 단계를 먼저 다시 돌린 바퀴를 더합니다.')
            d, r = hits[-1]
            for rel, name in r['바뀐 파일 사본'].items():
                (lab / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(d / name, lab / rel)
            for rel in r.get('없어진 파일', []):
                (lab / rel).unlink(missing_ok=True)
            record.append({'단계': step, '대신한 것': f'Codex 부탁을 보내지 않고 앞 바퀴({d.name})가 받은 바뀐 파일을 되살림', '바뀐 파일': r['바뀐 파일']})
        elif item[0] in ('chat', 'talk'):
            record.append({'단계': step, '대신한 것': f'에이전트 대화 건너뜀: {item[1]}'})
        else:
            if item[0] == 'login' and DRAFT in item[2]:
                google = home / '.hyd-course' / 'login' / 'google'
                shutil.rmtree(google)
                shutil.copytree(google3 / 'google', google)
                record.append({'단계': step, '대신한 것': f'구글 로그인을 {google3.parent.parent.name}의 사본으로 바꿈(실습 3 범위)', '기록': mark_asked(lab, home)})
            go(key, items, i, lab, home, out, record, state, False, i + 1)
    state['새 대화'] = True
    save(out, record, state)


def cleanup(key, lab, home, out, record, state):
    """노션에 만든 시험 페이지를 휴지통으로, 드라이브 · 지메일에 남은 것은 목록으로(머리 설명). .env를 지우고 접속점을 끊는다."""
    gone, left = [], []
    memory = home / '.hyd-course' / 'notion_pages.json'
    ids = [state[k] for k in ('top',) if state.get(k)]
    if memory.is_file():
        ids += [v['id'] for v in json.loads(memory.read_text(encoding='utf-8')).values() if v.get('id')]
    code = NOTION + f'''
hits = S.call("notion-search", {{"query": {json.dumps(D.PRACTICE_TITLE, ensure_ascii=False)}}})
extra = [r["id"] for r in hits.get("results", []) if r.get("title") == {json.dumps(D.PRACTICE_TITLE, ensure_ascii=False)}] if isinstance(hits, dict) else []
ids = {json.dumps(ids)} + extra
got = S.call("notion-delete-pages", {{"page_ids": ids, "user_confirmed": True}}) if ids else {{}}
S.close()
print(json.dumps({{"ids": ids, "result": [r.get("title") for r in (got or {{}}).get("results", [])] if isinstance(got, dict) else str(got)[:300]}}, ensure_ascii=False))
'''
    try:
        gone = snippet(lab, home, code)
    except SystemExit as exc:
        left.append(f'노션 휴지통 보내기 실패 — {exc}')
    if key == 'report':
        try:
            files = snippet(lab, home, 'S = M.Server("gdrive", {"url": "' + D.GOOGLE_SERVERS['gdrive'] + '", "auth": "google"})\nS.connect()\n'
                            'got = S.call("search_files", {"query": "trashed = false", "pageSize": 100})\nS.close()\n'
                            'print(json.dumps([{"title": f.get("title"), "mimeType": f.get("mimeType"), "id": f.get("id")} for f in (got or {}).get("files", [])], ensure_ascii=False))\n')
            left.append({'드라이브 — 이 앱이 만든 파일(이 앱은 지우지 못함, 사람이 지운다)': files})
        except SystemExit as exc:
            left.append(f'드라이브 목록을 받지 못함 — {exc}')
        drafts = [r for r in record if '말마다 걸음' in r for s in (r.get('도구') or []) for x in s if x.startswith('create_draft → ok')]
        left.append({'지메일 초안(사람이 지운다)': len(drafts)})
    (lab / '.env').unlink(missing_ok=True)
    unlink_home(home)
    return gone, left


def summary(key, out, record, gone, left):
    chats = [r for r in record if '말마다 걸음' in r]
    s = {'제자리': {r['부탁']: {'바뀐 파일': r['바뀐 파일'], 'app/features 밖 새 파일': r.get('새 파일 — app/features 밖', [])} for r in record if '부탁' in r},
         '대화마다 걸음': [{'단계': r['단계'], '한도': r['한도'], '말마다 걸음': r['말마다 걸음'], '멈춘 까닭': (r['멈춘 까닭'] or {}).get('reason')} for r in chats],
         '가장 많이 쓴 걸음': max([x['걸음'] for r in chats for x in r['말마다 걸음']] or [0]),
         '멈춘 명령': [{'단계': r['단계'], '명령': r['명령'], '끝 코드': r['끝 코드']} for r in record if r.get('끝 코드') and '명령' in r],
         '대신한 것 · 멈춤': [r for r in record if '대신한 것' in r or '멈춤' in r],
         '휴지통으로 보낸 노션 페이지': gone, '남은 실제 시험물': left}
    (out / 'summary.json').write_text(json.dumps(s, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='')
    return s


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('lab', choices=sorted(LABS))
    p.add_argument('--plan', action='store_true')
    p.add_argument('--zip', type=Path)
    p.add_argument('--out', type=Path)
    p.add_argument('--practice', type=Path)
    p.add_argument('--notion-login', type=Path, default=PRACTICE / 'notion-login')
    p.add_argument('--google-login', type=Path, default=PRACTICE / 'google-login-gmail')
    p.add_argument('--사람로그인', dest='human', action='store_true')
    p.add_argument('--이어', dest='resume', action='store_true')
    p.add_argument('--실습3', dest='p3', action='store_true', help='report — 실습 3까지 간다(없으면 실습 2 끝에서 멈춘다)')
    p.add_argument('--부터', dest='since', help='이 단계(예: 2-09)부터만 다시 본다 — --앞바퀴와 함께(머리 「쓰는 법」)')
    p.add_argument('--앞바퀴', dest='before', type=Path, nargs='+', help='--부터가 앞 차례의 Codex 결과 파일을 되살릴 앞 바퀴들의 --out(뒤에 준 바퀴가 이긴다)')
    p.add_argument('--실습3로그인', dest='google3', type=Path, default=PRACTICE / 'google-login-s7p3' / '.hyd-course' / 'login',
                   help='--부터가 실습 3의 로그인 자리를 지날 때 쓸 구글 로그인 폴더(그 아래 google/)')
    p.add_argument('--멈춤', dest='stop', help='이 단계(예: 06)의 첫 차례 앞에서 끝낸다 — 그 앞 단계만 다시 볼 때. 끝낼 때 시험 페이지를 치운다')
    a = p.parse_args()
    items = plan(a.lab)
    if a.plan:
        show_plan(items)
        return 0
    folder = LABS[a.lab][0]
    out, practice = a.out.resolve(), a.practice.resolve()
    if a.resume:
        state = json.loads((out / 'state.json').read_text(encoding='utf-8'))
        record = json.loads((out / 'record.json').read_text(encoding='utf-8'))
        lab, home = practice / folder, practice / 'home'
        link = home / '.hyd-course' / 'login' / 'notion'
        if not link.exists():
            subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(a.notion_login / 'notion')], check=True, capture_output=True)
        if a.google_login.resolve() != (PRACTICE / 'google-login-gmail').resolve():      # 이 시험 홈의 구글 로그인을 그 폴더의 사본으로 바꾼다
            google = home / '.hyd-course' / 'login' / 'google'
            shutil.rmtree(google)
            shutil.copytree(a.google_login / 'google', google)
            record.append({'단계': '이어 준비', '대신한 것': f'구글 로그인을 {a.google_login.name}의 사본으로 바꿈', '기록': mark_asked(lab, home)})
        start = state['다음']
        if any(it[0] == 'env' for _, it in items[:start]):      # 멈출 때 지운 키를 다시 넣는다(학생이 다음 날 폴더를 다시 열 때와 같다)
            T5.fill_env(lab)
    else:
        if out.exists() or practice.exists():
            raise SystemExit('--out · --practice는 새 폴더입니다.')
        if not a.zip or a.zip.stem != folder:
            raise SystemExit(f'--zip은 {folder}.zip입니다.')
        out.mkdir(parents=True)
        practice.mkdir(parents=True)
        import zipfile
        with zipfile.ZipFile(a.zip) as z:
            z.extractall(practice)
        lab = practice / folder
        home = link_home(practice, a.notion_login, a.google_login)
        setup = lab / D.SETUP_FILE      # 이 시험 사본만 — 준비 명령이 만드는 맨 위 페이지 이름에 「지워도 됩니다」
        v = json.loads(setup.read_text(encoding='utf-8'))
        v['만들 것']['페이지'] += MARK
        setup.write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        record, state = [], {'lab': a.lab}
        if a.lab == 'report':
            record.append({'단계': '시험 준비', '대신한 것': '구글 로그인(받아 둔 drive.file 로그인 사본)', '기록': mark_asked(lab, home)})
        try:
            state |= make_notes(lab, home, notes=a.lab == 'quiz')
        except BaseException:      # 노션이 503 등으로 답하지 않으면 — 이은 접속점을 남기지 않는다
            unlink_home(home)
            raise
        record.append({'단계': '시험 준비', '대신한 것': f'1회차 학습 노트와 실습 1의 2단계 카드 — 노션 「{TOP}」 아래(카드 {len(D.FIRST_CARDS + D.NEW_CARDS)}장)'
                       if a.lab == 'quiz' else f'학습 노트 밖에 내가 만든 페이지 — 노션 맨 위 「{TOP}」'})
        start = 0
        if a.since:
            start = next((i for i, (s, _) in enumerate(items) if s == a.since), None)
            if start is None or not a.before:
                raise SystemExit(f'--부터 {a.since}: 그런 단계가 없거나 --앞바퀴가 없습니다 — 있는 단계: {sorted({s for s, _ in items})}')
    end = None if a.lab != 'report' or a.p3 else next(i for i, (s, _) in enumerate(items) if s.startswith('3-'))
    if a.stop:
        end = next((i for i, (s, _) in enumerate(items) if s == a.stop), None)
        if end is None:
            raise SystemExit(f'--멈춤 {a.stop}: 그런 단계가 없습니다 — 있는 단계: {sorted({s for s, _ in items})}')
    finished = False
    try:
        if a.since and not a.resume:
            replay(a.lab, items, start, lab, home, out, record, state, [d.resolve() for d in a.before], a.google3.resolve())
        finished = go(a.lab, items, start, lab, home, out, record, state, a.human, end)
    except BaseException:
        (lab / '.env').unlink(missing_ok=True)
        unlink_home(home)
        raise
    finally:
        save(out, record, state)
    if finished or a.stop:
        gone, left = cleanup(a.lab, lab, home, out, record, state)
        s = summary(a.lab, out, record, gone, left)
        print(json.dumps(s, ensure_ascii=False, indent=1)[:5000])
    else:
        (lab / '.env').unlink(missing_ok=True)
        unlink_home(home)
        print(f'멈춤 — 다음 차례 {state["다음"]}: {items[state["다음"]]}. --이어로 잇는다(기록: {out / "record.json"})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
