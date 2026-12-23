"""Immutable, durable action previews. Creating or loading one grants no consent.

SQLite stores review artifacts before returning them. Approval copies their exact
snapshot into the existing transactional Pg outbox. The work item transaction
owns consumption; retries use that committed outbox, never a mutable preview.
"""
from copy import deepcopy
import hashlib
import json
from uuid import uuid4
from hydcommon.timeutil import now_iso
from .machine import approvable


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
        separators=(',', ':'),allow_nan=False).encode()).hexdigest()


class DecisionReviews:
    def __init__(self, store, book, incidents, evaluate):
        self.store, self.book, self.incidents, self.evaluate = store, book, incidents, evaluate

    def _pending(self, decision_id, option_id):
        d = self.book.get(decision_id)
        # 앞사람이 승인한 안을 다음 사람이 승인하기 전에 지금 조건으로 다시 볼 수 있다(그 사이 예측이 오래됐을 때)
        if not d or d.get('state') in ('REJECTED', 'CLOSED_UNAPPROVED') or (d.get('state') != 'PENDING_APPROVAL' and not d.get('approvals')):
            raise ValueError('승인을 기다리는 판단이 아니라 미리 볼 것이 없습니다')
        inc = self.incidents.get((d.get('origin') or {}).get('incident'))
        if not inc or inc.asset != d.get('asset') or not approvable(inc):
            raise ValueError('이 사건은 지금 승인을 기다리는 상태가 아닙니다')
        if not any(o.get('id')==option_id for o in d.get('options', [])):
            raise ValueError('이 판단에 없는 조치 후보입니다')
        if d.get('approvals') and option_id != d.get('chosen'):
            raise ValueError('앞에서 승인한 안만 다시 확인할 수 있습니다')
        return deepcopy(d)

    @staticmethod
    def _scope(d, option_id, scope):
        expected = dict(decision=d['id'],option=option_id,asset=d['asset'],incident=d['origin']['incident'])
        if any(k in scope and scope[k] != v for k,v in expected.items()):
            raise ValueError('미리 본 안이 이 처리 건의 사건 · 설비와 다릅니다')
        return dict(scope, **expected)

    def create(self, decision_id, option_id, parameters, scope):
        source = self._pending(decision_id, option_id)
        fingerprint = digest(source)
        fresh = self.evaluate(source, option_id, parameters)
        if digest(self._pending(decision_id,option_id)) != fingerprint:
            raise ValueError('미리 보는 동안 판단이 바뀌었습니다. 다시 미리 보세요')
        if (fresh.get('id'),fresh.get('asset'),fresh.get('origin')) != (source['id'],source['asset'],source.get('origin')):
            raise ValueError('새 예측이 고른 판단의 것이 아닙니다. 다시 미리 보세요')
        if len(fresh.get('options', [])) != 1 or fresh['options'][0].get('id') != option_id:
            raise ValueError('새 예측에 고른 조치 후보가 없습니다. 다시 미리 보세요')
        if (fresh['options'][0].get('reviewed_choice') or {}).get('parameters') != parameters:
            raise ValueError('새 예측의 조치 값이 고른 값과 다릅니다. 다시 미리 보세요')
        review_id = 'REV-' + str(uuid4())
        fresh = deepcopy(fresh)
        fresh['original_decision'] = source
        fresh['review_id'] = review_id
        review = {'id':review_id,'created':now_iso(),'scope':self._scope(source,option_id,scope),
                  'source_sha256':fingerprint,'snapshot':fresh,'execution_authorized':False}
        self.store.put_review(review)
        return deepcopy(review)

    def snapshot(self, review_id, decision_id, option_id, scope):
        source = self._pending(decision_id,option_id)
        review = self.store.get_review(review_id)
        if review['scope'] != self._scope(source,option_id,scope):
            raise ValueError('이 단계 · 사건 · 조치 후보를 미리 본 것이 아닙니다. 다시 미리 보세요')
        if review['source_sha256'] != digest(source):
            raise ValueError('판단이 바뀌어 미리 본 내용을 그대로 쓸 수 없습니다. 다시 미리 보세요')
        return deepcopy(review['snapshot'])
