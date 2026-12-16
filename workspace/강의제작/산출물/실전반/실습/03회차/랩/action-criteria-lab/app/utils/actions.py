"""SOP와 결정표로 옮기기의 결과 화면 — app/features/의 표 네 개(답안지 · SOP · 결정 · 규칙)를 그대로 보인다. 맞다 · 틀리다는 가르지 않는다. 미리 만들어 둔 코드 — 고치지 않는다.

SOP 카드는 항목마다 내용과 근거 문장을 나란히, 수행 단계 수와 그 SOP를 쓰는 설비(구성 요소 테이블에서), 한 줄도 적지 않은 항목을 함께 보인다.
차례는 답안지 → 결정표 → SOP 카드다. 답안지 줄마다 그 조치의 조치 종류를 SOP에서 찾아 곁들여, 바로 아래 결정표의 규칙에 눈으로 맞춰 보게 한다.
"""
from app.utils import tables as T

TITLE = 'SOP와 결정표로 옮기기'     # 영상 · 가이드 이름과 같다(3-5)


def block(kind, **values):
    return dict(kind=kind, **values)


def stopped(text, stop):
    return [block('lead', tone='stop', text=text, sub=str(stop))]


def won(r):
    """규칙 줄의 감점액 — 읽은 수를 천 단위 쉼표로(읽지 못했으면 적힌 글 그대로, 감점이 아니면 비움)."""
    return f'{r["_won"]:,.0f}' if r['_won'] else ('' if r['_won'] == 0 else r['감점액'])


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
        blocks.append(block('table', columns=['번호', '상황', '운전 모드', '조치', '조치 종류(SOP에서)', '팬 100 % 연속(h)', '판정', '근거 문장'],
                            rows=[[r['번호'], r['상황'], r['운전_모드'], action(r), kind(r), r['팬100_연속_시간'] or '모름', {'verdict': verdict(r)}, r['근거_문장']]
                                  for _, r in cases]))
    if decisions or rules:
        blocks.append(block('heading', text='결정과 결정표'))
        columns = ['규칙', '조건', '판정', '감점액(원)', '근거 문장']
        for _, d in decisions:
            blocks.append(block('table', title=f'{d["결정"]} — {d["물음"]}', columns=columns,
                                rows=[[r['규칙'], r['조건'], {'verdict': r['판정']}, won(r), r['근거_문장']] for _, r in rules if r['결정'] == d['결정']],
                                note=f'입력 데이터: {" · ".join(d.get("_inputs") or [d["입력_데이터"]])} · 여러 규칙이 맞을 때(Hit Policy): {d["여러_규칙이_맞을_때"]}'))
        for name in sorted({r['결정'] for _, r in rules} - {d['결정'] for _, d in decisions}):
            blocks.append(block('table', title=f'{name} — decisions.csv에 없는 결정', columns=columns,
                                rows=[[r['규칙'], r['조건'], {'verdict': r['판정']}, won(r), r['근거_문장']] for _, r in rules if r['결정'] == name]))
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
