"""4회차 VS Code 실습 가이드(4-4 · 4-5 · 4-6 · 4-7)가 함께 쓰는 글과 단계. 틀은 수업가이드.py이고, 부탁 글과 명령은 랩 생성기(실습시작/session4_labs.py)의 것을 그대로 부른다 — 영상 · 랩과 한 글이다.
사진은 본 촬영의 전체 화면이다. 이름이 영상의 초가 아니라 내용(「넣기_볼줄」)인 까닭은 랩 가이드 때부터 쓰던 사진이 그대로 있어서이고, 어느 촬영 구간의 몇째 프레임인지는 session4_guide_shots.py와 원고의 SHOTS에 있다."""
from 수업가이드 import *
import session4_labs as L

F5 = '열어 둔 결과 화면으로 가서 F5를 누르세요.'
SLOW = 'LLM의 답을 기다리느라 1분에서 4분쯤 걸려요. ‘결과 화면’으로 시작하는 줄이 나오면 끝난 겁니다.'
SLOW2 = '이번에도 1분에서 4분쯤 기다려야 해요.'
WAIT = '일하는 동안에는 입력칸 오른쪽 단추가 네모이고, 다 끝나면 화살표로 돌아옵니다. 중간에 승인을 묻는 창이 뜨면 이 폴더 안의 파일을 고치는 일인지 보고 [Allow once]를 누르세요.'
FIRST_ASK = '먼저 내 말로 적어 보고, 막히면 정답 보기의 글을 복사해서 보내세요.'
STOPPED = note('‘멈춘 곳이 있어요’라고 나오면 Codex가 만든 기능이 멈춘 거예요. 화면에 나온 그 글을 그대로 복사해서 Codex에게 고쳐 달라고 하고, 같은 명령을 다시 실행하세요. 뒤의 단계에서도 똑같이 하면 됩니다.')
KEEP_OPEN = note('이 창은 닫지 마세요. 앞으로 명령을 실행할 때마다 이 창에서 F5를 눌러 새 결과를 봅니다. 닫았으면 터미널에서 `python run.py show`를 실행하세요. 다시 열립니다.')


# 그림의 상자 색 — 잘못되거나 바뀐 것 · 맞게 된 것 · 그대로이거나 지난 것
BAD, GOOD, REST = dict(fill='#fdecec', edge='#e28a8a'), dict(fill='#eaf6ef', edge='#86c5a0'), dict(fill='#f4f6f9', edge='#b9c3d0')
RED, GREEN, INK = '#c62828', '#1b7f4d', '#1a212c'


def new_chat(덧='', *더):
    return (CODEX, 'Codex 탭을 누르고, 오른쪽 위의 연필 모양 단추를 눌러 새 대화를 여세요.', 덧, *더)


def docker(g, 덧=''):
    return (DOCKER, 'Docker Desktop을 켜고, 왼쪽 아래에 Engine running이 나올 때까지 기다리세요.', 덧,
            g.full('1-4/31-engine', 'Docker Desktop이 다 켜진 화면', [(4, 858, 178, 896)], number=False))


def wide(g, name, y1, y2, cap, boxes=(), number=True):
    """폭은 화면 그대로 두고, 아래가 빈 결과 화면의 빈 데만 걷어 낸 사진."""
    return f'<figure>{g.shot(name, cap, boxes, (0, y1, 1920, y2), number)}<figcaption>{inl(cap)}</figcaption></figure>'


# 탐색기 사진의 상자가 끝나는 자리(왼쪽은 틀이 정한 그대로) — (압축 파일 이름, 실전반 압축 파일 이름, 안쪽 폴더 이름). 4-5는 두 반의 파일 이름이 같다
WINDOWS = {'ingest-extract-lab': (552, 612, 384), 'ingest-load-lab': (592, None, 370), 'ingest-update-lab': (542, 602, 386)}


# 실전반 실습자료에만 든 폴더 — 추가 단계는 시간이 되면 하는 것이라(사용자 2026-12-24 「추가단게는 시간상 안할수도잇고 할수도잇음」) 정리 뒤에 따로 선다
EXTRA = '사진에는 없는 `extra` 폴더도 하나 보일 거예요. 시간이 되면 해 볼 추가 단계에서 쓸 자료니까, 그때까지는 그냥 두면 됩니다.'
MORE = '시간이 되면 아래 추가 단계도 이어서 해 보세요. 여기서 마쳐도 이번 실습은 다 한 거예요.'


def open_step(g, folder, shot, extra=''):
    both, plus, inner, *옆 = WINDOWS[folder]; y = 211 + 37 * bool(옆)      # 옆 = 압축을 풀면 안쪽 폴더 위에 나란히 있는 (폴더 이름, 그 폴더를 두고 할 말) — 6-6만 있다
    own = bool(g.pro and plus)
    received = unzip(g, folder, photos=('창1실전' if own else '창1', '창2'), zip_box=(226, 248, plus if own else both, 279), inner_box=(226, y, inner, y + 32), 더=' ' + 옆[0][1] if 옆 else '')
    g.step('실습 폴더 열기',
           [f'실습에 쓸 자료와 코드는 `{folder}` 폴더에 다 들어 있어요. 이 폴더를 VS Code로 열면 왼쪽에서 파일을 고르고, 아래 터미널에 명령을 치고, 오른쪽 Codex에게 부탁하는 일을 한 화면에서 할 수 있습니다.',
            f'압축을 풀면 폴더가 두 겹으로 나와요. 안쪽에 있는 `{folder}`을 열어야 합니다. 바깥 폴더를 열면 뒤에서 치는 명령이 실행되지 않아요.',
            '처음 여는 폴더는 VS Code가 제한 모드로 엽니다. 안에 든 코드가 함부로 실행되지 않게 막아 두는 거예요. 이 상태에서는 Codex도 쓸 수 없어서, 클래스룸에서 받은 폴더가 맞으면 풀어 줍니다.'],
           [received, open_folder(g), pick_folder(g, folder, ' 사진은 2-4에서 찍은 화면이라 폴더 이름이 `ontology-lab`으로 보여요.'),
            trust(g, '맨 위 줄의 Manage를 누르면 가운데에 Trust가 나옵니다. 이것도 2-4에서 찍은 화면이에요.')],
           [g.full(shot, f'{folder} 폴더를 연 VS Code. 왼쪽이 탐색기, 오른쪽이 Codex예요.', [(54, 98, 220, 222)], number=False),
            '왼쪽 탐색기에 `app`, `data`, `run.py`가 보이면 제대로 연 거예요. ' + (f'`{옆[0][0]}`과 `{folder}`, 폴더 두 개가 보이면 바깥 폴더를 연 거예요. 폴더 열기를 다시 눌러서 `{folder}`을 고르세요.' if 옆
             else f'`{folder}` 폴더 하나만 보이면 바깥 폴더를 연 거예요. 폴더 열기를 다시 눌러서 안쪽 폴더를 고르세요.'), *([extra] if extra else [])])


def near_env(g, 앞):
    """키 단계 결과에서 볼 두 곳 — 탐색기의 .env 둘레와 키 줄 — 을 나란히 크게."""
    f, k = KEY_BOXES[앞][2:]; name = f'{앞}_env가림'
    two = g.pair(g.zoom(name, (54, f[1] - 60, 430, f[1] + 84), '왼쪽 탐색기', [(*f, 1)]), g.zoom(name, (440, 90, 816, 234), '가운데에 연 `.env`', [(*k, 2)]))
    return f'<div style="margin-bottom:18px">{two}</div>'      # 바로 아래에 글이 이어져 사진 설명과 붙지 않게


def key_step(g, 앞, 없으면, *왜):
    g.step('LLM 키 넣기',
           [*왜, '우리가 만든 코드가 LLM에게 물어볼 때 쓰는 키를 넣습니다. 키는 `.env`라는 파일에 적어요. 받은 폴더에는 키 자리만 비워 둔 `.env.example`이 들어 있으니까, 복사해서 이름만 바꿔 씁니다.',
            '넣을 키는 듣는 수업에 따라 달라요. 내 경우를 먼저 보세요.',
            table(('오프라인 수업', '강의에서 받은 키를 넣습니다. 나머지 두 줄은 그대로 두세요.'),
                  ('온라인 수업이고 내 키가 있으면', '내 키를 넣고, `OPENAI_BASE_URL=`과 `LLM_MODEL=` 뒤도 그 키를 내준 서비스의 접속 주소와 모델 이름으로 바꾸세요. 적혀 있는 값은 수업에서 쓰는 것이라 다른 키로는 닿지 않습니다.'),
                  ('키가 없으면', 없으면))],
           [(LEFT, '`.env.example`을 한 번 누르고 Ctrl+C, Ctrl+V를 차례로 누르세요.', '바로 옆에 복사본이 생깁니다.'),
            (LEFT, '복사본을 마우스 오른쪽 단추로 누르고 [이름 바꾸기(Rename)]를 누르세요. 이름 칸에서 Ctrl+A로 글자를 모두 고른 다음, `.env`만 적고 Enter를 누르세요.', '뒤에 `.example`이 남아 있으면 이미 있는 이름이라고 나옵니다.',
             g.full(f'{앞}_이름바꾸기가림', '복사본을 오른쪽 단추로 눌렀을 때', KEY_BOXES[앞][:2])),
            (EDIT, '`.env`를 열어서 `LLM_API_KEY=` 바로 뒤에 키를 붙여 넣고, Ctrl+S를 눌러 저장하세요.', '')],
           [g.full(f'{앞}_env가림', '`.env` 파일이 생긴 화면. 접속 주소는 가렸고, 키는 넣기 전입니다.', KEY_BOXES[앞][2:], number=False), near_env(g, 앞),
            '{1} 왼쪽 탐색기에 `.env`와 `.env.example`이 둘 다 보여야 해요. {2} 내 화면에는 `LLM_API_KEY=` 뒤에 넣은 키가 이어져 있어야 합니다.',
            note('`.env`는 GitHub나 채팅에 올리지 마세요. 넣은 키가 글자 그대로 들어 있습니다.')])


# 키 단계 사진의 상자 — (복사본, Rename, 탐색기의 .env, 키 줄)
KEY_BOXES = {'뽑기': [(54, 536, 420, 558), (150, 908, 484, 932), (54, 536, 420, 558), (492, 130, 660, 153)],
             '갱신': [(54, 443, 420, 466), (160, 816, 484, 842), (54, 443, 420, 466), (492, 131, 660, 153)]}
