

# ───────────── python run.py add — 나중에 받은 자료를 받은 표 끝에 붙이기 ─────────────
NEW_UNIT = 'new_unit'      # 나중에 받은 자료가 든 data/ 아래 폴더


def lines_of(path):
    try:
        return path.read_bytes().decode('utf-8-sig').splitlines()
    except UnicodeDecodeError:
        raise R.Stop(f'{R.rel(path)}: UTF-8로 저장되지 않았습니다 — 받은 파일은 고치지 않고 그대로 둡니다.')


def attach_rows(data):
    """data/new_unit/의 표마다 그 줄을 data/의 같은 이름 표 끝에 붙인다. 이미 붙어 있는 표는 그대로 둔다.
    → [(표 이름, [(줄 번호, 줄 글)])] — 이번에 붙인 줄(줄 번호는 붙인 뒤 그 표에서의 번호).
    같은 이름 표가 없거나, 열 이름이 다르거나, 일부만 붙어 있으면 아무것도 바꾸지 않고 파일:줄로 멈춘다."""
    source = data / NEW_UNIT
    files = sorted(source.glob('*.csv'))
    if not files:
        raise R.Stop(f'{R.rel(source)}에 나중에 받은 표(.csv)가 없습니다 — 받은 폴더를 지우거나 옮기지 않습니다.')
    plan = []
    for path in files:
        target = data / path.name
        if not target.is_file():
            raise R.Stop(f'{R.rel(path)}: 같은 이름의 표가 data/에 없습니다 — 나중에 받은 줄은 받은 표와 같은 이름의 표 끝에 붙습니다.')
        mine, have = lines_of(path), lines_of(target)
        if not mine or not have or mine[0] != have[0]:
            raise R.Stop(f'{R.rel(path)}:1: 열 이름이 {R.rel(target)}:1과 다릅니다 — 받은 표와 같은 칸이어야 붙일 수 있습니다.')
        rows = [x for x in mine[1:] if x.strip()]
        there = [x for x in rows if x in have[1:]]
        if there and len(there) != len(rows):
            missing = next(x for x in rows if x not in have[1:])
            raise R.Stop(f'{R.rel(path)}:{mine.index(missing) + 1}: 이 줄은 {R.rel(target)}에 없는데 같은 파일의 다른 줄 {len(there)}개는 이미 붙어 있습니다 — '
                         '받은 ZIP을 새 폴더에 다시 풀어 시작합니다.')
        plan.append((target, have, [] if there else rows))
    attached = []
    for target, have, rows in plan:
        if rows:
            text = target.read_bytes().decode('utf-8-sig')
            target.write_bytes((text + ('' if text.endswith('\n') else '\n') + '\n'.join(rows) + '\n').encode('utf-8'))
        attached.append((target.name, [(len(have) + i, x) for i, x in enumerate(rows, 1)]))
    return attached


def add(_):
    """나중에 받은 자료(data/new_unit/)의 줄을 받은 표 끝에 붙이고, 붙인 줄을 표마다 보인다. 내 표는 바꾸지 않는다 — 넣기는 python run.py build가 한다.
    줄을 붙이면 build의 넓히기 전 → 뒤 기억(output/history.json)을 지운다 — 다음 build가 앞서 넓힌 것을 이번 일처럼 다시 보이지 않게."""
    attached = attach_rows(D.DATA)
    memo = D.DATA / NEW_UNIT / 'field_notes.md'
    added = sum(len(rows) for _, rows in attached)
    tables = D.data_tables()
    if added:
        HISTORY.unlink(missing_ok=True)
        head = R.verdict('ok', '나중에 받은 줄을 받은 표 끝에 붙였습니다 — ' + ' · '.join(f'{name} {len(rows)}줄' for name, rows in attached if rows),
                         '내 표는 그대로입니다. python run.py build로 다시 넣으면, 붙인 줄도 내 표대로 인스턴스와 연결이 됩니다.')
    else:
        head = R.verdict('info', '나중에 받은 줄은 이미 받은 표에 붙어 있습니다 — 이번 실행으로 바뀐 것은 없습니다',
                         '같은 줄을 두 번 붙이지 않습니다. 붙인 줄은 아래 표마다의 줄 수에 들어 있습니다.')
    blocks = [head, R.cards('받은 표마다 줄 수', [{'title': name, 'badge': f'{len(tables[name][1])}줄',
                                                'lines': [('이번에 붙인 줄', ' · '.join(str(n) for n, _ in rows) or '없음', '글')]} for name, rows in attached],
                            note=f'함께 온 메모는 {R.rel(memo)}에 있습니다.' if memo.is_file() else '')]
    for name, rows in attached:
        if not rows:
            continue
        head_cols, lines = tables[name]
        picked = {n for n, _ in rows}
        blocks.append(R.table(f'{name} — 붙인 줄', ['줄', *head_cols], [[n, *[row[c] for c in head_cols]] for n, row in lines if n in picked],
                              note='「줄」은 편집기에 보이는 줄 번호입니다(맨 첫 줄이 열 이름).'))
    return done(blocks, True, attached={name: [n for n, _ in rows] for name, rows in attached}, tables={name: len(lines) for name, (_, lines) in tables.items()})


COMMANDS['add'] = ('나중에 받은 자료 붙이기', add)
