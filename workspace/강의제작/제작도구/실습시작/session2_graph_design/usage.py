

# ───────────── python run.py usage — 부품 활용표(실전반 응용) ─────────────
USAGE_COLUMNS = ['품번', '품명', '설비코드', '구성요소']      # output/part_usage.csv의 열 — 구매팀이 받아 보는 꼴


def usage(_):
    """app/features/part_usage.cypher의 쿼리 하나를 돌려 output/part_usage.csv에 쓰고, 줄마다 원자료와 기대 답에 대어 본다."""
    import csv
    import io
    path = G.FEATURES / 'part_usage.cypher'
    parts = G.statements(path)
    if not parts:
        raise R.Blank(f'{R.rel(path)}에 부품 활용표를 돌려줄 쿼리를 적은 뒤 다시 실행합니다.')
    if len(parts) > 1:
        raise R.Stop(f'{R.rel(path)}:{parts[1][0]}: 이 파일에는 쿼리 하나만 둡니다.')
    line, query = parts[0]
    if G.WRITES.search(G.bare(query)):
        raise R.Stop(f'{R.rel(path)}:{line}: 묻는 쿼리에는 그래프를 바꾸는 절(CREATE · MERGE · SET · DELETE …)을 쓰지 않습니다.')
    if G.PARAM.findall(G.bare(query)):
        raise R.Stop(f'{R.rel(path)}:{line}: 부품 활용표는 모든 부품을 한 번에 돌려주므로 매개변수($…)를 받지 않습니다.')
    got, error = G.send([(query, {})])
    if error:
        raise R.Stop(f'{R.rel(path)}:{line}: 이 쿼리에서 DB가 멈췄습니다 — {error.get("message", "")}')
    columns = got[0]['columns']
    if len(columns) != len(USAGE_COLUMNS):
        raise R.Stop(f'{R.rel(path)}:{line}: 쿼리는 열 {len(USAGE_COLUMNS)}개({" · ".join(USAGE_COLUMNS)} 차례)를 돌려줍니다 — 지금 돌려주는 열: {" · ".join(columns) or "없음"}.')
    table = [tuple(G.shown(v) for v in row) for row in G.rows(got[0])]
    G.OUTPUT.mkdir(exist_ok=True)
    buf = io.StringIO(newline='')
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(USAGE_COLUMNS)
    writer.writerows(table)
    (G.OUTPUT / 'part_usage.csv').write_text(buf.getvalue(), encoding='utf-8-sig', newline='')
    tables = G.data_tables()
    every = [{G.norm(c) for c in row.values()} for _, lines in tables.values() for _, row in lines]
    # 품번과 품명은 서로 다른 칸의 값이다 — 품명 자리에 품번을 두면 「한 줄에 함께 있다」가 저절로 맞으므로 그런 줄도 볼 곳으로 센다
    # (구성 요소와 부품은 이름이 같을 수 있어 — 흡입 스트레이너 — 그 둘은 견주지 않는다)
    alone = [row for row in table if G.norm(row[0]) == G.norm(row[1])
             or not any({G.norm(row[2]), G.norm(row[3]), G.norm(row[0])} <= cells for cells in every)
             or not any({G.norm(row[0]), G.norm(row[1])} <= cells for cells in every)]
    twice = [k for k, n in G.count(table).items() if n > 1]
    # 기대 답 표에서 물을 값이 부품 활용표의 품명과 같은 질문 — 그 품명의 (설비, 구성요소) 줄이 기대 답과 같아야 한다
    expected = G.expected_rows()
    names = {G.norm(row[1]) for row in table}
    checked, mismatch = [], []
    for value in dict.fromkeys(e['value'] for e in expected if G.norm(e['value']) in names):
        want = G.count([e['answer'] for e in expected if e['value'] == value])
        have = G.count([row[2:] for row in table if G.norm(row[1]) == G.norm(value)])
        checked.append(value)
        if want != have:
            mismatch.append((value, sum(want.values()), sum(have.values())))
    per_part = {}
    for row in table:
        per_part.setdefault((row[0], row[1]), set()).add(row[2])
    ok = bool(table) and not alone and not twice and not mismatch and bool(checked)      # 품명으로 물은 기대 답(질문 3)과 한 번은 견줘야 맞다고 한다
    head = (R.verdict('ok', f'부품 활용표를 썼습니다 — 부품 {len(per_part)}개 · {len(table)}줄', 'output/part_usage.csv에 품번 · 품명 · 설비코드 · 구성요소 차례로 썼습니다. 줄마다 원자료 한 줄에 함께 있는 값인지 대어 봤습니다.') if ok else
            R.verdict('bad', '부품 활용표에서 볼 곳이 있습니다', 'output/part_usage.csv는 썼습니다. 아래 카드의 줄을 원자료와 견줘 쿼리를 고칩니다.'))
    blocks = [head, R.bars('부품마다 쓰는 설비 수 · 줄 수', ('쓰는 설비', '줄'), [(f'{k[0]} {k[1]}', len(v), sum(1 for r in table if (r[0], r[1]) == k)) for k, v in sorted(per_part.items())],
                           note='한 부품을 여러 설비의 여러 구성 요소가 함께 쓰면 줄이 그만큼 늘어납니다.')]
    if not table:
        blocks.append(R.cards('부품 활용표가 비었습니다', [{'title': '쿼리 결과가 0줄입니다', 'state': 'bad', 'icon': 'bad', 'text': '화살표 방향과 레이블 · 관계 이름을 data/model/schema.json과 견줘 봅니다.'}]))
    if alone:
        blocks.append(R.cards('원자료 한 줄에 함께 있지 않은 줄', [{'title': ' · '.join(r), 'state': 'bad', 'icon': 'bad'} for r in alone[:12]], wide=True,
                              note='품번과 품명이 서로 다른 값이고, 설비코드 · 구성요소 · 품번이 원자료의 한 줄에 함께 있고, 품번 · 품명이 원자료의 한 줄에 함께 있어야 맞는 줄입니다.'))
    if twice:
        blocks.append(R.cards('두 번 이상 나온 줄', [{'title': ' · '.join(k), 'state': 'bad', 'icon': 'bad'} for k in twice[:12]], wide=True))
    blocks.append(R.cards('기대 답과 견준 부품', [{'title': v, 'state': 'bad' if any(m[0] == v for m in mismatch) else 'ok', 'icon': 'bad' if any(m[0] == v for m in mismatch) else 'ok',
                                               'lines': [(f'기대 답 · 부품 활용표', next((f'{a}줄 · {b}줄' for m0, a, b in mismatch if m0 == v), '같음'), '글')]} for v in checked]
                          or [{'title': '기대 답 표의 물을 값 가운데 이 표의 품명과 같은 것이 없습니다', 'state': 'bad', 'icon': 'bad', 'text': '품명 열에 품명이 들어갔는지, 기대 답 표에 품명으로 묻는 질문의 줄이 있는지 봅니다.'}], wide=True,
                          note='기대 답 표에서 물을 값이 부품 활용표의 품명과 같은 줄을 찾아, 그 품명의 설비코드 · 구성요소 줄이 같은지 봅니다.'))
    blocks.append(R.folded(R.table('부품 활용표 전부', USAGE_COLUMNS, [list(r) for r in table])))
    return done(blocks, ok, rows=len(table), parts=len(per_part), alone=[list(r) for r in alone], twice=[list(k) for k in twice],
                checked=checked, mismatch=[list(m) for m in mismatch])


COMMANDS['usage'] = ('부품 활용표', usage)
