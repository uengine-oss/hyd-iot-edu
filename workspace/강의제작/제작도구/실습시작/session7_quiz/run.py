"""내 학습 노트로 나를 시험하는 퀴즈 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py check                          연결 점검 — 파이썬 · LLM 키 · 노션 로그인 · 노션 준비물(내 학습 노트 · 복습 계획)이 있는지(있다 · 없다)
    python run.py login notion                   브라우저에 노션 동의 화면을 띄워 내 계정으로 로그인한다(워크스페이스를 고르고 동의)
    python run.py logout notion                  그 로그인의 허가를 끊고 이 PC에 둔 토큰을 지운다
    python run.py setup                          노션 준비 — 내 노션 맨 위에 「7회차 실습」 페이지와 그 안의 「복습 계획」 데이터베이스를 만든다(이미 있으면 그대로)
    python run.py server-tools notion            노션 서버가 내놓는 도구 목록을 그대로 띄운다(output/server_tools/notion.json에도 쓴다)
    python run.py call notion <도구> [이름=값 …]  노션 서버의 도구 하나를 내가 직접 부른다(모델은 부르지 않는다 — 허용 목록을 거치지 않는다).
                                                 넣을 값 전체를 파일에서: @<파일>(예: @data/keyless/card.json — 키 없이 카드 하나 넣기)
    python run.py tools                          퀴즈 에이전트가 받는 도구 목록을 그대로 띄운다(도구마다 어디서 왔는지 · 사람 승인 뒤에만인지)
    python run.py chat                           퀴즈 에이전트와 대화한다 — 한 줄 적고 Enter, 빈 줄에서 Enter면 끝난다.
                                                 할 말을 미리 적으면 그 차례대로 보내고 끝낸다: python run.py chat "복습하자" "…"
    --no-open                                    결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트: app/features/quiz_agent/ — 지시 instructions.md · 설정 agent.json(잇는 서버와 허용 목록 — 꼴은 app/utils/mcp_client.py 맨 위 설명).
스킬 자리는 app/features/skills/(한 폴더에 스킬 하나 — 꼴은 app/utils/skills.py 맨 위 설명).
사람 승인: 설정의 "needs_approval"에 적은 도구는 모델이 불러도 바로 실행하지 않고, 쓸 곳(데이터베이스 · 페이지 이름)과 부를 값을 터미널에 띄워
「실행할까요? (y/N)」로 그 자리에서 묻는다(y면 실행해 결과를 모델에게, 아니면 실행하지 않고 반려를 모델에게 — app/utils/approval.py). 이 랩에는 승인 대기가 없다.
결정(승인 · 반려)은 output/approvals.csv에 남는다.
로그인: app/utils/oauth.py — 토큰은 랩 폴더 밖(내 홈 폴더의 .hyd-course/login)에 둔다. 연결 점검 · 노션 준비는 app/utils/personal.py(만들 것은 data/notion_setup.json).
에이전트 루프 · 대화 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py가 한다.
"""
import sys
# @UTF8_OUT@
from app.utils import approval, lab_agent, mcp_client, oauth, personal, skills

AGENT = 'quiz_agent'
AGENTS = {AGENT: ('app/features/quiz_agent', '퀴즈 에이전트')}

personal.COMMANDS = personal.commands('check', 'setup')
WHERE = {'field': 'parent', 'tool': 'notion-fetch', 'key': 'id', 'empty': '내 노션 맨 위(부모 없이 — 내 개인 페이지)'}     # 승인 상자의 「쓸 곳」 — parent의 id를 가져와 이름으로
personal.RECORDED = {'run_skill_script'}       # 스킬 폴더의 프로그램(다시 볼 날 같은)은 오늘 날짜로 셈하니, 키 없이 다시 보일 때는 녹화 때의 결과를 쓴다


def with_agent(argv):
    """이 랩의 에이전트는 퀴즈 에이전트 하나라 --agent를 쓰지 않아도 그 에이전트로 돈다."""
    return argv if '--agent' in argv else argv + ['--agent', AGENT]


if __name__ == '__main__':
    sys.exit(lab_agent.main(with_agent(sys.argv[1:]), extensions=[skills, approval.around(mcp_client, role='나', queue=False, where=WHERE), oauth, personal], agents=AGENTS, chat=True, alarms=False,
                            no_key='키가 없으면 실습 폴더와 따로 받는 완성본 ZIP(@COMPLETED_ZIP@)을 풀어, 그 폴더에서 같은 명령을 키 없이 돌려 결과를 봅니다.'))
