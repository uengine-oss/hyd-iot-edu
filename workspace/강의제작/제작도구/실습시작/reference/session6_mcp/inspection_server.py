"""점검 기록 서버 — MCP 서버 하나. 이 파일의 함수 하나가 서버가 내놓는 도구 하나다(꼴은 app/features/tools.py와 같다 — 함수 이름 = 도구 이름,
설명 글 = LLM이 읽는 도구 설명, Args: 줄 = 넣을 값의 뜻). 서버가 약속대로 주고받는 일은 미리 만든 틀(app/utils/mcp_server.py)이 한다.
이 서버는 연결하는 에이전트가 띄운다. 도구를 직접 불러 보려면: python run.py call app/features/inspection_server.py <도구> 이름=값
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # 랩 폴더 — 미리 만든 틀(app/utils/mcp_server.py)을 읽으려고
from app.utils.mcp_server import read_only, serve                  # noqa: E402

RECORDS = Path(__file__).resolve().parents[3] / 'maintenance-system' / 'inspections'      # 정비 시스템의 점검 기록 폴더(실습 폴더 옆)


def _day(text, name):
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError(f'{name} 「{text}」을 읽지 못했습니다 — 2026-10-01 꼴로 넣습니다.')


@read_only
def find_inspections(asset: str, start: str | None = None, end: str | None = None) -> dict:
    """정비 시스템에서 설비 하나의 점검 기록을 찾아 점검일 차례로 돌려준다. 기록마다 점검일 · 파일 이름과, 줄마다 줄 번호를 붙인 원문을 그대로 준다.
    기간(start · end)을 넣으면 그 사이 점검일의 기록만 준다. 설비의 남은 정비를 추리거나 지난 점검에서 무엇을 했는지 볼 때 쓴다.
    없는 설비이거나 찾은 기록이 없으면 빈 결과로 두지 않고, 없다는 것과 있는 설비를 돌려준다. 이 서버는 점검 기록 폴더만 읽고 아무것도 바꾸지 않는다.

    Args:
        asset: 설비 코드(예: HYD-01).
        start: 이 날부터의 점검만 볼 때 그 날(예: 2026-10-01). 비우면 처음부터.
        end: 이 날까지의 점검만 볼 때 그 날(예: 2026-11-30). 비우면 끝까지.
    """
    root = RECORDS.resolve()
    folder = (root / asset).resolve()
    if folder.parent != root:                                       # 설비 자리에 다른 폴더를 가리키는 글(../ 같은)이 들어오면 읽지 않는다
        return {'error': f'점검 기록 폴더 밖은 읽을 수 없습니다(asset={asset}).'}
    first = _day(start, 'start') if start else None
    last = _day(end, 'end') if end else None
    every = sorted(root.glob('*_*.md'))
    assets = sorted({p.stem.rsplit('_', 1)[0] for p in every})
    if asset not in assets:
        return {'error': f'그 설비의 점검 기록이 없습니다(asset={asset}).', 'assets': assets}
    found = []
    for p in every:
        name, day = p.stem.rsplit('_', 1)
        when = date.fromisoformat(day)
        if name == asset and (first is None or when >= first) and (last is None or when <= last):
            lines = p.read_text(encoding='utf-8').rstrip('\n').split('\n')
            found.append({'inspected_on': day, 'file': p.name, 'text': '\n'.join(f'{no}: {line}' for no, line in enumerate(lines, 1))})
    if not found:
        return {'error': f'{asset}의 점검 기록이 그 기간에는 없습니다(start={start}, end={end}).',
                'inspected_on': sorted(p.stem.rsplit('_', 1)[1] for p in every if p.stem.rsplit('_', 1)[0] == asset)}
    return {'asset': asset, 'count': len(found), 'records': found}


if __name__ == '__main__':
    serve(name='inspection-records', title='점검 기록 서버')
