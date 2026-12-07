

# ───────────── python run.py add — 돌아가는 랩 DB에 나중에 받은 설비만 더하기 ─────────────
NEW_UNIT = 'new_unit'      # 나중에 받은 자료가 든 data/ 아래 폴더


def add(_):
    """data/new_unit/의 표를 받은 표 뒤에 이어 받은 모델대로 엮고(파일은 바꾸지 않는다), 그 가운데 새로 생긴 인스턴스 · 연결만 add_unit.cypher에 넘긴다."""
    source = D.DATA / NEW_UNIT
    extra = {p.name: D.read_table(p) for p in sorted(source.glob('*.csv'))}
    if not extra:
        raise D.Stop([D.Problem('나중에 받은 표가 없어요', f'{D.rel(source)}에 표(.csv)가 없어요.')])
    schema, base = G.model()
    _, both = G.model(extra)
    have = ({(c, i) for c, items in base.instances.items() for i in items}, {(r, p) for r, pairs in base.links.items() for p in pairs})
    return send_file('add_unit.cypher', G.rows(schema, both, only=have), f'{D.rel(source)}의 줄을 받은 표 뒤에 이어 엮었을 때 새로 생긴 것만')


COMMANDS['add'] = add
