"""뽑은 SOP 줄의 설비 · 부품 이름을 그래프의 노드에 잇는 기능 — python run.py link가 link_rows(rows, graph)를 부른다.

같은 대상 기준: 품번이 적혀 있으면 품번으로 잇고, 없으면 이름을 견준다 — 띄어쓰기와 뒤에 붙은 수량 · 규격(숫자부터)은 표기 차이로 보고,
괄호 속 종류(고온형 같은)는 다른 부품을 가르므로 남겨 견준다. 이름이 같으면 그 노드에, 한 이름이 다른 이름 안에 들어 있으면 그 노드를 후보로 본다.
후보가 서로 다른 부품 여럿이라 어느 것인지 못 정하면 잇지 않고 남기고, 그래프에 없는 이름은 새로 세운다.
설비마다 있는 같은 구성 요소는 그 문서를 쓰는 설비에만 잇는다 — 어느 모델 설비에 쓰는 문서인지는 문서 목록(data/document_list.csv)의 적용_모델이 안다.
"""
import csv
import re
from pathlib import Path

REGISTER = Path(__file__).resolve().parents[2] / 'data' / 'document_list.csv'

SLOTS = {'구성_요소': 'Component', '준비사항': 'Part'}      # 어느 항목의 이름을 어느 레이블에 잇나
PART_NO = re.compile(r'\bP-[A-Z0-9-]+\b')
SPEC = re.compile(r'\s*\d.*$')      # 뒤에 붙은 수량 · 규격(숫자부터 끝까지) — 「씰 키트 2개」 · 「엘리먼트 10µm」


def norm(name):
    name = SPEC.sub('', str(name)).strip()
    return re.sub(r'[\s·()]', '', name).lower()


def candidates(name, nodes):
    key = norm(name)
    same = [n for n in nodes if norm(n.get('name', '')) == key]
    if same:
        return same, '이름'
    near = [n for n in nodes if key and norm(n.get('name', '')) and (key in norm(n.get('name', '')) or norm(n.get('name', '')) in key)]
    return near, '이름'


def scope():
    """{문서 번호: 적용 모델} — 문서 목록의 적용_모델."""
    lines = [l for l in REGISTER.read_text(encoding='utf-8-sig').splitlines() if not l.startswith('#')]
    return {r['문서_번호']: r['적용_모델'] for r in csv.DictReader(lines) if r.get('적용_모델')}


def link_rows(rows, graph):
    models = scope()
    model_of = {a['id']: a.get('model') for a in graph.get('Asset', [])}
    out = []
    for row in rows:
        label = SLOTS.get(row['항목'])
        name = row['내용'].strip()
        if not label or not name or name.startswith('매뉴얼에 없음'):
            continue
        nodes = graph.get(label, [])
        if label == 'Component' and row.get('문서_번호') in models:      # 그 문서를 쓰는 모델의 설비에 든 구성 요소만
            nodes = [n for n in nodes if model_of.get(n.get('asset')) == models[row['문서_번호']]]
        number = PART_NO.search(name)
        if number and label == 'Part':
            hit = [n for n in nodes if n.get('partNo') == number.group(0)]
            if hit:
                out.append(dict(줄=row['줄'], SOP=row['SOP'], 항목=row['항목'], 이름=name, 노드=hit[0]['id'], 레이블=label, 방법='품번', 까닭='품번이 같다'))
                continue
        found, how = candidates(name, nodes)
        kinds = {norm(n['name']) for n in found}
        if found and len(kinds) == 1:
            for n in found:      # 설비마다 있는 같은 구성 요소는 모두 잇는다
                why = '이름이 같다' if n['name'] == name else (f'그래프의 「{n["name"]}」와 표기만 다르다' if norm(n['name']) == norm(name) else f'이름이 일부만 맞는 노드가 「{n["name"]}」 하나뿐이다')
                out.append(dict(줄=row['줄'], SOP=row['SOP'], 항목=row['항목'], 이름=name, 노드=n['id'], 레이블=label, 방법=how, 까닭=why))
        elif found:
            out.append(dict(줄=row['줄'], SOP=row['SOP'], 항목=row['항목'], 이름=name, 노드='', 레이블=label, 방법='남김', 까닭='맞는 노드가 여럿이라 못 정함: ' + ', '.join(sorted({n['name'] for n in found}))))
        else:
            out.append(dict(줄=row['줄'], SOP=row['SOP'], 항목=row['항목'], 이름=name, 노드='new:' + name, 레이블=label, 방법='새로', 까닭='그래프에 없는 이름'))
    return out
