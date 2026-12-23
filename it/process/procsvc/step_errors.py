"""흐름 단계가 실패하는 세 가지 꼴 — 런타임(instances)과 승인 뒤 실행 부품(service_parts)이 함께 쓴다."""
from __future__ import annotations


class ServiceExecutionError(RuntimeError):
    """바깥 시스템이 돌려준 답 그대로의 실패(성공한 결과로 제출하지 않는다). result.unreachable = 닿지 않았으면 True(잠시 뒤 다시 한다), 거절이면
    False(다시 해도 같다), 모르면 없음."""
    def __init__(self, result: dict):
        self.result = result
        super().__init__(str(result.get("error") or result.get("detail") or "바깥 시스템이 성공했다고 답하지 않았습니다"))


class ServiceLoopLimit(RuntimeError):
    """사람을 거치지 않고 시스템 단계만 계속 이어진다 — 사람이 되풀이를 끝내는 조건을 봐야 한다."""


class StepNeedsPerson(ValueError):
    """다시 해도 같은 까닭으로 실패하는 단계 — 재시도하지 않고 바로 멈춘다(instances._fail). 글(str)은 무엇이 왜 안 되는가, then 은 사람이 할 일이다.
    예: 이 단계가 등록한 판단의 원인이 앞 단계가 정한 원인과 다르다(앞 단계부터 다시), 승인한 안에 설비 명령이 없다."""
    def __init__(self, reason: str, then: str):
        self.then = then
        super().__init__(reason)


CLOSE_STEP = "이 단계를 [단계 닫기]로 닫으세요."


class CommandNotSent(ValueError):
    """설비 명령을 보내는 중에 연결이 끊겼다 — 설비에 닿았는지 모르므로 다시 보내지 않고, 사건은 이미 책임자 확인으로 넘어갔다. 이 단계의 다음 처리는 그 결과를
    적는 것뿐이라, 기록에 「n초 뒤 다시 합니다」라고 하지 않는다. raw = 연결 오류의 원문(펼쳐 보기에만 남는다)."""
    def __init__(self, raw: str):
        super().__init__("설비 명령을 보내는 중에 연결이 끊겨 설비에 닿았는지 알 수 없습니다. 같은 명령을 다시 보내지 않고 책임자 확인으로 넘깁니다")
        self.raw = raw
