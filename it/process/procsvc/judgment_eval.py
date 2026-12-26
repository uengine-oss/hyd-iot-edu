"""A4 (U6) — AI 판단 채점: 경보 판단(원인 · 조치 카드)을 사람이 적은 정답표에 대어 점수를 내고, 실행 단위로 남겨 지식 고치기 전·후를 비교한다.

회의 L136~138: 온톨로지가 잘 구성됐는지는 "그런 상황을 던졌을 때 진단 · 판단을 정확히 하고 액션까지 수행하는지"로 확인한다.
여기서는 그 확인을 반복 가능하게 만든다.

  정답표  **데이터**다. 코드 · 시드 · 파일에 정답이 없다. 강사 · 수강생이 포털(또는 API)에서 항목을 적어 저장하고, 처음엔 비어 있다.
          항목 = 경보 상황(설비 · 패턴 · 가정 사실) + 기대 원인 · 고장 유형, 1순위로 허용되는 조치, 빠져야 할 조치(제외돼야 / 1순위면 안 됨),
          근거에 있어야 할 지식 id. validate_item()은 모양만 검사하고, 이름이 지식 그래프에 있는지는 eval_api 가 그래프에 묻는다.
  채점    score_judgement(item, judged) — 순수 함수. 원인 적중 · 1순위 허용 · 빠질 조치 미추천 · 근거 포함률 → 가중 합(0~100).
          정답표에 적지 않은 검사(빠질 조치를 비운 항목)는 가중치에서 빼고 나머지로 다시 나눈다 — 검사할 것이 없는 칸을 「맞음」으로 세지 않는다.
          judged 는 normalize_decision()(agent /api/agent/decide 응답 · process 가 받은 판단) 또는 normalize_evaluation()
          (agent /api/agent/evaluate 실행 기록) · worker_judgement()(지난 처리 건의 실제 워커 출력)이 같은 모양으로 만든다.
  반복    aggregate() — 같은 항목 N회의 평균 · 최저 · 최고 · 흔들림(최빈 결과 비율) · 검사마다 N회 중 맞은 수. N회가 모두 같으면
          identical=True(결정론 — 1회와 같다).
  전후    compare(run_a, run_b) — 항목별 점수 변화 + knowledge_diff()로 두 실행 사이 지식 그래프에서 끊긴 · 생긴 관계와 바뀐 항목(E5).
순수 로직이다(네트워크 · DB 없음). 저장소(PgEvalStore)만 I/O 를 한다.
"""
from __future__ import annotations

from hydcommon.words import particle
import hashlib
import json
import re
import statistics
from collections import Counter
from datetime import datetime, timezone
from uuid import uuid4

from . import decisions

DEFAULT_WEIGHTS = {'cause': 0.3, 'top': 0.3, 'forbidden': 0.2, 'evidence': 0.2}
FORBIDDEN_EXPECTS = ('excluded', 'not_recommended')
PATHS = ('decide', 'evaluate', 'worker')
MAX_REPEATS = 10
NOT_JUDGED = ('WITHHELD', 'ERROR', 'EMPTY', 'FAILED', 'REJECTED_BY_GUARDRAIL')
ITEM_ID = re.compile(r'^[a-z0-9][a-z0-9-]{1,63}$')
#: 판단 경로마다 화면에 그대로 보이는 안내(학생 말 — 서비스 주소 · 개발 낱말 없이)
PATH_NOTES = {
    'decide': '규칙 판단: AI 모델 없이 판단 규칙만으로 계산합니다. 같은 지식과 같은 값이면 결과가 늘 같아 한 번이면 충분합니다. 여러 번 돌리면 그 사이 '
              '설비 값이 바뀌었을 때 결과가 달라지는지 봅니다. 정답표의 가정 사실을 그대로 넣습니다.',
    'evaluate': '규칙 읽기 평가: AI 모델 없이 경보 한 건을 근거 조회, 원인, 조치 후보, 안전 규칙 검사까지 차례로 계산하고, 판단은 등록하지 않습니다. '
                '지금 설비와 업무 DB의 값을 쓰며, 정답표의 가정 사실과 다르면 항목에 표시합니다.',
    'worker': '지난 처리 건: 처리 건에서 AI 에이전트가 등록한 조치 판단과 그때의 원인 진단 · 근거를 채점합니다. 같은 항목에 맞는 처리 건이 '
              '여럿이면 묶어서 결과가 매번 같은지 봅니다.',
}
#: 지식으로 세지 않는 노드 — 실행 기록(배포 판본 · 처리 건 · 작업 · 실행 담당자)과 내부 기록(투영 잠금 · 편집 영수증 · 적재 이력). 지식 지도가
#: 그리지 않는 것과 같은 목록이다(it/neo4j/templates/t0_graph_nodes.cypher · t0_graph_edges.cypher 의 hidden — 같은 목록인지는 실제 그래프로
#: 재는 시험이 지킨다: test_judgment_eval.py). 전에는 적재 이력 다섯만 빼서, 질문 하나만 해도 그 실행 기록 노드가 「지식 항목 647 → 651」로
#: 세어지고 전 · 후 비교에 지식 변화로 나왔다(홈 · 지식 지도는 같은 그래프를 349로 말했다).
NOT_KNOWLEDGE_LABELS = ['FlowNode', 'ProcessVersion', 'ProcessInstance', 'WorkItem', 'ExecutionActor', 'IngestionControl', 'IngestionBatch',
                        'ExecutionProjection', 'CaseProjection', 'KnowledgeEdit', 'ManualIngestionDocument', 'ManualIngestionBatch']
#: 이 수가 세는 범위 — 지식 지도는 고른 설비 하나로 보이므로 수가 다르다(같은 정의, 다른 범위). 화면이 수 옆에 이 말을 붙인다.
KNOWLEDGE_SCOPE = '지식 지도에 보이는 항목과 연결 — 가상 설비 3기 전체(실행 기록 · 적재 이력은 세지 않음)'
SNAPSHOT_CAP = 50000


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def _canon(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(',', ':'))


def _digest(value, n: int = 12) -> str:
    return hashlib.sha256(_canon(value).encode()).hexdigest()[:n]


# ---------------------------------------------------------------- 정답표 항목 (데이터)
SCORED_FIELDS = ('asset', 'pattern', 'facts', 'expected', 'allowed_top', 'forbidden', 'required_evidence')


def validate_item(item: dict) -> dict:
    """정답표 항목 하나의 모양 검사 → 정리된 항목. 좌표(field)를 붙인 ValueError 로 거부한다 — 빈 정답으로 채점이 '성공'하지 않도록."""
    if not isinstance(item, dict):
        raise ValueError('정답표 항목의 형식이 맞지 않습니다')
    iid = str(item.get('id') or '').strip()
    if not ITEM_ID.match(iid):
        raise ValueError('항목 이름은 영문 소문자 · 숫자 · 하이픈 2~64자여야 합니다 (예: cooler-auto)')
    out = {'id': iid}
    for key, label in (('title', '제목'), ('asset', '설비'), ('pattern', '이상 패턴')):
        v = item.get(key)
        if not isinstance(v, str) or not v.strip():
            raise ValueError(f'{label} 칸이 비어 있습니다')
        out[key] = v.strip()
    facts = item.get('facts', {})
    if not isinstance(facts, dict):
        raise ValueError('가정 사실은 이름 → 값 묶음이어야 합니다 (가정 사실이 없으면 비워 두세요)')
    out['facts'] = {str(k): v for k, v in facts.items() if v is not None and v != ''}
    exp = item.get('expected')
    if not isinstance(exp, dict) or not str(exp.get('cause') or '').startswith('cause:') or not str(exp.get('failure_mode') or '').startswith('fm:'):
        raise ValueError('기대 원인과 고장 유형을 모두 고르세요')
    out['expected'] = {'cause': exp['cause'].strip(), 'failure_mode': exp['failure_mode'].strip()}
    allowed = item.get('allowed_top')
    if not isinstance(allowed, list) or not allowed or any(not isinstance(s, str) or not s.startswith('skill:') for s in allowed):
        raise ValueError('1순위로 허용되는 조치를 하나 이상 고르세요')
    out['allowed_top'] = list(dict.fromkeys(s.strip() for s in allowed))
    forbidden = item.get('forbidden') or []
    if not isinstance(forbidden, list):
        raise ValueError('빠져야 할 조치는 목록이어야 합니다')
    out['forbidden'] = []
    for j, f in enumerate(forbidden):
        if not isinstance(f, dict) or not str(f.get('skill') or '').startswith('skill:') or f.get('expect') not in FORBIDDEN_EXPECTS:
            raise ValueError(f"빠져야 할 조치 {j + 1}번째 줄에 조치와 기대(제외돼야 함 · 1순위면 안 됨)를 모두 고르세요")
        if f['skill'] in out['allowed_top']:
            raise ValueError(f"빠져야 할 조치 {j + 1}번째 줄의 '{f['skill']}'{particle(f['skill'], '이')} 1순위로 허용되는 조치에도 있습니다")
        if f.get('rule') is not None and not str(f['rule']).startswith('rule:'):
            raise ValueError(f'빠져야 할 조치 {j + 1}번째 줄의 근거 규칙은 규칙 가운데서 고르세요')
        out['forbidden'].append({k: f[k] for k in ('skill', 'expect', 'rule', 'why') if f.get(k)})
    if len({f['skill'] for f in out['forbidden']}) != len(out['forbidden']):
        raise ValueError('빠져야 할 조치에 같은 조치가 두 번 있습니다')
    req = item.get('required_evidence')
    if not isinstance(req, list) or not req or any(not isinstance(r, str) or not r.strip() for r in req):
        raise ValueError('근거에 있어야 할 지식을 하나 이상 고르세요')
    out['required_evidence'] = list(dict.fromkeys(r.strip() for r in req))
    out['note'] = str(item.get('note') or '')[:500]
    return out


def item_hash(item: dict) -> str:
    """채점에 쓰이는 필드만의 지문. 정답표를 고친 뒤의 실행과 고치기 전 실행을 비교하면 compare()가 '정답표 바뀜'으로 표시한다."""
    return _digest({k: item.get(k) for k in SCORED_FIELDS})


#: 정답표 칸마다 고를 수 있는 지식 항목의 id 접두어 — validate_item 이 칸마다 받는 접두어와 같다(근거 칸은 증거 · 규칙 · 매뉴얼 절).
CHOICE_KINDS = {'cause': ('cause:',), 'fm': ('fm:',), 'skill': ('skill:',), 'evidence': ('evd:', 'rule:', 'ks:'), 'rule': ('rule:',)}
CHOICES_Q = '''
MATCH (n) WHERE n.id IS NOT NULL AND any(p IN $prefixes WHERE n.id STARTS WITH p) AND NONE(l IN labels(n) WHERE l IN $skip)
RETURN n.id AS id, properties(n) AS props ORDER BY n.id
'''


def choice_prefixes() -> list[str]:
    return sorted({p for ps in CHOICE_KINDS.values() for p in ps})


def golden_choices(rows: list[dict]) -> dict:
    """그래프에서 읽은 항목(id · props) → 정답표 칸마다 고를 수 있는 것 [{id, name}].
    저장할 때 「그래프에 있는 id 인가」(eval_api.unknown_ids)로 거르는 것과 같은 재료라, 여기에 나온 것은 고르면 저장된다.
    이름은 지식 지도와 같은 차례(_node_name)이고, 이름 칸이 없는 규칙은 설명(annotation)이다. 이름이 없으면 None — 화면이 종류로 부른다.
    조치 방법 가운데 판단이 후보로 삼지 않는 것(참고 절차 · 업무 거래 · 실행하지 않는 절차 — t2_skills.cypher 의 조건)에는 reference 를 단다:
    화면은 그것을 고르는 목록에서 빼고(정답 90개 가운데 진짜 조치가 19개였다), 이미 적힌 항목의 이름을 보일 때만 쓴다."""
    out = {kind: [] for kind in CHOICE_KINDS}
    for row in rows:
        props = row.get('props') or {}
        note = props.get('annotation')
        name = _node_name(props) or (note.strip()[:120] if isinstance(note, str) and note.strip() else None)
        never_option = props.get('kind') in ('reference', 'transaction') or props.get('executable') is False
        for kind, prefixes in CHOICE_KINDS.items():
            if str(row['id']).startswith(prefixes):
                out[kind].append({'id': row['id'], 'name': name} | ({'reference': True} if kind == 'skill' and never_option else {}))
    return out


def referenced_ids(item: dict) -> list[str]:
    """항목이 인용하는 지식 id 전부 (eval_api 가 그래프에 있는지 묻는다). 설비 · 패턴 이름은 agent 가 판단 때 확인한다."""
    out = [item['expected']['cause'], item['expected']['failure_mode'], *item['allowed_top'], *item['required_evidence']]
    for f in item.get('forbidden') or []:
        out.append(f['skill'])
        if f.get('rule'):
            out.append(f['rule'])
    return list(dict.fromkeys(out))


# ---------------------------------------------------------------- 판단 결과를 한 모양으로
def _cited_from_options(options: list[dict]) -> set[str]:
    ids: set[str] = set()
    for o in options or []:
        for key in ('selectedBy', 'violations', 'penalties', 'warnings'):
            for r in o.get(key) or []:
                if r.get('rule'):
                    ids.add(r['rule'])
                ids.update(s for s in (r.get('sources') or []) if isinstance(s, str))
        if o.get('sopId'):
            ids.add(o['sopId'])
        for s in o.get('steps') or []:
            m = s.get('manual') if isinstance(s, dict) else None
            if isinstance(m, dict) and m.get('ref'):
                ids.add(m['ref'])
    return ids


def normalize_decision(decision: dict, causes: list[dict] | None = None, extra_cited: list[str] | None = None) -> dict:
    """agent /api/agent/decide 응답(causes 포함) 또는 process 가 받은 조치 판단(book: options · recommended · facts) → 채점 입력.
    원인은 causes[0](점수순)에서, 없으면 판단 origin/facts 의 cause 에서 읽는다."""
    result = decision.get('result') if isinstance(decision.get('result'), dict) else decision
    options = result.get('options') or []
    causes = causes if causes is not None else decision.get('causes') or []
    top = causes[0] if causes else None
    facts = decision.get('facts') or {}
    origin = decision.get('origin') or {}
    cause = (top or {}).get('id') or facts.get('cause') or origin.get('cause')
    fm = (top or {}).get('failureModeId') or facts.get('failure_mode') or origin.get('failureMode')
    cited: set[str] = set()
    for c in causes:
        for e in c.get('evidence') or []:
            if e.get('passed') is True and e.get('id'):
                cited.add(e['id'])
    cited |= _cited_from_options(options)
    rr = result.get('rankRule')
    if isinstance(rr, dict):
        if rr.get('rule'):
            cited.add(rr['rule'])
        cited.update(s for s in (rr.get('sources') or []) if isinstance(s, str))
    for t in result.get('trace') or []:
        if t.get('fired') and t.get('rule'):
            cited.add(t['rule'])
    cited.update(x for x in (extra_cited or []) if isinstance(x, str))
    status = decision.get('status') or ('EVALUATED' if options else 'EMPTY')
    recommended = result.get('recommended') or decision.get('recommended')
    return {'status': status, 'cause': cause, 'failure_mode': fm, 'recommended': recommended,
            'options': [{'id': o.get('id'), 'rank': o.get('rank'), 'feasible': bool(o.get('feasible')), 'score': o.get('score'),
                         'violations': [v.get('rule') for v in o.get('violations') or []]} for o in options],
            'cited': sorted(cited), 'facts_used': {k: v for k, v in facts.items() if k not in ('cause', 'failure_mode')},
            'decision_id': decision.get('id'), 'reason': decision.get('error')}


def normalize_evaluation(run: dict) -> dict:
    """agent /api/agent/evaluate 의 실행 기록(run.to_dict) → 채점 입력. 원인 · 근거는 가이드 카드에서, 조치 순위는 run.evaluation 에서."""
    status = run.get('status')
    if status != 'EVALUATED' or not isinstance(run.get('evaluation'), dict):
        reason = run.get('error') or ((run.get('card') or {}).get('summary')) or '에이전트가 판단을 내지 못했습니다'
        return withheld(str(reason), status='WITHHELD' if status in ('WITHHELD', None) else
                        'REJECTED_BY_GUARDRAIL' if status == 'REJECTED_BY_GUARDRAIL' else 'ERROR')
    card = run.get('card') or {}
    j = normalize_decision(run['evaluation'], causes=card.get('causes') or [], extra_cited=card.get('citations') or [])
    j['status'] = 'EVALUATED' if j['options'] else 'EMPTY'
    j['run_id'] = run.get('id')
    return j


def withheld(reason: str, status: str = 'WITHHELD') -> dict:
    return {'status': status, 'cause': None, 'failure_mode': None, 'recommended': None, 'options': [], 'cited': [], 'facts_used': {},
            'decision_id': None, 'reason': reason}


# ---------------------------------------------------------------- 채점 (순수 함수)
def score_judgement(item: dict, judged: dict, weights: dict | None = None) -> dict:
    """정답표 항목 하나 × 판단 하나 → 점수(0~100)와 검사 네 칸. 판단이 없으면(보류 · 오류 · 안전 규칙 중단) 0점이다(부분 점수 없음).
    정답표가 적지 않은 검사(빠질 조치 없음)는 점수에서 빼고 나머지 가중치로 다시 나눈다(만점 100 그대로) — 빈 검사를 「맞음」으로 세지 않는다."""
    w = weights or DEFAULT_WEIGHTS
    exp = item['expected']
    by_id = {o['id']: o for o in judged.get('options') or []}
    rec = judged.get('recommended')
    cause_ok = judged.get('cause') == exp['cause'] and judged.get('failure_mode') == exp['failure_mode']
    top_ok = bool(rec) and rec in item['allowed_top']
    details = []
    for f in item.get('forbidden') or []:
        o = by_id.get(f['skill'])
        if f['expect'] == 'excluded':
            ok = o is None or (not o['feasible'])              # 후보에 없거나(원인 한정으로 걸러짐) 규칙으로 제외됐다
            got = '조치 후보에 없음' if o is None else ('제외됨(' + ', '.join(x for x in o['violations'] if x) + ')' if not o['feasible'] else f"제외되지 않고 {o['rank']}순위")
        else:
            ok = rec != f['skill']
            got = '1순위로 추천함' if rec == f['skill'] else ('조치 후보에 없음' if o is None else f"{o['rank']}순위" if o['feasible'] else '제외됨')
        details.append({'skill': f['skill'], 'expect': f['expect'], 'rule': f.get('rule'), 'ok': ok, 'got': got})
    forbidden_ratio = (sum(d['ok'] for d in details) / len(details)) if details else None   # None = 정답표가 이 검사를 적지 않음
    cited = set(judged.get('cited') or [])
    found = [e for e in item['required_evidence'] if e in cited]
    missing = [e for e in item['required_evidence'] if e not in cited]
    evidence_ratio = len(found) / len(item['required_evidence'])
    if judged.get('status') in NOT_JUDGED:
        cause_ok = top_ok = False
        evidence_ratio = 0.0
        forbidden_ratio = None if forbidden_ratio is None else 0.0     # 정답표가 적지 않은 검사는 판단이 없어도 점수 밖이다
        details = [dict(d, ok=False, got='판단 없음') for d in details]
    used = judged.get('facts_used') or {}
    mismatch = [{'key': k, 'want': v, 'got': used.get(k)} for k, v in (item.get('facts') or {}).items() if k in used and used[k] != v]
    parts = {'cause': float(cause_ok), 'top': float(top_ok), 'forbidden': forbidden_ratio, 'evidence': evidence_ratio}
    scored = {k: v for k, v in parts.items() if v is not None}
    score = 100 * sum(w[k] * v for k, v in scored.items()) / sum(w[k] for k in scored)
    return {'score': round(score, 1), 'status': judged.get('status'), 'reason': judged.get('reason'),
            'outcome': f"{judged.get('cause') or '-'} → {rec or '-'}",
            'checks': {'cause': {'ok': cause_ok, 'got': judged.get('cause'), 'got_failure_mode': judged.get('failure_mode'), 'want': exp['cause'], 'want_failure_mode': exp['failure_mode']},
                       'top': {'ok': top_ok, 'got': rec, 'allowed': list(item['allowed_top']),
                               'order': [f"{o['rank']}. {o['id']}" + ('' if o['feasible'] else ' (제외)') for o in judged.get('options') or []]},
                       'forbidden': {'ok': True if forbidden_ratio is None else forbidden_ratio == 1.0,
                                     'ratio': None if forbidden_ratio is None else round(forbidden_ratio, 3), 'scored': forbidden_ratio is not None,
                                     'detail': details},
                       'evidence': {'ok': evidence_ratio == 1.0, 'ratio': round(evidence_ratio, 3), 'found': found, 'missing': missing}},
            'facts_mismatch': mismatch, 'decision_id': judged.get('decision_id'), 'run_id': judged.get('run_id')}


def aggregate(item: dict, judged_runs: list[dict], weights: dict | None = None, *, deterministic: bool = False) -> dict:
    """같은 항목 N회 → 평균 · 최저 · 최고 · 흔들림 · 검사마다 N회 중 맞은 수(check_hits). checks 는 마지막 회차의 검사(상세 줄)다.
    identical=True 면 N회가 모두 같은 결과 · 같은 점수(결정론 — 1회와 같다)."""
    if not judged_runs:
        raise ValueError(f"항목 {item['id']} 의 판단 결과가 없습니다")
    runs = [score_judgement(item, j, weights) for j in judged_runs]
    outcomes = Counter(r['outcome'] for r in runs)
    modal, modal_n = outcomes.most_common(1)[0]
    scores = [r['score'] for r in runs]
    last = runs[-1]
    return {'item': item['id'], 'title': item['title'], 'asset': item['asset'], 'pattern': item['pattern'], 'facts': item.get('facts') or {},
            'item_hash': item_hash(item), 'expected': {k: item[k] for k in ('expected', 'allowed_top', 'forbidden', 'required_evidence')},
            'repeats': len(runs), 'score': round(statistics.fmean(scores), 1), 'min': min(scores), 'max': max(scores),
            'stability': round(modal_n / len(runs), 3), 'modal_outcome': modal, 'outcomes': dict(outcomes),
            'identical': len(outcomes) == 1 and min(scores) == max(scores), 'deterministic': deterministic,
            'checks': last['checks'], 'check_hits': {c: sum(1 for r in runs if r['checks'][c]['ok']) for c in last['checks']},
            'status': last['status'], 'reason': last['reason'], 'facts_mismatch': last['facts_mismatch'], 'runs': runs}


def summarize(results: list[dict]) -> dict:
    if not results:
        raise ValueError('채점할 항목이 없습니다')
    scores = [r['score'] for r in results]
    return {'items': len(results), 'score': round(statistics.fmean(scores), 1), 'perfect': sum(1 for s in scores if s >= 100),
            'withheld': sum(1 for r in results if r['status'] in NOT_JUDGED),
            'unstable': sum(1 for r in results if r['stability'] < 1.0),
            'cause_hits': sum(1 for r in results if r['checks']['cause']['ok']), 'top_ok': sum(1 for r in results if r['checks']['top']['ok']),
            'forbidden_ok': sum(1 for r in results if r['checks']['forbidden']['ok']), 'evidence_ok': sum(1 for r in results if r['checks']['evidence']['ok'])}


def new_run(*, path: str, by: str, repeats: int, knowledge: dict, results: list[dict], note: str | None = None) -> dict:
    if path not in PATHS:
        raise ValueError(f"path는 {' | '.join(PATHS)} 중 하나입니다")
    if not isinstance(by, str) or not by.strip():
        raise ValueError('누가 실행했는지(by)가 필요합니다')
    rid = 'EVAL-' + datetime.now(timezone.utc).strftime('%m%d-%H%M%S') + '-' + uuid4().hex[:4]
    return {'id': rid, 'created': _now(), 'by': by.strip()[:120], 'path': path, 'repeats': repeats,
            'golden_version': _digest(sorted(r['item_hash'] for r in results)),
            'knowledge': knowledge, 'summary': summarize(results), 'items': results, 'note': (note or '')[:500]}


# ---------------------------------------------------------------- 지식 상태 (E5: 관계 하나 끊기 · 매뉴얼 하나 더 넣기)
KNOWLEDGE_Q = '''
MATCH (n) WHERE NONE(l IN labels(n) WHERE l IN $skip) WITH count(n) AS nodes
OPTIONAL MATCH (a)-[r]->(b) WHERE NONE(l IN labels(a) + labels(b) WHERE l IN $skip) WITH nodes, count(r) AS rels
OPTIONAL MATCH (k:Skill) WITH nodes, rels, count(k) AS skills
OPTIONAL MATCH (ru:Rule) WITH nodes, rels, skills, count(ru) AS rules
OPTIONAL MATCH (mb:ManualIngestionBatch) WITH nodes, rels, skills, rules, max(mb.createdAt) AS manual_at, count(mb) AS manual_batches
OPTIONAL MATCH (ib:IngestionBatch) WITH nodes, rels, skills, rules, manual_at, manual_batches, max(ib.createdAt) AS ddl_at
OPTIONAL MATCH (e:KnowledgeEdit) WITH nodes, rels, skills, rules, manual_at, manual_batches, ddl_at, max(toString(e.created_at)) AS edit_at, count(e) AS edits
RETURN nodes, rels, skills, rules, manual_at, manual_batches, ddl_at, edit_at, edits
'''
KNOWLEDGE_RELS_Q = '''
MATCH (a)-[r]->(b) WHERE a.id IS NOT NULL AND b.id IS NOT NULL AND NONE(l IN labels(a) + labels(b) WHERE l IN $skip)
RETURN a.id AS a, type(r) AS t, b.id AS b
'''
KNOWLEDGE_NODES_Q = '''
MATCH (n) WHERE n.id IS NOT NULL AND NONE(l IN labels(n) WHERE l IN $skip)
RETURN n.id AS id, labels(n) AS labels, properties(n) AS props
'''


def knowledge_state(rows: list[dict], rels: list[dict] | None = None, nodes: list[dict] | None = None) -> dict:
    """그래프 읽은 결과 → 실행에 붙일 지식 상태.
    fingerprint 는 관계 (id)-[유형]->(id) 전부와 항목 속성의 지문이라, 기록이 남지 않는 변경(Neo4j Browser 에서 관계 하나 끊기)도 잡는다.
    snapshot(관계 목록 · 항목별 지문)은 compare()가 무엇이 바뀌었는지 보여 주려고 남긴다. 변경 시각 기록이 없으면 지어내지 않는다."""
    if not rows:
        raise ValueError('지식 그래프에서 상태를 읽지 못했습니다')
    r = rows[0]
    stamps = [str(r[k]) for k in ('manual_at', 'ddl_at', 'edit_at') if r.get(k)]
    rel_keys = sorted({f"{x['a']}|{x['t']}|{x['b']}" for x in rels or []})
    node_fp = {str(x['id']): _digest([sorted(x.get('labels') or []), x.get('props') or {}], 10) for x in nodes or []}
    names = {str(x['id']): _node_name(x.get('props') or {}) for x in nodes or []}
    out = {'nodes': r.get('nodes'), 'relationships': r.get('rels'), 'scope': KNOWLEDGE_SCOPE, 'skills': r.get('skills'), 'rules': r.get('rules'),
           'manual_batches': r.get('manual_batches'), 'edits': r.get('edits'),
           'last_change': max(stamps) if stamps else None, 'last_change_note': None if stamps else '변경 기록 없음(처음 지식 그대로이거나 기록을 남기지 않고 고침)',
           'fingerprint': _digest([rel_keys, sorted(node_fp.items())]) if rels is not None and nodes is not None else None,
           'read_at': _now()}
    if rels is not None and nodes is not None and len(rel_keys) + len(node_fp) <= SNAPSHOT_CAP:
        out['snapshot'] = {'rels': rel_keys, 'nodes': node_fp, 'names': {k: v for k, v in names.items() if v}}
    return out


def _node_name(props: dict) -> str | None:
    """항목의 이름(지식 지도와 같은 차례: name · title · text · ref) — 없으면 None(화면이 id 를 보인다)."""
    for key in ('name', 'title', 'text', 'ref'):
        if isinstance(props.get(key), str) and props[key].strip():
            return props[key].strip()[:120]
    return None


def public_knowledge(k: dict | None) -> dict:
    return {key: v for key, v in (k or {}).items() if key != 'snapshot'}


def knowledge_diff(a: dict | None, b: dict | None, limit: int = 50) -> dict:
    """두 실행의 지식 상태 차이. 끊긴 · 생긴 관계와 생긴 · 없어진 · 속성이 바뀐 항목(id)."""
    a, b = a or {}, b or {}
    out = {'changed': bool(a.get('fingerprint') and b.get('fingerprint') and a['fingerprint'] != b['fingerprint']),
           'comparable': bool(a.get('fingerprint') and b.get('fingerprint')),
           'nodes': [a.get('nodes'), b.get('nodes')], 'relationships': [a.get('relationships'), b.get('relationships')],
           'last_change': [a.get('last_change'), b.get('last_change')]}
    sa, sb = a.get('snapshot'), b.get('snapshot')
    if not out['comparable']:
        out['note'] = '한쪽 실행에 지식 그래프의 기록이 없어 무엇이 바뀌었는지 비교할 수 없습니다.'
        return out
    if not (sa and sb):
        out['note'] = '지식 그래프가 바뀌었는지만 비교했습니다. 그래프가 커서 무엇이 바뀌었는지는 남기지 않았습니다.'
        return out
    ra, rb = set(sa['rels']), set(sb['rels'])
    na, nb = sa['nodes'], sb['nodes']

    def rel(s):
        x, t, y = s.split('|', 2)
        return {'from': x, 'type': t, 'to': y}
    removed, added = sorted(ra - rb), sorted(rb - ra)
    known = dict(sa.get('names') or {}, **(sb.get('names') or {}))        # 바뀐 내용을 id 가 아니라 이름으로 보이게(이름이 있는 항목만)
    out.update(removed_rels=[rel(s) for s in removed[:limit]], added_rels=[rel(s) for s in added[:limit]],
               removed_nodes=sorted(set(na) - set(nb))[:limit], added_nodes=sorted(set(nb) - set(na))[:limit],
               changed_nodes=sorted(k for k in set(na) & set(nb) if na[k] != nb[k])[:limit],
               counts={'removed_rels': len(removed), 'added_rels': len(added), 'removed_nodes': len(set(na) - set(nb)),
                       'added_nodes': len(set(nb) - set(na)), 'changed_nodes': sum(1 for k in set(na) & set(nb) if na[k] != nb[k])})
    shown = {x for row in out['removed_rels'] + out['added_rels'] for x in (row['from'], row['to'])} \
        | set(out['removed_nodes']) | set(out['added_nodes']) | set(out['changed_nodes'])
    out['names'] = {i: known[i] for i in sorted(shown) if i in known}
    return out


# ---------------------------------------------------------------- 전후 비교
RUN_HEAD = ('id', 'created', 'by', 'path', 'repeats', 'note', 'summary')


def compare(a: dict, b: dict) -> dict:
    """a = 전(before), b = 후(after). 두 실행에 다 있는 항목만 비교하고 한쪽에만 있는 항목은 따로 적는다.
    정답표 항목을 두 실행 사이에 고쳤으면 golden_changed=True — 점수 변화가 지식 때문인지 정답 때문인지 가린다."""
    ia = {r['item']: r for r in a['items']}
    ib = {r['item']: r for r in b['items']}
    order = [x['item'] for x in b['items']]
    rows = []
    for key in sorted(set(ia) & set(ib), key=order.index):
        ra, rb = ia[key], ib[key]
        changed = [{'check': c, 'before': ra['checks'][c]['ok'], 'after': rb['checks'][c]['ok']}
                   for c in ('cause', 'top', 'forbidden', 'evidence') if ra['checks'][c]['ok'] != rb['checks'][c]['ok']]
        rows.append({'item': key, 'title': rb['title'], 'before': ra['score'], 'after': rb['score'], 'delta': round(rb['score'] - ra['score'], 1),
                     'stability_before': ra['stability'], 'stability_after': rb['stability'],
                     'outcome_before': ra['modal_outcome'], 'outcome_after': rb['modal_outcome'], 'changed': changed,
                     'evidence_lost': [e for e in ra['checks']['evidence']['found'] if e in rb['checks']['evidence']['missing']],
                     'evidence_gained': [e for e in rb['checks']['evidence']['found'] if e in ra['checks']['evidence']['missing']],
                     'golden_changed': ra.get('item_hash') != rb.get('item_hash'),
                     'verdict': 'improved' if rb['score'] > ra['score'] else 'regressed' if rb['score'] < ra['score'] else 'same'})
    kd = knowledge_diff(a.get('knowledge'), b.get('knowledge'))
    return {'before': {**{k: a.get(k) for k in RUN_HEAD}, 'knowledge': public_knowledge(a.get('knowledge'))},
            'after': {**{k: b.get(k) for k in RUN_HEAD}, 'knowledge': public_knowledge(b.get('knowledge'))},
            'rows': rows, 'only_before': sorted(set(ia) - set(ib)), 'only_after': sorted(set(ib) - set(ia)),
            'item_titles': {key: (ia.get(key) or ib.get(key) or {}).get('title') for key in sorted(set(ia) ^ set(ib))},   # 한쪽에만 있는 항목의 제목
            'improved': sum(r['verdict'] == 'improved' for r in rows), 'regressed': sum(r['verdict'] == 'regressed' for r in rows),
            'same': sum(r['verdict'] == 'same' for r in rows), 'golden_changed': [r['item'] for r in rows if r['golden_changed']],
            'delta': round(statistics.fmean([r['after'] for r in rows]) - statistics.fmean([r['before'] for r in rows]), 1) if rows else None,
            'knowledge': kd, 'knowledge_changed': kd['changed']}


# ---------------------------------------------------------------- 실제 워커 경로: 지난 처리 건 고르기
#: 정답표에 적는 가정 사실 가운데 기본 제공 현장(가상 설비 · 모의 업무 시스템)의 넷 — 값의 영역(운전 모드 · 설비 상태의 값)이 그 설비의 것이라 선택지를
#: 여기 둔다. 화면의 칸은 fact_choices 가 이 넷에 지금 지식의 표 · 열에 이은 판단 입력을 더해 정한다.
FACT_CHOICES = {
    'plc_mode': {'label': '운전 모드', 'choices': [['REMOTE_AUTO', '원격 자동'], ['REMOTE_MANUAL', '원격 수동'], ['LOCAL', '현장 제어']]},
    'plc_state': {'label': '설비 상태', 'choices': [['RUN', '운전 중'], ['TRIP', '보호 정지']]},
    'standby_ready': {'label': '예비 펌프', 'choices': [[True, '쓸 수 있음'], [False, '정비 중']]},
    'fan100_hours': {'label': '팬 100 % 연속 운전 (시간)', 'number': True, 'min': 0},
}
FACT_KEYS = tuple(FACT_CHOICES)
#: 업무 DB 의 표 · 열에 이은 판단 입력(지식 › 데이터 원천에서 표 정의를 적재해 만든 것 — 학생이 얹는 판단 입력)
BOUND_INPUTS_Q = '''
MATCH (i:InputData) WHERE i.variable IS NOT NULL AND i.table IS NOT NULL AND i.column IS NOT NULL
RETURN i.variable AS variable, i.name AS name, i.typeRef AS typeRef ORDER BY i.variable
'''


def fact_choices(bound: list[dict]) -> dict:
    """정답표의 가정 사실 칸 {변수: {label, choices | number | text}} — 기본 제공 현장의 넷(FACT_CHOICES)에, 지금 지식에서 업무 DB 표 · 열에 이은
    판단 입력(bound — BOUND_INPUTS_Q 의 행)을 그 형식의 칸으로 더한다. 전에는 화면이 넷만 고르게 해, 학생이 표 정의를 적재해 만든 자기 판단 입력을
    가정 사실로 적을 길이 화면에 없었다(탐사 N6). 형식은 판단 엔진이 가정 사실로 받는 것과 같다(agentsvc.decide.check_overrides — 숫자 · 참/거짓 · 글).
    글 형식은 값의 영역이 지식에 없어 선택지 대신 글 칸이다. 그 밖의 형식은 판단 엔진이 받지 않으므로 칸을 내지 않는다."""
    out = dict(FACT_CHOICES)
    for row in bound:
        variable, kind = row.get('variable'), row.get('typeRef')
        if not variable or variable in out:
            continue
        label = row.get('name') or variable
        if kind == 'number':
            out[variable] = {'label': label, 'number': True}
        elif kind == 'boolean':
            out[variable] = {'label': label, 'choices': [[True, '참'], [False, '거짓']]}
        elif kind in ('string', 'enum'):
            out[variable] = {'label': label, 'text': True}
    return out


def instance_candidate(inst: dict, decision_lookup, shown=FACT_KEYS) -> dict | None:
    """처리 건 한 건 → 채점 후보 요약. 등록된 판단(decision_id)이 없거나 원인으로 정한 판단이 아니면(부품으로 정한 구매 판단) None.
    원인 · 고장 유형은 등록된 판단의 기록(origin — 판단 등록 도구가 진단 지식으로 확인해 받은 원인)에서 읽는다. 에이전트가 결과에 옮겨 적은
    원인 · 가이드 카드는 쓰지 않는다 — 서버가 대조하지 않은 글이라, 다르게 적어도 그대로 채점에 쓰였다(2026-11-22 탐사 N1)."""
    vars_ = {v['key']: v.get('value') for v in (inst.get('variables_data') or []) if isinstance(v, dict) and 'key' in v}
    did = vars_.get('decision_id')
    if not did:
        return None
    d = decisions.as_proposed(decision_lookup(did)) or {}
    origin = d.get('origin') or {}
    if d and not origin.get('cause'):
        return None
    return {'instance': inst['proc_inst_id'], 'name': inst.get('proc_inst_name'), 'status': inst.get('status'), 'started': inst.get('start_date'),
            'asset': vars_.get('asset') or d.get('asset'), 'pattern': vars_.get('pattern') or origin.get('pattern') or (d.get('scenario') or {}).get('pattern'),
            'cause': origin.get('cause'), 'failure_mode': origin.get('failureMode'), 'decision_id': did, 'decision_found': bool(d),
            'facts': {k: v for k, v in (d.get('facts') or {}).items() if k in shown},      # shown = 정답표 화면의 가정 사실 칸(fact_choices)
            # 정답표 항목과 견줄 판단 때 사실 전부(한 값인 것) — 화면에 보이는 facts 는 정답표 화면의 칸에 있는 것뿐이라 그것으로 견주면
            # 칸 밖의 사실을 적은 항목이 사실값이 다른 처리 건에도 맞았다(탐사 N6). 후보 목록 응답에서는 뺀다(eval_api.candidates)
            'judged_facts': {k: v for k, v in (d.get('facts') or {}).items() if v is None or isinstance(v, (str, int, float, bool))},
            # 채점하는 것은 AI 에이전트가 낸 추천(decisions.as_proposed 의 recommended)이고, 사람이 승인 때 고른 안(chosen_skill)은 따로 보인다 — 후보 표가 사람이 고른 안을
            # 「AI 에이전트의 판단」 칸에 보여, 다른 안을 고른 건은 AI 가 그 안을 낸 것처럼 · 반려한 건은 추천이 없는 것처럼 읽혔다(2026-12-11 8회차 포털 B)
            'recommended': d.get('recommended'), 'chosen_skill': vars_.get('chosen_skill')}


def match_item(items: list[dict], candidate: dict, choices: dict = FACT_CHOICES) -> dict:
    """처리 건의 설비 · 패턴 · 판단 당시 사실에 맞는 정답표 항목 하나. 항목의 가정 사실은 하나하나 판단 기록의 사실(judged_facts)과 같아야 하고,
    판단이 읽지 않은 사실을 적은 항목은 대조할 수 없다(맞는다고 치지 않는다). 둘 이상이거나 없으면 사유를 붙여 거부한다(항목을 직접 고르게)."""
    facts = candidate.get('judged_facts') or {}
    same = [it for it in items if it['asset'] == candidate.get('asset') and it['pattern'] == candidate.get('pattern')]
    hits = [it for it in same if all(k in facts and facts[k] == v for k, v in (it.get('facts') or {}).items())]
    if len(hits) == 1:
        return hits[0]
    unread = [it for it in same if any(k not in facts for k in it.get('facts') or {})]
    if not hits and unread:
        keys = list(dict.fromkeys(k for it in unread for k in it.get('facts') or {} if k not in facts))
        raise ValueError('정답표 항목 ' + ', '.join(f"「{it.get('title') or it['id']}」" for it in unread) + '의 가정 사실('
                         + ', '.join((choices.get(k) or {}).get('label') or k for k in keys)
                         + ')을 이 처리 건의 판단은 읽지 않아 비교할 수 없습니다')
    if not hits:
        # 처리 건 번호 · 설비 · 경보는 후보 줄의 칸(instance · name · asset · pattern)에 있다 — 문장에 내부 번호와 경보 코드를 되풀이하지 않는다
        raise ValueError('이 처리 건의 설비 · 경보 · 판단 때의 조건에 맞는 정답표 항목이 없습니다. 정답표에 먼저 적으세요')
    raise ValueError(f"이 처리 건에 맞는 정답표 항목이 {len(hits)}개입니다(" + ', '.join(f"「{h.get('title') or h['id']}」" for h in hits)
                     + '). 어느 것으로 채점할지 정할 수 없으니, 조건이 겹치지 않게 정답표를 고치세요')


#: 판단 기록의 원인 근거 종류(dmn-mcp DIAGNOSIS_ROUTE) — 센서 진단으로 정한 원인이면 판단 기록에 그때의 원인 진단(origin.diagnosis)이 있다
DIAGNOSIS_ROUTE = 'diagnosis'


def worker_judgement(candidate: dict, decision: dict | None) -> dict:
    """처리 건에 등록된 조치 판단과 그 판단 때의 원인 진단(판단 기록 origin — 판단 등록 도구가 그 자리에서 다시 한 진단의 원인 순위 · 근거 판정 ·
    인용) → 채점 입력. 판단 레코드가 없으면 판단 없음으로 본다. 센서 진단으로 정한 원인인데 판단 기록에 진단이 없으면(진단을 판단 기록에 싣기
    전에 등록된 판단) 근거를 채점할 재료가 없다고 말하고 채점하지 않는다 — 에이전트가 옮겨 적은 가이드 카드로 메우지 않는다."""
    decision = decisions.as_proposed(decision)
    if not decision:
        return withheld('이 처리 건의 판단 기록을 찾지 못했습니다', status='EMPTY')
    origin = decision.get('origin') or {}
    dx = origin.get('diagnosis') if isinstance(origin.get('diagnosis'), dict) else None
    if origin.get('cause_route') == DIAGNOSIS_ROUTE and dx is None:
        return withheld('이 판단의 기록에 원인 진단(원인 순위 · 근거)이 없어 채점하지 못합니다. 같은 경보로 새 처리 건을 연 뒤 그 처리 건을 채점하세요',
                        status='EMPTY')
    causes = [{'id': origin.get('cause'), 'failureModeId': origin.get('failureMode'), 'evidence': []}]
    extra = [c for c in (dx or {}).get('citations') or [] if isinstance(c, str)]
    for c in (dx or {}).get('causes') or []:
        extra += [e['id'] for e in c.get('evidence') or [] if isinstance(e, dict) and e.get('passed') is True and e.get('id')]
    j = normalize_decision(decision, causes=causes, extra_cited=extra)
    j['status'] = 'EVALUATED' if j['options'] else 'EMPTY'
    return j


# ---------------------------------------------------------------- 저장소 (정답표 항목 + 채점 실행)
class NotFound(KeyError):
    """찾는 정답표 항목 · 채점 실행 · 처리 건이 없다 — API 가 404 「없는 항목」으로 답하는 것은 이 예외뿐이다. 코드가 사전에서 없는 열쇠를 읽어
    난 KeyError 는 「없는 항목」이 아니라 서버 오류다(전에는 둘 다 404 「없는 항목 · 실행 · 처리 건: '<열쇠>'」로 보였다)."""


class PgEvalStore:
    """Supabase(마이그레이션 20261008000030): judgment_golden_items(정답표 항목, 고치면 덮어씀 · 지문 item_hash)와
    judgment_eval_runs(실행 하나 = 행 하나, 불변). 항목 결과 · 지식 상태는 jsonb."""
    kind = 'supabase'

    def __init__(self, dsn: str, tenant: str = 'hyd'):
        from psycopg.rows import dict_row
        from psycopg.types.json import Jsonb
        self._dict_row, self._Jsonb = dict_row, Jsonb
        self.dsn, self.tenant = dsn, tenant

    def _conn(self):
        from . import procdb
        return procdb.connect(self.dsn, autocommit=True, row_factory=self._dict_row)

    @staticmethod
    def _iso(v):
        if isinstance(v, datetime):
            return (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        return v

    def _golden_row(self, r):
        return None if r is None else {**r['item'], 'item_hash': r['item_hash'], 'updated_by': r['updated_by'], 'updated_at': self._iso(r['updated_at'])}

    def golden_list(self) -> list[dict]:
        with self._conn() as c:
            return [self._golden_row(r) for r in c.execute('select * from judgment_golden_items where tenant_id=%s order by id', (self.tenant,)).fetchall()]

    def golden_put(self, item: dict, by: str, *, create: bool) -> dict:
        h = item_hash(item)
        with self._conn() as c:
            if create:
                row = c.execute('''insert into judgment_golden_items (tenant_id, id, item, item_hash, updated_by) values (%s,%s,%s,%s,%s)
                                   on conflict (tenant_id, id) do nothing returning *''', (self.tenant, item['id'], self._Jsonb(item), h, by)).fetchone()
                if row is None:
                    raise FileExistsError(item['id'])
            else:
                row = c.execute('''update judgment_golden_items set item=%s, item_hash=%s, updated_by=%s, updated_at=now()
                                   where tenant_id=%s and id=%s returning *''', (self._Jsonb(item), h, by, self.tenant, item['id'])).fetchone()
                if row is None:
                    raise NotFound(item['id'])
            return self._golden_row(row)

    def golden_delete(self, iid: str) -> None:
        with self._conn() as c:
            if c.execute('delete from judgment_golden_items where tenant_id=%s and id=%s', (self.tenant, iid)).rowcount == 0:
                raise NotFound(iid)

    def put(self, run: dict) -> None:
        with self._conn() as c:
            c.execute('''insert into judgment_eval_runs (id, tenant_id, created_at, created_by, path, repeats, golden_version, knowledge, summary, items, note)
                         values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
                      (run['id'], self.tenant, run['created'], run['by'], run['path'], run['repeats'], run['golden_version'],
                       self._Jsonb(run['knowledge']), self._Jsonb(run['summary']), self._Jsonb(run['items']), run.get('note') or ''))

    def _row(self, r: dict | None, with_items: bool) -> dict | None:
        if r is None:
            return None
        out = {'id': r['id'], 'created': self._iso(r['created_at']), 'by': r['created_by'], 'path': r['path'], 'repeats': r['repeats'],
               'golden_version': r['golden_version'], 'knowledge': r['knowledge'], 'summary': r['summary'], 'note': r.get('note') or ''}
        if with_items:
            out['items'] = r['items']
        return out

    def get(self, rid: str) -> dict | None:
        with self._conn() as c:
            return self._row(c.execute('select * from judgment_eval_runs where id=%s and tenant_id=%s', (rid, self.tenant)).fetchone(), True)

    def reset(self) -> dict:
        """기준으로 되돌리기(config_bundle): 이 테넌트의 정답표 항목과 채점 실행을 모두 지운다 — 학생이 포털에서 만든 기록이다."""
        with self._conn() as c, c.transaction():
            runs = c.execute('delete from judgment_eval_runs where tenant_id=%s', (self.tenant,)).rowcount
            items = c.execute('delete from judgment_golden_items where tenant_id=%s', (self.tenant,)).rowcount
        return {'golden_items': items or 0, 'runs': runs or 0}

    def list(self, limit: int = 50) -> list[dict]:
        with self._conn() as c:
            rows = c.execute('''select id, created_at, created_by, path, repeats, golden_version, knowledge - 'snapshot' as knowledge, summary, note
                                from judgment_eval_runs where tenant_id=%s order by created_at desc limit %s''', (self.tenant, limit)).fetchall()
            return [self._row(r, False) for r in rows]
