"""에이전트가 쓸 도구 — 함수 하나가 도구 하나다(설명 글은 모델이 읽고 고르는 설명, Args는 넣을 값). 「그래서 무엇을 하나」까지 넘기는 에이전트의 한 판."""
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

from app.utils import graph
from data.judge import decide

ROOT = Path(__file__).resolve().parents[2]
VALUES = ROOT / 'data/timeseries/values.csv'
STATUS = ROOT / 'data/plant/status.csv'
ORDERS = ROOT / 'data/business/orders.csv'
LIMITS = ROOT / 'app/features/value_limits.json'
ROW_LIMIT = 50
AMBIENT_TAG = 'TS4'          # 주변 온도 — 매뉴얼 HM-8.4의 「캐비닛 온도 TS4」


def _names():
    labels = graph.run('CALL db.labels() YIELD label RETURN label ORDER BY label', read_only=True)['rows']
    kinds = graph.run('CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType ORDER BY relationshipType', read_only=True)['rows']
    return [r[0] for r in labels], [r[0] for r in kinds]


def _rows(path):
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def _limits():
    """값을 쓸 기준(app/features/value_limits.json) → (good 품질 표시, 남아야 하는 좋은 값 개수). 비었으면 ValueError."""
    value = json.loads(LIMITS.read_text(encoding='utf-8'))
    good, least = value.get('good_quality'), value.get('min_good_values')
    if not isinstance(good, str) or not good or not isinstance(least, int) or least < 1:
        raise ValueError('app/features/value_limits.json에 good_quality(믿을 품질 표시)와 min_good_values(남아야 하는 좋은 값 개수)가 있어야 합니다.')
    return good, least


def run_graph_query(query: str) -> dict:
    """지식 그래프(설비 · 구성 요소 · 센서 · 고장 유형 · 원인 · 증상 · 증거 · 조치 방법과 그 단계)에 읽기 전용 Cypher 쿼리를 보내 결과 줄을 돌려준다.
    원인 후보, 원인마다 확인할 증거와 그 기준, 조치 방법의 단계, 센서가 달린 구성 요소처럼 그래프에 적힌 지식을 찾을 때 쓴다.
    그래프를 바꾸는 쿼리는 실행되지 않는다. 결과가 비었거나 쿼리가 틀리면 그래프에 있는 종류와 관계의 이름을 함께 돌려준다.

    Args:
        query: 보낼 Cypher 읽기 쿼리 한 문장. 노드 종류 · 관계 이름은 그래프에 있는 이름 그대로 쓴다.
    """
    try:
        result = graph.run(query, read_only=True)
    except graph.GraphError as e:
        text = str(e)
        if 'AccessMode' in text or 'read access mode' in text.lower():
            return {'error': '이 도구는 그래프를 읽기만 합니다 — 바꾸는 쿼리(CREATE · MERGE · SET · DELETE …)는 실행하지 않았습니다.'}
        labels, kinds = _names()
        return {'error': f'쿼리를 실행하지 못했습니다: {text}', 'hint': '아래 이름을 보고 쿼리를 고쳐 다시 보내세요.',
                'node_labels': labels, 'relationship_types': kinds}
    columns, rows = result['columns'], result['rows']
    if not rows:
        labels, kinds = _names()
        return {'columns': columns, 'rows': [], 'note': '결과가 비었습니다. 아래 이름을 보고 쿼리를 고쳐 보세요.',
                'node_labels': labels, 'relationship_types': kinds}
    out = {'columns': columns, 'rows': rows[:ROW_LIMIT], 'row_count': len(rows)}
    if len(rows) > ROW_LIMIT:
        out['truncated'] = f'{len(rows)}줄 가운데 앞 {ROW_LIMIT}줄만 돌려줍니다. 더 좁힌 쿼리로 다시 물으세요.'
    return out


def compare_evidence(asset: str, alarm_time: str, cause_id: str) -> dict:
    """설비 하나의 계측값 기록에서, 원인 후보 하나의 흔적이 있는지 견준다. 그 원인에 이어진 증거를 지식 그래프에서 모두 찾아, 증거마다 정해진 구간(경보 시각까지)의
    평균을 그 증거의 기준과 견주고, 원인 하나의 결과로 합쳐 돌려준다.
    결과는 증거가 모두 맞으면 '흔적이 있다', 하나라도 어긋나면 '흔적이 없다', 어긋난 것은 없는데 믿을 수 있는 값이 모자란 증거가 있으면 '확인하지 못했다'이다.
    증거마다 기준 · 평균 · 개수 · 뺀 값 · 남은 값의 개수와 마지막으로 잰 좋은 값의 시각을 함께 돌려준다. 기준 숫자는 지식 그래프에서 읽는다.

    Args:
        asset: 설비 코드(예: HYD-01).
        alarm_time: 경보 시각(예: 2026-11-03T02:14:00+09:00). 구간은 이 시각에서 끝난다.
        cause_id: 견줄 원인 후보의 id(그래프의 Cause 노드 id).
    """
    found = graph.run('MATCH (c:Cause {id: $id})-[:EVIDENCED_BY]->(e:Evidence) RETURN c.name, e.id, e.name, e.tag, e.windowSeconds, e.expect, e.threshold ORDER BY e.id',
                      {'id': cause_id}, read_only=True)['rows']
    if not found:
        return {'error': f'그래프에 id가 {cause_id}인 원인이 없거나, 그 원인에 이어진 증거가 없습니다. 고장 유형에서 CAUSES로 이어진 원인의 id를 찾아 넣으세요.'}
    try:
        good, least = _limits()
    except ValueError as why:
        return {'error': str(why)}
    table = _rows(VALUES)
    assets = sorted({r['asset'] for r in table})
    if asset not in assets:
        return {'error': f'계측값 기록에 설비 {asset}이 없습니다.', 'assets': assets}
    try:
        end = datetime.fromisoformat(alarm_time)
    except ValueError:
        return {'error': f'경보 시각 {alarm_time}을 읽지 못했습니다. 2026-11-03T02:14:00+09:00 꼴로 넣으세요.'}
    # 태그가 무엇을 재는지(이름 · 단위)도 그래프에서 읽어 같이 돌려준다 — 결과를 읽는 사람과 코드가 CE 같은 기호로 이름을 찾아다니지 않게
    seen = graph.run('MATCH (s:Sensor)-[:OBSERVES]->(q:Quantity) WHERE s.id STARTS WITH $asset RETURN s.tag, q.name, s.unit', {'asset': asset + ':'}, read_only=True)['rows']
    measures = {tag: (what, unit) for tag, what, unit in seen}
    checks = []
    for _, evidence_id, name, tag, window, expect, threshold in found:
        start = end - timedelta(seconds=window)
        mine = [r for r in table if r['asset'] == asset and r['tag'] == tag and datetime.fromisoformat(r['measured_at']) <= end]
        picked = [r for r in mine if start <= datetime.fromisoformat(r['measured_at'])]
        kept = [r for r in picked if r['quality'] == good]
        last_good = max((r['measured_at'] for r in mine if r['quality'] == good), default=None)
        what, unit = measures.get(tag, (None, None))
        one = {'evidence': evidence_id, 'name': name, 'tag': tag, 'measures': what, 'unit': unit, 'window_seconds': window, 'expect': expect, 'threshold': threshold,
               'from': start.isoformat(), 'to': end.isoformat(), 'count': len(picked), 'removed_not_good': len(picked) - len(kept),
               'kept_good': len(kept), 'min_good_values': least, 'last_good_measured_at': last_good}
        if len(kept) < least:
            checks.append({**one, 'average': None, 'result': '확인하지 못함',
                           'why': f'구간에 든 값 {len(picked)}개 가운데 품질이 {good}인 값이 {len(kept)}개라 기준({least}개 이상)보다 적다'})
            continue
        average = round(sum(float(r['value']) for r in kept) / len(kept), 2)
        hit = {'lt': average < threshold, 'lte': average <= threshold, 'gt': average > threshold, 'gte': average >= threshold}[expect]
        checks.append({**one, 'average': average, 'result': '맞음' if hit else '어긋남'})
    results = [c['result'] for c in checks]
    result = '흔적이 없다' if '어긋남' in results else '확인하지 못했다' if '확인하지 못함' in results else '흔적이 있다'
    return {'cause': cause_id, 'name': found[0][0], 'result': result, 'evidence': checks}


def _hours(later, earlier):
    return round((later - earlier).total_seconds() / 3600, 2)


def _open_orders(asset, at):
    """그 시각에 남아 있던 생산 오더 — 그 시각에 이미 확정돼 있고 납기가 아직 오지 않은 것, 계획 시작 차례로. (파일 줄, 줄) 목록."""
    out = []
    for line, r in enumerate(_rows(ORDERS), 2):
        if r['asset'] == asset and datetime.fromisoformat(r['released_at']) <= at < datetime.fromisoformat(r['due_at']):
            out.append((line, r))
    return sorted(out, key=lambda x: x[1]['planned_start'])


def judge_actions(asset: str, alarm_time: str) -> dict:
    """당장 할 수 있는 조치(그 설비의 고장 유형을 즉시 완화하는 조치 방법)마다 지금 해도 되는지와, 해도 되는 조치들 가운데 무엇이 나은지(순위)를
    3회차에 만든 판단 기능에 맡겨 받아 온다. 판단에 넣을 입력 데이터(후보와 그 조치 종류 · 운전 모드 · 팬 100 % 연속 시간 · 지금 설정 · 쿨러 상태 · 주변 온도 ·
    시간당 생산량 · 납기까지 남은 시간)은 이 도구가 그 시각의 자료에서 모아 넣고, 판정과 순위는 판단 기능이 낸 그대로 돌려준다. 입력 데이터마다 어느 자료의 어느 시각 값인지도 함께 돌려준다.
    못 모은 입력 데이터가 있으면 판단 기능을 부르지 않고 무엇을 못 모았는지 돌려준다. 이 도구는 설비를 움직이지 않는다 — 판정과 순위를 받아 오기만 한다.

    Args:
        asset: 설비 코드(예: HYD-01).
        alarm_time: 경보 시각(예: 2026-11-24T02:10:00+09:00). 입력 데이터는 이 시각에 맞는 값을 모은다.
    """
    try:
        at = datetime.fromisoformat(alarm_time)
        good, _ = _limits()
    except ValueError as why:
        return {'error': f'{why} (경보 시각은 2026-11-24T02:10:00+09:00 꼴)'}
    facts, sources, missing = {'설비코드': asset}, {}, []

    found = graph.run('MATCH (a:Asset {id: $asset})-[:HAS_COMPONENT]->(:Component)<-[:OCCURS_IN]-(:FailureMode)-[:MITIGATED_BY]->(s:Skill) '
                       'RETURN DISTINCT s.id, s.name, s.actionType ORDER BY s.id', {'asset': asset}, read_only=True)['rows']
    if not found:
        missing.append('후보 — 그래프에 이 설비의 고장 유형을 즉시 완화하는 조치 방법(MITIGATED_BY)이 없다')
    elif any(kind in (None, '') for _, _, kind in found):
        missing.append('조치_종류 — 그래프의 조치 방법에 actionType이 비어 있다: ' + ', '.join(sid for sid, _, kind in found if kind in (None, '')))
    else:
        facts['후보'] = [{'조치': sid, '조치_종류': kind} for sid, _, kind in found]
        sources['후보'] = '지식 그래프 — 고장 유형 -MITIGATED_BY→ 조치 방법(Skill)의 id · actionType: ' + ', '.join(f'{sid} {name}' for sid, name, _ in found)

    status = [r for r in _rows(STATUS) if r['asset'] == asset and datetime.fromisoformat(r['recorded_at']) <= at]
    if not status:
        missing.append('운전_모드 · 팬100_연속_시간 · 지금_설정 · 쿨러_상태 — 설비 상태 기록에 그 시각까지의 줄이 없다')
    else:
        s = max(status, key=lambda r: r['recorded_at'])
        facts |= {'운전_모드': s['operating_mode'], '팬100_연속_시간': float(s['fan_full_speed_hours']),
                  '지금_설정': {'팬_속도': float(s['fan_speed_pct']), '펌프_부하': float(s['pump_load_pct'])}, '쿨러_상태': float(s['cooler_health'])}
        sources['운전_모드 · 팬100_연속_시간 · 지금_설정 · 쿨러_상태'] = f'설비 상태 기록(data/plant/status.csv) {s["recorded_at"]} 줄'

    ambient = [r for r in _rows(VALUES) if r['asset'] == asset and r['tag'] == AMBIENT_TAG and r['quality'] == good
               and datetime.fromisoformat(r['measured_at']) <= at]
    if not ambient:
        missing.append(f'주변_온도 — 계측값 기록에 그 시각까지 품질이 {good}인 {AMBIENT_TAG} 값이 없다')
    else:
        a = max(ambient, key=lambda r: r['measured_at'])
        facts['주변_온도'] = float(a['value'])
        sources['주변_온도'] = f'계측값 기록(data/timeseries/values.csv) {AMBIENT_TAG} {a["measured_at"]}에 잰 값'

    running = [(line, r) for line, r in _open_orders(asset, at) if datetime.fromisoformat(r['planned_start']) <= at]
    if not running:
        missing.append('시간당_생산량 · 납기까지_시간 — 납기 기록에 그 시각에 돌고 있던 생산 오더가 없다')
    else:
        line, o = running[0]
        facts |= {'시간당_생산량': float(o['rate_per_h']), '납기까지_시간': _hours(datetime.fromisoformat(o['due_at']), at)}
        sources['시간당_생산량 · 납기까지_시간'] = f'납기 기록(data/business/orders.csv) {line}줄 {o["order_id"]} — 납기 {o["due_at"]}'

    if missing:
        return {'판단_기능을_부르지_않음': '판단에 넣을 입력 데이터를 다 모으지 못했다', '못_모은_입력_데이터': missing, '모은_입력_데이터': facts, '입력_데이터를_읽은_곳': sources}
    try:
        answer = decide.decide(facts)
    except decide.CannotDecide as why:
        return {'error': f'판단 기능이 판단하지 않았다 — {why}', '넣은_입력_데이터': facts, '입력_데이터를_읽은_곳': sources}
    return {'판단_기능이_낸_것': answer, '넣은_입력_데이터': facts, '입력_데이터를_읽은_곳': sources}


def read_deadlines(asset: str, alarm_time: str) -> dict:
    """납기 기록(생산 관리에서 뽑은 생산 오더)에서, 그 설비에 그 시각 남아 있던 생산 오더와 그 시각부터 납기까지 남은 시간을 돌려준다.
    남아 있던 오더는 그 시각에 이미 확정돼 있고 납기가 아직 오지 않은 오더다(그 시각에 돌고 있던 오더와 그 뒤에 잡힌 오더). 남은 오더가 없으면 없다고 돌려준다.

    Args:
        asset: 설비 코드(예: HYD-01).
        alarm_time: 경보 시각(예: 2026-11-24T02:10:00+09:00). 남은 시간은 이 시각부터 센다.
    """
    try:
        at = datetime.fromisoformat(alarm_time)
    except ValueError:
        return {'error': f'경보 시각 {alarm_time}을 읽지 못했습니다. 2026-11-24T02:10:00+09:00 꼴로 넣으세요.'}
    orders = _open_orders(asset, at)
    if not orders:
        return {'asset': asset, 'at': alarm_time, 'orders': [], 'note': f'{alarm_time}에 {asset}에 남아 있던 생산 오더가 없습니다.'}
    return {'asset': asset, 'at': alarm_time, 'source': 'data/business/orders.csv',
            'orders': [{'order_id': o['order_id'], 'item': o['item'], 'customer': o['customer'], 'quantity': int(o['quantity']),
                        'planned_start': o['planned_start'], 'due_at': o['due_at'],
                        'running': datetime.fromisoformat(o['planned_start']) <= at,
                        'hours_to_due': _hours(datetime.fromisoformat(o['due_at']), at), 'line': line} for line, o in orders]}
