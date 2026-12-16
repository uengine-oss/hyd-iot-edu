"""SOP와 결정표로 옮기기의 결과 화면 — app/features/의 표 네 개(답안지 · SOP · 결정 · 규칙)를 그대로 보인다. 맞다 · 틀리다는 가르지 않는다. 미리 만들어 둔 코드 — 고치지 않는다.

SOP 카드는 항목마다 내용과 근거 문장을 나란히, 수행 단계 수와 그 SOP를 쓰는 설비(구성 요소 테이블에서), 한 줄도 적지 않은 항목을 함께 보인다.
차례는 답안지 → 결정표 → SOP 카드다. 답안지 줄마다 그 조치의 조치 종류를 SOP에서 찾아 곁들여, 바로 아래 결정표의 규칙에 눈으로 맞춰 보게 한다.
결정표는 입력 데이터마다 한 칸씩 나눠 보인다. 칸에는 그 입력에 걸린 조건만 적고(「원격 수동, 현장 제어」 · 「> 24」), 상관없는 입력은 「-」다.
읽지 못한 조건은 빼지 않고 적힌 글 그대로 「읽지 못한 조건」 칸에 보인다.
"""
from app.utils import tables as T

TITLE = 'SOP와 결정표로 옮기기'     # 영상 · 가이드 이름과 같다(3-4)


def block(kind, **values):
    return dict(kind=kind, **values)


def stopped(text, stop):
    return [block('lead', tone='stop', text=text, sub=str(stop))]


def won(r):
    """규칙 줄의 감점액 — 읽은 수를 천 단위 쉼표로(읽지 못했으면 적힌 글 그대로, 감점이 아니면 비움)."""
    return f'{r["_won"]:,.0f}' if r['_won'] else ('' if r['_won'] == 0 else r['감점액'])


LABEL = {'팬100_연속_시간': '팬 100 % 연속(h)', '예상_유온': '예상 유온(℃)'}      # 표 머리에 쓰는 입력 이름 — 나머지는 밑줄만 빈칸으로


def label(name):
    return LABEL.get(name, name.replace('_', ' '))


def conditions(text):
    """규칙의 조건 글 → ({입력: [(연산자, 값)]}, [읽지 못한 조건 글]). 「-」(상관없음)로 적은 입력은 빈 목록이다."""
    read, unread = {}, []
    parts = [part.strip() for part in T.JOINS.split(f' {text} ') if part.strip()]
    for part in parts:
        tests, problems, _ = T.parse_condition(part)
        if problems:
            unread.append(part)
            continue
        for other, same in T.SAME_OPS:      # 「≥」처럼 다른 글자로 적은 연산자도 parse_condition과 같은 꼴로 바꿔 입력 이름을 뗀다
            part = part.replace(other, same)
        read.setdefault(T.CONDITION.match(part)[1], []).extend((op, value) for _, op, value in tests)
    return read, unread if parts else ['(비어 있음)']


def condition_cell(name, tests, names):
    """입력 하나에 걸린 조건 → 표의 칸. 조치는 SOP 번호 아래에 그 이름을 보인다."""
    if not tests:
        return '-'
    if name == '조치' and all(op == '=' for op, _ in tests):
        return {'rules': [(sop, names.get(sop, '')) for _, value in tests for sop in value]}
    said = []
    for op, value in tests:
        words = ', '.join(value) if isinstance(value, tuple) else f'{value:g}'
        said.append(words if op == '=' else f'{op} {words}')
    return ' 그리고 '.join(said)


def decision_table(title, rules, inputs=(), names=None, note=None):
    """결정 하나의 결정표 — 규칙마다 한 줄, 입력 데이터마다 한 칸. 결정의 입력 데이터에 적지 않은 입력을 보는 규칙이 있으면 그 칸도 뒤에 더한다."""
    parsed = [(r, *conditions(r['조건'])) for r in rules]
    shown = [name for name in inputs if name in T.INPUTS]
    shown += [name for name in dict.fromkeys(name for _, read, _ in parsed for name in read) if name not in shown]
    has_unread = any(unread for *_, unread in parsed)
    priced = any(r['판정'] == '감점' or r['감점액'] for r in rules)      # 감점이 없는 결정에는 감점액 칸이 빈 채로만 남는다
    rows = []
    for r, read, unread in parsed:
        # 읽지 못한 조건이 있는 줄에서 조건을 찾지 못한 입력은 상관없음(-)인지 알 수 없어 비워 둔다
        cells = ['' if unread and name not in read else condition_cell(name, read.get(name), names or {}) for name in shown]
        rows.append([r['규칙'], *cells, *(['; '.join(unread)] if has_unread else []), {'verdict': r['판정']}, *([won(r)] if priced else []), r['근거_문장']])
    columns = ['규칙', *map(label, shown), *(['읽지 못한 조건'] if has_unread else []), '판정', *(['감점액(원)'] if priced else []), '근거 문장']
    return block('table', title=title, columns=columns, rows=rows, note=note)


def show():
    data, problems, notes = T.load_criteria(T.FEATURES)
    cards = T.sop_cards(data['sop_table.csv'])
    decisions = data['decisions.csv']
    rules = data['rules.csv']
    cases = data['expected_cases.csv']
    blocks = []
    if not any(data.values()):
        return [block('lead', tone='info', text='아직 채운 표가 없어요',
                      sub='app/features/의 표 네 개(expected_cases · sop_table · decisions · rules)가 비어 있습니다. 채운 뒤 다시 실행하면 여기에 보입니다.')]
    count = f'SOP {len(cards)}개 · 결정 {len(decisions)}개 · 규칙 {len(rules)}개 · 답안지 {len(cases)}줄'
    if problems:
        blocks.append(block('lead', tone='stop', text=f'넣을 수 없는 줄이 {len(problems)}곳 있어요', sub=count))
        blocks.append(block('problems', title='넣을 수 없는 줄 — 자리와 까닭', items=problems))
    else:
        blocks.append(block('lead', tone='ok', text=count))
    if notes:
        blocks.append(block('notes', items=notes))
    if cases:
        blocks.append(block('heading', text='답안지'))
        def kind(r):      # 답안지는 SOP보다 먼저 적으므로, 아직 SOP에 없는 조치는 알림이 아니라 그 사실만 보인다
            return (T.first(cards[r['_sop']], '조치_종류') or '—') if r['_sop'] in cards else 'SOP에 아직 없음'

        def verdict(r):
            return r['판정'] + (f' {r["_won"]:,.0f}원' if r['판정'] == '감점' and r['_won'] else '')
        def action(r):      # SOP 번호는 굵게, 그 뒤에 적은 이름은 아래 줄로
            return {'sop': r['_sop'], 'name': r['조치'].replace(r['_sop'], '', 1).strip()} if r['_sop'] else r['조치']
        blocks.append(block('table', columns=['번호', '상황', '운전 모드', '조치', '조치 종류(SOP에서)', label('팬100_연속_시간'), '판정', '근거 문장'],
                            rows=[[r['번호'], r['상황'], r['운전_모드'], action(r), kind(r), r['팬100_연속_시간'] or '모름', {'verdict': verdict(r)}, r['근거_문장']]
                                  for _, r in cases]))
    if decisions or rules:
        blocks.append(block('heading', text='결정과 결정표'))
        names = {sop: T.first(card, '이름') for sop, card in cards.items()}
        for _, d in decisions:
            inputs = d.get('_inputs') or []
            blocks.append(decision_table(f'{d["결정"]} — {d["물음"]}', [r for _, r in rules if r['결정'] == d['결정']], inputs, names,
                                         note=f'입력 데이터: {" · ".join(inputs or [d["입력_데이터"]])} · 여러 규칙이 맞을 때(Hit Policy): {d["여러_규칙이_맞을_때"]}'))
        for name in sorted({r['결정'] for _, r in rules} - {d['결정'] for _, d in decisions}):
            blocks.append(decision_table(f'{name} — decisions.csv에 없는 결정', [r for _, r in rules if r['결정'] == name], names=names))
    if cards:
        components = T.plant_components()
        blocks.append(block('heading', text='SOP 카드'))
        for sop, card in cards.items():
            rows = []
            for slot in T.SLOTS[1:]:
                for r in card.get(slot, []):
                    name = slot.replace('_', ' ') + (f' {r["순서"]}' if slot == '수행_단계' else '')
                    rows.append((name, r['내용'], r['근거_문장'] or '—'))
            meta = [f'수행 단계 {len(card.get("수행_단계", []))}개']
            part = T.first(card, '구성_요소')
            if part:
                users = components.get(part)
                meta.append(f'이 SOP를 쓰는 설비: {", ".join(users)}' if users else f'구성 요소 「{part}」{T.josa(part, "이가")} 구성 요소 테이블(data/plant/components.csv)에 없습니다')
            blocks.append(block('card', title=f'{sop} {T.first(card, "이름")}'.strip(), meta=' · '.join(meta), rows=rows,
                                missing=[s.replace('_', ' ') for s in T.missing(card)]))
    return blocks


COMMANDS = {'show': ('옮긴 표 보기', show)}
