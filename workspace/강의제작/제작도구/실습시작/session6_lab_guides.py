"""통합반 6회차 VS Code 랩 둘(skill-agent-lab · mcp-agent-lab)과 그 추가 단계의 학생 가이드 원고 — 학생 가이드 새 틀(lab_guide · 가이드틀, 사용자 확정
2026-12-14 · 3-5 견본 OK 2026-12-15 「네, 이대로 나머지 가이드도 지어 주세요」)로 그린다. build_session6_projects가 랩 폴더 옆에 쓰고, 추가 단계 가이드는 실전반에만 따로 낸다
(추가 단계의 자료는 실전반 실습 ZIP의 랩 맨 위 extra/에만 있다 — 이 원고는 실전반 판 가이드를 그려 첫 단계 폴더 표에 그 자리를 한 줄로 밝히고, 통합반 판은
생성기가 그 줄(EXTRA_LINE)을 뺀다 — build_session6_projects.share. 추가 단계 가이드가 그 자리를 가리킨다).

일의 차례는 사용자가 OK한 실습 흐름(`구성/통합반/06회차/실습흐름.md`)의 VS Code 절과 같다(1단계 「오늘 무엇을 왜」는 영상의 여는 말이라 가이드에서는 머리 글이 맡는다).
단계는 흐름보다 잘게 나눈다 — 한 단계는 부탁 하나나 명령 하나와 그 결과를 보는 데까지다. 2026-12-24에 이렇게 바꿨다: 흐름 단계를 그대로 쓴 앞 판은 한 단계에 부탁 둘 · 명령 넷이 들고
창 이름과 완성 기준이 없어, 12-23 특강 가이드가 무너진 꼴과 같았다(「가이드」 「못 따라온 자리」). 창 이름은 WINDOWS에 있는 것만 쓴다(4 · 7회차 가이드와 같은 이름).
아직 못 찍은 화면은 L.later로 자리만 두고, 하나라도 남아 있으면 생성기가 --apply를 막는다 — 녹화 뒤 그 자리가 곧 찍을 사진 목록이다.
「정답 보기」의 부탁 글은 그 흐름의 「> 「…」」 줄을 글자 그대로 읽는다 — 부탁 글의 정본은 흐름 한 곳이고, 시험 ③(reference/session6_guide_requests_trial.py)도
같은 함수(reference/session5_guide_requests_trial.asks_of)로 읽는다. 녹화 단계표는 가이드가 아니라 대본의 부탁 글을 읽으니, 가이드 단계를 나눠도 녹화 번호는 그대로다.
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
TASK_RUBBER = '1호기 구동 모터 방진 고무가 어떻게 됐는지 점검 기록에서 찾아 줘'
TASK_YEAR = '1호기의 점검 기록에서 남은 정비를 추려 줘'
TASK_FLEET = '점검 기록에서 남은 정비를 추려 줘'
TASK_MEETING = '이번 주 정비 회의 자료를 만들어 줘'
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
               '정비팀이 운영하는 정비 요청 서버는 읽기 도구만 허용해 연결하고, 끝에는 설비 여섯 대의 1년 치 기록을 맡겨 정비 회의 자료를 만듭니다.'}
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
        '10a': ('돌려준 것:\n…\n      "task": "어큐뮬레이터 압력 게이지 수리",\n…\n      "status": "진행 중",\n…\n      "task": "리턴 필터 엘리먼트 교체",\n…\n      "status": "대기",\n…'),
        'n1': RECORDS_LINE + '\n' + REQUESTS_LINE + '\n맡긴 일 「1호기 구동 모터 방진 고무가 어떻게 됐는지 점검 기록에서 찾아 줘」 — LLM · 도구 7개 · 걸음 한도 15\n…\n' + F5_LINE,
        'n2': '점검 기록 서버(inspection_server)의 …\n돌려준 것:\n…',
        'n3': RECORDS_LINE + '\n' + REQUESTS_LINE + f'\n맡긴 일 「{TASK_YEAR}」 — LLM · 도구 7개 · 걸음 한도 15\n  걸음 1 · open_skill — …\n…\n' + F5_LINE,
        'n4': (RECORDS_LINE + '\n' + REQUESTS_LINE + f'\n맡긴 일 「1호기(HYD-01)의 {TASK_FLEET}」 — 정비팀 에이전트 — LLM · 도구 3개 · 걸음 한도 8\n…\n'
               '모은 정비 …건 — 설비 6대 · …\n모은 표: output/fleet.html'),
        'n6': '모아 둔 표에서 HYD-01 · HYD-05의 줄만 바꿨습니다.\n모은 정비 …건 — 설비 6대 · …\n모은 표: output/fleet.html — 열린 화면에서 F5로 새로 고침합니다.',
        'n5': RECORDS_LINE + '\n' + REQUESTS_LINE + f'\n맡긴 일 「{TASK_MEETING}」 — 정비팀 에이전트 — LLM · 도구 3개 · 걸음 한도 8\n  걸음 1 · open_skill — …\n…\n회의 자료: output/meeting.html',
        '11a': SERVING,
        '11b': RECORDS_LINE + '\n' + REQUESTS_LINE + '\n지식 그래프 서버(…) — 연결됨, 도구 1개\n경보 1 — LLM · 도구 7개 · 걸음 한도 15\n…\n' + F5_LINE,
        '11c': (RECORDS_LINE + '\n' + REQUESTS_LINE + '\n지식 그래프 서버(…) — 연결됨, 도구 1개\nLLM에게 보내는 도구 목록 그대로입니다(도구 7개).\n…\n'
                '  run_graph_query … 지식 그래프 서버(…)\n…\n같은 글: output/tools.json'),
        '12': (RECORDS_LINE + '\n' + REQUESTS_LINE + '\n지식 그래프 서버(…) — 연결됨, 도구 1개\n맡긴 일 「3호기(HYD-03) 커플링에 쓰는 부품이 무엇이고, 같은 부품을 쓰는…」 — 정비팀 에이전트 — '
               'LLM · 도구 4개 · 걸음 한도 8\n…\n  걸음 … · run_graph_query — …\n…\n' + F5_LINE),
    },
}

# ───────────── 8회차 원고(session8_lab_guides)가 함께 쓰는 말 — 이 원고의 단계는 아래 「창 이름과 되풀이되는 말」을 쓴다 ─────────────
TRUST = ('맨 위에 「제한 모드(Restricted Mode)」라고 나오면 **관리(Manage) → 신뢰(Trust)**를 누르세요. 신뢰하겠느냐고 묻는 창이 뜨면 '
         '**예, 작성자를 신뢰합니다(Yes, I trust the authors)**를 누릅니다. 그래야 Codex를 쓸 수 있습니다.')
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


# ───────────── 창 이름과 되풀이되는 말 — 4회차 · 7회차 가이드와 같은 이름 · 같은 말(학생은 가이드를 모두 본다) ─────────────
FILES, CODE, TREE, EDIT = 'Windows 파일 탐색기', 'VS Code', 'VS Code · 왼쪽 탐색기', 'VS Code · 가운데 편집기'
CODEX, TERM, DOCKER = 'VS Code · 오른쪽 Codex 채팅', 'VS Code · 아래쪽 터미널', 'Docker Desktop'
SERVER = 'VS Code · 정비 요청 서버를 켠 터미널'      # 이 터미널은 서버가 쓰고 있어 다른 명령을 치지 못한다 — 이름을 따로 두지 않으면 학생이 여기에 다음 명령을 친다
RESULT, FLEET, MEETING = '브라우저 · 결과 화면', '브라우저 · 모은 표', '브라우저 · 정비 회의 자료'
WINDOWS = {FILES, CODE, TREE, EDIT, CODEX, TERM, DOCKER, SERVER, RESULT, FLEET, MEETING}
NEW_CHAT = '[Codex] 탭을 누르고, 오른쪽 위 맨 끝의 연필 모양 단추를 눌러 새 대화를 여세요. 이 실습은 끝까지 이 대화로 이어 갑니다.'
SAY_HELP = '무엇을 적을지 막히면 **정답 보기**를 펼쳐 글을 복사해 보냅니다.'
WAIT = ('Codex가 일하는 동안에는 입력칸 오른쪽 단추가 네모이고, 다 끝나면 화살표로 돌아옵니다. 도중에 승인 창이 뜨면 `app/features` 안의 파일을 고치는 일이거나, '
        '자료를 읽고 만든 것을 확인하는 명령일 때 **Allow once**를 누르세요.')
NEW_TERM = '위쪽 메뉴의 [터미널(Terminal)] → [새 터미널(New Terminal)]을 누르세요. 메뉴에 터미널이 안 보이면 맨 위의 [···]를 먼저 누릅니다. '
PASTE = '오른쪽 명령을 복사해 붙여 넣고 **Enter**를 누르세요.'
AFTER = '답이 다 나오면 ' + PASTE
UNTIL = '「결과 화면」으로 시작하는 줄이 나오면 끝난 것입니다.'
KEEP_OPEN = '브라우저에 결과 화면이 저절로 열립니다. 이 창은 닫지 말고 둡니다. 다음부터는 명령을 실행할 때마다 이 창에서 **F5**를 눌러 새 결과로 바꿉니다.'
MY_TERMINAL = 'LLM을 부르는 명령은 Codex에게 맡기지 말고 내 터미널에서 칩니다. Codex가 일하는 자리에서는 LLM에 닿지 못합니다.'
TO_TOP = '방금 친 명령이 보일 때까지 터미널을 위로 올리세요.'      # 「맨 위까지」라고 하면 앞 단계에서 친 글이 나와, 맞게 하고도 틀린 줄 안다
WRAP = '줄이 길어 끝이 안 보이면 **Alt+Z**를 누릅니다. 긴 줄이 화면 폭에 맞춰 접힙니다.'      # 5회차 가이드와 같은 글 — agent.json은 파일 전체가 한 줄이다
REOPEN = lambda name: f'결과 화면을 닫았으면 Windows 파일 탐색기에서 `{name}` 안의 `output` 폴더를 열고, `result.html`을 두 번 눌러 다시 엽니다.'      # 브라우저는 그 파일이 처음 생길 때 한 번만 저절로 열린다
STOPPED = ('명령이 오류로 멈춰 「결과 화면」 줄이 나오지 않으면, 터미널에 나온 글을 복사해 Codex에 붙이고 고쳐 달라고 한 뒤 같은 명령을 다시 칩니다. 키나 인터넷 연결 이야기면 그 글에 적힌 대로 합니다. '
           '이 뒤의 단계에서도 마찬가지입니다.')
RULES = ('`AGENTS.md`', 'AI가 지킬 공통 규칙. 「다 해 줘」라고만 하면 Codex가 무엇을 정할지 되묻습니다. 직접 정해 보는 연습을 하라고 넣은 줄이라, 내 프로젝트의 Codex는 되묻지 않을 수 있습니다')
COMMON = [RULES, ('`run.py`', '실행 파일'), ('`output`', '실행하면 생기는 결과 화면')]
# 영상에서 Codex가 지은 이름 — 명령에 빈자리(<도구 이름>)를 두면 복사해도 돌지 않아, 영상의 이름으로 채워 주고 다르면 바꾸라고 적는다(「가이드」 「못 따라온 자리」). 녹화 답의 이름이 다르면 여기만 고친다.
TOOL, ASSET, FROM, TO, SERVER_ID = 'get_inspection_records', 'asset', 'start_date', 'end_date', 'inspection-records'
CALL = f'python run.py call {SERVER_FILE} {TOOL} {ASSET}='


def open_step(name, more=''):
    """첫 단계 — ZIP을 풀면 같은 이름 폴더가 두 겹이다. 바깥 폴더를 열면 명령이 모두 실패하고, 학생의 AI가 옆에 있는 이 가이드의 정답 보기까지 읽는다(4회차 가이드와 같은 글)."""
    return L.step('실습 폴더 열기', [
        f'압축을 풀면 같은 이름의 폴더가 두 겹으로 나옵니다. VS Code로 열 것은 **안쪽** `{name}` 폴더입니다. 바깥 폴더를 열면 뒤의 명령이 모두 실패합니다.', *([more] if more else [])],
        [(FILES, f'받은 `{name}.zip`을 마우스 오른쪽 단추로 누르고 [압축 풀기]를 누르세요. 풀린 폴더 안에 `{name}` 폴더와 이 가이드가 나란히 있습니다.'),
         (CODE, f'[파일(File)] → [폴더 열기(Open Folder)]를 누르고, 안쪽 `{name}` 폴더를 고르세요.'),
         (CODE, '맨 위에 제한 모드(Restricted Mode) 줄이 나오면 [관리(Manage)]를 누르고, 이어서 나온 화면에서 [신뢰(Trust)]를 누르세요. 신뢰해야 Codex를 쓸 수 있습니다.')],
        side=[L.later(f'압축을 푼 폴더 안에 {name} 폴더와 가이드가 나란히 있는 모습 — 안쪽 폴더에 테두리'), L.screen('폴더 열기'), L.screen('제한 모드'), L.screen('신뢰'), L.later('안쪽 폴더를 맞게 연 VS Code 왼쪽 탐색기 — app · data · run.py에 테두리')],
        tip='왼쪽 탐색기에 `app` · `data` · `run.py`가 바로 보이면 맞게 연 것입니다. 폴더 하나만 보이면 바깥 폴더를 연 것이니 안쪽 폴더를 다시 엽니다.', group='준비')


def key_step(name, commands, more=''):
    """LLM 키 넣기 — 듣는 수업에 따라 갈래가 나뉜다(코딩랩 「랩 가이드」 키 단계). 키가 없는 학생은 이름이 같은 폴더 둘(받은 것 · 완성본)을 오가니 여는 차례를 표로 준다.
    commands = 완성본에서 칠 명령, more = 완성본에서 load 말고 더 켜 둘 것."""
    return L.step('LLM 키 넣기', [
        '에이전트가 LLM을 부르려면 키가 있어야 합니다. 넣을 키는 듣는 수업에 따라 다르니, **오른쪽 표에서 내 경우를 먼저 보세요.**',
        '키는 `.env` 파일에 적습니다. 받은 폴더에는 키 자리만 비운 `.env.example`이 들어 있으니, 복사해서 이름만 바꿔 씁니다.'],
        [(TREE, '`.env.example`을 한 번 누르고 **Ctrl+C**, **Ctrl+V**를 차례로 누르세요. 바로 옆에 복사본이 생깁니다.'),
         (TREE, '복사본을 마우스 오른쪽 단추로 누르고 [이름 바꾸기(Rename)]를 눌러, 이름을 `.env`로 바꾸고 **Enter**를 누르세요.'),
         (EDIT, '`.env`를 열어 `LLM_API_KEY=` 바로 뒤에 키를 붙여 넣고 **Ctrl+S**로 저장하세요.')],
        side=[L.table(('오프라인 수업', '강의에서 받은 키를 넣습니다. 나머지 두 줄은 그대로 둡니다'),
                      ('온라인 수업 — 내 키가 있으면', '내 키를 넣고, `OPENAI_BASE_URL=`과 `LLM_MODEL=` 뒤도 그 키를 내준 서비스의 접속 주소와 모델 이름으로 바꿉니다. 적혀 있는 값은 수업에서 쓰는 것이라 다른 키로는 닿지 않습니다'),
                      ('온라인 수업 — 키가 없으면', '비워 두고, 아래 표대로 완성본을 함께 열어 둡니다')),
              L.table(('키가 없을 때 1', f'따로 받는 `{name}-completed.zip`의 압축을 풉니다'),
                      ('키가 없을 때 2', f'VS Code에서 [파일(File)] → [새 창(New Window)]을 누르고, 새 창에서 `{name}-completed` 안의 `{name}` 폴더를 엽니다. 받은 폴더와 이름이 같으니 창을 나란히 둡니다'),
                      ('키가 없을 때 3', '새 창의 터미널에서 `python run.py load`를 칩니다' + more),
                      ('그다음부터', f'부탁은 받은 폴더의 창에서 하고, LLM을 부르는 명령({commands})은 완성본 창에서 칩니다. 강사가 받은 LLM의 답이 들어 있어 키 없이 됩니다. 다 만든 판이라 앞 단계의 명령도 마지막 결과를 보입니다')),
              L.later('복사본의 이름을 .env로 바꾸는 모습'), L.later('.env의 LLM_API_KEY= 줄에 테두리(키는 가림)')],
        care='`.env`는 GitHub나 채팅에 올리지 않습니다. 넣은 키가 글자 그대로 들어 있습니다.',
        tip='왼쪽 탐색기에 `.env`와 `.env.example`이 둘 다 보이면 됩니다.')


# ───────────── VS Code 1 — 6-3 스킬로 나누고 더하기 ─────────────
def skill_steps(folder, name):
    A, S, R = flow_asks('skill'), L.step, SHOWN['skill']
    inspect = lambda asset: f'python run.py inspect {asset}'
    planning = 'app/features/skills/pm-schedule-planning/SKILL.md'
    return [
        open_step(name),
        S('받은 폴더 보기', '5회차를 마친 에이전트에, 스킬을 두는 폴더와 점검 기록이 더해졌습니다. 에이전트는 강사가 만든 판이라, 내가 만든 것과 조금 달라도 이 판으로 시작합니다.',
          [(TREE, '`app`과 그 안의 `features`를 펼쳐 `skills`와 `maintenance_team`을 찾으세요. 폴더 이름을 누르면 펼쳐집니다.'), (TREE, '`data`를 펼쳐 `inspections`와 `notes`를 찾으세요.')],
          side=[L.later('탐색기 — app/features의 skills · maintenance_team, data의 inspections · notes에 테두리'),
                L.table(('`app/features`', '에이전트의 지시 · 설정 · 도구 · 결과의 형식과 경보 답안지. Codex와 함께 고치는 곳입니다'),
                        ('`skills`', '스킬을 두는 폴더. 정비 계획 스킬과 부품 구매 스킬이 이미 들어 있습니다'),
                        ('`maintenance_team`', '정비팀 에이전트. 지시와 설정만 있고 자기 도구는 없습니다'),
                        ('`data/inspections`', '설비 세 대의 점검 기록. 한 대에 두 건씩입니다'),
                        ('`data/notes`', '아침 담당자가 남은 정비 목록에서 보고 싶은 것을 적은 메모'),
                        ('`app/ui` · `app/utils`', '미리 만들어 둔 코드. 에이전트가 고른 스킬을 열어 주는 `skills.py`도 여기 있습니다. 내 프로젝트에서 스킬을 쓰려면 이런 코드가 있어야 합니다'), *COMMON, EXTRA_LINE)],
          tip='네 폴더가 보이면 됩니다. 나머지는 열어 보지 않아도 됩니다.'),
        key_step(name, '`python run.py inspect` · `agent`'),
        S('그래프 DB 켜고 그래프 올리기', '에이전트가 경보의 원인을 찾을 때 읽을 그래프를 올립니다. 그래프 DB는 폴더마다 따로라, 이 폴더에서도 한 번 올려야 합니다.',
          [(DOCKER, '바탕 화면에서 [Docker Desktop]을 열고, 왼쪽 아래가 **Engine running**이 될 때까지 기다리세요.'), (TERM, NEW_TERM + PASTE + ' 처음에는 1분쯤 걸립니다.')],
          side=[L.screen('도커'), L.screen('새 터미널')], run=[('python run.py load', R['01'])],
          tip=['「그래프를 랩 DB에 올렸습니다」가 나오면 됩니다. 「새로 만든 랩 DB」라는 안내가 함께 나와도 오류가 아닙니다.', '실습 도중에 PC를 껐다 켰으면 Docker Desktop을 켜고 이 명령을 한 번 더 칩니다. 그래프 DB는 저절로 켜지지 않습니다.']),

        S('지금 그대로 점검 기록 맡겨 보기', ['이 에이전트에게 일을 하나 더 맡기려고 합니다. 점검 기록 두 건을 이어 읽고, 아직 남은 정비를 추려 아침 담당자에게 넘기는 일입니다.', '나누기 전에, 지금 에이전트에게 그대로 맡기면 어떻게 되는지부터 봅니다.'],
          [(TERM, PASTE + ' ' + UNTIL), (RESULT, KEEP_OPEN)], run=[(inspect('HYD-01'), R['02'])], seen=[L.later('결과 화면 — 「점검 기록 HYD-01」 카드의 빨간 글에 테두리')], group='경보 스킬', care=MY_TERMINAL,
          tip=['셋 가운데 하나가 나오면 됩니다. 빨간 글이 뜨거나, 남은 정비가 경보 결과의 칸에 담기거나, 남은 정비 없이 쿨러 경보의 원인만 나옵니다. 지금 지시와 결과의 형식이 경보 일 하나에 맞춰져 있다는 뜻입니다.', REOPEN(name)]),
        S('경보를 처리할 때만 필요한 것 가리기', '새 일을 맡기려면 지시에서 경보 일의 몫부터 떼어 내야 합니다. 지시의 줄마다 **어떤 일을 맡든 필요한 것**인지, **경보 한 건을 처리할 때만 필요한 것**인지 까닭과 함께 추천받습니다. 나누는 것은 내가 정하니, 아직 파일은 고치지 말라고 합니다.',
          [(TREE, '`app/features`의 `instructions.md`를 눌러 지금 지시를 훑어보세요.'), (CODEX, NEW_CHAT), (CODEX, '어떤 일을 더 맡길지와 나눌 기준을 적고 **Enter**를 눌러 보내세요. ' + SAY_HELP, True)],
          side=[L.file('app/features/instructions.md', head(folder, 'app/features/instructions.md', 7, skip=1)), L.screen('새 대화')], seen=[L.later('Codex 답 — 「어떤 일을 맡든 필요한 것」과 「경보 한 건을 처리할 때만 필요한 것」 제목에 테두리')],
          asks=asks(A['03']), ai=1, care=WAIT, tip='줄마다 어느 쪽인지와 그 까닭이 오면 됩니다. 이 부탁으로는 파일이 바뀌지 않습니다.'),
        S('경보 방법을 스킬로 옮기기', ['추천을 보고 나눌 곳을 정합니다. 다르게 나누고 싶은 줄이 있으면 부탁에 함께 적습니다. 스킬의 꼴은 이미 있는 정비 계획 스킬(오른쪽)에서 볼 수 있습니다.', '결과의 형식(`result_fields.json`)과 결과를 그 형식에 담는 코드(`result.py`)는 짝입니다. 둘이 함께 스킬 폴더로 가야 결과가 그 형식에 담깁니다.'],
          [(CODEX, '하던 대화에 이어서, 추천대로 나눠 달라고 부탁하세요.'), (TREE, '`skills`에 새로 생긴 폴더를 펼쳐 `SKILL.md`를 여세요. 폴더 이름은 Codex가 영어로 짓습니다.'), (TREE, '`instructions.md`를 다시 열어 짧아진 지시를 보세요.')],
          side=[L.table(('스킬로 옮길 것', '경보를 처리하는 방법, 그래프의 스키마, 경보 결과의 형식과 그 형식에 담는 코드'), ('스킬 맨 위', '이름(name)과 설명(description). 어떤 일이 왔을 때 쓰는지 설명만 읽어도 알 수 있게 씁니다'),
                        ('지시에 남길 것', '어떤 일을 맡든 필요한 것. 모르는 것은 지어내지 않기, 되돌릴 수 없는 일은 직접 하지 않기')), L.file(planning, head(folder, planning, 8))],
          seen=[L.later('탐색기 — 새로 생긴 경보 스킬 폴더와 그 안의 파일 셋에 테두리'), L.later('짧아진 instructions.md 전체')], asks=asks(A['04']), ai=1,
          tip=['새 폴더에 `SKILL.md` · `result_fields.json` · `result.py`가 있으면 됩니다.', '`instructions.md`에 「받은 그래프의 스키마」라는 제목이 남아 있으면, 그것도 스킬로 옮겨 달라고 한 번 더 부탁합니다.']),
        S('경보 다섯 건 다시 돌리기', '방법을 적어 둔 곳만 옮겼으니, 하는 일은 전과 같아야 합니다. 5회차에 쓰던 경보 다섯 건으로 확인합니다.',
          [(TERM, PASTE + ' 다섯 건이라 몇 분 걸립니다.'), (RESULT, '**F5**를 누르고, 경보마다 원인을 옆 칸의 답안지와 비교하세요. 추천 조치는 경보 4와 경보 5만 비교합니다. 나머지는 답안지에 추천 조치가 적혀 있지 않습니다.')],
          run=[('python run.py agent all', R['03'])], seen=[L.later('경보 4 카드 — 「펼친 스킬」 줄과 원인 · 추천 조치 줄에 테두리')],
          tip=['「펼친 스킬」에 경보 스킬의 이름이 있고, 원인과 추천 조치가 답안지와 같은 뜻이면 됩니다. 글자는 달라도 됩니다.', '뜻이 다르면 어느 경보의 무엇이 다른지 Codex에 적고, 원인부터 묻습니다.', STOPPED]),

        S('점검 기록 훑어보기', '새 일의 방법을 쓰기 전에 자료부터 봅니다. 점검 기록마다 점검한 날, 점검한 사람, 한 일, 「남은 일」이 적혀 있습니다.',
          [(CODEX, '1호기 기록 두 건에서 무엇을 했고 무엇이 남았는지 날짜순으로 물으세요.'), (TREE, '`data/inspections`의 `HYD-01_2026-11-10.md`를 열어, 지난 점검에서 남은 일이 어떻게 됐는지 보세요.'),
           (TREE, '`data/notes`의 `followup_memo.md`를 열어 번호가 붙은 네 줄을 읽으세요.')],
          side=[L.later('Codex 답 — 10월과 11월의 남은 일 줄에 테두리'), L.later('1호기 11월 기록 — 「지난 점검(10/13)에서 남은 일」의 팬 벨트 줄에 테두리'), L.file('data/notes/followup_memo.md', head(folder, 'data/notes/followup_memo.md', 20))],
          asks=asks(A['05'][:1]), ai=1, group='점검 스킬', tip=['Codex의 답에 10월에 남은 일 네 가지와 11월에 남은 일 두 가지가 날짜순으로 나오면 됩니다.', '메모의 네 줄은 다음 단계에서 만들 답안지의 기준입니다.']),
        S('답안지부터 정하기', '스킬을 쓰기 전에, 이 일이 맞게 됐을 때의 모습을 답안지로 먼저 정합니다. 그래야 에이전트의 결과가 맞는지 비교할 수 있습니다. 부탁할 때 오른쪽 표의 다섯 가지를 정해 줍니다.',
          [(CODEX, '메모에 맞춰 1호기와 3호기의 답안지를 만들어 달라고 부탁하세요.'), (TREE, '`app/features`의 `inspection_expected.csv`를 열어 줄마다 읽으세요. ' + WRAP)],
          side=[L.table(('끝난 일', '앞 기록에서 하기로 했다가 뒤 기록에서 끝낸 일은 뺍니다. 「끝」이라고 적혀 있지 않아도 더 할 것이 없으면 끝난 일입니다'), ('담당과 기한', '기록에 없으면 「미정」. 짐작해서 채우지 않습니다'),
                        ('조건이 붙은 일', '「조건부」와 그 조건을 적습니다'), ('근거', '점검 기록의 파일 이름과 줄 번호'), ('어느 설비', '1호기와 3호기. 2호기는 스킬을 다 만든 뒤 처음 보는 기록으로 씁니다')),
                L.file('app/features/inspection_expected.csv', head(folder, 'app/features/inspection_expected.csv', 3))],
          seen=[L.later('다 채운 답안지 — 1호기 줄과 3호기 줄에 테두리')], asks=asks(A['05'][1:]), ai=1,
          tip=['영상에서는 1호기 네 줄, 3호기 세 줄이 나왔습니다. 1호기 팬 벨트처럼 이미 끝낸 일은 없어야 합니다.', '근거로 적힌 줄을 한두 곳 열어, 맞게 옮겨졌는지 봅니다.']),
        S('점검 스킬 만들기', '답안지를 정할 때 쓴 기준이 그대로 이 일의 방법입니다. 그 기준으로 점검 스킬을 씁니다. 남은 정비 목록의 형식도 경보 스킬처럼 스킬 폴더에 함께 둡니다.',
          [(CODEX, '점검 기록 두 건에서 남은 정비를 추리는 방법을 새 스킬로 써 달라고 부탁하세요.'), (TREE, '`skills`에 새로 생긴 폴더의 `SKILL.md`를 열어 맨 위 설명을 읽으세요.')],
          side=[L.table(('맨 위 설명', '무엇을 하는 스킬인지와 언제 쓰는지. LLM이 평소에 보는 것은 이름과 설명뿐입니다'), ('본문', '답안지를 정할 때 쓴 기준. 헷갈렸던 것은 「놓치기 쉬운 것」에 따로 적습니다'),
                        ('적지 않을 것', '1호기 같은 설비 이름과 날짜. 어느 설비의 기록이 와도 써야 합니다'), ('`result_fields.json`', '남은 정비 목록의 형식. 결과 화면이 이 형식대로 나옵니다'))],
          seen=[L.later('점검 스킬 SKILL.md — description 줄과 「놓치기 쉬운 것」에 테두리')], asks=asks(A['06']), ai=1,
          tip='새 폴더에 `SKILL.md`와 `result_fields.json`이 있고, 본문에 설비 이름이나 날짜가 없으면 됩니다.'),

        S('1호기 맡겨 보기', '아까와 같은 명령입니다. 어떤 스킬을 쓰라는 말은 하지 않았습니다. 에이전트가 점검 스킬을 스스로 골라 읽는지 봅니다.',
          [(TERM, PASTE), (RESULT, '**F5**를 누르고 「펼친 스킬」 줄을 보세요. 그다음 남은 정비 목록을 그 아래 답안지와 한 줄씩 비교하세요.')], run=[(inspect('HYD-01'), R['06'])],
          seen=[L.later('「점검 기록 HYD-01」 카드 — 「펼친 스킬」 줄, 남은 정비 목록, 답안지에 테두리')], group='돌려 보기',
          tip=['경보 스킬이 아니라 점검 스킬을 읽었고, 답안지에 있는 일이 모두 나오면 됩니다. 한 가지 일을 두 줄로 나눠 적기도 합니다.', '「JSON 밖의 글이 함께 있어 …」라는 빨간 글이 떠도 목록이 나왔으면 괜찮습니다. LLM이 목록 앞뒤에 한마디를 덧붙인 것입니다.']),
        S('답안지와 다르면 원인부터 묻기', ['1호기 결과가 답안지와 같으면 이 단계는 읽기만 하고 넘어갑니다.', '다르면 결과를 손으로 고치지 않고 원인부터 묻습니다. 다른 줄과 「걸음 줄」에서 본 것을 함께 붙여야 Codex가 원인을 찾을 수 있습니다.'],
          [(RESULT, '답안지와 다른 줄을 찾고, 아래쪽 「걸음 줄」을 보세요.'), (CODEX, '다른 줄과 걸음을 하나씩 복사해 붙이고, 왜 다른지 물으세요. 정답 보기의 글은 「…」과 괄호 자리를 내가 본 글로 바꿔 보냅니다.', True),
           (CODEX, '까닭을 읽은 뒤 「추천한 대로 고쳐 줘」라고 보내세요.'), (TERM, AFTER), (RESULT, '**F5**를 누르고 답안지와 다시 비교하세요.')],
          run=[(inspect('HYD-01'), R['07'])], seen=[L.later('결과 화면 아래쪽 「걸음 줄」에 테두리')], asks=asks(A['08']), ai=1,
          tip='다시 돌린 결과가 답안지와 같은 뜻이면 됩니다. 이 현장의 적는 버릇이나 줄임말 때문이었으면, 그 까닭을 점검 스킬의 「놓치기 쉬운 것」에 한 줄로 남겨 달라고 합니다.'),
        S('3호기에도 그대로 맡기기', '스킬은 그대로 두고 설비만 바꿉니다. 3호기 답안지는 스킬을 쓰기 전에 정해 두었으니, 그것과 비교합니다.',
          [(TERM, PASTE), (RESULT, '**F5**를 누르고 3호기 답안지와 비교하세요.')], run=[(inspect('HYD-03'), R['08'])], seen=[L.later('「점검 기록 HYD-03」 카드 — 남은 정비 목록과 답안지에 테두리')],
          tip=['답안지에 있는 일이 모두 나오면 됩니다. 기한이 적혀 있지 않은 일은 「미정」이라고 나옵니다.', '빠진 일이나 답안지에 없는 일이 있으면, 앞 단계처럼 원인부터 묻습니다.']),

        S('처음 보는 2호기 맡기기', '답안지도 스킬도 1호기와 3호기 기록으로 만들었습니다. 2호기는 이 스킬이 처음 보는 기록이고, 답안지도 없습니다. 맞는지는 그 기록을 쓴 사람에게 물어야 합니다.',
          [(TERM, PASTE), (RESULT, '**F5**를 누르고 2호기의 남은 정비를 보세요.'), (TREE, '`data/inspections`의 `HYD-02_2026-11-11.md`를 열어, 여덟 번째 줄과 아홉 번째 줄의 끝을 보세요.')], run=[(inspect('HYD-02'), R['09a'])],
          seen=[L.later('「점검 기록 HYD-02」 카드 — 잘못 올라온 두 줄에 테두리'), L.file('data/inspections/HYD-02_2026-11-11.md', head(folder, 'data/inspections/HYD-02_2026-11-11.md', 4, skip=6)),
                L.table(('기록을 쓴 사람의 답', '「작동유가 줄어든 까닭 찾기와 리턴 배관 클램프 교체는 둘 다 10월 20일에 끝낸 일이에요. 저는 일을 끝내면 줄 끝 괄호에 끝낸 날짜만 적어요.」'))], group='처음 보는 기록',
          tip=['끝낸 두 가지가 남은 정비로 올라왔으면 다음 단계로 갑니다.', '두 가지가 처음부터 없으면, 스킬이 그 표시를 이미 끝난 일로 읽은 것입니다. 다음 두 단계는 읽기만 합니다.']),
        S('왜 남은 일로 봤는지 묻기', '결과에서 두 줄을 지우고 끝내면 다음 기록에서 또 틀립니다. 에이전트가 왜 그렇게 봤는지부터 묻습니다.',
          [(CODEX, '잘못 올라온 일과 기록을 쓴 사람의 답을 적고, 원인과 고칠 곳을 물으세요. 아직 고치지 말라고 합니다.')],
          side=[L.table(('잘못 올라온 일', '작동유가 줄어든 까닭 찾기, 리턴 배관 클램프 교체'), ('기록을 쓴 사람의 답', '둘 다 10월 20일에 끝냈고, 끝낸 일은 줄 끝 괄호에 날짜만 적는다'), ('물을 것', '왜 남은 일로 봤나. 스킬의 설명, 스킬의 본문, 지시 가운데 어디를 고치나'))],
          seen=[L.later('Codex 답 — 원인 줄과 고칠 곳 줄에 테두리')], asks=asks(A['10'][:1]), ai=1, tip='괄호 안의 날짜를 어떻게 읽을지 점검 스킬에 적혀 있지 않아서라는 답이 오면 됩니다. 고칠 곳은 점검 스킬의 본문입니다.'),
        S('점검 스킬에 한 줄 더하기', '「놓치기 쉬운 것」에 한 줄을 더합니다. 그 표시가 무슨 뜻인지만 적지 않고, **그래서 어떻게 하라**는 것까지 적어야 에이전트가 따릅니다.',
          [(CODEX, '그 표시는 끝냈다는 뜻이니 목록에서 빼라는 말을 더해 달라고 부탁하세요.'), (TREE, '점검 스킬의 `SKILL.md`를 열어 「놓치기 쉬운 것」에 더해진 줄을 읽으세요.'), (TERM, PASTE), (RESULT, '**F5**를 누르고 2호기 목록에서 두 가지가 빠졌는지 보세요.')],
          side=[L.later('점검 스킬 SKILL.md — 「놓치기 쉬운 것」에 더해진 줄에 테두리')], run=[(inspect('HYD-02'), R['09b'])], seen=[L.later('다시 돌린 2호기 결과 — 두 가지가 빠진 남은 정비 목록에 테두리')], asks=asks(A['10'][1:]), ai=1,
          tip=['10월 20일에 끝낸 두 가지가 빠지면 됩니다.', '또 나오면 같은 명령을 한 번 더 칩니다. 그래도 나오면, 점검 스킬에서 이 말과 반대로 말하는 줄을 찾아 고쳐 달라고 Codex에 부탁한 뒤 다시 칩니다.']),
        S('1호기와 경보도 그대로인지 보기', '스킬을 고쳤으니, 전에 맞던 결과가 틀어지지 않았는지 봅니다. 1호기 기록에도 괄호 안에 날짜가 든 줄이 있습니다(「다음 정기 점검(12/8) 때 또 본다」). 이 줄은 아직 남은 일입니다.',
          [(TERM, '첫 번째 명령을 실행하세요.'), (RESULT, '**F5**를 누르고 1호기 답안지와 비교하세요. 펌프 씰 줄이 그대로 있어야 합니다.'), (TERM, '두 번째 명령을 실행하세요.'), (RESULT, '**F5**를 누르고 경보 1의 「펼친 스킬」과 원인을 보세요.')],
          run=[(inspect('HYD-01'), R['09c']), ('python run.py agent 1', R['09d'])], seen=[L.later('1호기 결과 — 펌프 씰 줄에 테두리'), L.later('경보 1 카드 — 「펼친 스킬」 줄과 원인에 테두리')],
          tip=['1호기 결과가 답안지와 같고, 경보 1이 경보 스킬을 읽고 전과 같은 원인을 내면 됩니다.', '펌프 씰 줄이 빠졌으면 그 줄을 Codex에 붙이고 원인부터 묻습니다.']),

        S('정비팀 에이전트에게 맡기기', '정비팀 에이전트에는 아무것도 옮겨 적지 않았습니다. 같은 `skills` 폴더를 함께 읽을 뿐입니다. 내 에이전트가 처음에 틀렸던 2호기를 맡겨 봅니다.',
          [(TERM, PASTE + ' 명령 끝의 `--agent maintenance_team`이 정비팀 에이전트로 돌리라는 뜻입니다.'), (RESULT, '**F5**를 누르고, 카드 제목의 「정비팀 에이전트」와 「펼친 스킬」 줄을 보세요.')],
          run=[(inspect('HYD-02') + ' --agent maintenance_team', R['10'])], seen=[L.later('카드 제목의 「정비팀 에이전트」와 「펼친 스킬」 줄에 테두리')], group='정비팀 에이전트',
          tip=['정비팀 에이전트도 점검 스킬을 읽었고, 끝낸 두 가지가 목록에 없으면 됩니다. 또 나오면 같은 명령을 한 번 더 칩니다.', '스킬 한 곳을 고쳤는데 두 에이전트가 모두 고친 방법으로 일했습니다.']),
        S('내 말로 말해 보고 보관하기', '오른쪽 물음에 소리 내어 답해 보세요. 막히는 것이 있으면 그 단계로 돌아가 다시 봅니다.',
          [(CODE, '[파일(File)] → [모두 저장(Save All)]을 누르세요.'), (FILES, f'USB나 개인 클라우드에 새 폴더를 만드세요. `{name}` 안에서 **Ctrl+A**로 모두 고르고, **Ctrl**을 누른 채 `.env`를 한 번 눌러 뺀 뒤 새 폴더에 복사하세요. `.env`에는 키가 들어 있습니다.')],
          side=[L.table(('지시와 스킬', '지시에 무엇을 남기고 스킬로 무엇을 옮겼나. 왜 그렇게 나눴나'), ('맞는 스킬', '에이전트는 무엇을 보고 맞는 스킬을 골랐나'), ('한 줄을 더한 곳', '2호기에서 틀렸을 때 왜 결과가 아니라 스킬을 고쳤나'),
                        ('정비팀 에이전트', '스킬을 옮겨 적지 않았는데 어떻게 같은 방법으로 일했나'))], group='마무리'),
    ]


def skill_extra(folder, name):
    """추가 단계 — 기한 지난 정비를 점검 스킬 속 프로그램으로(자료: 랩 맨 위 extra/의 아침 담당 메모 한 장)."""
    memo, A = D.OVERDUE_MEMO.rstrip('\n').split('\n'), flow_asks('skill')[ADD]
    return [
        L.step('메모를 읽고 답안지에 기한 더하기', f'아침 담당자가 남은 정비 목록에서 가장 먼저 보고 싶은 것은 기한이 지난 정비입니다. 그 말과 기준일을 적은 메모가 `{EXTRA_FOLDER}` 폴더에 있습니다. 이번에도 답안지부터 고칩니다.',
               [(TREE, f'`{EXTRA_FOLDER}`를 펼쳐 `{D.OVERDUE_MEMO_FILE}`를 열고 읽으세요.'),
                (CODEX, '하던 대화에 이어서, 답안지의 줄마다 기한이 지났는지와 며칠 지났는지를 파이썬으로 계산해 더해 달라고 부탁하세요. ' + SAY_HELP, True),
                (TREE, '`app/features`의 `inspection_expected.csv`를 열어, 줄 끝에 더해진 두 칸을 보세요. ' + WRAP)],
               side=[L.file(f'{EXTRA_FOLDER}/{D.OVERDUE_MEMO_FILE}', '\n'.join(['…'] + memo[2:])), L.later('답안지에 더해진 두 칸에 테두리')], asks=asks(A[:1]), ai=1, group='추가 단계', care=WAIT,
               tip='1호기 리턴 필터 엘리먼트 교체(기한 11월 20일)가 4일 지난 것으로 나오고, 기한이 「미정」인 줄은 두 칸이 비어 있으면 됩니다.'),
        L.step('계산하는 코드를 점검 스킬에 넣기', '날짜 계산은 언제 해도 같은 답이 나와야 하니, LLM이 아니라 코드가 맡습니다. 방금 한 계산을 파이썬 코드로 만들어 점검 스킬 폴더에 넣고, 스킬 본문에는 그 코드를 돌려 나온 값을 쓰라고 적습니다.',
               [(CODEX, '계산하는 코드를 점검 스킬에 넣고, 기준일은 일을 맡기는 글에서 찾아 쓰게 해 달라고 부탁하세요.'), (TERM, AFTER), (RESULT, '**F5**를 누르고 기한 칸을 답안지와 비교하세요. 그다음 「걸음 줄」에서 코드를 돌린 걸음을 찾으세요.')],
               run=[('python run.py inspect HYD-01', SHOWN['skill']['12'])], seen=[L.later('「걸음 줄」의 run_skill_script 줄 — 넣은 날짜에 테두리')], asks=asks(A[1:]), ai=1,
               tip=['「걸음 줄」에 `run_skill_script`가 있고, 기한이 지났는지와 며칠 지났는지가 답안지와 같으면 됩니다.', '**내 말로** 며칠 지났는지를 왜 코드로 계산했는지, 기준일을 왜 스킬에 적지 않았는지 말해 봅니다.'])]

# ───────────── VS Code 2 — 6-6 MCP 서버 만들기 ─────────────
def server_skeleton(folder):
    """빈 서버 골격에서 학생이 볼 줄 — 머리 첫 줄, 기록 폴더 자리, 서버를 띄우는 줄(도구가 아직 없다는 것이 보인다)."""
    lines = (Path(folder) / SERVER_FILE).read_text(encoding='utf-8').rstrip('\n').split('\n')
    pick = [lines[0], '…'] + [x for x in lines if x.startswith('RECORDS')] + ['', *lines[lines.index("if __name__ == '__main__':"):]]
    return '\n'.join(pick)


def mcp_steps(folder, name):
    A, S, R = flow_asks('mcp'), L.step, SHOWN['mcp']
    memo = 'data/notes/monday_meeting_memo.md'
    ask = lambda task, more='': f'python run.py ask "{task}"{more}'
    team, fleet = ' --agent maintenance_team', f'python run.py fleet "{TASK_FLEET}"'
    dates = lambda asset, first, last: f'{CALL}{asset} {FROM}={first} {TO}={last}'
    # 이름이 다르면 오류 글이 맞는 이름을 알려 준다(mcp_client 「이 서버에 없는 도구입니다. 있는 도구: …」 · mcp_server 「넣은 값 오류 — … 이 도구가 받는 값: …」) — 파일을 뒤지게 하지 않는다
    renamed = '「이 서버에 없는 도구입니다」나 「넣은 값 오류」가 나오면 내 도구의 이름이 영상과 다른 것이니, 그 글에 적힌 이름으로 바꿔 다시 칩니다.'
    return [
        open_step(name, '옆에 함께 나오는 `maintenance-system`은 회사의 정비 시스템을 대신하는 폴더입니다. 에이전트가 옆에서 찾으니, 지우거나 옮기지 않습니다.'),
        S('받은 폴더 보기', '앞 실습을 마친 에이전트와, 새로 만들 점검 기록 서버의 빈 파일이 들어 있습니다. 에이전트와 스킬은 강사가 만든 판이라, 내가 만든 것과 조금 달라도 이 판으로 시작합니다.',
          [(FILES, '압축을 푼 폴더에서 `maintenance-system` 안의 `inspections`를 열어, 점검 기록이 들어 있는지 보세요.'), (TREE, '`app`과 그 안의 `features`를 펼쳐 `inspection_server.py`를 찾으세요.')],
          side=[L.later('파일 탐색기 — maintenance-system/inspections의 점검 기록 파일들'), L.later('VS Code 탐색기 — app/features의 inspection_server.py · skills · maintenance_team에 테두리'),
                L.table(('`maintenance-system`', '정비 시스템. 설비 여섯 대의 1년 치 점검 기록과, 정비팀이 운영하는 정비 요청 서버가 있습니다'),
                        ('`app/features`', '내 에이전트. 짧은 지시와 도구 네 개가 있고, `skills`에 경보 스킬과 점검 스킬이 있습니다'),
                        ('`maintenance_team`', '정비팀 에이전트. 지시와 설정만 있습니다'),
                        ('`inspection_server.py`', '점검 기록 서버 파일. MCP로 주고받는 부분은 미리 들어 있고, 도구를 넣을 자리가 비어 있습니다'),
                        ('`inspection_expected.csv`', '앞 실습에서 정한 점검 답안지'), ('`data/notes`', '뒤에서 읽을 설비보전팀장의 메모'), *COMMON)],
          tip='점검 기록과 서버 파일이 보이면 됩니다. 나머지는 열어 보지 않아도 됩니다.'),
        key_step(name, '`python run.py ask` · `fleet` · `agent`', '. 터미널을 하나 더 열어 정비 요청 서버도 켜 둡니다(「정비 요청 서버 켜기」 단계의 명령)'),
        S('그래프 올리고 지금 도구 보기', '이 폴더의 그래프 DB에 그래프를 올리고, 지금 에이전트가 어떤 도구를 쓰는지 봅니다.',
          [(DOCKER, '바탕 화면에서 [Docker Desktop]을 열고, 왼쪽 아래가 **Engine running**이 될 때까지 기다리세요.'), (TERM, NEW_TERM + '첫 번째 명령을 복사해 붙여 넣고 **Enter**를 누르세요. 처음에는 1분쯤 걸립니다.'),
           (TERM, '두 번째 명령을 실행하세요. 글이 길게 나옵니다. ' + TO_TOP)], side=[L.screen('도커'), L.screen('새 터미널')], run=[('python run.py load', R['01a']), ('python run.py tools', R['01b'])],
          tip='「그래프를 랩 DB에 올렸습니다」가 나오고, 도구가 다섯 개 보이면 됩니다. 점검 기록을 찾는 도구는 아직 없습니다.'),

        S('점검 기록을 찾는 도구 만들기', '에이전트가 정비 시스템에서 점검 기록을 직접 찾게 합니다. 이 도구는 에이전트 안이 아니라 점검 기록 서버에 만듭니다. 그래야 정비팀 에이전트도 같은 서버에 연결해서 씁니다.',
          [(CODEX, NEW_CHAT), (CODEX, '오른쪽 표의 다섯 가지를 정해, 점검 기록 서버에 도구를 만들어 달라고 부탁하세요. ' + SAY_HELP, True), (TREE, '`inspection_server.py`를 열어, 새로 생긴 함수와 그 아래 설명을 읽으세요.')],
          side=[L.screen('새 대화'), L.table(('넣을 값', '설비. 기간도 넣으면 그 사이의 기록만 찾습니다'), ('돌려줄 것', '점검 기록 원문을 날짜순으로. 점검한 날과 파일 이름, 줄 번호도 함께'), ('찾는 것이 없을 때', '빈 결과만 보내지 않고 무엇이 없는지 알립니다'),
                                                 ('도구 설명', '처음 보는 LLM도 언제 쓰는 도구인지 알 수 있게 씁니다'), ('연결', '아직 하지 않습니다. 점검 기록 서버를 확인한 뒤에 합니다')), L.file(SERVER_FILE, server_skeleton(folder))],
          seen=[L.later('inspection_server.py에 생긴 함수 — def 줄과 설명, Args에 테두리')], asks=asks(A['03']), ai=1, group='점검 기록 서버', care=WAIT, tip='함수 하나와 그 설명이 생기면 됩니다. 함수 이름이 곧 도구 이름입니다.'),
        S('읽을 수 있는 곳 정하기', ['점검 기록 서버가 할 일은 점검 기록을 읽어 주는 것뿐입니다. 그래서 점검 기록 폴더 밖은 읽지 못하고, 아무것도 바꾸지 못하게 **코드로** 막습니다.', '읽기 전용 표시도 붙입니다. 표시는 연결하는 쪽에 알려 주는 안내라, 이것만으로는 막히지 않습니다.'],
          [(CODEX, '점검 기록 폴더 안만 읽게 막고, 읽기 전용 표시를 붙여 달라고 부탁하세요.'), (TERM, AFTER)], run=[(f'python run.py server-tools {SERVER_FILE}', R['03a'])],
          seen=[L.later('server-tools 결과 — 도구 이름, 넣을 값의 이름, readOnlyHint=true에 테두리')], asks=asks(A['04']), ai=1, tip=['「서버가 붙인 표시: readOnlyHint=true」가 나오면 됩니다. 「■」 옆이 도구 이름이고, 「넣을 값」 옆이 넣을 값의 이름입니다.', '명령이 오류로 멈추면, 터미널에 나온 글을 복사해 Codex에 붙이고 고쳐 달라고 한 뒤 같은 명령을 다시 칩니다. 키나 인터넷 연결 이야기면 그 글에 적힌 대로 합니다. 이 뒤의 단계에서도 마찬가지입니다.']),
        S('정말 막혔는지 불러 보기', '설비를 넣을 자리에 점검 기록 폴더 밖을 가리키는 값을 넣어 봅니다. 이 값은 실습 폴더에 있는 아침 담당자의 메모를 가리킵니다.',
          [(TERM, PASTE + ' ' + renamed)], run=[(CALL + OUTSIDE(name), R['03b'])], seen=[L.later('돌려준 것 — 점검 기록 폴더 밖이라 읽을 수 없다는 줄에 테두리')],
          tip=['점검 기록 폴더 밖이라 읽을 수 없다고 나오면 됩니다.', '메모의 글이 나오면 아직 막히지 않은 것입니다. 나온 글을 Codex에 붙이고 원인부터 묻습니다.']),

        S('내 에이전트를 점검 기록 서버에 연결하기', '폴더에 에이전트가 둘이니, 정비팀 에이전트가 아니라 내 에이전트라고 말해 줍니다. 지금 쓰던 도구는 그대로 둡니다.',
          [(CODEX, '내 에이전트를 점검 기록 서버에 연결해 달라고 부탁하세요.'), (TREE, '`app/features`의 `agent.json`을 열어, `mcp_servers` 뒤에 `inspection_server.py`가 있는지 보세요. ' + WRAP), (TERM, PASTE + ' ' + TO_TOP)],
          side=[L.later('agent.json(Alt+Z로 접은 모습) — mcp_servers와 inspection_server.py에 테두리')], run=[('python run.py tools', R['04'])], asks=asks(A['05']), ai=1, group='연결하기',
          tip='방금 친 명령 바로 아래에 「점검 기록 서버(…) — 연결됨」이 나오고, 도구가 여섯 개가 되면 됩니다. 새 도구 옆에는 「에이전트 안 도구」 대신 점검 기록 서버의 이름이 붙습니다.'),
        S('점검 스킬이 기록을 스스로 찾게 고치기', '점검 스킬은 아직 받은 기록 두 건을 읽는 데서 시작합니다. 설비만 알려 줘도 기록을 찾아, 가장 최근 두 건을 이어 읽게 고칩니다.',
          [(CODEX, '점검 기록 도구로 기록부터 찾게 점검 스킬을 고쳐 달라고 부탁하세요.'), (TERM, AFTER + ' ' + UNTIL), (RESULT, KEEP_OPEN)], run=[(ask(TASK_1), R['05'])],
          seen=[L.later('「걸음 줄」 — 점검 기록 도구를 부른 줄과 그 옆 서버 이름에 테두리')], asks=asks(A['06']), ai=1, care=MY_TERMINAL,
          tip=['「걸음 줄」에 점검 스킬을 읽은 걸음과 점검 기록 도구를 부른 걸음이 있으면 됩니다.', '남은 정비가 아래 답안지와 같은 뜻인지도 봅니다. 다르면 다른 줄을 복사해 Codex에 붙이고, 왜 다른지부터 물은 뒤 고쳐 달라고 합니다.', REOPEN(name)]),
        S('서버를 켜지 않고 돌려 보기', 'MCP 서버는 꺼져 있을 때도 있습니다. 그때 에이전트가 뭐라고 답하는지 봅니다. 파일은 그대로 두고, 이번 한 번만 점검 기록 서버를 켜지 않습니다.',
          [(TERM, PASTE + f' `{SERVER_ID}`는 영상에서 쓴 서버 이름입니다. `agent.json`에 적힌 이름이 다르면 그 이름으로 바꿔 칩니다.'), (RESULT, '**F5**를 누르고 빨간 글과 「확인하지 못한 것」을 보세요.')],
          run=[(ask(TASK_1, f' --without-server {SERVER_ID}'), R['06'])], seen=[L.later('서버를 띄우지 않았다는 빨간 글과 「확인하지 못한 것」에 테두리')], tip='점검 기록을 확인하지 못했다고 나오면 됩니다. 남은 정비가 「없다」고 말하지 않습니다.'),
        S('정비팀 에이전트도 연결하기', '점검 기록 서버를 따로 만든 까닭이 여기 있습니다. 서버 코드는 고치지 않고, 정비팀 에이전트의 설정에 한 줄만 더합니다.',
          [(CODEX, '정비팀 에이전트의 설정만 고쳐, 점검 기록 서버에 연결해 달라고 부탁하세요.'), (TREE, '`maintenance_team`의 `agent.json`을 열어, 내 에이전트와 같은 서버 파일이 적혔는지 보세요.'), (TERM, PASTE), (RESULT, '**F5**를 누르고 3호기 답안지와 비교하세요.')],
          run=[(ask(TASK_TEAM, team), R['07'])], side=[L.later('maintenance_team의 agent.json(접은 모습) — inspection_server.py에 테두리')], seen=[L.later('카드 제목의 「정비팀 에이전트」와 남은 정비 세 줄에 테두리')], asks=asks(A['08']), ai=1, tip='카드 제목이 「정비팀 에이전트」이고, 남은 정비가 3호기 답안지와 같은 뜻이면 됩니다.'),

        S('정비 요청 서버 켜기', '이번에는 남이 만든 MCP 서버를 씁니다. 정비팀이 운영하는 정비 요청 서버입니다. 회사라면 정비팀 컴퓨터에 늘 켜져 있고, 이 실습에서는 내 PC에서 대신 켭니다.',
          [(TERM, '터미널 칸 오른쪽 위의 [+]를 눌러 새 터미널을 열고, 오른쪽 명령을 실행하세요.'), (SERVER, '「기다립니다」가 나오면 이 터미널은 그대로 두세요. 닫으면 정비 요청 서버가 꺼집니다.'), (TERM, '[+]를 한 번 더 눌러 새 터미널을 여세요. 뒤의 명령은 새 터미널에서 칩니다.')],
          side=[L.later('터미널 칸 오른쪽 위의 + 단추에 테두리')], run=[(REQUEST_SERVER, R['08a'])], seen=[L.later('터미널 칸 오른쪽의 목록 — 서버를 켠 터미널과 새로 연 터미널에 테두리')], group='정비 요청 서버',
          tip='터미널 칸 오른쪽 목록에서 이름을 누르면 터미널을 오갈 수 있습니다.'),
        S('정비 요청 서버의 도구 설명 읽기', '남이 만든 MCP 서버는 연결하기 전에 도구 설명부터 읽습니다. LLM이 이 글을 읽고 따르기 때문입니다. 하는 일과 상관없는 지시가 섞여 있지 않은지 봅니다.',
          [(TERM, PASTE + ' ' + TO_TOP + ' 두 도구의 설명을 읽으세요.')], run=[(f'python run.py server-tools {REQUESTS_URL}', R['08b'])],
          seen=[L.table(('`list_requests`', '정비 요청을 읽습니다. 내 에이전트에게는 이것만 있으면 됩니다'), ('`create_request`', '정비 요청을 등록합니다. 등록하면 정비팀이 일정을 잡습니다. 한 번 하면 되돌릴 수 없는 일이라 사람이 합니다'))], tip='읽는 도구와 등록하는 도구, 두 개가 보이면 됩니다. 두 설명에는 하는 일만 적혀 있습니다.'),
        S('읽는 도구만 쓰게 연결하기', '연결할 때 쓸 도구를 고릅니다. 고른 도구만 적어 두는 이 목록이 이론에서 본 허용 목록입니다.',
          [(CODEX, '정비 요청 서버의 주소를 알려 주고, 내 에이전트가 읽는 도구만 쓰게 연결해 달라고 부탁하세요.'), (TREE, '`app/features`의 `agent.json`을 열어 `enabled_tools`를 보세요.'), (TERM, PASTE + ' ' + TO_TOP)],
          side=[L.table(('주소', f'`{REQUESTS_URL}`'), ('연결할 에이전트', '내 에이전트만'), ('쓸 도구', '정비 요청을 읽는 도구만. 등록하는 도구는 목록에 아예 들어오지 않게')), L.later('agent.json(접은 모습) — enabled_tools에 테두리')],
          run=[('python run.py tools', R['08c'])], asks=asks(A['09']), ai=1, tip='방금 친 명령 아래만 봅니다. 정비 요청 서버 줄에 「서버가 내놓은 2개 가운데 허용 목록의 것만」이 나오고, 도구 목록에 `create_request`가 없으면 됩니다.'),
        S('답안지에 정비 요청 더하기', '남은 정비마다 이미 요청한 일인지도 적게 합니다. 아침 담당자가 같은 요청을 두 번 넣지 않게 하려는 것입니다. 이번에도 답안지부터 고칩니다.',
          [(CODEX, '1호기 답안지의 줄마다 이미 요청해 둔 것이 있는지 적어 달라고 부탁하세요.'), (TREE, '`app/features`의 `inspection_expected.csv`를 열어, 1호기 줄에 더해진 정비 요청 칸을 보세요.'),
           (TERM, PASTE + ' 할 일(`task`)과 상태(`status`)를 답안지와 비교하세요.')],
          side=[L.table(('같은 일의 요청', '할 일이 같을 때만 이미 요청한 것으로 봅니다'), ('필요한 다른 일의 요청', '따로 적습니다. 어큐뮬레이터 압력을 재려면 먼저 고쳐야 하는 압력 게이지가 그렇습니다'))],
          run=[(f'python run.py call {REQUESTS_URL} list_requests asset=HYD-01', R['10a'])], seen=[L.later('답안지 — 리턴 필터 줄과 어큐뮬레이터 줄의 정비 요청 칸에 테두리')], asks=asks(A['10'][:1]), ai=1,
          tip='답안지의 리턴 필터 엘리먼트 교체 줄에는 이미 요청돼 대기 중이라고, 어큐뮬레이터 압력 측정 줄에는 게이지 수리 요청이 진행 중이라고 적혔으면 됩니다.'),
        S('점검 스킬에 정비 요청 확인 더하기', '점검 스킬에 할 일을 하나 더합니다. 남은 정비를 추린 뒤 정비 요청 서버에서 그 설비의 요청을 읽고, 답안지와 같은 기준으로 적게 합니다.',
          [(CODEX, '점검 스킬에 정비 요청을 확인하는 일을 더해 달라고 부탁하세요.'), (TERM, AFTER), (RESULT, '**F5**를 누르고 정비 요청 칸을 답안지와 비교하세요.')], run=[(ask(TASK_1), R['09'])],
          seen=[L.later('남은 정비 표의 정비 요청 칸에 테두리')], asks=asks(A['10'][1:]), ai=1, tip='「걸음 줄」에 점검 기록 서버와 정비 요청 서버의 도구가 모두 있고, 정비 요청 칸이 답안지와 같으면 됩니다.'),

        S('목록에 없던 방진 고무 찾기', '1호기 목록을 본 설비보전팀장이 메모를 남겼습니다. 봄에 갈기로 한 방진 고무가 목록에 없다고 합니다. 에이전트에게 그것만 물어봅니다.',
          [(TREE, '`data/notes`의 `monday_meeting_memo.md`를 열어 읽으세요.'), (TERM, PASTE), (RESULT, '**F5**를 누르고, 방진 고무 이야기가 언제까지 기록에 있는지 보세요.')], side=[L.file(memo, head(folder, memo, 20))], run=[(ask(TASK_RUBBER), R['n1'])],
          seen=[L.later('방진 고무를 찾은 답 — 4월, 5월, 6월부터의 줄에 테두리')], group='공장 전체 맡기기', care='여기서부터 「정비 회의 자료 만들기」까지는 정비 요청 서버가 켜져 있어야 합니다. 꺼졌으면 「정비 요청 서버 켜기」 단계의 명령을 다시 칩니다.', tip='4월과 5월 기록에는 있고 그 뒤로는 없다고 나오면 됩니다.'),
        S('5월과 6월 기록 직접 보기', '정말 사라졌는지 기록을 직접 봅니다. 5월 기록의 「남은 일」 두 가지가 6월 기록의 「지난 점검에서 남은 일」에도 있는지 맞춰 봅니다.',
          [(TERM, PASTE + ' 그 명령이 보일 때까지 위로 올려, 5월 기록부터 읽으세요. ' + renamed)], run=[(dates('HYD-01', '2026-05-01', '2026-06-30'), R['n2'])], seen=[L.later('5월 「남은 일」의 방진 고무 줄과 6월 「지난 점검(5/12)에서 남은 일」에 테두리')],
          tip=['6월 기록의 「지난 점검(5/12)에서 남은 일」에는 오일 쿨러 호스 하나만 있습니다. 방진 고무는 끝났다는 말 없이 빠졌습니다.', '목록에서 빠진 까닭은, 맡기는 글에도 점검 스킬에도 최근 두 건이라고 적었기 때문입니다.']),
        S('점검 스킬이 1년 치를 읽게 고치기', '최근 두 건만 읽던 것을, 그 설비의 기록을 모두 이어 읽게 고칩니다. 사라진 일은 남았다고도 끝났다고도 할 수 없으니 「끝났는지 모르는 일」로 따로 모읍니다.',
          [(CODEX, '오른쪽 표의 네 가지를 담아 점검 스킬을 고쳐 달라고 부탁하세요.'), (TERM, AFTER + ' 1분 남짓 걸립니다.'), (RESULT, '**F5**를 누르고 「끝났는지 모르는 일」을 보세요.')],
          side=[L.table(('읽을 기록', '그 설비의 기록 모두. 「남은 일」에 적힌 일은 마지막 기록까지 따라갑니다'), ('끝났는지 모르는 일', '끝났다는 말도, 안 하기로 했다는 말도 없이 사라진 일'), ('날짜', '처음 적힌 날짜와 마지막으로 적힌 날짜'), ('결과의 형식', '새 목록과 날짜를 적을 칸도 함께 만듭니다'))],
          run=[(ask(TASK_YEAR), R['n3'])], seen=[L.later('「끝났는지 모르는 일」의 방진 고무 줄에 테두리')], asks=asks(A['12']), ai=1,
          tip=['전에 찾던 일이 그대로 있고, 방진 고무가 「끝났는지 모르는 일」에 나오면 됩니다. 답안지는 최근 두 건으로 만든 것이라 방진 고무가 없습니다.', '「끝났는지 모르는 일」이 화면에 없으면 결과의 형식에도 그 칸을 만들어 달라고 합니다. 빨간 글이 뜨면 같은 명령을 한 번 더 칩니다.']),
        S('정비팀 에이전트도 정비 요청 서버에 연결하기', '회의 자료는 정비팀 에이전트의 일입니다. 이미 요청한 일인지 알 수 있게 정비 요청 서버에도 연결합니다. 내 에이전트처럼 읽는 도구만 허용합니다.',
          [(CODEX, '정비팀 에이전트도 읽는 도구만 쓰게, 정비 요청 서버에 연결해 달라고 부탁하세요.'), (TREE, '`maintenance_team`의 `agent.json`을 열어 `enabled_tools`를 보세요.')], side=[L.later('maintenance_team의 agent.json(접은 모습) — enabled_tools에 테두리')], asks=asks(A['13']), ai=1,
          tip='`list_requests` 하나만 있으면 됩니다. 내 에이전트에 적힌 것과 같습니다.'),
        S('설비 여섯 대 맡기기', '한 대에 1년 치면 기록이 열두 건, 여섯 대면 일흔두 건입니다. 한꺼번에 읽으면 빠뜨리기 쉽습니다. 그래서 `fleet` 명령이 한 대씩 따로 맡기고, 답을 표 하나로 모읍니다.',
          [(TERM, PASTE + ' 여섯 대라 몇 분 걸립니다. 「모은 표」로 시작하는 줄이 나오면 끝난 것입니다.'), (FLEET, '브라우저에 표가 저절로 열립니다. 맨 위 「끝났는지 모르는 일」부터 아래 「남은 정비」까지 내려가며 보세요.')], run=[(fleet + team, R['n4'])],
          seen=[L.later('모은 표 맨 위 — 「끝났는지 모르는 일」 제목과 첫 줄에 테두리')],
          tip=['영상에서는 「끝났는지 모르는 일」이 열한 건, 「남은 정비」가 열세 건이었습니다. 한두 건은 다를 수 있습니다.', '표에 넣지 못한 설비가 있다는 빨간 글이 나오면, 같은 명령을 다시 치고 표에서 **F5**를 누릅니다. 두 번째부터는 표가 저절로 열리지 않습니다.', '이 표를 닫았으면 `output` 폴더의 `fleet.html`을 두 번 눌러 다시 엽니다.']),
        S('모은 표를 기록과 맞춰 보기', '회의에 내기 전에 몇 줄을 골라 기록과 맞춰 봅니다. 영상에서는 3호기의 안전밸브 검사와 5호기의 유온을 봅니다.',
          [(FLEET, '「끝났는지 모르는 일」에서 3호기(HYD-03) 안전밸브 줄을 찾아, 마지막으로 적힌 날짜를 보세요. 5호기(HYD-05) 유온 줄도 있는지 찾아보세요. 유온 줄은 없을 수도 있습니다.'),
           (TERM, '첫 번째 명령을 실행하고, 그 명령이 보일 때까지 위로 올리세요. 안전밸브가 마지막으로 나오는 기록을 찾으세요. ' + renamed), (TERM, '두 번째 명령을 실행하고, 8월 기록의 「이번에 본 것」에서 유온을 찾으세요.')],
          run=[(dates('HYD-03', '2026-02-01', '2026-05-31'), R['n2']), (dates('HYD-05', '2026-07-01', '2026-08-31'), R['n2'])], side=[L.later('모은 표 — 3호기 안전밸브 줄과 마지막으로 적힌 날짜에 테두리')], seen=[L.later('5호기 8월 기록 — 「이번에 본 것」의 유온 줄에 테두리')],
          tip=['안전밸브 이야기는 3월 12일 기록까지만 나옵니다. 표의 마지막으로 적힌 날짜와 같으니 표가 맞습니다.', '5호기 유온은 7월에 다시 보기로 했고, 8월 기록에 값이 적혀 있습니다. 다시 본 것이니 끝난 일입니다. 내 표에 유온 줄이 있으면 에이전트가 잘못 본 것이고, 없으면 제대로 본 것입니다. 어느 쪽이든 다음 단계로 갑니다.']),
        S('점검 스킬에 한 줄 더하고 두 대만 다시 맡기기', '다시 봤다는 말 없이 값만 적혀 있어도 다시 본 것으로 알아보게, 점검 스킬의 「놓치기 쉬운 것」에 한 줄을 더합니다. 내 표에 유온이 없었어도 더해 둡니다.',
          [(CODEX, '그 한 줄을 더해 달라고 부탁하세요.'), (TERM, AFTER + ' `1 5`는 1호기와 5호기만 다시 맡기라는 뜻입니다.'), (FLEET, '**F5**를 누르고 5호기와 1호기의 줄을 보세요. 이번에는 새 창이 열리지 않습니다.')], run=[(f'{fleet} 1 5{team}', R['n6'])],
          seen=[L.later('다시 모은 표 — 1호기 방진 고무 줄에 테두리')], asks=asks(A['14']), ai=1,
          tip='5호기 유온이 없고, 1호기의 주 펌프 씰과 방진 고무가 그대로 있으면 됩니다. 유온이 또 나오면 같은 명령을 한 번 더 치고 **F5**를 누릅니다.'),
        S('회의 자료 스킬 만들기', '팀장의 마지막 부탁은 같은 부품에 걸린 일을 묶는 것입니다. 이 방법은 회의 자료를 만들 때만 필요하니, 정비팀 에이전트의 지시가 아니라 새 스킬에 적습니다.',
          [(CODEX, '정비 회의 자료를 만들 때 쓰는 스킬을 만들어 달라고 부탁하세요.'), (TREE, '`skills`에 새로 생긴 폴더의 `SKILL.md`를 열어 맨 위 설명을 읽으세요.')],
          side=[L.table(('묶을 일', '같은 부품에 할 일이 여럿이거나, 서로 붙어 있는 부품에 걸린 일'), ('묶지 않을 일', '설비가 다른 일'), ('적을 것', '표에 있는 번호와 할 일, 같이 보면 좋은 까닭'), ('결과의 형식', '점검 스킬처럼 함께 만듭니다. 이것이 없으면 회의 자료에 옮겨 넣지 못합니다'))],
          seen=[L.later('회의 자료 스킬 SKILL.md — description 줄에 테두리')], asks=asks(A['15']), ai=1, tip='새 폴더에 `SKILL.md`와 `result_fields.json`이 있으면 됩니다.'),
        S('정비 회의 자료 만들기', '에이전트는 앞에서 한 일을 기억하지 못합니다. 그래서 아까 모은 표를 함께 줍니다. 명령 끝의 `--with-table`이 그 뜻입니다.',
          [(TERM, PASTE + ' 「회의 자료」로 시작하는 줄이 나오면 끝난 것입니다.'), (MEETING, '브라우저에 회의 자료가 저절로 열립니다. 「끝났는지 모르는 일」 표 아래의 「같이 볼 일」을 보세요.')], run=[(ask(TASK_MEETING, team + ' --with-table'), R['n5'])],
          seen=[L.later('정비 회의 자료 — 「같이 볼 일」 표에 테두리')],
          tip=['1호기 구동 모터의 두 가지 일이 함께 묶였으면 됩니다. 무엇부터 할지 정하고 정비 요청을 올리는 것은 회의에서 사람이 합니다.', '「회의 자료를 쓰지 않았습니다」가 나오면, 새 스킬에 결과의 형식도 만들어 달라고 한 뒤 같은 명령을 다시 칩니다.']),

        S('서버를 끄고 내 말로 말해 보기', '오른쪽 물음에 소리 내어 답해 보세요. 막히는 것이 있으면 그 단계로 돌아가 다시 봅니다.',
          [(SERVER, '터미널 칸 오른쪽 목록에서 서버를 켠 터미널을 누르고, 그 안을 한 번 누른 뒤 [Ctrl+C]를 누르세요. 「정비 요청 서버를 끕니다」가 나오면 꺼진 것입니다.'), (CODE, '[파일(File)] → [모두 저장(Save All)]을 누르세요.'),
           (FILES, f'USB나 개인 클라우드에 새 폴더를 만드세요. `{name}` 안에서 **Ctrl+A**로 모두 고르고, **Ctrl**을 누른 채 `.env`를 한 번 눌러 뺀 뒤 새 폴더에 복사하세요. `.env`에는 키가 들어 있습니다. `maintenance-system` 폴더도 그 옆에 복사합니다.')],
          side=[L.table(('점검 기록 서버', '도구를 왜 에이전트 안이 아니라 점검 기록 서버에 만들었나'), ('막은 것과 표시', '코드로 막은 것과 읽기 전용 표시는 무엇이 다른가'), ('정비팀 에이전트', '연결할 때 고친 곳은 어디 하나였나'),
                        ('허용 목록', '정비 요청 서버에서 어느 도구를 왜 뺐나'), ('방진 고무', '처음에 왜 목록에서 빠졌고, 무엇을 고쳐 찾았나'))], group='마무리'),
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
        L.step('그래프 DB와 정비 요청 서버 켜기', '이번에는 그래프를 읽는 일을 맡깁니다. 내 에이전트는 정비 요청 서버에도 연결돼 있습니다. 둘 다 먼저 켜 둡니다.',
               [(CODE, f'실습을 마친 `{name}` 폴더를 여세요.'), (DOCKER, '왼쪽 아래가 **Engine running**인지 보세요.'), (TERM, '위쪽 메뉴의 [터미널(Terminal)] → [새 터미널(New Terminal)]을 누르고, 첫 번째 명령을 실행하세요.'),
                (TERM, '두 번째 명령을 실행하세요.'), (SERVER, '「기다립니다」가 나오면 이 터미널은 그대로 두고, 터미널 칸 오른쪽 위의 [+]로 새 터미널을 여세요.')],
               side=[L.screen('도커'), L.screen('새 터미널')], run=[('python run.py load', R['01a']), (REQUEST_SERVER, R['11a'])], seen=[L.later('터미널 칸 오른쪽 위의 + 단추에 테두리')], group='추가 단계',
               tip=['「그래프를 랩 DB에 올렸습니다」와 「기다립니다」가 나오면 됩니다. 정비 요청 서버를 끄지 않고 바로 이어 왔으면 두 번째 명령은 건너뜁니다.', REOPEN(name)]),
        L.step('지식 도구를 지식 그래프 서버로 옮기기', '에이전트 안에 남은 지식 도구는 그래프를 읽는 도구입니다. 이것도 MCP 서버로 옮기면 정비팀 에이전트도 쓸 수 있습니다. 함수와 설명은 고치지 않고 그대로 옮깁니다.',
               [(CODEX, '하던 대화에 이어서, 지식 도구를 지식 그래프 서버로 옮기고 내 에이전트를 거기에 연결해 달라고 부탁하세요. ' + SAY_HELP), (TERM, '답이 다 나오면 첫 번째 명령을 실행하세요.'), (RESULT, '**F5**를 누르고, 경보 1의 원인을 답안지와 비교하세요.'), (TERM, '두 번째 명령을 실행하세요. ' + TO_TOP)],
               run=[('python run.py agent 1', R['11b']), ('python run.py tools', R['11c'])], seen=[L.later('경보 1 카드 — 원인과 답안지에 테두리'), L.later('도구 목록 — run_graph_query 줄과 그 옆 「지식 그래프 서버」에 테두리')], asks=asks(A[:1]), ai=1, care=WAIT,
               tip=['경보 1의 결과가 전과 같고, `run_graph_query` 옆에 「지식 그래프 서버」가 붙으면 됩니다.', '「도구 이름 run_graph_query가 두 곳에 있습니다」라며 멈추면, `app/features`의 `tools.py`에서 `run_graph_query`만 지워 달라고 합니다. 나머지 도구 세 개는 그대로 둡니다.']),
        L.step('정비팀 에이전트도 지식 그래프 서버에 연결하기', '정비팀 에이전트에는 그래프를 읽는 도구가 없었습니다. 설정에 한 줄을 더한 뒤, 그래프가 있어야 답할 수 있는 일을 맡깁니다.',
               [(CODEX, '정비팀 에이전트의 설정만 고쳐, 지식 그래프 서버에 연결해 달라고 부탁하세요.'), (TERM, AFTER), (RESULT, '**F5**를 누르고, 부품 이름과 그 부품을 쓰는 설비를 보세요.'), (SERVER, '다 봤으면 터미널 칸 오른쪽 목록에서 서버를 켠 터미널을 누르고, 그 안을 한 번 누른 뒤 [Ctrl+C]를 누르세요.')],
               run=[(f'python run.py ask "{TASK_GRAPH}" --agent maintenance_team', R['12'])], seen=[L.later('답의 부품 줄과 설비 목록에 테두리')], asks=asks(A[1:]), ai=1,
               tip=[f'부품은 {PART_GRAPH}이고, 쓰는 설비는 {" · ".join(part_users(folder, PART_GRAPH))}입니다. 3호기 말고 나머지가 답에 빠짐없이 나오면 됩니다.', '**내 말로** 설정 한 줄만 더했는데 정비팀 에이전트가 어떻게 그래프를 읽을 수 있게 됐는지 말해 봅니다.']),
    ]


READY = {'skill': '6-3 실습 파일, Codex를 쓸 수 있는 VS Code, Docker Desktop, LLM 키가 필요합니다. 키가 없으면 「LLM 키 넣기」 단계에 적힌 대로 완성본에서 봅니다.',
         'mcp': '6-6 실습 파일, Codex를 쓸 수 있는 VS Code, Docker Desktop, LLM 키가 필요합니다. 키가 없으면 「LLM 키 넣기」 단계에 적힌 대로 완성본에서 봅니다.'}
DONE = {'skill': ['`skills` 폴더에 경보 스킬과 점검 스킬이 하나씩 생깁니다', '경보 다섯 건의 원인과 추천 조치가 전과 같은 뜻으로 나옵니다', '1호기와 3호기의 남은 정비가 내가 정한 답안지와 같은 뜻으로 나옵니다', '정비팀 에이전트도 같은 점검 스킬을 읽습니다'],
        'mcp': ['내가 만든 점검 기록 서버에 내 에이전트와 정비팀 에이전트가 모두 연결됩니다', '정비 요청 서버에서는 읽는 도구만 쓰고, 등록하는 도구는 도구 목록에 없습니다', '설비 여섯 대의 남은 정비가 표 하나에 모입니다', '정비 회의 자료에 「같이 볼 일」이 묶여 나옵니다']}
GOAL = {'skill': '마지막 결과 화면 — 정비팀 에이전트가 점검 스킬을 읽고 낸 남은 정비 목록', 'mcp': '정비 회의 자료 화면 — 「끝났는지 모르는 일」과 「같이 볼 일」'}
EXTRA_DONE = {'skill': ['남은 정비마다 기한이 지났는지와 며칠 지났는지가 나옵니다', '그 값은 점검 스킬에 넣은 파이썬 코드가 계산합니다'],
              'mcp': ['지식 도구가 지식 그래프 서버에서 오고, 경보 결과는 전과 같습니다', '정비팀 에이전트가 그래프에서 부품과 설비를 찾아 답합니다']}
STEPS = {'skill': (skill_steps, skill_extra), 'mcp': (mcp_steps, mcp_extra)}


def windowed(steps):
    """할 일마다 창 이름이 있고 그 이름이 WINDOWS에 있는가 — 창 이름이 흔들리면 학생이 지금 어느 창인지 놓친다(「가이드」 「못 따라온 자리」)."""
    bad = [f'「{s["name"]}」: {s["do"] if isinstance(s["do"], str) else [x[0] for x in s["do"]]}' for s in steps if isinstance(s['do'], str) or not s['do'] or {x[0] for x in s['do']} - WINDOWS]
    if bad:
        raise ValueError('가이드의 할 일에 창 이름이 없거나 WINDOWS 밖의 이름:\n- ' + '\n- '.join(bad))
    return steps


def guide(key, folder):
    """랩 가이드 → (단계 목록, HTML). 가이드 이름은 영상 이름(NO · NAME)이다."""
    folder = Path(folder)
    steps = windowed(STEPS[key][0](folder, folder.name))
    return steps, L.page(NO[key], NAME[key], LEAD[key], READY[key], steps, done=DONE[key], goal=L.later(GOAL[key]))


def extra_guide(key, folder):
    """추가 단계 가이드(실전반에만 따로 낸다) → (단계 목록, 첫 단계 번호, HTML) — 실습 가이드의 마지막 단계 다음 번호부터 센다."""
    folder = Path(folder)
    start = len(STEPS[key][0](folder, folder.name)) + 1
    steps = windowed(STEPS[key][1](folder, folder.name))
    ready = f'{NO[key]} 실습(1~{start - 1}단계)을 마친 `{folder.name}` 폴더가 필요합니다.' + (
        f' 추가 단계의 자료는 그 폴더 맨 위 `{EXTRA_FOLDER}`에 처음부터 들어 있습니다.' if key == 'skill' else ' 따로 받을 자료는 없습니다.')
    return steps, start, L.page(NO[key], NAME[key] + ' — 추가 단계', EXTRA_LEAD[key], ready, steps, start=start, done=EXTRA_DONE[key])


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
