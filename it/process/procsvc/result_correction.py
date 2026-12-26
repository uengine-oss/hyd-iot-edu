"""Form-owned correction guidance; never apply extraction rules to other forms."""
from .handover import AREAS, STATES, label_text

ASK_INSTRUCTIONS = (
    'status는 answered 또는 cannot_answer입니다. answered이면 answer와 evidence를 제출하세요. '
    'evidence의 각 항목은 {"tool": "서버/도구", "query": 실행한 질의 또는 인자, "result": 조회 결과 요약}입니다. '
    'tool에는 실제 서버/도구 이름(또는 mcp__서버__도구)을 쓰세요. SQL·Cypher 같은 질의는 실행한 전체 문자열 그대로, '
    '일반 MCP 도구는 실제 호출의 전체 arguments JSON 객체를 query에 쓰세요. 인자 없는 호출은 {}이며, '
    '중첩 값·숫자·불리언·배열 타입과 생략 여부를 그대로 보존하세요. 성공한 호출만 인용하며 도구·인자·결과를 지어내지 마세요. '
    '근거를 얻지 못했다면 cannot_answer와 reason을 제출하세요.'
)

#: 인계안을 읽는 사람은 처음 온 근무자다. 누가 읽는지 말해 주지 않았을 때 실제 AI 는 표 · 열 이름과 조회 과정을 글에 그대로 옮겼다 — 「야간 정비 시간 12-26 23:06(window_id
#: MW-…, window_starts_at 2026-12-26T14:06:07.422059Z)」, 「TS4 745건, TS2 118건은 샘플이 적습니다」(2026-12-26 11회차 — 두 번 받은 글이 모두 그랬다). 예로 든 날짜와 시각은
#: 수업 데이터에 없는 값으로 둔다 — 있는 값이면 AI 가 읽지 않고 옮겨 적는다
HANDOVER_INSTRUCTIONS = (
    '### 사람이 읽는 글 — handover_summary, 그리고 checks의 finding · next_action\n'
    '방금 출근한 근무자가 설비 앞에 가기 전에 읽는 글입니다. 이 사람은 업무 시스템의 표도, 당신이 무엇을 조회했는지도 보지 않습니다. '
    '읽고 나서 지금 무엇이 어떤 상태이고 무엇부터 해야 하는지 바로 말할 수 있으면 잘 쓴 글입니다. '
    '무엇을 어떤 차례로 몇 문장에 담고 어떤 이름과 번호를 적을지, 스킬이 정한 것은 그대로 따릅니다. 스킬이 정하지 않은 것은 이렇게 씁니다.\n'
    '- 중요한 것부터 짧은 문장으로 씁니다. 요약은 서너 문장, finding과 next_action은 각각 두세 문장이면 대개 충분합니다. 같은 사실을 여러 칸에 되풀이하지 않습니다.\n'
    '- 표 · 열 · 도구 이름과 영문 값, 센서 기호(PS1은 토출 압력으로 씁니다), 조회한 과정(몇 건을 읽었는지, 어느 표로 봤는지, 어떤 도구가 안 됐는지, 기준 시각과 조회한 시각이 몇 분 다른지)은 쓰지 않습니다. '
    '그런 것은 evidence에만 남깁니다. '
    '정비 요청이나 발주처럼 다음 사람이 찾아볼 번호는 적되 한 번이면 됩니다. 이 인계에서 하지 않는 일(발주하지 않습니다 등)은 되풀이해 적지 않습니다.\n'
    '- 시각은 직접 계산하지 않습니다. 업무 시스템이 「03-04 02:10」처럼 적어 둔 것은 한국 시각이니 그대로 쓰고, 도구가 Z나 +00:00을 붙여 준 시각은 그 글자 그대로(2026-03-03T17:10:07Z) 옮깁니다. '
    '읽는 사람에게는 한국 시각(03-04 02:10)으로 바뀌어 보입니다. 설비 값은 언제 본 값인지도 적습니다.\n'
    '- 「야간 정비 시간 03-04 02:10(window_id MW-…)이고 completed_at이 없습니다」라고 쓰면 이 사람은 읽지 못합니다. '
    '「정비는 03-04 02:10 야간 정비 시간에 잡혀 있고 아직 시작하지 않았습니다」라고 씁니다.\n'
    '- 두 기록이 달라 보이면 적기 전에 그 표와 열의 설명(describe_catalog)을 읽어 정말 다른지 봅니다. 정말 다르면 무엇이 어떻게 다르고 누구에게 물으면 풀리는지를 씁니다. '
    '확인하지 못한 것은 어디까지 찾아봤는지(「업무 기록과 센서 값에는 없습니다」)와 누가 어디서 보면 되는지를 씁니다.\n'
    '### 화면과 검사가 읽는 칸\n'
    '- checks의 area와 state는 화면이 항목을 찾는 이름표입니다. 사람이 읽는 글이 아니므로, 언어 규칙이나 스킬이 한국어만 쓰라고 해도 따옴표 안의 글자 그대로 적습니다. '
    f'area에는 {label_text(AREAS)}를 각각 한 번씩, state에는 {label_text(STATES)} 가운데 하나를 적습니다.\n'
    '- 조회하지 못한 사실은 needs_check로 남기고 완료로 추정하지 마세요.\n'
    '- 각 evidence의 tool은 실제 성공한 서버/도구, query는 그 도구를 호출할 때 보낸 인자 그대로입니다. '
    'enterprise/query는 {"sql":"호출에 보낸 SQL 원문"}을 쓰고 응답의 정규화된 statement나 다른 조회의 SQL을 대신 쓰지 마세요. '
    'result에는 실제 응답의 관련 사실만 간결히 적으며 전체 행을 복사할 필요는 없습니다. '
    'checks의 evidence_indices는 해당 항목을 실제로 뒷받침하는 번호만 가리킵니다. '
    '이 인계는 전달 기록이며 설비 조치·정비·발주 완료를 실행하거나 뜻하지 않습니다.'
)


CANDIDATES_INSTRUCTIONS = (
    'candidates 에는 판단 엔진의 조치 후보 결정표가 낸 조치 방법(스킬) id만 한 번씩 적습니다. 결정표가 이 고장 유형 · 조건에 맞는 조치 방법을 '
    '하나도 내지 않았으면 빈 목록을 내지 말고 보류 객체로 제출하고, reason에 어떤 고장 유형에 쓸 조치 방법(정비 절차) 지식이 없는지와 담당자가 '
    '할 일(그 고장의 정비 절차가 든 매뉴얼을 지식에 적재한 뒤 다시 평가)을 적으세요 — 빈 목록은 다음 단계(규정 검토)가 검토할 것이 없습니다.'
)


def instructions(contract):
    if contract == 'action-candidates-v1':return CANDIDATES_INSTRUCTIONS
    if contract == 'ask-answer-v1':return ASK_INSTRUCTIONS
    if contract == 'shift-handover-draft-v1':return HANDOVER_INSTRUCTIONS
    return ''


def guidance(form):
    contract = (form or {}).get('contract')
    if contract == 'manual-source-proposal-v1':
        return ('추출 제안', '원문 검증',
                '이 작업이 앞서 낸 결과(돌려보낸 proposal)를 고쳐 같은 형식으로 다시 제출하세요. 인용(anchor)은 page.text의 '
                '정확한 부분 문자열과 좌표여야 하며, 모든 페이지에 page_reviews가 있어야 합니다. 원문에 없는 절차를 추가하지 마세요.')
    if contract == 'action-candidates-v1':
        return '조치 후보', '후보 계약 검사', '이 작업이 앞서 낸 결과를 고쳐 다시 제출하세요. ' + CANDIDATES_INSTRUCTIONS
    if contract == 'ask-answer-v1':
        return '질문 답변', '답변 계약 검사', ASK_INSTRUCTIONS
    if contract == 'shift-handover-draft-v1':
        return '인계안', '조회 근거 검사', HANDOVER_INSTRUCTIONS
    if contract == 'manual-golden-report-v1':
        return ('문서 질문 보고', '보고 계약 검사',
                '입력 golden_request의 질문에 맞춰 이전 golden_report를 수정하세요. 문서에서 확인한 답과 근거만 제출하고 확인하지 못한 이유를 명시하세요.')
    if contract == 'legacy-meaning-candidates-v1':
        return ('열 의미 후보', '의미 후보 계약 검사',
                '입력 legacy_request의 열에 맞춰 이전 meanings를 수정하세요. 관찰한 원문·표본·주석에 근거한 후보와 확신도를 제출하고 확정하지 마세요.')
    return '작업 결과', '출력 계약 검사', '이전 결과를 해당 폼의 필드와 검사 사유에 맞춰 수정해 다시 제출하세요.'
