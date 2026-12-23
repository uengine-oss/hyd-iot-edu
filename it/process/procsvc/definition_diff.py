"""Human-readable comparison of two definition versions (U4, TODO 4).

Product reference: process-gpt-vue3 `src/utils/bpmnDiff.ts` (BpmnChange: added | removed | modified, with per-field before/after
pairs and `flow: {from, to}` for sequence flows) and `views/process-hierarchy/VersionComparison.vue`. HYD definitions are JSON,
not BPMN XML, so the diff walks the JSON collections directly; the output is the same shape so the portal lists it the way
the product does: one line per change, fields underneath as before → after.

compare(a, b) → {'from': {...}, 'to': {...}, 'counts': {'추가','삭제','변경'}, 'changes': [
    {'kind': '단계', 'change': '추가', 'id': 'task:x', 'name': '…', 'text': '단계 「…」 추가', 'fields': [{'label','before','after'}],
     'flow': {'from': '…', 'to': '…'}}]}
글(text)에는 id 를 넣지 않는다 — bpmn.io 가 저절로 붙인 이름(Flow_0abc12)은 학생이 읽을 수 없다. id 칸에는 남는다.
"""
from __future__ import annotations

import json
from copy import deepcopy

from . import effect_parts, flow_words

# (collection key, kind label shown to people, field that identifies an element)
COLLECTIONS = (('activities', '단계', 'id'), ('events', '시작 · 끝 · 시계', 'id'), ('gateways', '갈림', 'id'),
               ('sequences', '화살표', 'id'), ('data', '값', 'name'), ('roles', '역할', 'name'))
#: 그림에서 보이는 것 — 「기준과 비교」가 먼저 보이는 줄
DRAWN = ('단계', '시작 · 끝 · 시계', '갈림', '화살표')
FORM_KIND = '입력 칸'
FIELD_LABELS = {'name': '이름', 'type': '그림 모양', 'role': '담당 역할', 'tool': '단계 종류', 'agentMode': '에이전트 방식', 'orchestration': '실행 주체',
                'agent': '에이전트', 'inputData': '받는 값', 'outputData': '내는 값', 'attachedEvents': '붙은 시계', 'description': '설명',
                'agentConfig': '에이전트 설정', 'skills': '스킬', 'condition': '갈림 조건', 'source': '출발',
                'target': '도착', 'properties': '속성', 'timer': '울리는 때', 'eventDefinition': '이벤트 종류', 'attachedTo': '붙은 단계',
                'endpoint': '담당자', 'fields_json': '입력 칸', 'processDefinitionName': '흐름 이름', 'ontologyRef': '온톨로지 연결',
                'alertPolicy': '받는 경보', 'megaProcessId': '대분류', 'majorProcessId': '중분류', 'contractProvenance': '계약 출처',
                'instruction': '지시문', 'duration': '예상 시간', 'checkpoints': '확인 항목', 'decision': '판단 설정',
                'conditionData': '조건에 쓰는 값', 'correlationKey': '연결 키', 'messageRef': '메시지', 'resolutionRule': '담당 정하는 규칙',
                'cancelActivity': '울리면', 'service': '단계 설정', 'approval': '승인할 안', 'loopPolicy': '되돌아가는 길', 'startForm': '시작 칸',
                'forms': FORM_KIND, 'priority': '우선순위', 'default': '그 밖의 경우'}
#: 최상위 칸 가운데 비교에서 빼는 것 — 정의 id 와 판본 번호(비교 대상 그 자체), 그리고 그림에서 가져온 기록(bpmnImport, 그런 흐름이면 파일 이름을 적은 설명도 —
#: 단계 설정 원문이 통째로 들어 있어 같은 변경을 JSON 덩어리로 한 번 더 보였다). 그 밖의 칸은 모두 비교한다(P1-24: 전에는 정한 목록만 봐
#: 반복 허용 정책 · 계약 출처가 바뀐 판본을 「차이 없음」으로 말했다). 단계 · 화살표 등 목록 칸과 폼은 아래에서 따로 비교한다.
TOP_SKIP = {'processDefinitionId', 'version', 'bpmnImport', 'activities', 'events', 'gateways', 'sequences', 'data', 'roles', 'forms'}
OTHER = '기타 설정'


def _label(key: str) -> str:
    """칸 이름 → 사람 이름. 표에 없는 칸은 「기타 설정(칸 이름)」 — 영문 칸 이름만 홀로 보이지 않게."""
    return FIELD_LABELS.get(key) or f'{OTHER}({key})'


def _text(value) -> str:
    """칸의 값을 사람이 읽는 한 줄로 — 묶음과 목록을 JSON 원문으로 내지 않는다(전에는 결과 보고의 제목 하나를 고쳐도 설정 전체가 중괄호째 두 번 보였다)."""
    if value is None or value == '' or value == [] or value == {}:
        return '없음'
    if isinstance(value, bool):
        return '예' if value else '아니요'
    if isinstance(value, str):
        return flow_words.duration_text(value) or value
    if isinstance(value, dict):
        return ' · '.join(f'{flow_words.value_label(str(k))}: {_text(v)}' for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return ' · '.join(_text(v) for v in value)
    return str(value)


class _Say:
    """한 비교 안에서 id 를 이름으로 바꾸는 사전: 역할 · 에이전트 이름, 학생이 만든 칸 이름, 상자 이름."""

    def __init__(self, *raws: dict, names: dict | None = None):
        self.people = dict(names or {})
        self.values, self.nodes = {}, {}
        for raw in raws:
            for r in raw.get('roles') or []:
                if isinstance(r, dict) and r.get('endpoint') and r.get('name'):
                    self.people.setdefault(r['endpoint'], r['name'])
            for form in [raw.get('startForm'), *(raw.get('forms') or {}).values()]:
                for f in (form.get('fields_json') if isinstance(form, dict) else None) or []:
                    if isinstance(f, dict) and f.get('key') and f.get('text'):
                        self.values.setdefault(f['key'], f['text'])
            self.nodes.update({k: v for k, v in _node_names(raw).items() if v})

    def value(self, name) -> str:
        """값 이름 → 화면 이름. 사전에 없는 것은 학생이 만든 칸이니 그 칸의 이름으로."""
        return flow_words.value_label(name) if name in flow_words.VALUES else self.values.get(name) or str(name)

    def values_of(self, names) -> str:
        return ' · '.join(self.value(n) for n in names) if isinstance(names, list) and names else '없음'

    def condition(self, seq: dict) -> str:
        """화살표를 타는 조건 → 「승인 결과 = 승인」. 비교 하나가 아닌 식(손으로 쓴 기준 정의)은 적힌 그대로."""
        from .bpmn_import import comparisons
        if (seq.get('properties') or {}).get('default'):
            return '그 밖의 경우'
        text = seq.get('condition')
        if not text:
            return '조건 없음'
        try:
            found = comparisons(text)
        except ValueError:
            found = []
        if len(found) != 1 or ' and ' in text or ' or ' in text or text.lstrip().startswith('not '):
            return text
        name, op, value = found[0]
        spec = flow_words.VALUES.get(name)
        shown = dict(spec[2]).get(value, value) if spec and spec[1] == 'select' and spec[2] else value
        return f"{self.value(name)} {({'==': '=', '!=': '≠', '>=': '≥', '<=': '≤'}).get(op, op)} {_text(shown)}"

    def alerts(self, policy) -> str:
        patterns = (policy or {}).get('patterns') or {}
        return ' · '.join(flow_words.PATTERN_NAMES.get(p) or (c or {}).get('name') or p for p, c in patterns.items()) or '없음'

    def criterion(self, tag: str, rule) -> str:
        known = next((t for t in flow_words.CRITERIA_TAGS if t['value'] == tag), {'label': tag, 'unit': ''})
        op, limit = rule if isinstance(rule, (list, tuple)) and len(rule) == 2 else ('', rule)
        return f"{known['label']} {limit}{known['unit']} {flow_words.OP_LABEL.get(op, op)}".strip()

    def notified(self, rows) -> str:
        out = []
        for r in rows or []:
            who = self.people.get((r or {}).get('role')) or (r or {}).get('role') or '역할 없음'
            when = (r or {}).get('when')
            out.append(who if when in (None, 'True') else f"{who}({self.condition({'condition': when})})")
        return ' · '.join(out) or '없음'

    def setting(self, key: str, value) -> str:
        """단계 설정 칸 하나의 값(칸의 뜻은 flow_words.FIELDS)."""
        if value in (None, '', [], {}):
            return '없음'
        if key == 'notify':
            return self.notified(value)
        if key == 'criteria' and isinstance(value, dict):
            return ' · '.join(self.criterion(t, r) for t, r in value.items())
        if key == 'mail' and isinstance(value, dict):
            args = value.get('arguments') if isinstance(value.get('arguments'), dict) else value
            return ' · '.join(f'{label}: {args[k]}' for k, label in (('to', '받는 사람'), ('subject', '제목'), ('body', '내용')) if args.get(k)) or _text(value)
        if key == 'effect':
            return next(c['label'] for c in flow_words.FIELDS['svc:mcp-call']['effect']['choices'] if c['value'] is bool(value))
        return self.value(value) if isinstance(value, str) and value in flow_words.VALUES else _text(value)

    def field(self, key: str, item: dict) -> str:
        value = item.get(key)
        if key == 'tool':
            return flow_words.tool_title(item) if value else '없음'
        if key == 'agent':
            return self.people.get(value) or value or '없음'
        if key == 'endpoint':
            return self.people.get(value) or value or '없음'
        if key in ('inputData', 'outputData', 'conditionData'):
            return self.values_of(value)
        if key == 'attachedEvents':
            return ' · '.join(self.nodes.get(x) or '이름 없는 시계' for x in value or []) or '없음'
        if key == 'attachedTo':
            return self.nodes.get(value) or '이름 없는 단계'
        if key == 'timer':
            return f'{_text(value)} 뒤' if value else '없음'
        if key == 'cancelActivity':
            return '단계를 그대로 두고 따로 알림(점선)' if value is False else '단계를 끊음(실선)'
        if key == 'type':
            return {**flow_words.TASK_TYPES, **flow_words.GATEWAY_TYPES, 'startEvent': '시작', 'endEvent': '끝', 'boundaryEvent': '시계'}.get(value) or _text(value)
        if key == 'eventDefinition':
            return {'timer': '시계', 'message': '경보로 시작', 'none': '빈 원', 'escalation': '넘김'}.get(value) or _text(value)
        if key == 'orchestration':
            return {'cliagents': 'AI 에이전트', 'hyd-process': '시스템'}.get(value) or _text(value)
        return _text(value)


def _same(a, b) -> bool:
    return json.dumps(a, sort_keys=True, ensure_ascii=False) == json.dumps(b, sort_keys=True, ensure_ascii=False)


def _index(raw: dict, collection: str, key: str) -> dict[str, dict]:
    out = {}
    for item in raw.get(collection) or []:
        if isinstance(item, dict) and isinstance(item.get(key), str):
            out[item[key]] = item
    return out


def _node_names(raw: dict) -> dict[str, str]:
    names = {}
    for collection in ('activities', 'events', 'gateways'):
        for item in raw.get(collection) or []:
            if isinstance(item, dict) and item.get('id'):
                names[item['id']] = item.get('name') or ''
    return names


#: 단계 종류가 정하는 칸 — 종류가 바뀌면 함께 바뀌므로 「단계 종류」 한 줄로 말한다
_OF_PART = ('type', 'agentMode', 'orchestration', 'checkpoints', 'decision', 'duration', 'inputData', 'outputData', 'service', 'approval')


def _row(key: str, label: str, before: str, after: str, raw_before, raw_after) -> dict:
    if before == after:                    # 읽는 말로는 같아 보이는 차이 — 무엇이 다른지 적힌 그대로 보인다(차이를 숨기지 않는다)
        before, after = (json.dumps(x, ensure_ascii=False, sort_keys=True) if x is not None else '없음' for x in (raw_before, raw_after))
    return {'label': label, 'key': key, 'before': before, 'after': after}


def _settings(before: dict, after: dict, say: _Say) -> list[dict]:
    """단계 설정(service)의 바뀐 칸마다 한 줄 — 칸 이름은 설정 화면과 같다(flow_words.FIELDS)."""
    labels = {k: f['label'] for fields in flow_words.FIELDS.values() for k, f in fields.items()}
    labels.update({k: f['label'] for k, f in flow_words.FIELDS.get(effect_parts.BY_TOOL.get(str(after.get('tool'))) or '', {}).items()})
    a, b = before.get('service') or {}, after.get('service') or {}
    return [_row(f'service.{k}', labels.get(k) or f'{OTHER}({k})', say.setting(k, a.get(k)), say.setting(k, b.get(k)), a.get(k), b.get(k))
            for k in list(a) + [k for k in b if k not in a] if not _same(a.get(k), b.get(k))]


def _fields(before: dict, after: dict, say: _Say, ignore=('id', 'name')) -> list[dict]:
    keys = [k for k in list(before) + [k for k in after if k not in before] if k not in ignore]
    if before.get('description') == before.get('name') and after.get('description') == after.get('name'):
        keys = [k for k in keys if k != 'description']      # 가져온 단계의 설명은 이름을 그대로 적은 것이다 — 이름이 바뀐 것을 두 번 말하지 않는다
    if 'tool' in keys and flow_words.tool_title(before) != flow_words.tool_title(after):
        keys = [k for k in keys if k not in _OF_PART]
    changed = [k for k in keys if not _same(before.get(k), after.get(k))]
    out = []
    if any(k in changed for k in ('condition', 'properties')) and 'source' in after:
        out.append(_row('condition', _label('condition'), say.condition(before), say.condition(after),
                        *({k: x[k] for k in ('condition', 'properties') if k in x} for x in (before, after))))
        changed = [k for k in changed if k not in ('condition', 'properties')]
    for k in changed:
        if k == 'service':
            out += _settings(before, after, say)
        else:
            out.append(_row(k, _label(k), say.field(k, before), say.field(k, after), before.get(k), after.get(k)))
    return out


def _flow(seq: dict, names: dict[str, str]) -> dict:
    unnamed = '이름 없는 상자'
    return {'from': names.get(seq.get('source')) or unnamed, 'to': names.get(seq.get('target')) or unnamed}


def _describe(kind: str, change: str, item: dict, flow: dict | None, say: _Say) -> str:
    if flow:
        return f'{kind} 「{flow["from"]}」 → 「{flow["to"]}」 {change}'
    kind = {'startEvent': '시작', 'endEvent': '끝', 'boundaryEvent': '시계'}.get(item.get('type'), kind)
    name = say.value(item['name']) if kind == '값' else item.get('name')
    return f'{kind} 「{name}」 {change}' if name else f'이름 없는 {kind} {change}'


def compare(a: dict, b: dict, names: dict | None = None) -> dict:
    """Changes from version a to version b, in the order people read a definition (top level, nodes, flows, variables, roles, forms).
    names: 에이전트 · 역할 id → 이름(사용자 표). 정의에는 고른 에이전트의 id 만 있다."""
    say = _Say(a, b, names=names)
    changes: list[dict] = []
    skip = TOP_SKIP | ({'description'} if a.get('bpmnImport') or b.get('bpmnImport') else set())
    for key in [k for k in list(a) + [k for k in b if k not in a] if k not in skip]:
        if not _same(a.get(key), b.get(key)):
            shown = (say.alerts if key == 'alertPolicy' else _form_text if key == 'startForm' else _text)
            changes.append({'kind': '정의', 'change': '변경', 'id': key, 'name': _label(key), 'text': f'{_label(key)} 변경',
                            'fields': [_row(key, _label(key), shown(a.get(key)), shown(b.get(key)), a.get(key), b.get(key))]})
    names_a, names_b = _node_names(a), _node_names(b)
    for collection, kind, key in COLLECTIONS:
        left, right = _index(a, collection, key), _index(b, collection, key)
        for ident in list(left) + [i for i in right if i not in left]:
            item_a, item_b = left.get(ident), right.get(ident)
            if item_a is not None and item_b is None:
                flow = _flow(item_a, names_a) if collection == 'sequences' else None
                changes.append({'kind': kind, 'change': '삭제', 'id': ident, 'name': item_a.get('name') or ident, 'flow': flow,
                                'text': _describe(kind, '삭제', item_a, flow, say),
                                'fields': [{'label': _label(k), 'key': k, 'before': say.field(k, item_a), 'after': '없음'} for k in item_a if k != key]})
            elif item_a is None and item_b is not None:
                flow = _flow(item_b, names_b) if collection == 'sequences' else None
                changes.append({'kind': kind, 'change': '추가', 'id': ident, 'name': item_b.get('name') or ident, 'flow': flow,
                                'text': _describe(kind, '추가', item_b, flow, say),
                                'fields': [{'label': _label(k), 'key': k, 'before': '없음', 'after': say.field(k, item_b)} for k in item_b if k != key]})
            elif not _same(item_a, item_b):
                fields = _fields(item_a, item_b, say, ignore=(key,))
                if not fields:
                    continue
                flow = _flow(item_b, names_b) if collection == 'sequences' else None
                changes.append({'kind': kind, 'change': '변경', 'id': ident, 'name': item_b.get('name') or item_a.get('name') or ident, 'flow': flow,
                                'text': _describe(kind, '변경: ' + ' · '.join(f['label'] for f in fields), item_b, flow, say), 'fields': fields})
    owners = {str(x.get('tool')).split(':', 1)[1]: x.get('name') for raw in (a, b) for x in raw.get('activities') or []
              if isinstance(x, dict) and str(x.get('tool') or '').startswith('formHandler:')}      # 폼 id → 그 칸을 쓰는 단계 이름
    forms_a, forms_b = a.get('forms') or {}, b.get('forms') or {}
    for form_id in list(forms_a) + [f for f in forms_b if f not in forms_a]:
        fa, fb = forms_a.get(form_id), forms_b.get(form_id)
        if fa is not None and fb is None:
            changes.append({'kind': FORM_KIND, 'change': '삭제', 'id': form_id, 'name': owners.get(form_id) or form_id, 'text': f'「{owners.get(form_id) or form_id}」의 {FORM_KIND} 삭제',
                            'fields': [{'label': FORM_KIND, 'key': 'fields_json', 'before': _form_text(fa), 'after': '없음'}]})
        elif fa is None and fb is not None:
            changes.append({'kind': FORM_KIND, 'change': '추가', 'id': form_id, 'name': owners.get(form_id) or form_id, 'text': f'「{owners.get(form_id) or form_id}」의 {FORM_KIND} 추가',
                            'fields': [{'label': FORM_KIND, 'key': 'fields_json', 'before': '없음', 'after': _form_text(fb)}]})
        elif not _same(fa, fb):
            changes.append({'kind': FORM_KIND, 'change': '변경', 'id': form_id, 'name': owners.get(form_id) or form_id, 'text': f'「{owners.get(form_id) or form_id}」의 {FORM_KIND} 변경',
                            'fields': [{'label': FORM_KIND, 'key': 'fields_json', 'before': _form_text(fa), 'after': _form_text(fb)}]})
    counts = {'추가': 0, '삭제': 0, '변경': 0}
    for c in changes:
        counts[c['change']] += 1
    return {'from': {'id': a.get('processDefinitionId'), 'version': a.get('version')},
            'to': {'id': b.get('processDefinitionId'), 'version': b.get('version')},
            'counts': counts, 'changes': changes, 'same': not changes}


NODE_COLLECTIONS = ('activities', 'events', 'gateways')


def _nodes(raw: dict) -> dict[str, tuple[str, dict]]:
    return {x['id']: (col, x) for col in NODE_COLLECTIONS for x in raw.get(col) or [] if isinstance(x, dict) and isinstance(x.get('id'), str)}


def _links(raw: dict) -> list[tuple[str, str]]:
    out = [(s.get('source'), s.get('target')) for s in raw.get('sequences') or [] if isinstance(s, dict)]
    out += [(e.get('attachedTo'), e['id']) for e in raw.get('events') or [] if isinstance(e, dict) and e.get('attachedTo') and e.get('id')]
    return out


def _work(item: dict) -> str:
    """단계가 하는 일 — 두 흐름의 단계를 짝짓는 열쇠. 학생이 칸을 직접 만든 단계의 폼 id(u_…)는 그림 id 에서 온 것이라 하는 쪽(사람 · AI)만 본다."""
    tool = str(item.get('tool') or '')
    return ('agent' if item.get('agentMode') else 'human') if tool.startswith('formHandler:u_') else tool


def align_import(a: dict, b: dict) -> dict[str, str]:
    """bpmn.io에서 가져온 흐름 b의 그림 id → 비교할 흐름 a의 id.

    그림의 id(Activity_0diag4n …)는 a 의 id(기준 정의의 task:diagnose, 기본 제공 그림의 T_agent …)와 다르므로 id 로 맞추면 전부 "삭제 + 추가"가 된다
    (전에는 학생이 고른 단계 종류가 a 의 단계 id 와 같을 때만 맞춰, 기본 제공 그림 흐름과는 하나도 맞지 않았다).
    1) 단계는 하는 일(_work)로 맞춘다. 같은 일을 하는 단계가 여럿이면(결과 보고 다섯) 보고하는 결과 → 이름 → 이웃의 차례로 가른다.
    2) 시작 · 끝 · 시계 · 갈림은 같은 종류이면서 이미 맞춘 이웃(들어오는 · 나가는 화살표, 붙은 단계)이 같은 노드가 하나뿐일 때 맞춘다(되풀이).
    3) 화살표는 양 끝을 맞춘 뒤 (출발, 도착)이 같은 것으로 맞춘다.
    맞출 수 없는 것은 그대로 두어 "추가" · "삭제"로 보인다(억지로 짝짓지 않는다)."""
    na, nb = _nodes(a), _nodes(b)
    ren: dict[str, str] = {}
    for key in (lambda x: (_work(x), (x.get('service') or {}).get('outcome'), x.get('name')), lambda x: (_work(x), (x.get('service') or {}).get('outcome')), _work):
        groups: dict = {}
        for side, nodes in ((0, na), (1, nb)):
            for nid, (col, item) in nodes.items():
                if col == 'activities' and nid not in (ren.values() if side == 0 else ren):
                    groups.setdefault(key(item), ([], []))[side].append(nid)
        for left, right in groups.values():
            if len(left) == len(right) == 1:
                ren[right[0]] = left[0]
    for bid in nb:                                       # 그림에서 같은 id를 그대로 쓴 노드
        if bid in na and bid not in ren and bid not in ren.values() and na[bid][0] == nb[bid][0]:
            ren[bid] = bid
    la, lb = _links(a), _links(b)

    def around(links, node, mapper):
        ins = {mapper(s) for s, t in links if t == node and mapper(s)}
        outs = {mapper(t) for s, t in links if s == node and mapper(t)}
        return ins, outs

    changed = True
    while changed:
        changed = False
        taken = set(ren.values())
        for bid, (col, item) in nb.items():
            if bid in ren:
                continue
            b_in, b_out = around(lb, bid, ren.get)
            if not (b_in or b_out):
                continue
            hits = []
            for aid, (acol, aitem) in na.items():
                if aid in taken or acol != col or aitem.get('type') != item.get('type') or col == 'activities' and _work(aitem) != _work(item):
                    continue
                a_in, a_out = around(la, aid, lambda x: x)
                if b_in <= a_in and b_out <= a_out:
                    hits.append(aid)
            if len(hits) == 1:
                ren[bid] = hits[0]; taken.add(hits[0]); changed = True
    seq_a = {}
    for s in a.get('sequences') or []:
        if isinstance(s, dict) and s.get('id'):
            seq_a.setdefault((s.get('source'), s.get('target')), []).append(s['id'])
    for s in b.get('sequences') or []:
        if not isinstance(s, dict) or not s.get('id'):
            continue
        cands = [x for x in seq_a.get((ren.get(s.get('source')), ren.get(s.get('target'))), []) if x not in ren.values()]
        if len(cands) == 1:
            ren[s['id']] = cands[0]
    return {k: v for k, v in ren.items() if k != v}


def _renamed(b: dict, ren: dict[str, str]) -> dict:
    out = deepcopy(b)
    r = lambda x: ren.get(x, x) if isinstance(x, str) else x  # noqa: E731
    for col in NODE_COLLECTIONS + ('sequences',):
        for item in out.get(col) or []:
            if not isinstance(item, dict):
                continue
            for key in ('id', 'source', 'target', 'attachedTo'):
                if key in item:
                    item[key] = r(item[key])
            if isinstance(item.get('attachedEvents'), list):
                item['attachedEvents'] = [r(x) for x in item['attachedEvents']]
    return out


def _same_forms(a: dict, b: dict) -> dict:
    """짝지은 사람 · AI 단계의 폼 이름을 a 와 같게 한다(폼 id 는 그림 id 에서 온다) — 칸이 같으면 「입력 칸 추가 · 삭제」로 보이지 않게."""
    tools = {x.get('id'): str(x.get('tool') or '') for x in a.get('activities') or []}
    for x in b.get('activities') or []:
        mine, theirs = str(x.get('tool') or ''), tools.get(x.get('id'), '')
        if mine != theirs and mine.startswith('formHandler:u_') and theirs.startswith('formHandler:'):
            old, new = mine.split(':', 1)[1], theirs.split(':', 1)[1]
            if old in (b.get('forms') or {}) and new not in b['forms']:
                b['forms'][new] = b['forms'].pop(old)
                x['tool'] = theirs
    return b


def compare_import(a: dict, b: dict, names: dict | None = None) -> dict:
    """compare(a, b) after aligning b's drawn ids to a's (align_import). Each change keeps the drawn id as drawn_id."""
    ren = align_import(a, b)
    diff = compare(a, _same_forms(a, _renamed(b, ren)), names)
    back = {v: k for k, v in ren.items()}
    for c in diff['changes']:
        if c['id'] in back:
            c['drawn_id'] = back[c['id']]
    diff['aligned'] = len(ren)
    return diff


def _form_text(form: dict | None) -> str:
    fields = form.get('fields_json') if isinstance(form, dict) else None
    if not isinstance(fields, list):
        return _text(form)
    return ', '.join(f"{f.get('text') or f.get('key')}({_FIELD_TYPES.get(str(f.get('type')).lower(), f.get('type'))})"
                     for f in fields if isinstance(f, dict)) or '칸 없음'


#: 폼 항목 자료형 → 사람 이름(P1-24: 「(candidates: array)」처럼 영문 키 · 형이 보였다)
_FIELD_TYPES = {'text': '글', 'textarea': '긴 글', 'number': '숫자', 'integer': '숫자', 'boolean': '예/아니요', 'select': '고르기', 'array': '목록', 'object': '묶음',
                'date': '날짜', 'datetime': '날짜 시각'}
