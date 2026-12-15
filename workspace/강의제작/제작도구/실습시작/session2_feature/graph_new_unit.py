

# ───────────── python run.py add — 돌아가는 랩 DB에 나중에 받은 설비만 더하기 ─────────────
NEW_UNIT = DATA.parent / 'extra' / 'new_unit'      # 나중에 받은 설비 자료 — 랩 맨 위 extra/ 안. 받은 원자료(data/) 밖이라 load · draft가 읽는 원자료와 섞이지 않는다


def add(_):
    """extra/new_unit/의 표를 받은 표 뒤에 이어 같은 매핑 표로 엮고(파일은 바꾸지 않는다), 새로 생긴 노드 · 연결만 load와 같은 쿼리로 보낸다.
    이미 있는 노드는 MERGE가 찾아 이으므로 함께 쓰는 노드가 두 벌 생기지 않는다 — 레이블마다 개수 전후로 본다."""
    from app.utils.tables import read_table
    if not NEW_UNIT.is_dir():
        raise Stop([Problem('나중에 받은 설비 자료가 없어요', f'{rel(NEW_UNIT)}/ 폴더가 없어요. 받은 실습 폴더 맨 위 extra 폴더 안에 있던 것이라, '
                                                    '옮기거나 지웠으면 받은 ZIP에서 그 폴더째 같은 자리로 다시 꺼내 둔 뒤 실행합니다.')])
    extra = {p.name: read_table(p) for p in sorted(NEW_UNIT.glob('*.csv'))}
    if not extra:
        raise Stop([Problem('나중에 받은 표가 없어요', f'{rel(NEW_UNIT)}/에 표(.csv)가 없어요.')])
    try:
        bound = M.bind(current_schema(), data_tables())      # 엮기는 한 번 — 스키마를 두 번 읽으면 「[넣는 스키마]」 줄이 두 번 찍혔다
        base, both = M.build(bound), M.build(bound, extra)
    except Stop as stop:
        show.problems(stop.problems, '넣기 전 검증 — 넣지 않았어요')
        if getattr(stop, 'notes', None):
            show.problems(stop.notes, '걸린 까닭을 찾는 실마리')
        return 1
    have = ({(c, i) for c, items in base.instances.items() for i in items}, {(r, p) for r, pairs in base.links.items() for p in pairs})
    params = M.rows(bound, both, only=have)
    show.say(f'[{rel(NEW_UNIT)}의 줄을 받은 표 뒤에 이어 엮었을 때 새로 생긴 것]')
    show.say('  ' + ' · '.join(f'{name} {len(items)}개' for name, items in params.items()))
    url = G.endpoint()
    before = G.counts(url)
    show.say(f'\n[보낸 쿼리 — load와 같은 쿼리({rel(LOAD_FILE)})에 새로 생긴 줄만]')
    code = send_all(url, M.queries(bound), params)
    show.counts(before, G.counts(url))
    return code


COMMANDS['add'] = add
