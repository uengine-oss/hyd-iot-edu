"""조치 기준 만들기의 결과 화면 — app/features/의 표 넷을 그대로 보인다. 맞다 · 틀리다는 가르지 않는다. 미리 만들어 둔 코드 — 고치지 않는다.

SOP 카드는 칸마다 내용과 근거 문장을 나란히, 수행 단계 수와 그 SOP를 쓰는 설비(구성 요소 표에서)를 함께 보인다.
결정표는 결정마다 규칙과 근거 문장을, 정답 상황은 적은 그대로 보인다.
"""
from app.utils import tables as T

TITLE = '조치 기준 만들기'


def block(kind, **values):
    return dict(kind=kind, **values)


def stopped(text, stop):
    return [block('lead', tone='stop', text=text, sub=str(stop))]


def show():
    data, problems, notes = T.load_criteria(T.FEATURES)
    cards = T.sop_cards(data['sop_table.csv'])
    decisions = data['decisions.csv']
    rules = data['rules.csv']
    cases = data['expected_cases.csv']
    blocks = []
    if not any(data.values()):
        return [block('lead', tone='info', text='아직 채운 표가 없어요',
                      sub='app/features/의 표 넷(expected_cases · sop_table · decisions · rules)이 비어 있습니다. 채운 뒤 다시 실행하면 여기에 보입니다.')]
    count = f'SOP {len(cards)}개 · 결정 {len(decisions)}개 · 규칙 {len(rules)}개 · 정답 상황 {len(cases)}개'
    if problems:
        blocks.append(block('lead', tone='stop', text=f'넣을 수 없는 줄이 {len(problems)}곳 있어요', sub=count))
        blocks.append(block('problems', title='넣을 수 없는 줄 — 자리와 까닭', items=problems))
    else:
        blocks.append(block('lead', tone='ok', text=count))
    if notes:
        blocks.append(block('notes', items=notes))
    if cases:
        blocks.append(block('heading', text='정답 상황'))
        blocks.append(block('table', columns=['번호', '상황', '운전 모드', '조치', '팬 100 % 연속(h)', '기대 판정', '근거 문장'],
                            rows=[[r[c] for c in T.COLUMNS['expected_cases.csv']] for _, r in cases]))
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
                meta.append(f'이 SOP를 쓰는 설비: {", ".join(users)}' if users else f'구성 요소 「{part}」{T.josa(part, "이가")} 받은 설비 자료(data/plant/components.csv)에 없습니다')
            blocks.append(block('card', title=f'{sop} {T.first(card, "이름")}'.strip(), meta=' · '.join(meta), rows=rows))
    if decisions or rules:
        blocks.append(block('heading', text='결정과 결정표'))
        for _, d in decisions:
            mine = [r for _, r in rules if r['결정'] == d['결정']]
            blocks.append(block('table', title=f'{d["결정"]} — {d["물음"]}',
                                columns=['규칙', '조건', '대상', '판정', '감점액(원)', '근거 문장'],
                                rows=[[r['규칙'], r['조건'], r['대상'] or '모든 후보', r['판정'], r['감점액'], r['근거_문장']] for r in mine],
                                note=f'입력 데이터: {d["입력_데이터"]} · 여러 규칙이 맞을 때: {d["여러_규칙이_맞을_때"]}'))
        lost = sorted({r['결정'] for _, r in rules} - {d['결정'] for _, d in decisions})
        for name in lost:
            blocks.append(block('table', title=f'{name} — decisions.csv에 없는 결정',
                                columns=['규칙', '조건', '대상', '판정', '감점액(원)', '근거 문장'],
                                rows=[[r['규칙'], r['조건'], r['대상'], r['판정'], r['감점액'], r['근거_문장']] for _, r in rules if r['결정'] == name]))
    return blocks


COMMANDS = {'show': ('조치 기준 보기', show)}
