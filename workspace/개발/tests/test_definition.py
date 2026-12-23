"""사건 상태 표 · 시한 · 에스컬레이션 사유 문장(procsvc/definition.py) — 상태 · 사유의 사람 이름은 이 한 곳이 갖는다."""
import pytest

from procsvc import definition


def test_사건_기계가_쓰는_모든_상태에_사람_이름이_있고_이름에_개발자_말이_없다():
    """P1-26: 전에는 「action.cmd 발행」 · 「PLC ACK 대기」 · 「ACK DONE」 같은 코드 말이 학생 거절 문장에 그대로 실렸다."""
    states = {s for s, _, _ in definition.STEPS} | set(definition.FAILURE_STATES)
    assert definition.TERMINAL <= states
    for state in states:
        label = definition.state_label(state)
        assert not any(word in label for word in ('action.cmd', 'ACK DONE', 'PLC ACK', 'CLEAR', 's)')), label


def test_표에_없는_사건_상태는_좌표를_붙여_실패한다():
    with pytest.raises(ValueError, match="'NOPE'"):
        definition.state_label('NOPE')


@pytest.mark.parametrize('reason, words, reobserved', [
    ('PLC REJECTED: 보호 정지 중 (리셋만 가능)', '설비가 명령을 거절했습니다(보호 정지 중 (리셋만 가능))', False),
    ('GATEWAY_REJECTED: 설비가 원격 자동 모드가 아니어서 보내지 않았습니다', '명령 관문이 명령을 설비로 보내지 않았습니다(설비가 원격 자동', False),
    ('ACK_TIMEOUT', '설비가 30초 안에 답하지 않아 명령이 실행됐는지 알 수 없습니다', False),
    ('CMD_SEND_FAILED', '설비에 닿았는지 알 수 없습니다', False),
    ('PROCESS_RESTART_REVIEW', '흐름 엔진이 다시 켜져', False),
    ('UNSUPPORTED_RECOVERY_CRITERION', '회복 기준이 없어 효과 확인으로 판정하지 못했습니다', True),
    ('UNSUPPORTED_ALERT_PATTERN', '이 경보를 받는 배포된 흐름이 없어 현장 검토로 넘겼습니다', False),   # 검토 나-4: 「회복 기준이 없어」가 아니다
    ('PROCESS_ENDED: 사람이 닫음', '조치를 끝내지 못하고 처리 건이 끝났습니다(끝난 곳: 사람이 닫음)', False),
    ('TRIPPED_AFTER_ACTION: 과열 인터록 트립', '승인한 뒤 설비가 보호 정지(과열 인터록 트립)했습니다', True),
    ('BUSINESS_OPEN: 가용 재고 4개', '업무 시스템의 값은 아직 그대로입니다(가용 재고 4개)', False),
])
def test_에스컬레이션_사유_코드마다_학생이_읽는_문장이_있다(reason, words, reobserved):
    cause, did_reobserve = definition.escalation_cause(reason)
    assert words in cause and did_reobserve is reobserved


@pytest.mark.parametrize('reason', ['MITIGATION_FAILED', definition.RESULT_REPORT, None])
def test_재관측_미달과_결과_보고가_닫은_사건은_흐름의_보고_틀을_쓴다(reason):
    assert definition.escalation_cause(reason) is None


@pytest.mark.parametrize('kind', sorted(definition.CLOSING))
def test_끝난_사건마다_왜_그렇게_닫았는지_한_문장이_있다(kind):
    text = definition.close_note('CLOSED', None, {'kind': kind, 'detail': '지금 값'})
    assert text and '{' not in text and definition.close_note('RESOLVED', None, {'kind': kind}) is None


def test_효과_확인_미달도_사건에는_까닭_문장이_있다():
    """escalation_cause 는 흐름의 보고 글에 맡기지만(None), 사건 응답의 closeNote 는 사건만 보는 사람에게 말한다."""
    assert definition.close_note('ESCALATED', 'MITIGATION_FAILED', None) == '효과 확인에서 값이 기준 안으로 돌아오지 않았습니다'


@pytest.mark.parametrize('reason, result', [('PLC REJECTED: x', 'REJECTED'), ('GATEWAY_REJECTED: x', 'BLOCKED'), ('ACK_TIMEOUT', 'NO_ANSWER'),
                                            ('CMD_SEND_FAILED', 'NOT_SENT'), ('MITIGATION_FAILED', None), (None, None)])
def test_명령이_실행되지_않았거나_모르는_사유를_가른다(reason, result):
    assert definition.command_result(reason) == result


def test_문장이_없는_사유_코드는_그대로_싣지_않고_실패한다():
    """P1-26: 전에는 모르는 코드를 「사유 UNSUPPORTED_X」로 학생 문장에 그대로 실었다."""
    with pytest.raises(ValueError, match='SOMETHING_NEW'):
        definition.escalation_cause('SOMETHING_NEW')
