"""내 학습 노트로 나를 시험하는 퀴즈 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py check                          연결 점검 — 파이썬 · LLM 키 · 노션 로그인 · 노션 준비물(내 학습 노트 · 오답 노트)이 있는지(있다 · 없다)
    python run.py login notion                   브라우저에 노션 동의 화면을 띄워 내 계정으로 로그인한다(워크스페이스를 고르고 동의)
    python run.py logout notion                  그 로그인의 허가를 끊고 이 PC에 둔 토큰을 지운다
    python run.py setup                          노션 준비 — 내 노션 맨 위에 「7회차 실습」 페이지와 그 안의 「오답 노트」 데이터베이스를 만든다(이미 있으면 그대로).
                                                 「내 학습 노트」가 없을 때만 앞 회차 주제 여섯 장을 채운 「내 학습 노트」도 만든다(있으면 손대지 않는다)
    python run.py setup notes                    내 노트에 1회차에 만든 카드 세 장뿐일 때 — 「내 학습 노트 (연습용)」을 하나 더 만든다(내 노트는 그대로)
    python run.py server-tools notion            노션 서버가 내놓는 도구 목록을 띄운다(이름과 설명 첫 문장 — 설명 전체는 output/server_tools/notion.json)
    python run.py call notion <도구> [이름=값 …]  노션 서버의 도구 하나를 내가 직접 부른다(LLM은 부르지 않는다 — 허용 목록을 거치지 않는다).
                                                 넣을 값 전체를 파일에서: @<파일>(예: @app/features/keyless/card.json — 키 없이 카드 하나 넣기)
    python run.py tools                          퀴즈 에이전트가 받는 도구 목록을 띄운다(설명 전체는 output/tools.json, 도구마다 어디서 왔는지)
    python run.py chat                           퀴즈 에이전트와 대화한다 — 한 줄 적고 Enter, 빈 줄에서 Enter면 끝난다.
                                                 할 말을 미리 적으면 그 차례대로 보내고 끝낸다: python run.py chat "세 문제 복습하자"
                                                 퀴즈 문제는 에이전트가 ask_quiz 도구로 낸다 — 문제가 보인 때부터 1분 안에 답하고 Enter(app/utils/quiz_clock.py)
    --no-open                                    결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트: app/features/quiz_agent/ — 지시 instructions.md · 설정 agent.json(연결하는 서버와 허용 목록 — 꼴은 app/utils/mcp_client.py 맨 위 설명).
스킬 자리는 app/features/skills/(한 폴더에 스킬 하나 — 꼴은 app/utils/skills.py 맨 위 설명).
로그인: app/utils/oauth.py — 토큰은 랩 폴더 밖(내 홈 폴더의 .hyd-course/login)에 둔다. 연결 점검 · 노션 준비는 app/utils/personal.py(만들 것은 data/notion_setup.json).
에이전트 루프 · 대화 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py가 한다.
"""
import sys
# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
from app.utils import lab_agent, mcp_client, oauth, personal, quiz_clock, skills

AGENT = 'quiz_agent'
AGENTS = {AGENT: ('app/features/quiz_agent', '퀴즈 에이전트')}

personal.COMMANDS = personal.commands('check', 'setup', 'server-tools', 'tools')
personal.RECORDED = {'run_skill_script', 'ask_quiz'}      # 오늘 날짜로 셈하는 프로그램과 학생이 친 답은 키 없이 다시 보일 때 저장된 것을 쓴다


def with_agent(argv):
    """이 랩의 에이전트는 퀴즈 에이전트 하나라 --agent를 쓰지 않아도 그 에이전트로 돈다."""
    return argv if '--agent' in argv else argv + ['--agent', AGENT]


if __name__ == '__main__':
    sys.exit(lab_agent.main(with_agent(sys.argv[1:]), extensions=[skills, mcp_client, oauth, personal, quiz_clock], agents=AGENTS, chat=True, alarms=False,
                            no_key='키가 없으면 클래스룸의 완성본을 다른 자리에 풀고, 그 폴더에서 같은 명령을 실행해 결과를 봅니다.'))
