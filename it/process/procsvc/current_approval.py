"""Fail-closed adapter to current graph and authoritative source assessment."""
import json
import os
import urllib.error
import urllib.request
from copy import deepcopy


def refused(reasons):
    """승인을 받지 않는 까닭들을 한 문단으로. 까닭마다 한 문장이다."""
    return '지금 조건에서는 이 승인을 받을 수 없습니다. ' + '. '.join(str(r).rstrip('. ') for r in reasons)


class ApprovalReviewRequired(ValueError):
    """A completed source assessment explicitly refuses the saved consent."""
    def __init__(self, report):
        self.report = deepcopy(report)
        super().__init__(refused(report.get('reasons') or ['새 판단과 승인이 필요합니다']))


def _detail(exc):
    """HTTPError 본문의 FastAPI detail(글) — 읽을 수 없으면 None."""
    try:
        detail = json.loads(exc.read()).get('detail')
    except (ValueError, AttributeError, OSError):
        return None
    return str(detail) if detail else None


def check(decision, option, role, consented_at=None):
    """consented_at: 사람이 승인한 시각(ISO). 있으면 검토한 예측의 나이를 그 시각으로 잰다(승인 뒤 전달까지 걸린 몇 초로 거부하지 않는다)."""
    body = dict(decision=decision, option=option, role=role, **({'consented_at': consented_at} if consented_at else {}))
    request = urllib.request.Request(
        os.getenv('AGENT_URL', 'http://agent:8091') + '/api/agent/approval-check',
        data=json.dumps(body, ensure_ascii=False).encode(),
        headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            report = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        # HTTPError 는 OSError 하위라 아래 줄에 먼저 걸려 agent 의 거절 사유가 '원천 연결' 문구로 바뀌었다(audit2 agent 4) — preview() 처럼 detail 을 올린다.
        # 409 = agent assess 가 현재 조건으로 이 승인을 받지 않는다(새 판단 필요). 그 밖의 코드는 검사 자체를 못 한 것(사유를 붙여 보류)
        detail = _detail(exc)
        if exc.code == 409 and detail:
            raise ApprovalReviewRequired({'allowed': False, 'decision': (decision or {}).get('id'), 'option': option,
                                          'reasons': [detail], 'source': 'agent approval-check 409'}) from exc
        raise ValueError(f'지금 조건에서 승인해도 되는지 판단 서비스가 확인하지 못했습니다(응답 {exc.code}{": " + detail if detail else ""}). '
                         '잠시 뒤 다시 승인하고, 계속되면 점검.bat 결과를 확인하세요') from exc
    except (OSError, ValueError) as e:
        raise ValueError('지금 조건에서 승인해도 되는지 확인하는 판단 서비스에 닿지 못했습니다. 잠시 뒤 다시 승인하고, 계속되면 점검.bat 결과를 '
                         '확인하세요') from e
    if not isinstance(report, dict) or report.get('decision') != decision['id'] or report.get('option') != option:
        raise ValueError('지금 조건을 확인한 결과가 승인하려는 안의 것이 아닙니다. 다시 승인하세요')
    return report


def require(checker, decision, option, role, consented_at=None):
    report = checker(decision, option, role, consented_at) if consented_at else checker(decision, option, role)
    if isinstance(report, dict) and report.get('allowed') is False:
        raise ApprovalReviewRequired(report)
    if not isinstance(report, dict) or report.get('allowed') is not True:
        reasons = report.get('reasons') if isinstance(report, dict) else None
        raise ValueError(refused(reasons or ['확인한 결과를 읽을 수 없습니다']))
    return report


def preview(decision, option, parameters):
    request = urllib.request.Request(os.getenv('AGENT_URL','http://agent:8091')+'/api/agent/choice-preview',
        data=json.dumps(dict(decision=decision,option=option,parameters=parameters),ensure_ascii=False).encode(),
        headers={'Content-Type':'application/json'},method='POST')
    try:
        with urllib.request.urlopen(request,timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise ValueError(_detail(exc) or f'지금 조건으로 새 예측을 만들 수 없습니다(판단 서비스 응답 {exc.code})') from exc
    except (OSError,ValueError) as exc:
        raise ValueError('새 예측을 만드는 판단 서비스에 닿지 못했습니다. 잠시 뒤 다시 [예측 다시 보기]를 누르세요') from exc
