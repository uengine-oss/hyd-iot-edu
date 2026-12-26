"""Bound the actual serialized agent response, including nested aggregate cells."""
import json

MAX_CHARS = 20000
#: 줄마다 열 이름을 붙이는 조회 결과의 크기(칸 수). 더 크면 되풀이하는 이름이 결과보다 길어진다
NAMED_CELLS = 240


def size_of(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, default=str))


def checked(value):
    size = size_of(value)
    if size > MAX_CHARS:
        raise ValueError(
            f'조회 결과 {size}자가 응답 한도 {MAX_CHARS}자를 넘었습니다. '
            '일부를 전체 결과로 반환하지 않습니다. 필요한 열·조건·시간 범위를 좁히거나 '
            'DB에서 COUNT/MIN/MAX 등으로 집계하세요. 시계열은 step을 늘리세요.')
    return value


def with_names(result: dict) -> dict:
    """SELECT 결과 하나(columns · rows)의 줄을 {열 이름: 값}으로 바꾼다. 이름과 값이 따로 떨어진 꼴로는 열 26개의 한 줄에서 AI 가 바로 앞 칸의 시각을 「운전시간을
    읽은 시각」이라고 옮겨 적었다(11회차 인계안, 2026-12-26). 결과가 크거나(칸 수 · 이름을 붙이면 응답 한도를 넘음) 이름이 같은 열이 있으면 columns 차례의 값
    목록 그대로 둔다 — 두 꼴을 읽는 곳: 재생의 조회 견주기(worker/ai_replay.py _table) · 흐름 단계가 꺼내는 값(procsvc/effect_parts.py _walk) · 화면의 결과
    표(portal www/mcp.js selectRows)."""
    columns, rows = result['columns'], result['rows']
    if len(columns) * len(rows) > NAMED_CELLS or len(set(columns)) < len(columns):
        return result
    named = dict(result, rows=[dict(zip(columns, row)) for row in rows])
    return named if size_of(named) <= MAX_CHARS else result


#: 도구 응답 봉투 {"result": "error", "error_kind": …} 의 종류 하나 — 쓸 값을 원천에서 아직 받지 못했거나 지식 그래프가 제때 답하지 않았다
#: (아무것도 쓰지 않았고, 같은 인자로 잠시 뒤 다시 부르면 된다). 주는 곳: 판단 도구 서버(dmn_mcp/tools.py), 다시 부르는 곳: 재생 워커(worker/ai_replay.py).
UNAVAILABLE = 'UNAVAILABLE'
