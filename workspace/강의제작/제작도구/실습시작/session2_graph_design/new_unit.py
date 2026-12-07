

# ───────────── python run.py add — 나중에 받은 조각을 돌아가는 랩 DB에 더하기 ─────────────
import json

#ATTACH#


def unit_piece(schema):
    """data/new_unit/graph.json — 나중에 받은 자료를 받은 모델과 같은 스키마로 옮긴 조각. 꼴이 받은 스키마와 맞지 않으면 멈춘다."""
    path = G.DATA / NEW_UNIT / 'graph.json'
    if not path.is_file():
        raise R.Stop(f'{R.rel(path)}이 없습니다 — 받은 파일을 지우거나 옮기지 않습니다.')
    try:
        piece = json.loads(path.read_bytes().decode('utf-8-sig'))
    except UnicodeDecodeError:
        raise R.Stop(f'{R.rel(path)}: UTF-8로 저장되지 않았습니다 — 받은 파일을 그대로 다시 넣습니다.')
    except json.JSONDecodeError as e:
        raise R.Stop(f'{R.rel(path)}:{e.lineno}: JSON으로 읽히지 않습니다({e.msg}) — 받은 파일을 그대로 다시 넣습니다.')
    problems = G.shape(schema, piece)
    if problems:
        raise R.Stop(f'{R.rel(path)}이 data/model/schema.json과 맞지 않습니다 — ' + ' / '.join(problems[:5]) +
                     '. 이 조각은 받은 모델의 스키마로 옮긴 것이라, data/model/을 내 모델로 바꿔 넣었으면 받은 두 파일로 되돌린 뒤 더합니다.')
    return piece


def together(graph, piece):
    """받은 모델과 조각을 합친 그래프 — 같은 노드(레이블 · 식별자)와 같은 관계(이름 · 시작 · 종료)는 하나로 센다.
    → (합친 그래프, 조각에서 새로 생길 노드 수 {레이블: 수}, 이미 받은 모델에 있는 노드 수 {레이블: 수}). 같은 노드인데 속성이 다르면 멈춘다."""
    key = lambda n: (n['labels'][0], n['props']['id'])
    nodes = {key(n): n for n in graph['nodes']}
    fresh, kept = {}, {}
    for n in piece['nodes']:
        k = key(n)
        if k in nodes:
            if nodes[k]['props'] != n['props']:
                raise R.Stop(f'{R.rel(G.DATA / NEW_UNIT / "graph.json")}: 노드 `{k[1]}`({k[0]})의 속성이 data/model/graph.json의 같은 노드와 다릅니다 — '
                             '조각은 받은 모델과 같은 자료로 옮긴 것이어야 합니다.')
            kept[k[0]] = kept.get(k[0], 0) + 1
        else:
            nodes[k] = n
            fresh[k[0]] = fresh.get(k[0], 0) + 1
    rels = {(r['type'], r['a'], r['b']): r for r in graph['rels']}
    for r in piece['rels']:
        rels.setdefault((r['type'], r['a'], r['b']), r)
    return {'nodes': list(nodes.values()), 'rels': list(rels.values())}, fresh, kept


def add(_):
    """조각(data/new_unit/graph.json)의 줄을 app/features/add_unit.cypher로 지금 랩 DB에 더하고, 같은 폴더의 원자료 줄을 받은 표 끝에 붙인다.
    더한 뒤 랩 DB를 「받은 모델 + 조각」과 짝짓는다 — 넣기와 같은 세 짝(개수 · 관계 방향 · 자료형). 받은 모델이 아직 다 들어가지 않았으면 더하지 않는다."""
    schema, graph = G.model()
    piece = unit_piece(schema)
    merged, fresh, kept = together(graph, piece)
    path = G.FEATURES / 'add_unit.cypher'
    parts = G.statements(path)
    if not parts:
        raise R.Blank(f'{R.rel(path)}에 조각을 랩 DB에 더하는 쿼리를 적은 뒤 다시 실행합니다.')
    lines = G.rows_by_name(piece)
    names = [*schema['classes'], *schema['relations']]
    listed = f'(이 모델의 클래스: {" · ".join(schema["classes"])} / 관계: {" · ".join(schema["relations"])})'
    plan = []
    for n, s in parts:
        if G.CONSTRAINT.match(s):
            raise R.Stop(f'{R.rel(path)}:{n}: 제약을 거는 쿼리는 constraints.cypher에 둡니다.')
        used = list(dict.fromkeys(G.PARAM.findall(G.bare(s))))
        if not used:
            raise R.Stop(f'{R.rel(path)}:{n}: 이 쿼리는 조각의 줄을 받지 않습니다 — 조각의 줄은 $클래스이름 · $관계이름으로 받습니다{listed}.')
        unknown = [u for u in used if u not in names]
        if unknown:
            raise R.Stop(f'{R.rel(path)}:{n}: ${unknown[0]}는 이 모델에 없는 이름입니다 — 이름은 data/model/schema.json에 적힌 그대로 씁니다{listed}.')
        plan.append((n, s, {u: lines.get(u, []) for u in used}))
    want = G.model_counts(schema, graph)
    have, _, _ = G.db_counts(schema)
    short = [f'{name} {have.get(name, 0)}/{want[name]}' for name in want if have.get(name, 0) < want[name]]
    if short:
        raise R.Stop('받은 모델이 아직 랩 DB에 다 들어가 있지 않습니다(랩 DB/받은 모델: ' + ' · '.join(short) + ') — python run.py load로 받은 모델부터 넣은 뒤 더합니다.')
    attached = attach_rows(G.DATA)
    before = G.db_total()
    results, error = G.send([(s, p) for _, s, p in plan])
    if error:
        n = plan[min(len(results), len(plan) - 1)][0]
        raise R.Stop(f'{R.rel(path)}:{n}: 이 쿼리에서 DB가 멈췄습니다 — {error.get("message", "")} '
                     '더하는 쿼리는 한 번에 실행하므로 이번 실행으로 랩 DB에 바뀐 것은 없습니다(받은 표에 붙인 원자료 줄은 다시 실행해도 두 번 붙지 않습니다).')
    out = G.inside(schema, merged)
    after = G.db_total()
    done_queries = [(n, G.first_line(s), ' · '.join(f'${u} {len(p[u])}줄' for u in p), G.changed(r['stats'])) for (n, s, p), r in zip(plan, results)]
    differ = [(n, a, b) for n, a, b in out['counts'] if a != b]
    turned = [e for e in out['ends'] if not e['ok']]
    kinds = [s for s in out['stored'] if not s['kind_ok']]
    holes = [s for s in out['stored'] if s['kind_ok'] and not s['count_ok']]
    extra = {**out['extra_labels'], **out['extra_types']}
    problems = len(differ) + len(turned) + len(kinds) + len(holes) + len(extra)
    grew = (after[0] - before[0], after[1] - before[1])
    said = f'이번 실행으로 늘어난 것: 노드 {grew[0]}개 · 관계 {grew[1]}개(더하기 전 노드 {before[0]} · 관계 {before[1]} → 뒤 노드 {after[0]} · 관계 {after[1]}).'
    shared = f' 조각에 든 노드 가운데 이미 받은 모델에 있던 {sum(kept.values())}개(' + ' · '.join(f'{k} {v}' for k, v in kept.items()) + ')는 새로 생기면 안 되는 노드입니다.' if kept else ''
    head = (R.verdict('ok', f'새로 받은 조각이 랩 DB에 더해졌습니다 — 노드 {after[0]}개 · 관계 {after[1]}개',
                      '랩 DB를 「받은 모델 + 조각」과 짝지어 봤습니다. ' + said + shared) if not problems else
            R.verdict('bad', f'「받은 모델 + 조각」과 다르게 들어간 곳이 {problems}곳입니다', '아래 카드의 짝을 읽고 add_unit.cypher의 그 쿼리를 봅니다. ' + said + shared))
    blocks = [head, R.bars('클래스 · 관계마다 개수 — 더하기 전 ↔ 더한 뒤', ('더하기 전', '더한 뒤'), [(n, have.get(n, 0), b) for n, a, b in out['counts']],
                           note='위는 클래스(노드의 레이블)마다, 아래는 관계마다입니다. 조각에서 새로 생길 노드: ' + (' · '.join(f'{k} {v}개' for k, v in fresh.items()) or '없음') + '.')]
    if differ:
        blocks.append(R.cards('「받은 모델 + 조각」과 개수가 다른 것', [{'title': n, 'state': 'bad', 'icon': 'bad', 'lines': [('받은 모델 + 조각', f'{a}개', '글'), ('랩 DB', f'{b}개', '글')]}
                                                          for n, a, b in differ], wide=True))
    if extra:
        blocks.append(R.cards('랩 DB에만 있는 레이블 · 관계', [{'title': k, 'state': 'bad', 'icon': 'bad', 'badge': f'{v}개'} for k, v in extra.items()],
                              note='받은 모델의 schema.json에 없는 이름으로 들어간 노드 · 관계입니다. 이름은 schema.json에 적힌 그대로 씁니다.'))
    if turned:
        blocks.append(R.cards('시작 → 종료 레이블이 schema.json과 다른 관계', [{'title': e['type'], 'badge': f'{e["count"]}개', 'state': 'bad', 'icon': 'bad',
                                                                 'lines': [('랩 DB', f'{e["from"]} → {e["to"]}', '글'), ('schema.json', e['want'], '글')]} for e in turned], wide=True))
    if kinds or holes:
        blocks.append(R.cards('자료형 · 값이 다른 속성', [{'title': f'{s["class"]}.{s["prop"]}', 'state': 'bad', 'icon': 'bad',
                                                  'lines': [('스키마', s['schema'], '글'), ('랩 DB에 든 값', s['db'], '글'), ('값이 든 노드(랩 DB / 받은 모델 + 조각)', f'{s["db_n"]} / {s["model_n"]}', '글')]}
                                                 for s in kinds + holes], wide=True, note=STORED_NOTE))
    more = G.surplus(out['counts'], out['extra_labels'], out['extra_types'], out['ends'])
    if more:
        blocks.append(R.cards('「받은 모델 + 조각」보다 더 들어간 것은 다시 더해도 랩 DB에 남습니다', [{'title': ' · '.join(more), 'state': 'warn', 'icon': 'warn', 'lines': [
            ('고치기', '더 들어간 까닭을 add_unit.cypher에서 이 이름을 더하는 쿼리에서 찾아 고칩니다', '글'),
            ('비우기', 'python run.py clear — 이 폴더의 랩 DB에서 노드와 관계를 모두 지웁니다(유일 제약은 남습니다)', '글'),
            ('다시 넣기', 'python run.py load — 받은 모델부터 다시 넣습니다', '글'),
            ('다시 더하기', 'python run.py add — 고친 쿼리로 조각을 더합니다', '글')]}], wide=True))
    blocks.append(R.folded(R.table('실행한 더하는 쿼리', ['줄', '쿼리 첫 줄', '넘긴 줄', '바뀐 것'], [[f'add_unit.cypher:{n}', s, p, c] for n, s, p, c in done_queries],
                                   note='더하는 쿼리는 모두 한 번에(한 트랜잭션으로) 실행합니다. 하나라도 멈추면 랩 DB는 아무것도 바뀌지 않습니다.')))
    blocks.append(R.cards('받은 표에 붙인 원자료 줄', [{'title': name, 'lines': [('이번에 붙인 줄', ' · '.join(str(n) for n, _ in rows) or '없음(이미 붙어 있음)', '글')]}
                                                for name, rows in attached],
                          note='기대 답의 근거로 찾을 수 있게 data/new_unit/의 원자료 줄을 받은 표 끝에 붙였습니다. 같은 줄을 두 번 붙이지 않습니다.'))
    return done(blocks, not problems, counts={n: [have.get(n, 0), a, b] for n, a, b in out['counts']}, grew=list(grew), fresh=fresh, kept=kept,
                turned=[[e['type'], e['from'], e['to'], e['count']] for e in turned], kinds=[[s['class'], s['prop'], s['schema'], s['db']] for s in kinds],
                holes=[[s['class'], s['prop'], s['db_n'], s['model_n']] for s in holes], extra=extra, surplus=more, after=list(after),
                attached={name: [n for n, _ in rows] for name, rows in attached})


COMMANDS['add'] = ('새로 받은 조각 더하기', add)
