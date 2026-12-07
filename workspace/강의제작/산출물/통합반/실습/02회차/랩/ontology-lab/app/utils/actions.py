"""명령마다 결과 화면에 그릴 블록 — python run.py · build · ask. 값은 모두 방금 실행한 결과다. 제공 코드 — 고치지 않는다."""
import json

from app.utils import design as D
from app.utils import results as R

TITLE = '온톨로지 설계'


def done(blocks, ok, **summary):
    return {'blocks': blocks, 'ok': ok, 'summary': summary}


# ───────────── python run.py ─────────────
def sources(_):
    tables = D.data_tables()
    others = sorted(p.name for p in D.DATA.iterdir() if p.is_file() and p.suffix != '.csv')
    total = sum(len(rows) for _, rows in tables.values())
    blocks = [R.verdict('info', f'받은 원자료 표 {len(tables)}개 · 모두 {total}줄',
                        '표마다 칸 이름과 줄 수, 앞의 줄 몇 개입니다. 표를 채워 넣고 묻기 시작하면 이 화면에 내 스키마 · 넣은 개수 · 질문의 답이 차례로 나타납니다.'),
              R.cards('받은 표', [{'title': name, 'badge': f'{len(rows)}줄', 'lines': [('칸', ' · '.join(head))]} for name, (head, rows) in tables.items()],
                      note=('data/에는 표 말고 ' + ' · '.join(others) + '도 있습니다.') if others else '')]
    for name, (head, rows) in tables.items():
        blocks.append(R.table(f'{name} — 앞의 {min(3, len(rows))}줄', ['줄', *head], [[n, *[row[c] for c in head]] for n, row in rows[:3]],
                              note='「줄」은 편집기에 보이는 줄 번호입니다(맨 첫 줄이 열 이름).'))
    return done(blocks, True, tables={name: len(rows) for name, (_, rows) in tables.items()})


# ───────────── python run.py build ─────────────
CHECKS = [('식별자', '원자료 한 줄이 인스턴스 하나가 되고, 식별자가 하나만 가리키는가'),
          ('필수 여부', '필수로 정한 속성에 빈 값이 없는가'),
          ('자료형', '글자 · 수 · 날짜로 정한 대로 읽히는가'),
          ('관계의 시작 · 종료', '연결마다 시작과 종료 인스턴스를 식별자로 찾았는가'),
          ('카디널리티', '「몇 대 몇」으로 정한 수를 넘는 연결이 없는가'),
          ('적어도 하나', '「적어도 하나」로 정한 쪽의 인스턴스마다 연결이 있는가')]


def build(_):
    tables = D.data_tables()
    try:
        schema = D.schema_tables(tables)
    except D.ShapeErrors as exc:
        D.drop_model()
        return done([R.verdict('bad', f'표 꼴을 고칠 곳이 {len(exc.items)}곳입니다', '넣기 전에 표부터 읽을 수 있어야 합니다. 카드마다 적힌 파일:줄을 열어 고친 뒤 다시 실행합니다.'),
                     R.cards('표 꼴', [{'title': x.split(': ', 1)[0], 'state': 'bad', 'icon': 'bad', 'text': x.split(': ', 1)[1]} for x in exc.items], wide=True)],
                    False, passed=False, shape=exc.items, errors=[], notices=[])
    graph, report = D.fill(schema, tables)
    errors, notices = report['errors'], report['notices']
    value = D.schema_json(schema)
    before = baseline(value)      # 넓히기 전과 뒤를 견줄 판 — 마지막으로 스키마가 달랐던 직전 판(새 모델을 쓰기 전에 읽어 둔다)
    if not errors:
        broken = D.model_errors(value, graph)
        if broken:      # 제공 코드가 만든 모델이 스스로 어긋나면 제공 코드의 결함이다
            raise RuntimeError('넣은 모델이 구조 검사에 걸렸습니다: ' + ' / '.join(broken[:3]))
        D.write_model(value, graph)
        remember(value, graph, before)
    else:
        D.drop_model()
    blocks = [R.verdict('ok', f'넣기 전 검증을 통과했습니다 — 인스턴스 {len(graph["nodes"])}개 · 연결 {len(graph["rels"])}개',
                        'output/schema.json · output/graph.json을 썼습니다. 아래에서 검증이 원자료와 무엇을 맞춰 봤는지 확인합니다.')
              if not errors else
              R.verdict('bad', f'넣기 전 검증에서 {len({check for check, _ in errors})}가지 검사에 걸렸습니다', '모델 파일을 쓰지 않았습니다. 카드의 말을 읽고 걸린 원자료 줄을 열어, 표를 고칠지 자료를 물을지 정한 뒤 다시 넣습니다.')]
    blocks.append(schema_figure(schema, report))
    blocks.append(R.cards('넣기 전 검증이 원자료와 맞춰 본 것', checklist(schema, report), wide=True,
                          note='통과해도 늘 보입니다. 원자료 줄 수와 만든 인스턴스 · 연결 수, 검사마다 어긴 수입니다.'))
    if errors:
        blocks.append(R.cards('검증에 걸린 것', [{'title': check, 'state': 'bad', 'icon': 'bad', 'text': text} for check, text in errors], wide=True))
    if notices:
        blocks.append(R.cards('알려 둘 것(걸림은 아님)', [{'title': check, 'state': 'warn', 'icon': 'warn', 'text': text} for check, text in notices], wide=True))
    blocks += examples(schema, report)
    if not errors and before:
        blocks += widened(before, value, graph)
    small = neighbourhood(graph)
    if small:
        blocks.append(small)
    return done(blocks, not errors, passed=not errors, shape=[], errors=[list(x) for x in errors], notices=[list(x) for x in notices],
                classes=report['classes'], relations=report['relations'])


HISTORY = D.OUTPUT / 'history.json'


def baseline(value):
    """넓히기 전 → 뒤를 견줄 모델 (스키마, 그래프) — 마지막으로 스키마가 이번과 달랐던 판.
    같은 표로 build를 여러 번 돌려도(AI가 먼저 돌리고 내가 다시 돌려도) 넓히기 전 → 뒤가 남는다. 기억은 output/history.json이고, 검증에 걸린 build는 기억을 바꾸지 않는다."""
    try:
        memo = json.loads(HISTORY.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    last, before = memo.get('last'), memo.get('before_change')
    pick = last if last and last.get('schema') != value else before
    if not pick:
        return None
    old = (pick.get('schema'), pick.get('graph'))
    try:
        return None if D.model_errors(*old) else old
    except Exception:      # 손으로 고친 기억 파일 — 넓히기 전 → 뒤만 보이지 않는다
        return None


def remember(value, graph, before):
    """이번 판을 기억해 둔다 — 다음 build가 넓히기 전 → 뒤를 견줄 판을 찾는다."""
    memo = {'last': {'schema': value, 'graph': graph}, 'before_change': {'schema': before[0], 'graph': before[1]} if before else None}
    HISTORY.write_text(json.dumps(memo, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')


def widened(before, value, graph):
    """직전 모델에 있던 클래스에 새로 생긴 속성이 있으면, 이미 있던 인스턴스 하나의 그 속성을 넓히기 전 → 뒤로 나란히 보이고 몇 개에 채워졌는지 센다(이론: 있던 인스턴스에 값을 채운다)."""
    old_schema, old_graph = before
    kinds = lambda spec: {**spec['required'], **spec['optional']}
    added = {cls: [p for p in kinds(spec) if p not in kinds(old_schema['classes'][cls])]
             for cls, spec in value['classes'].items() if cls in old_schema['classes']}
    added = {cls: props for cls, props in added.items() if props}
    old_nodes = {(n['labels'][0], n['props']['id']): n['props'] for n in old_graph['nodes']}
    said, pick = [], None
    for cls, props in added.items():
        mine = [n['props'] for n in graph['nodes'] if n['labels'][0] == cls]
        said += [f'{cls} {len(mine)}개 가운데 {sum(p in x for x in mine)}개에 {p} 값이 채워졌습니다' for p in props]
        if pick is None:
            pick = next(((cls, props, old_nodes[(cls, x['id'])], x) for x in mine if (cls, x['id']) in old_nodes), None)
    if pick is None:      # 이미 있던 인스턴스가 없으면 「있던 인스턴스에도 들어간다」를 보일 것이 없다
        return []
    cls, props, old, new = pick
    card = lambda title, node, state: R.cards(title, [{'title': f'{cls} `{node["id"]}`', 'kind': cls, 'state': state, 'lines': [(p, D.shown(node.get(p)), '글') for p in props]}])
    return [R.pair(f'새로 더한 속성 — 이미 있던 인스턴스의 넓히기 전 → 뒤 ({cls})', card('넓히기 전', old, ''), card('넓힌 뒤', new, 'ok'),
                   note='\n'.join(said))]


def schema_figure(schema, report):
    nodes = [R.node(c, c, badge=f'{report["classes"][c]["instances"]}개', props={'뜻': v['meaning'], '식별자': v['id_text'], '원자료': v['table'], **{p: D.WORD[x['type']] + (' · 필수' if x['required'] else '') for p, x in v['props'].items()}})
             for c, v in schema['classes'].items()]
    links = [R.edge(r['from'], r['to'], f'{name} {r["card"]}') for name, r in schema['relations'].items()]
    return R.graph('내 스키마 한 장', nodes, links, note='상자는 클래스, 화살표는 관계(이름과 몇 대 몇)입니다.')


def checklist(schema, report):
    by = {}
    for check, _ in report['errors']:
        by[check] = by.get(check, 0) + 1
    lines = {name: [] for name, _ in CHECKS}
    for cls, s in report['classes'].items():
        same = '=' if s['instances'] == s['rows'] else '←'
        extra = [f'식별자 겹침 {s["merged"]}', f'같은 식별자인데 다른 값 {s["clash"]}'] + ([f'식별자 칸이 빈 줄 {s["blank"]}'] if s['blank'] else [])
        lines['식별자'].append((cls, f'{s["instances"]}개 {same} {s["table"]} {s["rows"]}줄 · ' + ' · '.join(extra), '글'))
        lines['필수 여부'].append((cls, f'필수인데 빈 값 {s["empty"]}', '글'))
        lines['자료형'].append((cls, f'자료형에 맞지 않는 값 {s["wrong"]}', '글'))
    for name, s in report['relations'].items():
        same = '=' if s['links'] == s['rows'] else '←'
        extra = ([f'식별자 칸이 빈 줄 {s["blank"]}'] if s['blank'] else []) + ([f'같은 연결로 합친 줄 {s["twice"]}'] if s['twice'] else [])
        lines['관계의 시작 · 종료'].append((name, f'연결 {s["links"]}개 {same} {s["table"]} {s["rows"]}줄 · 시작 · 종료를 못 찾은 줄 {s["lost"]}' + ''.join(' · ' + x for x in extra), '글'))
        lines['카디널리티'].append((name, f'{schema["relations"][name]["card"]} · 어김 {s["card"]}', '글'))
        least = schema['relations'][name]['least']
        lines['적어도 하나'].append((name, ('정한 쪽 ' + ' · '.join({'from': '시작마다', 'to': '종료마다'}[x] for x in least) + f' · 어김 {s["least"]}') if least else '정하지 않음', '글'))
    return [{'title': name, 'badge': f'걸림 {by.get(name, 0)}', 'state': 'bad' if by.get(name) else 'ok', 'icon': 'bad' if by.get(name) else 'ok',
             'text': what, 'lines': lines[name] or [('—', '이 검사를 받을 줄이 아직 없습니다', '글')]} for name, what in CHECKS]


def examples(schema, report):
    """원자료 한 줄과 그 줄로 만든 인스턴스 하나를 나란히 — 식별자 조각이 가장 많은 클래스 하나(식별자가 어떻게 지어지는지 가장 잘 보인다)."""
    out = []
    picked = sorted(report['examples'], key=lambda c: -len(schema['classes'][c]['id'][0]))[:1]
    for cls in picked:
        line, row, node = report['examples'][cls]
        c = schema['classes'][cls]
        source = {'kind': 'source', 'title': f'원자료 {c["table"]}의 {line}번째 줄', 'lines': [(1, ','.join(row)), (line, ','.join(row.values()))]}
        card = R.cards('', [{'title': f'{cls} `{node["props"]["id"]}`', 'kind': cls, 'state': 'ok',
                              'lines': [('식별자', f'{c["id_text"]} → {node["props"]["id"]}', '글')] +
                                       [(p, D.shown(node['props'].get(p)) + f'  ← {x["col"]}', '글') for p, x in c['props'].items()]}])
        out.append(R.pair(f'원자료 한 줄 → 인스턴스 하나 ({cls})', source, card,
                          note='원자료 표의 한 줄이 인스턴스 하나가 되고, 식별자는 내가 정한 꼴로 지어집니다. 속성 값 뒤의 「← 칸 이름」이 그 값이 온 원자료 칸입니다.'))
    return out


def neighbourhood(graph, far=22):
    if not graph['nodes']:
        return None
    root = graph['nodes'][0]['props']['id']
    label = {}
    for n in graph['nodes']:
        label.setdefault(n['props']['id'], n)
    picked, edges, ring = [root], [], [root]
    for _ in range(2):
        nxt = []
        for r in graph['rels']:
            for here, there in ((r['a'], r['b']), (r['b'], r['a'])):
                if here in ring and len(picked) < far and there not in picked:
                    picked.append(there)
                    nxt.append(there)
        ring = nxt
    edges = [R.edge(r['a'], r['b'], r['type']) for r in graph['rels'] if r['a'] in picked and r['b'] in picked]
    return R.graph(f'`{root}`에서 두 걸음 — 넣은 인스턴스와 연결 몇 개', [R.graph_node(label[i]) for i in picked if i in label], edges,
                   note=f'맨 처음 넣은 인스턴스에서 연결을 두 걸음까지 따라간 모습입니다(많으면 {far}개까지만 그립니다).')


# ───────────── python run.py ask [번호] ─────────────
def ask(args):
    schema, results, pending = D.ask(args.get('number'))
    tally = {w: sum(r['verdict'] == w for r in results) for w in ('같음', '다름', '못 물음')}
    answered = tally['같음'] == len(results)
    checks = [x for r in results for x in r['problems']]      # 기대 답 표에서 볼 곳(꼴 · 근거) — 답 견줌과 다른 일이라 판정 머리와 따로 알린다
    same = f'질문 {results[0]["no"]}의 답이 기대 답과 같습니다' if len(results) == 1 else f'질문 {len(results)}개 모두 기대 답과 같습니다'
    head = (R.verdict('ok', same, '물을 값마다 결과 줄과 기대 줄을 줄 수까지 견줬습니다.') if answered else
            R.verdict('bad', ' · '.join(f'{w} {n}' for w, n in tally.items() if n), '같음이 아닌 질문의 카드와 표를 봅니다. 기대가 틀렸는지 표가 틀렸는지는 원자료 줄로 정합니다.'))
    blocks = [head]
    if checks:
        blocks.append(R.verdict('warn', f'기대 답 표에서 볼 곳이 {len(checks)}곳입니다',
                                '답을 견준 결과와는 따로 봅니다. 「기대 답에서 볼 곳」 카드의 파일:줄을 열어 고칩니다 — 근거로 원자료 줄을 찾지 못한 기대 답은 원자료에서 왔는지 아직 확인되지 않은 것입니다.'))
    ok = answered and not checks
    if pending:      # 걸림이 아니라 알림 — 질문 표에 더하면 그때 견준다
        said = f'질문 표에 아직 없는 질문 {" · ".join(map(str, pending["numbers"]))}의 기대 답 {pending["rows"]}줄 — 질문 표에 더하면 견줍니다'
        blocks.append(R.cards('', [{'title': said, 'state': 'warn', 'icon': 'warn'}]))
    for res in results:
        blocks += question_blocks(schema, res)
    summary = {str(r['no']): {'verdict': r['verdict'], 'reason': r.get('reason', ''), 'problems': r['problems'], 'path': r['path'],
                              'values': [{'value': v['value'], 'expected': v['expected'], 'got': v['got'],
                                          'only_expected': [[' | '.join(k), a, b] for k, (a, b) in v['only_expected'].items()],
                                          'only_result': [[' | '.join(k), a, b] for k, (a, b) in v['only_result'].items()]} for v in r['values']]}
               for r in results}
    return done(blocks, ok, questions=summary, pending=pending)


def question_blocks(schema, res):
    state = {'같음': 'ok', '다름': 'bad', '못 물음': 'bad'}[res['verdict']]
    lines = []
    if res['verdict'] == '못 물음':
        lines.append(('멈춘 까닭', res['reason'], '글'))
    else:
        lines += [(f'물을 값 {v["value"]}', f'기대 {v["expected"]}줄 · 결과 {v["got"]}줄 — ' +
                   ('같음' if not (v['only_expected'] or v['only_result'] or v['no_expected']) else '기대 답 줄이 없음' if v['no_expected'] else '다름'), '글') for v in res['values']]
    out = [R.cards(f'질문 {res["no"]} — {res["verdict"]}', [{'title': res['text'], 'badge': res['verdict'], 'state': state, 'icon': state, 'lines': lines}], wide=True)]
    if res['verdict'] != '못 물음' and res.get('steps') is not None:
        classes = [res['looks'][0][0]] if not res['steps'] else []
        nodes = {c: R.node(c, c) for c in classes}
        for name, here, there, forward in res['steps']:
            nodes.setdefault(here, R.node(here, here))
            nodes.setdefault(there, R.node(there, there))
        links = [R.edge(here if forward else there, there if forward else here, name, 'hit') for name, here, there, forward in res['steps']]
        out.append(R.graph(f'질문 {res["no"]} — 따라간 길', list(nodes.values()), links,
                           note='관계는 그은 방향 그대로 그렸습니다. 거꾸로 따라간 관계도 같은 연결을 씁니다.' if res['steps'] else '출발 클래스 안에서 답했습니다(따라간 관계 없음).'))
    if res['problems']:
        out.append(R.cards(f'질문 {res["no"]} — 기대 답에서 볼 곳', [{'title': x.split(': ', 1)[0], 'state': 'bad', 'icon': 'bad', 'text': x.split(': ', 1)[1]} for x in res['problems']], wide=True))
    rows = []
    for v in res['values']:
        rows += [[v['value'], '기대에만 있는 줄', ' | '.join(k), a, b] for k, (a, b) in v['only_expected'].items()]
        rows += [[v['value'], '결과에만 있는 줄', ' | '.join(k), a, b] for k, (a, b) in v['only_result'].items()]
    if rows:
        look = ' | '.join(f'{c}.{p}' for c, p in res['looks'])
        out.append(R.table(f'질문 {res["no"]} — 기대와 결과가 다른 줄', ['물을 값', '어느 쪽', look, '기대 줄 수', '결과 줄 수'], rows,
                           note='같은 줄이 여러 번 나오면 그 수까지 견줍니다.'))
    if res['verdict'] != '못 물음':
        look = [f'{c}.{p}' for c, p in res['looks']]
        out.append(R.folded(R.table(f'질문 {res["no"]} — 결과 줄 전부', ['물을 값', *look], [[v['value'], *row] for v in res['values'] for row in v['rows']])))
    return out


COMMANDS = {'sources': ('받은 원자료', sources), 'build': ('내 표대로 넣고 넣기 전 검증', build), 'ask': ('질문의 답을 기대 답과 견주기', ask)}
