

# ───────────── python run.py add — 나중에 받은 자료를 받은 표 끝에 붙이기 ─────────────
NEW_UNIT = 'new_unit'      # 나중에 받은 자료가 든 data/ 아래 폴더


def attach_rows():
    """data/new_unit/의 표마다 그 줄을 data/의 같은 이름 표 끝에 붙인다 → [(표 이름, 붙인 줄 번호들)].
    이미 붙어 있는 표는 그대로 둔다. 같은 이름 표가 없거나 머리 줄이 다르거나 일부만 붙어 있으면 아무것도 바꾸지 않고 멈춘다."""
    source = D.DATA / NEW_UNIT
    files = sorted(source.glob('*.csv'))
    if not files:
        raise D.Stop([D.Problem('붙일 표가 없어요', f'{D.rel(source)}에 나중에 받은 표(.csv)가 없어요.')])
    plan = []
    for path in files:
        target = D.DATA / path.name
        if not target.is_file():
            raise D.Stop([D.Problem('붙일 수 없어요', f'{D.rel(path)}와 같은 이름의 표가 data/에 없어요.')])
        mine = path.read_bytes().decode('utf-8-sig').splitlines()
        have = target.read_bytes().decode('utf-8-sig').splitlines()
        if not mine or not have or mine[0] != have[0]:
            raise D.Stop([D.Problem('붙일 수 없어요', f'{D.rel(path)}의 머리 줄이 {D.rel(target)}과 달라요 — 같은 칸이어야 붙일 수 있어요.')])
        rows = [x for x in mine[1:] if x.strip()]
        there = [x for x in rows if x in have[1:]]
        if there and len(there) != len(rows):
            raise D.Stop([D.Problem('붙일 수 없어요', f'{D.rel(path)}의 줄 가운데 일부만 {D.rel(target)}에 있어요 — 받은 ZIP을 새 폴더에 다시 풀어 시작합니다.')])
        plan.append((target, have, [] if there else rows))
    done = []
    for target, have, rows in plan:
        if rows:
            text = target.read_bytes().decode('utf-8-sig')
            target.write_bytes((text + ('' if text.endswith('\n') else '\n') + '\n'.join(rows) + '\n').encode('utf-8'))
        done.append((target.name, [len(have) + i for i in range(1, len(rows) + 1)]))
    return done


def add(_):
    done = attach_rows()
    added = sum(len(lines) for _, lines in done)
    if added:
        lead = block('lead', text='나중에 받은 줄을 받은 표 끝에 붙였어요 — ' + ' · '.join(f'{name} {len(lines)}줄' for name, lines in done if lines), tone='ok',
                     detail='스키마 표는 그대로예요. python run.py build로 다시 넣으면 붙인 줄도 내 스키마대로 인스턴스와 연결이 됩니다.')
    else:
        lead = block('lead', text='나중에 받은 줄은 이미 받은 표에 붙어 있어요 — 이번에 바뀐 것은 없어요', tone='info')
    tables = D.data_tables()
    blocks = [lead]
    for name, lines in done:
        t = tables[name]
        rows = [[n, *[row[h] for h in t.header]] for n, row in t.rows if n in set(lines)]
        if rows:
            blocks.append(block('table', title=f'{name} — 붙인 줄', header=['줄', *t.header], rows=rows))
    memo = D.DATA / NEW_UNIT / 'field_notes.md'
    if memo.is_file():
        blocks.append(block('text', text=f'함께 온 메모: {D.rel(memo)} — 편집기에서 엽니다.'))
    return '나중에 받은 자료 붙이기', blocks


COMMANDS['add'] = ('나중에 받은 자료 붙이기', add)
