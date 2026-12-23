"""바깥 서비스(업무 시스템 · 설비 시뮬레이터)를 부르는 한 곳. 거절한 까닭과 닿지 않은 것을 가려 사람이 읽는 말로 돌려준다.

main(업무 거래 · 되돌리기 · 결함 시뮬레이션)과 instance_mode(흐름 단계의 읽기 · 정비 복구)가 함께 쓴다. 전에는 흐름 단계의 읽기만 따로 불러,
업무 시스템이 끊기면 처리 건에 「내부 오류(URLError)」가, 가상 설비가 거절하면 그 까닭 대신 「시작.bat으로 다시 켜세요」가 남았다."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from hydcommon.words import particle


class ServiceRefused(ValueError):
    """바깥 서비스가 요청을 거절했거나 닿지 않았다. 메시지 = 사람이 읽는 사유(그 서비스가 준 detail 그대로), status = 그 서비스의 HTTP 상태
    (닿지 않았으면 None), raw = 연결 오류의 원문(기록에만 남기고 문장에는 싣지 않는다), detail = 거절한 까닭만(어느 서비스 · 어느 주소인지는 뺀 것)."""
    def __init__(self, message: str, status: int | None = None, raw: str | None = None, detail: str | None = None):
        super().__init__(message)
        self.status, self.raw, self.detail = status, raw, detail

    @property
    def unreachable(self) -> bool:
        """닿지 않았거나 그 서비스가 고장(5xx)이다 — 잠시 뒤 다시 하면 풀릴 수 있다. 거절(4xx)은 다시 보내도 같은 답이다."""
        return self.status is None or self.status >= 500


def call(base: str, label: str, path: str, body: dict | None = None, *, headers: dict | None = None, timeout: float = 10) -> dict:
    """HTTP 한 번(body 가 있으면 POST, 없으면 GET) → JSON. 거절 · 닿지 않음은 ServiceRefused — FastAPI 의 detail(거절 까닭)을 버리지 않는다
    (P5-04: 「HTTP Error 400: Bad Request」만 남아 학생이 정비 시간 · 공급사 거절 까닭을 못 봤다)."""
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(base.rstrip("/") + path, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            detail = json.loads(raw).get("detail", raw)
        except (ValueError, AttributeError):
            detail = raw
        if not isinstance(detail, str):
            detail = json.dumps(detail, ensure_ascii=False)
        raise ServiceRefused(f"{label}{particle(label, '이')} 요청을 거절했습니다(HTTP {e.code}, {path.split('?')[0]}): {detail[:300]}", e.code, detail=detail[:300]) from None
    except OSError as e:
        late = isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)
        why = f"{timeout:g}초 안에 답하지 않았습니다" if late else "꺼져 있거나 다시 켜지는 중입니다"
        raise ServiceRefused(f"{label}에 닿지 못했습니다({why})", raw=f"{path.split('?')[0]}: {type(e).__name__}: {str(e)[:200]}") from None
