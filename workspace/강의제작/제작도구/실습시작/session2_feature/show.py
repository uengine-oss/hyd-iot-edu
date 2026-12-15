"""터미널에 보이기 — 넣는 스키마, 넣기 전 검증, 만든 쿼리와 랩 DB가 돌려준 것(만든 개수 · 결과 줄 · 오류)을 고치지 않고 그대로. 미리 만들어 둔 코드 — 고치지 않는다."""
import json
import re
import unicodedata

from app.utils import graphlab as G
from app.utils.schema import card_text
from app.utils.tables import squash


def say(text=''):
    print(text)


def problems(items, title=''):
    if title:
        say(f'[{title}]')
    for p in items:
        for line in p.lines():
            say(line)


def schema(s):
    say('[스키마 — 클래스 · 속성 · 관계]')
    for c in s.classes:
        props = ', '.join(f'{p.name}({p.kind}{"·필수" if p.required else ""})' for p in c.props)
        say(f'  {c.name} — 식별자: {c.identifier} · 속성: {props or "없음"}')
    for r in s.relations:
        say(f'  ({r.start.name})-[:{r.name}]->({r.end.name}) {card_text(r.cardinality)}')


def columns(tables):
    say('\n[원자료 표마다 열 — 매핑 표에 적을 이름]')
    for name, t in tables.items():
        say(f'  {name} {len(t.rows)}줄: {", ".join(t.header)}')


def built(bound, graph):
    """넣기 전 검증을 통과한 엮음 — 원자료 몇 줄이 노드 · 연결 몇 개가 되나."""
    say('[넣기 전 검증 — 통과]')
    for c in bound.classes:
        say(f'  {c.table.name} {graph.rows[c.name]}줄 → {c.name} {len(graph.instances[c.name])}개 (식별자: {" + ".join(c.id_columns)})')
    for r in bound.relations:
        say(f'  {r.table.name} {graph.link_rows[r.name]}줄 → {r.name} {len(graph.links[r.name])}개 ({r.start.name} → {r.end.name})')
    if bound.notes or graph.notes:
        problems(bound.notes + graph.notes, '알아 둘 것')


def stats_text(stats):
    parts = [f'{label} {stats[key]}개' for key, label in G.STATS if stats.get(key)]
    return ' · '.join(parts) if parts else '바뀐 것 없음'


def sent(note, query, size, result, error):
    say(f'  // {note}' + (f' — 넘긴 줄 {size}개' if size is not None else ''))
    for line in query.splitlines():
        say(f'    {line}')
    if error:
        say('    → Neo4j 오류')
        say(f'      {error.get("code", "")}')
        say(f'      {error.get("message", "")}')
    else:
        say(f'    → {stats_text(result.get("stats", {}))}')


def counts(before, after):
    """넣기 앞뒤의 개수 — 레이블 · 관계마다, 늘어난 것(지웠으면 줄어든 것)."""
    (nodes0, links0), (nodes1, links1) = before, after
    say('\n[랩 DB에 든 것]')
    say('  노드: ' + (' · '.join(f'{k} {v}개' for k, v in nodes1.items()) or '없음'))
    say('  관계: ' + (' · '.join(f'{k} {v}개' for k, v in links1.items()) or '없음'))
    grown = sum(nodes1.values()) - sum(nodes0.values()), sum(links1.values()) - sum(links0.values())
    if min(grown) >= 0:
        say(f'  늘어난 것: 노드 {grown[0]}개 · 관계 {grown[1]}개')
    elif max(grown) <= 0:
        say(f'  줄어든 것: 노드 {-grown[0]}개 · 관계 {-grown[1]}개')
    else:
        say(f'  달라진 수: 노드 {grown[0]:+}개 · 관계 {grown[1]:+}개')
    changed = [f'{k} {nodes0.get(k, 0)}개 → {v}개' for k, v in nodes1.items() if nodes0.get(k, 0) != v]
    changed += [f'{k} {v}개 → 0개' for k, v in nodes0.items() if k not in nodes1]
    if changed and sum(nodes0.values()):
        say('  바뀐 레이블: ' + ' · '.join(changed))


# ───────────── 질문의 답 — 답안지와 나란히 ─────────────
def cell_text(value):
    if isinstance(value, list):
        return ', '.join(cell_text(v) for v in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return '(빈 값)' if value is None else str(value)


def answer(number, value, where, expected, result, error):
    """질문 하나를 물어볼 값 하나로 물은 결과 — 답안지 줄과 랩 DB가 돌려준 줄을 같은 값끼리 한 줄에 나란히. 같다 · 다르다는 가르지 않는다."""
    head = f'[질문 {number}' + (f' · 물어볼 값 {value}' if value is not None else '') + f'] {where}'      # 「물을 값」은 소리로 마시는 물로 들린다(사실표 01 「소리로 헷갈리는 말」)
    say(head)
    if error:
        say('  → Neo4j 오류')
        say(f'    {error.get("code", "")}')
        say(f'    {error.get("message", "")}')
        return
    rows = [' | '.join(cell_text(v) for v in item['row']) for item in result.get('data') or []]
    say(f'  답안지 {len(expected)}줄 · 랩 DB가 돌려준 줄 {len(rows)}줄' + (f' ({" | ".join(result.get("columns") or [])})' if result.get('columns') else ''))
    pairs = align([text for _, text, _ in expected], rows)
    size = max([width(x) for x, _ in pairs] + [8])
    say(f'    {"답안지" + " " * (size - width("답안지"))}  │  랩 DB')
    for x, y in pairs:
        say(f'    {x}{" " * (size - width(x))}  │  {y}')


def align(expected, result):
    """답안지와 꺼낸 답을 같은 차례로 나란히 — [(답안지 줄, 꺼낸 답 줄)]. 같은 값들로 된 줄(칸 차례 · 띄어쓰기 · 영어 대소문자 · 나눔표가 달라도)은 한 줄에 놓고,
    한쪽에만 있는 줄은 그 차례 자리에 홀로 둔다. 같다 · 다르다를 가르지 않는다 — 사람이 눈으로 비교하기 쉽게 놓기만 한다."""
    groups = {}
    for side, texts in ((0, expected), (1, result)):
        for text in texts:
            key = tuple(sorted(x for x in (squash(c) for c in re.split(r'[|,/·;:]', text)) if x))
            groups.setdefault(key, ([], []))[side].append(text)
    join_contained(groups)
    out = []
    for left, right in sorted(groups.values(), key=lambda g: natural((g[1] or g[0])[0])):
        out += [(left[i] if i < len(left) else '', right[i] if i < len(right) else '') for i in range(max(len(left), len(right)))]
    return out


def join_contained(groups):
    """한쪽에만 남은 줄 가운데, 한쪽 줄의 값들이 다른 쪽 줄의 값들에 모두 들어 있는 짝(답안지에 물은 값을 하나 더 적은 줄처럼)을 한 줄에 놓는다.
    서로만 그렇게 맞고 줄 수도 같을 때만 놓고, 여럿과 걸치면 홀로 둔다."""
    def lonely(side):
        return [k for k, g in groups.items() if g[side] and not g[1 - side]]

    def inside(a, b):
        return set(a) <= set(b) or set(b) <= set(a)

    for side in (1, 0):
        for key in lonely(side):
            others = lonely(1 - side)
            mates = [k for k in others if inside(k, key)]
            rows = list(groups[key][side])
            if not mates or sum(len(groups[k][1 - side]) for k in mates) != len(rows):
                continue
            if any(sum(inside(k, other) for other in lonely(side)) != 1 for k in mates):
                continue
            for k in mates:
                take = len(groups[k][1 - side])
                groups[k][side].extend(rows[:take])
                rows = rows[take:]
            del groups[key]


def natural(text):
    return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', squash(text))]


def width(text):
    """터미널에 찍힐 너비 — 한글 같은 넓은 글자는 두 칸."""
    return sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in str(text))
