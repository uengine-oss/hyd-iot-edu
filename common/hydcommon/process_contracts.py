"""Version-owned form contracts shared by the engine, API, and CLI worker."""
from copy import deepcopy
import math

FIELD_TYPES = {'text', 'textarea', 'number', 'integer', 'boolean', 'select', 'object', 'array'}


def choices(field):
    values = []
    for item in field.get('items') or []:
        if isinstance(item, dict):
            values.extend(item.keys())
        else:
            values.append(item)
    return values


def validate_fields(fields):
    if not isinstance(fields, list):
        raise ValueError('fields_json은 목록이어야 합니다')
    keys = []
    for f in fields:
        if not isinstance(f, dict) or not isinstance(f.get('key'), str) or not f['key'].strip():
            raise ValueError('폼 필드 key가 필요합니다')
        if f.get('type') not in FIELD_TYPES:
            raise ValueError(f"지원하지 않는 폼 타입: {f.get('type')}")
        if f['key'] in {'__proto__','prototype','constructor'}:
            raise ValueError('예약된 폼 필드 key입니다')
        if 'required' in f and not isinstance(f['required'], bool):
            raise ValueError('required는 boolean이어야 합니다')
        if f['type'] == 'select':
            items=f.get('items')
            if not isinstance(items,list) or not items or any(not isinstance(i,(str,dict)) for i in items):
                raise ValueError('select items는 문자열 또는 값:표시명 객체 목록이어야 합니다')
            if any(not isinstance(v,str) or not v for v in choices(f)) or not choices(f):
                raise ValueError('select 선택값은 비어 있지 않은 문자열이어야 합니다')
        keys.append(f['key'])
    if len(keys) != len(set(keys)):
        raise ValueError('폼 필드 key가 중복됩니다')


def pinned_form(definition, tool):
    """The form a formHandler tool names, from the definition version itself; None for a tool that is not a form.
    A form tool on a definition without its form (or without `forms`) is an error — registration requires both."""
    if not str(tool).startswith('formHandler:'):
        return None
    fid = tool.split(':', 1)[1]
    forms = definition.get('forms')
    if not isinstance(forms, dict):
        raise ValueError(f'정의 버전에 폼 선언(forms)이 없습니다: {fid}')
    form = forms.get(fid)
    if not isinstance(form, dict):
        raise ValueError(f'정의 버전 안에 폼이 없습니다: {fid}')
    return dict(deepcopy(form), id=fid)


def validate_output(form, output):
    if not isinstance(output, dict):
        raise ValueError('폼 결과는 JSON 객체여야 합니다')
    for f in form.get('fields_json') or []:
        key, kind = f['key'], f['type']
        value = output.get(key)
        if value is None or (isinstance(value, str) and not value.strip()):
            if f.get('required', True):
                raise ValueError(f'필수 폼 필드가 비어 있습니다: {key}')
            continue
        valid = {'text': lambda: isinstance(value, str), 'textarea': lambda: isinstance(value, str),
                 'number': lambda: type(value) in (float, int) and math.isfinite(value),
                 'integer': lambda: type(value) is int, 'boolean': lambda: type(value) is bool,
                 'select': lambda: value in choices(f), 'object': lambda: isinstance(value, dict),
                 'array': lambda: isinstance(value, list)}[kind]()
        if not valid:
            raise ValueError(f'폼 필드 타입/선택값이 맞지 않습니다: {key} ({kind})')
    keys = {f['key'] for f in form.get('fields_json') or []}
    if {'decision', 'decision_id'} <= keys:
        from .decision_time import validate_explanation
        validate_explanation(output)
        validate_decision_summary(output.get('decision'))


#: 판단을 등록하는 단계(decision · decision_id 칸)가 결과에 적는 판단 요약의 꼴 — 워커 지시(agent-worker prompt.py)와 아래 검사가 같은 글을 쓴다.
#: 화면은 이 요약의 추천 · 후보 순위 · 점수로 그 단계가 등록한 판(처음 판 · 다시 평가한 판)을 고른다(portal ui.js UI.recordedDecision).
DECISION_SUMMARY = ('{"recommended": "추천안의 조치 후보 id", "explanation": "설명", '
                    '"order": [{"id": "조치 후보 id", "rank": 1, "score": 3.38}, …]} — order는 판단 등록 도구가 돌려준 options의 id · rank · score를 '
                    '순위대로 옮겨 적은 객체 목록입니다(점수가 없는 후보는 score를 null로)')


def validate_decision_summary(decision):
    """판단 요약의 추천 · 순위 칸. 2026-12-10 수업 스택에서 AI 가 order 를 카드 id 글자 목록(["skill:sop-cool-11", …])으로 내 검사를 통과했고,
    화면은 그 요약을 등록한 판단과 맞춰 보지 못해 처리 건 단계 상세의 「가져온 데이터」 · 「비교한 대안」이 「판단 기록을 읽지 못했습니다 — 이유 모름」이
    됐다. 꼴이 틀리면 고칠 방법과 함께 거절한다 — 워커는 같은 세션에 교정을 요청하고(runner format_correction), 엔진은 받지 않는다.
    order 가 없는 요약(추천만 적음)은 받는다: 그때 화면은 추천으로만 판을 고른다."""
    if not isinstance(decision, dict):
        return
    def bad(what):
        raise ValueError(f'decision.{what} — decision은 {DECISION_SUMMARY}.')
    recommended = decision.get('recommended')
    if recommended is not None and (not isinstance(recommended, str) or not recommended.strip()):
        bad(f'recommended는 추천안의 조치 후보 id 글이거나(추천할 후보가 없으면) null이어야 합니다(받은 값: {recommended!r})')
    order = decision.get('order')
    if order is None:
        return
    if not isinstance(order, list):
        bad(f'order는 목록이어야 합니다(받은 값: {order!r:.80})')
    ids, ranks = [], []
    for i, item in enumerate(order):
        ok = (isinstance(item, dict) and isinstance(item.get('id'), str) and item['id'].strip()
              and type(item.get('rank')) is int and item['rank'] >= 1
              and (item.get('score') is None or (type(item['score']) in (int, float) and math.isfinite(item['score']))))
        if not ok:
            bad(f'order[{i}]는 {{"id": 조치 후보 id, "rank": 1 이상의 정수, "score": 숫자 또는 null}} 객체여야 합니다(받은 값: {item!r:.80})')
        ids.append(item['id']); ranks.append(item['rank'])
    if len(set(ids)) != len(ids) or len(set(ranks)) != len(ranks):
        bad('order의 조치 후보 id · rank가 겹칩니다 — 후보마다 한 번씩, 순위대로 적으세요')
    if recommended is not None and order and recommended not in ids:
        bad(f'recommended({recommended})가 order에 없습니다 — 추천안의 후보도 order에 순위와 함께 적으세요')
