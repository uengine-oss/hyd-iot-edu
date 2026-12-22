"""판단 기능 — 3회차에 만든 것. 경보 상황 하나를 넣으면 조치 후보마다 지금 해도 되는지(판정)를 결정표로 내고, 해도 되는 후보(허용 · 감점)는
견줄 성과 표대로 잃는 돈이 적은 차례로 줄 세운다. 미리 만들어 둔 코드 — 고치지 않는다. 같은 입력 데이터를 넣으면 누가 언제 돌려도 같은 답이 나온다.

    from data.judge import decide
    answer = decide.decide(situation)

판단에 넣을 입력 데이터(situation의 이름마다 — 하나라도 없거나 비면 판단하지 않고 무엇이 없는지 알리며 멈춘다)
- 설비코드: 판단할 설비(예: HYD-01)
- 후보: 서로 견줄 완화 조치 목록 — [{'조치': SOP 번호, '조치_종류': '원격 조치'}, …]. 완화 조치는 설비를 돌리면서 유온부터 낮추는 조치다. 핀 세척처럼 원인을 없애려고
  설비를 세우는 정비는 넣지 않는다 — 몇 시간 세우는지를 받지 않아 견줄 수 없으므로, 넣으면 판단하지 않고 멈춘다
- 운전_모드: 그 시각 설비의 운전 모드 — '원격 자동' · '원격 수동' · '현장 제어' 가운데 하나
- 팬100_연속_시간: 그 시각까지 팬을 100 %로 이어서 돌린 시간(h)
- 지금_설정: 그 시각의 설정 — {'팬_속도': %, '펌프_부하': %}
- 쿨러_상태: 그 시각의 쿨러 상태(1이 깨끗한 쿨러, 작을수록 기름을 덜 식힘)
- 주변_온도: 그 시각 쿨러 둘레 공기의 온도(℃) — 쿨러가 든 캐비닛의 온도(계측값 기록의 TS4 — 그 시각까지 잰 것 가운데 마지막 좋은 값 하나. 그 시각에 잰 값도 넣고, 평균을 내지 않는다)다. 예상 유온은 이 온도에서 출발해 계산한다
- 시간당_생산량: 지금 돌고 있는 생산 오더를 펌프 부하 90 %로 돌릴 때 한 시간에 만드는 개수
- 납기까지_시간: 그 시각부터 지금 돌고 있는 생산 오더의 납기까지 남은 시간(h). 부하를 줄이는 조치는 그 오더를 마칠 때까지 줄인 채 둔다고 보고,
  못 만드는 개수를 이 시간으로 센다

내는 것(dict)
- 후보마다_판정: 후보 하나에 [{'조치', '조치_종류', '예상_유온'(℃ — 팬과 펌프가 그 조치의 설정대로 움직인다고 보고 셈한, 그대로 두면 닿는 유온), '해도_되나'(판정을 말로 푼 것), '판정'(허용 · 제외 · 감점 · 판정할 수 없음),
  '감점액'(원), '맞은_규칙'(['결정 이름 규칙 번호', …]), '근거_문장'(맞은 규칙의 매뉴얼 문장), '까닭'}] — 판정은 judge.py가 낸 그대로다
- 1순위_조치: 순위 1인 조치. 순위를_세운_법: 그 순위가 무엇을 셈한 것인지 한 줄
- 순위: 허용 · 감점인 후보를 잃는 돈이 적은 차례로 — [{'순위', '조치', '판정', '잃는_돈'(원), '계산'([{'성과', '양', '환산값', '원'}, …] — 감점도 한 줄),
  '따로_볼_것'(원으로 바꾸지 않은 성과와, 예상 유온이 55 ℃ 이상이라 경보 해제에 실패할 수 있다는 표시)}]
- 해도_되는_조치_없음: 허용 · 감점인 후보가 하나도 없을 때만 — 그렇다는 한 줄(있으면 이 이름이 아예 없다)
- 지금_설정_그대로면: 아무 조치도 하지 않을 때 유온이 닿는 곳(℃)

판정은 judge.py, 예상 유온은 forecast.py, 원 환산의 산수는 money.py가 하고, 표는 이 폴더의 결정표(decisions.csv · rules.csv) · 견줄 성과 표(compare_measures.csv) ·
조치별 설정(action_settings.csv) · 센서 한계(sensors.csv)다. 견주는 차례는 3회차 판단 기능과 같다 — 원으로 바꾼 성과(잃는 것은 더하고 얻는 것은 뺀다)와 감점액을 더해
적은 차례로 세우고, 환산값이 빈 성과와 경보 해제 실패 표시는 순위에 넣지 않고 따로 보인다.
"""
from pathlib import Path
import re

from . import forecast as FC
from . import judge as J
from . import money as M
from . import tables as T

HERE = Path(__file__).resolve().parent
RECOVERY = 55      # 매뉴얼 8.6 — 조치 뒤 예측 유온이 이 값 이상이면 경보 해제에 실패할 수 있다(3회차 판단 기능과 같은 값)
MEASURE_COLS = ['성과', 'BSC_관점', '계산', '환산값', '까닭']
NEEDED = ('설비코드', '후보', '운전_모드', '팬100_연속_시간', '지금_설정', '쿨러_상태', '주변_온도', '시간당_생산량', '납기까지_시간')
WON = re.compile(r'\s*원\s*(/\s*\S+)?\s*$')


# 판정을 읽는 사람과 LLM이 「감점」을 「하면 안 된다」로 읽지 않게, 해도 되는지를 말로 함께 낸다(2026-12-17 리허설 — LLM이 감점인 1순위를 버리고 허용인 2순위를 추천했다)
MAY = {'허용': '해도 된다', '감점': '해도 된다 — 불리한 점은 감점으로 순위에 이미 셌다', '제외': '안 된다', '판정할 수 없음': '판정할 수 없다'}
ORDER = '해도 되는 조치(허용 · 감점)를 잃는 돈이 적은 차례로 세웠다. 감점한 돈도 이미 들어 있어, 판정이 감점이어도 순위는 그대로다.'


class CannotDecide(Exception):
    """판단에 넣을 입력 데이터나 이 폴더의 표가 모자라 판단하지 않았다 — 무엇이 모자란지 쉬운 말로."""


def _number(text):
    return f'{text:,.0f}' if float(text) == int(text) else f'{text:,.1f}'


def _check(situation):
    if not isinstance(situation, dict):
        raise CannotDecide('판단에 넣을 입력 데이터는 {이름: 값} 꼴이어야 합니다.')
    missing = [k for k in NEEDED if situation.get(k) in (None, '', [], {})]
    if missing:
        raise CannotDecide('판단에 넣을 입력 데이터가 없거나 비어 있어 판단하지 않았습니다: ' + ', '.join(missing))
    bad = [c for c in situation['후보'] if not isinstance(c, dict) or not c.get('조치') or not c.get('조치_종류')]
    if bad:
        raise CannotDecide(f'후보마다 조치(SOP 번호)와 조치_종류가 있어야 합니다 — {bad[:3]}')
    now = situation['지금_설정']
    if not isinstance(now, dict) or any(now.get(k) in (None, '') for k in ('팬_속도', '펌프_부하')):
        raise CannotDecide('지금_설정에는 팬_속도와 펌프_부하가 함께 있어야 합니다.')


def _rows(name):
    """이 폴더의 결정표 하나를 3회차 판단 기능이 읽던 법(tables.read)으로 읽는다. 칸이 밀려 읽지 못한 줄이 있으면
    그 줄로 판단하지 않고 자리와 까닭을 알리며 멈춘다(tables.unreadable)."""
    rows = T.read(HERE / name, T.COLUMNS[name], T.OPTIONAL.get(name, ()))
    rows, bad = T.unreadable(rows, T.short(HERE / name))
    if bad:
        raise CannotDecide(f'{name}에 읽지 못한 줄이 있어 판단하지 않았습니다:\n' + '\n'.join(f'{at} — {why}' for at, why in bad))
    return rows


def _tables():
    """결정표 둘 → judge.py에 넘길 꼴(judge.py 머리 「받는 것」 — 3회차 판단 기능과 같은 꼴): 결정 줄에는 읽은 Hit Policy(policy),
    규칙 줄에는 읽은 조건(tests)과 수로 읽은 감점액(감점 규칙이 아니면 0)."""
    problems, decisions, rules = [], [], []
    for line, r in _rows('decisions.csv'):
        policy = T.policy(r['여러_규칙이_맞을_때'])
        if not policy:
            problems.append(f'{T.short(HERE / "decisions.csv")}:{line} — 여러 규칙이 맞을 때 「{r["여러_규칙이_맞을_때"]}」를 Hit Policy로 읽지 못했습니다')
        decisions.append({k: r[k] for k in ('결정', '물음', '입력_데이터', '여러_규칙이_맞을_때')} | {'policy': policy})
    for line, r in _rows('rules.csv'):
        tests, said, _ = T.parse_condition(r['조건'])
        problems += [f'{T.short(HERE / "rules.csv")}:{line} — {x}' for x in said]
        won = T.won_of(r['감점액'])
        if won is None:
            problems.append(f'{T.short(HERE / "rules.csv")}:{line} — 감점액 「{r["감점액"]}」을 원 단위 수로 읽지 못했습니다')
        rules.append({k: r[k] for k in ('결정', '규칙', '조건', '판정', '근거_문장')} | {'tests': tests, '감점액': won or 0})
    if problems:
        raise CannotDecide('결정표를 읽지 못했습니다:\n' + '\n'.join(problems))
    return decisions, rules


def _verdict(sop, facts, decisions, rules):
    """judge.py 한 번 → 그 결과. judge.py 머리 「내는 것」의 꼴인지 본다(3회차 판단 기능과 같은 확인) — 꼴이 다른 값을 짐작으로 읽으면 감점이 0원이 되거나
    순위에서 빠져도 모른다."""
    result = J.judge(sop, dict(facts), decisions, rules)
    need = ['판정', '감점액', '맞은_규칙', '근거_문장', '까닭']
    if not isinstance(result, dict) or any(k not in result for k in need):
        raise CannotDecide(f'judge.py가 정해 둔 꼴({" · ".join(need)})로 답하지 않았습니다 — 받은 것: {result!r:.200}')
    verdict, won = result['판정'], result['감점액']
    if verdict not in T.ANSWERS:
        raise CannotDecide(f'judge.py가 {sop}의 판정을 「{verdict}」로 냈습니다 — 판정은 {" · ".join(T.ANSWERS)} 가운데 하나입니다')
    if isinstance(won, bool) or not isinstance(won, (int, float)) or (verdict == '감점') != (won > 0):
        raise CannotDecide(f'judge.py가 {sop}에 판정 {verdict} · 감점액 {won!r}를 냈습니다 — 감점이면 0보다 큰 원 단위 수, 아니면 0입니다')
    return result


def _rate(text, values):
    raw = str(text).strip()
    bare = WON.sub('', raw)
    value = T.number(bare)
    return value if value is not None else round(M.rate(bare, values))


def decide(situation):
    """경보 상황 하나 → 후보마다 판정과, 해도 되는 후보의 순위(머리 설명의 「내는 것」)."""
    _check(situation)
    decisions, rules = _tables()
    try:      # 수로 계산하는 값 — 「90」처럼 글로 와도 수로 읽고, 읽을 수 없으면 그 값을 짚어 멈춘다
        numbers = {k: float(situation[k]) for k in ('팬100_연속_시간', '쿨러_상태', '주변_온도', '시간당_생산량', '납기까지_시간')}
        now_set = {k: float(situation['지금_설정'][k]) for k in ('팬_속도', '펌프_부하')}
    except (TypeError, ValueError) as why:
        raise CannotDecide(f'수여야 하는 자리에 수가 아닌 값이 있습니다 — {why}')
    # 3회차 계산(forecast.py · money.py)이 받는 경보 상황의 꼴로 옮긴다. 3회차 계산의 「야간_정비까지_시간」 자리에 납기까지_시간을 넣는다(머리 설명의 납기까지_시간)
    case = {'설비코드': situation['설비코드'], '지금_설정': now_set, '쿨러_상태': numbers['쿨러_상태'], '주변_온도': numbers['주변_온도'],
            '야간_정비까지_시간': numbers['납기까지_시간']}
    values = {'시간당_생산량': numbers['시간당_생산량']}
    forecast, now = FC.forecast(case)
    judged = []
    for c in situation['후보']:
        sop = c['조치']
        facts = {'조치': sop, '운전_모드': situation['운전_모드'], '조치_종류': c['조치_종류'],
                 '팬100_연속_시간': numbers['팬100_연속_시간'], '예상_유온': forecast.get(sop)}
        facts = {k: v for k, v in facts.items() if v not in (None, '')}       # 모르는 값은 넣지 않는다 — judge.py가 「판정할 수 없음」으로 가른다
        verdict = _verdict(sop, facts, decisions, rules)
        judged.append({'조치': sop, '조치_종류': c['조치_종류'], '예상_유온': forecast.get(sop), '해도_되나': MAY[verdict['판정']]} | verdict)
    left = [j for j in judged if j['판정'] in ('허용', '감점')]
    if not left:
        return {'후보마다_판정': judged, '순위': [], '해도_되는_조치_없음': '해도 되는 조치가 없습니다 — 후보가 모두 제외되었거나 판정할 수 없습니다', '지금_설정_그대로면': now}
    settings = FC.settings()
    measures = T.read(HERE / 'compare_measures.csv', MEASURE_COLS)
    unknown = [f'{T.short(HERE / "compare_measures.csv")}:{line} — 계산 「{r["계산"]}」' for line, r in measures if r['계산'] not in M.CALCS]
    if unknown:
        raise CannotDecide('견줄 성과 표에 이 코드가 할 줄 모르는 계산이 있습니다: ' + ', '.join(unknown) + f' (할 줄 아는 계산: {", ".join(M.CALCS)})')
    ranked = []
    for j in left:
        sop, parts, flags = j['조치'], [], []
        if sop not in settings:
            raise CannotDecide(f'{sop}의 설정이 조치별 설정 표(action_settings.csv)에 없어 견줄 수 없습니다.')
        try:
            for _, r in measures:
                qty = M.amount(r['계산'], sop, case, settings, values, forecast)
                if not str(r['환산값']).strip():
                    flags.append(f'{r["성과"]} {_number(qty)} {M.unit(r["계산"])}')
                    continue
                rate = _rate(r['환산값'], values)
                sign = 1 if M.loss(r['계산']) else -1
                parts.append({'성과': r['성과'], '양': f'{_number(qty)} {M.unit(r["계산"])}', '환산값': rate, '원': round(sign * qty * rate)})
        except (KeyError, ValueError, TypeError, ZeroDivisionError) as why:
            raise CannotDecide(f'{sop}의 성과를 계산하지 못했습니다 — ' + (str(why) if isinstance(why, ValueError) else f'{type(why).__name__}: {why}'))
        penalty = j['감점액']
        parts.append({'성과': '감점(판단 규칙)', '양': '', '환산값': '', '원': round(penalty)})
        if forecast.get(sop, 0) >= RECOVERY:
            flags.append(f'예상 유온 {forecast[sop]} ℃ — 경보 해제에 실패할 수 있다')
        ranked.append({'조치': sop, '판정': j['판정'], '잃는_돈': sum(p['원'] for p in parts), '계산': parts, '따로_볼_것': flags})
    ranked.sort(key=lambda x: x['잃는_돈'])
    for i, r in enumerate(ranked, 1):
        r['순위'] = i
    return {'후보마다_판정': judged, '순위': [{'순위': r.pop('순위')} | r for r in ranked], '1순위_조치': ranked[0]['조치'], '순위를_세운_법': ORDER, '지금_설정_그대로면': now}
