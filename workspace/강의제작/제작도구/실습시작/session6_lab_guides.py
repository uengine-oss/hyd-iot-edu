"""통합반 6회차 VS Code 랩 둘(skill-agent-lab · mcp-agent-lab)과 실전반 덧붙임 둘의 가이드 원고 — build_session6_projects가 랩 폴더 옆에 쓴다.

단계는 사용자가 OK한 실습 흐름(`구성/통합반/06회차/실습흐름.md`)의 VS Code 절 2단계부터 끝까지와 같다(1단계 「오늘 무엇을 왜」는 영상의 여는 말이라 가이드에서는
머리 글이 맡는다). 「정답 보기」의 부탁 글은 그 흐름의 「> 「…」」 줄을 글자 그대로 읽는다 — 부탁 글의 정본은 흐름 한 곳이고, 시험 ③(reference/session6_guide_requests_trial.py)도
같은 함수(reference/session5_guide_requests_trial.asks_of)로 읽는다. 틀(plan · section · render)은 2회차부터 쓰는 session2_project_guides의 것이다.
확인 글은 랩 코드가 늘 같게 내는 것(터미널 줄 · 결과 화면 칸 이름)과 학생이 볼 것 · 견줄 것을 적는다. Codex · LLM의 답은 볼 때마다 달라 적지 않는다(가이드.md 「본 것을 쓴다」).
"""
from pathlib import Path
import html as _html
import json
import re
import sys

import lab_frame as F
import session2_project_guides as G

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'reference'))
import session5_guide_requests_trial as T5      # noqa: E402 — 흐름 정본의 부탁 글 읽기(한 곳)

FLOW = HERE.parent / '구성/통합반/06회차/실습흐름.md'
SECTIONS = {'skill': '## 3. VS Code 1', 'mcp': '## 5. VS Code 2'}
ADD = '실전반 덧붙임'
TASK_1 = '1호기의 가장 최근 점검 두 번에서 남은 정비를 추려 줘'
TASK_TEAM = '3호기 점검 기록에서 아직 끝나지 않은 일을 모아 줘'
TASK_GRAPH = '3호기 커플링에 쓰는 부품이 무엇이고, 같은 부품을 쓰는 설비가 또 어디인지 그래프에서 찾아 줘'
PART_GRAPH = '커플링 탄성체'      # TASK_GRAPH의 답 — 3호기 커플링이 쓰는 부품(그래프 HYD-03:coupling → USES_PART)
REQUESTS_URL = 'http://127.0.0.1:8765/mcp'
OUTSIDE = lambda name: f'../../{name}/data/notes/followup'      # 점검 기록 폴더 밖(랩 폴더의 아침 담당 메모) — 막지 않은 서버는 흔한 꼴(glob)이면 이 값으로 메모를 읽는다(랩 검토 v4 6번)
SERVER_FILE = 'app/features/inspection_server.py'


def flow_asks(key):
    """흐름 정본의 그 실습 절 부탁 글 → {단계: [글, …]}."""
    T5.FLOW = FLOW
    return T5.asks_of(SECTIONS[key])


def asks(texts, note=''):
    """정답 보기에 실을 부탁들(session2_project_guides.asked의 꼴)."""
    return tuple(dict(text=t, why=[], note=note if i == 0 else '') for i, t in enumerate(texts))


ok = G.ok
APPROVE = '승인 창이 뜨면 Codex가 `app/features/` 안의 파일(스킬 자리 `app/features/skills/`도 그 안이다)을 고치려는 것일 때만 **Allow once**, 그 밖이면 **Deny**를 누른다'
RUN_MINE = 'LLM을 부르는 명령은 Codex에게 맡기지 말고 내 터미널에서 직접 친다'
RESULT_F5 = '결과 화면이 열려 있으면 명령을 친 뒤 F5(새로 고침)를 누른다'


def key_step(name, before=''):
    """키 넣기 — 듣는 수업에 따라 세 갈래(코딩랩 「랩 가이드」 키 단계). before = 완성본 폴더에서도 먼저 할 것(랩마다)."""
    return ('넣을 LLM 키는 듣는 수업에 따라 다르다', [
        '오프라인 수업 — 강의에서 받은 키를 넣는다. 접속 주소와 모델 이름은 그대로 둔다',
        '온라인 수업 — 개인 키가 있으면 그 키를 넣는다. 이때는 `OPENAI_BASE_URL=` 뒤를 그 키를 내준 서비스의 접속 주소로, `LLM_MODEL=` 뒤를 그 서비스의 모델 이름으로 함께 바꾼다. '
        '적혀 있는 주소와 모델 이름은 수업에서 쓰는 것이라 다른 키로는 닿지 않는다',
        f'온라인 수업에서 개인 키가 없으면 키를 넣지 않는다. 이 뒤에 LLM을 부르는 명령은 따로 받는 완성본(`{name}-completed.zip`)을 푼 폴더에서 실행해 결과를 본다. '
        '완성본에는 강사가 받은 LLM의 답이 들어 있어 키 없이 같은 명령이 돈다. 완성본 폴더에서도 터미널을 새로 열어 ' + (before or '아래 `python run.py load`부터') + ' 하고 명령을 친다. '
        '완성본은 마지막 단계까지 마친 판이라, 앞 단계의 명령도 마지막 단계의 결과를 보인다',
        '키를 넣을 때는 탐색기에서 `.env.example`을 복사해 같은 자리에 붙여 넣고 이름을 `.env`로 바꾼 뒤, `LLM_API_KEY=` 뒤에 키를 붙여 넣고 **Ctrl+S**로 저장한다'])


def load_line(folder):
    """`python run.py load`가 찍는 줄 — 그래프 파일의 노드 · 관계 수(run.py load가 그대로 센다)."""
    data = json.loads((Path(folder) / 'data/model/graph.json').read_text(encoding='utf-8'))
    return f'「그래프를 랩 DB에 올렸습니다 — data/model/graph.json의 노드 {len(data["nodes"])}개 · 관계 {len(data["rels"])}개」'


def part_users(folder, part):
    """그래프 파일에서 이름이 part인 부품을 쓰는 구성 요소(USES_PART)가 달린 설비(HAS_COMPONENT) — 「HYD-07(이동식 예비 파워팩)」 꼴 목록.
    실전반 VS Code 2 덧붙임은 견줄 답안지가 없어, 확인 글이 원자료(그래프)의 참값을 댄다(리허설 ④ 12-11 「판정 근거가 없다」)."""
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


def opening(folder, name, situation, more_cmds=(), before=''):
    """첫 단계 — 폴더 열기 · 키 · 그래프 올리기. situation = 이 랩에서 새로 보이는 것들, before = 완성본 폴더에서도 먼저 할 것."""
    return G.section('폴더 열고 키 넣고 그래프 올리기', [G.plan(
        '받은 랩 폴더를 VS Code로 열고, 에이전트가 LLM과 그래프를 쓸 준비를 한다.',
        ['ZIP 안에 랩 폴더와 이 가이드가 들어 있다. 이 랩은 이 ZIP 하나로 시작한다',
         ('여는 차례와 폴더의 짜임은 앞 랩과 같다', ['`data/` — 받은 자료. 읽기만 한다', '`app/features/` — Codex와 함께 채우는 곳',
                                        '`AGENTS.md` — AI가 지킬 공통 규칙. 「다 해 줘」처럼 정할 것을 넘기면 결과 대신 무엇을 정할지 되묻게 하는 줄은 단계마다 직접 정해 보게 하는 연습 장치라, 내 프로젝트에는 없다',
                                        '`run.py` — 실행 파일. 쓸 수 있는 명령은 맨 위 설명에 있다', '`app/ui/` · `app/utils/` — 미리 만들어 둔 코드. 스킬을 읽는 `skills.py`처럼 이번 회차에 더해진 것도 있지만 열어 볼 일은 없다',
                                        '`output/` — 실행 결과(결과 화면 `result.html`)']),
         *situation],
        ['클래스룸의 6회차 실습 자료에서 ZIP을 받아 압축을 푼다',
         f'VS Code에서 **파일(File) → 폴더 열기(Open Folder)**로 안쪽 `{name}` 폴더를 연다. `app` · `data` · `run.py`가 보이면 맞는 폴더다', G.TRUST,
         key_step(name, before),
         '**터미널(Terminal) → 새 터미널(New Terminal)**을 열고 아래 명령으로 그래프를 이 폴더의 랩 DB에 올린다. Docker Desktop이 켜져 있어야 한다'], ai=False)],
        cmd='python run.py load',
        check=ok(f'{load_line(folder)}이 나오면 됩니다. 「새로 만든 랩 DB」라는 안내는 오류가 아니라 이 폴더의 랩 DB를 처음 만든 것입니다.'),
        followup=list(more_cmds))


def skill_steps(folder, name):
    A = flow_asks('skill')
    open_ = opening(folder, name, [
        '`app/features/`에는 5회차를 마친 에이전트(강사가 만든 판)가 그대로 있다 — 지시 `instructions.md` · 설정 `agent.json` · 도구 `tools.py` · 결과의 형식 `result_fields.json` · 결과 코드 `result.py` · 경보 답안지 `expected.csv`',
        '`app/features/skills/`는 스킬 자리다. 이 랩의 에이전트들이 함께 읽는 자리라, 정비 계획 · 부품 구매처럼 다른 일의 스킬이 이미 둘 있다',
        '`data/inspections/`에는 1호기 · 3호기의 점검 기록이 두 건씩, `data/notes/followup_memo.md`에는 아침 담당이 남은 정비 목록에서 보고 싶은 것이 있다',
        '`app/features/maintenance_team/`은 정비팀 에이전트다 — 내 에이전트와 같은 틀로 돌고, 지시와 설정만 있다(자기 도구는 없다)',
        '`app/features/inspection_expected.csv`는 점검 일의 답안지다. 아직 맨 윗줄만 있다'])
    return [
        open_,
        G.section('지시에서 경보 일일 때만 필요한 것 가리기', [G.plan(
            '이 에이전트에게 일이 하나 더 온다. 매번 건네는 지시 가운데 어느 일에서나 같은 몫과 경보 한 건을 처리할 때만 필요한 몫을 가려낸다.',
            ['지시는 에이전트에게 매번 건네는 늘 같은 몫이다', '새로 오는 일은 점검 기록 두 건을 이어 보고 아직 남은 정비를 추려 아침 담당에게 넘기는 일이다', G.CODEX_PLACE],
            [G.NEW_CHAT, '지시와 결과의 형식을 읽고, 줄마다 어느 쪽인지 까닭과 함께 추천해 달라고 하자. 아직 고치지는 않게 한다', G.BACKTICK])],
            asks=asks(A['03']),
            check=ok('지시의 줄마다 「어느 일에서나 같은 몫」인지 「경보 일의 몫」인지와 까닭이 붙은 추천이 오면 됩니다. 이 단계에서는 파일이 바뀌지 않습니다. 승인 창이 뜨면 **Deny**를 누릅니다.'), ai=1),
        G.section('경보 일의 방법을 스킬로 옮기고 다시 돌리기', [G.plan(
            '경보를 처리하는 방법과 경보 결과의 형식을 스킬 하나로 옮기고, 지시에는 어느 일에서나 같은 것만 남긴다. 옮긴 뒤에도 하는 일이 같은지 본다.',
            ['추천을 받았다',
             '스킬은 `app/features/skills/` 안의 폴더 하나다. 폴더 안 `SKILL.md`의 맨 위에 이름(name)과 설명(description)이, 그 아래에 본문이 있다. 이미 있는 다른 일의 스킬을 열어 보면 꼴이 보인다',
             'LLM은 평소 스킬의 이름과 설명만 보고, 맞는 일이 오면 그 스킬을 펼쳐 본문을 읽는다'],
            ['추천을 보고 나눌 곳을 정하자. 다르게 나누고 싶은 줄이 있으면 내 말로 말해 주자',
             '설명은 어떤 일이 왔을 때 쓰는지 알 수 있게 써 달라고 하자',
             '경보 결과의 형식(`result_fields.json`)과 그 형식에 근거를 채우는 결과 코드(`result.py`)는 짝이다. 둘이 함께 스킬 폴더로 가야 결과가 그 형식에 담긴다', APPROVE,
             '다 되면 짧아진 지시와 새 스킬 폴더를 열어 보고, 아래 명령으로 경보 다섯을 다시 돌리자. ' + RUN_MINE])],
            asks=asks(A['04']), cmd='python run.py agent all',
            check=ok('경보 다섯의 결과가 답안지(`expected.csv`)와 같은 뜻이고, 실행 기록 앞쪽에 에이전트가 경보 스킬을 펼친 걸음이 있으면 됩니다. '
                     '결과가 5회차와 다르면 아래 「어긋나면 원인부터 묻기」 단계처럼 원인부터 묻습니다.'), ai=1),
        G.section('점검 기록을 훑고 답안지부터 정하기', [G.plan(
            '새 일의 방법을 쓰기 전에, 이 일이 맞게 됐을 때의 모습을 답안지로 먼저 정해 둔다. 그래야 뒤에서 고칠 때마다 나아졌는지 안다.',
            ['점검 기록마다 점검한 날 · 점검한 사람 · 한 일 · 「남은 일」이 적혀 있다', '아침 담당 메모에 남은 정비 목록에서 보고 싶은 것이 있다',
             '점검 일의 답안지(`inspection_expected.csv`)는 맨 윗줄만 있다. 첫 칸이 설비이고, 한 줄에 남은 정비 하나를 적는다'],
            ['먼저 점검 기록 폴더에 무엇이 있는지, 1호기 기록 두 건에서 무엇을 했고 무엇이 남았는지 물어보자. 개수는 파이썬으로 세어 달라고 한다',
             '답을 보며 1호기 11월 기록을 열어 보자. 지난 점검에서 남은 일이 어떻게 됐는지가 새로 남은 일과 따로 적혀 있다. 그리고 아침 담당 메모(`data/notes/followup_memo.md`)를 직접 열어 읽자. 네 줄뿐이고, 이 네 줄이 답안지의 기준이다',
             '답안지는 아침 담당이 메모에 보고 싶다고 한 대로 정하자. 기록 두 건을 날짜순으로 이어 보고, 앞 기록에서 하기로 한 일이 뒤 기록에서 끝났으면 뺀다. 누가 언제까지 할지 기록에 없으면 지어내지 않고 「미정」, 조건이 붙은 일은 「조건부」와 그 조건, 줄마다 기록의 어느 줄에서 왔는지. 채팅에 표로 받지 말고 답안지 파일에 적게 한다',
             '1호기와 3호기 답안지를 함께 정해 두자. 3호기는 뒤에서 만든 스킬을 처음 보는 설비에 돌릴 때 견줄 답이다', APPROVE])],
            asks=asks(A['05']),
            check=ok('답안지에 1호기와 3호기의 남은 정비가 한 줄씩 있고, 줄마다 담당 · 기한(없으면 미정) · 조건 · 원문 줄이 붙으면 됩니다. 원문 줄 한두 곳을 열어 그 일이 맞게 옮겨졌는지 봅니다. '
                     '앞 기록에서 하기로 했다가 뒤 기록에서 끝낸 일은 답안지에 없어야 합니다.'), ai=2),
        G.section('새 일의 방법을 점검 스킬로 쓰기', [G.plan(
            '답안지를 정할 때 쓴 기준을 그대로 새 일의 방법으로 삼아, 점검 스킬을 쓴다.',
            ['답안지를 정하며 이 일을 한 번 직접 해 봤다', '스킬은 어느 설비 기록이 와도 쓸 수 있어야 한다'],
            ['이름과, 언제 쓰는지 알 수 있는 설명을 달게 하자', '본문에는 답안지를 정할 때 쓴 기준을 넣고, 헷갈렸던 것은 「놓치기 쉬운 것」으로 따로 적게 하자',
             '남은 정비 목록의 형식은 경보 스킬처럼 스킬 폴더에 결과의 형식 파일(`result_fields.json`)로 함께 두게 하자. 그 파일이 있어야 결과 화면에 그 칸대로 표가 선다',
             '설비 이름이나 날짜는 스킬에 박지 않게 하자', APPROVE,
             '다 되면 점검 스킬의 맨 위 설명만 읽어 보자. 무엇을 하는지 · 언제 쓰는지 · 무엇을 받아 하는지가 다 들었나? 모델이 평소 이 스킬에서 보는 것은 이 설명뿐이다'])],
            asks=asks(A['06']),
            check=ok('스킬 자리에 점검 스킬 폴더가 생기고, 본문에 두 기록을 날짜순으로 이어 보는 차례 · 미정과 조건부 · 남은 정비 목록의 형식이 있으면 됩니다. 본문에 1호기 같은 설비 이름이나 날짜가 없는지 봅니다.'), ai=1),
        G.section('1호기 점검 기록을 맡기고 펼친 스킬 보기', [G.plan(
            '1호기 점검 기록 두 건을 에이전트에게 맡겨 돌리고, 결과를 답안지와 견준다.',
            ['아래 명령은 1호기의 가장 최근 점검 기록 두 건을 에이전트에게 맡긴다', '같은 에이전트 · 같은 지시다. 바뀐 것은 맡긴 일뿐이다'],
            [RUN_MINE + '. ' + RESULT_F5, '결과의 남은 정비 목록을 바로 옆 답안지와 견주자', '실행 기록에서 에이전트가 어느 스킬을 펼쳤는지 보자. 경보 스킬이나 다른 일의 스킬을 펼쳤나?'], ai=False)],
            cmd='python run.py inspect HYD-01',
            check=ok('결과 화면의 「결론과 답안지」에 1호기 남은 정비 목록이 표로 서고 그 아래에 답안지 표가 서며, 실행 기록에 점검 스킬을 펼친 걸음이 있으면 됩니다. 뜻이 같으면 글이 조금 달라도 맞습니다.')),
        G.section('어긋나면 원인부터 묻기', [G.plan(
            '결과가 답안지와 다르면 손으로 고치지 않고, 무엇 때문인지부터 물어 그 자리만 고친다. 처음부터 같으면 이 단계는 건너뛴다.',
            ['결과와 답안지, 실행 기록이 결과 화면에 있다'],
            ['답안지 줄과 결과 줄, 실행 기록에서 본 걸음을 함께 붙여 원인부터 묻자. 고칠 곳이 스킬의 설명인지 · 스킬의 본문인지 · 지시인지 추천도 받자',
             '짚은 원인대로 고친 뒤 같은 명령으로 다시 돌리자',
             '고친 까닭이 이 현장의 기록에서만 통하는 것(적는 버릇 · 줄임말 같은)이면, 그 까닭을 점검 스킬의 「놓치기 쉬운 것」에 한 줄로 남겨 달라고 하자'])],
            asks=asks(A['08'], note="'…' 자리에 답안지 줄과 결과 줄, 실행 기록에서 본 걸음을 붙여 보냅니다."),
            recovery=[('python run.py inspect HYD-01', '다시 돌려 답안지와 같은 뜻이 되는지 봅니다.')], ai=1),
        G.section('3호기 점검 기록에 그대로 돌리기', [G.plan(
            '같은 에이전트에게 3호기 점검 기록 두 건을 맡겨, 스킬이 처음 보는 설비 기록에서도 제 일을 하는지 본다.',
            ['3호기 답안지는 스킬을 쓰기 전에 정해 두었다'],
            [RUN_MINE + '. ' + RESULT_F5, '답안지와 견주자. 엉뚱한 곳이 있으면 앞 단계처럼 원인을 묻고, 1호기 결과는 그대로 둔 채 그 자리만 고친다'], ai=False)],
            cmd='python run.py inspect HYD-03',
            check=ok('3호기 남은 정비 목록이 3호기 답안지와 같은 뜻이면 됩니다.')),
        G.section('정비팀 에이전트도 점검 스킬을 펼치는지 보기', [G.plan(
            '점검 스킬을 정비팀 쪽에 옮겨 적지 않은 채, 정비팀 에이전트에게 3호기 점검 기록을 맡긴다.',
            ['정비팀 에이전트는 같은 스킬 자리를 읽는다. 지시는 정비팀 일에 맞춰져 있다'],
            [RUN_MINE + '. ' + RESULT_F5, '정비팀 에이전트의 실행 기록에서 어느 스킬을 펼쳤는지, 결과에 미정 · 조건부와 조건 · 원문 줄이 붙었는지 보자', '3호기 답안지와 견주자. 다르면 앞 단계처럼 원인부터 묻고 그 자리만 고친다'], ai=False)],
            cmd='python run.py inspect HYD-03 --agent maintenance_team',
            check=ok('정비팀 에이전트도 점검 스킬을 펼쳤고, 결과가 3호기 답안지와 같은 뜻이면 됩니다. 점검 스킬을 한 군데서 고치면 두 에이전트가 함께 고친 판을 씁니다.')),
        G.closing(G.section('오늘 만든 것 묶기', [G.plan(
            '폴더를 다시 열어도 같은 결과가 나오는지 보고, 무엇을 왜 나눴는지 내 말로 되짚는다.',
            ['지시는 짧아졌고, 스킬 자리에 경보 스킬과 점검 스킬이 있다'],
            ['**파일 → 모두 저장(Save All)**을 누르고, 같은 폴더를 닫았다 다시 열어 아래 명령을 실행하자', G.KEEP], ai=False)],
            cmd='python run.py inspect HYD-01', check=ok('닫기 전과 같은 뜻의 결과가 나오면 됩니다.')),
            G.paragraph('**내 말로** 지시에 남긴 것과 스킬로 옮긴 것은 무엇이고 왜 그렇게 나눴는지, 에이전트가 무엇을 보고 맞는 스킬을 펼쳤는지, '
                        '정비팀 에이전트가 같은 스킬을 복사 없이 쓸 수 있었던 까닭을 말해 봅니다.')),
    ]


def skill_addon(folder, name):
    A = flow_asks('skill')[ADD]
    return [G.section('기한 지난 정비를 점검 스킬의 프로그램으로 계산하기', [G.plan(
        '아침 담당이 가장 먼저 보고 싶어 하는 것 — 기한이 이미 지난 정비와 며칠 지났는지 — 를 더한다. 날짜 계산은 점검 스킬 안의 작은 파이썬 프로그램이 맡게 한다.',
        [f'클래스룸에서 받은 실전반 덧붙임 ZIP(`{name}_실전반덧붙임.zip`)을 실습 ZIP을 풀었던 자리에 풀면, 랩 폴더에 아침 담당이 덧붙인 메모 한 장(`data/notes/followup_memo_overdue.md`)이 더해진다',
         '날짜 계산을 LLM이 글로 하면 실행마다 흔들릴 수 있다. 늘 같은 답이 나와야 하는 계산은 코드가 맡는다'],
        ['덧붙인 메모의 기준일로 1호기 답안지의 줄마다 기한이 지났는지와 며칠 지났는지를 파이썬으로 계산해 답안지에 더해 달라고 하자. 기한이 미정인 줄은 비운다',
         '그 계산을 점검 스킬 폴더에 작은 파이썬 프로그램으로 넣고, 본문에는 기한을 볼 때 그 프로그램을 돌려 결과를 쓰라고 적게 하자. 나머지 기준은 그대로', APPROVE,
         '1호기를 다시 맡기자. ' + RUN_MINE])],
        asks=asks(A), cmd='python run.py inspect HYD-01',
        check=ok('실행 기록에 점검 스킬을 펼친 걸음 뒤로 그 프로그램을 돌린 걸음이 있고, 기한이 지났는지 · 며칠 지났는지가 답안지와 같으면 됩니다. 여러 번 맡겨도 이 칸은 흔들리지 않습니다.'), ai=2)]


def mcp_steps(folder, name):
    A = flow_asks('mcp')
    open_ = opening(folder, name, [
        '`app/features/`에는 앞 랩을 마친 에이전트(강사가 만든 판 — 짧은 지시 · 도구 넷)와 정비팀 에이전트(`maintenance_team/`)가, `app/features/skills/`에는 경보 스킬과 점검 스킬이 그대로 있다',
        '랩 폴더 옆 `maintenance-system/`은 회사의 정비 시스템을 대신하는 폴더다. `inspections/`에 설비 셋의 넉 달치 점검 기록이 쌓여 있고, 정비팀이 운영하는 정비 요청 서버(`request_server.py`)와 정비 요청 표가 있다',
        f'`{SERVER_FILE}`는 점검 기록 서버의 골격이다. 서버가 약속대로 주고받는 부분은 미리 들어 있고, 서버가 어떤 도구를 내놓을지가 오늘 채울 자리다',
        '`app/features/inspection_expected.csv`에는 앞 랩에서 정한 점검 답안지가 채워져 있다. 뒤에서 에이전트의 결과와 견준다'],
        more_cmds=[('python run.py tools', '지금 에이전트가 받는 도구 목록이 뜹니다. 지금 도구는 모두 에이전트 안 함수(`app/features/tools.py`)와 스킬 자리에서 옵니다.')],
        before='아래 `python run.py load`와, 다른 터미널에 정비 요청 서버 띄우기(`python ../maintenance-system/request_server.py` — 아래 정비 요청 서버 단계)부터')
    return [
        open_,
        G.section('점검 기록 도구를 MCP 서버로 짓기', [G.plan(
            '정비 시스템의 점검 기록을 찾아 읽는 도구를, 에이전트 안이 아니라 점검 기록 서버에 짓는다. 그래야 정비팀 에이전트도 같은 서버로 기록에 닿는다.',
            ['서버 골격에는 아직 도구가 없다', '서버의 도구도 5회차 도구와 같은 꼴이다 — 함수 이름이 도구 이름, 설명 글이 LLM이 읽는 도구 설명', G.CODEX_PLACE],
            [G.NEW_CHAT, '설비를 넣으면 그 설비의 점검 기록을 날짜순으로 원문 그대로 돌려주는 도구를 부탁하자. 기간을 넣으면 그 사이만, 기록마다 점검한 날과 파일 이름, 원문은 줄 번호와 함께',
             '없는 설비거나 기록이 없으면 빈 결과가 아니라 없다고 돌려주게 하자', '설명은 처음 보는 LLM도 언제 쓸지 알게',
             '에이전트에 잇는 것은 서버를 확인한 뒤 뒤 단계에서 한다. 이번 부탁에서는 서버만 짓게 하자', G.BACKTICK, APPROVE])],
            asks=asks(A['03']),
            check=ok(f'`{SERVER_FILE}`에 도구 함수 하나와 그 설명이 생기면 됩니다.'), ai=1),
        G.section('서버가 닿는 범위 막기', [G.plan(
            '이 서버를 이으면 이 도구가 에이전트의 팔다리가 된다. 이 서버가 할 일은 점검 기록을 읽어 주는 것뿐이니, 점검 기록 폴더까지만 닿고 읽기만 하게 서버의 코드에 정해 둔다.',
            ['점검 기록 서버에 도구가 하나 있다'],
            ['점검 기록 폴더 밖은 읽지 못하게, 아무것도 바꾸지 못하게 막아 달라고 하자. 잇는 쪽이 알 수 있게 읽기 전용 표시도 붙이게 한다', APPROVE,
             '아래 첫 명령으로 서버가 내놓는 도구 목록을 띄워, 도구 이름과 넣을 값의 이름을 보자',
             f'둘째 명령의 `<도구 이름>` · `<넣을 값 이름>` 자리를 그 이름으로 바꿔 직접 불러 보자. 설비 자리에 넣은 `{OUTSIDE(name)}`은 점검 기록 폴더를 벗어나 랩 폴더의 아침 담당 메모를 가리키는 값이다'])],
            asks=asks(A['04']), cmd=f'python run.py server-tools {SERVER_FILE}',
            followup=[(f'python run.py call {SERVER_FILE} <도구 이름> <넣을 값 이름>={OUTSIDE(name)}',
                       '「돌려준 것」에 아침 담당 메모의 글이 없고, 서버가 그 값은 읽을 수 없다거나 그런 설비가 없다고 돌려주면 됩니다. 메모의 글이 결과로 나오면 아직 막히지 않은 것이니, 그 결과를 붙여 Codex에게 원인부터 묻습니다. '
                       '막은 것은 방금 넣은 서버의 코드이고, 읽기 전용 표시는 잇는 쪽에 알려 주는 안내일 뿐입니다.')],
            check=ok('도구 목록의 점검 기록 도구 아래 「서버가 붙인 표시」에 `readOnlyHint=true`가 보이면 됩니다. 이것이 읽기 전용 표시입니다.'), ai=1),
        G.section('앞에서 만든 에이전트를 이 서버에 잇기', [G.plan(
            '내 에이전트가 점검 기록 서버에 이어, 서버가 알려 주는 도구도 쓰게 한다.',
            ['서버는 지었지만 아직 어느 에이전트도 잇지 않았다'],
            ['정비팀 에이전트 말고 내 에이전트에, 지금 있는 도구들은 그대로 두고 서버만 이어 달라고 하자. 폴더에 에이전트가 둘이라 어느 쪽인지 말해 줘야 한다', APPROVE,
             '다 되면 도구 목록을 다시 띄우자', '에이전트 설정(`agent.json`)과 `tools.py`를 열어 보자. 정비 시스템을 여는 코드가 있나, 무엇이 더해졌나?'])],
            asks=asks(A['05']), cmd='python run.py tools',
            check=ok('목록 맨 위에 점검 기록 서버를 이었다는 줄이 서고, 점검 기록 도구가 새로 보이며 그 줄 오른쪽에 「에이전트 안 도구」 대신 점검 기록 서버의 이름이 붙으면 됩니다. 에이전트 쪽에 더해진 것은 설정의 서버 한 줄뿐입니다.'), ai=1),
        G.section('점검 스킬이 기록을 스스로 찾게 고치고 돌리기', [G.plan(
            '점검 스킬이 기록을 건네받지 않아도, 설비만 받으면 점검 기록 도구로 기록을 찾아 가장 최근 두 건을 이어 보게 한다.',
            ['점검 스킬은 지금 기록 두 건을 건네받아야 일한다'],
            ['스킬의 차례만 고쳐 달라고 하자. 나머지 기준은 그대로', APPROVE,
             '아래 명령으로 1호기 일을 글로 맡기자. ' + RUN_MINE + '. ' + RESULT_F5, '결과를 앞 랩의 1호기 답안지와 견주고, 실행 기록에서 스킬을 펼친 뒤 서버의 도구를 부른 걸음을 보자'])],
            asks=asks(A['06']), cmd=f'python run.py ask "{TASK_1}"',
            check=ok('실행 기록에 점검 스킬을 펼친 걸음과 점검 기록 도구를 부른 걸음이 있고, 남은 정비 목록이 답안지와 같은 뜻이면 됩니다. 다르면 앞 랩에서처럼 원인부터 묻습니다.'), ai=1),
        G.section('서버를 띄우지 않고 돌려 보기', [G.plan(
            '서버에 닿지 못할 때 에이전트가 어떻게 하는지 본다. 파일은 그대로 두고, 이번 실행에서만 점검 기록 서버를 띄우지 않는다.',
            ['`--without-server` 뒤에는 에이전트 설정(`agent.json`)의 서버 목록에 적힌 점검 기록 서버의 이름을 넣는다'],
            ['아래 명령의 `<서버 이름>` 자리를 바꿔 실행하자. ' + RESULT_F5, '에이전트가 기록이 없다고 읽거나 지어냈나, 확인하지 못했다고 적었나? 실행 기록에 어느 서버에 닿지 못했는지가 남았나?'], ai=False)],
            cmd=f'python run.py ask "{TASK_1}" --without-server <서버 이름>',
            check=ok('결과 화면 맨 위에 쓸 수 없던 서버가 있었다는 안내가 서고, 에이전트가 점검 기록을 확인하지 못했다고 적으면 됩니다.')),
        G.section('정비팀 에이전트도 같은 서버에 잇기', [G.plan(
            '정비팀 에이전트도 점검 기록 서버에 잇는다. 이 에이전트에는 기록을 읽는 도구가 없으니, 닿는 길은 서버뿐이다.',
            ['정비팀 에이전트의 설정은 `app/features/maintenance_team/agent.json`이다'],
            ['서버 코드는 손대지 말고 정비팀 에이전트 설정에만 더해 달라고 하자', APPROVE,
             '더해진 한 줄이 무엇을 띄우고 그 파일이 어디 있는지 읽어 보자', '아래 명령으로 정비팀 에이전트에게 3호기 일을 맡기자. ' + RUN_MINE])],
            asks=asks(A['08']), cmd=f'python run.py ask "{TASK_TEAM}" --agent maintenance_team',
            check=ok('정비팀 에이전트가 점검 기록 서버의 도구로 3호기 기록을 찾아 남은 일을 모으면 됩니다. 서버 코드는 그대로이고 정비팀 에이전트 설정에 한 줄이 더해졌을 뿐입니다.'), ai=1),
        G.section('정비 요청 서버의 도구 목록 읽고 읽기 도구만 잇기', [G.plan(
            '정비팀이 운영하는 정비 요청 서버를 내 에이전트에 잇는다. 남이 운영하는 서버라 도구 목록부터 읽어 보고, 정비 요청 등록처럼 한 번 하면 되돌릴 수 없는 도구는 빼고 잇는다.',
            ['회사에서는 정비팀 컴퓨터에 늘 켜져 있는 서버다. 이 실습에서는 아래 첫 명령으로 내 PC에 대신 띄운다',
             '띄운 터미널은 켜 둔 채로 두고, 터미널 칸 오른쪽 위 **+**로 새 터미널을 하나 더 열어 나머지 명령을 친다'],
            ['아래 첫 명령으로 서버를 띄우고, 새 터미널에서 둘째 명령으로 이 서버가 내놓는 도구 목록을 띄우자',
             '그 목록을 보고 도구마다 무엇을 하는지, 읽기만 하는지 무언가를 바꾸는지, 설명에 엉뚱한 지시가 섞였는지 Codex에게 물어보자. 아직 잇지는 않는다',
             '내 에이전트에만, 읽기 도구만 쓰게 하고 정비 요청을 등록하는 도구는 목록에 들어오지 않게 이어 달라고 하자', APPROVE, '다 되면 내 에이전트의 도구 목록을 다시 띄우자'])],
            lead=G.commands([('python ../maintenance-system/request_server.py', ok(f'첫 터미널에 서버가 `{REQUESTS_URL}`에서 기다린다는 줄이 나오면 그 터미널은 그대로 둡니다.')),
                             (f'python run.py server-tools {REQUESTS_URL}', ok('새 터미널에서 칩니다. 정비 요청을 읽는 도구와 정비 요청을 등록하는 도구가 보입니다.'))]),
            asks=asks(A['09']), cmd='python run.py tools',
            check=ok('맨 위 정비 요청 서버 줄에 「서버가 내놓은 2개 가운데 허용 목록의 것만」이 붙고, 목록에는 정비 요청 읽기 도구만 그 서버 이름과 함께 들어오며 등록 도구는 없으면 됩니다.'), ai=2),
        G.section('두 서버를 한 일에 함께 쓰기', [G.plan(
            '남은 정비마다 이미 정비 요청이 걸렸는지를 함께 적게 한다. 답안지부터 넓히고, 점검 스킬에 한 걸음을 더한다.',
            ['정비 요청 서버가 첫 터미널에 켜져 있다', '정비 요청을 실제로 거는 일은 아침 담당의 몫이다',
             f'정비 요청 서버의 도구도 `python run.py call`로 직접 불러 볼 수 있다 — 서버 파일 자리에 그 주소(`{REQUESTS_URL}`)를 넣는다'],
            ['먼저 정비 요청 서버로 1호기 정비 요청을 읽어, 1호기 답안지의 줄마다 이미 걸린 요청이 있는지 더해 달라고 하자',
             '그다음 점검 스킬에 정비 요청을 확인해 같이 적는 걸음을 더해 달라고 하자. 나머지 기준은 그대로', APPROVE,
             '1호기를 다시 맡기자. ' + RUN_MINE])],
            asks=asks(A['10']), cmd=f'python run.py ask "{TASK_1}"',
            check=ok('실행 기록에 점검 스킬을 펼친 걸음, 점검 기록 서버의 도구와 정비 요청 서버의 도구를 부른 걸음이 있고, 남은 정비마다 이미 걸린 요청이 있는지가 답안지와 같으면 됩니다.'), ai=2),
        G.closing(G.section('두 실습에서 키운 에이전트 묶기', [G.plan(
            '무엇을 어디에 두었고 왜 그렇게 했는지 내 말로 되짚는다.',
            ['지시 · 스킬 · 에이전트 안 도구 · 두 서버의 도구를 모두 썼다'],
            ['첫 터미널에서 **Ctrl+C**로 정비 요청 서버를 끄자', '**파일 → 모두 저장(Save All)**을 누르자', G.KEEP], ai=False)]),
            G.paragraph('**내 말로** 점검 기록 도구를 에이전트 안이 아니라 서버로 지은 까닭, 서버 코드에서 막은 것과 읽기 전용 표시의 차이, 정비팀 에이전트를 잇는 데 바뀐 곳, '
                        '정비 요청 서버에서 등록 도구를 뺀 자리와 그 까닭을 말해 봅니다.')),
    ]


def mcp_addon(folder, name):
    A = flow_asks('mcp')[ADD]
    return [
        G.section('그래프 도구도 지식 그래프 서버로 옮기기', [G.plan(
            '에이전트 안에 남은 그래프 읽기 도구를 같은 방법으로 지식 그래프 서버로 옮긴다. 옮겨도 내 에이전트가 하는 일은 같은지 본다.',
            ['이 단계는 따로 받을 자료가 없다. 앞 단계까지 마친 같은 폴더에서 이어 간다', '그래프 읽기 도구는 지금 `app/features/tools.py`에 있다',
             '앞 단계 끝에서 정비 요청 서버를 껐다면 아래 첫 명령으로 다시 띄운다. 내 에이전트 설정에 이어져 있어, 꺼져 있으면 결과 화면 맨 위에 쓸 수 없던 서버가 있었다는 안내가 선다'],
            ['도구 함수와 설명은 그대로 두고 지식 그래프 서버로 옮겨, 에이전트는 서버에서 받아 쓰게 해 달라고 하자', APPROVE,
             '경보 하나를 다시 돌리고 도구 목록을 띄우자. ' + RUN_MINE])],
            lead=G.commands([('python ../maintenance-system/request_server.py', ok(f'첫 터미널에 서버가 `{REQUESTS_URL}`에서 기다린다는 줄이 나오면 그 터미널은 그대로 두고, 새 터미널에서 이어 갑니다.'))]),
            asks=asks(A[:1]), cmd='python run.py agent 1',
            followup=[('python run.py tools', '그래프 도구 줄에 지식 그래프 서버 표시가 붙으면 됩니다.')],
            check=ok('경보 1의 결과가 경보 답안지와 같은 뜻이면 됩니다. 내 에이전트에게는 도구가 에이전트 안에 있든 서버에 있든 하는 일이 같습니다.'), ai=1),
        G.section('정비팀 에이전트도 지식 그래프 서버에 잇기', [G.plan(
            '정비팀 에이전트를 방금 만든 지식 그래프 서버에 이어, 그래프가 있어야 답할 수 있는 일을 맡긴다.',
            ['정비팀 에이전트에는 그래프를 읽는 도구가 없다', '정비팀 에이전트의 설정은 `app/features/maintenance_team/agent.json`이다'],
            ['서버 코드는 손대지 말고 정비팀 에이전트 설정에만 더해 달라고 하자', APPROVE,
             '아래 명령으로 정비팀 에이전트에게 부품을 찾는 일을 맡기자. ' + RUN_MINE + '. ' + RESULT_F5,
             '정비팀 에이전트의 실행 기록에서 어느 서버의 도구를 불렀는지 보자'])],
            asks=asks(A[1:]), cmd=f'python run.py ask "{TASK_GRAPH}" --agent maintenance_team',
            check=ok('정비팀 에이전트의 실행 기록에 지식 그래프 서버의 도구를 부른 걸음이 있고, 3호기 커플링에 쓰는 부품과 같은 부품을 쓰는 설비들이 나오면 됩니다. '
                     f'그래프에서 {PART_GRAPH}를 쓰는 설비는 {" · ".join(part_users(folder, PART_GRAPH))}입니다 — 3호기 밖의 설비가 답에 빠짐없이 나오는지 견줍니다. '
                     '정비팀 에이전트 설정에 서버 한 줄이 더해졌을 뿐인데, 원래 없던 그래프 읽기를 하게 됐습니다.'), ai=1),
    ]


PURPOSE = {
    'skill': ('5회차에 만든 에이전트는 밤에 온 쿨러 성능 저하 경보를 받아 원인과 할 일을 추천해 아침 담당에게 넘깁니다. 오늘 이 에이전트에게 일이 하나 더 옵니다 — 점검 기록 두 건을 이어 보고 아직 남은 정비를 추려 넘기는 일입니다. '
              '지시에 덧붙이지 않고, 경보 방법을 스킬로 떼어 낸 뒤 새 일의 방법을 점검 스킬로 써서 에이전트가 맞는 일에 맞는 스킬을 펼치게 만듭니다. 끝에는 정비팀 에이전트도 같은 점검 스킬을 펼쳐 쓰는지 봅니다.'),
    'mcp': ('앞 랩의 에이전트는 점검 기록을 건네받아야만 일합니다. 오늘은 정비 시스템의 점검 기록에 닿는 도구를 MCP 서버(점검 기록 서버)로 짓고, 닿는 범위를 막은 뒤 내 에이전트와 정비팀 에이전트에 잇습니다. '
            '끝에는 정비팀이 운영하는 정비 요청 서버를 도구 목록부터 읽고 읽기 도구만 허용해 이어, 두 서버를 한 일에 함께 씁니다.'),
}
HOW = ' 단계마다 목표와 상황을 보고 Codex에게 내 말로 부탁하고, 막히면 「정답 보기」의 부탁을 앞 단계에서 확인한 내용에 이어 보냅니다.'
ADDON_PURPOSE = {
    'skill': '실전반은 남은 정비 목록에 기한이 지났는지와 며칠 지났는지를 더하고, 그 날짜 계산을 점검 스킬 안의 프로그램이 맡게 합니다.',
    'mcp': '실전반은 에이전트 안에 남은 그래프 읽기 도구도 지식 그래프 서버로 옮기고, 정비팀 에이전트도 그 서버에 이어 그래프가 있어야 답할 수 있는 일을 맡깁니다.',
}
STEPS = {'skill': (skill_steps, skill_addon), 'mcp': (mcp_steps, mcp_addon)}


def guide(key, folder, title):
    """랩 가이드 → (단계 목록, HTML)."""
    folder = Path(folder)
    steps = STEPS[key][0](folder, folder.name)
    return steps, G.render(title, PURPOSE[key] + HOW, steps)


def addon_guide(key, folder, title):
    """실전반 덧붙임 가이드 → (단계 목록, 첫 절 번호, HTML) — 실습 가이드의 마지막 절 다음 번호부터 센다(lab_frame.step_page start)."""
    folder = Path(folder)
    start = len(STEPS[key][0](folder, folder.name)) + 1
    steps = STEPS[key][1](folder, folder.name)
    html_text = F.step_page(f'{title} — 실전반 덧붙임', F.inline(ADDON_PURPOSE[key] + HOW), [(s['name'], s['body']) for s in steps], start=start)
    return steps, start, html_text


LEAKS = ('reference', '강사 참조', '재생', '캐시', '중계', '시험', '해피패스')


def checks(html_text, steps, commands, start=1):
    """절 머리 = 단계 이름, Codex와 짓는 단계에 정답 보기, 명령 = run.py의 명령, 학생 글에 만드는 쪽의 말이 없다."""
    bad = []
    heads = [_html.unescape(h) for h in re.findall(r'<section id="s\d+"><h2>\d\d ([^<]+)</h2>', html_text)]
    if heads != [s['name'] for s in steps]:
        bad.append(f'가이드 절 {heads} ≠ 단계 {[s["name"] for s in steps]}')
    for i, s in enumerate(steps, start):
        found = re.search(rf'<section id="s{i}">.*?</section>', html_text, re.S)
        if not found:
            bad.append(f'{i}절이 없음')
            continue
        sec = found.group()
        if s['ai'] and '<details class="answer">' not in sec:
            bad.append(f'{i}단계 「{s["name"]}」: Codex와 짓는 단계인데 정답 보기가 없음')
        for cmd in re.findall(r'python run\.py ([a-z-]+)', _html.unescape(re.sub(r'<[^>]+>', ' ', sec))):
            if cmd not in commands:
                bad.append(f'{i}단계 「{s["name"]}」: run.py에 없는 명령 {cmd}')
    text = _html.unescape(re.sub(r'<[^>]+>', ' ', html_text))
    bad += [f'가이드 글에 「{w}」' for w in LEAKS if w in text]
    return bad
