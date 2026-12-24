"""5회차 실습 가이드(포털 5-2 · 5-5, VS Code 5-3 · 5-6)가 함께 쓰는 글. 틀은 수업가이드.py이고, 4회차와 같은 단계(폴더 열기 · 키 넣기 · Docker · 새 대화)는 회차4.py의 것을 그대로 쓴다.
부탁 글은 흐름 정본(구성/통합반/05회차/실습흐름.md), 쿼리와 명령은 랩 생성기(실습시작/session5_lab_guides.py)에서 읽어 온다 — 영상 · 랩과 한 글이다. 포털에 보내는 질문도 흐름 정본의 글이다."""
import json

from 회차4 import *      # 수업가이드의 것도 함께 온다
import session5_lab_guides as G5


# 탐색기 사진의 상자가 끝나는 자리(회차4.py WINDOWS와 같은 꼴) — (압축 파일 이름, 실전반 압축 파일 이름, 안쪽 폴더 이름)
WINDOWS.update({'cause-agent-lab': (568, 628, 374), 'handover-agent-lab': (538, 598, 400)})


def wait(일='자료를 읽거나 `app` 안의 파일을 고치는 일'):
    return (f'일하는 동안에는 입력칸 오른쪽 단추가 네모이고, 다 끝나면 화살표로 돌아옵니다. 중간에 승인을 묻는 창이 뜨면 {일}인지 보고 [Allow once]를 누르세요. '
            '`python run.py`를 대신 실행하려고 하면 [Deny]를 누르고, 내 터미널에서 실행합니다.')


def seen(g, name, crop, cap, near, boxes=(), number=True):
    """전체 화면에서 어디를 볼지 상자로 짚고, 바로 아래에 그 자리를 글자가 읽히게 크게 — 번호 상자는 크게 본 쪽에 둔다."""
    x1, y1, x2, y2 = crop
    return g.full(name, cap, [(x1 + 4, y1 + 4, x2 - 4, y2 - 4)], number=False) + g.zoom(name, crop, near, boxes, number)


def agent_map(say, alarm, tools, done, small=''):
    """에이전트가 도는 모습 — LLM이 도구를 고르고, 실행하는 부분이 돌려준 결과를 읽고 또 고른다. tools = (도구 이름, 읽는 자료, 이번에 새로 붙이거나 고치는 것인가)."""
    new = dict(fill='#fdf3dc', edge='#dba63a'); store = dict(fill='#ffffff', edge='#c3ccd8'); mid = 140 + (58 * (len(tools) - 1) + 46) / 2; run, foot = mid - 30, 140 + 58 * len(tools) + 4
    right = ''.join(arrow(482, mid, 556, 163 + 58 * i) + box(560, 140 + 58 * i, 132, 46, name, **(new if fresh else {})) + arrow(692, 163 + 58 * i, 742, 163 + 58 * i) + box(746, 140 + 58 * i, 146, 46, data, **store)
                    for i, (name, data, fresh) in enumerate(tools))
    return art(900, foot + (26 if small else 0), say,
               f'<rect x="178" y="8" width="326" height="{foot - 16}" rx="12" fill="#f6f9fe" stroke="#cbd6ea" stroke-width="1.5"/>', words(200, 34, '에이전트', 16.5, True, '#1d3f86', 'start'),
               box(8, 36, 134, 52, '지시', '어떻게 일할지'), arrow(142, 66, 196, 72), box(8, 100, 134, 52, '경보', alarm), arrow(142, 126, 196, 90),
               box(200, 48, 282, 60, 'LLM', '결과를 읽고 다음 할 일을 정해요'), box(200, run, 282, 60, '실행하는 부분', '도구를 실행하고 결과를 돌려줘요'),
               arrow(236, 108, 236, run), words(248, (108 + run) / 2 + 5, '‘이 도구를 써 줘’', 14, True, at='start'), arrow(424, run, 424, 108), words(436, (108 + run) / 2 + 5, '결과', 14, True, at='start'),
               arrow(482, 78, 632, 78), words(572, 67, '더 쓸 도구가 없으면', 14, True), box(636, 48, 256, 60, *done), right, words(560, foot + 14, small, 14, False, '#8a6414', 'start') if small else '')


CODEX_RUN = note('Codex가 도구를 실행해 보지 못했다고 답해도 괜찮아요. 실행은 내 터미널에서 합니다.', '뒤에서 명령이 오류를 내고 멈추면, 화면에 나온 글을 그대로 복사해서 Codex에게 고쳐 달라고 하세요.')
WRAP = '줄이 길어서 오른쪽 끝이 안 보이면 Alt와 Z를 같이 누르세요. 긴 줄이 한 화면에 들어오게 접힙니다.'
STAY = note('이 창은 닫지 마세요. 앞으로 명령을 실행할 때마다 여기서 F5를 눌러 새 결과를 봅니다. 닫았으면 Windows 파일 탐색기에서 실습 폴더 안의 `output` 폴더로 들어가 `result.html`을 두 번 누르세요. 다시 열립니다.')
NOT_DOCKER = '‘Docker Desktop이 켜져 있지 않습니다’라고 나오면 Docker Desktop이 다 켜진 다음 같은 명령을 한 번 더 실행하세요.'


ALREADY = note('완성본으로 하고 있으면 이미 다 들어 있어요. 부탁은 보내지 말고 파일만 열어 보세요. 부탁을 보내서 내용이 바뀌면 미리 받아 둔 답과 맞지 않아서 뒤의 명령이 멈춥니다.')


def finished(no, folder, more=''):
    """키가 없는 학생이 완성본으로 옮기는 안내 — 에이전트를 처음 움직이는 단계에 둔다."""
    return note(f'키가 없으면 여기서부터 완성본으로 합니다. 클래스룸 {no}에서 받은 완성본을 실습자료와 다른 자리에 풀고, 그 안의 `{folder}` 폴더를 VS Code로 여세요. 폴더 이름이 같아서 헷갈리기 쉬우니까 쓰던 VS Code 창은 닫아 둡니다. 맨 위에 제한 모드라고 나오면 1번처럼 풀고, 새 터미널을 열어서 `python run.py load`를 한 번 실행한 다음 따라오세요.' + more,
                '완성본에서는 터미널의 경보 줄에 ‘LLM’ 대신 ‘LLM의 답 기록’이라고 나와요. 강사가 미리 받아 둔 LLM의 답을 다시 보여 주는 겁니다. ‘답 기록에 없어 멈춥니다’라고 나오면 완성본을 새 폴더에 다시 풀고 `python run.py load`부터 하세요.')


# ───────────── 포털 두 편(5-2 · 5-5) — 자리는 다른 회차 포털 가이드처럼 「포털」 뒤에 그 화면의 이름을 붙여 부른다 ─────────────
MENU, ASKING, AGENT, SIM, CASE, POP = '포털 왼쪽 메뉴', '포털 질문하기', '포털 에이전트 · 스킬', '포털 결함 시뮬레이션', '포털 처리 건', '포털 처리 건에 열린 창'
WEB = 'https://uengine-oss.github.io/hyd-iot-edu/'
OLD = f'[4-3 가이드의 2번]({WEB}4-3#s2) ‘새 판을 받아서 다시 켜기’를 한 번 더 하세요. 4-3의 1번에는 ‘설비 대장’이 보이면 2번을 건너뛰라고 되어 있지만, 이번에는 보여도 2번을 하세요.'      # 5회차에서 받을 판은 4-3에서 받은 판보다 새것이라, 4-3의 가르는 법으로는 새 판인 줄 안다
HOW_ON = f'포털을 어떻게 켜는지 생각나지 않으면 [1-4 가이드]({WEB}1-4)의 맨 끝을 보세요.'
READY = '1-4에서 설치한 HYD 포털이 필요해요. 포털을 켜고 홈 화면을 열어 두세요. 왼쪽 메뉴의 ‘처리 건’ 옆에 숫자가 없으면 바로 시작하면 됩니다. 사진은 누르면 크게 볼 수 있습니다.'
LEFT_CASE = '‘처리 건’ 옆에 숫자가 있으면 전에 하던 처리 건이 남아 있는 거예요. [처리 건]을 열고, 남은 카드를 승인하거나 반려해서 끝낸 다음 시작하세요.'


def questions(no, cue):
    """포털 실습(5-2 · 5-5)에서 보내는 질문들. 흐름 정본의 그 절에서 읽고, 녹화 큐가 있으면(웹을 짓는 서버는 촬영 폴더를 받지 않는다) 그 큐가 친 글과 같은지 본다 — AI 키가 없는 포털은 녹화와 같은 질문에만 답한다."""
    asked = [x for xs in G5.flow_asks(no).values() for x in xs]; f = HERE.parent / '촬영/포털' / cue
    if not asked:
        raise SystemExit(f'{G5.FLOW.name}: {G5.SECTIONS[no]} 절에 보내는 질문이 없다')
    if f.is_file() and (typed := [op[1] for c in json.loads(f.read_text(encoding='utf-8'))['cues'] for op in c['ops'] if op[0] == 'type']) != asked:
        raise SystemExit(f'{cue}: 녹화 큐가 친 질문이 흐름과 다르다 — {typed} / {asked}')
    return asked
