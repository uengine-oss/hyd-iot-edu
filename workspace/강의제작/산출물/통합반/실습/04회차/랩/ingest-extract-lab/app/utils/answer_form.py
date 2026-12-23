"""LLM에게 받을 형식(JSON 스키마) — 요청에 함께 넘길 꼴로 다듬고, 온 답이 그 형식대로인지 본다. 미리 만들어 둔 코드 — 고치지 않는다.

형식을 요청에 함께 넘기면(response_format의 json_schema — 구조화 출력) LLM은 거기 적은 칸 이름과 꼴대로만 답한다. 지시 글로만 「JSON으로 답해」라고 하면
칸이 빠지거나 이름이 바뀌어 올 수 있다. 이 기능이 없는 서비스는 요청을 거절하거나, 넘긴 형식을 말없이 버리고 보통 글로 답한다 — 앞의 것은 llm_client가, 뒤의 것은
differs가 알아보고 멈춘다.
"""
import json

KINDS = {'object': dict, 'array': list, 'string': str, 'number': (int, float), 'integer': int, 'boolean': bool, 'null': type(None)}
EXAMPLE = '{"type": "object", "properties": {"줄": {"type": "array", "items": {"type": "object", "properties": {"항목": {"type": "string"}, "내용": {"type": "string"}}}}}}'


class Wrong(ValueError):
    """보낼 수 없는 형식 — 무엇을 고치면 되는지 적는다."""


def prepared(form):
    """보낼 꼴 — 칸 묶음(object)마다 적은 칸은 모두 채우고(required) 다른 칸은 넣지 않게(additionalProperties) 적어 넣는다. 구조화 출력이 요구하는 꼴이고,
    LLM 회사들의 파이썬 도구도 이 둘을 저절로 채운다. 맨 바깥이 칸 묶음이 아니면 받지 않는 서비스가 있어 보내기 전에 멈춘다."""
    if not isinstance(form, dict) or form.get('type') != 'object' or not isinstance(form.get('properties'), dict) or not form['properties']:
        raise Wrong(f'받을 형식은 JSON 스키마(dict)이고 맨 바깥이 칸 묶음(object)이어야 해요 — 목록을 받으려면 칸 하나에 담습니다. 예: {EXAMPLE}')
    return filled(form)


def filled(node):
    if isinstance(node, list):
        return [filled(one) for one in node]
    if not isinstance(node, dict):
        return node
    out = {}
    for key, value in node.items():
        if key in ('properties', '$defs', 'definitions') and isinstance(value, dict):      # 칸 이름 → 그 칸의 형식
            out[key] = {name: filled(one) for name, one in value.items()}
        elif key in ('items', 'anyOf', 'oneOf', 'allOf'):
            out[key] = filled(value)
        else:
            out[key] = value
    if isinstance(out.get('properties'), dict):
        out['required'] = list(out['properties'])
        out['additionalProperties'] = False
    return out


def differs(text, form):
    """답 글이 형식과 다른 곳 하나(없으면 빈 글) — 서비스가 넘긴 형식을 버리고 답하면 여기서 드러난다."""
    try:
        value = json.loads(text)
    except ValueError:
        return f'JSON이 아닌 글로 답했어요 — 답 첫머리: {" ".join(text.split())[:60]}'
    return off(value, form, '답')


def off(value, node, at):
    kinds = node.get('type')
    kinds = kinds if isinstance(kinds, list) else [kinds] if kinds else []
    if kinds and not any(isinstance(value, KINDS[k]) and not (isinstance(value, bool) and k in ('number', 'integer')) for k in kinds if k in KINDS):
        return f'{at}: {"나 ".join(kinds)} 자리에 {type(value).__name__}가 왔어요'
    if 'enum' in node and value not in node['enum']:
        return f'{at}: 고를 수 있는 값에 없는 「{str(value)[:40]}」이 왔어요'
    if isinstance(value, dict) and isinstance(node.get('properties'), dict):
        lacking, extra = [k for k in node['properties'] if k not in value], [k for k in value if k not in node['properties']]
        if lacking or extra:
            return f'{at}: ' + ' · '.join([f'빠진 칸 {", ".join(lacking)}'] * bool(lacking) + [f'없던 칸 {", ".join(extra)}'] * bool(extra))
        return next((found for k, one in node['properties'].items() if (found := off(value[k], one, f'{at}의 {k}'))), '')
    if isinstance(value, list) and isinstance(node.get('items'), dict):
        return next((found for i, one in enumerate(value, 1) if (found := off(one, node['items'], f'{at}의 {i}번째'))), '')
    return ''
