"""조치 판정하고 비교하기의 실행 — 경보 상황 하나로 후보를 고르고, 내가 만든 판단 기능(app/features/judge.py)을 부르고, 남은 후보를 원으로 견준다.
이 파일은 고치지 않는다 — 판단 기능은 app/features/judge.py에 만든다. 답안지 채점은 내가 먼저 적은 답안지와 판단 기능의 답(판정, 감점이면 감점액까지)이 같은지만 보인다.
앞 실습의 표(답안지 · SOP · 결정 · 규칙)에 넣을 수 없는 줄이 있으면 판단 기능을 부르지 않는다 — 고친 뒤 다시 실행한다. 판단 기능이 낸 값이 파일 머리 「내는 것」의 꼴과 다르면 그 자리를 짚어 멈춘다.
맞은 규칙 칸은 판단 기능이 낸 「결정 이름 규칙 번호」를 결정표에서 찾아 그 규칙의 조건과 판정을 읽은 말로 보인다(찾지 못하면 판단 기능이 적은 글 그대로).

후보 고르기: 적용 대상에 경보 상황의 고장 유형이 든 SOP 가운데 완화 조치는 모두, 근본 조치는 없애는 원인에 진단된 원인이 들 때만(SOP에 적은 것으로).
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

TITLE = '조치 판정하고 비교하기'     # 영상 · 가이드 이름과 같다(3-7)
MEASURE_COLS = ['성과', 'BSC_관점', '계산', '환산값', '까닭']
# 판단할 때 쓰는 값 — 다른 경보 폴더(--alarm)를 받아도 무엇이 모자란지 알리고 멈추려고 입구에서 한 번에 본다(case_of · business_of)
CASE_KEYS = ['설비코드', '경보', '고장_유형', '진단된_원인', '운전_모드', '팬100_연속_시간', '지금_설정', '유온', '유온_변화', '주변_온도', '쿨러_상태',
             '야간_정비까지_시간', '경보_기준_유온']
SETTING_KEYS = ['팬_속도', '펌프_부하']
BUSINESS_KEYS = ['시간당_생산량', '핀_세척_정지_시간', '핀_세척_작업비']


def block(kind, **values):
    return dict(kind=kind, **values)


def stopped(text, stop):
    return [block('lead', tone='stop', text=text, sub=str(stop))]


def case_of(folder=None):
    """경보 상황 — folder는 경보 상황과 업무 값이 든 폴더(없으면 data/). 읽을 수 없거나 판단할 때 쓰는 값이 없으면 그 자리를 들고 멈춘다.
    모르는 값은 null로 적는다 — 팬100_연속_시간만 모를 수 있고(판단 기능에 모름으로 넘긴다), 나머지는 예상 유온과 견주기에 꼭 쓴다."""
    path = (folder or T.DATA) / 'alarm_case.json'
    try:
        case = json.loads(path.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as e:
        raise T.Stop(f'{T.short(path)}:{e.lineno} JSON으로 읽지 못했습니다 — 그 줄이나 바로 윗줄에 쉼표 · 따옴표 · 괄호가 빠졌는지 봅니다') from None
    lost = [k for k in CASE_KEYS if k not in case or (case[k] is None and k != '팬100_연속_시간')]
    lost += [f'지금_설정의 {k}' for k in SETTING_KEYS if '지금_설정' not in lost and case['지금_설정'].get(k) is None]
    if lost:
        raise T.Stop(f'{T.short(path)}에 판단할 때 쓰는 값이 없습니다 — {", ".join(lost)}')
    return case


def business_of(folder=None):
    """업무 값 {항목: 값} — 성과를 셀 때 쓰는 항목이 없거나 수가 아니면 그 자리를 들고 멈춘다."""
    path = (folder or T.DATA) / 'business_values.csv'
    rows, bad = T.unreadable(T.read(path, ['항목', '값', '단위', '출처']), T.short(path))
    bad += [(f'{T.short(path)}:{line}', f'{r["항목"]}의 값 「{r["값"]}」{T.josa(r["값"], "이가")} 수가 아닙니다') for line, r in rows if T.number(r['값']) is None]
    if bad:
        raise T.Stop(' / '.join(f'{at} {why}' for at, why in bad))
    lost = [k for k in BUSINESS_KEYS if k not in {r['항목'] for _, r in rows}]
    if lost:
        raise T.Stop(f'{T.short(path)}에 성과를 셀 때 쓰는 항목이 없습니다 — {", ".join(lost)}')
    return {r['항목']: T.number(r['값']) for _, r in rows}


def criteria():
    """앞 실습의 표 네 개 → 판단 기능에 넘길 꼴(judge.py 머리 「받는 것」): 결정 줄에는 읽은 Hit Policy(policy), 규칙 줄에는 읽은 조건(tests)과 수로 읽은 감점액."""
    tables, problems, notes = T.load_criteria(T.FEATURES)
    cards = {sop: {slot: T.first(card, slot) for slot in card} for sop, card in T.sop_cards(tables['sop_table.csv']).items()}
    decisions = [{k: r[k] for k in ('결정', '물음', '입력_데이터', '여러_규칙이_맞을_때', 'policy')} for _, r in tables['decisions.csv'] if '_at' in r]
    rules = [{**{k: r[k] for k in ('결정', '규칙', '조건', '판정', '근거_문장', 'tests')}, '감점액': r['_won'] or 0} for _, r in tables['rules.csv']]
    return tables, problems, notes, cards, decisions, rules


def not_loaded(problems, notes):
    """넣을 수 없는 줄이 있을 때 — 판단 기능을 부르지 않고 그 자리들을 보인다(못 읽은 줄을 빼거나 읽은 조각만으로 판정하면 틀린 답이 맞아 보인다)."""
    return ([block('lead', tone='stop', text=f'앞 실습의 표에 넣을 수 없는 줄이 {len(problems)}곳 있어 판정하지 않았어요', sub='아래 자리를 고친 뒤 다시 실행합니다'),
             block('problems', title='앞 실습의 표에서 넣을 수 없는 줄', items=problems)]
            + ([block('notes', items=notes)] if notes else []))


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
            skipped.append((sop, f'완화_근본이 「{kind or "비어 있음"}」이라 완화 조치인지 근본 조치인지 모른다'))
    return picked, skipped, notes


def call_judge(sop, facts, decisions, rules):
    """학생 판단 기능을 부른다 → (결과 dict, 알릴 말). 비었거나 오류가 나면 그 자리를 알린다."""
    sys.modules.pop('app.features.judge', None)
    try:
        judge = importlib.import_module('app.features.judge').judge
        result = judge(sop, dict(facts), decisions, rules)
    except NotImplementedError:
        return None, 'app/features/judge.py의 판단 기능이 아직 비어 있습니다'
    except Exception as e:      # noqa: BLE001 — 학생 코드의 오류를 그 자리(파일:줄)와 함께 보인다
        frame = [f for f in traceback.extract_tb(e.__traceback__) if 'features' in f.filename.replace('\\', '/')]
        at = f'app/features/judge.py:{frame[-1].lineno}' if frame else 'app/features/judge.py'
        return None, f'{at} — 판정 중 오류: {type(e).__name__}: {e}'
    return result, contract(sop, result)


def contract(sop, result):
    """판단 기능이 낸 값이 파일 머리 「내는 것」의 꼴인지 — 어긋나면 알릴 말, 맞으면 빈 글. 꼴이 다른 값을 짐작으로 읽으면 감점이 0원이 되거나 순위에서 빠져도 모른다."""
    at = f'app/features/judge.py — {sop}의 판정 결과에서'
    if not isinstance(result, dict):
        return f'app/features/judge.py — 판단 기능은 조치 하나에 판정 하나를 dict로 내야 합니다(파일 머리 「내는 것」) — 지금 {type(result).__name__}'
    missing = [k for k in ('판정', '감점액', '맞은_규칙', '근거_문장', '까닭') if k not in result]
    if missing:
        return (f'app/features/judge.py — 판단 기능은 조치 하나에 판정 하나를 dict로 내야 합니다(파일 머리 「내는 것」). '
                f'빠진 칸: {" · ".join(missing)} / 받은 칸: {" · ".join(map(str, result))}')
    verdict, won = result['판정'], result['감점액']
    if verdict not in T.ANSWERS:
        return f'{at} 판정이 「{verdict}」입니다 — 판정은 {" · ".join(T.ANSWERS)} 가운데 하나를 그 글자 그대로 냅니다'
    if isinstance(won, bool) or not isinstance(won, (int, float)):
        return f'{at} 감점액이 수가 아닙니다(받은 값: {won!r}) — 감점액은 원 단위 수(200000처럼)로 냅니다'
    if verdict == '감점' and not won > 0:
        return f'{at} 판정이 감점인데 감점액이 {won:g}입니다 — 감점이면 맞은 감점 규칙의 감점액을 더한 0보다 큰 수를 냅니다'
    if verdict != '감점' and won != 0:
        return f'{at} 판정이 {verdict}인데 감점액이 {won:g}입니다 — 감점이 아니면 감점액은 0입니다'
    names, sources = result['맞은_규칙'], result['근거_문장']
    if not isinstance(names, (list, tuple)) or not isinstance(sources, (list, tuple)):
        return f'{at} 맞은_규칙 · 근거_문장이 목록이 아닙니다 — 맞은 규칙마다 한 칸씩 목록으로 냅니다'
    if len(names) != len(sources):
        return f'{at} 맞은 규칙이 {len(names)}개인데 근거 문장이 {len(sources)}개입니다 — 맞은 규칙마다 그 규칙의 근거 문장을 같은 차례로 냅니다'
    return ''


def facts_for(sop, card, case, forecast):
    """판단 기능에 넘길 입력 값 — 모르는 값(빈 칸 · 계산하지 못한 예상 유온)은 넣지 않는다."""
    facts = {'조치': sop, '운전_모드': case['운전_모드'], '조치_종류': card.get('조치_종류'), '팬100_연속_시간': case['팬100_연속_시간'],
             '예상_유온': forecast.get(sop)}
    return {k: v for k, v in facts.items() if v not in (None, '')}


def number_text(q):
    return f'{q:,.0f}' if float(q) == int(q) else f'{q:,.1f}'


def amount_text(q, calc):      # 계산이 센 양 — 개 · 원 · 시간은 수에 붙여(267개), ℃ · %는 띄어(6.5 ℃) 쓴다
    unit = M.unit(calc)
    return f'{number_text(q)}{"" if unit in ("개", "원", "시간") else " "}{unit}'


def rule_said(names, rules):
    """판단 기능이 낸 맞은 규칙(「지금 해도 되나 1」처럼) → 그 규칙의 조건과 판정을 읽은 말 목록. 결정표에서 찾지 못한 이름은 적힌 글 그대로 둔다."""
    flat = lambda text: re.sub(r'\s+|규칙|#|번', '', str(text))
    words = {flat(f"{r['결정']} {r['규칙']}"): T.rule_words(r) for r in rules}
    names = names if isinstance(names, (list, tuple)) else [names]
    return [words.get(flat(n), str(n)) for n in names if str(n).strip()]


def rules_cell(result, rules, sources=True):
    """맞은 규칙 칸 — 규칙마다 그 조건과 판정을 읽은 말(sources면 그 아래 근거 문장). 맞은 규칙이 없거나 판정할 수 없음이면 판단 기능이 적은 까닭을 붙인다.
    판정할 수 없음은 맞은 규칙이 있어도(원격 자동이라 규칙 1은 맞았지만 예상 유온을 모름) 무엇을 몰랐는지가 답이라 까닭이 보여야 한다."""
    said = rule_said(result['맞은_규칙'], rules)
    reason = str(result.get('까닭') or '').strip()
    return {'rules': [(words, str(src) if sources else '') for words, src in zip(said, result['근거_문장'])],
            'reason': reason if reason and (not said or result['판정'] == '판정할 수 없음') else ''}


def unset_said(sop, cards):
    """조치별 설정 표에 줄이 없는 조치 — 무엇을 어디에 채우면 되는지."""
    return (f'{sop} {cards[sop].get("이름", "")}의 줄이 {T.short(FC.SETTINGS)}에 없습니다 — 그 조치 때 팬 속도와 펌프 부하를 얼마로 두고 설비를 세우는지 매뉴얼에서 찾아 '
            '한 줄 더하면 예상 유온과 잃는 돈을 계산합니다.')


def verdict_text(result):
    return result['판정'] + (f' {result["감점액"]:,.0f}원' if result['판정'] == '감점' else '')


def show(overrides=None, folder=None):
    """경보 상황 하나로 후보를 고르고 판정한 뒤 남은 후보를 견준다 — folder는 경보 상황과 업무 값이 든 폴더(없으면 data/)."""
    case = case_of(folder)
    tables, problems, read_notes, cards, decisions, rules = criteria()
    if problems:
        return not_loaded(problems, read_notes)
    forecast, now = FC.forecast(case)
    blocks = []
    facts = [('설비', case['설비코드']), ('경보', case['경보']), ('진단된 원인', case['진단된_원인']), ('운전 모드', case['운전_모드']),
             ('팬', f'{case["지금_설정"]["팬_속도"]} %({case["팬100_연속_시간"]}시간째)'), ('부하', f'{case["지금_설정"]["펌프_부하"]} %'),
             ('유온', f'{case["유온"]} ℃({case["유온_변화"]})'), ('지금 설정 그대로면', f'평형 유온 {now} ℃')]
    blocks.append(block('lead', tone='info', text='경보 상황', facts=facts))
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
        blocks.append(block('lead', tone='stop', text='후보가 없어요 — SOP에서 이 경보에 맞는 조치를 찾지 못했습니다',
                            sub=left_out or '적어 둔 SOP가 없습니다'))
        return blocks
    rows, results = [], {}
    for sop, why in picked:
        result, note = call_judge(sop, facts_for(sop, cards[sop], case, forecast), decisions, rules)
        if note:
            blocks.append(block('lead', tone='stop', text='판단 기능을 아직 쓸 수 없어요', sub=note))
            return blocks
        results[sop] = result
        rows.append([{'sop': sop, 'name': cards[sop].get('이름', '')}, why, f'{forecast[sop]} ℃' if sop in forecast else '모름', {'verdict': verdict_text(result)},
                     rules_cell(result, rules)])
    blocks.append(block('heading', text='후보마다 판정'))
    blocks.append(block('table', columns=['조치', '후보로 고른 까닭', '예상 유온', '판정', '맞은 규칙 — 근거 문장'], rows=rows,
                        note=['예상 유온은 그 조치의 설정을 그대로 두면 닿는 평형 유온입니다(설비 모델의 계산).']
                             + [f'예상 유온이 모름인 조치: {unset_said(sop, cards)}' for sop, _ in picked if sop not in forecast]
                             + ([f'후보에서 뺀 SOP: {left_out}'] if left_out else [])))
    blocks += compare(case, cards, results, forecast, overrides or {}, folder)
    return blocks


WON = re.compile(r'\s*원\s*(/\s*\S+)?\s*$')     # 환산값 끝의 「원」 · 「원/개」


def won_value(text, values):
    """환산값 글 → (수 또는 None, 읽은 꼴을 알릴 말, 계산식 글, 계산하지 못한 까닭). 비었으면 (None, '', '', '').
    수가 아니면 업무 값 이름으로 쓴 계산식으로 읽어 그 경보의 업무 값으로 계산한다(money.rate)."""
    raw = str(text).strip()
    if not raw:
        return None, '', '', ''
    bare = WON.sub('', raw)
    value = T.number(bare)
    if value is not None:
        said = '' if T.number(raw) == value else f'환산값 「{raw}」 → {number_text(value)}원으로 읽었습니다'
        return value, said, '', ''
    spaced = [key for key in sorted(values, key=len, reverse=True) if '_' in key and key.replace('_', ' ') in bare]
    for key in spaced:      # 칸 이름을 밑줄 대신 빈칸으로 적은 계산식 — 같은 항목으로 읽고 알린다
        bare = bare.replace(key.replace('_', ' '), key)
    said = f'환산값의 {", ".join("「" + k.replace("_", " ") + "」" for k in spaced)}{T.josa(spaced[-1], "을를")} 업무 값의 항목 이름으로 읽었습니다' if spaced else ''
    try:
        return round(M.rate(bare, values)), said, bare.strip(), ''      # 계산식은 원 단위로 — 화면의 환산값과 손으로 한 계산이 같은 수가 되게
    except ValueError as why:
        return None, '', '', str(why)


def compare(case, cards, results, forecast, overrides, folder=None):
    """남은 후보(허용 · 감점)를 compare_measures.csv의 성과로 견준다. 표가 비어 있으면 아무것도 보이지 않는다(--set을 주었으면 쓸 곳이 없다고 알린다)."""
    path = T.FEATURES / 'compare_measures.csv'
    rows = T.read(path, MEASURE_COLS)
    if not rows:
        if overrides:
            return [block('heading', text='남은 후보를 원으로 견주기'),
                    block('problems', title='견줄 성과 표에서 셀 수 없는 줄',
                          items=[(T.short(path), '견줄 성과 표가 비어 있어 --set으로 준 값을 쓸 곳이 없습니다 — 견줄 성과를 먼저 적습니다')])]
        return []
    values = business_of(folder)
    rows, problems = T.unreadable(rows, T.short(path))      # 칸 수가 맞지 않아 읽지 못한 줄 — 짐작한 값으로 견주지 않는다
    notes, money, other, counted = [], [], [], {}
    for line, r in rows:
        at = f'{T.short(path)}:{line}'
        if r['계산'] not in M.CALCS:
            problems.append((at, f'계산 「{r["계산"]}」{T.josa(r["계산"], "을를")} 모릅니다 — 이 코드가 할 줄 아는 계산: {", ".join(M.CALCS)}'))
            continue
        if r['계산'] in counted:      # 같은 양을 두 줄로 세면 그 손해를 후보마다 두 번 더한다
            problems.append((at, f'계산 「{r["계산"]}」{T.josa(r["계산"], "이가")} {counted[r["계산"]]}에도 있습니다 — 같은 계산은 한 줄로 셉니다'))
            continue
        counted[r['계산']] = at
        given = overrides.get(r['계산'], r['환산값'])
        value, said, formula, why = won_value(given, values)
        if str(given).strip() == '':
            other.append(r)
        elif value is None:
            problems.append((at, f'환산값 「{given}」{T.josa(given, "을를")} 계산하지 못했습니다 — {why}. 환산값 칸에는 그 계산이 세는 것 1단위에 몇 원인지 수나 업무 값 이름으로 쓴 계산식을 적고, 원으로 바꾸지 않을 성과면 비워 둡니다'))
        elif value < 0:
            problems.append((at, f'환산값이 {value:,.0f}원입니다 — 환산값은 1단위가 몇 원어치인지라 0보다 작을 수 없습니다. 잃는 것인지 얻는 것인지는 계산이 정합니다'))
        else:
            if said:
                notes.append((at, said))
            money.append(dict(r, 환산값=value, 환산식=formula))
    unknown = sorted(set(overrides) - {r['계산'] for _, r in rows})
    problems += [('python run.py --set', f'「{k}」{T.josa(k, "은는")} compare_measures.csv의 계산 칸에 없습니다') for k in unknown]
    out = [block('heading', text='남은 후보를 원으로 견주기')]
    if problems:      # 셀 수 없는 줄을 빼고 견주면 순위가 틀린 채 선다 — 견주지 않고 그 자리를 보인다
        return out + [block('lead', tone='stop', text=f'견줄 성과 표에 셀 수 없는 줄이 {len(problems)}곳 있어 견주지 않았어요', sub='아래 자리를 고친 뒤 다시 실행합니다'),
                      block('problems', title='견줄 성과 표에서 셀 수 없는 줄', items=problems)]
    if notes:
        out.append(block('notes', items=notes))
    left = [sop for sop, r in results.items() if r['판정'] in ('허용', '감점')]
    if not left:
        return out + [block('lead', tone='warn', text='남은 후보가 없어요 — 후보가 모두 제외되었거나 판정할 수 없습니다')]
    settings = FC.settings()
    unset = [sop for sop in left if sop not in settings]
    if unset:      # 설정을 모르면 예상 유온도 못 만든 개수도 계산할 수 없다 — 그 후보를 빼고 견주면 순위가 틀린 채 선다
        return out + [block('lead', tone='stop', text=f'설정을 모르는 조치가 {len(unset)}개 있어 견주지 않았어요', sub='아래 자리를 채운 뒤 다시 실행합니다'),
                      block('problems', title='조치별 설정 표에 없는 조치',
                            items=[(T.short(FC.SETTINGS), f'{unset_said(sop, cards)} 아직 정해지지 않은 조치면 SOP에서 빼고 견줍니다.') for sop in unset])]
    if any(r['계산'] == '인터록_여유' for r in money + other):
        try:
            M.interlock(case['설비코드'])
        except ValueError as why:
            raise T.Stop(str(why)) from None
    detail, items = [], []
    for sop in left:
        parts = []
        for r in money:
            qty = M.amount(r['계산'], sop, case, settings, values, forecast)
            sign = 1 if M.loss(r['계산']) else -1
            parts.append(sign * qty * r['환산값'])
            detail.append([sop, r['성과'], amount_text(qty, r['계산']), f'{number_text(r["환산값"])}원' + (f'({r["환산식"]})' if r['환산식'] else ''),
                           f'{sign * qty * r["환산값"]:,.0f}원' + ('' if sign > 0 else ' (얻는 것이라 뺌)')])
        penalty = results[sop]['감점액']
        parts.append(penalty)
        if penalty:      # 감점이 없는 후보는 0원 줄을 늘어놓지 않는다
            detail.append([sop, '감점(판단 규칙)', '', '', f'{penalty:,.0f}원'])
        flags = [f'{r["성과"]} {amount_text(M.amount(r["계산"], sop, case, settings, values, forecast), r["계산"])}' for r in other]
        warnings = []
        if forecast[sop] >= case['경보_기준_유온']:      # 그 경보의 기준값(경보 상황 자료) — 조치 뒤에도 그 위면 경보가 풀리지 않는다(매뉴얼 8.6)
            warnings.append(f'예상 유온 {forecast[sop]} ℃ — 경보 해제에 실패할 수 있다')
        items.append(dict(name=f'{sop} {cards[sop].get("이름", "")}', values=parts, flags=flags, warnings=warnings))
    items.sort(key=lambda i: sum(i['values']))
    tried = ' · '.join(f'{k}={v}' for k, v in overrides.items())
    gains = [r['성과'] for r in money if not M.loss(r['계산'])]
    out.append(block('bars', title='잃는 돈이 적은 차례' + (f' (가정값: {tried})' if tried else ''),
                     parts=[r['성과'] for r in money] + ['감점'], items=items,
                     note='막대는 후보마다 잃는 돈이고, 짧을수록 위에 옵니다. 노란 표시는 원으로 바꾸지 않고 따로 보는 성과, 빨간 표시는 그 조치 뒤에도 남는 걱정거리입니다.'
                          + (f' {", ".join(gains)}은 클수록 좋은 성과라 원으로 바꾼 만큼 잃는 돈에서 뺐습니다.' if gains else '')))
    out.append(block('table', title='계산 내역', columns=['조치', '성과', '양', '환산값', '원'], rows=detail))
    return out


def test(overrides=None):
    """답안지(expected_cases.csv)의 상황마다 판단 기능의 답을 내고, 먼저 적은 판정(감점이면 감점액까지)과 같은지 보인다."""
    tables, problems, read_notes, cards, decisions, rules = criteria()
    if problems:
        return not_loaded(problems, read_notes)
    cases = tables['expected_cases.csv']
    if not cases:
        return [block('lead', tone='stop', text='답안지에 적은 상황이 없어요', sub='app/features/expected_cases.csv에 상황을 적은 뒤 다시 실행합니다')]
    blocks = [block('notes', items=read_notes)] if read_notes else []
    hot = any(c['_t'] is not None for _, c in cases)
    rows, same = [], 0
    for _, c in cases:
        sop = c['_sop']
        expect = c['판정'] + (f' {c["_won"]:,.0f}원' if c['판정'] == '감점' else '')
        shown = [c['상황'], {'sop': sop, 'name': ''}] + ([c['예상_유온'] or '모름'] if hot else [])      # 상황 글이 조치를 이미 말해 이름은 되풀이하지 않는다
        if sop not in cards:
            rows.append(shown + ['SOP에 없는 조치', {'same': False, 'text': f'✗ 답안지는 {expect}'}, ''])
            continue
        facts = {'조치': sop, '운전_모드': c['운전_모드'], '조치_종류': cards[sop].get('조치_종류'), '팬100_연속_시간': c['_h'], '예상_유온': c['_t']}
        result, note = call_judge(sop, {k: v for k, v in facts.items() if v not in (None, '')}, decisions, rules)
        if note:
            return blocks + [block('lead', tone='stop', text='판단 기능을 아직 쓸 수 없어요', sub=note)]
        hit = result['판정'] == c['판정'] and (c['판정'] != '감점' or abs(result['감점액'] - c['_won']) < 0.5)
        same += hit
        rows.append(shown + [{'verdict': verdict_text(result)}, {'same': hit, 'text': '✓ 같음' if hit else f'✗ 답안지는 {expect}'}, rules_cell(result, rules, sources=False)])
    blocks.insert(0, block('lead', tone='ok' if same == len(rows) else 'warn', text=f'답안지 {len(rows)}줄 가운데 {same}줄이 판단 기능의 답과 같아요'))
    blocks.append(block('table', columns=['상황', '조치'] + (['예상 유온(℃)'] if hot else []) + ['판정', '답안지와', '맞은 규칙'], rows=rows))
    return blocks


COMMANDS = {'show': ('경보 상황', show), 'test': ('답안지로 채점', test)}
