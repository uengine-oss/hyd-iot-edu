"""터미널에 보이기 — 받은 모델, 넘긴 줄, 랩 DB가 돌려준 것(만든 개수 · 결과 줄 · 오류)을 고치지 않고 그대로. 미리 만들어 둔 코드 — 고치지 않는다."""
import json

from app.utils import graphlab as G


def say(text):
    print(text)


def model(schema, graph, rows, keys):
    say('[받은 모델 — data/model/]')
    for c in schema.classes:
        props = ', '.join(f'{p.name}({p.kind}{"·필수" if p.required else ""})' for p in c.props)
        say(f'  {c.name} — 식별자: {" + ".join(c.id_columns)} ({c.table.name}) · 속성: {props or "없음"}')
    for r in schema.relations:
        say(f'  ({r.start.name})-[:{r.name}]->({r.end.name})' + (f' {":".join(r.cardinality)}' if r.cardinality else ''))
    say('\n[넣을 때 쿼리에 넘기는 줄 — $이름으로 받는다]')
    for name, items in rows.items():
        say(f'  ${name}: {len(items)}줄 · 칸 {", ".join(keys[name])}')
    sample = next((items[0] for items in rows.values() if items), None)
    if sample:
        say('  예(첫 줄): ' + json.dumps(sample, ensure_ascii=False))


def sent(params, note):
    say(f'[넘긴 줄 — {note}]')
    say('  ' + ' · '.join(f'${name} {len(items)}줄' for name, items in params.items()))


def stats_text(stats):
    parts = [f'{label} {stats[key]}' for key, label in G.STATS if stats.get(key)]
    return ' · '.join(parts) if parts else '바뀐 것 없음'


def results(where, done, total):
    """쿼리마다 랩 DB가 돌려준 것. 오류가 났으면 그 쿼리에서 멈췄다고 알린다 → 종료 코드."""
    say(f'[{where} — 쿼리 {total}개]')
    for first, last, result, error in done:
        span = f'{first}줄' if first == last else f'{first}~{last}줄'
        if error:
            say(f'  쿼리 ({span}) — Neo4j 오류')
            say(f'    {error.get("code", "")}')
            say(f'    {error.get("message", "")}')
            left = total - len(done)
            say(f'  이 쿼리에서 멈췄어요. 앞의 쿼리 {len(done) - 1}개만 들어갔고, 이 쿼리는 Neo4j가 되돌렸고, 뒤의 쿼리 {left}개는 보내지 않았어요.')
            return 1
        say(f'  쿼리 ({span}) — {stats_text(result.get("stats", {}))}')
        data = result.get('data') or []
        if result.get('columns') and data:
            say('    ' + ' | '.join(result['columns']))
            for item in data[:20]:
                say('    ' + ' | '.join(json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v for v in item['row']))
            if len(data) > 20:
                say(f'    … 모두 {len(data)}줄')
    return 0
