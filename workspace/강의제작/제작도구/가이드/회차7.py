"""7회차 가이드가 함께 쓰는 글과 그림. 틀은 수업가이드.py이고, 새 대화 여는 법과 사진 놓는 법은 회차4.py · 회차5.py의 것을 그대로 쓴다.
부탁 글과 명령은 실습 흐름(구성/통합반/07회차/실습흐름.md)과 랩에서 읽어 온다(실습시작/session7_lab_guides.py) — 영상 · 랩과 한 글이다."""
from 회차5 import *      # 수업가이드 · 회차4의 것도 함께 온다
import session7_lab_guides as S7

WORD, PPT, HWP, EXCEL = '워드', '파워포인트', '한글', '엑셀'

# ───────────── 7-4 · 7-5 문서 스킬 ─────────────
DOC = 'document-skill-lab'
DOC_ASK = S7.named('skill')[1]                              # {흐름 단계: [부탁 글 …]}
PUT = S7.PUT                                                # 넣기 명령
REVEAL = '[파일 탐색기에 표시(Reveal in File Explorer)]'
# 문서 스킬에 일을 맡기면 Codex가 명령을 스스로 돌린다 — 허락을 물으면 맨 먼저 나오는 것이 스킬을 읽는 명령이다
DOC_WAIT = '1분에서 4분쯤 걸려요. 일하는 동안에는 입력칸 오른쪽 단추가 네모이고, 다 끝나면 화살표로 돌아옵니다. 중간에 명령을 실행해도 되는지 물으면, 스킬이나 `data`의 자료를 읽거나 이 폴더에 파일을 만드는 명령인지 보고 [한 번만 허용(Allow once)]을 누르세요.'
SHORT_ASK = '한마디면 됩니다. 먼저 내 말로 적어 보고, 막히면 정답 보기의 글을 복사해서 보내세요.'
AGAIN = note('숫자가 보고서와 다르면 어느 숫자가 다른지 알려 주고 고쳐 달라고 하세요.', '일하는 동안 `make-document`가 들어간 줄이 한 번도 안 나왔고 모양도 사진과 영 다르면, 새 대화를 열어서 “make-document 스킬로 다시 만들어 줘”라고 해 보세요.')
VIEWER = 'https://www.hancom.com/product/office/officeViewer'      # 한컴오피스 뷰어 — 개인은 무료, 한글(hwpx) · 워드 · 파워포인트 · 엑셀을 연다(공식 페이지 2026-12-25 확인)
PANEL = (1340, 200, 1920, 424)      # 오른쪽 Codex 칸에서 답이 선 자리


def menu_map():
    """데스크톱 VS Code에서 파일을 오른쪽 단추로 눌렀을 때의 메뉴 — 웹 VS Code로 찍은 사진에는 이 메뉴가 없어 모양만 그린다."""
    row = lambda i, t, on=False: (f'<rect x="352" y="{16 + 38 * i}" width="420" height="36" rx="6" fill="#2458a8"/>' if on else '') + words(372, 40 + 38 * i, t, 15.5, on, '#ffffff' if on else '#333c48', 'start')
    return art(900, 222, '왼쪽 탐색기에서 파일을 마우스 오른쪽 단추로 누르면 나오는 메뉴에서 파일 탐색기에 표시를 고르는 그림',
               '<rect x="8" y="62" width="270" height="44" rx="6" fill="#e8eef8" stroke="#9fb4da" stroke-width="1.5"/>', words(28, 90, 'weekly_report.docx', 16.5, True, '#141b26', 'start'),
               words(143, 132, '마우스 오른쪽 단추', 14, False, '#5d6876'), arrow(278, 84, 336, 84),
               '<rect x="340" y="6" width="444" height="210" rx="10" fill="#ffffff" stroke="#b9c3d0" stroke-width="1.5"/>',
               row(0, '측면에서 열기(Open to the Side)'), row(1, '연결 프로그램...(Open With...)'), row(2, '파일 탐색기에 표시(Reveal in File Explorer)', True), row(3, '통합 터미널에서 열기(Open in Integrated Terminal)'), row(4, '...'))


def skill_map():
    """내용은 Codex가 쓰고 모양은 스킬의 코드가 그린다 — SKILL.md 본문 첫 줄이 정한 역할 나눔."""
    return art(900, 236, '내가 한마디로 부탁하면 Codex가 스킬의 틀을 보고 내용을 쓰고, 스킬의 코드가 정해 둔 색과 글자 크기로 문서 파일을 그리는 그림',
               box(8, 86, 150, 62, '내 부탁', '한마디'), arrow(158, 117, 222, 117),
               box(226, 86, 220, 62, 'Codex', '무슨 말을 쓸지 정해요'), arrow(446, 117, 510, 117),
               box(514, 86, 190, 62, '스킬의 코드', '모양을 그려요', **NEW_BOX), arrow(704, 117, 762, 117), box(766, 86, 126, 62, '문서 파일', '늘 같은 모양'),
               box(226, 6, 220, 46, '틀', '무엇을 어떤 순서로', **NEW_BOX), arrow(336, 52, 336, 82), box(514, 6, 190, 46, '디자인', '색 · 글꼴 · 글자 크기', **NEW_BOX), arrow(609, 52, 609, 82),
               arrow(570, 148, 570, 192, head=False), arrow(570, 192, 336, 192, head=False), arrow(336, 192, 336, 152), words(453, 216, '글이 자리에 안 들어가면 어디를 고칠지 알려 줘요', 14, False, '#5d6876'))


NEW_BOX = dict(fill='#fdf3dc', edge='#dba63a')              # 스킬에 들어 있는 것


def open_doc(g, shot):
    """받은 실습자료 폴더(document-skill-lab)를 처음 여는 단계. 이 랩에는 app · run.py가 없어 회차4.py의 open_step과 볼 것이 다르다."""
    g.step('실습 폴더 열기',
           [f'문서로 만들 자료와 이번에 쓸 스킬은 `{DOC}` 폴더에 다 들어 있어요. 이 폴더를 VS Code로 열면 왼쪽에서 파일을 고르고, 아래 터미널에 명령을 치고, 오른쪽 Codex에게 부탁하는 일을 한 화면에서 할 수 있습니다.',
            f'압축을 풀면 폴더가 두 겹으로 나와요. 안쪽에 있는 `{DOC}`을 열어야 합니다. 바깥 폴더를 열면 뒤에서 치는 명령이 실행되지 않아요.',
            '처음 여는 폴더는 VS Code가 제한 모드로 엽니다. 안에 든 코드가 함부로 실행되지 않게 막아 두는 거예요. 이 상태에서는 Codex도 쓸 수 없어서, 클래스룸에서 받은 폴더가 맞으면 풀어 줍니다.'],
           [unzip(g, DOC, zip_box=(226, 248, 526, 279), inner_box=(226, 211, 388, 243)), open_folder(g),
            ('폴더를 고르는 창', f'방금 압축을 푼 폴더로 들어가고, 그 안의 `{DOC}` 폴더로 한 번 더 들어가세요. `data`와 `make-document`가 보이면 [폴더 선택(Select Folder)]을 누르세요.',
             '다른 곳이 열렸으면 왼쪽 목록에서 다운로드를 누르고 찾아가면 됩니다.',
             g.full('2-4/176', '안쪽 폴더까지 들어간 화면. 2-4에서 찍은 사진이라 폴더 이름과 그 안에 보이는 것이 이번과 달라요.', [(230, 210, 310, 282), (668, 535, 804, 570)])),
            trust(g, '맨 위 줄의 Manage를 누르면 가운데에 Trust가 나옵니다. 이것도 2-4에서 찍은 화면이에요.')],
           [g.full(shot, f'{DOC} 폴더를 연 VS Code. 왼쪽이 탐색기, 오른쪽이 Codex예요.', [(54, 98, 196, 146)], number=False),
            f'왼쪽 탐색기에 `data`와 `make-document`가 보이면 제대로 연 거예요. `{DOC}` 폴더 하나만 보이면 바깥 폴더를 연 거예요. 폴더 열기를 다시 눌러서 안쪽 폴더를 고르세요.',
            '`data`에는 문서로 만들 자료가 들어 있고, `make-document`가 이번에 받은 스킬입니다.'])
