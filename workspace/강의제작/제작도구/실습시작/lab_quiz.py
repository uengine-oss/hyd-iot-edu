"""퀴즈 시계 — 에이전트가 문제를 하나 내고, 정한 시간 안에 학생의 답을 기다리는 도구(미리 만들어 둔 것, 고치지 않는다). 랩에서는 app/utils/quiz_clock.py.
파이썬 3.13 이상 표준 라이브러리만 쓴다. run.py가 lab_agent.main(extensions=[…, quiz_clock])로 넘긴다.

도구 ask_quiz — 앞 문제의 채점 · 해설(feedback)을 먼저 보이고, 학생이 다 읽고 Enter를 누르면 문제를 보인 뒤 친 한 줄을 그 문제와 짝지어 돌려준다. 에이전트는 이 도구를 부르고 답이 올 때까지 멈춰 있다.
    답만 돌려주면 LLM이 오답 카드에 다른 문제를 적는 일이 있었다(_told). 넣는 값은 feedback이 question보다 앞이고 둘 다 꼭 넣는 값이다 —
    feedback이 비워도 되는 값이던 때 LLM은 다음 문제를 먼저 쓰고 채점을 맨 끝에 써, 앞 문제의 바른 답 자리에 방금 지은 문제의 답을 적곤 했다(2026-12-19 잰 것: 채점 48개
    가운데 2개, 바꾼 뒤 49개 가운데 0개).
    - 시간은 문제가 나온 때부터 잰다 — 채점과 다음 문제를 한꺼번에 보이면, 방금 틀린 문제의 바른 답을 읽는 동안 다음 문제의 시간이 간다.
    - 정한 초(기본 60초)가 지나면 학생 답을 「시간 초과」로 돌려준다. 그 뒤에 친 줄은 답으로 받지 않는다 — Enter를 누르면 다음으로 간다.
    - 아무것도 치지 않고 Enter만 누르면 넘기지 않고 답을 다시 받는다(시간은 문제가 나온 때부터 그대로 흐른다). 채점을 기다리는 동안 친 글쇠는 다음 문제 앞에서 버린다.
    - 입력이 끝났거나(Ctrl+Z) Ctrl+C를 누르면 「학생이 퀴즈를 그만둠」을 돌려준다.
키 없이 다시 보일 때는 녹화 때 학생이 친 답을 그대로 쓴다(run.py가 personal.RECORDED에 ask_quiz를 넣는다 — app/utils/lab_agent.py 맨 위 「키가 없을 때」).
시험에서는 답을 파이프로 준다: python run.py chat "세 문제 복습하자" < 답.txt (대화의 할 말은 명령 뒤에 적고, 문제의 답만 한 줄씩 파일에 둔다)
"""
import threading
import time

from app.utils import lab_agent as A

ORIGIN = '퀴즈 시계'
SECONDS = 60                 # 문제 하나를 기다리는 기본 시간
SHORTEST, LONGEST = 5, 600   # 에이전트가 넣을 수 있는 시간의 범위
TIMEOUT = '시간 초과'
ANSWER = '\n학생 답: '      # 돌려주는 글에서 문제와 답을 가르는 줄
QUIT = '학생이 퀴즈를 그만둠'


def _told(question, answer):
    """에이전트에게 돌려줄 글 — 낸 문제와 학생 답 한 짝."""
    return f'문제: {question}{ANSWER}{answer}'


def _read_line(box):
    """학생이 친 한 줄을 상자에 담는다 — 다른 스레드에서 돈다(시간이 지나도 이 줄이 끝날 때까지 입력 칸을 붙들고 있다)."""
    try:
        box['line'] = input('  답 > ')
    except EOFError:
        box['line'] = None
    except Exception as exc:                     # 입력 칸을 읽을 수 없으면(터미널이 닫힘) 그 까닭을 도구 오류로 알린다
        box['error'] = exc
    box['at'] = time.monotonic()


def _show_feedback(feedback):
    """앞 문제의 채점 · 해설 — 여러 줄이어도 같은 칸에 맞춘다."""
    A.say('')
    for line in feedback.strip().splitlines():
        A.say('  │ ' + line)
    A.say('')


def _read_on():
    """채점을 다 읽고 Enter를 누를 때까지 기다린다. 퀴즈를 그만두면(Ctrl+C · 입력 끝) False."""
    A.drop_typed()
    try:
        input('  다 읽었으면 Enter를 누르세요 — 다음 문제가 나오고, 그때부터 시간을 잽니다. ')
    except (EOFError, KeyboardInterrupt):
        return False
    return True


def _show_question(question, number=0, total=0, seconds=SECONDS):
    """문제 하나 — 여러 줄이어도 같은 칸에 맞춘다."""
    count = f'문제 {number}/{total}' if number > 0 and total > 0 else f'문제 {number}' if number > 0 else '문제'
    first, *rest = [line.strip() for line in question.strip().splitlines() if line.strip()]
    A.say('')
    A.say(f'  [{count} · {seconds}초] {first}')
    for line in rest:
        A.say('  ' + line)


def show_run(record):
    """문제 하나를 마친 뒤의 걸음 줄 자리 — 방금 주고받은 문제와 답은 이미 화면에 있으니 되풀이하지 않는다. 키 없이 다시 보일 때는 묻지 않으므로 문제와 녹화 때의 답을 보인다."""
    if record.get('replayed'):
        shown = dict(record['arguments'])
        if feedback := shown.pop('feedback', '').strip():
            _show_feedback(feedback)
        _show_question(**shown)
        A.say('  답 > ' + record['result'].rpartition(ANSWER)[2])


def ask_quiz(feedback: str, question: str, number: int = 0, total: int = 0, seconds: int = SECONDS) -> str:
    """퀴즈 문제 하나를 학생에게 보이고 답을 기다린다. 낸 문제와 학생이 친 답을 짝지어 돌려주고, 정한 초 안에 답하지 않으면 학생 답이 '시간 초과'다. 문제마다 이 도구를 한 번씩 부른다. 마지막 문제의 답을 받은 뒤에는 부르지 않고, 그 채점은 학생에게 하는 말에 적는다.

    Args:
        feedback: 바로 앞 문제(이 도구가 방금 돌려준 문제)의 채점 · 바른 답 · 해설. 이번에 낼 question의 답은 적지 않는다. 문제보다 먼저 학생에게 보인다. 첫 문제면 빈 글.
        question: 낼 문제 하나의 글. 번호는 적지 않는다(화면이 「[문제 1/5 · 60초]」를 앞에 붙인다). 정답이나 힌트를 함께 적지 않는다.
        number: 몇 번째 문제인지(1부터). 모르면 0.
        total: 이번에 낼 문제 수. 모르면 0.
        seconds: 기다리는 초.
    """
    question = question.strip()
    if not question:
        raise ValueError('문제(question)가 비어 있습니다')
    if not SHORTEST <= seconds <= LONGEST:
        raise ValueError(f'seconds는 {SHORTEST}~{LONGEST} 사이의 초입니다(넣은 값 {seconds})')
    if feedback.strip():
        _show_feedback(feedback)
        if not _read_on():
            return QUIT
    _show_question(question, number, total, seconds)
    A.drop_typed()
    started = time.monotonic()
    while True:
        box = {}
        reader = threading.Thread(target=_read_line, args=(box,), daemon=True)
        reader.start()
        try:
            reader.join(max(0, started + seconds - time.monotonic()))
            if reader.is_alive():
                A.say('')
                A.say(f'  {TIMEOUT} — {seconds}초가 지났습니다. Enter를 누르면 다음으로 갑니다.')
                reader.join()                    # 늦게 친 줄은 답으로 받지 않는다 — 다음 문제의 입력 칸과 섞이지 않게 그 줄이 끝나기를 기다린다
                return _told(question, TIMEOUT)
        except KeyboardInterrupt:
            A.say('')
            A.say(f'  {QUIT} — Enter를 누르면 퀴즈를 끝냅니다.')
            reader.join()
            return QUIT
        if 'error' in box:
            raise box['error']
        if box['line'] is None:
            return QUIT
        if box['at'] - started > seconds:        # 시간이 막 지난 뒤에 들어온 줄
            return _told(question, TIMEOUT)
        if box['line'].strip():
            A.say('  채점하고 있습니다.')
            return _told(question, box['line'].strip())
        A.say('  빈 줄입니다 — 답을 적고 Enter를 누릅니다(모르면 「모르겠다」라고 적습니다).')


def talked(record):
    """이 도구로 주고받은 말 [(나인가, 글), …] — 앞 문제의 채점, 문제, 내 답. 결과 화면의 「주고받은 말」이 대화에 이어 보인다."""
    a, answer = record['arguments'], record['result'].rpartition(ANSWER)[2]
    count = f'문제 {a["number"]}' + (f'/{a["total"]}' if a.get('total') else '') if a.get('number') else '문제'
    return [(False, x) for x in (a.get('feedback', '').strip(), f'**[{count}]** {a["question"].strip()}') if x] + [(True, answer)]


SHOW = {'ask_quiz': show_run}      # 확장 자리 — 이 도구의 걸음은 show_run이 보인다(app/utils/lab_agent.py show_step)
TALK = {'ask_quiz': talked}        # 확장 자리 — 사람과 말을 주고받는 도구(app/ui/agent_page.py 「주고받은 말」)


def tools():
    """에이전트에게 주는 도구 — 퀴즈 문제를 내고 시간을 재는 것 하나."""
    return [(ask_quiz, A.describe(ask_quiz), ORIGIN)]
