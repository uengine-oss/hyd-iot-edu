"""판단 기능 만들기의 실행 — 경보 상황 하나로 후보를 고르고, 내가 만든 판정 기능(app/features/judge.py)을 부르고, 남은 후보를 원으로 견준다.
미리 만들어 둔 코드 — 고치지 않는다. 맞는 답 시험은 내가 먼저 적은 맞는 답과 판정 기능의 답이 같은지만 보인다.
맞은 규칙 칸은 판정 기능이 낸 「결정 이름 규칙 번호」를 결정표에서 찾아 그 규칙의 조건과 판정을 읽은 말로 보인다(찾지 못하면 판정 기능이 적은 글 그대로).

후보 고르기: 적용 대상에 경보 상황의 고장 유형이 든 SOP 가운데 완화 조치는 모두, 근본 조치는 없애는 원인에 진단된 원인이 들 때만(SOP 표의 칸으로).
이름이 글자 그대로 같지 않고 그 이름을 담고 있으면 같은 것으로 읽고 「알아 둘 것」에 알리며, 후보에서 뺀 SOP는 까닭과 함께 보인다.
"""
import importlib
import re
import json
import sys
import traceback

from app.utils import tables as T
from app.utils import forecast as FC
from app.utils import money as M

TITLE = '판단 기능 만들기'
RECOVERY = 55      # 매뉴얼 8.6 — 조치 뒤 예측 유온이 이 값 이상이면 경보 해제에 실패할 수 있다
MEASURE_COLS = ['성과', 'BSC_관점', '셈', '환산값', '까닭']


def block(kind, **values):
    return dict(kind=kind, **values)


def stopped(text, stop):
    return [block('lead', tone='stop', text=text, sub=str(stop))]


def case_of(folder=None):
    """경보 상황 — folder는 경보 상황과 업무 값이 든 폴더(없으면 data/)."""
    return json.loads(((folder or T.DATA) / 'alarm_case.json').read_text(encoding='utf-8-sig'))


def criteria():
    tables, problems, notes = T.load_criteria(T.FEATURES)
    cards = {sop: {slot: T.first(card, slot) for slot in card} for sop, card in T.sop_cards(tables['sop_table.csv']).items()}
    decisions = [r for _, r in tables['decisions.csv']]
    rules = [r for _, r in tables['rules.csv']]      # 줄마다 읽은 조건(tests)이 들어 있다 — tables.load_criteria
    return tables, problems, notes, cards, decisions, rules


def holds(text, name):
    """칸의 글이 그 이름이면 'same', 이름을 담고 있으면 'part', 아니면 ''."""
    text, name = str(text or '').strip(), str(name).strip()
    return 'same' if text == name else ('part' if name and name in text else '')


def candidates(cards, case):
    """→ (후보 [(SOP, 고른 까닭)], 뺀 SOP [(SOP, 까닭)], 알아 둘 것 [(자리, 읽은 꼴)])."""
    picked, skipped, notes = [], [], []
    failure, cause = case['고장_유형'], case['진단된_원인']
    for sop, card in cards.items():
        here = f'app/features/sop_table.csv의 {sop}'
        target = holds(card.get('적용_대상'), failure)
        if not target:
            skipped.append((sop, f'적용 대상 「{card.get("적용_대상", "")}」에 경보의 고장 유형 「{failure}」{T.josa(failure, "이가")} 없다'))
            continue
        if target == 'part':
            notes.append((here, f'적용 대상 「{card["적용_대상"]}」에 고장 유형 「{failure}」{T.josa(failure, "이가")} 들어 있어 같은 고장으로 읽었습니다'))
        kind = card.get('완화_근본')
        if kind == '완화':
            picked.append((sop, '완화 조치'))
        elif kind == '근본':
            gone = holds(card.get('없애는_원인'), cause)
            if not gone:
                skipped.append((sop, f'근본 조치인데 없애는 원인 「{card.get("없애는_원인", "")}」{T.josa(card.get("없애는_원인", "") or "원인", "이가")} 진단된 원인 「{cause}」{T.josa(cause, "과와")} 다르다'))
                continue
            if gone == 'part':
                notes.append((here, f'없애는 원인 「{card["없애는_원인"]}」에 진단된 원인 「{cause}」{T.josa(cause, "이가")} 들어 있어 같은 원인으로 읽었습니다'))
            picked.append((sop, f'근본 조치 — 없애는 원인이 진단된 원인({cause})과 같다'))
        else:
            skipped.append((sop, f'완화_근본 칸이 「{kind or "비어 있음"}」이라 완화 조치인지 근본 조치인지 모른다'))
    return picked, skipped, notes


def call_judge(sop, facts, decisions, rules):
    """학생 판정 기능을 부른다 → (결과 dict, 알릴 말). 비었거나 오류가 나면 그 자리를 알린다."""
    sys.modules.pop('app.features.judge', None)
    try:
        judge = importlib.import_module('app.features.judge').judge
        result = judge(sop, dict(facts), decisions, rules)
    except NotImplementedError:
        return None, 'app/features/judge.py의 판정 기능이 아직 비어 있습니다'
    except Exception as e:      # noqa: BLE001 — 학생 코드의 오류를 그 자리(파일:줄)와 함께 보인다
        frame = [f for f in traceback.extract_tb(e.__traceback__) if 'features' in f.filename.replace('\\', '/')]
        at = f'app/features/judge.py:{frame[-1].lineno}' if frame else 'app/features/judge.py'
        return None, f'{at} — 판정 중 오류: {type(e).__name__}: {e}'
    need = ['판정', '감점액', '맞은_규칙', '근거_문장', '까닭']
    if not isinstance(result, dict):
        return None, f'app/features/judge.py — 판정 기능은 조치 하나에 판정 하나를 dict로 내야 합니다(파일 머리 「내는 것」) — 지금 {type(result).__name__}'
    missing = [k for k in need if k not in result]
    if missing:
        return None, (f'app/features/judge.py — 판정 기능은 조치 하나에 판정 하나를 dict로 내야 합니다(파일 머리 「내는 것」). '
                      f'빠진 칸: {" · ".join(missing)} / 받은 칸: {" · ".join(map(str, result))}')
    return result, ''


def facts_for(sop, card, case, forecast):
    """판정 기능에 넘길 입력 값 — 모르는 값(빈 칸 · 셈하지 못한 예상 유온)은 넣지 않는다."""
    facts = {'조치': sop, '운전_모드': case['운전_모드'], '조치_종류': card.get('조치_종류'), '팬100_연속_시간': case['팬100_연속_시간'],
             '예상_유온': forecast.get(sop)}
    return {k: v for k, v in facts.items() if v not in (None, '')}


def number_text(q):
    return f'{q:,.0f}' if float(q) == int(q) else f'{q:,.1f}'


def joined(xs):
    return ' / '.join(str(x) for x in xs) if isinstance(xs, (list, tuple)) else str(xs)


def rule_said(names, rules):
    """판정 기능이 낸 맞은 규칙(「지금 해도 되나 1」처럼) → 그 규칙의 조건과 판정을 읽은 말 목록. 결정표에서 찾지 못한 이름은 적힌 글 그대로 둔다."""
    flat = lambda text: re.sub(r'\s+|규칙|#|번', '', str(text))
    words = {flat(f"{r['결정']} {r['규칙']}"): T.rule_words(r) for r in rules}
    names = names if isinstance(names, (list, tuple)) else [names]
    return [words.get(flat(n), str(n)) for n in names if str(n).strip()]


def with_reason(cited, result):
    """맞은 규칙 칸 — 맞은 규칙이 없거나 판정할 수 없음이면 판정 기능이 적은 까닭을 붙인다.
    판정할 수 없음은 맞은 규칙이 있어도(원격 자동이라 규칙 1은 맞았지만 예상 유온을 모름) 무엇을 몰랐는지가 답이라 까닭이 보여야 한다."""
    reason = str(result.get('까닭') or '').strip()
    if reason and (not cited or str(result['판정']).startswith('판정할 수 없음')):
        return f'{cited} · 까닭: {reason}' if cited else f'까닭: {reason}'
    return cited


def show(overrides=None, folder=None):
    """경보 상황 하나로 후보를 고르고 판정한 뒤 남은 후보를 견준다 — folder는 경보 상황과 업무 값이 든 폴더(없으면 data/)."""
    case = case_of(folder)
    tables, problems, read_notes, cards, decisions, rules = criteria()
    forecast, now = FC.forecast(case)
    blocks = []
    head = (f'{case["설비코드"]} · {case["경보"]} · 진단된 원인 {case["진단된_원인"]} · {case["운전_모드"]} · '
            f'팬 {case["지금_설정"]["팬_속도"]} %({case["팬100_연속_시간"]}시간째) · 부하 {case["지금_설정"]["펌프_부하"]} % · '
            f'유온 {case["유온"]} ℃({case["유온_변화"]}) — 지금 설정 그대로면 평형 유온 {now} ℃')
    blocks.append(block('lead', tone='info', text='경보 상황', sub=head))
    if problems:
        blocks.append(block('problems', title='조치 기준 표에서 넣을 수 없는 줄', items=problems))
    if read_notes:
        blocks.append(block('notes', items=read_notes))
    picked, skipped, pick_notes = candidates(cards, case)
    if pick_notes:
        blocks.append(block('notes', items=pick_notes))
    grouped = {}
    for sop, why in skipped:      # 까닭이 같은 SOP는 한데 묶어 한 번만 말한다
        grouped.setdefault(why, []).append(f'{sop} {cards[sop].get("이름", "")}'.strip())
    left_out = ' / '.join(f'{", ".join(names)} — {why}' for why, names in grouped.items())
    if not picked:
        blocks.append(block('lead', tone='stop', text='후보가 없어요 — SOP 표에서 이 경보에 맞는 조치를 찾지 못했습니다',
                            sub=left_out or 'SOP 표가 비어 있습니다'))
        return blocks
    rows, results = [], {}
    for sop, why in picked:
        result, note = call_judge(sop, facts_for(sop, cards[sop], case, forecast), decisions, rules)
        if note:
            blocks.append(block('lead', tone='stop', text='판정 기능을 아직 쓸 수 없어요', sub=note))
            return blocks
        results[sop] = result
        penalty = T.number(result['감점액']) or 0
        verdict = result['판정'] + (f' {penalty:,.0f}원' if penalty else '')
        said = rule_said(result['맞은_규칙'], rules)
        cited = ' / '.join(f'{name} — {src}' for name, src in zip(said, result['근거_문장'])) if isinstance(result['맞은_규칙'], list) else joined(said)
        rows.append([f'{sop} {cards[sop].get("이름", "")}', why, f'{forecast[sop]} ℃' if sop in forecast else '모름', {'verdict': verdict},
                     with_reason(cited, result)])
    blocks.append(block('heading', text='후보마다 판정'))
    blocks.append(block('table', columns=['조치', '후보로 고른 까닭', '예상 유온', '판정', '맞은 규칙 — 근거 문장'], rows=rows,
                        note='예상 유온은 그 조치의 설정을 그대로 두면 닿는 평형 유온입니다(설비 모델의 셈).'
                             + (f' 후보에서 뺀 SOP: {left_out}' if left_out else '')))
    blocks += compare(case, cards, results, forecast, overrides or {}, folder)
    return blocks


WON = re.compile(r'\s*원\s*(/\s*\S+)?\s*$')     # 환산값 끝의 「원」 · 「원/개」


def won_value(text, values):
    """환산값 글 → (수 또는 None, 읽은 꼴을 알릴 말, 셈 글, 셈하지 못한 까닭). 비었으면 (None, '', '', '').
    수가 아니면 업무 값 이름의 셈으로 읽어 그 경보의 업무 값으로 셈한다(money.rate)."""
    raw = str(text).strip()
    if not raw:
        return None, '', '', ''
    bare = WON.sub('', raw)
    value = T.number(bare)
    if value is not None:
        said = '' if T.number(raw) == value else f'환산값 「{raw}」 → {number_text(value)}원으로 읽었습니다'
        return value, said, '', ''
    spaced = [key for key in sorted(values, key=len, reverse=True) if '_' in key and key.replace('_', ' ') in bare]
    for key in spaced:      # 칸 이름을 밑줄 대신 빈칸으로 적은 셈 — 같은 항목으로 읽고 알린다
        bare = bare.replace(key.replace('_', ' '), key)
    said = f'환산값의 {", ".join("「" + k.replace("_", " ") + "」" for k in spaced)}{T.josa(spaced[-1], "을를")} 업무 값의 항목 이름으로 읽었습니다' if spaced else ''
    try:
        return round(M.rate(bare, values)), said, bare.strip(), ''      # 셈은 원 단위로 — 화면의 환산값과 손으로 한 셈이 같은 수가 되게
    except ValueError as why:
        return None, '', '', str(why)


def compare(case, cards, results, forecast, overrides, folder=None):
    """남은 후보(허용 · 감점)를 compare_measures.csv의 성과로 견준다. 표가 비어 있으면 아무것도 보이지 않는다(--set을 주었으면 쓸 곳이 없다고 알린다)."""
    path = T.FEATURES / 'compare_measures.csv'
    rows = T.read(path, MEASURE_COLS, numbers=('환산값',))
    if not rows:
        if overrides:
            return [block('heading', text='남은 후보를 원으로 견주기'),
                    block('problems', title='견줄 성과 표에서 셀 수 없는 줄',
                          items=[(T.short(path), '견줄 성과 표가 비어 있어 --set으로 준 값을 쓸 곳이 없습니다 — 견줄 성과를 먼저 적습니다')])]
        return []
    values = M.business(folder)
    problems, notes, money, other = [], [], [], []
    for line, r in rows:
        at = f'{T.short(path)}:{line}'
        notes += [(at, said) for said in r['_꼴']]      # 따옴표 없이 쉼표를 적어 칸을 이어 읽은 줄 — 어떻게 읽었는지 보인다(조용히 넘기면 환산값이 틀린 채 순위가 선다)
        if r['셈'] not in M.CALCS:
            problems.append((at, f'셈 「{r["셈"]}」{T.josa(r["셈"], "을를")} 모릅니다 — 이 코드가 셀 줄 아는 셈: {", ".join(M.CALCS)}'))
            continue
        given = overrides.get(r['셈'], r['환산값'])
        value, said, formula, why = won_value(given, values)
        if str(given).strip() == '':
            other.append(r)
        elif value is None:
            problems.append((at, f'환산값 「{given}」{T.josa(given, "을를")} 셈하지 못했습니다 — {why}. 환산값 칸에는 셈이 세는 것 1단위에 몇 원인지 수나 업무 값 이름의 셈을 적고, 원으로 바꾸지 않을 성과면 비워 둡니다'))
        else:
            if said:
                notes.append((at, said))
            money.append(dict(r, 환산값=value, 환산식=formula))
    unknown = sorted(set(overrides) - {r['셈'] for _, r in rows})
    problems += [('python run.py --set', f'「{k}」{T.josa(k, "은는")} compare_measures.csv의 셈 칸에 없습니다') for k in unknown]
    out = [block('heading', text='남은 후보를 원으로 견주기')]
    if problems:
        return out + [block('problems', title='견줄 성과 표에서 셀 수 없는 줄', items=problems)]
    if notes:
        out.append(block('notes', items=notes))
    left = [sop for sop, r in results.items() if r['판정'] in ('허용', '감점')]
    if not left:
        return out + [block('lead', tone='warn', text='남은 후보가 없어요 — 후보가 모두 제외되었거나 판정할 수 없습니다')]
    settings = FC.settings()
    detail, items = [], []
    for sop in left:
        parts = []
        for r in money:
            qty = M.amount(r['셈'], sop, case, settings, values, forecast)
            sign = 1 if M.loss(r['셈']) else -1
            parts.append(sign * qty * r['환산값'])
            detail.append([sop, r['성과'], f'{number_text(qty)} {M.unit(r["셈"])}', f'{number_text(r["환산값"])}원' + (f'({r["환산식"]})' if r['환산식'] else ''),
                           f'{sign * qty * r["환산값"]:,.0f}원' + ('' if sign > 0 else ' (얻는 것이라 뺌)')])
        penalty = T.number(results[sop]['감점액']) or 0
        parts.append(penalty)
        detail.append([sop, '감점(판단 규칙)', '', '', f'{penalty:,.0f}원'])
        flags = [f'{r["성과"]} {number_text(M.amount(r["셈"], sop, case, settings, values, forecast))} {M.unit(r["셈"])}' for r in other]
        if forecast.get(sop, 0) >= RECOVERY:
            flags.append(f'예상 유온 {forecast[sop]} ℃ — 경보 해제에 실패할 수 있다')
        items.append(dict(name=f'{sop} {cards[sop].get("이름", "")}', values=parts, flags=flags))
    items.sort(key=lambda i: sum(i['values']))
    tried = ' · '.join(f'{k}={v}' for k, v in overrides.items())
    gains = [r['성과'] for r in money if not M.loss(r['셈'])]
    out.append(block('bars', title='잃는 돈이 적은 차례' + (f' (가정값: {tried})' if tried else ''),
                     parts=[r['성과'] for r in money] + ['감점'], items=items,
                     note='막대는 후보마다 잃는 돈이고, 짧을수록 위에 옵니다. 노란 표시는 원으로 바꾸지 않고 따로 보는 것입니다.'
                          + (f' {", ".join(gains)}은 클수록 좋은 성과라 원으로 바꾼 만큼 잃는 돈에서 뺐습니다.' if gains else '')))
    out.append(block('table', title='셈 내역', columns=['조치', '성과', '양', '환산값', '원'], rows=detail))
    return out


def test(overrides=None):
    """맞는 답(expected_cases.csv)마다 판정 기능의 답을 내고, 먼저 적은 맞는 판정과 같은지 보인다."""
    tables, problems, read_notes, cards, decisions, rules = criteria()
    blocks = []
    if problems:
        blocks.append(block('problems', title='조치 기준 표에서 넣을 수 없는 줄', items=problems))
    if read_notes:
        blocks.append(block('notes', items=read_notes))
    cases = tables['expected_cases.csv']
    hot = any(c['_t'] is not None for _, c in cases)
    rows, same = [], 0
    for _, c in cases:
        sop = c['_sop']
        shown = [c['상황'], c['조치']] + ([c['예상_유온'] or '모름'] if hot else [])
        expect = c['맞는_판정']
        if sop not in cards or c['_h'] is None:
            rows.append(shown + ['SOP 표에 없는 조치' if sop not in cards else '시간을 읽지 못함', {'same': False, 'text': f'✗ 맞는 답은 {expect}'}, ''])
            continue
        facts = {'조치': sop, '운전_모드': c['운전_모드'], '조치_종류': cards[sop].get('조치_종류'), '팬100_연속_시간': c['_h'], '예상_유온': c['_t']}
        result, note = call_judge(sop, {k: v for k, v in facts.items() if v not in (None, '')}, decisions, rules)
        if note:
            return blocks + [block('lead', tone='stop', text='판정 기능을 아직 쓸 수 없어요', sub=note)]
        hit = result['판정'] == expect
        same += hit
        cited = with_reason(' / '.join(rule_said(result['맞은_규칙'], rules)), result)
        rows.append(shown + [{'verdict': result['판정']}, {'same': hit, 'text': '✓ 같음' if hit else f'✗ 맞는 답은 {expect}'}, {'quiet': cited}])
    blocks.append(block('lead', tone='ok' if same == len(rows) else 'warn', text=f'맞는 답 {len(rows)}개 가운데 {same}개가 판정 기능의 답과 같아요'))
    blocks.append(block('table', columns=['상황', '조치'] + (['예상 유온(℃)'] if hot else []) + ['판정', '맞는 답과', '맞은 규칙'], rows=rows))
    return blocks


COMMANDS = {'show': ('경보 상황 판정과 견주기', show), 'test': ('맞는 답으로 시험', test)}
