"""받은 메일 · 오늘 일정 · 노션 할 일로 아침 브리핑과 답장 초안을 만드는 브리핑 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py check                          연결 점검 — 파이썬 · LLM 키 · 노션 · 구글 로그인 · 로그인 범위 · 노션 할 일 · 오늘 쓸 연습 자료가 있는지(있다 · 없다)
    python run.py setup                          브리핑할 것을 먼저 채운다 — 노션 「7회차 실습」에 할 일 목록을 만들고, 넣는 데만 쓰는 구글 로그인을 한 번 해서 내 받은편지함에 연습 메일을,
                                                 「7회차 실습」 캘린더에 오늘 일정을 넣은 뒤 그 허가를 거둔다(오늘 이미 넣었으면 그대로). 다른 날 다시 치면 그날 것으로 새로 넣는다
    python run.py setup again                    오늘 넣은 연습 메일 · 일정을 지웠을 때 다시 넣는다
    python run.py login <notion|google>          브라우저에 그 서비스의 동의 화면을 띄워 내 계정으로 로그인한다. 구글은 app/features/google_login.json에 적은 범위를 청한다
    python run.py logout <notion|google>         그 로그인의 허가를 끊고 이 PC에 둔 토큰을 지운다
    python run.py server-tools <서버>             그 MCP 서버가 내놓는 도구 목록을 띄운다(이름과 설명 첫 문장 — 설명 전체는 output/server_tools/<서버>.json)
    python run.py call <서버> <도구> [이름=값 …]   그 서버의 도구 하나를 내가 직접 부른다(LLM은 부르지 않는다 — 허용 목록을 거치지 않는다)
    python run.py tools                          브리핑 에이전트가 받는 도구 목록을 띄운다(설명 전체는 output/tools.json, 도구마다 어느 서버에서 왔는지)
    python run.py chat                           브리핑 에이전트와 대화한다 — 한 줄 적고 Enter, 빈 줄에서 Enter면 끝난다.
                                                 할 말을 미리 적으면 그 차례대로 보내고 끝낸다: python run.py chat "오늘 브리핑 해 줘"
    --no-open                                    결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트: app/features/briefing_agent/ — 지시 instructions.md · 설정 agent.json(연결하는 서버와 허용 목록 — 꼴은 app/utils/mcp_client.py 맨 위 설명, calendars는 준비 명령이 적는 실습 캘린더).
스킬 자리는 app/features/skills/(한 폴더에 스킬 하나 — 꼴은 app/utils/skills.py 맨 위 설명).
구글 로그인: 범위는 app/features/google_login.json, 앱 신분증(강사가 구글 클라우드에서 만든 클라이언트)은 app/utils/google_client.json — 꼴과 토큰 자리는 app/utils/oauth.py 맨 위 설명.
연락처: app/features/contacts.json — 값이 있는 이름은 지시 뒤에 「## 연락처」로 LLM에 간다(app/utils/personal.py).
받은 것: data/mail/(연습 메일), data/practice_setup.json(넣을 메일과 일정 — app/utils/practice.py), data/notion_setup.json(노션에 만들 할 일 목록 — app/utils/personal.py).
에이전트 루프 · 대화 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py가 한다.
"""
import sys
# @UTF8_OUT@
from app.utils import lab_agent, mcp_client, oauth, personal, practice, skills

AGENT = 'briefing_agent'
AGENTS = {AGENT: ('app/features/briefing_agent', '브리핑 에이전트')}

personal.COMMANDS = personal.commands('check', 'setup', 'server-tools', 'tools')
personal.CONTACTS = 'app/features/contacts.json'
personal.MORE_SETUP, personal.MORE_CHECKS = practice.prepare, practice.check
personal.RECORDED = {'run_skill_script'}       # 오늘 날짜로 셈하는 프로그램은 키 없이 다시 보일 때 녹화 때의 결과를 쓴다


def with_agent(argv):
    """이 랩의 에이전트는 브리핑 에이전트 하나라 --agent를 쓰지 않아도 그 에이전트로 돈다."""
    return argv if '--agent' in argv else argv + ['--agent', AGENT]


if __name__ == '__main__':
    sys.exit(lab_agent.main(with_agent(sys.argv[1:]), extensions=[skills, mcp_client, oauth, personal, practice], agents=AGENTS, chat=True, alarms=False,
                            no_key='키가 없으면 실습 폴더와 따로 받는 완성본 ZIP(@COMPLETED_ZIP@)을 풀어, 그 폴더에서 같은 명령을 키 없이 돌려 결과를 봅니다.'))
