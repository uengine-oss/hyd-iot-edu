"""통합반 6회차 VS Code 랩 둘(skill-agent-lab · mcp-agent-lab)과 그 추가 단계의 학생 가이드 원고 — 학생 가이드 새 틀(lab_guide · 가이드틀, 사용자 확정
2026-12-14 · 3-5 견본 OK 2026-12-15 「네, 이대로 나머지 가이드도 지어 주세요」)로 그린다. build_session6_projects가 랩 폴더 옆에 쓰고, 추가 단계 가이드는 실전반에만 따로 낸다
(추가 단계의 자료는 실전반 실습 ZIP의 랩 맨 위 extra/에만 있다 — 이 원고는 실전반 판 가이드를 그려 첫 단계 폴더 표에 그 자리를 한 줄로 밝히고, 통합반 판은
생성기가 그 줄(EXTRA_LINE)을 뺀다 — build_session6_projects.share. 추가 단계 가이드가 그 자리를 가리킨다).

단계는 사용자가 OK한 실습 흐름(`구성/통합반/06회차/실습흐름.md`)의 VS Code 절 2단계부터 끝까지와 같다(1단계 「오늘 무엇을 왜」는 영상의 여는 말이라 가이드에서는
머리 글이 맡는다). 「정답 보기」의 부탁 글은 그 흐름의 「> 「…」」 줄을 글자 그대로 읽는다 — 부탁 글의 정본은 흐름 한 곳이고, 시험 ③(reference/session6_guide_requests_trial.py)도
같은 함수(reference/session5_guide_requests_trial.asks_of)로 읽는다. 단계 이름 · 명령 · 부탁의 차례는 옛 틀(session2_project_guides) 판과 같아, 녹화 도구
(촬영도구/단계실행.mjs 가이드읽기)가 두 판에서 같은 번호 · 같은 글을 읽는다.
명령 창의 「나온 결과」(SHOWN)는 받은 ZIP에 강사 판을 가이드 단계 차례대로 넣고 학생 조건으로 돌린 실제 출력에서 볼 줄만 옮긴 것이다(LLM 자리는 이 PC의 가짜 중계).
「…」만인 줄은 줄인 자리, 줄 안의 「…」는 Codex가 지은 이름이나 LLM에 따라 달라지는 값이다 — 아직 나오지 않은 AI 답은 볼 것과 판단할 조건(tip)으로 쓴다(가이드.md
「본 것을 쓴다」). 강사 참조 시험 reference/session6_skill_trials.guide_skill · session6_mcp_trials.guide_mcp가 이 줄들이 실제 출력에 그 차례로 있는지 본다.
"""
from pathlib import Path
import html as _html
import json
import re
import sys

import data_session6 as D
import lab_guide as L
from project_layout import EXTRA_FOLDER

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'reference'))
import session5_guide_requests_trial as T5      # noqa: E402 — 흐름 정본의 부탁 글 읽기(한 곳)

FLOW = HERE.parent / '구성/통합반/06회차/실습흐름.md'
SECTIONS = {'skill': '## 3. VS Code 1', 'mcp': '## 5. VS Code 2'}
ADD = '실전반 덧붙임'          # 흐름 정본에서 추가 단계 부탁 글이 든 절 이름(작업자 문서의 이름 — 학생 글에는 쓰지 않는다)
TASK_1 = '1호기의 가장 최근 점검 두 번에서 남은 정비를 추려 줘'
TASK_TEAM = '3호기(HYD-03) 점검 기록에서 아직 끝나지 않은 일을 모아 줘'
TASK_GRAPH = '3호기(HYD-03) 커플링에 쓰는 부품이 무엇이고, 같은 부품을 쓰는 설비가 또 어디인지 그래프에서 찾아 줘'
PART_GRAPH = '커플링 탄성체'      # TASK_GRAPH의 답 — 3호기 커플링이 쓰는 부품(그래프 HYD-03:coupling → USES_PART)
REQUESTS_URL = 'http://127.0.0.1:8765/mcp'
REQUEST_SERVER = 'python ../maintenance-system/request_server.py'
OUTSIDE = lambda name: f'../../{name}/data/notes/followup'      # 점검 기록 폴더 밖(랩 폴더의 아침 담당 메모) — 막지 않은 서버는 흔한 꼴(glob)이면 이 값으로 메모를 읽는다(랩 검토 v4 6번)
SERVER_FILE = 'app/features/inspection_server.py'

# 영상 번호와 이름 — 클래스룸 · 노션과 같다(notion-design/학생글.json 6회차 활동의 차례 · 이름, 가이드 「도구 실습 가이드가 학생에게 해 주는 일」)
NO = {'skill': '6-3', 'mcp': '6-6'}
NAME = {'skill': '스킬로 나누고 더하기', 'mcp': 'MCP 서버 만들기'}
LEAD = {'skill': '5회차에 만든 에이전트에게 점검 기록 일이 하나 더 옵니다. 지시에 덧대지 않고, 경보 방법을 스킬로 떼어 낸 뒤 새 일의 방법을 점검 스킬로 써서 '
                 '에이전트가 맡은 일에 맞는 스킬을 스스로 골라 읽게 만듭니다.',
        'mcp': '정비 시스템의 점검 기록을 찾아 주는 점검 기록 서버를 만들고, 내 에이전트와 정비팀 에이전트를 연결합니다. '
               '끝에는 정비팀이 운영하는 정비 요청 서버를 읽기 도구만 허용해 연결하고, 두 MCP 서버를 함께 씁니다.'}
EXTRA_LEAD = {'skill': '6-3 실습을 마친 뒤 이어 하는 추가 단계입니다. 남은 정비 목록에 기한이 지났는지와 며칠 지났는지를 더하고, 그 계산은 점검 스킬에 넣어 둔 파이썬 코드가 하게 합니다.',
              'mcp': '6-6 실습을 마친 뒤 이어 하는 추가 단계입니다. 에이전트 안에 남은 지식 도구(그래프를 읽는 도구)도 지식 그래프 서버로 옮기고, 정비팀 에이전트도 지식 그래프 서버에 연결해 '
                     '그래프가 있어야 답할 수 있는 일을 맡깁니다.'}

# ───────────── 명령 창의 「나온 결과」 — 실제 출력에서 볼 줄만(위 머리말) ─────────────
F5_LINE = '결과 화면: output/result.html — 열린 화면에서 F5로 새로 고침합니다.\n실행 기록: output/trace/'
FIRST_PAGE = '결과 화면: output/result.html\n실행 기록: output/trace/'      # 결과 화면을 처음 쓰는 실행
LOADED = '랩 DB 준비 완료\n…\n그래프를 랩 DB에 올렸습니다 — data/model/graph.json의 노드 248개 · 관계 355개'
TOOLS_START = ('LLM에게 보내는 도구 목록 그대로입니다(도구 5개).\n'
               '  run_graph_query   에이전트 안 도구…\n  compare_evidence  에이전트 안 도구…\n'
               '  judge_actions     에이전트 안 도구…\n  read_deadlines    에이전트 안 도구…\n'
               '  open_skill        스킬 자리\n…\n같은 글: output/tools.json')
INSPECT = lambda asset, tools=5: f'점검 기록 {asset} — LLM · 도구 {tools}개 · 걸음 한도 15\n  걸음 1 · open_skill — …\n…\n' + F5_LINE
RECORDS_LINE = '점검 기록 서버(…) — 연결됨, 도구 1개'
REQUESTS_LINE = '정비 요청 서버(…) — 연결됨, 도구 1개(서버가 내놓은 2개 가운데 허용 목록의 것만)'
SERVING = '정비 요청 서버(정비팀)가 http://127.0.0.1:8765/mcp 에서 기다립니다. 이 터미널은 켜 둡니다 — 끝내려면 Ctrl+C.'
SHOWN = {
    'skill': {
        '01': LOADED,
        '02': '점검 기록 HYD-01 — LLM · 도구 5개 · 걸음 한도 15\n…\n' + FIRST_PAGE,      # 나누기 전 — 아직 점검 스킬이 없어 첫 걸음이 정해져 있지 않다
        '03': '경보 1 — LLM · 도구 5개 · 걸음 한도 15\n  걸음 1 · open_skill — …\n…\n' + F5_LINE,
        '06': INSPECT('HYD-01'), '07': INSPECT('HYD-01'), '08': INSPECT('HYD-03'),
        '09a': INSPECT('HYD-02'), '09b': INSPECT('HYD-02'), '09c': INSPECT('HYD-01'),      # 처음 보는 2호기 → 한 줄 더한 뒤 2호기 · 1호기 · 경보 1번 다시
        '09d': '경보 1 — LLM · 도구 5개 · 걸음 한도 15\n  걸음 1 · open_skill — …\n…\n' + F5_LINE,
        '10': '점검 기록 HYD-02 — 정비팀 에이전트 — LLM · 도구 1개 · 걸음 한도 8\n  걸음 1 · open_skill — …\n…\n' + F5_LINE,
        '11': INSPECT('HYD-01'),
        '12': '점검 기록 HYD-01 — LLM · 도구 6개 · 걸음 한도 15\n  걸음 1 · open_skill — …\n  걸음 2 · run_skill_script — …\n…\n' + F5_LINE,
    },
    'mcp': {
        '01a': LOADED,
        '01b': TOOLS_START,
        '03a': ('점검 기록 서버 — 이 서버가 내놓는 도구 1개(서버가 적어 보낸 그대로):\n…\n■ …\n  설명: …\n  넣을 값 …\n…\n  서버가 붙인 표시: readOnlyHint=true\n…\n'
                '같은 목록: output/server_tools/inspection_server.json'),
        '03b': '점검 기록 서버(inspection_server)의 …\n돌려준 것:\n…',
        '04': RECORDS_LINE + '\nLLM에게 보내는 도구 목록 그대로입니다(도구 6개).\n…\n같은 글: output/tools.json',
        '05': RECORDS_LINE + f'\n맡긴 일 「{TASK_1}」 — LLM · 도구 6개 · 걸음 한도 15\n  걸음 1 · open_skill — …\n…\n' + FIRST_PAGE,
        '06': f'… 서버 — 이번 실행에서 띄우지 않음(--without-server). 이 서버의 도구는 이번 목록에 없다.\n맡긴 일 「{TASK_1}」 — LLM · 도구 5개 · 걸음 한도 15\n…\n' + F5_LINE,
        '07': RECORDS_LINE + f'\n맡긴 일 「{TASK_TEAM}」 — 정비팀 에이전트 — LLM · 도구 2개 · 걸음 한도 8\n  걸음 1 · open_skill — …\n…\n' + F5_LINE,
        '08a': SERVING,
        '08b': ('정비 요청 서버 — 이 서버가 내놓는 도구 2개(서버가 적어 보낸 그대로):\n…\n■ list_requests\n  설명: …\n…\n  서버가 붙인 표시: title="정비 요청 읽기", readOnlyHint=true\n…\n'
                '■ create_request\n  설명: …\n…\n  서버가 붙인 표시: title="정비 요청 등록", readOnlyHint=false, destructiveHint=false\n…'),
        '08c': RECORDS_LINE + '\n' + REQUESTS_LINE + '\nLLM에게 보내는 도구 목록 그대로입니다(도구 7개).\n…\n같은 글: output/tools.json',
        '09': (RECORDS_LINE + '\n' + REQUESTS_LINE + f'\n맡긴 일 「{TASK_1}」 — LLM · 도구 7개 · 걸음 한도 15\n  걸음 1 · open_skill — …\n…\n  걸음 … · list_requests — HYD-01\n…\n'
               + F5_LINE),
        '11a': SERVING,
        '11b': RECORDS_LINE + '\n' + REQUESTS_LINE + '\n지식 그래프 서버(…) — 연결됨, 도구 1개\n경보 1 — LLM · 도구 7개 · 걸음 한도 15\n…\n' + F5_LINE,
        '11c': (RECORDS_LINE + '\n' + REQUESTS_LINE + '\n지식 그래프 서버(…) — 연결됨, 도구 1개\nLLM에게 보내는 도구 목록 그대로입니다(도구 7개).\n…\n'
                '  run_graph_query … 지식 그래프 서버(…)\n…\n같은 글: output/tools.json'),
        '12': (RECORDS_LINE + '\n지식 그래프 서버(…) — 연결됨, 도구 1개\n맡긴 일 「3호기(HYD-03) 커플링에 쓰는 부품이 무엇이고, 같은 부품을 쓰는…」 — 정비팀 에이전트 — '
               'LLM · 도구 3개 · 걸음 한도 8\n…\n  걸음 … · run_graph_query — …\n…\n' + F5_LINE),
    },
}

# ───────────── 단계마다 되풀이되는 말 ─────────────
TRUST = ('맨 위에 「제한 모드(Restricted Mode)」라고 나오면 **관리(Manage) → 신뢰(Trust)**를 누르세요. 신뢰하겠느냐고 묻는 창이 뜨면 '
         '**예, 작성자를 신뢰합니다(Yes, I trust the authors)**를 누릅니다. 그래야 Codex를 쓸 수 있습니다.')
APPROVE = '승인 창이 뜨면 `app/features` 안의 파일(스킬 자리 `app/features/skills`도 그 안입니다)일 때만 **Allow once**, 그 밖이면 **Deny**를 누르세요.'
RUN_MINE = 'LLM을 부르는 명령은 Codex에게 맡기지 말고 내 터미널에서 직접 칩니다. Codex의 실행 환경에서는 그 LLM에 닿지 못합니다.'
BACKTICK = 'Codex에게 파일 이름을 말할 때는 백틱 기호(키보드 숫자 1 왼쪽)로 감싸세요. 채팅 입력이 밑줄(_)을 서식으로 바꿉니다.'
KEEP = '폴더는 USB나 개인 클라우드에 따로 보관합니다.'
LOAD_OK = '「그래프를 랩 DB에 올렸습니다」가 나오면 됩니다. 「새로 만든 랩 DB」라는 안내가 함께 나와도 오류가 아니라, 이 폴더의 그래프 DB를 처음 만든 것입니다.'
FIRST_OPEN = '결과 화면(`output/result.html`)이 이때 처음 열립니다. 이 화면은 닫지 말고, 다음부터는 명령을 실행한 뒤 F5로 새로 고칩니다.'
COMMON_FILES = [('`AGENTS.md`', 'AI가 지킬 공통 규칙. 「다 해 줘」에 결과 대신 정할 것을 되묻게 하는 줄은 단계마다 직접 정해 보게 하는 연습 장치라, 내 프로젝트에는 없습니다'),
                ('`run.py`', '실행 파일. 쓸 수 있는 명령은 맨 위 설명에 있습니다'),
                ('`output`', '실행하면 생기는 결과(결과 화면 `result.html`)')]
# 실전반 판에는 추가 단계의 자료(extra)도 폴더 둘러보기에 한 줄로 둔다(통합반 판은 생성기가 이 줄을 뺀다 — build_session6_projects.extra_share). 2 · 3 · 4회차
# 가이드와 같은 글이다(「열지 않는다」는 금지처럼 들려 「왜?」를 부른다, 사실만). 8회차 원고도 쓴다.
EXTRA_LINE = (f'`{EXTRA_FOLDER}`', '실습을 마친 뒤 하는 추가 단계의 자료. 이 가이드에서는 쓰지 않습니다')


def flow_asks(key):
    """흐름 정본의 그 실습 절 부탁 글 → {단계: [글, …]}."""
    T5.FLOW = FLOW
    return T5.asks_of(SECTIONS[key])


def asks(texts):
    """정답 보기에 실을 부탁들(lab_guide.step의 asks 꼴)."""
    return tuple(dict(text=t) for t in texts)


def head(folder, rel, n, skip=0):
    """학생이 받은 파일의 skip줄 뒤 n줄(앞뒤로 더 있으면 「…」, 끝의 빈 줄은 뺀다) — 오른쪽 파일 칸."""
    lines = (Path(folder) / rel).read_text(encoding='utf-8').rstrip('\n').split('\n')
    shown = lines[skip:skip + n]
    while shown and not shown[-1].strip():
        shown.pop()
    return '\n'.join((['…'] if skip else []) + shown + (['…'] if len(lines) > skip + n else []))


def key_table(name, before='`python run.py load`부터', keyless=None):
    """키 넣기 — 듣는 수업에 따라 세 갈래(코딩랩 「랩 가이드」 키 단계). before = 완성본 폴더에서도 먼저 할 것, keyless = 키가 없을 때의 뒷말(랩마다)."""
    keyless = keyless or (f'완성본에는 강사가 받은 LLM의 답이 들어 있어 키 없이 같은 명령이 돕니다. 완성본 폴더에서도 터미널을 새로 열어 {before} 하고 명령을 칩니다. '
                          '완성본은 마지막 단계까지 마친 판이라, 앞 단계의 명령도 마지막 단계의 결과를 보입니다')
    return L.table(('오프라인 수업', '강의에서 받은 키를 넣습니다. 접속 주소와 모델 이름은 그대로 둡니다'),
                   ('온라인 · 개인 키 있음', '그 키를 넣고, `OPENAI_BASE_URL=` 뒤를 그 키를 내준 서비스의 접속 주소로, `LLM_MODEL=` 뒤를 그 서비스의 모델 이름으로 '
                    '함께 바꿉니다. 적혀 있는 주소와 모델 이름은 수업에서 쓰는 것이라 다른 키로는 닿지 않습니다'),
                   ('온라인 · 개인 키 없음', f'키를 넣지 않습니다. 이 뒤에 LLM을 부르는 명령은 따로 받는 완성본(`{name}-completed.zip`)을 푼 폴더에서 실행해 '
                    '결과를 봅니다. ' + keyless))


KEY_SAY = ('이 에이전트는 LLM을 부르니 키를 넣습니다. 탐색기에서 `.env.example`을 복사해 같은 자리에 붙여 넣고 이름을 `.env`로 바꾼 뒤, `LLM_API_KEY=` 뒤에 '
           '키를 붙여 넣고 **Ctrl+S**로 저장합니다. 넣을 키는 듣는 수업에 따라 다릅니다(오른쪽 표).')


def opening(name, files, run, more_tip='', before='`python run.py load`부터', extra_say=()):
    """첫 단계 — 폴더 열기 · 키 · 그래프 올리기(그리고 랩마다 더 칠 명령)."""
    return L.step('폴더 열고 키 넣고 그래프 올리기', [
        f'클래스룸의 6회차 실습 자료에서 ZIP을 받아 압축을 풀면 `{name}` 폴더와 이 가이드가 나옵니다. 이 랩은 이 ZIP 하나로 시작합니다. '
        f'그 위 폴더가 아니라 `{name}` 폴더를 VS Code로 엽니다 — `app` · `data` · `run.py`가 보이면 맞는 폴더입니다. 폴더의 짜임은 앞 실습과 같습니다.',
        *extra_say, KEY_SAY,
        '그다음 에이전트가 읽을 그래프를 이 폴더의 그래프 DB에 올립니다. Docker Desktop이 켜져 있어야 합니다.'],
        'VS Code로 폴더를 열고 `.env`에 키를 넣은 뒤, [터미널(Terminal)] → [새 터미널(New Terminal)]에서 ' + ('이 명령을 실행하세요.' if len(run) == 1 else '이 명령들을 차례로 실행하세요.'),
        side=[L.table(*files, *COMMON_FILES), key_table(name, before)], run=run, group='준비', care=TRUST,
        tip=[LOAD_OK] + ([more_tip] if more_tip else []))


# ───────────── VS Code 1 — 6-3 스킬로 나누고 더하기 ─────────────
def skill_steps(folder, name):
    A, S, R = flow_asks('skill'), L.step, SHOWN['skill']
    inspect = lambda asset: f'python run.py inspect {asset}'
    return [
        opening(name, [
            ('`data`', '받은 자료(읽기만 합니다). 이번에 점검 기록 `inspections`(설비 세 대, 두 건씩)과, 아침 담당자가 남은 정비 목록에서 보고 싶은 것을 적은 메모 '
             '`notes/followup_memo.md`가 더해졌습니다'),
            ('`app/features`', '5회차를 마친 에이전트(강사가 만든 판) — 지시 · 설정 · 도구 · 결과의 형식 · 결과를 그 형식에 담는 코드 · 경보 답안지. Codex와 함께 채우는 곳입니다'),
            ('스킬 자리', '`app/features/skills` — 이 랩의 에이전트들이 함께 읽는 자리. 정비 계획 · 부품 구매처럼 다른 일의 스킬이 이미 두 개 있습니다'),
            ('정비팀 에이전트', '`app/features/maintenance_team` — 내 에이전트와 같은 틀로 돌고, 지시와 설정만 있습니다(자기 도구는 없습니다)'),
            ('점검 답안지', '`app/features/inspection_expected.csv` — 점검 일의 답안지. 아직 맨 윗줄만 있습니다'),
            ('`app/ui` · `app/utils`', '미리 만들어 둔 코드. 스킬을 읽는 `skills.py`가 더해졌지만 열어 볼 일은 없습니다'), EXTRA_LINE],
            [('python run.py load', R['01'])]),
        S('지금 그대로 맡겨 보고, 경보를 처리할 때만 필요한 것 가리기', [
            '이 에이전트에게 일을 하나 더 맡깁니다. 점검 기록을 읽고, 아직 남은 정비를 찾아 아침 담당자에게 넘기는 일입니다.',
            '나누기 전에, 지금 에이전트에게 1호기 점검 기록 두 건을 그대로 맡겨 보고, 결과가 어떻게 나오는지 봅니다.',
            '지시(`instructions.md`)와 결과의 형식을 읽고, 줄마다 어떤 일을 맡든 필요한 것인지 '
            '경보 한 건을 처리할 때만 필요한 것인지를 까닭과 함께 추천해 달라고 합니다. 아직 고치지는 않게 합니다.'],
          '터미널에서 이 명령으로 점검 기록을 먼저 맡겨 보세요. 그다음 Codex 새 대화를 열고, 줄마다 어느 쪽인지 추천해 달라고 부탁하세요. 이 랩은 끝까지 그 대화로 이어 갑니다.',
          side=[L.file('app/features/instructions.md', head(folder, 'app/features/instructions.md', 7, skip=1))], run=[(inspect('HYD-01'), R['02'])], asks=asks(A['03']), ai=1, group='경보 스킬',
          care=BACKTICK + ' 이 단계에서 승인 창이 뜨면 **Deny**를 누르세요 — 아직 고치지 않는 단계입니다.',
          tip=['결과가 남은 정비 목록으로 담기지 않으면(결과를 형식에 담지 못했다는 빨간 알림이 뜨거나, 경보 결과의 형식에 담겨 나오면), 지금 지시와 결과의 형식이 경보 일 하나에 맞춰져 있다는 뜻입니다.', FIRST_OPEN,
               '지시의 줄마다 어떤 일을 맡든 필요한 것인지, 경보 한 건을 처리할 때만 필요한 것인지와 그 까닭이 붙은 추천이 오면 됩니다. 이 부탁으로는 파일이 바뀌지 않습니다.']),
        S('경보 일의 방법을 스킬로 옮기고 다시 돌리기', [
            '추천을 보고 나눌 곳을 정합니다. 다르게 나누고 싶은 줄이 있으면 내 말로 말해 줍니다. 경보를 처리하는 방법과 경보 결과의 형식은 스킬 하나로 옮기고, '
            '지시에는 어느 일에서나 같은 것만 남깁니다. 경보 결과의 형식(`result_fields.json`)과 결과를 그 형식에 담는 코드(`result.py`)는 짝이라, '
            '두 파일이 함께 스킬 폴더로 가야 결과가 그 형식에 담깁니다.',
            '스킬은 `app/features/skills` 안의 폴더 하나입니다. 폴더 안 `SKILL.md`의 맨 위에 이름(name)과 설명(description)이, 그 아래에 본문이 있습니다 — '
            '이미 있는 다른 일의 스킬을 열어 보면 꼴이 보입니다(오른쪽). '
            '설명은 어떤 일이 왔을 때 쓰는지 알 수 있게 써 달라고 합니다.',
            '옮긴 뒤에도 하는 일이 같은지, 경보 다섯 건을 다시 돌려 봅니다.'],
          '나눠 달라고 부탁하고, 다 되면 짧아진 지시와 새 스킬 폴더를 열어 본 뒤 터미널에서 이 명령을 실행하세요.',
          side=[L.file('app/features/skills/pm-schedule-planning/SKILL.md', head(folder, 'app/features/skills/pm-schedule-planning/SKILL.md', 8))],
          run=[('python run.py agent all', R['03'])], asks=asks(A['04']), ai=1, care=APPROVE + ' ' + RUN_MINE,
          tip=['경보 다섯 건의 원인이 답안지(`expected.csv`)와 같은 뜻이고, 경보마다 첫 걸음에 경보 스킬을 읽은 줄(`open_skill`)이 있으면 됩니다. '
               '원인이 5회차와 다르면 7단계 「어긋나면 원인부터 묻기」처럼 원인부터 묻습니다.']),
        S('점검 기록을 훑고 답안지부터 정하기', [
            '새 일의 방법을 스킬로 쓰기 전에, 이 일이 맞게 됐을 때의 모습을 답안지로 먼저 정해 둡니다.',
            '먼저 1호기 기록 두 건에서 무엇을 했고 무엇이 남았는지 물어봅니다. '
            '점검 기록마다 점검한 날 · 점검한 사람 · 한 일 · 「남은 일」이 적혀 있습니다. 답을 보며 1호기 11월 기록을 열어 보면, 지난 점검에서 남은 일이 '
            '어떻게 됐는지가 새로 남은 일과 따로 적혀 있습니다.',
            '답안지는 아침 담당자가 메모(오른쪽)에 보고 싶다고 한 대로 정합니다. 기록 두 건을 날짜순으로 이어 보고, 앞 기록에서 하기로 한 일이 뒤 기록에서 끝났으면 뺍니다. '
            '「끝」이라고 적혀 있지 않아도 하기로 한 일을 다 해서 더 할 게 없으면 끝난 것으로 봅니다(1호기 11월 기록의 팬 벨트 줄처럼). '
            '누가 언제까지 할지 기록에 없으면 지어내지 않고 「미정」, 조건이 붙은 일은 「조건부」와 그 조건, 줄마다 기록의 어느 줄에서 왔는지를 붙입니다. '
            '3호기 답안지도 함께 정해 둡니다 — 뒤에서 3호기를 맡길 때 비교할 답입니다. 2호기 기록은 남겨 둡니다 — 스킬을 다 만든 뒤 처음 보는 기록을 맡겨 볼 때 씁니다.'],
          '아침 담당 메모를 직접 열어 읽은 뒤, 기록을 먼저 묻고 답안지를 정하는 차례로 두 번에 나눠 부탁하세요.',
          side=[L.file('data/notes/followup_memo.md', head(folder, 'data/notes/followup_memo.md', 20)),
                L.file('app/features/inspection_expected.csv', head(folder, 'app/features/inspection_expected.csv', 3))],
          asks=asks(A['05']), ai=2, group='점검 스킬', care='답안지는 채팅에 표로 받지 말고 답안지 파일에 적게 하세요. ' + APPROVE,
          tip='답안지에 1호기와 3호기의 남은 정비가 한 줄씩 있고, 줄마다 담당 · 기한(없으면 미정) · 조건 · 원문 줄이 붙으면 됩니다. 원문 줄 한두 곳을 열어 '
              '그 일이 맞게 옮겨졌는지 봅니다. 앞 기록에서 하기로 했다가 뒤 기록에서 끝낸 일은 답안지에 없어야 합니다.'),
        S('새 일의 방법을 점검 스킬로 쓰기', [
            '답안지를 정할 때 쓴 기준을 그대로 새 일의 방법으로 삼아 점검 스킬을 씁니다.',
            '이름과, 언제 쓰는지 알 수 있는 설명을 달고, 본문에는 답안지를 정할 때 쓴 기준을 넣습니다. 헷갈렸던 것은 「놓치기 쉬운 것」으로 따로 적게 합니다. '
            '남은 정비 목록의 형식은 경보 스킬처럼 스킬 폴더에 결과의 형식 파일(`result_fields.json`)로 함께 둡니다. 스킬은 어느 설비 기록이 와도 쓸 수 있어야 하니, '
            '설비 이름이나 날짜는 적지 않게 합니다.'],
          '점검 스킬을 써 달라고 부탁하고, 다 되면 맨 위 설명만 읽어 보세요.',
          side=[L.table(('`name` · `description`', '이름과 언제 쓰는지 알 수 있는 설명. LLM이 평소 이 스킬에서 보는 것은 이 두 가지뿐입니다'),
                        ('본문', '답안지를 정할 때 쓴 기준과 「놓치기 쉬운 것」. 설비 이름이나 날짜는 적지 않습니다'),
                        ('`result_fields.json`', '남은 정비 목록의 형식. 결과 화면에 이 형식대로 나옵니다'))],
          asks=asks(A['06']), ai=1, care=APPROVE,
          tip=['맨 위 설명에 무엇을 하는지 · 언제 쓰는지 · 무엇을 받아 하는지가 다 들었는지 봅니다.',
               '스킬 자리에 점검 스킬 폴더가 생기고, 본문에 두 기록을 날짜순으로 이어 보는 차례 · 미정과 조건부 · 남은 정비 목록의 형식이 있으면 됩니다. '
               '본문에 1호기 같은 설비 이름이나 날짜가 없는지 봅니다.']),
        S('1호기 점검 기록을 맡기고 어느 스킬을 읽는지 보기', [
            '이 명령은 1호기의 가장 최근 점검 기록 두 건을 에이전트에게 맡깁니다.',
            '결과의 남은 정비 목록을 아래 답안지와 비교하고, 걸음 줄에서 에이전트가 어느 스킬을 읽었는지 봅니다. 경보 스킬이 아니라 점검 스킬을 읽었나요?'],
          '터미널에서 이 명령을 실행하고 결과 화면을 새로 고치세요.', run=[(inspect('HYD-01'), R['06'])], group='돌려 보기', care=RUN_MINE,
          tip=['결과 화면의 「결론과 답안지」에 1호기 남은 정비 목록이 나오고 그 아래에 답안지 표가 나오며, 걸음 줄에 점검 스킬을 읽은 걸음이 있으면 됩니다. '
               '글이나 줄 수가 달라도 가리키는 일이 모두 같으면 맞습니다(한 일을 두 줄로 나눠 적기도 합니다).',
               '「JSON 밖의 글이 함께 있어 …」라는 빨간 글이 떠도 목록이 나왔으면 괜찮습니다. LLM이 목록 앞이나 뒤에 한마디를 덧붙인 것입니다.']),
        S('어긋나면 원인부터 묻기', [
            '결과가 답안지와 다르면 손으로 고치지 않고, 무엇 때문인지부터 물어 그 자리만 고칩니다. 처음부터 같으면 이 단계는 건너뜁니다.',
            '답안지 줄과 결과 줄, 걸음 줄에서 본 걸음을 함께 붙여 원인부터 묻고, 고칠 곳이 스킬의 설명인지 · 스킬의 본문인지 · 지시인지 추천도 받습니다. '
            '짚은 원인대로 고친 뒤 같은 명령으로 다시 돌립니다.',
            '고친 까닭이 이 현장의 기록에서만 통하는 것(적는 버릇 · 줄임말 같은)이면, 그 까닭을 점검 스킬의 「놓치기 쉬운 것」에 한 줄로 남겨 달라고 합니다.'],
          '원인부터 묻고 고치게 한 뒤, 이 명령으로 다시 돌리세요.', run=[(inspect('HYD-01'), R['07'])], asks=asks(A['08']), ai=1, care=APPROVE + ' ' + RUN_MINE,
          tip=['정답 보기의 글은 틀입니다. 「…」과 괄호 자리에 답안지 줄과 결과 줄, 걸음 줄에서 본 걸음을 넣고, 괄호 안의 안내 글은 지우고 보냅니다.', '다시 돌려 답안지와 같은 뜻이 되면 됩니다.']),
        S('3호기 점검 기록에 그대로 돌리기', [
            '같은 에이전트에게 3호기 점검 기록 두 건을 맡겨, 스킬이 다른 설비의 기록에서도 제 일을 하는지 봅니다. 3호기 답안지는 스킬을 쓰기 전에 정해 두었습니다.',
            '엉뚱한 곳이 있으면 앞 단계처럼 원인을 묻고 그 자리만 고친 뒤, 1호기도 다시 돌려 그대로인지 봅니다.'],
          '터미널에서 이 명령을 실행하고, 결과 화면을 새로 고쳐 3호기 답안지와 비교하세요.', run=[(inspect('HYD-03'), R['08'])], care=RUN_MINE,
          tip='3호기 남은 정비 목록이 3호기 답안지와 같은 뜻이면 됩니다.'),
        S('처음 보는 2호기 기록에 돌리고, 틀린 곳은 스킬에 한 줄 더하기', [
            '답안지도 스킬도 1호기 · 3호기 기록으로 만들었으니, 2호기 기록은 이 스킬이 처음 보는 기록입니다. 2호기를 맡겨 결과를 봅니다. 2호기는 답안지를 정해 둔 적이 '
            '없어, 맞는지는 그 기록을 쓴 사람에게 물어야 합니다.',
            '2호기를 점검한 사람이 결과를 보고 준 답은 이렇습니다 — 「작동유가 줄어든 까닭 찾기와 리턴 배관 클램프 교체는 둘 다 10월 20일에 끝낸 일이에요. 저는 일을 끝내면 줄 끝 괄호에 '
            '끝낸 날짜만 적어요.」 11월 기록(오른쪽)의 두 줄 끝을 봅니다.',
            '결과를 손으로 고치지 않고, 왜 남은 일로 봤는지 원인부터 묻습니다. 그다음 점검 스킬의 「놓치기 쉬운 것」에 한 줄을 더하게 합니다. 그 표시가 무슨 뜻인지, 그래서 어떻게 하라는 것인지까지 말해 주고, 본문에 그 말과 부딪히는 기준이 있으면 함께 맞춰 달라고 합니다. '
            '고친 뒤에는 2호기뿐 아니라 1호기와 경보 1번도 다시 돌려, 다른 일의 결과가 그대로인지 봅니다.'],
          '첫 번째 명령을 실행해 결과를 보고, 두 번에 나눠 부탁한 뒤 나머지 명령을 차례로 실행하세요.',
          side=[L.file('data/inspections/HYD-02_2026-11-11.md', head(folder, 'data/inspections/HYD-02_2026-11-11.md', 4, skip=6))],
          run=[(inspect('HYD-02'), R['09a']), (inspect('HYD-02'), R['09b']), (inspect('HYD-01'), R['09c']), ('python run.py agent 1', R['09d'])],
          asks=asks(A['10']), ai=2, care=APPROVE + ' ' + RUN_MINE,
          tip=['점검 스킬의 「놓치기 쉬운 것」에 한 줄이 더해지고, 다시 돌린 2호기 목록에서 10월 20일에 끝낸 두 줄이 빠지면 됩니다.',
               '한 줄을 더했는데도 두 줄이 또 나오면, 더해진 줄이 「그런 경우도 있다」처럼 흐리지 않은지, 본문에 반대로 말하는 기준(「끝났다는 말이 없으면 남긴다」 같은)이 남아 있지 않은지 봅니다.',
               '1호기 결과는 답안지와, 경보 1번의 결과는 경보 답안지와 여전히 같은 뜻이면 됩니다.',
               '처음부터 두 줄이 올라오지 않았으면, 스킬이 이미 그 표시를 끝난 일로 읽은 것입니다. 부탁은 건너뛰고 결과만 봅니다.']),
        S('정비팀 에이전트도 점검 스킬을 쓰는지 보기', [
            '점검 스킬을 정비팀 쪽에 옮겨 적지 않은 채, 정비팀 에이전트에게 2호기 점검 기록을 맡깁니다. '
            '명령 끝의 `--agent maintenance_team`이 정비팀 에이전트로 돌리라는 뜻입니다.',
            '앞 단계에서는 점검 스킬에만 한 줄을 더했고 정비팀 에이전트에게는 아무것도 알려 주지 않았습니다. 정비팀 에이전트가 어느 스킬을 읽었는지, 줄 끝 괄호의 날짜를 끝낸 일로 읽는지 봅니다.'],
          '터미널에서 이 명령을 실행하고 결과 화면을 새로 고치세요.', run=[(inspect('HYD-02') + ' --agent maintenance_team', R['10'])], care=RUN_MINE,
          tip='정비팀 에이전트도 점검 스킬을 읽었고, 10월 20일에 끝낸 두 줄이 목록에 없으면 됩니다. 두 줄이 또 올라오면 앞 단계의 마지막 확인처럼 스킬 본문을 봅니다.'),
        S('만든 것 정리하기', [
            '폴더를 다시 열어도 같은 결과가 나오는지 보고, 무엇을 왜 나눴는지 내 말로 되짚습니다. 지시는 짧아졌고, 스킬 자리에 경보 스킬과 점검 스킬이 있습니다.'],
          '[파일(File)] → [모두 저장(Save All)]을 누르고, 같은 폴더를 닫았다 다시 연 뒤 새 터미널에서 이 명령을 실행하세요.',
          run=[(inspect('HYD-01'), R['11'])], group='마무리',
          tip=['닫기 전과 같은 뜻의 결과가 나오면 됩니다.',
               '**내 말로** 지시에 남긴 것과 스킬로 옮긴 것은 무엇이고 왜 그렇게 나눴는지, 에이전트가 무엇을 보고 맞는 스킬을 골랐는지, 정비팀 에이전트가 같은 스킬을 '
               '복사 없이 쓸 수 있었던 까닭을 말해 봅니다. ' + KEEP]),
    ]


def skill_extra(folder, name):
    """추가 단계 — 기한 지난 정비를 점검 스킬 속 프로그램으로(자료: 랩 맨 위 extra/의 아침 담당 메모 한 장)."""
    memo = D.OVERDUE_MEMO.rstrip('\n').split('\n')
    return [L.step('며칠 지났는지 계산하는 코드를 점검 스킬에 넣기', [
        '아침 담당자가 남은 정비 목록에서 가장 먼저 보고 싶어 하는 것은 기한이 이미 지난 정비와 며칠 지났는지입니다. 그것을 적은 아침 담당 메모 한 장이 처음 받은 '
        f'실습 폴더 맨 위 `{EXTRA_FOLDER}` 폴더에 들어 있습니다. VS Code 탐색기에서 `{EXTRA_FOLDER}`를 펼쳐 `{D.OVERDUE_MEMO_FILE}`를 엽니다(오른쪽).',
        '먼저 그 메모의 기준일로 1호기 답안지의 '
        '줄마다 기한이 지났는지와 며칠 지났는지를 파이썬으로 계산해 답안지에 더하게 합니다(기한이 미정인 줄은 비웁니다). 그다음 그 계산을 점검 스킬 폴더에 '
        '파이썬 코드로 넣고, 본문에는 기한을 볼 때 그 코드를 돌려 나온 값을 쓰라고 적게 합니다. 나머지 기준은 그대로입니다.'],
        '메모를 읽고 두 번에 나눠 부탁한 뒤, 이 명령으로 1호기를 다시 맡기세요.',
        side=[L.file(f'{EXTRA_FOLDER}/{D.OVERDUE_MEMO_FILE}', '\n'.join(['…'] + memo[2:]))], run=[('python run.py inspect HYD-01', SHOWN['skill']['12'])],
        asks=asks(flow_asks('skill')[ADD]), ai=2, group='추가 단계', care=APPROVE + ' ' + RUN_MINE,
        tip=['걸음 줄에 점검 스킬을 읽은 걸음 뒤로 그 코드를 돌린 걸음(`run_skill_script`)이 있고, 기한이 지났는지 · 며칠 지났는지가 답안지와 같으면 됩니다. '
             '걸음 줄에서 코드에 넣은 날짜가 맞는지, 목록에 적은 값이 코드가 계산한 값과 같은지도 봅니다.',
             '**내 말로** 며칠 지났는지를 왜 LLM이 아니라 코드로 계산했는지, 기준일을 왜 스킬에 적지 않았는지 말해 봅니다.'])]


# ───────────── VS Code 2 — 6-6 MCP 서버 만들기 ─────────────
def server_skeleton(folder):
    """빈 서버 골격에서 학생이 볼 줄 — 머리 첫 줄, 기록 폴더 자리, 서버를 띄우는 줄(도구가 아직 없다는 것이 보인다)."""
    lines = (Path(folder) / SERVER_FILE).read_text(encoding='utf-8').rstrip('\n').split('\n')
    pick = [lines[0], '…'] + [x for x in lines if x.startswith('RECORDS')] + ['', *lines[lines.index("if __name__ == '__main__':"):]]
    return '\n'.join(pick)


def mcp_steps(folder, name):
    A, S, R = flow_asks('mcp'), L.step, SHOWN['mcp']
    return [
        opening(name, [
            ('`app/features`', '앞 실습(6-3)을 마친 에이전트(강사가 만든 판 — 짧은 지시 · 도구 네 개)와 정비팀 에이전트 `maintenance_team`. 스킬 자리 `skills`에는 '
             '경보 스킬과 점검 스킬이 그대로 있습니다'),
            ('점검 기록 서버 파일', f'`{SERVER_FILE}` — 에이전트와 MCP라는 약속대로 주고받는 부분은 미리 들어 있습니다. 비어 있는 자리에 도구를 만들어 '
             '넣습니다'),
            ('점검 답안지', '`app/features/inspection_expected.csv` — 앞 실습에서 정한 점검 답안지. 뒤에서 에이전트의 결과와 비교합니다'),
            ('정비 시스템', '실습 폴더 옆 `../maintenance-system` — 회사의 정비 시스템을 대신하는 폴더. 설비 세 대의 넉 달치 점검 기록(`inspections`), 정비 요청 파일, '
             '정비팀이 운영하는 정비 요청 서버(`request_server.py`)'),
            ('`data`', '받은 자료(읽기만 합니다)'),
            ('`app/ui` · `app/utils`', '미리 만들어 둔 코드. MCP 서버에 연결하는 코드가 더해졌지만 열어 볼 일은 없습니다')],
            [('python run.py load', R['01a']), ('python run.py tools', R['01b'])],
            more_tip='두 번째 명령은 지금 에이전트가 받는 도구 목록을 보입니다(긴 글의 맨 위입니다). 지금 도구는 모두 에이전트 안 함수(`app/features/tools.py`)와 스킬 자리에서 옵니다.',
            before=f'`python run.py load`와, 다른 터미널에 정비 요청 서버 켜기(`{REQUEST_SERVER}` — 8단계)부터',
            extra_say=['ZIP을 풀면 실습 폴더 옆에 `maintenance-system` 폴더도 함께 나옵니다. 회사의 정비 시스템을 대신하는 폴더이고, VS Code로 여는 것은 `'
                       + name + '` 폴더입니다.']),
        S('점검 기록 서버에 도구 만들기', [
            '정비 시스템의 점검 기록을 찾아 읽는 도구를, 에이전트 안이 아니라 점검 기록 서버에 만듭니다. 그래야 정비팀 에이전트도 점검 기록 서버에 연결해 같이 쓸 수 있습니다.',
            '점검 기록 서버 파일에는 아직 도구가 없습니다(오른쪽). 만드는 방법은 5회차에 `tools.py`에 도구를 만들 때와 같습니다 — 함수 이름이 도구 이름, 설명 글이 LLM이 읽는 도구 설명입니다. '
            '설비를 넣으면 그 설비의 점검 기록을 날짜순으로 원문 그대로 돌려주는 도구를 부탁합니다. 기간을 넣으면 그 사이만, 기록마다 점검한 날과 파일 이름, 원문은 '
            '줄 번호와 함께 받습니다. 없는 설비거나 기록이 없으면 빈 결과가 아니라 없다고 돌려주게 하고, 설명은 처음 보는 LLM도 언제 쓸지 알게 씁니다.',
            '에이전트는 점검 기록 서버가 제대로 되는지 확인한 뒤 4단계에서 연결합니다. 이번에는 도구만 만들게 합니다.'],
          'Codex 새 대화를 열고 점검 기록 서버에 도구를 만들어 달라고 부탁하세요. 이 랩은 끝까지 그 대화로 이어 갑니다.',
          side=[L.file(SERVER_FILE, server_skeleton(folder))], asks=asks(A['03']), ai=1, group='점검 기록 서버', care=BACKTICK + ' ' + APPROVE,
          tip=f'`{SERVER_FILE}`에 도구 함수 하나와 그 설명이 생기면 됩니다.'),
        S('점검 기록 서버가 어디까지 읽을 수 있는지 정하기', [
            '점검 기록 서버가 할 일은 점검 기록을 읽어 주는 것뿐입니다. 그래서 점검 기록 폴더 안만 읽고 아무것도 바꾸지 못하게 '
            '코드로 막습니다. 폴더 밖을 가리키는 값이 오면 없는 설비라고 하지 않고 폴더 밖이라 읽을 수 없다고 알리게 하고, 연결하는 쪽이 알 수 있게 읽기 전용 표시도 붙이게 합니다.',
            '다 되면 첫 번째 명령으로 점검 기록 서버의 도구 목록에서 도구 이름과 넣을 값의 이름을 보고, 두 번째 명령의 `<도구 이름>` · `<넣을 값 이름>` 자리를 '
            f'그 이름으로 바꿔(영상에서는 `get_inspection_records`와 `asset`) 직접 불러 봅니다. 설비 자리에 넣은 `{OUTSIDE(name)}`은 점검 기록 폴더를 벗어나 실습 폴더의 아침 담당 메모를 가리키는 값입니다.'],
          '막아 달라고 부탁한 뒤, 터미널에서 두 명령을 차례로 실행하세요.',
          run=[(f'python run.py server-tools {SERVER_FILE}', R['03a']),
               (f'python run.py call {SERVER_FILE} <도구 이름> <넣을 값 이름>={OUTSIDE(name)}', R['03b'])],
          asks=asks(A['04']), ai=1, care=APPROVE,
          tip=['첫 번째 명령 — 도구 아래 「서버가 붙인 표시」에 `readOnlyHint=true`가 보이면 됩니다. 이것이 읽기 전용 표시입니다. 도구 이름은 Codex가 지은 대로 보입니다.',
               '두 번째 명령 — 「돌려준 것」에 아침 담당 메모의 글이 없고, 점검 기록 폴더 밖이라 읽을 수 없다고 나오면 됩니다. 메모의 글이 결과로 '
               '나오면 아직 막히지 않은 것이니, 그 결과를 붙여 Codex에게 원인부터 묻습니다.']),
        S('내 에이전트를 점검 기록 서버에 연결하기', [
            '정비팀 에이전트 말고 내 에이전트를, 지금 있는 도구들은 그대로 두고 점검 기록 서버에 연결해 달라고 합니다. '
            '폴더에 에이전트가 두 개 있어 어느 쪽인지 말해 줘야 합니다.',
            '다 되면 도구 목록을 다시 보고, `tools.py`와 에이전트 설정(`agent.json`)을 열어 봅니다. 점검 기록을 찾아 주는 함수가 `tools.py`에 있나요? 설정에는 무엇이 더해졌나요?'],
          '연결해 달라고 부탁하고, 다 되면 이 명령으로 도구 목록을 다시 보세요.', run=[('python run.py tools', R['04'])], asks=asks(A['05']), ai=1,
          group='연결하기', care=APPROVE,
          tip='목록 맨 위에 점검 기록 서버에 연결했다는 줄이 나오고, 점검 기록 도구가 새로 보이며 그 줄 오른쪽에 「에이전트 안 도구」 대신 점검 기록 서버의 이름이 붙으면 '
              '됩니다. 에이전트 쪽에 더해진 것은 점검 기록 서버에 연결하는 설정 한 줄뿐입니다.'),
        S('점검 스킬이 기록을 스스로 찾게 고치고 돌리기', [
            '지금 점검 스킬에는 받은 기록 두 건을 읽으라고만 적혀 있습니다. 점검 기록 도구로 그 설비의 기록을 찾고, 가장 최근 두 건을 골라 읽으라는 말을 맨 앞에 넣어 달라고 '
            '합니다. 나머지 기준은 그대로입니다.',
            '다 되면 이 명령으로 1호기를 맡기고, 결과를 앞 실습의 1호기 답안지와 비교합니다. 걸음 줄에서 점검 스킬을 읽은 뒤 점검 기록 도구를 부른 걸음도 봅니다.'],
          '점검 스킬을 고쳐 달라고 부탁한 뒤, 터미널에서 이 명령을 실행하세요.', run=[(f'python run.py ask "{TASK_1}"', R['05'])], asks=asks(A['06']), ai=1,
          care=APPROVE + ' ' + RUN_MINE,
          tip=['걸음 줄에 점검 스킬을 읽은 걸음과 점검 기록 도구를 부른 걸음이 있고, 남은 정비 목록이 답안지와 같은 뜻이면 됩니다. 다르면 앞 실습에서처럼 원인부터 묻습니다.',
               FIRST_OPEN]),
        S('점검 기록 서버를 켜지 않고 돌려 보기', [
            '점검 기록 서버가 꺼져 있으면 에이전트가 뭐라고 답하는지 봅니다. 파일은 그대로 두고, 이번 실행에서만 점검 기록 서버를 켜지 않습니다. `--without-server` 뒤에는 '
            '에이전트 설정(`agent.json`)에 적힌 점검 기록 서버의 영문 이름을 넣습니다(영상에서는 `inspection-records`).',
            '에이전트가 기록이 없다고 읽거나 지어냈나요, 확인하지 못했다고 적었나요? 결과 화면 맨 위에 어느 MCP 서버를 쓰지 못했는지가 떴나요?'],
          '명령의 `<점검 기록 서버 이름>` 자리를 바꿔 실행하고 결과 화면을 새로 고치세요.',
          run=[(f'python run.py ask "{TASK_1}" --without-server <점검 기록 서버 이름>', R['06'])], care=RUN_MINE,
          tip='결과 화면 맨 위에 점검 기록 서버를 켜지 않았다는 안내가 나오고, 에이전트가 점검 기록을 확인하지 못했다고 적으면 됩니다.'),
        S('정비팀 에이전트도 점검 기록 서버에 연결하기', [
            '정비팀 에이전트도 점검 기록 서버에 연결합니다. 정비팀 에이전트의 설정은 '
            '`app/features/maintenance_team/agent.json`입니다.',
            '점검 기록 서버의 코드는 고치지 말고 정비팀 에이전트 설정에만 더해 달라고 합니다. 다 되면 더해진 한 줄에 실행할 파일이 무엇으로 적혀 있는지 봅니다. 내 에이전트 설정에 있던 그 파일입니다.'],
          '정비팀 에이전트 설정에 더해 달라고 부탁하고, 이 명령으로 정비팀 에이전트에게 3호기 일을 맡기세요.',
          run=[(f'python run.py ask "{TASK_TEAM}" --agent maintenance_team', R['07'])], asks=asks(A['08']), ai=1, care=APPROVE + ' ' + RUN_MINE,
          tip='정비팀 에이전트가 점검 기록 서버의 도구로 3호기 기록을 찾아 모은 남은 일이, 아래 3호기 답안지와 같은 뜻이면 됩니다. 점검 기록 서버의 코드는 그대로이고 정비팀 에이전트 설정에 한 줄이 더해졌을 뿐입니다.'),
        S('정비 요청 서버의 도구 목록 읽고 읽기 도구만 쓰게 연결하기', [
            '정비팀이 운영하는 정비 요청 서버에 내 에이전트를 연결합니다. 남이 만든 MCP 서버라 도구 목록부터 읽어 보고, 정비 요청 등록처럼 한 번 하면 되돌릴 수 없는 '
            '도구는 빼고 연결합니다.',
            '회사라면 정비팀이 켜 둡니다. 이 실습에서는 첫 번째 명령으로 내 PC에서 대신 켭니다. 정비 요청 서버를 켠 터미널은 그대로 두고, 터미널 칸 '
            '오른쪽 위 **+**로 새 터미널을 하나 더 열어 나머지 명령을 칩니다.',
            '도구 목록에서 도구마다 설명을 직접 읽고, 하는 일과 상관없는 지시가 섞였는지 봅니다. '
            '그다음 내 에이전트만 연결해 달라고 하고, 읽기 도구만 쓰게, 정비 요청을 등록하는 도구는 목록에 들어오지 않게 해 달라고 합니다.'],
          '정비 요청 서버를 켜고 새 터미널에서 그 도구 목록의 설명을 읽은 뒤, 연결해 달라고 부탁하고 내 에이전트의 도구 목록을 다시 보세요.',
          run=[(REQUEST_SERVER, R['08a']), (f'python run.py server-tools {REQUESTS_URL}', R['08b']), ('python run.py tools', R['08c'])],
          asks=asks(A['09']), ai=1, group='정비 요청 서버', care=APPROVE,
          tip=['첫 번째 명령 — 기다린다는 줄이 나오면 정비 요청 서버가 켜진 것입니다. 그 터미널은 그대로 둡니다. 두 번째 명령(새 터미널) — 정비 요청을 읽는 도구와 '
               '정비 요청을 등록하는 도구가 보입니다.',
               '마지막 명령 — 맨 위 정비 요청 서버 줄에 「서버가 내놓은 2개 가운데 허용 목록의 것만」이 붙고, 목록에는 정비 요청 읽기 도구만 정비 요청 서버의 이름과 함께 '
               '들어오며 등록 도구는 없으면 됩니다.']),
        S('점검 기록 서버와 정비 요청 서버를 같이 쓰기', [
            '남은 정비마다 이미 정비 요청이 들어가 있는지를 함께 적게 합니다. 답안지부터 넓히고, 점검 스킬에 할 일을 하나 더합니다. 정비 요청을 실제로 넣는 일은 아침 담당자의 '
            '몫입니다.',
            '먼저 정비 요청 서버로 1호기 정비 요청을 읽어, 1호기 답안지의 줄마다 이미 들어가 있는 요청이 있는지 더해 달라고 합니다. 아침 담당자가 같은 요청을 두 번 넣지 않게 하려는 것이니, '
            '같은 일의 요청만 들어가 있는 것으로 보고 그 일에 필요한 다른 일의 요청은 따로 적게 합니다. 그다음 점검 스킬에 답안지와 같은 기준으로 정비 요청을 확인해 '
            '같이 적는 일을 더해 달라고 합니다. 나머지 기준은 그대로입니다.',
            '답안지도 Codex가 적은 것이니, 터미널에서 ' + f'`python run.py call {REQUESTS_URL} list_requests asset=HYD-01`' + '로 정비 요청 서버에 직접 물어 맞는지 봅니다.'],
          '정비 요청 서버가 그 터미널에 켜져 있는지 보고, 두 번에 나눠 부탁한 뒤 이 명령으로 1호기를 다시 맡기세요.',
          run=[(f'python run.py ask "{TASK_1}"', R['09'])], asks=asks(A['10']), ai=2, care=APPROVE + ' ' + RUN_MINE,
          tip='걸음 줄에 점검 스킬을 읽은 걸음, 점검 기록 서버의 도구와 정비 요청 서버의 도구를 부른 걸음이 있고, 남은 정비마다 이미 들어가 있는 요청이 있는지가 '
              '답안지와 같으면 됩니다.'),
        S('두 실습에서 만든 것 정리하기', [
            '무엇을 어디에 두었고 왜 그렇게 했는지 내 말로 되짚습니다. 이 에이전트는 지시 · 스킬 · 에이전트 안 도구 · 두 MCP 서버의 도구를 모두 씁니다(오른쪽).'],
          '정비 요청 서버를 켠 터미널에서 [Ctrl+C]를 눌러 끄고, [파일(File)] → [모두 저장(Save All)]을 누르세요.',
          side=[L.table(('지시', '어느 일에서나 같은 몫(`instructions.md`)'), ('스킬', '경보 스킬 · 점검 스킬 — 맞는 일이 오면 에이전트가 골라 읽는 일하는 방법'),
                        ('에이전트 안 도구', '5회차에 만든 도구 네 개(`app/features/tools.py`)'),
                        ('점검 기록 서버', '내가 만든 MCP 서버 — 내 에이전트와 정비팀 에이전트를 모두 연결합니다'),
                        ('정비 요청 서버', '정비팀이 만든 MCP 서버 — 읽기 도구만 허용해 연결합니다'))],
          group='마무리',
          tip=['**내 말로** 점검 기록 도구를 에이전트 안이 아니라 점검 기록 서버에 만든 까닭, 코드로 막은 것과 읽기 전용 표시의 차이, 정비팀 에이전트를 연결하는 데 바뀐 곳, '
               '정비 요청 서버에서 등록 도구를 뺀 자리와 그 까닭을 말해 봅니다. ' + KEEP]),
    ]


def part_users(folder, part):
    """그래프 파일에서 이름이 part인 부품을 쓰는 구성 요소(USES_PART)가 달린 설비(HAS_COMPONENT) — 「HYD-07(이동식 예비 파워팩)」 꼴 목록.
    추가 단계 마지막은 견줄 답안지가 없어, 확인 글이 원자료(그래프)의 참값을 댄다(리허설 ④ 12-11 「판정 근거가 없다」)."""
    data = json.loads((Path(folder) / 'data/model/graph.json').read_text(encoding='utf-8'))
    nodes = {n['props']['id']: n['props'] for n in data['nodes']}
    parts = {i for i, p in nodes.items() if p.get('name') == part}
    if not parts:
        raise ValueError(f'{folder}/data/model/graph.json: 이름이 「{part}」인 부품 노드가 없습니다')
    parts_of = {r['a'] for r in data['rels'] if r['type'] == 'USES_PART' and r['b'] in parts}
    assets = sorted({r['a'] for r in data['rels'] if r['type'] == 'HAS_COMPONENT' and r['b'] in parts_of})
    if not assets:
        raise ValueError(f'{folder}/data/model/graph.json: 「{part}」를 쓰는 설비가 없습니다')
    return [a if nodes[a].get('name', a).startswith(a) else f'{a}({nodes[a]["name"]})' for a in assets]


def mcp_extra(folder, name):
    """추가 단계 — 그래프 도구도 지식 그래프 서버로 옮기고, 정비팀 에이전트도 그 서버에 연결한다(따로 받을 자료 없음)."""
    A, R = flow_asks('mcp')[ADD], SHOWN['mcp']
    return [
        L.step('지식 도구도 지식 그래프 서버로 옮기기', [
            '에이전트 안에 남은 지식 도구(그래프를 읽는 도구 — 지금 `app/features/tools.py`에 있습니다)를 같은 방법으로 지식 그래프 서버로 옮깁니다. 도구 함수와 설명은 고치지 않고 그대로 옮긴 뒤 원래 있던 파일에서는 지우고, '
            '에이전트는 지식 그래프 서버에 연결해 쓰게 합니다. 옮겨도 내 에이전트가 하는 일은 같은지 봅니다.',
            '이 단계는 따로 받을 자료가 없습니다. 앞 단계까지 마친 같은 폴더에서 이어 갑니다. 앞 단계 끝에서 정비 요청 서버를 껐다면 첫 번째 명령으로 다시 켭니다 — '
            '내 에이전트 설정에 연결돼 있어, 꺼져 있으면 결과 화면 맨 위에 정비 요청 서버를 쓰지 못했다는 안내가 나옵니다.'],
            '정비 요청 서버를 다시 켠 뒤 옮겨 달라고 부탁하고, 새 터미널에서 경보 하나를 다시 돌린 뒤 도구 목록을 보세요.',
            run=[(REQUEST_SERVER, R['11a']), ('python run.py agent 1', R['11b']), ('python run.py tools', R['11c'])],
            asks=asks(A[:1]), ai=1, group='추가 단계', care=APPROVE + ' ' + RUN_MINE,
            tip=['첫 번째 명령 — 기다린다는 줄이 나오면 정비 요청 서버가 켜진 것입니다. 그 터미널은 그대로 둡니다.',
                 '경보 1의 결과가 경보 답안지와 같은 뜻이고, 도구 목록의 지식 도구 줄에 지식 그래프 서버 표시가 붙으면 됩니다. `app/features/tools.py`에는 그래프를 읽는 함수가 남아 있지 않아야 합니다.']),
        L.step('정비팀 에이전트도 지식 그래프 서버에 연결하기', [
            '정비팀 에이전트를 방금 만든 지식 그래프 서버에 연결하고, 그래프가 있어야 답할 수 있는 일을 맡깁니다. 정비팀 에이전트에는 지식 도구가 없습니다. '
            '설정은 `app/features/maintenance_team/agent.json`입니다.',
            '지식 그래프 서버의 코드는 고치지 말고 정비팀 에이전트 설정에만 더해 달라고 합니다. 다 되면 정비팀 에이전트에게 부품을 찾는 일을 맡기고, 걸음 줄에서 지식 그래프 서버의 도구를 '
            '불렀는지 봅니다.'],
            '정비팀 에이전트 설정에 더해 달라고 부탁하고, 이 명령을 실행한 뒤 결과 화면을 새로 고치세요.',
            run=[(f'python run.py ask "{TASK_GRAPH}" --agent maintenance_team', R['12'])], asks=asks(A[1:]), ai=1, care=APPROVE + ' ' + RUN_MINE,
            tip=['정비팀 에이전트의 걸음 줄에 지식 그래프 서버의 도구를 부른 걸음이 있고, 3호기 커플링에 쓰는 부품과 같은 부품을 쓰는 설비들이 나오면 됩니다. '
                 f'그래프에서 {PART_GRAPH}를 쓰는 설비는 {" · ".join(part_users(folder, PART_GRAPH))}입니다 — 3호기 말고 나머지 설비가 답에 빠짐없이 나오는지 비교합니다.',
                 '**내 말로** 정비팀 에이전트는 설정 한 줄만 더했는데 지식 그래프를 읽을 수 있게 된 까닭을 말해 봅니다. 다 보았으면 정비 요청 서버를 켠 터미널에서 [Ctrl+C]를 눌러 끕니다.']),
    ]


READY = {key: f'{NO[key]} 실습 파일, Codex를 쓸 수 있는 VS Code, 켜 둔 Docker Desktop이 필요합니다. 이 랩은 LLM을 부르니 키도 준비합니다(1단계).' for key in NO}
STEPS = {'skill': (skill_steps, skill_extra), 'mcp': (mcp_steps, mcp_extra)}


def guide(key, folder):
    """랩 가이드 → (단계 목록, HTML). 가이드 이름은 영상 이름(NO · NAME)이다."""
    folder = Path(folder)
    steps = STEPS[key][0](folder, folder.name)
    return steps, L.page(NO[key], NAME[key], LEAD[key], READY[key], steps)


def extra_guide(key, folder):
    """추가 단계 가이드(실전반에만 따로 낸다) → (단계 목록, 첫 단계 번호, HTML) — 실습 가이드의 마지막 단계 다음 번호부터 센다."""
    folder = Path(folder)
    start = len(STEPS[key][0](folder, folder.name)) + 1
    steps = STEPS[key][1](folder, folder.name)
    ready = f'{NO[key]} 실습(1~{start - 1}단계)을 마친 `{folder.name}` 폴더가 필요합니다.' + (
        f' 추가 단계의 자료는 그 폴더 맨 위 `{EXTRA_FOLDER}`에 처음부터 들어 있습니다.' if key == 'skill' else ' 이 단계는 따로 받을 자료가 없습니다.')
    return steps, start, L.page(NO[key], NAME[key] + ' — 추가 단계', EXTRA_LEAD[key], ready, steps, start=start)


LEAKS = ('reference', '강사 참조', '재생', '캐시', '중계', '시험', '해피패스')
STUDENT_WORDS = ('실전반', '덧붙임', 'AI를 만들', 'AI를 만든')      # 학생 글에 쓰지 않는 말(사실표 01 「같은 말 · 같은 값」 — 「추가 단계」 · 「extra 폴더」)


def checks(html_text, steps, commands, start=1):
    """단계 이름 = 랩 정의의 단계, 번호가 start부터, Codex와 짓는 단계에 정답 보기, 명령 = run.py의 명령, 학생 글에 만드는 쪽의 말 · 반을 가르는 말이 없다."""
    bad = []
    heads = L.headings(html_text)
    if heads != [s['name'] for s in steps]:
        bad.append(f'가이드 단계 {heads} ≠ 랩 정의 {[s["name"] for s in steps]}')
    if L.first_number(html_text) != start:
        bad.append(f'첫 단계 번호 {L.first_number(html_text)} ≠ {start}')
    for i, s in enumerate(steps, start):
        found = re.search(rf'<section class="step" id="s{i}">.*?</section>', html_text, re.S)
        if not found:
            bad.append(f'{i}단계가 없음')
            continue
        sec = found.group()
        if s['ai'] and '<details class="answer">' not in sec:
            bad.append(f'{i}단계 「{s["name"]}」: Codex와 짓는 단계인데 정답 보기가 없음')
        for cmd in re.findall(r'python run\.py ([a-z-]+)', _html.unescape(re.sub(r'<[^>]+>', ' ', sec))):
            if cmd not in commands:
                bad.append(f'{i}단계 「{s["name"]}」: run.py에 없는 명령 {cmd}')
    text = _html.unescape(re.sub(r'<[^>]+>', ' ', html_text))
    bad += [f'가이드 글에 「{w}」' for w in LEAKS + STUDENT_WORDS if w in text]
    return bad
