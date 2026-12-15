"""에이전트가 쓸 도구 — 함수 하나가 도구 하나다(설명 글은 LLM이 읽고 고르는 설명, Args는 넣을 값). 원인 후보를 좁히는 에이전트의 완성본 한 판."""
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


def compare_evidence(asset: str, alarm_time: str, evidence_id: str) -> dict:
    """설비 하나의 계측값 기록에서, 증거 하나가 정한 구간(경보 시각까지)의 값을 모아 평균을 내고 그 증거의 기준과 견준다.
    견준 결과는 '흔적이 있다' · '흔적이 없다' · 그 구간에 잰 값이 하나도 없으면 '확인하지 못했다' 가운데 하나다.
    기준 숫자는 지식 그래프의 그 증거에서 읽는다. 기준 · 평균 · 모인 개수 · 마지막으로 잰 시각을 함께 돌려준다.

    Args:
        asset: 설비 번호(예: HYD-01).
        alarm_time: 경보 시각(예: 2026-11-03T02:14:00+09:00). 구간은 이 시각에서 끝난다.
        evidence_id: 견줄 증거의 id(그래프의 Evidence 노드 id).
    """
    rows = graph.run('MATCH (e:Evidence {id: $id}) RETURN e.tag, e.windowSeconds, e.expect, e.threshold, e.name', {'id': evidence_id}, read_only=True)['rows']
    if not rows:
        return {'error': f'그래프에 id가 {evidence_id}인 증거가 없습니다. 원인에서 EVIDENCED_BY로 이어진 증거의 id를 찾아 넣으세요.'}
    tag, window, expect, threshold, name = rows[0]
    with open(VALUES, encoding='utf-8') as f:
        table = list(csv.DictReader(f))
    assets = sorted({r['asset'] for r in table})
    if asset not in assets:
        return {'error': f'계측값 기록에 설비 {asset}이 없습니다.', 'assets': assets}
    tags = sorted({r['tag'] for r in table if r['asset'] == asset})
    if tag not in tags:
        return {'error': f'{asset}의 계측값 기록에 {tag} 값이 없습니다.', 'tags': tags}
    try:
        end = datetime.fromisoformat(alarm_time)
    except ValueError:
        return {'error': f'경보 시각 {alarm_time}을 읽지 못했습니다. 2026-11-03T02:14:00+09:00 꼴로 넣으세요.'}
    start = end - timedelta(seconds=window)
    picked = [r for r in table if r['asset'] == asset and r['tag'] == tag and start <= datetime.fromisoformat(r['measured_at']) <= end]
    base = {'evidence': evidence_id, 'name': name, 'tag': tag, 'window_seconds': window, 'expect': expect, 'threshold': threshold,
            'from': start.isoformat(), 'to': end.isoformat(), 'count': len(picked)}
    if not picked:
        return {**base, 'average': None, 'last_measured_at': None, 'result': '확인하지 못했다'}
    average = round(sum(float(r['value']) for r in picked) / len(picked), 2)
    hit = {'lt': average < threshold, 'gt': average > threshold, 'gte': average >= threshold}[expect]
    return {**base, 'average': average, 'last_measured_at': max(r['measured_at'] for r in picked),
            'result': '흔적이 있다' if hit else '흔적이 없다'}
