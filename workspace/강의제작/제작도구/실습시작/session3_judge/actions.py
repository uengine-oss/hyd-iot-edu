"""판단 기능 만들기의 실행 — 경보 상황 하나로 후보를 고르고, 내가 만든 판정 기능(app/features/judge.py)을 부르고, 남은 후보를 원으로 견준다.
미리 만들어 둔 코드 — 고치지 않는다. 맞다 · 틀리다는 가르지 않고 나란히 보인다.

후보 고르기: 고장 유형이 경보 상황과 같은 SOP 가운데 완화 조치는 모두, 근본 조치는 없애는 원인이 진단된 원인과 같을 때만(SOP 표의 칸으로).
"""
import importlib
import json
import sys
import traceback

from app.utils import tables as T
from app.utils import forecast as FC
from app.utils import money as M

TITLE = '판단 기능 만들기'
RECOVERY = 55      # 매뉴얼 8.6 — 조치 뒤 예측 유온이 이 값 이상이면 경보 해제에 실패할 수 있다
MEASURE_COLS = ['성과', 'BSC_관점', '셈', '환산값', '단위', '까닭']


def block(kind, **values):
    return dict(kind=kind, **values)


def stopped(text, stop):
    return [block('lead', tone='stop', text=text, sub=str(stop))]


def case_of():
    return json.loads((T.DATA / 'alarm_case.json').read_text(encoding='utf-8-sig'))


def criteria():
    tables, problems, notes = T.load_criteria(T.FEATURES)
    cards = {sop: {slot: T.first(card, slot) for slot in card} for sop, card in T.sop_cards(tables['sop_table.csv']).items()}
    decisions = [r for _, r in tables['decisions.csv']]
    rules = [dict(r, tests=T.parse_condition(r['조건'])[0]) for _, r in tables['rules.csv']]
    return tables, problems, notes, cards, decisions, rules


def candidates(cards, case):
    out = []
    for sop, card in cards.items():
        if card.get('적용_대상') != case['고장_유형']:
            continue
        if card.get('완화_근본') == '완화':
            out.append((sop, '완화 조치'))
        elif card.get('완화_근본') == '근본' and card.get('없애는_원인') == case['진단된_원인']:
            out.append((sop, f'근본 조치 — 없애는 원인이 진단된 원인({case["진단된_원인"]})과 같다'))
    return out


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


def facts_for(sop, cards, case, forecast):
    facts = {'운전_모드': case['운전_모드'], '조치_종류': cards[sop].get('조치_종류'), '팬100_연속_시간': case['팬100_연속_시간']}
    if sop in forecast:
        facts['예상_유온'] = forecast[sop]
    return {k: v for k, v in facts.items() if v not in (None, '')}


def joined(xs):
    return ' / '.join(str(x) for x in xs) if isinstance(xs, (list, tuple)) else str(xs)


def show(overrides=None):
    case = case_of()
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
    picked = candidates(cards, case)
    rows, results, notes = [], {}, []
    for sop, why in picked:
        result, note = call_judge(sop, facts_for(sop, cards, case, forecast), decisions, rules)
        if note:
            notes.append(note)
            break
        results[sop] = result
        penalty = T.number(result['감점액']) or 0
        verdict = result['판정'] + (f' {penalty:,.0f}원' if penalty else '')
        cited = ' / '.join(f'{name} — {src}' for name, src in zip(result['맞은_규칙'], result['근거_문장'])) if isinstance(result['맞은_규칙'], list) else joined(result['맞은_규칙'])
        rows.append([f'{sop} {cards[sop].get("이름", "")}', why, f'{forecast.get(sop, "모름")} ℃', verdict, cited, result['까닭']])
    if notes:
        blocks.append(block('lead', tone='stop', text='판정 기능을 아직 쓸 수 없어요', sub=notes[0]))
        return blocks
    blocks.append(block('heading', text='후보마다 판정'))
    blocks.append(block('table', columns=['조치', '후보로 고른 까닭', '예상 유온', '판정', '맞은 규칙 — 근거 문장', '까닭'], rows=rows,
                        note='예상 유온은 그 조치의 설정을 그대로 두면 닿는 평형 유온입니다(설비 모델의 셈).'))
    blocks += compare(case, cards, results, forecast, overrides or {})
    return blocks


def compare(case, cards, results, forecast, overrides):
    """남은 후보(허용 · 감점)를 compare_measures.csv의 성과로 견준다. 표가 비어 있으면 아무것도 보이지 않는다."""
    path = T.FEATURES / 'compare_measures.csv'
    rows = T.read(path, MEASURE_COLS)
    if not rows:
        return []
    problems, money, other = [], [], []
    for line, r in rows:
        at = f'{T.short(path)}:{line}'
        if r['셈'] not in M.CALCS:
            problems.append((at, f'셈 「{r["셈"]}」{T.josa(r["셈"], "을를")} 모릅니다 — 이 코드가 셀 줄 아는 셈: {", ".join(M.CALCS)}'))
            continue
        value = overrides.get(r['셈'], r['환산값'])
        if str(value).strip() == '':
            other.append(r)
        elif T.number(value) is None:
            problems.append((at, f'환산값 칸에는 1단위에 몇 원인지 수를 적습니다(원으로 바꾸지 않을 성과면 비워 둡니다) — 지금 「{value}」'))
        else:
            money.append(dict(r, 환산값=T.number(value)))
    unknown = sorted(set(overrides) - {r['셈'] for _, r in rows})
    problems += [('python run.py --set', f'「{k}」{T.josa(k, "은는")} compare_measures.csv의 셈 칸에 없습니다') for k in unknown]
    out = [block('heading', text='남은 후보를 원으로 견주기')]
    if problems:
        return out + [block('problems', title='견줄 성과 표에서 셀 수 없는 줄', items=problems)]
    left = [sop for sop, r in results.items() if r['판정'] in ('허용', '감점')]
    if not left:
        return out + [block('lead', tone='warn', text='남은 후보가 없어요 — 모두 제외되었거나 판정할 수 없습니다')]
    values, settings = M.business(), FC.settings()
    detail, items = [], []
    for sop in left:
        parts = []
        for r in money:
            qty = M.amount(r['셈'], sop, case, settings, values, forecast)
            parts.append(qty * r['환산값'])
            detail.append([sop, r['성과'], f'{qty:,} {M.CALCS[r["셈"]]}', f'{r["환산값"]:,.0f}원', f'{qty * r["환산값"]:,.0f}원'])
        penalty = T.number(results[sop]['감점액']) or 0
        parts.append(penalty)
        detail.append([sop, '감점(판단 규칙)', '', '', f'{penalty:,.0f}원'])
        flags = [f'{r["성과"]} {M.amount(r["셈"], sop, case, settings, values, forecast)} {M.CALCS[r["셈"]]}' for r in other]
        if forecast.get(sop, 0) >= RECOVERY:
            flags.append(f'예상 유온 {forecast[sop]} ℃ — 경보 해제에 실패할 수 있다')
        items.append(dict(name=f'{sop} {cards[sop].get("이름", "")}', values=parts, flags=flags))
    items.sort(key=lambda i: sum(i['values']))
    tried = ' · '.join(f'{k}={v}' for k, v in overrides.items())
    out.append(block('bars', title='잃는 돈이 적은 차례' + (f' (가정값: {tried})' if tried else ''),
                     parts=[r['성과'] for r in money] + ['감점'], items=items,
                     note='막대는 후보마다 잃는 돈이고, 짧을수록 위에 옵니다. 노란 표시는 원으로 바꾸지 않고 따로 보는 것입니다.'))
    out.append(block('table', title='셈 내역', columns=['조치', '성과', '양', '환산값', '원'], rows=detail))
    return out


def test(overrides=None):
    """정답 상황(expected_cases.csv)마다 판정 기능의 답을 옆에 나란히 보인다."""
    tables, problems, read_notes, cards, decisions, rules = criteria()
    blocks = []
    if problems:
        blocks.append(block('problems', title='조치 기준 표에서 넣을 수 없는 줄', items=problems))
    if read_notes:
        blocks.append(block('notes', items=read_notes))
    rows = []
    for _, c in tables['expected_cases.csv']:
        sop = c['_sop']
        if sop not in cards or c['_h'] is None:
            rows.append([c['번호'], c['상황'], c['조치'], c['기대_판정'], 'SOP 표에 없는 조치' if sop not in cards else '시간을 읽지 못함', '', ''])
            continue
        facts = {'운전_모드': c['운전_모드'], '조치_종류': cards[sop].get('조치_종류'), '팬100_연속_시간': c['_h']}
        result, note = call_judge(sop, facts, decisions, rules)
        if note:
            return blocks + [block('lead', tone='stop', text='판정 기능을 아직 쓸 수 없어요', sub=note)]
        rows.append([c['번호'], c['상황'], c['조치'], c['기대_판정'], result['판정'], joined(result['맞은_규칙']), result['까닭']])
    blocks.append(block('lead', tone='info', text=f'정답 상황 {len(rows)}개 — 기대 판정과 판정 기능의 답을 나란히 봅니다'))
    blocks.append(block('table', columns=['번호', '상황', '조치', '기대 판정', '판정 기능의 답', '맞은 규칙', '까닭'], rows=rows))
    return blocks


COMMANDS = {'show': ('경보 상황 판정과 견주기', show), 'test': ('정답 상황으로 시험', test)}
