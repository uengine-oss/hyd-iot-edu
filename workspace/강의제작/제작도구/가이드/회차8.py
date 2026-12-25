"""8회차 VS Code 가이드(8-2 · 8-3 · 8-4 · 8-6 · 8-7)가 함께 쓰는 글과 단계. 틀은 수업가이드.py이고, 앞 회차와 같은 단계(폴더 열기 · 키 넣기 · Docker · 새 대화)는 회차4.py ~ 회차6.py의 것을 그대로 쓴다.
다섯 편이 실습 폴더 하나(`night-alarm-lab`)를 이어 쓰고, 완성본은 편마다 하나씩이다(실습시작/session8_completed.py) — 키가 없는 학생이 영상과 같은 차례로 같은 결과를 보게, Codex에게 부탁하는 대목을 `codex-1` · `codex-2` 폴더를 가져오는 명령이 대신한다.
부탁 글은 확정 대본의 「### 부탁 글」에서 그대로 읽는다 — 영상과 한 글이다."""
from 회차6 import *

ALLOW = '[한 번만 허용(Allow once)]'      # 학생의 Codex 칸은 한국어다(1-4에서 한국어 팩을 깐다 — 7회차 12-25). 영상과 사진은 영어 화면이라 둘 다 적는다
WAIT = WAIT.replace('[Allow once]', ALLOW)

LAB = 'night-alarm-lab'
TALK = HERE.parents[1] / '산출물/통합반/실습/08회차/대본'
TALK_PRO = HERE.parents[1] / '산출물/실전반/실습/08회차/대본'
CLASS = {3: '8-2', 4: '8-3', 5: '8-4', 6: '8-6', 7: '8-7'}      # 대본 앞 번호 → 클래스룸 번호


def asks(no):
    """대본 번호(3 ~ 7, 실전반 단계는 '7덧')의 부탁 글 차례대로 — ①이 [0]."""
    f = next((TALK_PRO if str(no).endswith('덧') else TALK).glob(f'{no if isinstance(no, str) else f"{no:02}"}_*.md' if not isinstance(no, str) else '07덧_*.md'))
    t = f.read_text(encoding='utf-8').split('### 부탁 글', 1)[1].split('\n#', 1)[0]
    got = [re.sub(r'\s*\n\s*', ' ', x).strip() for x in re.split(r'(?m)^[①②③④⑤⑥⑦⑧⑨]\s*', t) if x.strip()]
    if not got:
        raise SystemExit(f'{f.name}: 부탁 글이 없다')
    return got


# 탐색기 사진의 상자가 끝나는 자리(회차4.py WINDOWS와 같은 꼴) — 압축을 풀면 실습 폴더 옆에 폴더가 셋 더 있다
WINDOWS.update({LAB: (551, None, 370, ('maintenance-system', '옆에 있는 `maintenance-system`, `past-nights`, `plant-data`는 뒤에서 쓰니까 그대로 두세요.'))})


def take(n):
    return term(f'Copy-Item ../codex-{n}/* . -Recurse -Force')


def instead(n, 무엇='만든 파일'):
    """완성본으로 하는 학생이 부탁 대신 하는 일."""
    return note(f'완성본으로 하고 있으면 부탁은 보내지 말고, 대신 아래 명령을 터미널에서 실행하세요. 영상에서 Codex가 {무엇}을 그대로 가져옵니다.', take(n))


def finished8(no, 앞='', *더):
    """키가 없는 학생이 완성본으로 옮기는 안내 — 그 편에서 LLM을 처음 부르는 단계에 둔다."""
    return note(f'키가 없으면 여기서부터 완성본으로 합니다. 클래스룸 {no}에서 받은 완성본을 {'실습자료와' if no == '8-2' else '쓰던 폴더와'} 다른 자리에 풀고, 그 안의 `{LAB}` 폴더를 VS Code로 여세요. 폴더 이름이 같아서 헷갈리기 쉬우니까 쓰던 VS Code 창은 닫아 둡니다. 맨 위에 제한 모드라고 나오면 풀어 주고, 새 터미널을 열어서 `python run.py load`를 한 번 실행하세요.' + 앞, *더,
                '이제부터 Codex에게 부탁하는 일은 건너뛰고, 열어 보는 파일과 명령만 따라오세요. 명령은 글자 하나 바꾸지 말고 그대로 복사해서 쓰세요. 미리 받아 둔 답을 찾을 때 글자까지 맞춰 보기 때문입니다.',
                '완성본에서는 터미널에 ‘LLM’ 대신 ‘LLM의 답 기록’이라고 나와요. 강사가 미리 받아 둔 LLM의 답을 다시 보여 주는 겁니다. ‘답 기록에 없어 멈춥니다’라고 나오면 완성본을 새 폴더에 다시 풀고 `python run.py load`부터 하세요.')


def again(g, no, 앞번호, 보기, 사진, 상자, 결과글, *더):
    """2편부터 — 쓰던 폴더를 다시 열고 지난 결과를 화면에 띄우는 단계."""
    g.step('쓰던 실습 폴더 다시 열기',
           [f'{앞번호}에서 쓰던 `{LAB}` 폴더를 그대로 이어서 씁니다. 새로 받을 실습자료는 없어요. Codex도 하던 대화를 이어서 쓰면, 지난번에 만든 것을 다시 설명하지 않아도 됩니다.', *더],
           [(CODE, f'[파일(File)] 메뉴의 [최근 항목 열기(Open Recent)]에서 `{LAB}`을 고르세요.', '안 보이면 [폴더 열기(Open Folder)]를 눌러서 지난번에 열었던 안쪽 폴더를 고르면 됩니다.'),
            docker(g), new_terminal(g),
            (TERM, '지식 그래프를 다시 올리세요.', '‘그래프를 랩 DB에 올렸습니다’가 나오면 됩니다.', term('python run.py load')),
            (TERM, 보기, '브라우저에 지난번 결과 화면이 열려요.', term('python run.py show'))],
           [g.full(사진, 결과글, 상자),
            note(f'{앞번호}{"을" if 앞번호[-1] in "013678" else "를"} 다 못 했으면 클래스룸 {no}의 완성본으로 시작해도 됩니다. {앞번호}까지 한 것이 다 들어 있어요. 키가 있으면 그 폴더에도 `.env`를 만들어 키를 넣고 이어서 하세요. 이번 실습의 앞쪽 부탁 몇 개는 벌써 해 둔 상태예요. 그런 단계에는 부탁을 보내지 말라고 적어 뒀으니까, 만들어진 파일을 열어 보기만 하고 넘어가면 됩니다.')])
