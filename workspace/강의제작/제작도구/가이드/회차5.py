"""5회차 실습 가이드(포털 5-2 · 5-5, VS Code 5-3 · 5-6)가 함께 쓰는 글. 틀은 수업가이드.py이고, 4회차와 같은 단계(폴더 열기 · 키 넣기 · Docker · 새 대화)는 회차4.py의 것을 그대로 쓴다.
부탁 글은 흐름 정본(구성/통합반/05회차/실습흐름.md), 쿼리와 명령은 랩 생성기(실습시작/session5_lab_guides.py)에서 읽어 온다 — 영상 · 랩과 한 글이다. 포털에 보내는 질문도 흐름 정본의 글이다."""
import json

from 회차4 import *      # 수업가이드의 것도 함께 온다
import session5_lab_guides as G5


def wait(일='자료를 읽거나 `app` 안의 파일을 고치는 일'):
    return (f'일하는 동안에는 입력칸 오른쪽 단추가 네모이고, 다 끝나면 화살표로 돌아옵니다. 중간에 승인을 묻는 창이 뜨면 {일}인지 보고 [Allow once]를 누르세요. '
            '`python run.py`를 대신 실행하려고 하면 [Deny]를 누르고, 내 터미널에서 실행합니다.')


CODEX_RUN = note('Codex가 도구를 실행해 보지 못했다고 답해도 괜찮아요. 실행은 내 터미널에서 합니다.', '뒤에서 명령을 실행하다가 오류가 나오면, 화면에 나온 글을 그대로 복사해서 Codex에게 고쳐 달라고 하세요.')
WRAP = '줄이 길어서 오른쪽 끝이 안 보이면 Alt와 Z를 같이 누르세요. 긴 줄이 한 화면에 들어오게 접힙니다.'
STAY = note('이 창은 닫지 마세요. 앞으로 명령을 실행할 때마다 여기서 F5를 눌러 새 결과를 봅니다. 닫았으면 Windows 파일 탐색기에서 실습 폴더 안의 `output` 폴더로 들어가 `result.html`을 두 번 누르세요. 다시 열립니다.')
NOT_DOCKER = '‘Docker Desktop이 켜져 있지 않습니다’라고 나오면 Docker Desktop이 다 켜진 다음 같은 명령을 한 번 더 실행하세요.'


def finished(no, folder):
    """키가 없는 학생이 완성본으로 옮기는 안내 — 에이전트를 처음 움직이는 단계에 둔다."""
    return note(f'키가 없으면 여기서부터 완성본으로 합니다. 클래스룸 {no}에서 받은 완성본을 실습자료와 다른 자리에 풀고, 그 안의 `{folder}` 폴더를 VS Code로 여세요. 폴더 이름이 같아서 헷갈리기 쉬우니까 쓰던 VS Code 창은 닫아 둡니다. 새 터미널을 열고 `python run.py load`를 한 번 실행한 다음 따라오세요.',
                '완성본에서는 터미널의 경보 줄에 ‘LLM’ 대신 ‘LLM의 답 기록’이라고 나와요. 강사가 미리 받아 둔 LLM의 답을 다시 보여 주는 겁니다. ‘답 기록에 없어 멈춥니다’라고 나오면 완성본을 새 폴더에 다시 풀고 `python run.py load`부터 하세요.')


# ───────────── 포털 두 편(5-2 · 5-5) — 자리는 다른 회차 포털 가이드처럼 「포털」 뒤에 그 화면의 이름을 붙여 부른다 ─────────────
MENU, ASKING, AGENT, SIM, CASE, POP = '포털 왼쪽 메뉴', '포털 질문하기', '포털 에이전트 · 스킬', '포털 결함 시뮬레이션', '포털 처리 건', '포털 처리 건에 열린 창'
OLD = '4-3 가이드의 맨 앞에 나온 대로 새 판을 받으세요.'
HOW_ON = '포털을 어떻게 켜는지 생각나지 않으면 1-4 가이드의 맨 끝을 보세요.'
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
