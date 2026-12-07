"""명령마다 결과 화면에 그릴 블록 — python run.py · db · constraints · load · clear · ask. 값은 모두 방금 실행한 결과다. 제공 코드 — 고치지 않는다."""
from app.utils import graphlab as G
from app.utils import results as R

TITLE = '그래프 구현과 검증'


def done(blocks, ok, **summary):
    return {'blocks': blocks, 'ok': ok, 'summary': summary}


def schema_figure(title, schema, counts, note=''):
    """스키마 한 장 — 클래스 상자(개수)와 관계 화살표(이름 · 개수). 마우스를 올리면 식별자 꼴과 속성의 자료형이 보인다."""
    nodes = []
    for cls, spec in schema['classes'].items():
        props = {'식별자(id)': schema['identity'].get(cls, '')}
        props |= {p: G.KIND.get(k, k) + ' · 필수' for p, k in spec.get('required', {}).items() if p != 'id'}
        props |= {p: G.KIND.get(k, k) for p, k in spec.get('optional', {}).items()}
        nodes.append(R.node(cls, cls, badge=f'{counts.get(cls, 0)}개', props=props))
    links = [R.edge(r['from'], r['to'], f'{name} {counts.get(name, 0)}개') for name, r in schema['relations'].items()]
    return R.graph(title, nodes, links, note=note)


# ───────────── python run.py ─────────────
def model_view(_):
    schema, graph = G.model()
    counts = G.model_counts(schema, graph)
    tables = G.data_tables()
    blocks = [R.verdict('info', f'받은 모델 — 클래스 {len(schema["classes"])}개 · 관계 {len(schema["relations"])}개 · 노드 {len(graph["nodes"])}개 · 관계 {len(graph["rels"])}개',
                        'data/model/schema.json은 스키마(클래스 · 속성 · 관계), graph.json은 그 스키마대로 원자료를 옮긴 인스턴스 데이터입니다. 이 모델을 랩 DB에 넣고 쿼리로 묻습니다.'),
              schema_figure('받은 모델의 스키마', schema, counts, note='상자는 클래스(랩 DB에서는 노드의 레이블), 화살표는 관계 이름과 방향입니다.'),
              R.cards('클래스마다 식별자와 속성', [{'title': cls, 'kind': cls, 'badge': f'{counts.get(cls, 0)}개',
                                              'lines': [('식별자(id)', schema['identity'].get(cls, ''), '글')] +
                                                       [(p, G.KIND.get(k, k) + (' · 필수' if p in spec.get('required', {}) else ''), '글')
                                                        for p, k in {**spec.get('required', {}), **spec.get('optional', {})}.items() if p != 'id']}
                                             for cls, spec in schema['classes'].items()]),
              R.folded(R.counts('원자료 표마다 줄 수', [(name, len(lines)) for name, (_, lines) in tables.items()]))]
    return done(blocks, True, classes=len(schema['classes']), relations=len(schema['relations']), counts=counts)


# ───────────── python run.py db ─────────────
def prepare(_):
    try:
        state = G.local_db.prepare()
    except (OSError, RuntimeError, KeyError, ValueError) as e:      # Docker가 꺼졌거나 랩 DB가 제때 뜨지 않음 — 제공 코드의 줄이 아니라 할 일을 말한다
        raise R.Stop(str(e))
    schema, graph = G.model()
    want = G.model_counts(schema, graph)
    have, extra_labels, extra_types = G.db_counts(schema)
    nodes, rels = G.db_total()
    blocks = [R.verdict('ok', f'랩 DB를 준비했습니다 — 지금 노드 {nodes}개 · 관계 {rels}개가 들어 있습니다',
                        '이 폴더에서만 쓰는 그래프 DB입니다. 아래에서 받은 모델의 개수와 랩 DB의 개수를 짝지어 봅니다.'),
              R.link('Neo4j Browser 열기', state['browser'], note='이 랩 DB를 Neo4j Browser로 엽니다. 연결 창이 뜨면 Database user는 neo4j, Password는 비워 두고 Connect를 누릅니다.'),
              R.bars('받은 모델 ↔ 랩 DB 개수', ('받은 모델', '랩 DB'), [(name, want[name], have.get(name, 0)) for name in want],
                     note='위는 클래스(노드의 레이블)마다, 아래는 관계마다의 개수입니다.')]
    if extra_labels or extra_types:
        blocks.append(R.cards('랩 DB에만 있는 레이블 · 관계', [{'title': k, 'state': 'warn', 'icon': 'warn', 'badge': f'{v}개'} for k, v in {**extra_labels, **extra_types}.items()],
                              note='받은 모델의 schema.json에 없는 이름입니다.'))
    return done(blocks, True, nodes=nodes, rels=rels, browser=state['browser'], counts=have)


# ───────────── python run.py constraints ─────────────
def constraints(_):
    out = G.constraints()
    cover, schema = out['cover'], out['schema']
    missing = [cls for cls, c in cover.items() if not c['unique_id']]
    head = (R.verdict('ok', f'클래스 {len(cover)}개 모두 식별자(id)에 유일 제약이 걸려 있습니다', '같은 식별자의 노드를 하나 더 만들려 하면 이제 랩 DB가 막습니다.') if not missing else
            R.verdict('warn', f'식별자(id)에 유일 제약이 없는 클래스가 {len(missing)}개입니다 — ' + ' · '.join(missing),
                      '그 클래스는 같은 식별자의 노드가 둘 생겨도 랩 DB가 막지 않습니다.'))
    items = []
    for cls, c in cover.items():
        lines = [('식별자 꼴', schema['identity'].get(cls, ''), '글'), ('식별자(id)에 건 유일 제약', ' · '.join(c['unique_id']) or '없음', '글')]
        if c['other']:
            lines.append(('다른 제약', ' · '.join(c['other']), '글'))
        items.append({'title': cls, 'kind': cls, 'state': 'ok' if c['unique_id'] else 'warn', 'icon': 'lock' if c['unique_id'] else 'open', 'lines': lines})
    blocks = [head, R.cards('클래스마다 유일 제약', items)]
    if out['stray']:
        blocks.append(R.cards('스키마의 클래스가 아닌 곳에 걸린 제약', [{'title': x, 'state': 'warn', 'icon': 'warn'} for x in out['stray']]))
    blocks.append(R.folded(R.table('실행한 제약 쿼리', ['줄', '쿼리 첫 줄', '새로 걸린 제약'], [[f'constraints.cypher:{n}', s, k] for n, s, k in out['done']],
                                   note='0은 같은 제약이 이미 걸려 있어 그대로 둔 것입니다.')))
    return done(blocks, not missing, missing=missing, cover={k: v['unique_id'] for k, v in cover.items()}, stray=out['stray'])


# ───────────── python run.py load ─────────────
STORED_NOTE = ('스키마에 적힌 자료형과, 랩 DB에 실제로 들어간 값의 종류(Neo4j의 valueType())를 짝지어 봅니다. '
               '모델 파일(JSON)에는 날짜라는 종류가 없어 날짜를 2019-04-22 같은 글자로 담아 둡니다. 「값이 든 노드」는 랩 DB에서 그 속성에 값이 있는 노드 수와 모델에서의 수입니다.')


def load(_):
    out = G.load()
    schema, graph = out['schema'], out['graph']
    differ = [(n, a, b) for n, a, b in out['counts'] if a != b]
    turned = [e for e in out['ends'] if not e['ok']]
    kinds = [s for s in out['stored'] if not s['kind_ok']]
    holes = [s for s in out['stored'] if s['kind_ok'] and not s['count_ok']]
    extra = {**out['extra_labels'], **out['extra_types']}
    grew = (out['after'][0] - out['before'][0], out['after'][1] - out['before'][1])
    problems = len(differ) + len(turned) + len(kinds) + len(holes) + len(extra)
    said = f'이번 실행으로 늘어난 것: 노드 {grew[0]}개 · 관계 {grew[1]}개(실행 전 노드 {out["before"][0]} · 관계 {out["before"][1]} → 뒤 노드 {out["after"][0]} · 관계 {out["after"][1]}).'
    head = (R.verdict('ok', f'받은 모델이 랩 DB에 다 들어갔습니다 — 노드 {out["after"][0]}개 · 관계 {out["after"][1]}개',
                      '개수 · 관계의 방향 · 자료형을 받은 모델과 짝지어 봤습니다. ' + said) if not problems else
            R.verdict('bad', f'받은 모델과 다르게 들어간 곳이 {problems}곳입니다', '아래 카드의 짝을 읽고 load.cypher의 그 쿼리를 봅니다. ' + said))
    blocks = [head, R.bars('① 개수 — 받은 모델 ↔ 랩 DB', ('받은 모델', '랩 DB'), out['counts'], note='위는 클래스(노드의 레이블)마다, 아래는 관계마다입니다.')]
    if extra:
        blocks.append(R.cards('랩 DB에만 있는 레이블 · 관계', [{'title': k, 'state': 'bad', 'icon': 'bad', 'badge': f'{v}개'} for k, v in extra.items()],
                              note='받은 모델의 schema.json에 없는 이름으로 들어간 노드 · 관계입니다. 이름은 schema.json에 적힌 그대로 씁니다.'))
    blocks.append(R.cards('② 관계마다 시작 → 종료 레이블', [{'title': e['type'], 'badge': f'{e["count"]}개', 'state': 'ok' if e['ok'] else 'bad', 'icon': 'ok' if e['ok'] else 'bad',
                                                       'lines': [('랩 DB', f'{e["from"]} → {e["to"]}', '글'), ('schema.json', e['want'], '글')]} for e in out['ends']]
                          or [{'title': '랩 DB에 관계가 하나도 없습니다', 'state': 'bad', 'icon': 'bad'}], wide=True,
                          note='관계마다 랩 DB에서 화살표가 어느 레이블에서 어느 레이블로 그어졌는지와, schema.json에 적힌 방향입니다.'))
    rows = [[s['class'], s['prop'], s['schema'], s['db'], f'{s["db_n"]} / {s["model_n"]}', '같음' if s['kind_ok'] and s['count_ok'] else '다름'] for s in out['stored']]
    if kinds or holes:
        blocks.append(R.cards('③ 자료형 · 값이 다른 속성', [{'title': f'{s["class"]}.{s["prop"]}', 'state': 'bad', 'icon': 'bad',
                                                      'lines': [('스키마', s['schema'], '글'), ('랩 DB에 든 값', s['db'], '글'), ('값이 든 노드(랩 DB / 모델)', f'{s["db_n"]} / {s["model_n"]}', '글')]}
                                                     for s in kinds + holes], wide=True, note=STORED_NOTE))
    same_kinds = f'③ 속성 {len(rows)}개 — ' + (f'다른 것 {len(kinds) + len(holes)}개' if kinds or holes else '모두 스키마의 자료형대로 들어갔습니다')
    blocks.append(R.folded(R.table(same_kinds, ['클래스', '속성', '스키마', '랩 DB에 든 값', '값이 든 노드(랩 DB / 모델)', '짝'], rows,
                                   note=STORED_NOTE if not (kinds or holes) else '')))
    if out['unknown_props']:
        blocks.append(R.folded(R.table('스키마에 없는 속성(참고)', ['클래스', '속성', '노드 수'], [list(x) for x in out['unknown_props']])))
    more = G.surplus(out['counts'], out['extra_labels'], out['extra_types'], out['ends'])
    if more:
        blocks.append(R.cards('받은 모델보다 더 들어간 것은 다시 넣어도 랩 DB에 남습니다', [{'title': ' · '.join(more), 'state': 'warn', 'icon': 'warn', 'lines': [
            ('고치기', '더 들어간 까닭을 load.cypher에서 이 이름을 넣는 쿼리에서 찾아 고칩니다', '글'),
            ('비우기', 'python run.py clear — 이 폴더의 랩 DB에서 노드와 관계를 모두 지웁니다(유일 제약은 남습니다)', '글'),
            ('다시 넣기', 'python run.py load — 고친 쿼리로 다시 넣습니다', '글')]}], wide=True))
    blocks.append(R.folded(R.table('실행한 넣는 쿼리', ['줄', '쿼리 첫 줄', '넘긴 줄', '바뀐 것'], [[f'load.cypher:{n}', s, p, c] for n, s, p, c in out['done']],
                                   note='넣는 쿼리는 모두 한 번에(한 트랜잭션으로) 실행합니다. 하나라도 멈추면 아무것도 바뀌지 않습니다.')))
    return done(blocks, not problems, counts={n: [a, b] for n, a, b in out['counts']}, grew=list(grew), turned=[[e['type'], e['from'], e['to'], e['count']] for e in turned],
                kinds=[[s['class'], s['prop'], s['schema'], s['db']] for s in kinds], holes=[[s['class'], s['prop'], s['db_n'], s['model_n']] for s in holes],
                extra=extra, after=list(out['after']), surplus=more)


# ───────────── python run.py clear ─────────────
def clear(_):
    out = G.clear()
    want = G.model_counts(out['schema'], out['graph'])
    have, _, _ = G.db_counts(out['schema'])
    empty = tuple(out['after']) == (0, 0)
    blocks = [R.verdict('ok', f'랩 DB를 비웠습니다 — 노드 {out["before"][0]}개 · 관계 {out["before"][1]}개를 지웠습니다',
                        f'유일 제약 {out["constraints"]}개는 그대로 남았습니다. python run.py load로 다시 넣습니다.') if empty else
              R.verdict('bad', f'랩 DB가 비지 않았습니다 — 노드 {out["after"][0]}개 · 관계 {out["after"][1]}개가 남았습니다', '지운 뒤 다시 세어 본 개수입니다.'),
              R.bars('받은 모델 ↔ 랩 DB 개수', ('받은 모델', '랩 DB'), [(name, want[name], have.get(name, 0)) for name in want],
                     note='위는 클래스(노드의 레이블)마다, 아래는 관계마다의 개수입니다.')]
    return done(blocks, empty, removed=list(out['before']), after=list(out['after']), constraints=out['constraints'])


# ───────────── python run.py ask [번호] ─────────────
ZERO_HINT = '0줄이면 쿼리의 화살표 방향과 레이블 · 관계 이름을 data/model/schema.json과 견줘 봅니다.'


def ask(args):
    schema, results, pending = G.ask(args.get('number'))
    tally = {w: sum(r['verdict'] == w for r in results) for w in ('같음', '다름', '못 물음')}
    answered = tally['같음'] == len(results)
    checks = [x for r in results for x in r['problems']]      # 기대 답 표에서 볼 곳(꼴 · 근거) — 답 견줌과 다른 일이라 판정 머리와 따로 알린다
    same = f'질문 {results[0]["no"]}의 답이 기대 답과 같습니다' if len(results) == 1 else f'질문 {len(results)}개 모두 기대 답과 같습니다'
    blocks = [R.verdict('ok', same, '물을 값마다 쿼리 결과 줄과 기대 답 줄을 줄 수까지 견줬습니다.') if answered else
              R.verdict('bad', ' · '.join(f'{w} {n}' for w, n in tally.items() if n), '같음이 아닌 질문의 카드를 봅니다. 기대가 틀렸는지 쿼리가 틀렸는지는 원자료 줄로 정합니다.')]
    if checks:
        blocks.append(R.verdict('warn', f'기대 답 표에서 볼 곳이 {len(checks)}곳입니다',
                                '답을 견준 결과와는 따로 봅니다. 「기대 답에서 볼 곳」 카드의 파일:줄을 열어 고칩니다 — 근거로 원자료 줄을 찾지 못한 기대 답은 원자료에서 왔는지 아직 확인되지 않은 것입니다.'))
    if pending:      # 걸림이 아니라 알림 — 쿼리를 더하면 그때 견준다
        said = f'questions.cypher에 아직 쿼리가 없는 질문 {" · ".join(map(str, pending["numbers"]))}의 기대 답 {pending["rows"]}줄 — 쿼리를 더하면 견줍니다'
        blocks.append(R.cards('', [{'title': said, 'state': 'warn', 'icon': 'warn'}]))
    ok = answered and not checks
    for res in results:
        blocks += question_blocks(schema, res)
    summary = {str(r['no']): {'verdict': r['verdict'], 'reason': r.get('reason', ''), 'problems': r['problems'], 'columns': r['columns'],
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
        lines.append(('돌려준 열', ' | '.join(res['columns']) or '없음', '글'))
        lines += [(f'물을 값 {v["value"]}', f'기대 {v["expected"]}줄 · 결과 {v["got"]}줄 — ' + ('같음' if not (v['only_expected'] or v['only_result']) else '다름'), '글') for v in res['values']]
    out = [R.cards(f'질문 {res["no"]} — {res["verdict"]}', [{'title': f'questions.cypher:{res["line"]}', 'badge': res['verdict'], 'state': state, 'icon': state, 'lines': lines}], wide=True)]
    zero = [v['value'] for v in res['values'] if v['got'] == 0 and v['expected']]
    wrong = G.unknown_names(schema, res['labels'], res['links'])
    if zero or wrong:
        used = list(dict.fromkeys(t for t, *_ in res['links'] if t in schema['relations']))
        tips = [(f'물을 값 {", ".join(zero)}', '쿼리 결과가 0줄입니다', '글')] if zero else []
        tips += [('이름', x, '글') for x in wrong]
        tips += [(f'schema.json의 {t}', f'{schema["relations"][t]["from"]} → {schema["relations"][t]["to"]}', '글') for t in used]
        if zero and res['typed']:
            tips += [(f'조건의 {cls}.{p}', f'스키마 {kind} · 랩 DB에 든 값 {db}', '글') for cls, p, kind, db in res['typed']]
            tips.append(('물을 값($값)', '글자로 넘어옵니다 — 날짜 · 수 속성과 견주는 조건이면 두 쪽이 같은 종류로 견줘지는지 봅니다', '글'))
        out.append(R.cards(f'질문 {res["no"]} — 쿼리와 schema.json 견주기', [{'title': ZERO_HINT if zero else '쿼리의 이름을 schema.json과 견줘 봅니다', 'state': 'warn', 'icon': 'warn', 'lines': tips}], wide=True))
    figure = pattern_figure(res)
    if figure:
        out.append(figure)
    if res['problems']:
        out.append(R.cards(f'질문 {res["no"]} — 기대 답에서 볼 곳', [{'title': x.split(': ', 1)[0], 'state': 'bad', 'icon': 'bad', 'text': x.split(': ', 1)[1]} for x in res['problems']], wide=True))
    rows = []
    for v in res['values']:
        rows += [[v['value'], '기대에만 있는 줄', ' | '.join(k), a, b] for k, (a, b) in v['only_expected'].items()]
        rows += [[v['value'], '결과에만 있는 줄', ' | '.join(k), a, b] for k, (a, b) in v['only_result'].items()]
    if rows:
        out.append(R.table(f'질문 {res["no"]} — 기대와 결과가 다른 줄', ['물을 값', '어느 쪽', '값', '기대 줄 수', '결과 줄 수'], rows, note='같은 줄이 여러 번 나오면 그 수까지 견줍니다.'))
    if res['verdict'] != '못 물음':
        width = max([len(res['columns'])] + [len(row) for v in res['values'] for row in v['rows']])
        heads = res['columns'] + [''] * (width - len(res['columns']))
        out.append(R.folded(R.table(f'질문 {res["no"]} — 결과 줄 전부', ['물을 값', *heads], [[v['value'], *row] for v in res['values'] for row in v['rows']])))
    return out


def pattern_figure(res):
    """쿼리의 패턴에 적힌 레이블과 관계를 쿼리에 적힌 화살표 방향 그대로 그린다(값은 그리지 않는다)."""
    if not res['links']:
        return None
    nodes, edges = {}, []
    for t, a, b, way in res['links']:
        left, right = a or '(레이블 없음)', b or '(레이블 없음) '
        nodes.setdefault(left, R.node(left, left))
        nodes.setdefault(right, R.node(right, right.strip()))
        if way == '←':
            edges.append(R.edge(right, left, t))
        else:
            edges.append(R.edge(left, right, t + (' (방향 없음)' if way == '-' else '')))
    return R.graph(f'질문 {res["no"]}의 쿼리에 적힌 패턴', list(nodes.values()), edges, note='쿼리에 적힌 레이블과 관계를 쿼리의 화살표 방향 그대로 그렸습니다.')


COMMANDS = {'model': ('받은 모델', model_view), 'db': ('랩 DB 준비', prepare), 'constraints': ('유일 제약 걸기', constraints),
            'load': ('모델 넣기', load), 'clear': ('랩 DB 비우기', clear), 'ask': ('질문의 답을 기대 답과 견주기', ask)}
