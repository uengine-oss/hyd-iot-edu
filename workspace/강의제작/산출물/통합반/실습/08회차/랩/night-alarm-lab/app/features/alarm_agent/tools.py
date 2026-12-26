"""조사 에이전트가 쓸 도구 — 함수 하나가 도구 하나다. 앞 회차까지 만든 도구가 밤마다의 자료를 읽게 넓힌 판이고, 밤새 잰 값을 구간으로 읽는 도구와 설정이 바뀐 기록을 읽는 도구를 더했다."""
import json
from datetime import datetime, timedelta

from app.utils import graph, nights

ROW_LIMIT, LEAST = 40, 3          # 쿼리 결과를 돌려줄 줄 수 · 평균을 내려면 있어야 하는 좋은 값의 개수


def run_graph_query(query: str) -> dict:
    """지식 그래프(설비 · 구성 요소 · 센서 · 이상 패턴 · 증상 · 고장 유형 · 원인 · 증거 · 조치 방법과 그 단계)에 읽기 전용 Cypher 쿼리를 보내 결과 줄을 돌려준다.
    경보 이름에서 증상과 고장 유형을, 고장 유형에서 원인 후보와 그 증거, 조치 방법을 찾을 때 쓴다. 결과가 비었거나 쿼리가 틀리면 그래프에 있는 종류와 관계의 이름을 함께 돌려준다.
    이어진 꼴: (AnomalyPattern {code})-[:DETECTS]->(Symptom)-[:INDICATES]->(FailureMode)<-[:CAUSES]-(Cause {id, name})-[:EVIDENCED_BY]->(Evidence {name, tag, rule}), (FailureMode)-[:OCCURS_IN]->(Component)<-[:HAS_COMPONENT]-(Asset {id}), (FailureMode)-[:MITIGATED_BY|REMEDIED_BY]->(Skill {id, name}). 경보 이름(예: PUMP_LEAKAGE)은 AnomalyPattern의 code, 설비 코드(예: HYD-07)는 Asset의 id다.

    Args:
        query: 보낼 Cypher 읽기 쿼리 한 문장. 노드 종류 · 관계 이름은 그래프에 있는 이름 그대로 쓴다.
    """
    def names():
        run = lambda q: [r[0] for r in graph.run(q, read_only=True)['rows']]
        return {'node_labels': run('CALL db.labels() YIELD label RETURN label ORDER BY label'),
                'relationship_types': run('CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType ORDER BY relationshipType')}
    try:
        got = graph.run(query, read_only=True)
    except graph.GraphError as e:
        return {'error': f'쿼리를 실행하지 못했습니다: {e}'} | names()
    if not got['rows']:
        return {'columns': got['columns'], 'rows': [], 'note': '결과가 비었습니다. 아래 이름을 보고 쿼리를 고쳐 보세요.'} | names()
    more = {'truncated': f'{len(got["rows"])}줄 가운데 앞 {ROW_LIMIT}줄만 돌려줍니다.'} if len(got['rows']) > ROW_LIMIT else {}
    return {'columns': got['columns'], 'rows': got['rows'][:ROW_LIMIT], 'row_count': len(got['rows'])} | more


def compare_evidence(asset: str, alarm_time: str, cause_id: str) -> dict:
    """설비 하나의 값 기록에서 원인 후보 하나의 흔적이 있는지 본다. 그 원인에 이어진 증거를 지식 그래프에서 모두 찾아, 증거마다 정해진 구간의 평균을 기준과 비교한다.
    증거가 모두 맞으면 '흔적이 있다', 하나라도 어긋나면 '흔적이 없다', 어긋난 것은 없는데 값이 없는 증거가 있으면 '확인하지 못했다'를 돌려준다.

    Args:
        asset: 설비 코드(예: HYD-16).
        alarm_time: 그 설비의 경보가 울린 시각(예: 2026-12-04T02:19:25+09:00). 구간은 이 시각에서 끝난다. 경보가 울린 시각이 아니면 받지 않는다.
        cause_id: 볼 원인 후보의 id(그래프의 Cause 노드 id).
    """
    found = graph.run('MATCH (c:Cause {id: $id})-[:EVIDENCED_BY]->(e:Evidence) RETURN c.name, e.name, e.tag, e.windowSeconds, e.expect, e.threshold, e.rule ORDER BY e.id',
                      {'id': cause_id}, read_only=True)['rows']
    if not found:
        return {'error': f'그래프에 id가 {cause_id}인 원인이 없거나 이어진 증거가 없습니다. 고장 유형에서 CAUSES로 이어진 원인의 id를 찾아 넣으세요.'}
    where = 'MATCH (c:Cause)-[:CAUSES]->(:FailureMode)-[:OCCURS_IN]->(:Component)<-[:HAS_COMPONENT]-(:Asset {id: $asset}) '
    if not graph.run(where + 'WHERE c.id = $id RETURN c.id LIMIT 1', {'asset': asset, 'id': cause_id}, read_only=True)['rows']:      # 같은 경보라도 공랭 설비와 수랭 설비는 달린 부품이 다르다
        can = graph.run(where + 'RETURN DISTINCT c.id, c.name ORDER BY c.id', {'asset': asset}, read_only=True)['rows']
        return {'error': f'{asset}에는 「{found[0][0]}」이 생길 부품이 달려 있지 않습니다. 이 설비에서 생길 수 있는 원인: ' + (' · '.join(f'{n}({i})' for i, n in can) or '그래프에 없음')}
    try:
        end, have = datetime.fromisoformat(nights.iso(alarm_time)), nights.tags(asset)
        rang = [datetime.fromisoformat(r['time']) for r in nights.alarms() if r['asset'] == asset]
    except nights.NightError as e:
        return {'error': str(e)}
    if all(abs(end - r) > timedelta(minutes=1) for r in rang):
        return {'error': f'{alarm_time}은 {asset}의 경보가 울린 시각이 아닙니다. 원인의 흔적은 경보가 울린 때의 값으로 봅니다 — 설비가 멈춘 뒤에는 값이 제자리로 돌아와 흔적이 사라집니다. '
                         + (f'이 설비의 경보 시각: {" · ".join(r.isoformat() for r in rang)}' if rang else '이 설비에는 이 밤에 울린 경보가 없습니다. 값의 움직임은 read_values로 봅니다.')}
    checks = []
    for _, name, tag, window, expect, limit, rule in found:
        start = end - timedelta(seconds=window)
        v = [x for _, x, q in nights.values(asset, tag, start.isoformat(), end.isoformat()) if q == 'good']
        one = {'evidence': name, 'rule': rule, 'tag': tag, 'from': start.isoformat(), 'to': end.isoformat(), 'count': len(v)}
        if len(v) < LEAST:
            why = f'이 설비의 값 기록에 {tag}가 없다(재지 않는 값)' if tag not in have else f'구간에 든 좋은 값이 {len(v)}개뿐이다'
            checks.append(one | {'average': None, 'result': '확인하지 못함', 'why': why})
            continue
        mean = sum(v) / len(v)
        hit = {'lt': mean < limit, 'lte': mean <= limit, 'gt': mean > limit, 'gte': mean >= limit}[expect]
        checks.append(one | {'average': round(mean, 2), 'result': '맞음' if hit else '어긋남'})
    got = [c['result'] for c in checks]
    return {'cause': cause_id, 'name': found[0][0], 'result': '흔적이 없다' if '어긋남' in got else '확인하지 못했다' if '확인하지 못함' in got else '흔적이 있다', 'evidence': checks}


def read_values(asset: str, tag: str, start: str, end: str) -> dict:
    """설비 하나의 센서 하나가 밤새 어떻게 움직였는지 읽는다. 구간을 여덟으로 나눠 평균과 가장 낮은 값 · 가장 높은 값을, 그리고 그 구간의 마지막에 잰 값을 돌려준다. 긴 구간의 평균은 그 끝에 잰 값과 다르니, 어느 때의 값을 알고 싶으면 그 때의 둘레를 짧게 읽는다. 값이 오르내린 모양이나 다른 설비와의 차이를 볼 때 쓴다.

    Args:
        asset: 설비 코드(예: HYD-09).
        tag: 센서 이름 하나(예: TS1). TS1은 유온, CE는 냉각 효율, VS1은 팬 진동, TS4는 캐비닛 온도, PS1은 토출 압력, FS1은 유량, FS2는 냉각수 유량이다.
        start: 구간의 처음 시각(예: 2026-12-04T01:00:00+09:00).
        end: 구간의 끝 시각.
    """
    try:
        got, have = nights.summary(asset, tag, start, end), nights.tags(asset)
    except nights.NightError as e:
        return {'error': str(e)}
    if tag not in have:
        return {'error': f'{asset}의 값 기록에 {tag}가 없습니다.', 'tags': sorted(have)}
    return {'asset': asset, 'tag': tag, 'parts': got, 'last': dict(zip(('measured_at', 'value'), [r for r in nights.values(asset, tag, start, end) if r[2] == 'good'][-1][:2]))} if got else {'asset': asset, 'tag': tag, 'parts': [], 'note': f'그 구간에 들어온 값이 없습니다. 마지막 값은 {have[tag][-1][0]}입니다.'}


def read_settings_log(asset: str) -> dict:
    """설비 하나의 가동 상태와 설정(팬 속도 · 펌프 부하)이 밤새 언제 어떻게 바뀌었는지 돌려준다. 운전원이 설정을 바꿨거나 설비가 스스로 멈춘 때를 볼 때 쓴다.

    Args:
        asset: 설비 코드(예: HYD-02).
    """
    mine = [r for r in nights.rows(nights.folder() / 'state.csv') if r['asset'] == asset]
    return {'asset': asset, 'changes': [{k: v for k, v in r.items() if k != 'asset' and v} for r in mine]} if mine else {'error': f'{asset}의 기록이 없습니다.'}


def read_deadlines(asset: str, alarm_time: str) -> dict:
    """설비 하나에서 그 시각에 돌고 있던 생산 오더와 납기까지 남은 시간을 돌려준다.

    Args:
        asset: 설비 코드(예: HYD-16).
        alarm_time: 경보 시각(예: 2026-12-04T02:19:25+09:00).
    """
    try:
        now = datetime.fromisoformat(nights.iso(alarm_time))
    except nights.NightError as e:
        return {'error': str(e)}
    got = [r for r in nights.rows(nights.ROOT / 'data/business/orders.csv') if r['asset'] == asset and datetime.fromisoformat(r['planned_start']) <= now < datetime.fromisoformat(r['due_at'])]
    return {'asset': asset, 'orders': [{k: r[k] for k in ('order_id', 'item', 'customer', 'quantity', 'due_at')} | {'hours_to_due': round((datetime.fromisoformat(r['due_at']) - now).total_seconds() / 3600, 1)} for r in got]}


def judge_actions(asset: str, alarm_time: str) -> dict:
    """쿨러 경보에서 설비를 세우지 않고 당장 할 수 있는 조치(팬 최대 운전 · 부하 낮추기)마다 해도 되는지와 순위를 앞 회차에 만든 판단 기능에 맡겨 받아 온다. 판정과 순위는 그대로 쓴다.
    넣은 시각의 설비 상태(설정 · 쿨러 상태 · 주변 온도)로 판단한다. 쿨러 경보가 아니면 쓰지 않는다. 이 도구는 설비를 움직이지 않는다.

    Args:
        asset: 설비 코드(예: HYD-02).
        alarm_time: 판단할 때의 시각 — 경보 시각이나 그 뒤의 시각(예: 2026-12-04T01:04:55+09:00).
    """
    from data.judge import decide, forecast
    try:
        now = nights.iso(alarm_time)
        if not any(a['asset'] == asset and a['pattern'] == 'COOLER_DEGRADATION' and a['time'] <= now for a in nights.alarms()):
            return {'error': f'{asset}에는 그때까지 울린 쿨러 경보가 없어 판단하지 않습니다. 이 기능은 쿨러 경보의 조치만 판단합니다. 다른 경보의 조치는 그래프의 조치 방법에서 고르세요.'}
        ambient = [r for r in nights.values(asset, 'TS4', end=now) if r[2] == 'good']
    except nights.NightError as e:
        return {'error': str(e)}
    status = [r for r in nights.rows(nights.folder() / 'status.csv') if r['asset'] == asset and r['recorded_at'] <= now]
    found = graph.run('MATCH (:AnomalyPattern {code: "COOLER_DEGRADATION"})-[:DETECTS]->(:Symptom)-[:INDICATES]->(f:FailureMode)-[:MITIGATED_BY]->(s:Skill), (f)-[:OCCURS_IN]->(:Component)<-[:HAS_COMPONENT]-(:Asset {id: $asset}) '
                      'RETURN DISTINCT s.id, s.name, s.actionType ORDER BY s.id', {'asset': asset}, read_only=True)['rows']
    running = read_deadlines(asset, now).get('orders')
    if not (found and status and ambient and running):
        return {'error': '판단에 넣을 자료(조치 후보 · 설비 상태 · 캐비닛 온도 · 돌고 있는 생산 오더)를 다 모으지 못했습니다.'}
    if not {i for i, _, _ in found} & set(forecast.settings()):       # 물로 식히는 설비의 조치는 판단 기능의 설정표에 없다 — 팬의 식으로 셈한 예상을 내주지 않는다
        return {'error': f'{asset}의 조치({" · ".join(name for _, name, _ in found)})는 판단 기능의 설정표에 없어 판단하지 않았습니다. 이 기능은 팬으로 식히는 설비의 유온만 셈합니다. '
                         '이 설비의 조치는 그래프의 조치 방법에서 고르고, 해도 되는지는 판정받지 못했다고 적으세요.'}
    s, order = status[-1], next(r for r in nights.rows(nights.ROOT / 'data/business/orders.csv') if r['order_id'] == running[0]['order_id'])
    facts = {'설비코드': asset, '후보': [{'조치': i, '조치_종류': kind} for i, _, kind in found], '운전_모드': s['operating_mode'], '팬100_연속_시간': float(s['fan_full_speed_hours']),
             '지금_설정': {'팬_속도': float(s['fan_speed_pct']), '펌프_부하': float(s['pump_load_pct'])}, '쿨러_상태': float(s['cooler_health']), '주변_온도': ambient[-1][1],
             '시간당_생산량': float(order['rate_per_h']), '납기까지_시간': running[0]['hours_to_due']}
    try:
        answer = decide.decide(facts)
    except decide.CannotDecide as why:
        return {'error': f'판단 기능이 판단하지 않았습니다 — {why}'}
    answer = json.loads(json.dumps(answer, ensure_ascii=False).replace('안전(인터록 여유)', '이 조치를 했을 때 저절로 멈추는 온도까지 남을 여유')
                        .replace('지금_설정_그대로면', '지금_설정을_그대로_두면_예상_유온_℃'))      # 무엇의 값인지, 지금인지 예상인지 헷갈리지 않게 이름에 적는다
    return {'조치_이름': {i: name for i, name, _ in found}, '판단에_쓴_때': now, '판단_기능이_낸_것': answer, '넣은_입력_데이터': facts, '알림': f'{now[11:16]}의 상태로 셈한 예상이다. 그 뒤에 값이나 설정이 달라졌으면 지금의 예상이 아니다. 지금 유온과 지금 여유는 값 기록에서 읽어 적는다. '
            '예상 유온은 그 설정으로 계속 돌리면 끝에 가서 닿는 온도를 식으로 셈한 것이다 — 몇 시간 뒤인지는 셈하지 않고, 잰 유온과는 몇 도 다를 수 있다. 조치끼리 비교하는 데 쓰고, 해도 되는지는 판정을 따른다.'
            + ('' if s['operating_mode'] != '정지' else ' 이때 설비는 멈춰 있다 — 예상 유온은 고치지 않고 이 상태 그대로 다시 돌렸을 때의 값이다. 멈춰서 식은 지금 유온과 비교하지 않고, 쿨러를 고친 뒤의 예상으로도 쓰지 않는다(고친 뒤에는 돌려 보고 다시 잰다).')}
