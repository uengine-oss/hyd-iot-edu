"""주간 보고서를 구글 독스에 쓰고 팀장에게 보낼 메일 초안까지 만드는 보고서 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py check                          연결 점검 — 파이썬 · LLM 키 · 구글 앱 신분증 · 로그인 범위 · 구글 로그인 · 드라이브 준비물(실적 시트 · 메모)이 있는지(있다 · 없다)
    python run.py login google                   브라우저에 구글 동의 화면을 띄워 내 계정으로 로그인한다. app/features/google_login.json에 적은 범위를 청한다
    python run.py logout google                  그 로그인의 허가를 끊고 이 PC에 둔 토큰을 지운다
    python run.py setup                          드라이브 준비 — 내 드라이브의 「7회차 실습」 폴더에 주마다의 실적 표 · 업무 메모와 보고 양식을 올린다(이미 있으면 그대로)
    python run.py server-tools <서버>             그 MCP 서버가 내놓는 도구 목록을 띄운다(이름과 설명 첫 문장 — 설명 전체는 output/server_tools/<서버>.json)
    python run.py call <서버> <도구> [이름=값 …]   그 서버의 도구 하나를 내가 직접 부른다(LLM은 부르지 않는다 — 허용 목록을 거치지 않는다).
                                                 넣을 값 전체는 파일에서: @<파일>(예: python run.py call gmail create_draft @app/features/keyless/draft.json — 키 없이 초안 하나 만들기)
    python run.py upload <파일> [제목]            내 파일을 드라이브 서버의 파일 만들기 도구로 내 드라이브에 올린다(.csv · .xlsx → 구글 시트, .md · .txt → 구글 문서)
    python run.py tools                          보고서 에이전트가 받는 도구 목록을 띄운다(설명 전체는 output/tools.json, 도구마다 어느 서버에서 왔는지)
    python run.py chat                           보고서 에이전트와 대화한다 — 한 줄 적고 Enter, 빈 줄에서 Enter면 끝난다.
                                                 할 말을 미리 적으면 그 차례대로 보내고 끝낸다: python run.py chat "이번 주 보고서 써 줘"
    --no-open                                    결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트: app/features/report_agent/ — 지시 instructions.md · 설정 agent.json(연결하는 서버와 허용 목록 — 꼴은 app/utils/mcp_client.py 맨 위 설명).
스킬 자리는 app/features/skills/(꼴은 app/utils/skills.py 맨 위 설명). 이 랩에서는 스킬 프로그램을 돌리는 도구에 input_from이 있어, 앞서 부른 도구가 돌려준 결과를
고치지 않고 프로그램의 표준 입력으로 넘긴다(시트에서 받은 숫자를 LLM이 옮겨 적지 않게). input_match에 시트 둘의 id를 적으면 두 시트의 값이 적은 차례의 목록으로 함께 간다.
구글 로그인: 범위는 app/features/google_login.json, 앱 신분증(강사가 구글 클라우드에서 만든 클라이언트)은 app/utils/google_client.json — 꼴과 토큰 자리는
app/utils/oauth.py 맨 위 설명. 연락처: app/features/contacts.json — 값이 있는 이름은 지시 뒤에 「## 연락처」로 LLM에 간다(app/utils/personal.py).
받은 것: data/weekly/(주마다의 실적 표), data/memos/(주마다의 업무 메모), data/report_form.md(우리 팀 주간 보고 양식), data/drive_setup.json(준비 명령이 내 드라이브에 올릴 것 —
app/utils/personal.py), app/features/keyless/(키 없이 도구를 직접 불러 볼 때 넣을 값 — 보고서 글 · 메일 초안).
에이전트 루프 · 대화 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py가 한다.
"""
import sys
# @UTF8_OUT@
from app.utils import lab_agent, mcp_client, oauth, personal, skills

AGENT = 'report_agent'
AGENTS = {AGENT: ('app/features/report_agent', '보고서 에이전트')}

skills.RESULT_INPUT = True
personal.COMMANDS = personal.commands('check', 'setup', 'upload', 'server-tools', 'tools')
personal.SETUP, personal.DRIVE_SETUP = None, 'data/drive_setup.json'
personal.CONTACTS = 'app/features/contacts.json'


def with_agent(argv):
    """이 랩의 에이전트는 보고서 에이전트 하나라 --agent를 쓰지 않아도 그 에이전트로 돈다."""
    return argv if '--agent' in argv else argv + ['--agent', AGENT]


if __name__ == '__main__':
    sys.exit(lab_agent.main(with_agent(sys.argv[1:]), extensions=[skills, mcp_client, oauth, personal], agents=AGENTS, chat=True, alarms=False,
                            no_key='키가 없으면 실습 폴더와 따로 받는 완성본 ZIP(@COMPLETED_ZIP@)을 풀어, 그 폴더에서 같은 명령을 키 없이 돌려 결과를 봅니다.'))
