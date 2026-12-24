"""점검 기록 서버 — MCP 서버 하나. 이 파일의 함수 하나가 서버가 내놓는 도구 하나다(꼴은 app/features/tools.py와 같다 — 함수 이름 = 도구 이름,
설명 글 = LLM이 읽는 도구 설명, Args: 줄 = 넣을 값의 뜻). 서버가 약속대로 주고받는 일은 미리 만든 틀(app/utils/mcp_server.py)이 한다.
이 서버는 연결하는 에이전트가 띄운다. 도구를 직접 불러 보려면: python run.py call app/features/inspection_server.py <도구> 이름=값
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # 랩 폴더 — 미리 만든 틀(app/utils/mcp_server.py)을 읽으려고
from app.utils.mcp_server import serve                             # noqa: E402

RECORDS = Path(__file__).resolve().parents[3] / 'maintenance-system' / 'inspections'      # 정비 시스템의 점검 기록 폴더(실습 폴더 옆)


if __name__ == '__main__':
    serve(name='inspection-records', title='점검 기록 서버')
