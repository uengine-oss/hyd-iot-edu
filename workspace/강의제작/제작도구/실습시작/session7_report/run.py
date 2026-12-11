"""구글 시트와 노션을 읽어 구글 독스에 보고서를 쓰는 보고서 에이전트 — 실행 파일(미리 만들어 둔 코드, 고치지 않는다). 쓸 수 있는 명령:

    python run.py check                          연결 점검 — 파이썬 · LLM 키 · 노션 · 구글 로그인 · 구글 앱 신분증 · 노션 준비물(업무 메모)이 있는지(있다 · 없다)
    python run.py login <notion|google>          브라우저에 그 서비스의 동의 화면을 띄워 내 계정으로 로그인한다. 구글은 app/features/google_login.json의 범위를 청한다
    python run.py logout <notion|google>         그 로그인의 허가를 끊고 이 PC에 둔 토큰을 지운다
    python run.py setup                          노션 준비 — 내 노션 「7회차 실습」 페이지 안에 업무 메모 세 주를 만든다(페이지가 없으면 함께, 이미 있으면 그대로)
    python run.py server-tools <서버>             그 MCP 서버가 내놓는 도구 목록을 그대로 띄운다(설정의 서버 이름 또는 주소 https://…)
    python run.py call <서버> <도구> [이름=값 …]   그 서버의 도구 하나를 내가 직접 부른다(모델은 부르지 않는다 — 허용 목록을 거치지 않는다).
                                                 목록 · 객체 값은 파일에서: 이름=@<파일>(예: pages=@data/practice_pages.json), 넣을 값 전체는 @<파일>
                                                 (예: python run.py call gmail create_draft @data/keyless/draft.json — 키 없이 초안 하나 만들기)
    python run.py upload <파일> [제목]            내 파일을 드라이브 서버의 파일 만들기 도구로 내 드라이브에 올린다(.csv · .xlsx → 구글 시트, .md · .txt → 구글 문서)
    python run.py tools                          보고서 에이전트가 받는 도구 목록을 그대로 띄운다(도구마다 어느 서버에서 왔는지)
    python run.py chat                           보고서 에이전트와 대화한다 — 한 줄 적고 Enter, 빈 줄에서 Enter면 끝난다.
                                                 할 말을 미리 적으면 그 차례대로 보내고 끝낸다: python run.py chat "이번 주 보고서 써 줘"
    --no-open                                    결과 화면(output/result.html)을 브라우저로 열지 않는다

에이전트: app/features/report_agent/ — 지시 instructions.md · 설정 agent.json(잇는 서버와 허용 목록 — 꼴은 app/utils/mcp_client.py 맨 위 설명).
스킬 자리는 app/features/skills/(꼴은 app/utils/skills.py 맨 위 설명). 이 랩에서는 스킬 프로그램을 돌리는 도구에 input_from이 있어, 앞서 부른 도구가 돌려준 결과를
고치지 않고 프로그램의 표준 입력으로 넘긴다(시트에서 받은 숫자를 모델이 옮겨 적지 않게).
구글 로그인: 범위는 app/features/google_login.json, 앱 신분증(강사가 구글 클라우드에서 만든 클라이언트)은 app/utils/google_client.json — 꼴과 토큰 자리는
app/utils/oauth.py 맨 위 설명. 연락처: app/features/contacts.json — 값이 있는 이름은 지시 뒤에 「## 연락처」로 모델에 간다(app/utils/personal.py).
받은 것: data/weekly/(주마다의 실적 표 — 내 드라이브에 시트로 올려 쓴다), data/received/(2라인이 보내 준 표), data/report_form.md(회사 주간 보고 양식),
data/keyless/(키 없이 도구를 직접 불러 볼 때 넣을 값 — 보고서 글 · 메일 초안),
data/notion_setup.json(노션 준비 명령이 내 노션에 만드는 업무 메모 — app/utils/personal.py).
에이전트 루프 · 대화 · 실행 기록 · 결과 화면은 app/utils/lab_agent.py가 한다.
"""
import sys
# @UTF8_OUT@
from app.utils import lab_agent, mcp_client, oauth, personal, skills

AGENT = 'report_agent'
AGENTS = {AGENT: ('app/features/report_agent', '보고서 에이전트')}

skills.RESULT_INPUT = True
personal.COMMANDS = personal.commands('check', 'setup', 'upload')
personal.CONTACTS = 'app/features/contacts.json'


def with_agent(argv):
    """이 랩의 에이전트는 보고서 에이전트 하나라 --agent를 쓰지 않아도 그 에이전트로 돈다."""
    return argv if '--agent' in argv else argv + ['--agent', AGENT]


if __name__ == '__main__':
    sys.exit(lab_agent.main(with_agent(sys.argv[1:]), extensions=[skills, mcp_client, oauth, personal], agents=AGENTS, chat=True, alarms=False,
                            no_key='키가 없으면 실습 폴더와 따로 받는 완성본 ZIP(@COMPLETED_ZIP@)을 풀어, 그 폴더에서 같은 명령을 키 없이 돌려 결과를 봅니다.'))
