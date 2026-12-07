"""명령마다 결과 화면에 그릴 것 — python run.py · build · ask. 값은 모두 방금 실행한 결과다. 미리 만들어 둔 코드 — 고치지 않는다."""
import json
import re

from app.utils import design as D

TITLE = '설계 실습 결과'
LAST = D.OUTPUT / 'last_build.json'      # 직전에 넣은 스키마(넓히기 전 → 뒤를 보이려고)


def block(kind, **values):
    return dict(kind=kind, **values)


def stopped(lead, stop, extra=()):
    return [block('lead', text=lead, tone='stop'), block('problems', items=stop.problems), *extra]


# ───────────── python run.py — 받은 원자료 보기 ─────────────
def look(_):
    try:
        tables = D.data_tables()
    except D.Stop as stop:
        return '받은 원자료', stopped('원자료 표를 읽지 못했어요', stop)
    total = sum(len(t.rows) for t in tables.values())
    blocks = [block('lead', text=f'받은 원자료 표 {len(tables)}개 · 모두 {total}줄', tone='info')]
    for name, t in tables.items():
        blocks.append(block('table', title=f'{name} — {len(t.rows)}줄', header=t.header,
                            rows=[[row[h] for h in t.header] for _, row in t.rows[:3]],
                            note=f'앞의 {min(3, len(t.rows))}줄만 보입니다. 표 전체는 편집기에서 {D.rel(t.path)}을 엽니다.'))
    others = [p for p in sorted(D.DATA.iterdir()) if p.is_file() and p.suffix != '.csv']
    if others:
        blocks.append(block('text', text='표 말고 함께 온 파일: ' + ', '.join(D.rel(p) for p in others) + ' — 편집기에서 엽니다.'))
    return '받은 원자료', blocks


# ───────────── python run.py build — 내 스키마대로 넣기 ─────────────
def load():
    """(Schema, Graph) — 못 읽거나 못 넣으면 Stop. 스키마를 읽은 뒤 멈추면 Stop.schema에 그 스키마를 단다(그림을 함께 보이려고)."""
    tables = D.data_tables()
    schema = D.read_schema(tables)
    try:
        return schema, D.build(schema)
    except D.Stop as stop:
        stop.schema = schema
        raise


def build(_):
    try:
        schema, graph = load()
    except D.Stop as stop:
        schema = getattr(stop, 'schema', None)
        notes = D.READ_NOTES + list(getattr(stop, 'notes', None) or [])
        extra = [block('notes', title='알아 둘 것', items=notes)] if notes else []
        extra += [block('schema', schema=schema, graph=None, title='지금 표에 적힌 스키마')] if schema else []
        return '스키마대로 넣기', stopped(f'넣지 못했어요 — 아래를 고친 뒤 python run.py build로 다시 넣습니다(하나라도 걸리면 아무것도 넣지 않습니다)', stop, extra)
    count = sum(len(v) for v in graph.instances.values())
    links = sum(len(v) for v in graph.links.values())
    blocks = [block('lead', text=f'넣었어요 — 인스턴스 {count}개 · 연결 {links}개', tone='ok')]
    blocks += [block('notes', title='알아 둘 것', items=list(D.READ_NOTES))] if D.READ_NOTES else []
    blocks += [block('schema', schema=schema, graph=graph, title='원자료 몇 줄이 인스턴스 · 연결 몇 개가 됐나', notes=[p.text for p in graph.notes])]
    blocks += changes(schema, graph)
    blocks.append(block('examples', title='원자료 한 줄 → 인스턴스 하나', items=examples(schema, graph)))
    remember(schema, graph)
    return '스키마대로 넣기', blocks


def examples(schema, graph):
    out = []
    for c in schema.classes:
        inst = next(iter(graph.instances[c.name].values()), None)
        if inst is None:
            continue
        line = inst.lines[0]
        row = next(r for n, r in c.table.rows if n == line)
        out.append(dict(source=f'{c.table.name} {line}줄', raw=[(h, row[h]) for h in c.table.header],
                        cls=c.name, id=inst.id, props=[(p.name, D.show(inst.props.get(p.name))) for p in c.props]))
    return out


def remember(schema, graph):
    D.OUTPUT.mkdir(exist_ok=True)
    LAST.write_text(json.dumps({c.name: {'props': [p.name for p in c.props], 'ids': list(graph.instances[c.name])} for c in schema.classes},
                               ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def changes(schema, graph):
    """직전에 넣은 스키마와 견줘, 있던 클래스에 새로 생긴 속성과 사라진 속성을 보인다(이론의 「있던 인스턴스에 값을 채운다」)."""
    if not LAST.is_file():
        return []
    try:
        before = json.loads(LAST.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return []
    rows = []
    for c in schema.classes:
        old = before.get(c.name)
        if old is None:
            continue
        kept = [i for i in graph.instances[c.name].values() if i.id in set(old['ids'])]
        for p in c.props:
            if p.name not in old['props']:
                filled = [i for i in kept if i.props.get(p.name) is not None]
                sample = (filled or kept or [None])[0]
                rows.append([f'{c.name}.{p.name} 새로 생김', f'있던 인스턴스 {len(kept)}개 가운데 {len(filled)}개에 값이 들어갔어요',
                             f'`{sample.id}`: 없음 → {D.show(sample.props.get(p.name))}' if sample else '—'])
        rows += [[f'{c.name}.{name} 없어짐', '이번 표에는 이 속성이 없어요', '—'] for name in old['props'] if not c.prop(name)]
    if not rows:
        return []
    return [block('table', title='직전에 넣은 것과 달라진 속성', header=['속성', '있던 인스턴스', '예(넓히기 전 → 뒤)'], rows=rows)]


# ───────────── python run.py ask [번호] — 질문의 답 꺼내기 ─────────────
def ask(number):
    try:
        schema, graph = load()
    except D.Stop as stop:
        return '질문의 답 꺼내기', stopped('질문에 답하려면 먼저 넣을 수 있어야 해요 — python run.py build의 알림을 고칩니다', stop,
                                       [block('notes', title='알아 둘 것', items=list(D.READ_NOTES))] if D.READ_NOTES else [])
    questions = D.read_questions(schema)
    table, expected = D.read_expected()
    if number is not None:
        questions = [q for q in questions if q.number == number]
        if not questions:
            return '질문의 답 꺼내기', [block('lead', text=f'질문 표에 {number}번 질문이 없어요', tone='stop')]
    if not questions:
        return '질문의 답 꺼내기', [block('lead', text='질문 표(app/features/questions.csv)에 질문이 아직 없어요', tone='stop')]
    blocks = [block('lead', text=f'질문 {len(questions)}개를 물었어요 — 기대 답과 나란히 봅니다', tone='info',
                    detail='적은 글자나 차례가 달라도 가리키는 것이 같으면 같은 답입니다. 다르면 그 줄을 원자료에서 열어 어느 쪽이 맞는지 봅니다.')]
    blocks += [block('notes', title='알아 둘 것', items=list(D.READ_NOTES))] if D.READ_NOTES else []
    used = set()
    for q in questions:
        blocks.append(question_block(q, graph, expected, used))
    rest = [(key, rows) for key, rows in expected.items() if key not in used and (number is None or key[0] == number)]
    if rest:
        blocks.append(block('table', title=f'질문 표와 짝이 없는 기대 답 줄({D.rel(table.path)})', header=['줄', '번호', '물을 값', '답'],
                            rows=[[line, key[0], key[1], text] for key, rows in rest for line, text, _ in rows],
                            note='질문 표에 아직 없는 질문이거나, 물을 값이 질문 표와 다르게 적힌 줄입니다.'))
    return '질문의 답 꺼내기', blocks


def question_block(q, graph, expected, used):
    head = dict(number=q.number, text=q.text, path=path_text(q), chain=chain(q), problems=list(q.problems), pairs=[])
    if q.problems:
        return block('question', **head)
    for raw, value in q.values:
        key = next((k for k in expected if k[0] == q.number and D.squash(k[1]) == D.squash(raw)), (q.number, raw))
        used.add(key)
        mine = expected.get(key, [])
        try:
            rows = D.answer(q, graph, value)
        except ValueError as e:
            head['problems'].append(str(e))
            break
        result = [' | '.join(r) for r in rows]
        head['pairs'].append(dict(value=raw, written=bool(mine), counts=(len(mine), len(result)), rows=align([text for _, text, _ in mine], result),
                                  columns=' | '.join(ref.label() for ref in q.show)))
    return block('question', **head)


def align(expected, result):
    """기대 답과 꺼낸 답을 같은 차례로 나란히 — [(기대 답 줄, 꺼낸 답 줄)]. 같은 값들로 된 줄(칸 차례 · 띄어쓰기 · 영어 대소문자 · 나눔표 | , / · ; : 가 달라도)은 한 줄에 놓고,
    한쪽에만 있는 줄은 그 차례 자리에 홀로 둔다. 같다 · 다르다를 가르지 않는다 — 사람이 눈으로 견주기 쉽게 놓기만 한다."""
    groups = {}
    for side, texts in ((0, expected), (1, result)):
        for text in texts:
            key = tuple(sorted(x for x in (D.squash(c) for c in re.split(r'[|,/·;:]', text)) if x))
            groups.setdefault(key, ([], []))[side].append(text)
    join_contained(groups)
    out = []
    for left, right in sorted(groups.values(), key=lambda g: natural((g[1] or g[0])[0])):      # 꺼낸 답의 칸 차례로 늘어놓는다
        out += [(left[i] if i < len(left) else '', right[i] if i < len(right) else '') for i in range(max(len(left), len(right)))]
    return out


def join_contained(groups):
    """한쪽에만 남은 줄 가운데, 한쪽 줄의 값들이 다른 쪽 줄의 값들에 모두 들어 있는 짝(기대 답에 물은 설비 코드를 하나 더 적은 줄처럼)을 한 줄에 놓는다.
    서로만 그렇게 맞고 줄 수도 같을 때만 놓고, 여럿과 걸치면 홀로 둔다. groups는 {값 묶음: ([기대 답 줄], [꺼낸 답 줄])}이고 그 자리에서 고친다."""
    def lonely(side):
        return [k for k, g in groups.items() if g[side] and not g[1 - side]]

    def inside(a, b):
        return set(a) <= set(b) or set(b) <= set(a)

    for side in (1, 0):      # 꺼낸 답 줄 묶음 하나에 기대 답 줄 묶음 여럿이 들어맞는 꼴, 그다음 거꾸로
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
    return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', D.squash(text))]


def chain(q):
    """따라간 길 그림 — [(관계 이름 또는 None, 클래스 이름, 그 클래스에 거는 말)]."""
    if q.start is None:
        return []
    marks = {}
    for ref, op, want, text in q.conditions:
        marks.setdefault(ref.cls.name, []).append(text)
    out = [(None, q.start.cls.name, [start_text(q)] + marks.get(q.start.cls.name, []))]
    for r, forward in q.path:
        there = r.end if forward else r.start
        out.append(((r.name, forward), there.name, marks.get(there.name, [])))
    return out


def start_text(q):
    """출발에서 물을 값과 견주는 법 — 질문 글에서 읽었으면 그렇다고 밝힌다."""
    return f'{q.start.label()} {q.op} 물을 값' + (f'(질문 글의 「{q.op_word}」로 읽음)' if q.op_word else '')


def path_text(q):
    if q.start is None:
        return ''
    steps = ['출발: ' + start_text(q)]
    for r, forward in q.path:
        steps.append(f'{r.name} 따라 {r.end.name if forward else r.start.name}')
    text = ' → '.join(steps)
    if q.conditions:
        text += ' · 조건: ' + ' · '.join(c[3] for c in q.conditions)
    return text + ' · 볼 것: ' + ' | '.join(ref.label() for ref in q.show)


COMMANDS = {'look': ('받은 원자료 보기', look), 'build': ('스키마대로 넣기', build), 'ask': ('질문의 답 꺼내기', ask)}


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
