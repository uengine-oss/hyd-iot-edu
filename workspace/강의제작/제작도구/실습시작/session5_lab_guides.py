"""통합 · 실전 5회차 VS Code 랩 둘(5-3 원인을 좁히는 에이전트 cause-agent-lab · 5-6 할 일까지 추천하기 handover-agent-lab)과 그 추가 단계의 학생 가이드 —
학생 가이드 새 틀(lab_guide · 가이드틀, 사용자 확정 2026-12-14 · 3-5 견본 OK 2026-12-15)로 그린다. build_session5_projects의 make · write_extra_guide가 부른다.
두 반은 반마다 실습 ZIP을 받는다(사용자 「반으로 나누셈」, 2026-12-16). 추가 단계의 자료는 실전반 실습 ZIP 안 랩 맨 위 extra/에만 처음부터 들어 있고, page는 실전반 판
실습 가이드를 그린다 — 첫 단계의 폴더 표가 그 폴더를 「이 가이드에서는 쓰지 않습니다」로 짚는 줄(EXTRA_ROW)과 마지막 단계에서 추가 단계 가이드로 넘기는 줄(EXTRA_NEXT)은 실전반 몫이라, 통합반 판 가이드는 생성기가 그 줄들을 뺀 것이다
(build_session5_projects.share). 추가 단계 가이드는 실전반에만 따로 내고, 그 단계에서 탐색기로 extra를 처음 연다.

- 단계는 사용자가 OK한 실습 흐름(`구성/통합반/05회차/실습흐름.md`)의 VS Code 절 단계와 같은 차례다. 한 단계에 할 일과 사진이 많으면 가이드에서만 나누고(2026-12-24 — 사진이 할 일에서 멀어져
  어느 사진인지 알 수 없었다), 가이드 단계가 흐름의 몇째 단계(녹화 단계표의 「가이드」 칸)인지는 FLOW_NO 한 곳에 적는다. page가 흐름의 번호를 빠짐없이 덮는지 본다. 추가 단계는 실습 가이드의 마지막 단계 다음 번호부터 센다.
  흐름 10단계(어긋날 때만)도 둔다 — 학생의 결론이 답안지와 어긋나면 그 학생이 할 일이라서다.
- 「정답 보기」의 부탁 글은 그 흐름의 「> 「…」」 줄을 글자 그대로 읽는다(reference/session5_guide_requests_trial.asks_of — 시험 ③과 6회차 가이드가 같은 함수로 읽는다).
  부탁 글의 정본은 흐름 한 곳이고 대본의 「### 부탁 글」은 그와 같은 글이다. 강사가 결과를 보고 붙여 쓰는 부탁(「…」 · 「붙인다)」 — 10단계 · 5-3 추가 단계 둘째)은
  틀로 싣고 확인 글에 그렇다고 적는다.
- 할 일은 창마다 한 줄씩 적는다(아래 창 이름 — 2026-12-23 특강에서 학생이 지금 어느 창인지 몰라 따라오지 못했다, 「가이드」 「못 따라온 자리」). 오른쪽은 할 일과 같은 차례로 둔다.
- 사진: 어느 랩에서나 같은 화면은 lab_guide.screen, 이 랩의 화면은 본 촬영에서 뽑은 session5_guide_shots의 사진(photo)이다. 하나하나 할 일과 같은 차례로 둔다.
- 오른쪽 파일 칸은 지은 랩 폴더(추가 단계는 그 extra/)에서 그때 읽는다(손으로 옮기지 않는다 — 자료가 바뀌면 같이 바뀐다). 읽을 자리를 찾지 못하면 그 자리를 대며 멈춘다.
- 명령 창의 「나온 결과」(SHOWN)는 지금 판 배관으로 실제로 돌린 출력에서 LLM의 답과 상관없이 늘 같은 줄만 옮긴 것이고, 「…」는 줄인 자리다(LLM이 고른 도구 ·
  쿼리 · 결론과 랩 DB의 포트 번호). 강사 참조 시험(reference/session5_guide_trials.py)이 강사 판 기능과 가짜 중계로 같은 명령을 학생 조건으로 돌려 「…」 밖의 줄이
  그 차례로 있는지 본다. 경보 줄의 「LLM」은 키를 넣은 학생의 화면이다 — 완성본 폴더에서 키 없이 돌리면 「LLM의 답 기록」이다(확인 글에 적는다).
"""
from pathlib import Path
import sys

import data_session5_practical as DP
import lab_guide as L
from project_layout import EXTRA_FOLDER
from session5_guide_shots import photo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'reference'))
import session5_guide_requests_trial as T5      # noqa: E402 — 흐름 정본의 부탁 글 읽기(한 곳)

FLOW = HERE.parent / '구성/통합반/05회차/실습흐름.md'
SECTIONS = {'cause': '## 3. VS Code 1', 'handover': '## 5. VS Code 2', '5-2': '## 2. 포털 A', '5-5': '## 4. 포털 B'}      # 포털 두 절의 글은 질문하기에 보내는 질문이다
ADD = '실전반 덧붙임'          # 흐름에서 추가 단계 절의 머리 이름(학생 글에는 쓰지 않는다)
NAMES = {'cause': ('5-3', '원인을 좁히는 에이전트', 'cause-agent-lab'), 'handover': ('5-6', '할 일까지 추천하기', 'handover-agent-lab')}
# 12단계에서 그래프의 냉각 효율 기준을 바꾸는 쿼리 — 시험 도구(reference/session5_guide_requests_trial.LOWER)와 한 글
LOWER = T5.LOWER
CAUSES = 'MATCH (f:FailureMode)<-[a:CAUSES]-(c:Cause)-[b:EVIDENCED_BY]->(e:Evidence) RETURN f, a, c, b, e'
EVIDENCES = ("MATCH (c:Cause {name: '쿨러 핀 오염'})-[:EVIDENCED_BY]->(e:Evidence) "
             'RETURN e.name, e.rule, e.tag, e.windowSeconds, e.expect, e.threshold ORDER BY e.windowSeconds')      # 녹화(단계표 ag-03b)와 같은 두 쿼리
RUN, AT = 'python run.py', '2026-11-05T14:00:00+09:00'
VALUE_TOOL = 'compare_cause_evidence'      # 영상과 완성본의 값 도구 이름(강사 참조 판은 compare_evidence라 시험이 바꿔 친다) — 학생 도구 이름이 다르면 그 이름으로 친다
END = '결과 화면: output/result.html\n실행 기록: output/trace/'
AGAIN = '결과 화면: output/result.html — 열린 화면에서 F5로 새로 고침합니다.\n실행 기록: output/trace/'
LOADED = '랩 DB 준비 완료\nBrowser: http://127.0.0.1:…\n…\n그래프를 랩 DB에 올렸습니다 — data/model/graph.json의 노드 248개 · 관계 355개'


def head(alarm, tools, turns, label='경보'):
    return f'{label} {alarm} — LLM · 도구 {tools}개 · 걸음 한도 {turns}'


def alarms(ids, tools, turns, end):
    return '\n…\n'.join(head(i, tools, turns) for i in ids) + '\n…\n' + end


def tool_list(n):
    return f'LLM에게 보내는 도구 목록 그대로입니다(도구 {n}개).\n[\n…\n]\n같은 글: output/tools.json'


# 명령 창의 「나온 결과」 — (랩, 이름) → 글. 강사 참조 시험(reference/session5_guide_trials.py)이 같은 명령을 돌려 대조한다.
SHOWN = {
    ('cause', 'load'): LOADED,
    ('cause', 'tools'): tool_list(2),
    ('cause', 'all'): alarms((1, 2, 3), 2, 10, END),
    ('cause', 'without'): head(1, '1', 10).replace('도구 1개', f'도구 1개(뺀 도구 {VALUE_TOOL})') + '\n…\n' + AGAIN,
    ('cause', 'three'): head(1, 2, 3) + '\n…\n' + AGAIN,
    ('cause', 'one'): head(1, 2, 10) + '\n…\n' + AGAIN,
    ('cause', 'asset'): head(f'HYD-01@{AT}', 2, 10, '직접 고른 설비 · 시각') + '\n…\n' + AGAIN,
    ('cause', 'add-unit'): ('새 설비 자료를 더했습니다 — 경보 1줄(data/alarms.csv) · 계측값 기록 363줄(data/timeseries/values.csv) · 그래프 노드 56개 · 관계 84개(data/model/graph.json)\n'
                            '랩 DB 준비 완료\n…\n그래프를 랩 DB에 올렸습니다 — data/model/graph.json의 노드 304개 · 관계 439개'),
    ('cause', 'alarm6'): head(6, 2, 10) + '\n…\n' + AGAIN,
    ('cause', 'all+6'): alarms((1, 2, 3, 6), 2, 10, AGAIN),
    ('handover', 'load'): LOADED,
    ('handover', 'tools'): tool_list(4),
    ('handover', 'first'): alarms((4, 5), 2, 10, END),
    ('handover', 'all'): alarms((1, 2, 3, 4, 5), 4, 15, AGAIN),
    ('handover', 'again'): alarms((1, 2, 3, 4, 5), 4, 15, AGAIN),
}
COMMANDS = {('cause', 'load'): f'{RUN} load', ('cause', 'tools'): f'{RUN} tools', ('cause', 'all'): f'{RUN} agent all',
            ('cause', 'without'): f'{RUN} agent 1 --without {VALUE_TOOL}', ('cause', 'asset'): f'{RUN} agent --asset HYD-01 --at {AT}',
            ('cause', 'three'): f'{RUN} agent 1', ('cause', 'one'): f'{RUN} agent 1',
            ('cause', 'add-unit'): f'{RUN} add-unit', ('cause', 'alarm6'): f'{RUN} agent 6', ('cause', 'all+6'): f'{RUN} agent all',
            ('handover', 'load'): f'{RUN} load', ('handover', 'tools'): f'{RUN} tools', ('handover', 'all'): f'{RUN} agent all',
            ('handover', 'again'): f'{RUN} agent all', ('handover', 'first'): f'{RUN} agent 4 5'}


def shown(key, name):
    return COMMANDS[key, name], SHOWN[key, name]


def flow_asks(key):
    """흐름 정본의 그 실습 절 부탁 글 → {단계: [글, …]}(단계는 두 자리 번호 또는 「실전반 덧붙임」)."""
    before, T5.FLOW = T5.FLOW, FLOW      # 6회차 가이드가 같은 모듈의 FLOW를 바꿔 쓰므로 읽을 때마다 5회차 흐름으로 두고 되돌린다
    try:
        return T5.asks_of(SECTIONS[key])
    finally:
        T5.FLOW = before


def asks(key, step, *nos):
    """정답 보기에 실을 부탁(lab_guide.step의 asks 꼴) — 흐름의 그 단계 n째 글. 없으면 그 자리를 대며 멈춘다."""
    got = flow_asks(key).get(step, [])
    out = []
    for n in nos:
        if n > len(got):
            raise ValueError(f'{FLOW.name}: {SECTIONS[key]}의 {step} 단계에 {n}째 부탁 글이 없습니다(있는 수 {len(got)}) — 가이드의 부탁 자리를 흐름에 맞춥니다.')
        out.append({'text': got[n - 1]})
    return tuple(out)


# ───────────── 오른쪽 칸에 실을 파일 몇 줄 — 지은 랩 폴더에서 읽는다 ─────────────
def read(folder, rel):
    p = Path(folder) / rel
    if not p.is_file():
        raise ValueError(f'{p}: 가이드에 실을 파일이 없습니다.')
    return p.read_text(encoding='utf-8')


def lines_with(text, needles, where, head=False):
    """needles가 든 줄을 차례로(첫 줄을 머리로 둘 수 있다), 이어지지 않는 자리는 「…」로. 찾지 못한 글이 있으면 멈춘다."""
    rows = text.splitlines()
    picked = [0] if head else []
    for needle in needles:
        hits = [i for i, row in enumerate(rows) if needle in row]
        if len(hits) != 1:
            raise ValueError(f'{where}: 「{needle}」가 든 줄이 {len(hits)}개입니다(하나여야 한다).')
        picked.append(hits[0])
    out = []
    for i, n in enumerate(picked):
        if i and n != picked[i - 1] + 1:
            out.append('…')
        out.append(rows[n].rstrip())
    return '\n'.join(out)


def block(text, start, stop, where):
    """start가 든 줄부터 stop이 든 줄 앞까지(앞뒤 빈 줄은 뺀다)."""
    rows = text.splitlines()
    a = next((i for i, row in enumerate(rows) if start in row), None)
    b = next((i for i, row in enumerate(rows) if a is not None and i > a and stop in row), None)
    if a is None or b is None:
        raise ValueError(f'{where}: 「{start}」부터 「{stop}」 앞까지를 찾지 못했습니다.')
    return '\n'.join(rows[a:b]).strip('\n')


def memo_heads(folder):
    """운전팀 메모 — 경보마다 머리 줄과 첫 줄(메모를 열면 보이는 세 밤)."""
    text = read(folder, 'data/notes/operations_memo.md')
    rows = text.splitlines()
    heads = [i for i, row in enumerate(rows) if row.startswith('## ')]
    if len(heads) != 3:
        raise ValueError(f'data/notes/operations_memo.md: 경보 머리(## …)가 {len(heads)}개입니다(세 개여야 한다).')
    return '\n…\n'.join(rows[i] + '\n' + rows[i + 1] for i in heads) + '\n…'


def evidence(folder, eid='evd:cooler-fouling-ce-low'):
    """그래프 파일에서 증거 노드 하나의 속성 줄(편집기에서 그 id를 찾으면 보이는 자리)."""
    text = read(folder, 'data/model/graph.json')
    rows = text.splitlines()
    hit = [i for i, row in enumerate(rows) if f'"id": "{eid}"' in row]
    if len(hit) != 1:
        raise ValueError(f'data/model/graph.json: 증거 {eid}의 id 줄이 {len(hit)}개입니다.')
    a = next(i for i in range(hit[0], -1, -1) if '"props": {' in rows[i])
    b = next(i for i in range(hit[0], len(rows)) if rows[i].strip() in ('}', '},'))
    pad = min(len(r) - len(r.lstrip()) for r in rows[a:b + 1])
    return '…\n' + '\n'.join(r[pad:] for r in rows[a:b + 1]) + '\n…'


def loop(folder):
    """미리 만들어 둔 코드에서 LLM이 요청한 도구를 실제로 돌리는 줄(14단계 — 링크를 누르면 가는 자리) → (줄 번호, 글)."""
    text = read(folder, 'app/utils/lab_agent.py')
    hits = [(i + 1, row.strip()) for i, row in enumerate(text.splitlines()) if 'record, content = run_tool(call' in row]
    if len(hits) != 1:
        raise ValueError(f'app/utils/lab_agent.py: 도구를 돌리는 줄(run_tool)이 {len(hits)}개입니다(하나여야 한다).')
    return hits[0]


def loop_no(folder):
    return loop(folder)[0]


def loop_line(folder):
    no, row = loop(folder)
    return f'…\n{no}줄  {row}\n…'


MOVE = {'cause': 13, 'handover': 15}      # 키 없는 학생이 완성본으로 옮기는 단계(에이전트를 처음 돌리는 단계 — 5-6의 6단계는 고치기 전 판이라 사진으로 본다)


def move(key):
    """키 없는 학생이 완성본으로 옮기는 단계의 첫머리."""
    no, _, name = NAMES[key]
    return (f'**키가 없으면** 여기서부터 완성본에서 합니다. {no} 완성본의 압축을 실습 폴더와 다른 자리에 풀어 그 안의 `{name}` 폴더를 VS Code로 열고, 새 터미널에서 `python run.py load`를 먼저 실행합니다. '
            '폴더 이름이 같아 헷갈리기 쉬우니, 쓰던 VS Code 창은 닫아 둡니다. '
            '실행하다가 「답 기록(…)에 없어 멈춥니다」가 나오면, 압축을 새 폴더에 다시 풀고 `python run.py load`부터 합니다.')


def key_table(key):
    first = '6단계는 사진으로 보고, ' if key == 'handover' else ''
    return L.table(('오프라인 수업', '강의에서 받은 키를 `LLM_API_KEY=` 뒤에 넣습니다. 접속 주소와 모델 이름은 그대로 둡니다'),
                   ('온라인 수업 · 개인 키', '그 키를 넣고 `OPENAI_BASE_URL=` · `LLM_MODEL=`도 그 키를 내준 서비스의 것으로 바꿉니다. 적힌 주소와 이름은 수업용이라 다른 키로는 닿지 않습니다'),
                   ('온라인 수업 · 키 없음', f'키를 넣지 않습니다. {first}에이전트를 돌리는 {MOVE[key]}단계부터는 따로 받은 완성본에서 합니다. 나머지 단계는 이 폴더에서 그대로 합니다'))


# 할 일에 적는 창 이름 — 단계 맨 앞과 창이 바뀌는 줄에 보인다
WINDOWS, VSCODE, LEFT = 'Windows 파일 탐색기', 'VS Code', 'VS Code · 왼쪽 탐색기'
CODEX, TERM, DOCKER = 'VS Code · 오른쪽 Codex 채팅', 'VS Code · 아래쪽 터미널', 'Docker Desktop'
NEO4J, RESULT = '브라우저 · Neo4j Browser', '브라우저 · 결과 화면'

SHOT = {'cause': '원인', 'handover': '추천'}      # 사진 이름의 앞글자(session5_guide_shots)


def opening(key, folder, what, table):
    """첫 세 단계(흐름 01). ZIP을 풀면 같은 이름 폴더가 두 겹이다 — 바깥 폴더를 열면 명령이 모두 실패하고, 학생의 AI가 가이드의 정답 보기까지 읽는다."""
    return [
        L.step('폴더 열기', ['받은 실습 파일의 압축을 풀고, 그 안의 폴더를 VS Code로 엽니다.'],
               [(WINDOWS, f'클래스룸에서 받은 {NAMES[key][0]} 실습 ZIP을 오른쪽 클릭해 [압축 풀기]를 누르세요. 풀린 폴더 안에 `{folder}` 폴더와 이 가이드가 나란히 있습니다.'),
                (VSCODE, f'[파일(File)] → [폴더 열기(Open Folder)]에서 가이드 옆의 **안쪽** `{folder}` 폴더를 고르세요. 왼쪽에 `app` · `data` · `run.py`가 바로 보이면 맞는 폴더입니다.')],
               side=[photo(f'{SHOT[key]}_압축푼폴더'), L.screen('폴더 열기'), photo(f'{SHOT[key]}_폴더')], group='준비'),
        L.step('폴더 신뢰하고 Codex 열기', ['처음 여는 폴더는 VS Code가 제한 모드로 엽니다. 신뢰해야 Codex를 쓸 수 있습니다. 이미 신뢰한 폴더면 제한 모드 줄이 나오지 않습니다.'],
               [(VSCODE, '맨 위에 「제한 모드(Restricted Mode)」 줄이 나오면 [관리(Manage)]를 누르고, 이어서 나온 화면에서 [신뢰(Trust)]를 누르세요.'),
                (CODEX, '[Codex] 탭을 누르고, 오른쪽 위 맨 끝의 연필 모양 단추를 눌러 새 대화를 여세요.')],
               side=[L.screen('제한 모드'), L.screen('신뢰'), L.screen('새 대화')]),
        L.step('받은 폴더 둘러보기', what, [(LEFT, '`data`와 `app`을 펼쳐, 표에 적힌 폴더와 파일이 어디 있는지 찾아보세요. 아직 고칠 것은 없습니다.')], side=[table],
               tip='`AGENTS.md`에는 「다 해 줘」처럼 정할 것을 통째로 넘기면 결과 대신 되묻게 하는 줄이 있습니다. 단계마다 내가 정하며 연습하라고 둔 장치라, 내 프로젝트에는 없어도 됩니다.'),
    ]


def key_and_load(key, load, why):
    """키를 넣는 단계와 Docker를 켜고 그래프를 올리는 단계(흐름 02)."""
    return [
        L.step('키 넣기', why,
               [(LEFT, '`.env.example`을 누르고 **Ctrl+C**, **Ctrl+V**를 눌러 복사본을 만드세요.'),
                (LEFT, '복사본을 오른쪽 클릭해 [이름 바꾸기(Rename)]를 누르고, 이름을 `.env`로 바꾸세요.'),
                (LEFT, '`.env`를 열어 표에서 내 경우에 맞는 줄대로 키를 넣고 **Ctrl+S**로 저장하세요.')],
               side=[photo(f'{SHOT[key]}_이름바꾸기'), photo(f'{SHOT[key]}_env'), photo(f'{SHOT[key]}_키칸'), key_table(key)], care=KEY_CARE),
        L.step('Docker 켜고 지식 그래프 올리기', ['에이전트가 읽을 지식 그래프는 이 폴더에서만 쓰는 그래프 DB를 새로 띄워 올립니다. 그래서 처음 한 번은 시간이 좀 걸립니다. 터미널에는 그래프 DB가 「랩 DB」라고 나옵니다.'],
               [(DOCKER, '바탕 화면에서 [Docker Desktop]을 열고, 왼쪽 아래가 **Engine running**이 될 때까지 기다리세요.'),
                (TERM, '위쪽 메뉴의 [터미널(Terminal)] → [새 터미널(New Terminal)]을 누르세요. 메뉴에 터미널이 안 보이면 **…** 안에 있습니다.'),
                (TERM, '`python run.py load`를 실행하고, 「그래프를 랩 DB에 올렸습니다」가 나올 때까지 기다리세요.')],
               side=[L.screen('도커'), L.screen('새 터미널'), L.term(*load)], tip=LOADED_TIP),
    ]


F5 = '열어 둔 결과 화면을 **F5**로 새로 고치고'
REOPEN = '결과 화면을 닫았으면 Windows 파일 탐색기에서 이 폴더의 `output/result.html`을 두 번 눌러 다시 엽니다.'
def allow(more=''):
    """승인 창에서 무엇을 누를지 — 파일을 고칠 때만 허용한다고 적으면 자료를 세거나 판단 기능을 돌리는 부탁이 그 자리에서 막힌다."""
    return (f'승인 창이 뜨면 자료를 읽고 세는 명령{more}이나 `app/features` 안의 파일을 고치는 일일 때 **Allow once**를 누르세요. '
            'Codex가 `python run.py`를 대신 실행하려 하면 **Deny**를 누르고 내 터미널에서 실행합니다.')


WRAP = '줄이 길어 끝이 안 보이면 **Alt+Z**를 누릅니다. 긴 줄이 화면 폭에 맞춰 접힙니다.'
FAILED = ['Codex가 도구를 실행해 보지 않았다고 답해도 괜찮습니다. 실행은 내 터미널에서 합니다.',
          '이 뒤로 터미널이나 결과 화면에 오류가 나오면, 그 글을 그대로 복사해 Codex에게 보내고 고쳐 달라고 합니다.']
KEY_CARE = '`.env`는 GitHub나 채팅에 올리지 않습니다. 넣은 키가 글자 그대로 들어 있습니다.'
LOADED_TIP = ['「Docker Desktop이 켜져 있지 않습니다」가 나오면 Docker Desktop을 켜고 다 뜰 때까지 기다린 뒤 같은 명령을 다시 실행합니다.']
KEYLESS = '완성본 폴더에서 키 없이 돌리면 경보 줄에 「LLM」 대신 「LLM의 답 기록」이 나옵니다. 강사가 받아 둔 LLM의 답으로 같은 결과를 다시 보이는 것입니다.'
TEMPLATE = ('정답 보기의 글은 틀입니다. 맨 앞의 어느 경보인지와 「…」 자리를 내가 본 것으로 바꾸고, 괄호 안의 글은 지웁니다. '
            '추천을 읽은 뒤에는 「추천한 대로 고쳐 줘」라고 보냅니다.')
ASK_FIRST = '막히면 **정답 보기**를 펼쳐 글을 위에서부터 하나씩 복사해 보냅니다. 앞의 답이 다 나온 뒤에 다음 글을 보냅니다.'
EXTRA_NEXT = '이어서 추가 단계 가이드를 엽니다. 이 폴더와 VS Code는 그대로 둡니다.'      # 실습 가이드 마지막 단계의 실전반 줄 — 통합반 판에서는 뺀다(build_session5_projects.share가 이 글의 줄을 조각으로 댄다)
EXTRA_ROW = (f'`{EXTRA_FOLDER}`', '실습을 마친 뒤 하는 추가 단계의 자료. 이 가이드에서는 쓰지 않습니다')      # 실습 가이드 첫 단계 폴더 표의 extra 줄(3회차와 같은 말 — 실전반 몫)


# ───────────── 5-3 원인을 좁히는 에이전트(cause-agent-lab) ─────────────
def cause_steps(folder):
    S, name = L.step, NAMES['cause'][2]
    return [
        *opening('cause', name, ['내가 채울 곳은 `app/features`의 파일 네 개입니다. LLM을 부르고, LLM이 고른 도구를 돌리고, 실행 기록을 남기는 코드는 `app/utils`에 미리 들어 있습니다.'],
                 L.table(('`data`', '받은 자료 — 경보, 운전팀 메모, 지식 그래프(`model/graph.json`), 계측값 기록(`timeseries/values.csv`), 쿨러 매뉴얼. 읽기만 합니다'),
                         ('`app/features`', '내가 채울 파일 네 개 — 답안지 `expected.csv` · 도구 `tools.py` · 지시 `instructions.md` · 설정 `agent.json`'),
                         ('`app/utils` · `app/ui`', '미리 만들어 둔 코드 — LLM 부르기 · 도구 돌리기 · 실행 기록 · 결과 화면 · 그래프 DB 연결'),
                         ('`AGENTS.md`', 'AI가 지킬 공통 규칙'), ('`run.py`', '실행 파일'),
                         ('`.env.example`', 'LLM의 접속 주소 · 모델 이름이 적힌 틀. 키 자리만 비어 있습니다'),
                         ('`output`', '실행하면 생기는 결과 화면과 실행 기록'), EXTRA_ROW)),
        *key_and_load('cause', shown('cause', 'load'), ['에이전트의 머리인 LLM을 부르려면 키가 있어야 합니다. 키는 `.env`라는 파일에 넣습니다.']),
        S('그래프에서 원인과 기준 보기', ['1호기 쿨러 경보 세 건은 경보 글이 똑같습니다. 원인을 가르는 증거와 기준은 지식 그래프에 있으니, 그래프 DB를 브라우저로 열어 눈으로 봅니다.'],
          [(TERM, '**Ctrl**을 누른 채 `Browser:` 줄의 주소를 누르세요. 브라우저에 연결 창이 열립니다.'),
           (NEO4J, 'Password는 비워 둔 채 [Connect]를 누르세요. 안내 말풍선이 뜨면 [Dismiss]로 닫습니다.'),
           (NEO4J, '첫 번째 쿼리를 맨 위 입력창에 붙여 넣고 오른쪽 끝의 [Run]을 누르세요. 원인 세 가지와 증거가 그림으로 나옵니다.'),
           (NEO4J, '두 번째 쿼리도 붙여 넣고 [Run]을 누르세요. 쿨러 핀 오염의 증거마다 기준이 표로 나옵니다.')],
          side=[photo('원인_주소'), photo('원인_연결'), photo('원인_쿼리칸'), L.term(CAUSES, '', 'Browser'), photo('원인_그림'), L.term(EVIDENCES, '', 'Browser'), photo('원인_기준표')],
          tip='표에서 냉각 효율(CE)의 기준이 70 % 미만이면 됩니다.'),
        S('받은 자료에 무엇이 있는지 묻기', [
            '무엇을 만들려는지와 자료를 아직 잘 모른다는 것을 먼저 적습니다. 안쪽 폴더까지 열어 파일마다 무엇이 들었는지 예를 붙여 알려 달라고 하고, 몇 줄인지는 파이썬으로 세어 달라고 합니다.'],
          [(CODEX, '받은 자료에 무엇이 들었는지 물으세요.')], side=[photo('원인_자료답')], asks=asks('cause', '03', 1), ai=1, group='만들기 전에', care=allow(),
          tip=[ASK_FIRST, '파일마다 줄 수와 예가 오면 됩니다. 이 단계에서는 파일이 바뀌지 않습니다.']),
        S('코드가 할 일과 에이전트가 판단할 일 나누기', [
            '같은 값이면 늘 같은 답이 나와야 하는 결정론적인 일(냉각 효율 평균이 70 %보다 낮은가)은 코드로, 앞 결과를 보고 다음에 읽을 것을 정하는 일은 에이전트에게 맡깁니다.',
            '추천은 참고만 하고 표처럼 나눕니다. 다음 날 아침 메모와 맞춰 보라는 추천은 밤의 에이전트가 할 수 없는 일이라 빼고, 쿼리는 에이전트가 적게 합니다.'],
          [(CODEX, '코드가 할 일과 에이전트가 할 일을 나눠 추천해 달라고 이어서 부탁하세요.')],
          side=[photo('원인_나눈답'),
                L.table(('지식 도구 — 코드', '에이전트가 적은 쿼리를 그래프 DB에 보내고 결과를 돌려준다(읽기만)'),
                        ('값 도구 — 코드', '원인 후보마다 증거의 값을 모아 기준과 비교하고 결과 하나로 합친다'),
                        ('지시 — 에이전트에게', '무엇부터 읽고 결과에 따라 무엇을 더 읽을지, 아침 담당에게 넘길 글'))],
          asks=asks('cause', '03', 2), ai=1, tip='코드 쪽과 에이전트 쪽으로 나눈 추천과 까닭이 오면 됩니다. 표와 달라도 따로 고쳐 달라고 하지 않습니다. 이 단계에서도 파일은 바뀌지 않습니다.'),
        S('답안지부터 적기', [
            '에이전트를 돌리기 전에 답안지부터 적어야 결론을 채점할 수 있습니다. 경보 글은 같았는데 세 밤이 저마다 달랐습니다. '
            '앞으로 냉각 효율만 낮았던 밤(경보 1), 팬 진동도 높았던 밤(경보 2), 팬 진동 값이 없던 밤(경보 3)이라고 부릅니다.',
            '경보마다 원인과 아침 담당이 무엇부터 하면 되는지를 메모의 줄 번호와 함께 적게 합니다. 팬 진동 값이 없던 밤은 센서 선이 빠진 것을 다음 날에야 알았으니, '
            '원인 대신 무엇을 확인하지 못했고 무엇부터 확인하면 되는지를 적게 합니다. 에이전트는 그날 밤 값만 볼 수 있기 때문입니다.'],
          [(LEFT, '`data/notes/operations_memo.md`를 열어 세 밤이 어떻게 달랐는지 읽으세요.'),
           (CODEX, '이 메모를 보고 답안지를 채워 달라고 부탁하세요.', True),
           (LEFT, '`app/features/expected.csv`를 열어 경보마다 한 줄씩, 세 줄이 생겼는지 보세요.')],
          side=[L.file('data/notes/operations_memo.md', memo_heads(folder)), photo('원인_답안지')],
          asks=asks('cause', '04', 1), ai=1,
          tip=['원인이 경보 1은 쿨러 핀 오염, 경보 2는 팬 구동 불량이고 줄마다 메모의 줄 번호가 붙어 있으면 됩니다. 경보 3은 팬 진동 값이 없어 원인을 정할 수 없다는 말과, 센서 선부터 확인하라는 말이 있어야 합니다.', WRAP]),
        S('지식 도구 만들기', [
            '첫 번째 도구는 그래프를 읽는 지식 도구입니다. 에이전트가 쿼리를 적어 넘기면 그래프 DB에 보내고 결과를 돌려주기만 합니다.',
            '그래프를 바꾸는 쿼리는 돌리지 않고 읽기만 하게, 결과가 비었거나 쿼리가 틀렸으면 스키마를 같이 돌려주게, 너무 길면 앞 몇 줄만 주고 잘랐다고 알리게 합니다. '
            'LLM은 도구 이름과 설명만 보고 고르니, 설명은 처음 보는 사람도 알게 써 달라고 합니다.'],
          [(CODEX, '지식 도구를 만들어 달라고 부탁하세요.'),
           (LEFT, '`app/features/tools.py`를 열어 새로 생긴 함수와 그 아래 설명 글을 읽으세요.')],
          side=[photo('원인_지식도구')],
          asks=asks('cause', '05', 1), ai=1, group='도구와 지시',
          tip=['`tools.py`에 함수 하나가 생기고, 그 아래 설명 글에 언제 쓰는 도구인지와 넣을 값(`Args:`)이 적히면 됩니다. 몇 줄에서 자를지 같은 값은 사람마다 달라도 됩니다.', *FAILED]),
        S('값 도구 만들기', [
            '두 번째는 값 도구입니다. 6단계에서 본 그래프의 증거에는 무엇을 얼마 동안 모아 어떤 기준과 비교할지가 적혀 있습니다(`graph.json`에서 옮겨 둔 것이 그 가운데 하나입니다).',
            '설비 코드 · 경보 시각 · 원인 후보를 넣으면, 그 원인의 증거를 그래프에서 다 찾아 증거마다 값을 모아 평균을 내고 기준과 비교합니다. 다 맞으면 「흔적이 있다」, 하나라도 어긋나면 「흔적이 없다」, '
            '어긋난 것은 없는데 잰 값이 없어 비교하지 못한 증거가 있으면 「확인하지 못했다」입니다. 증거마다 기준 · 평균 · 개수 · 마지막으로 잰 시각도 따로 받고, 기준 숫자는 코드에 적지 않고 그래프에서 읽게 합니다.'],
          [(CODEX, '값 도구를 만들어 달라고 부탁하세요.'),
           (TERM, '답이 다 나오면 `python run.py tools`를 실행해 도구 목록을 띄우세요.')],
          side=[L.file('data/model/graph.json', evidence(folder))], run=[shown('cause', 'tools')],
          asks=asks('cause', '06', 1), ai=1,
          tip='도구 목록 맨 위에 「도구 2개」가 나오고 도구마다 이름 · 설명 · 넣을 값이 보이면 됩니다. LLM은 이 글만 보고 도구를 고릅니다.'),
        S('지시 쓰기', [
            '지시에는 세 가지를 담습니다 — 무엇을 하려는지, 어떻게 할지, 무엇을 내면 끝인지(표). 한 가지씩 나눠 부탁합니다.',
            '쿼리는 에이전트가 그때그때 적으니 지시에 쓰지 않고, 그 대신 그래프에 있는 이름과 관계의 방향을 알도록 스키마를 짧게 넣게 합니다. '
            '원인 후보의 이름도 적지 않습니다. 이름을 적어 두면 매뉴얼이 바뀌거나 다른 설비에 쓸 때 지시가 틀리게 되니, 경보가 난 설비에서 그래프를 따라가 찾게 합니다. '
            '맴돌 때를 대비해 걸음 한도도 정합니다 — 한 걸음은 LLM을 한 번 부르고 LLM이 요청한 도구를 돌리는 데까지입니다.'],
          [(CODEX, '지시를 세 번에 나눠 부탁하세요 — 무엇을 하려는지, 어떻게 할지, 무엇을 내면 끝인지.'),
           (LEFT, '`app/features`의 `instructions.md`와 `agent.json`을 열어 부탁한 것이 들어갔는지 보세요.')],
          side=[L.table(('무엇을 하려는지', '쿨러 경보 한 건을 받아 원인 후보를 좁혀 아침 담당에게 넘긴다 · 그래프의 스키마'),
                        ('어떻게 할지', '경보가 난 설비에서 원인 후보를 찾아 하나도 빼지 않고 값 도구로 비교한다 · 숫자는 도구가 준 그대로 · 결과를 보고 아침 담당에게 더 필요한 것을 골라 찾아 넘긴다 · '
                         '흔적이 없는 원인의 절차는 넘기지 않는다'),
                        ('무엇을 내면 끝인지', '후보를 다 비교하고 넘길 것까지 찾으면 멈춘다 · 맨 먼저 할 일은 현장에서 확인할 것, 세척 · 교체는 확인한 다음 · 걸음 한도 열 걸음(`agent.json`)')),
                photo('원인_종료조건'), photo('원인_걸음한도')],
          asks=asks('cause', '07', 1, 2, 3), ai=3,
          tip=['`instructions.md`에 할 일 · 확인하는 차례 · 종료 조건 · 스키마가 있고 쿼리와 기준 숫자는 없으며, `agent.json`의 `max_turns`가 10이면 됩니다.',
               '`instructions.md`에서 **Ctrl+F**로 「쿨러 핀 오염」을 찾아봅니다. 원인 이름이 들어 있으면 빼 달라고 합니다.']),
        S('지난 경보 세 건 돌리고 걸음 나란히 보기', [
            '경보 세 건을 하나씩 에이전트에게 맡깁니다. LLM과 그래프 DB를 쓰는 명령이라 Codex에게 시키지 않고 내 터미널에서 실행합니다.',
            '지시와 도구가 같아도, 비교한 결과를 본 LLM이 다음에 읽을 것을 그때그때 정해 걸음이 갈립니다 — 에이전트 루프입니다.', move('cause')],
          [(TERM, '`python run.py agent all`을 실행하세요. 다 끝나면 브라우저에 결과 화면이 저절로 열립니다.'),
           (RESULT, '「결론과 답안지」에서 경보마다 왼쪽 결론의 원인과 먼저 할 일이 오른쪽 답안지와 같은지 보세요.'),
           (RESULT, '그 아래 「걸음 줄」에서 세 경보의 걸음을 나란히 보세요. 결론의 숫자 하나를 골라 「실행 기록」의 어느 걸음에서 왔는지도 찾습니다.')],
          side=[L.term(*shown('cause', 'all')), photo('원인_결론'), photo('원인_걸음줄')], group='돌려 보기',
          tip=['경보 1은 쿨러 핀 오염, 경보 2는 팬 구동 불량의 흔적이 있다고 하고, 경보 3은 팬 진동 값이 없어 확인하지 못했다고 하면 됩니다. 쓴 말은 달라도 됩니다.',
               'LLM은 같은 입력에도 다르게 답할 수 있습니다. 답안지와 다르면 한 번 더 돌려 보고, 그래도 다르면 15단계에서 고칩니다.', REOPEN, KEYLESS]),
        S('코드에서 한 자리만 찾아가기', [
            '걸음이 갈린 그 되풀이가 코드의 어디에서 도는지 한 자리만 찾아갑니다. 코드를 다 읽지 않고, 파일과 줄만 알려 달라고 합니다.'],
          [(CODEX, '그 부분이 어느 파일 몇 번째 줄인지 물어보세요. 답의 파일 이름이 파란 링크면 누르세요. 가운데 편집기에 그 줄이 열립니다.'),
           (LEFT, f'링크가 없으면 `app/utils/lab_agent.py`를 열고 **Ctrl+G**를 누른 뒤, 답에 나온 줄 번호를 넣고 **Enter**를 누르세요. 줄 번호가 여럿이면 {loop_no(folder)}을 넣습니다.')],
          side=[photo('원인_줄답'), photo('원인_도구줄'), L.file('app/utils/lab_agent.py', loop_line(folder))], asks=asks('cause', '09', 1), ai=1,
          tip='LLM이 요청한 도구를 실제로 돌리는 줄로 가면 됩니다. 이 코드는 어떤 도구를 언제 부를지 정하지 않습니다 — 그것은 LLM이 정합니다. 나머지 코드는 읽지 않아도 됩니다.'),
        S('어긋나면 원인부터 묻고 고치기', [
            '세 경보의 결론이 모두 답안지와 같은 뜻이면 이 단계는 건너뛰고 16단계로 갑니다. 다르면 여기서 고칩니다. 결론을 손으로 고치면 다음 경보에서 같은 실수가 또 나오니, 원인부터 묻습니다.',
            '고칠 곳이 도구 설명인지, 도구가 돌려주는 말인지, 지시인지 추천만 받고 아직 고치지 말라고 합니다.'],
          [(RESULT, '「실행 기록」에서 그 경보를 펼쳐, 답이 달라지기 시작한 걸음을 찾으세요.'),
           (CODEX, '본 것을 붙여 원인부터 물으세요. 추천을 읽은 뒤 고쳐 달라고 하세요.', True),
           (TERM, '`python run.py agent all`로 세 경보를 다시 돌리세요.'),
           (RESULT, F5 + ' 결론을 다시 채점하세요.')],
          run=[(COMMANDS['cause', 'all'], '')], asks=asks('cause', '10', 1), ai=2,
          tip=[TEMPLATE, '어긋났던 경보가 답안지와 같은 뜻이 되고 맞던 경보도 그대로이면 됩니다.']),
        S('걸음 한도를 줄여 멈추는 것 보기', [
            '에이전트가 언제 멈출지는 LLM에게 부탁하는 지시가 아니라, 실행하는 코드가 지키는 설정(`agent.json`)입니다. 한도를 10에서 3으로 줄여 경보 1을 다시 맡겨 봅니다.',
            '한도가 너무 작으면 결론도 못 내고 끝나니, 평소에 몇 걸음이면 끝나는지 보고 넉넉하게 잡습니다.'],
          [(LEFT, '`app/features/agent.json`을 열어 `max_turns`를 3으로 바꾸고 **Ctrl+S**로 저장하세요.'),
           (TERM, '`python run.py agent 1`을 실행하세요.'),
           (RESULT, F5 + ' 결론 자리를 보세요.'),
           (LEFT, '다 보았으면 `max_turns`를 다시 10으로 바꾸고 **Ctrl+S**로 저장하세요.')],
          side=[photo('원인_셋으로'), L.term(*shown('cause', 'three')), photo('원인_답없음')],
          tip=['결론 자리에 「마지막 답 없음」이 나오고, 걸음 한도에 닿아 멈췄다고 적혀 있으면 됩니다. 세 걸음 안에 끝났으면 한도를 2로 줄여 봅니다.']),
        S('그래프의 기준을 바꿔 값 도구가 따라오는지 보기', [
            '기준 숫자를 코드가 아니라 지식 그래프에 둔 까닭을 확인합니다. 매뉴얼의 냉각 효율 기준이 70 %에서 60 %로 바뀌었다고 치고, 코드는 그대로 둔 채 그래프의 기준만 고쳐 경보 1을 다시 맡깁니다.'],
          [(NEO4J, '6단계에서 열어 둔 화면에 쿼리를 붙여 넣고 [Run]을 누르세요. 기준이 60으로 바뀝니다. 화면을 닫았으면 터미널의 `Browser:` 주소를 다시 엽니다.'),
           (TERM, '`python run.py agent 1`을 실행하세요.'),
           (RESULT, F5 + ' 쿨러 핀 오염 줄이 어떻게 바뀌었는지 보세요. 「실행 기록」에서 값 도구가 돌려준 기준도 봅니다.')],
          side=[L.term(LOWER, '', 'Browser'), photo('원인_기준60'), L.term(*shown('cause', 'one')), photo('원인_바뀐결론')],
          tip=['평균은 그대로인데 이번에는 쿨러 핀 오염의 흔적이 없다고 나오고, 값 도구가 돌려준 기준이 60이면 됩니다.',
               '완성본 폴더에서 돌리고 있으면, 그 폴더의 터미널에 나온 Neo4j Browser 주소에서 기준을 바꿉니다. 폴더마다 그래프 DB가 따로 있기 때문입니다.',
               '기준을 바꿨는데 결론이 그대로면, 값 도구가 기준을 그래프 DB가 아닌 다른 곳에서 읽는 것입니다. Codex에게 비교할 때마다 그래프 DB에 올려 둔 증거에서 기준을 읽게 고쳐 달라고 합니다.']),
        S('기준을 70으로 되돌리기', ['그래프를 처음 자료로 다시 올리면 기준이 70으로 돌아옵니다. 되돌린 뒤 경보 1을 한 번 더 맡겨, 결론도 돌아왔는지 봅니다.'],
          [(TERM, '`python run.py load`로 그래프를 다시 올리세요.'), (TERM, '`python run.py agent 1`을 한 번 더 실행하세요.'), (RESULT, F5 + ' 결론이 돌아왔는지 보세요.')],
          side=[L.term(*shown('cause', 'load')), L.term(*shown('cause', 'one')), photo('원인_돌아온결론')], tip='쿨러 핀 오염의 흔적이 있다고 다시 나오면 됩니다.'),
        S('도구 하나를 빼고 다시 돌리기', [
            '붙인 도구가 곧 에이전트가 해낼 수 있는 일의 범위인지 봅니다. 도구 파일은 그대로 두고, 실행할 때만 `--without` 뒤에 값 도구 이름을 붙여 뺀 채 경보 1을 다시 맡깁니다.'],
          [(TERM, f'`python run.py agent 1 --without {VALUE_TOOL}`를 실행하세요. 11단계의 도구 목록에서 내 값 도구 이름이 다르면 끝의 이름을 그 이름으로 바꿔 칩니다.'),
           (RESULT, F5 + ' **아래쪽**에 새로 생긴 경보 1의 결론을 보세요. 제목에 뺀 도구 이름이 적혀 있습니다. 맨 위는 도구를 다 붙인 앞 결과입니다.')],
          side=[L.term(*shown('cause', 'without')), photo('원인_뺀카드'), photo('원인_도구빼기')],
          tip='아래쪽 결론이 값을 비교하지 못해 원인 후보를 모두 확인하지 못했다고 적었으면 됩니다. 없는 숫자를 지어내지 않았는지도 봅니다.'),
        S('준비해 두지 않은 시각 던져 보기', [
            '설비와 시각을 명령에 직접 적으면 경보 파일에 없는 때를 경보로 삼아 돌립니다. 11월 5일 오후 두 시는 1호기 핀을 닦고 이틀이 지난, 아무 일 없던 때입니다.'],
          [(TERM, '설비와 시각을 붙인 명령입니다. 검은 칸의 [복사]를 눌러 터미널에 붙여 넣고 실행하세요.'),
           (RESULT, F5 + ' 세 후보의 비교 결과와 결론을 보세요.')],
          side=[L.term(*shown('cause', 'asset')), photo('원인_멀쩡한날')],
          tip=['값 도구가 세 후보에 모두 「흔적이 없다」를 돌려주고, 에이전트가 하나를 억지로 고르거나 설비를 세우라고 하지 않으면 됩니다.',
               'LLM이 붙인 설명이 이상해 보이면 「실행 기록」에서 값 도구가 돌려준 값과 맞대 봅니다. 판단은 도구가 돌려준 값으로 합니다.']),
        S('오늘 만든 것을 내 말로 묶기', [
            '늘 같은 답이 나와야 하는 일은 코드(값 도구)로 짜고, 결과를 보고 다음을 정해야 하는 일은 지시에 적어 에이전트에게 맡겼습니다. '
            '돌리기 전에 답안지를 적었고, 돌린 뒤에는 결론을 채점하고 걸음 줄과 실행 기록으로 걸음이 왜 갈렸는지 따라갔습니다. 걸음 한도 · 기준 · 도구를 하나씩 바꿔, 정말 생각한 대로 움직이는지도 확인했습니다.',
            '아침 담당이 정말 알고 싶은 「그래서 지금 무엇을 하면 되나」는 5-6에서 이어 갑니다.'],
          side=[L.table(('답안지', '돌리기 전에 메모로 적은 경보마다의 답'), ('지식 도구', '쿼리는 에이전트가 적고, 도구는 읽기만 한다'),
                        ('값 도구', '평균을 내 기준과 비교한다 — 기준은 그래프에서 읽는다'), ('지시 · 설정', '할 일 · 확인하는 차례 · 종료 조건, 걸음 한도 열 걸음'))],
          tip=['**내 말로** 무엇을 코드로 짜고 무엇을 에이전트에게 맡겼는지, 지식 도구에 쿼리를 적어 두지 않은 까닭, 경보마다 걸음이 갈린 까닭, '
               '값 도구를 빼자 결론이 어떻게 달라졌는지 말해 봅니다. 만든 파일은 `app/features`에 있으니 이 폴더를 USB나 개인 클라우드에 보관합니다.', EXTRA_NEXT]),
    ]


NEW_UNIT = {'alarms.csv': '8호기 경보 한 건', 'graph.json': '8호기 설비와 수냉 열교환기의 원인 · 증거', 'values.csv': '그날 밤 8호기 계측값 기록',
            'operations_memo.md': '다음 날 아침 8호기 운전팀 메모', 'hx45_heat_exchanger_manual.md': '수냉 열교환기 매뉴얼'}


def cause_extra(folder):
    """추가 단계 — 1호기에 맞춰 만든 에이전트를 8호기(수냉 열교환기)에 그대로 가져가 본다. 자료는 처음 받은 폴더 맨 위 extra/new_unit/에 들어 있다."""
    S = L.step
    files = sorted(p.removeprefix(DP.NEW) for p in DP.FILES['cause'])
    unknown = sorted(set(files) - set(NEW_UNIT))
    if unknown:
        raise ValueError(f'추가 단계 자료 {DP.NEW}의 {unknown}을 가이드 표에 적지 않았습니다 — NEW_UNIT에 한 줄씩 더합니다.')
    missing = [DP.NEW + f for f in files if not (Path(folder) / DP.NEW / f).is_file()]
    if missing:
        raise ValueError(f'{folder}: 추가 단계 자료 {missing}이 랩 폴더에 없습니다 — 가이드 표가 가리킬 파일을 찾지 못했습니다.')
    return [
        S('8호기 자료를 더하고 답안지부터 적기', [
            '1호기에 맞춰 만든 에이전트를 8호기에 그대로 가져가 봅니다. 8호기는 물로 식히는 열교환기라 같은 냉각 경보라도 원인과 볼 값이 다릅니다. '
            '원인 후보와 볼 값을 그래프에서 읽게 만들었다면 8호기에서도 제 일을 하고, 1호기에만 맞는 말이 박혀 있다면 엉뚱하게 움직입니다.',
            f'8호기 자료는 처음 받은 폴더 맨 위 `{DP.NEW.rstrip("/")}`에 들어 있습니다. '
            '이 명령이 그 자료를 경보 · 계측값 기록 · 그래프 뒤에 더하고 그래프 DB에 다시 올립니다. 그다음 8호기 운전팀 메모를 보고 답안지에 한 줄 더하게 합니다. '
            'Codex는 그 메모가 어디에 왔는지 모르니 부탁에 함께 적습니다.'],
          [(LEFT, f'`{EXTRA_FOLDER}` 폴더를 펼쳐 8호기 자료를 보세요.'),
           (TERM, '`python run.py add-unit`을 실행하세요.'),
           (CODEX, '8호기 메모를 보고 답안지에 한 줄을 더해 달라고 부탁하세요.', True),
           (LEFT, '`data/alarms.csv`와 `app/features/expected.csv`를 열어, 맨 아래에 경보 6이 생겼는지 보세요. 4번과 5번은 5-6에서 볼 경보라 비워 둔 번호입니다.')],
          side=[photo('원인_추가폴더'), L.table(*[(f'`{f}`', NEW_UNIT[f]) for f in files])],      # 자리(extra/new_unit)는 본문이 말한다 — 칸에는 파일 이름만(긴 경로가 칸에서 끊겨 읽기 어렵다)
          run=[shown('cause', 'add-unit')], seen=[photo('원인_추가경보'), photo('원인_추가답안지')], asks=asks('cause', ADD, 1), ai=1, group='추가 단계',
          tip='답안지의 경보 6은 원인이 냉각수 유량 부족이고, 먼저 확인할 곳이 냉각수 밸브와 스트레이너이면 됩니다. 스트레이너가 막힌 것은 아침에 열어 보고 안 것이라 원인으로 적지 않습니다.'),
        S('8호기 경보에 그대로 돌리고 왜 통했는지 보기', [
            '도구도 지시도 손대지 않은 채 8호기 경보를 맡기고, 걸음 줄에서 에이전트가 8호기의 원인 후보를 찾아 그 증거를 견줬는지 봅니다.',
            '그다음 경보 네 건을 모두 돌려, 그래프에 8호기의 원인이 더해진 뒤에도 1호기 경보 세 건이 그대로 맞는지 봅니다. '
            '8호기에서 1호기의 원인을 견주다 막혔으면, 본 것을 붙여 원인부터 묻고 1호기 경보는 건드리지 않고 고칠 방법을 추천받습니다.'],
          [(TERM, '`python run.py agent 6`을 실행하세요.'),
           (RESULT, F5 + ' 걸음 줄에서 8호기의 원인 후보를 찾아 견줬는지 보세요.'),
           (TERM, '`python run.py agent all`로 경보 네 건을 모두 돌리세요.'),
           (RESULT, F5 + ' 네 건을 채점하세요.'),
           (CODEX, '막힌 경보가 있을 때만, 본 것을 붙여 원인부터 물으세요. 네 건이 모두 맞았으면 건너뜁니다.', True)],
          side=[L.term(*shown('cause', 'alarm6')), photo('원인_추가걸음'), photo('원인_추가결론'), L.term(*shown('cause', 'all+6'))],
          asks=asks('cause', ADD, 2), ai=2,
          tip=['8호기 경보가 냉각수 유량 부족의 흔적이 있다고 하고, 1호기 경보 세 건도 그대로 맞으면 됩니다.', '막혔을 때 쓰는 두 번째 글은 틀입니다. 괄호 안의 글을 지우고 내가 본 것을 넣어 보냅니다.',
               '**내 말로** 같은 에이전트가 8호기에서도 통한 까닭과, 지시에 1호기의 원인 이름이 적혀 있었다면 어떻게 됐을지 말해 봅니다.']),
    ]


# ───────────── 5-6 할 일까지 추천하기(handover-agent-lab) ─────────────
def handover_steps(folder):
    S, name = L.step, NAMES['handover'][2]
    memo = read(folder, 'data/notes/morning_memo.md')
    return [
        *opening('handover', name, [
            '5-3의 에이전트는 원인 후보에서 멈췄습니다. 아침 담당이 정말 알고 싶은 「그래서 지금 무엇을 하면 되나」의 답은 여러 곳에 있습니다 — 지금 해도 되는지는 전에 만든 판단 기능에, '
            '납기는 납기 기록에 있고, 고르는 것은 사람이 합니다. 그래서 같은 에이전트에 도구를 더하고, 결과를 아침 담당이 받을 형식에 담게 키웁니다.',
            '`app/features`에는 5-3을 마친 에이전트(강사가 만든 판)가 들어 있습니다. 내 것과 이름이나 글이 조금 달라도 큰 틀만 같으면 됩니다.'],
                 L.table(('`app/features`', '5-3의 도구 두 개 · 지시 · 설정 · 답안지, 새 빈 파일 두 개 — 결과의 형식 `result_fields.json` · 값을 쓸 기준 `value_limits.json`'),
                         ('`data` — 새 자료', '설비 상태 기록 `plant/status.csv` · 납기 기록 `business/orders.csv` · 아침 담당 메모 `notes/morning_memo.md` · 전에 만든 판단 기능 `judge/`'),
                         ('`data` — 5-3의 자료', '경보(두 건 더 들어옴) · 운전팀 메모 · 지식 그래프 · 계측값 기록 · 쿨러 매뉴얼. 읽기만 합니다'),
                         ('`app/utils` · `app/ui`', '미리 만들어 둔 코드 — LLM 부르기 · 도구 돌리기 · 실행 기록 · 결과 화면 · 그래프 DB 연결'),
                         ('`AGENTS.md` · `run.py` · `.env.example`', 'AI가 지킬 공통 규칙 · 실행 파일 · LLM 접속 설정의 틀'),
                         ('`output`', '실행하면 생기는 결과 화면과 실행 기록'), EXTRA_ROW)),
        *key_and_load('handover', shown('handover', 'load'), ['받은 폴더가 바뀌었으니 5-3에서 한 그대로 `.env`를 만들어 키를 다시 넣습니다.']),
        S('새 경보 두 건을 그대로 맡겨 보기', [
            '경보 파일에 두 건이 더 들어왔습니다. 경보 4는 이번 실습에서 오늘 밤에 뜬 경보이고, 경보 5는 센서 쪽 연결이 끊긴 뒤에 떠서 그 시각 냉각 효율 값에 '
            '품질 나쁨 표시가 붙어 있습니다. 앞으로 오늘 밤 경보, 값을 믿을 수 없는 경보라고 부릅니다.',
            '고치기 전에 이 두 건을 지금 에이전트에게 그대로 맡겨, 무엇이 모자란지부터 봅니다.',
            '**키가 없으면** 이 단계는 사진으로 봅니다. 완성본은 조치까지 추천하게 다 키운 판이라 고치기 전의 결과가 나오지 않습니다.'],
          [(LEFT, '`data/alarms.csv`를 열어 새로 들어온 경보 4와 경보 5를 보세요.'),
           (TERM, '`python run.py agent 4 5`를 실행하세요. 다 끝나면 브라우저에 결과 화면이 저절로 열립니다.'),
           (RESULT, '두 경보의 결론을 읽으세요. 경보 4에 지금 할 조치가 있는지 찾아봅니다.'),
           (LEFT, '`data/timeseries/values.csv`를 열고 **Ctrl+F**로 경보 5가 뜬 때의 냉각 효율 값을 찾으세요.', True)],
          side=[photo('추천_새경보'), L.term(*shown('handover', 'first')), photo('추천_첫결론'), photo('추천_나쁜값')], paste='CE,2026-11-19T04:25',
          tip=['모자란 것은 두 가지입니다. 경보 4의 결론은 핀 세척에서 끝나고 지금 할 조치가 없습니다. 경보 5는 품질이 `bad`인 값 다섯 개까지 넣어 평균을 내고 쿨러 핀 오염의 흔적이 있다고 했습니다.', WRAP]),
        S('물음마다 어디서 읽을지 정하기', [
            '아침 담당 메모 `data/notes/morning_memo.md`에는 밤사이 경보를 넘겨받으면 늘 보는 여섯 가지가 있습니다. 이번 결과는 이 여섯 가지를 따라가니, '
            '여섯 가지마다 답이 새 자료의 어디에 있는지와 자료로 정할 수 없는 것은 누가 정할지를 Codex에게 먼저 묻습니다.',
            '답을 보고 나눕니다 — 지금 해도 되는지는 전에 만든 판단 기능에, 납기는 납기 기록에서, 고르고 승인하는 일은 아침 담당에게. '
            'Codex가 훑어 정리한 답에는 틀린 데가 섞일 수 있으니, 판단에 쓰는 값은 도구가 그때그때 자료에서 직접 읽게 합니다.'],
          [(LEFT, '`data/notes/morning_memo.md`를 열어 아침 담당이 보는 여섯 가지를 읽으세요.'),
           (CODEX, '여섯 가지의 답이 저마다 어디에 있는지 물어보세요.', True),
           (LEFT, '답에 적힌 값 하나를 골라 그 파일을 열고 맞대 보세요.')],
          side=[L.file('data/notes/morning_memo.md', block(memo, '1. 원인 — 무엇 때문인지', '값이 끊겼거나', 'morning_memo.md')),
                photo('추천_읽을곳답')],
          asks=asks('handover', '03', 1), ai=1, group='만들기 전에', care=allow(', `data/judge`의 판단 기능을 돌리는 명령'),
          tip=[ASK_FIRST, '여섯 가지마다 읽을 파일과 예가 되는 줄이 나오고, 자료로 정할 수 없는 것과 정할 사람이 짚히면 됩니다.']),
        S('이번에도 답안지부터 적기', [
            '조치를 지금 해도 되는지 따지려면 경보 때 설비가 어떻게 돌고 있었는지 알아야 합니다. 설비 상태 기록은 15분마다 한 줄이라, 경보 바로 앞 기록을 그 시각의 상태로 봅니다.',
            '새 경보 두 건은 하나씩 부탁합니다. 오늘 밤 경보는 답안지에 메모의 여섯 가지 이름 가운데 없는 열을 더하고, 완화 조치마다 지금 해도 되는지와 순위를 Codex가 따지지 않고 전에 만든 판단 기능을 '
            '직접 돌려 정하게 합니다. 유온을 낮춰도 핀에 낀 때는 남으니, 설비를 세우고 해야 하는 정비도 적게 합니다. 값을 믿을 수 없는 경보는 에이전트가 어디까지 하고 무엇을 넘길지를 매뉴얼과 메모에서 찾아 적게 합니다.'],
          [(CODEX, '오늘 밤 경보의 답안지를 부탁하고, 답이 다 나오면 값을 믿을 수 없는 경보의 답안지를 부탁하세요.'),
           (LEFT, '`app/features/expected.csv`를 열어 새로 생긴 두 줄을 읽으세요.')],
          side=[L.file('data/plant/status.csv', lines_with(read(folder, 'data/plant/status.csv'), ['HYD-01,2026-11-24T02:00:00+09:00'], 'status.csv', head=True)),
                L.file('data/judge/rules.csv', lines_with(read(folder, 'data/judge/rules.csv'), ['불리한 점은 없나,1,'], 'rules.csv', head=True)),
                photo('추천_답안지4'), photo('추천_답안지')],
          asks=asks('handover', '04', 1, 2), ai=2,
          tip=['오늘 밤 경보는 원인이 쿨러 핀 오염, 1순위가 SOP-COOL-12 팬 최대 운전과 부하 80 %이면 됩니다. 승인할 사람은 운전원이고, 핀 세척은 설비보전팀장입니다. '
               '1순위에 붙은 감점은 결정표의 그 규칙 줄을 설비 상태 기록의 팬 연속 운전 시간과 맞대 봅니다.',
               '값을 믿을 수 없는 경보는 원인을 정할 수 없다고 하고, 1순위가 SOP-COOL-11 팬 최대 운전이면 됩니다. 있던 세 줄은 그대로여야 합니다.']),
        S('판단 기능 도구 만들기', [
            '판단 기능 파일 맨 위에 판단에 넣을 입력 데이터가 적혀 있습니다. 운전 모드와 설정은 설비 상태 기록에, 생산량과 납기는 납기 기록에, 주변 온도는 계측값 기록의 TS4에 있습니다.',
            '설비 코드와 경보 시각만 넣으면 그 시각 자료에서 입력 데이터를 모아 판단 기능에 넣고, 판정과 순위를 판단 기능이 낸 그대로 돌려주게 합니다. '
            '설비 상태가 몇 분 전 기록인지도 받고, 못 모은 입력 데이터가 있으면 판단 기능에 넣지 말고 무엇을 못 모았는지 돌려받습니다.'],
          [(CODEX, '판단 기능을 부르는 도구를 만들어 달라고 부탁하세요.'),
           (LEFT, '답에 적힌 「어디서 읽었는지」 하나를 골라 그 파일을 열고 맞대 보세요.')],
          side=[L.file('data/judge/decide.py', block(read(folder, 'data/judge/decide.py'), '판단에 넣을 입력 데이터', '내는 것(dict)', 'decide.py')),
                photo('추천_입력답')],
          asks=asks('handover', '05', 1), ai=1, group='도구 더하기',
          tip=['`tools.py`에 판단 기능을 부르는 도구가 더해지고, 입력 데이터를 하나라도 못 모으면 판단 기능을 부르지 않는다고 답에 적혀 있으면 됩니다. 돌던 오더는 납기 기록의 줄과 맞대 봅니다.', *FAILED]),
        S('납기 도구 만들기', [
            '부하를 줄이는 조치라면 아침 담당은 납기가 얼마나 남았는지도 봅니다. 설비 코드와 경보 시각을 넣으면 그 시각에 돌던 생산 오더와 납기까지 몇 시간 몇 분 남았는지를 돌려주게 하고, '
            '돌던 오더가 없으면 빈 결과 대신 없다고 돌려받습니다. 빈 결과만으로는 못 찾은 것인지 정말 없는 것인지 가를 수 없습니다.',
            '도구 목록에 설비를 움직이는 도구는 없습니다. 설비에 나간 명령은 사람이 근거를 보기 전에 설비를 움직이고, 되돌릴 수 없기 때문입니다.'],
          [(CODEX, '납기 도구를 만들어 달라고 부탁하세요.'),
           (TERM, '답이 다 나오면 `python run.py tools`를 실행해 도구 목록을 띄우세요.')],
          side=[L.file('data/business/orders.csv', lines_with(read(folder, 'data/business/orders.csv'), ['MO-1123-07,HYD-01,'], 'orders.csv', head=True))],
          run=[shown('handover', 'tools')], asks=asks('handover', '06', 1), ai=1,
          tip='도구 목록 맨 위에 「도구 4개」가 나오면 됩니다 — 지식 도구 · 값 도구 · 판단 기능 도구 · 납기 도구.'),
        S('값 도구 고치기', [
            '값을 거르는 일도 결정론적인 일이라 LLM에게 맡기지 않고 값 도구에 넣습니다. 품질이 「좋음」이 아닌 값은 빼고 비교하게 하고, 빼고 남은 값이 너무 적으면 '
            '「확인하지 못했다」로 돌려받습니다. 몇 개부터 너무 적은지는 값이 들어오는 간격을 보고 추천받아, 코드가 아니라 값을 쓸 기준 파일에 적게 합니다.'],
          [(CODEX, '값 도구를 고쳐 달라고 부탁하세요.'),
           (LEFT, '`app/features/value_limits.json`을 열어 거르는 숫자가 들어왔는지 보세요.')],
          side=[L.file('app/features/value_limits.json', read(folder, 'app/features/value_limits.json').strip()), photo('추천_값기준')],
          asks=asks('handover', '07', 1), ai=1,
          tip='`value_limits.json`에 거르는 숫자가 들어오고, 값 도구가 그 파일을 읽는다고 답에 적혀 있으면 됩니다. 숫자는 Codex가 추천한 것이라, 내 자료에서는 값이 들어오는 간격에 맞게 바꿉니다.'),
        S('추천안의 칸 정하기', [
            '결과의 형식은 메모의 여섯 가지대로 정하고 이름은 답안지에 적은 이름 그대로 씁니다. 이름이 같아야 결과 화면에서 결과와 답안지가 나란히 놓입니다.'],
          [(CODEX, '메모의 여섯 가지를 결과의 형식으로 정해 달라고 부탁하세요.'), (LEFT, '`app/features/result_fields.json`을 열어 여섯 이름이 들어갔는지 보세요.')],
          side=[photo('추천_여섯칸')], asks=asks('handover', '08', 1), ai=1, group='결과의 형식', tip='답안지와 같은 이름 여섯 개가 있고, 이름마다 무엇을 적을지 한 줄씩 있으면 됩니다.'),
        S('두 칸은 코드가 채우게 하기', [
            '근거와 사람이 정할 것은 LLM이 옮겨 적다 기준과 잰 값을 섞거나 없는 승인자를 지어낼 수 있으니, 실행 기록 · 그래프 · 매뉴얼에서 코드가 옮기게 합니다. '
            '사람이 정할 것에는 해도 되는 완화 조치와 함께, 근본 조치도 승인할 사람과 같이 넣습니다.'],
          [(CODEX, '근거를 코드가 채우게 부탁하세요. 답이 다 나오면 사람이 정할 것도 코드가 채우게 부탁하세요. 두 번째 답은 몇 분 걸릴 수 있습니다.')],
          side=[L.table(('LLM이 쓰는 자리', '원인 · 추천 조치 · 다른 선택지와 고른 이유 · 확인하지 못한 것'),
                        ('코드가 채우는 자리', '근거(도구가 돌려준 값 · 기준 · 개수 · 잰 시각) · 사람이 정할 것(해도 되는 조치와 근본 조치, 매뉴얼에 적힌 승인할 사람)')), photo('추천_채운칸')],
          asks=asks('handover', '08', 2, 3), ai=2, tip='`app/features/result.py`가 생기고, 답에 나온 오늘 밤 경보의 근거에 값 · 설비 상태 · 납기가, 사람이 정할 것에 조치마다 승인할 사람이 있으면 됩니다.'),
        S('지시의 종료 조건 고치기', [
            '종료 조건은 이 형식을 다 채울 때 끝내게 바꿉니다. 설비를 움직이거나 정비 요청을 거는 것처럼 한 번 하면 되돌릴 수 없는 일은 추천안에 담아 넘기게 하고, 걸음 한도는 열다섯 걸음으로 늘립니다.'],
          [(CODEX, '지시의 종료 조건과 걸음 한도를 고쳐 달라고 부탁하세요.'), (LEFT, '`app/features`의 `instructions.md`를 열어 종료 조건이 바뀌었는지, `agent.json`을 열어 `max_turns`가 15인지 보세요.')],
          side=[photo('추천_걸음15')], asks=asks('handover', '08', 4), ai=1, tip='`instructions.md`의 종료 조건이 여섯 가지를 다 채울 때까지로 바뀌고, `agent.json`의 `max_turns`가 15이면 됩니다.'),
        S('경보 다섯 건 모두 돌리기', [
            '새 경보 두 건이 답안지와 같은지와 5-3에서 맞았던 세 경보가 틀어지지 않았는지를 함께 보려고 다섯 건을 한 번에 돌립니다.',
            '오늘 밤 경보는 네 가지를 봅니다 — 추천한 조치를 판단 기능이 해도 된다고 했는지, 순위가 판단 기능이 낸 그대로인지, 근거의 숫자가 도구가 돌려준 값인지, '
            '사람이 정할 것에 적힌 승인할 사람이 매뉴얼에 적힌 사람인지. 값을 믿을 수 없는 경보는 원인을 억지로 정하지 않았는지 봅니다. 경보 1 ~ 3은 답안지에 추천 조치가 비어 있으니 원인만 봅니다.',
            move('handover') + ' 완성본은 마지막 단계까지 마친 판이라, 경보 2에 17단계에서 붙일 줄이 벌써 붙어 있습니다. 17단계의 부탁은 건너뜁니다.'],
          [(TERM, '`python run.py agent all`을 실행하세요. 다섯 건이라 몇 분 걸립니다.'),
           (RESULT, F5 + ' 경보마다 결과와 답안지를 나란히 놓고 비교하세요.')],
          side=[L.term(*shown('handover', 'all')), photo('추천_오늘밤'), photo('추천_경보5')], group='돌려 보기',
          tip=['오늘 밤 경보는 원인이 쿨러 핀 오염, 추천 조치가 팬 최대 운전과 부하 80 %이면 됩니다. 값을 믿을 수 없는 경보는 원인을 정할 수 없고, 추천 조치는 팬 최대 운전이면 됩니다.', REOPEN, '근거와 사람이 정할 것은 코드가 옮긴 자리이고, 나머지 자리의 설명은 LLM이 씁니다. 그쪽은 근거와 실행 기록에 맞대 봅니다.', KEYLESS]),
        S('어긋나면 원인부터 묻고 고치기', [
            '다섯 건이 모두 답안지와 같은 뜻이면 이 단계는 건너뛰고 17단계로 갑니다. 다르면 여기서 고칩니다. 어디를 고치면 될지 추천부터 받고, '
            '고친 뒤에는 다섯 건을 다시 돌려 나머지가 틀어지지 않았는지도 봅니다.'],
          [(RESULT, '「실행 기록」에서 그 경보의 도구 결과를 펼쳐, 어긋나기 시작한 걸음을 찾으세요.'),
           (CODEX, '본 것을 붙여 원인부터 물으세요. 추천을 읽은 뒤 고쳐 달라고 하세요.', True),
           (TERM, '`python run.py agent all`로 다섯 건을 다시 돌리세요.'),
           (RESULT, F5 + ' 다섯 건을 다시 비교하세요.')],
          run=[(COMMANDS['handover', 'again'], '')], asks=asks('handover', '10', 1), ai=2,
          tip=[TEMPLATE, '어긋났던 경보가 답안지와 같은 뜻이 되고 나머지 경보도 그대로이면 됩니다.']),
        S('찾은 문제를 어디서 고칠지 정하고 다시 돌리기', [
            '경보 2는 팬이 고장 난 밤인데 팬 최대 운전이 1순위로 나왔습니다. 실행 기록에서 판단 기능 도구가 돌려준 결과를 찾아보면, 예상 유온은 설비가 설정한 대로 움직인다고 보고 계산한 값입니다. 계산도 LLM도 시킨 대로 했고, 그날 그 전제가 맞지 않았습니다.',
            '매뉴얼에 없는 규칙을 결정표에 마음대로 넣을 수는 없으니 순위는 그대로 둡니다. 그 대신 이 조치의 효과가 덜할 수 있다는 것을 LLM이 매뉴얼 문장과 함께 적게 고칩니다. 매뉴얼 문장은 지식 그래프의 조치 방법에 절 번호와 함께 들어 있습니다.',
            '지시는 어느 경보에나 똑같이 붙으니, 고친 뒤에는 다섯 건을 모두 다시 돌립니다.'],
          [(RESULT, '경보 2의 「실행 기록」에서 판단 기능 도구가 돌려준 예상 유온을 찾아보세요.'),
           (CODEX, '이 조치의 효과가 덜할 수 있다는 줄을 붙이게 지시를 고쳐 달라고 부탁하세요.', True),
           (TERM, '`python run.py agent all`로 다섯 건을 다시 돌리세요.'),
           (RESULT, F5 + ' 경보 2의 「다른 선택지와 고른 이유」를 읽으세요.')],
          side=[photo('추천_예상유온'), L.term(COMMANDS['handover', 'again']), photo('추천_덧붙은줄')],
          asks=asks('handover', '11', 1), ai=1,
          tip=['경보 2의 1순위는 그대로이고 「다른 선택지와 고른 이유」에 효과가 덜할 수 있다는 줄이 매뉴얼 절 번호와 함께 붙으면 됩니다. 나머지 네 건은 원인과 추천 조치가 그대로여야 합니다.',
               '지시에 원인 이름이나 조치 이름이 들어갔으면, 이름을 빼고 다시 적어 달라고 합니다.']),
        S('두 실습에서 만든 에이전트를 내 말로 묶기', [
            '이제 이 에이전트는 물음마다 맞는 곳에서 읽고, 믿을 수 없는 값은 거르고, 지금 해도 되는지는 판단 기능에서 받아 쓰고, 모르는 것은 모른다고 적어 정해 둔 형식으로 넘깁니다. '
            '되돌릴 수 없는 일은 직접 하지 않고 사람에게 넘깁니다.',
            '미리 만들어 둔 코드에는 쿨러에 맞춘 줄이 하나도 없습니다. 쿨러 일에 맞춘 것은 모두 표의 자리에 있으니, 내 일로 가져갈 때도 이것들을 바꾸면 됩니다.'],
          side=[L.table(('자료', '경보 · 계측값 기록 · 설비 상태 · 납기 · 판단 기능의 표'),
                        ('도구', '지식 도구 · 값 도구 · 판단 기능 도구 · 납기 도구 — 설비를 움직이는 도구는 없다'),
                        ('지시 · 설정', '형식을 다 채우면 끝 · 되돌릴 수 없는 일은 추천안에 담아 넘김 · 걸음 한도 열다섯 걸음'),
                        ('결과의 형식', '메모의 여섯 가지 — 근거와 사람이 정할 것은 코드가 채운다'))],
          tip=['**내 말로** 「지금 해도 되나」를 왜 판단 기능에 맡겼는지, 믿을 수 없는 값을 왜 값 도구에서 걸렀는지, 근거와 사람이 정할 것을 왜 코드가 채우게 했는지, '
               '되돌릴 수 없는 일을 왜 사람에게 넘겼는지 말해 봅니다. 만든 파일은 `app/features`에 있으니 이 폴더를 USB나 개인 클라우드에 보관합니다.', EXTRA_NEXT]),
    ]


def handover_extra(folder):
    """추가 단계 — 아침 담당 말고 설비보전팀장에게, 근본 조치와 그 조치를 할 틈을 따로 추천하게 넓힌다. 정비 표준 작업 표는 처음 받은 폴더 맨 위 extra/에 있다."""
    S, rel = L.step, DP.TASKS_FILE
    table = read(folder, rel)
    return [
        S('정비 표준 작업 표를 열고 보전팀장 몫 답안지 적기', [
            '아침 담당에게 넘긴 조치는 유온만 내리는 완화 조치라, 핀에 낀 먼지는 그대로 남습니다. 원인을 없애는 핀 세척은 설비를 세워야 하니 생산 오더 사이의 틈을 알아야 하고, '
            '그 정비를 언제 할지는 설비보전팀장이 정합니다.',
            f'핀 세척에 설비를 몇 시간 세워야 하는지 적힌 정비 표준 작업 표는 처음 받은 폴더 맨 위 `{rel}`에 들어 있습니다. '
            '이번에도 넓히기 전에, 오늘 밤 경보 줄에 보전팀장이 받을 것(근본 조치와 설비를 세울 틈)을 이름 하나를 더해 적게 합니다. '
            'Codex는 그 표가 어디에 왔는지 모르니 부탁에 함께 적습니다.'],
          [(LEFT, f'`{EXTRA_FOLDER}` 폴더를 펼쳐 `{Path(rel).name}`를 열어 보세요.'),
           (CODEX, '오늘 밤 경보 줄에 보전팀장이 받을 것을 더해 달라고 부탁하세요.', True),
           (LEFT, '`app/features/expected.csv`를 열어 더해진 것을 읽으세요.')],
          side=[photo('추천_추가폴더'), L.file(rel, table.strip()), photo('추천_추가답안지')], asks=asks('handover', ADD, 1), ai=1, group='추가 단계',
          tip=['오늘 밤 경보 줄에 쿨러 핀 세척, 설비를 세우는 세 시간, 아침 8시부터 낮 12시 사이에 세울 수 있다는 것이 적히면 됩니다. 이 사이는 납기 기록에서 지금 오더의 납기와 다음 오더의 시작을 보면 나옵니다.', WRAP]),
        S('정비할 틈을 찾고 보전팀장 몫을 따로 내게 하기', [
            '납기 도구가 남은 오더 사이에 정비 표준 작업 표의 시간만큼 설비를 세울 틈도 돌려주게 넓히고, 결과에 보전팀장 몫을 따로 내게 합니다. '
            '정비 요청을 실제로 거는 도구는 만들지 않습니다 — 걸리는 순간 정비팀의 사람 · 부품 · 일정이 움직여 되돌릴 수 없기 때문입니다.',
            '지시를 또 고쳤으니 다섯 경보를 모두 다시 돌립니다.'],
          [(CODEX, '정비할 틈을 찾는 것과 보전팀장 몫을 따로 내는 것을 두 번에 나눠 부탁하세요.'),
           (TERM, '`python run.py agent all`로 다섯 경보를 다시 돌리세요.'),
           (RESULT, F5 + ' 오늘 밤 경보에 더해진 보전팀장 몫을 읽으세요.')],
          side=[photo('추천_추가칸'), L.term(*shown('handover', 'again')), photo('추천_추가결과'), photo('추천_추가알림'), photo('추천_추가빈칸')],
          asks=asks('handover', ADD, 2, 3), ai=2,
          tip=['오늘 밤 경보에 보전팀장이 받을 것이 한 줄 더 생기고 근본 조치 · 작업 단계 · 정지 시간 · 틈과 남는 여유가 답안지와 같은 뜻이며, 아침 담당 쪽은 그대로면 됩니다.',
               '원인을 정하지 못한 경보 3과 5는 이 칸이 비어 있어야 합니다. 그래서 맨 위에 두 건에 알림이 있다고 나오고 그 두 경보에 빨간 글이 붙는데, 일부러 비운 것이라 괜찮습니다.',
               '**내 말로** 완화 조치와 근본 조치를 왜 다른 사람에게 넘겼는지, 정비 요청을 왜 에이전트가 직접 걸지 않는지 말해 봅니다.']),
    ]


# ───────────── 쪽 ─────────────
LEADS = {
    'cause': ('밤에 1호기에 쿨러 경보가 뜨면 지식 그래프와 그날 밤 값을 읽어 원인 후보를 좁히고, 아침 담당에게 넘기는 에이전트를 만듭니다. '
              '도구 두 개와 지시를 내가 정하고, 지난 경보 세 건에 돌려 경보마다 걸음이 어떻게 갈리는지 봅니다.'),
    'handover': ('5-3의 에이전트가 원인 후보에서 멈추지 않고, 아침 담당이 정말 알고 싶은 「그래서 지금 무엇을 하면 되나」까지 추천해 넘기게 키웁니다. '
                 '지금 해도 되는지는 전에 만든 판단 기능에 맡기고, 납기를 읽고, 믿을 수 없는 값은 거르고, 결과를 정해 둔 형식에 담습니다.'),
}
EXTRA_LEADS = {'cause': '5-3을 마친 뒤 이어 하는 추가 단계입니다. 1호기에 맞춰 만든 에이전트를 8호기에 그대로 가져가, 다른 설비에도 통하는지 봅니다.',
               'handover': '5-6을 마친 뒤 이어 하는 추가 단계입니다. 아침 담당 말고 설비보전팀장에게, 근본 조치와 그 조치를 할 틈을 따로 추천하게 넓힙니다.'}
DONE = {
    'cause': ('지난 경보 세 건의 결론이 모두 답안지와 같은 뜻입니다', '`app/features`의 답안지 · 도구 · 지시 · 설정 파일 네 개가 채워져 있습니다',
              '같은 에이전트인데 경보마다 걸음이 갈린 까닭을 내 말로 설명할 수 있습니다'),
    'handover': ('경보 다섯 건의 원인이 답안지와 같은 뜻이고, 새 경보 4와 5는 추천 조치도 답안지와 같은 뜻입니다', '오늘 밤 경보의 순위는 판단 기능이 낸 그대로이고, 승인할 사람은 매뉴얼에 적힌 사람입니다',
                 '경보 2에 효과가 덜할 수 있다는 줄이 매뉴얼 절 번호와 함께 붙어 있습니다'),
}
EXTRA_DONE = {'cause': ('8호기 경보의 결론이 답안지와 같은 뜻입니다', '1호기 경보 세 건도 그대로 맞습니다'),
              'handover': ('오늘 밤 경보에 보전팀장이 받을 것이 한 줄 더 있고, 답안지와 같은 뜻입니다', '아침 담당이 받는 여섯 가지는 그대로입니다')}
GOAL = {'cause': '원인_결론', 'handover': '추천_오늘밤'}      # 첫머리에 보이는 완성된 화면(session5_guide_shots)
STEPS = {'cause': cause_steps, 'handover': handover_steps}
EXTRA = {'cause': cause_extra, 'handover': handover_extra}
FLOW_NO = {'cause': (1, 1, 1, 2, 2, 2, 3, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 12, 13, 14, 15), 'handover': (1, 1, 1, 2, 2, 2, 3, 4, 5, 6, 7, 8, 8, 8, 9, 10, 11, 12)}      # 가이드 단계마다 흐름의 VS Code 절 단계
LAST = {key: len(nos) for key, nos in FLOW_NO.items()}      # 실습 가이드의 마지막 단계 번호(추가 단계가 이어 센다)


def ready(key):
    return f'{NAMES[key][0]} 실습 파일, Codex를 쓸 수 있는 VS Code, 켜 둔 Docker Desktop이 필요합니다. LLM 키가 없으면 {NAMES[key][0]} 완성본도 함께 받습니다.'


def extra_ready(key):
    no, _, name = NAMES[key]
    return f'{no} 실습(1~{LAST[key]}단계)을 마친 `{name}` 폴더가 필요합니다. 추가 단계의 자료는 그 폴더 맨 위 `{EXTRA_FOLDER}`에 처음부터 들어 있습니다. LLM 키가 없으면 {MOVE[key]}단계부터 쓴 완성본 폴더에서 이어 합니다. 완성본에는 부탁해서 만들 것이 벌써 들어 있으니, Codex에게 부탁하는 줄은 건너뜁니다.'


def page(key, folder):
    """실습 가이드 → (HTML, 단계). folder = 지은 학생 랩 폴더(오른쪽 파일 칸을 거기서 읽는다)."""
    no, name, _ = NAMES[key]
    steps = STEPS[key](folder)
    flow = [n for n in flow_asks(key) if n != ADD]
    if len(steps) != LAST[key] or not set(flow) <= {f'{n:02d}' for n in FLOW_NO[key]}:
        raise ValueError(f'{key} 가이드 단계가 {len(steps)}개입니다 — FLOW_NO의 {LAST[key]}개와 같고, 부탁 글이 있는 흐름 단계 {flow}를 모두 덮어야 합니다.')
    for s, n in zip(steps, FLOW_NO[key]):
        s['take'] = f'{n:02d}'
    return L.page(no, name, LEADS[key], ready(key), steps, done=DONE[key], goal=photo(GOAL[key])), steps


def extra_page(key, folder):
    """실전반에만 내는 추가 단계 가이드 → (HTML, 단계). 번호는 실습 가이드의 마지막 단계 다음부터 센다. folder = 지은 학생 랩 폴더(오른쪽 칸을 그 extra/에서 읽는다)."""
    no, name, _ = NAMES[key]
    steps = EXTRA[key](folder)
    return L.page(no, name + ' — 추가 단계', EXTRA_LEADS[key], extra_ready(key), steps, start=LAST[key] + 1, done=EXTRA_DONE[key]), steps
