"""에이전트가 쓸 도구 — 함수 하나가 도구 하나다(설명 글은 LLM이 읽고 고르는 설명, Args는 넣을 값). 원인 후보를 좁히는 에이전트의 도구 — 이 랩은 이 판에서 시작한다."""
import csv
from datetime import datetime, timedelta
from pathlib import Path

from app.utils import graph

ROOT = Path(__file__).resolve().parents[2]
VALUES = ROOT / 'data/timeseries/values.csv'
ROW_LIMIT = 50


def _names():
    labels = graph.run('CALL db.labels() YIELD label RETURN label ORDER BY label', read_only=True)['rows']
    kinds = graph.run('CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType ORDER BY relationshipType', read_only=True)['rows']
    return [r[0] for r in labels], [r[0] for r in kinds]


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
    결과는 증거가 모두 맞으면 '흔적이 있다', 하나라도 어긋나면 '흔적이 없다', 어긋난 것은 없는데 잰 값이 하나도 없는 증거가 있으면 '확인하지 못했다'이다.
    증거마다 기준 · 평균 · 개수 · 마지막으로 잰 시각을 함께 돌려준다. 기준 숫자는 지식 그래프에서 읽는다.

    Args:
        asset: 설비 코드(예: HYD-01).
        alarm_time: 경보 시각(예: 2026-11-03T02:14:00+09:00). 구간은 이 시각에서 끝난다.
        cause_id: 견줄 원인 후보의 id(그래프의 Cause 노드 id).
    """
    found = graph.run('MATCH (c:Cause {id: $id})-[:EVIDENCED_BY]->(e:Evidence) RETURN c.name, e.id, e.name, e.tag, e.windowSeconds, e.expect, e.threshold ORDER BY e.id',
                      {'id': cause_id}, read_only=True)['rows']
    if not found:
        return {'error': f'그래프에 id가 {cause_id}인 원인이 없거나, 그 원인에 이어진 증거가 없습니다. 고장 유형에서 CAUSES로 이어진 원인의 id를 찾아 넣으세요.'}
    with open(VALUES, encoding='utf-8') as f:
        table = list(csv.DictReader(f))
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
        picked = [r for r in table if r['asset'] == asset and r['tag'] == tag and start <= datetime.fromisoformat(r['measured_at']) <= end]
        what, unit = measures.get(tag, (None, None))
        one = {'evidence': evidence_id, 'name': name, 'tag': tag, 'measures': what, 'unit': unit, 'window_seconds': window, 'expect': expect, 'threshold': threshold, 'count': len(picked)}
        if not picked:
            checks.append({**one, 'average': None, 'last_measured_at': None, 'result': '확인하지 못함'})
            continue
        average = round(sum(float(r['value']) for r in picked) / len(picked), 2)
        hit = {'lt': average < threshold, 'lte': average <= threshold, 'gt': average > threshold, 'gte': average >= threshold}[expect]
        checks.append({**one, 'average': average, 'last_measured_at': max(r['measured_at'] for r in picked), 'result': '맞음' if hit else '어긋남'})
    results = [c['result'] for c in checks]
    result = '흔적이 없다' if '어긋남' in results else '확인하지 못했다' if '확인하지 못함' in results else '흔적이 있다'
    return {'cause': cause_id, 'name': found[0][0], 'result': result, 'evidence': checks}
