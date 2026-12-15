"""새 설비 자료 더하기 — 미리 만들어 둔 코드, 고치지 않는다. python run.py add-unit이 부른다.

추가 단계에서 쓰는 새 설비의 자료는 이 폴더 맨 위 extra/new_unit/에 들어 있다 — 받은 원자료(data/) 밖에 두어, add-unit을 돌리기 전까지는 경보 · 계측값 기록 ·
그래프와 섞이지 않는다. add-unit은 extra/new_unit/의 경보 · 계측값 기록 · 그래프를 data/의 같은 자료 뒤에 더한다. 매뉴얼 · 메모 같은 글은 extra/new_unit/에 그대로 둔다.
- extra/new_unit/ 폴더가 없으면 아무것도 쓰지 않고 그렇다고 알리며 멈춘다.
- 이미 더했으면(새 자료의 줄 · 노드 · 관계가 data/에 모두 있으면) 다시 더하지 않고 그렇다고 알린다. 일부만 있으면 손으로 고친 것과 섞이지 않게
  아무것도 쓰지 않고 멈춘다.
- 경보 · 계측값 기록은 첫 줄(열 이름)이 같아야 더한다. 그래프는 새 노드 id가 이미 있는 노드와 겹치지 않고, 관계의 양 끝이 모두 그래프에 있어야 더한다.
- 세 파일을 모두 따져 본 뒤에야 쓴다 — 하나라도 걸리면 아무것도 쓰지 않는다.
"""
from pathlib import Path
import json
import os

FOLDER = 'extra/new_unit'
TARGETS = {'alarms.csv': 'data/alarms.csv', 'values.csv': 'data/timeseries/values.csv', 'graph.json': 'data/model/graph.json'}
WHAT = {'alarms.csv': '경보', 'values.csv': '계측값 기록'}


class Stop(Exception):
    """더할 수 없다 — 그 파일과 까닭."""


def _lines(text):
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith('\n'):
        lines[-1] += '\n'
    return lines


def _csv(name, have, new):
    """CSV 하나 → (더한 글, 더한 줄 수). 새 줄이 모두 이미 있으면 (None, 0)."""
    old, add = _lines(have), _lines(new)
    if not add or not old or add[0] != old[0]:
        raise Stop(f'{FOLDER}/{name}의 첫 줄(열 이름)이 {TARGETS[name]}와 다릅니다.')
    present = set(old[1:])
    there = sum(row in present for row in add[1:])
    if there == len(add) - 1:
        return None, 0
    if there:
        raise Stop(f'{TARGETS[name]}에 {FOLDER}/{name}의 줄 {len(add) - 1}개 가운데 {there}개만 있습니다 — 손으로 고친 것과 섞이지 않게 더하지 않았습니다.')
    return ''.join(old + add[1:]), len(add) - 1


def _graph(have, new):
    """그래프 하나 → (더한 글, (노드 수, 관계 수)). 새 노드 · 관계가 모두 이미 있으면 (None, (0, 0))."""
    g, add = json.loads(have), json.loads(new)
    ids = {n['props']['id'] for n in g['nodes']}
    rels = {(r['type'], r['a'], r['b']) for r in g['rels']}
    new_ids = [n['props']['id'] for n in add['nodes']]
    new_rels = [(r['type'], r['a'], r['b']) for r in add['rels']]
    if len(set(new_ids)) != len(new_ids):
        raise Stop(f'{FOLDER}/graph.json에 같은 id의 노드가 두 번 있습니다.')
    there = sum(i in ids for i in new_ids) + sum(r in rels for r in new_rels)
    if there == len(new_ids) + len(new_rels):
        return None, (0, 0)
    if there:
        raise Stop(f'{TARGETS["graph.json"]}에 {FOLDER}/graph.json의 노드 · 관계 가운데 일부만 있습니다 — 손으로 고친 것과 섞이지 않게 더하지 않았습니다.')
    known = ids | set(new_ids)
    loose = [f'{t} {a} → {b}' for t, a, b in new_rels if a not in known or b not in known]
    if loose:
        raise Stop(f'{FOLDER}/graph.json의 관계 가운데 끝(id)이 그래프에 없는 것이 있습니다: {", ".join(loose[:5])}')
    text = json.dumps({'nodes': g['nodes'] + add['nodes'], 'rels': g['rels'] + add['rels']}, ensure_ascii=False, indent=1) + '\n'
    return text, (len(new_ids), len(new_rels))


def plan(have, new):
    """have = {data/ 쪽 경로: 글}, new = {새 자료 이름: 글} → ({data/ 쪽 경로: 더한 글}, 알릴 말). 이미 다 더했으면 첫 값이 빈 dict다."""
    missing = [name for name in TARGETS if name not in new]
    if missing:
        raise Stop(f'{FOLDER}에 {", ".join(missing)}이 없습니다.')
    out, said, done = {}, [], []
    for name, target in TARGETS.items():
        if name == 'graph.json':
            text, (nodes, links) = _graph(have[target], new[name])
            count = f'그래프 노드 {nodes}개 · 관계 {links}개'
        else:
            text, rows = _csv(name, have[target], new[name])
            count = f'{WHAT[name]} {rows}줄'
        if text is None:
            done.append(target)
        else:
            out[target] = text
            said.append(f'{count}({target})')
    if done and out:
        raise Stop(f'{", ".join(done)}에는 이미 더했는데 {", ".join(out)}에는 아직입니다 — 손으로 고친 것과 섞이지 않게 더하지 않았습니다.')
    return out, (' · '.join(said) if out else '')


def merge(root):
    """root(랩 폴더)의 extra/new_unit/ 자료를 data/에 더해 쓴다. 돌려주는 값 = 알릴 말(이미 다 더했으면 빈 글)."""
    root = Path(root)
    folder = root / FOLDER
    if not folder.is_dir():
        raise Stop(f'새 설비 자료가 없습니다 — 이 폴더 맨 위에 {FOLDER}/ 폴더가 없어요. 처음 받은 실습 압축 파일에 들어 있으니, 그 폴더를 같은 자리에 되살린 뒤 다시 실행합니다.')
    new = {name: (folder / name).read_text(encoding='utf-8') for name in TARGETS if (folder / name).is_file()}
    have = {target: (root / target).read_text(encoding='utf-8') for target in TARGETS.values()}
    out, said = plan(have, new)
    for target, text in out.items():
        tmp = root / (target + '.tmp')
        tmp.write_text(text, encoding='utf-8', newline='\n')
        os.replace(tmp, root / target)
    return said
