"""도구 응답 한도(common/hydcommon/tool_result.py) — 직렬화한 응답이 20,000자를 넘으면 잘라서 성공처럼 주지 않고 까닭과 함께 거절한다.

글자 수는 실제로 에이전트에게 가는 JSON(한국어는 그대로 — ensure_ascii=False) 기준이다. 시계열 · 업무 MCP · dmn-mcp 도구가 같은 함수를 쓴다.
"""
import json
from datetime import datetime, timezone

import pytest

from hydcommon.tool_result import MAX_CHARS, NAMED_CELLS, checked, size_of, with_names


def _text(n, ch='a'):
    """JSON 으로 n 자가 되는 문자열 하나(따옴표 2자 포함)."""
    return ch * (n - 2)


@pytest.mark.parametrize('value', [
    {'rows': [[1, 'HYD-01', 48.2]], 'row_count': 1},
    _text(MAX_CHARS),                     # 경계: 딱 한도
    _text(MAX_CHARS, '가'),               # 한국어 한 글자는 한 자(\uXXXX 여섯 자가 아니다)
    [],
], ids=['보통 결과', '딱 한도', '한국어 딱 한도', '빈 목록'])
def test_한도_안의_응답은_같은_값을_그대로_돌려준다(value):
    assert len(json.dumps(value, ensure_ascii=False)) <= MAX_CHARS
    assert checked(value) is value


@pytest.mark.parametrize('value, size', [
    (_text(MAX_CHARS + 1), MAX_CHARS + 1),
    (_text(MAX_CHARS + 1, '유'), MAX_CHARS + 1),
    ({'cells': [{'note': _text(1000)} for _ in range(25)]}, None),       # 안쪽 칸이 모여 넘는 경우(집계 칸 포함)
], ids=['한 자 넘음', '한국어 한 자 넘음', '안쪽 칸이 모여 넘음'])
def test_한도를_넘는_응답은_크기와_줄일_방법을_말하며_거절한다(value, size):
    actual = len(json.dumps(value, ensure_ascii=False))
    assert actual > MAX_CHARS and (size is None or actual == size)
    with pytest.raises(ValueError) as caught:
        checked(value)
    message = str(caught.value)
    assert f'{actual}자' in message and f'{MAX_CHARS}자' in message and '좁히거나' in message


def _select(columns, rows):
    return {'statement': 'SELECT …', 'columns': columns, 'rows': rows, 'row_count': len(rows)}


def test_조회_결과의_줄은_값마다_제_열_이름을_달고_온다():
    """11회차 인계안(2026-12-26, 실제 AI): 열 26개의 한 줄이 이름 목록과 값 목록으로 따로 와서, AI 가 due_since 의 시각을 「운전시간을 읽은 시각」으로 옮겨 적었다."""
    row = ['HYD-02', None, '2026-12-26T04:59:23Z', '2026-12-26T05:50:08Z']
    out = with_names(_select(['asset', 'last_done_at', 'due_since', 'pm_read_at'], [row]))
    assert out['rows'] == [{'asset': 'HYD-02', 'last_done_at': None, 'due_since': row[2], 'pm_read_at': row[3]}]
    assert (out['columns'], out['row_count'], out['statement']) == (['asset', 'last_done_at', 'due_since', 'pm_read_at'], 1, 'SELECT …')
    assert with_names(_select(['asset'], []))['rows'] == []                      # 0행도 열 이름은 남는다


@pytest.mark.parametrize('columns, rows', [
    (['a', 'b'], [[i, i] for i in range(NAMED_CELLS // 2 + 1)]),                # 칸이 많다
    (['id', 'id'], [[1, 2]]),                                                   # 이름이 같은 열 — 묶으면 앞의 값이 사라진다
    (['c' * 60 + str(i) for i in range(200)], [['v' * 20] * 200]),               # 이름을 붙이면 응답 한도를 넘는다
], ids=['큰 결과', '이름이 같은 열', '이름을 붙이면 한도를 넘음'])
def test_이름을_붙일_수_없는_결과는_값_목록_그대로이고_되던_조회가_거절되지_않는다(columns, rows):
    result = _select(columns, rows)
    assert size_of(result) <= MAX_CHARS and with_names(result) is result and checked(with_names(result)) is result


def test_JSON_이_아닌_값은_글로_바꿔_센다():
    """DB 시각 · 소수 같은 값도 실제로 나갈 글(str)의 길이로 잰다 — 못 세서 통과시키지 않는다."""
    at = datetime(2026, 10, 30, 5, 0, tzinfo=timezone.utc)
    assert checked({'at': at}) == {'at': at}
    big = [at] * 1000                    # '"2026-10-30 05:00:00+00:00"' 27자 × 1000 + 쉼표 · 괄호
    with pytest.raises(ValueError, match='응답 한도'):
        checked(big)
