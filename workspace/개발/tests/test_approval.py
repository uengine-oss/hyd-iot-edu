"""승인 현재 조건 검사(it/agent/agentsvc/approval.py) — 승인 직전에 규칙 · 원천을 다시 읽어, 사람이 본 카드와 같은지 · 지금도 되는지 본다.
원천을 못 읽으면 거절이 아니라 「검사를 못 함」(503 · 그 자리 까닭 — H-8). 실제 agent 서비스 · 처리 엔진 · 업무 시스템을 지난다."""
import json
import urllib.error
import urllib.request

import pytest

from agentsvc import approval

RULE = {'rule': 'r1', 'effect': 'EXCLUDE', 'tests': [{'variable': 'oil_temp_c', 'operator': '>', 'value': 60}, {'variable': 'plc_mode', 'operator': '==', 'value': 'AUTO'}]}


@pytest.mark.parametrize('facts, missing', [
    ({'oil_temp_c': 65, 'plc_mode': 'AUTO'}, []),
    ({'oil_temp_c': 65}, ['plc_mode']),
    ({'oil_temp_c': 50}, []),
    ({}, ['oil_temp_c', 'plc_mode']),
], ids=['모두 앎', '하나 모름', '하나가 거짓이면 규칙이 안 걸림', '모두 모름'])
def test_적용될_수_있는_규칙의_모르는_사실만_확인할_수_없는_것으로_센다(facts, missing):
    assert approval.unresolved(RULE, facts) == missing


SKILL = {'sopId': 'SOP-COOL-12', 'name': '팬 증속', 'actions': [{'kind': 'command', 'name': '팬 속도 설정', 'param': 'fan_pct', 'value': 80, 'min': 40, 'max': 100}]}


def test_조치값_변경안은_명시_범위_안의_팬_부하만이고_원문과_구분된_이름을_단다():
    effective, normalized = approval._parameterized(SKILL, {'fan_pct': 100})
    assert normalized == {'fan_pct': 100} and effective['actions'][0]['value'] == 100 and effective['name'] == f"팬 속도 설정 100 %로 바꾼 {SKILL['name']}"
    assert SKILL['actions'][0]['value'] == 80                       # 원문 스킬은 그대로


def test_값을_그대로_두고_예측만_다시_본_안은_바꾼_안이라고_하지_않는다():
    """2026-12-23 진짜 서버: [예측 다시 보기]만 눌러 승인한 추천안이 「팬 속도 설정 100 %로 바꾼 팬 최대 운전」으로 기록됐다."""
    effective, normalized = approval._parameterized(SKILL, {'fan_pct': 80})
    assert (effective['name'], normalized, effective.get('description')) == (SKILL['name'], {'fan_pct': 80}, SKILL.get('description'))


@pytest.mark.parametrize('parameters, needle', [
    ({'valve_pct': 10}, 'valve_pct: 이 SOP에 변경 가능한 조치와 명시 범위가 없습니다'),
    ({'load_pct': 50}, 'load_pct: 이 SOP에 변경 가능한 조치와 명시 범위가 없습니다'),
    ({'fan_pct': 101}, 'fan_pct'),
    ('fan=100', '{설정 이름: 값} 꼴'),
], ids=['이 SOP 에 없는 다른 설정', '이 SOP 에 없는 설정', '범위 밖', '형식 아님'])
def test_범위_밖이거나_SOP_에_없는_조치값_변경은_거절한다(parameters, needle):
    with pytest.raises(ValueError) as e:
        approval._parameterized(SKILL, parameters)
    assert needle in str(e.value)


def test_팬_부하가_아닌_설정도_SOP_가_범위와_함께_밝혔으면_바꿀_수_있다():
    """설정 이름을 코드가 정하지 않는다 — 절차(SOP)의 명령 조치가 범위를 밝힌 값이면 받는다(수업 냉각 SOP 밖의 절차)."""
    skill = {'name': '밸브 개도 조정', 'sopId': 'SOP-VLV-01',
             'actions': [{'kind': 'command', 'name': '밸브 개도 설정', 'param': 'valve_pct', 'value': 40, 'min': 20, 'max': 60}]}
    effective, normalized = approval._parameterized(skill, {'valve_pct': 55})
    # 바꾼 값은 지식의 조치 이름으로 부른다 — 설정 이름(valve_pct)이나 수업 냉각 SOP 의 이름 사전(팬 · 부하)이 아니다(탐사 N11)
    assert normalized == {'valve_pct': 55} and effective['actions'][0]['value'] == 55 and effective['name'] == f"밸브 개도 설정 55 %로 바꾼 {skill['name']}"
    with pytest.raises(ValueError) as e:
        approval._parameterized(skill, {'valve_pct': 61})
    assert 'valve_pct' in str(e.value)


def test_판단_근거가_빠진_판단으로는_현재_조건을_다시_계산하지_않는다():
    with pytest.raises(ValueError) as e:
        approval.current_options(None, None, {'asset': 'HYD-01', 'origin': {'pattern': 'COOLER_DEGRADATION'}}, 'SOP-COOL-12')
    assert '다시 판단해야 합니다' in str(e.value)


def test_원래_카드에_없는_선택은_검사하지_않는다():
    with pytest.raises(ValueError) as e:
        approval.assess(None, None, {'id': 'DEC-1', 'options': []}, 'SOP-COOL-12', 'role:operator')
    assert '이 판단의 후보에 없습니다' in str(e.value)


# ---------------------------------------------------------------- 실제 처리 건의 판단으로
def post(url, body, timeout=90):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'null')


@pytest.fixture
def decided(world):
    """흐름 A 의 에이전트 단계가 등록한 판단(키 없는 PC — 강사 녹화 재생, 판단은 이 PC 의 dmn-mcp 가 실제로 등록)."""
    _, pid, did = world.start_cooling()
    decision = world.main.book[did]
    option = next(o for o in decision['options'] if o['id'] == decision['recommended'])
    world.report()
    return world, decision, option


def test_사람이_본_권고_카드를_그_승인_역할로_고르면_지금도_승인된다(decided):
    world, decision, option = decided
    status, report = post(world.stack.services['agent'].url + '/api/agent/approval-check',
                          {'decision': decision, 'option': option['id'], 'role': option['approver']['id']})
    assert status == 200 and report['allowed'] is True and report['reasons'] == [], report.get('reasons')
    assert report['needs_new_preview'] is False


def test_승인_역할이_모자라면_까닭과_함께_거절한다(decided):
    world, decision, option = decided
    status, report = post(world.stack.services['agent'].url + '/api/agent/approval-check',
                          {'decision': decision, 'option': option['id'], 'role': 'role:nobody'})
    assert status == 200 and report['allowed'] is False and '이 역할로는 이 조치를 승인할 수 없습니다' in report['reasons']


@pytest.fixture
def pm_decided(world):
    """정기 점검(시나리오 B)의 에이전트 단계가 등록한 판단 — 승인 검사가 업무 시스템(CMMS 계획 · 정비 창)을 다시 읽는다."""
    status, out = world.api('POST', '/api/scenario/B/start', {'by': 'user:me', 'role': 'role:operator'}, source_loop=True)
    assert status == 200, out
    did = world.agent(out['instance'], 'T_agent')
    decision = world.main.book[did]
    world.report()
    return world, decision, next(o for o in decision['options'] if o['id'] == decision['recommended'])


def test_업무_시스템이_답하지_않으면_승인을_거절하지_않고_검사를_못_했다고_503_으로_말한다(pm_decided):
    """H-8: 원천을 못 읽은 것은 「승인 불가」가 아니라 「지금 검사 불가 — 다시 시도」다. (냉각 카드의 승인 검사는 설비 값만 다시 읽어
    업무 시스템에 닿지 않는다 — 업무 사실을 다시 읽는 정기 점검 카드로 잰다.)"""
    world, decision, option = pm_decided
    with world.stack.services['enterprise-sim'].paused():
        status, body = post(world.stack.services['agent'].url + '/api/agent/approval-check',
                            {'decision': decision, 'option': option['id'], 'role': option['approver']['id']})
    assert status == 503 and '읽지 못해 판단을 멈췄습니다' in body['detail'] and '다시 시도' in body['detail'], (status, body)


def test_사람이_본_예측이_검토_기한보다_오래됐으면_거절하고_새_미리_보기가_필요하다고_칸으로_알린다(decided):
    """G4-16: 화면 · 점검은 문장 글자가 아니라 needs_new_preview 칸으로 「새 카드 검토」를 가린다 — 그 칸이 참이 되는 길을 잰다.
    사람이 카드를 본 시각(그 카드 예측의 원천 시각)을 검토 기한(벽시계 30분)보다 앞으로 둔다(벽시계를 기다리지 않고)."""
    import copy
    from datetime import datetime, timedelta, timezone
    world, decision, option = decided
    seen = copy.deepcopy(decision)
    card = next(o for o in seen['options'] if any(a.get('kind') == 'command' for a in o.get('actions') or []))
    old = (datetime.now(timezone.utc) - timedelta(minutes=40)).isoformat()
    card['forecastContext'] = dict(card['forecastContext'], source_t=old)
    status, report = post(world.stack.services['agent'].url + '/api/agent/approval-check',
                          {'decision': seen, 'option': card['id'], 'role': card['approver']['id'],
                           'consented_at': datetime.now(timezone.utc).isoformat()})          # 40분 전 예측을 지금 동의했다
    assert status == 200 and report['allowed'] is False and report['needs_new_preview'] is True, report.get('reasons')
    assert any('새 조치 후보 검토가 필요합니다' in r for r in report['reasons'])


def test_승인_검사도_지금_세우는_카드를_정지한_설비로_다시_예측한다(decided):
    """G1-05(승인 배선): 승인 때 다시 계산하는 예측이 정지 카드를 「운전 계속」으로 내면 사람이 본 예측과 달라 승인이 막히거나 거짓 값이 된다."""
    world, decision, _ = decided
    card = next((o for o in decision['options'] if o.get('sopId') == 'SOP-COOL-14'), None)
    assert card is not None, [o.get('sopId') for o in decision['options']]
    status, report = post(world.stack.services['agent'].url + '/api/agent/approval-check',
                          {'decision': decision, 'option': card['id'], 'role': card['approver']['id']})
    assert status == 200, report
    ts1 = next(x['value'] for x in report['current_option']['forecast'] if x['variable'] == 'sv:ts1')
    assert ts1 < 55, f'승인 검사의 예측이 정지한 설비의 것이 아니다: {ts1}'



def test_조치값을_바꾼_안의_설명은_화면_말로_어디서_실제_값을_보는지_말한다():
    """V 8절 2(2026-11-16): 미리 보기 카드의 설명이 「실제 적용값은 아래 원자 조치를 확인하세요」였다 — 화면은 그 목록을 「세부 동작」이라 부른다(UIUX_PLAN 4절).
    값을 바꾸지 않은 안에는 이 설명을 붙이지 않는다(원문 설명 그대로)."""
    effective, _ = approval._parameterized(dict(SKILL, description='원문 설명'), {'fan_pct': 100})
    text = effective['description']
    assert '세부 동작' in text and '원자 조치' not in text and 'SOP' not in text and text.endswith('확인하세요.'), text
    same, changed = approval._parameterized(dict(SKILL, description='원문 설명'), {})
    assert changed == {} and same['description'] == '원문 설명'


# ---------------------------------------------------------------- 2026-12-23 화면 검토: 값을 바꾼 안의 득실 · 막힌 까닭
def _edge(kind, source, target, sign, strength=None, note=None):
    return {'key': f'{source}>{target}', 'type': kind, 'source': source, 'target': target, 'sign': sign, 'strength': strength, 'note': note, 'condition': None, 'delta': None, 'unit': None}


def _route(measure, name, direction, *edges):
    way = 1
    for e in edges:
        way *= e['sign']
    return {'skill': 'skill:fan', 'measure': measure, 'name': name, 'direction': direction, 'owners': ['생산팀'], 'dir': way, 'good': (way == 1) == (direction == 'UP'), 'conditional': False, 'conds': [],
            'nodes': [edges[0]['source'], *[e['target'] for e in edges]], 'edges': list(edges)}


FAN = {'skillId': 'skill:fan', 'name': '팬 최대 운전', 'actions': [{'kind': 'command', 'code': 'FAN_SET', 'name': '팬 속도 설정', 'param': 'fan_pct', 'value': 100, 'min': 0, 'max': 100}]}
UP = _edge('AFFECTS', 'skill:fan', 'sv:fan-speed', 1, note='팬 속도를 100 %로 올린다.')
ROUTES = [_route('msr:safety-margin', '인터록 여유', 'UP', UP, _edge('INFLUENCES', 'sv:fan-speed', 'sv:ts1', -1, 'high'), _edge('INFLUENCES', 'sv:ts1', 'msr:safety-margin', -1, 'high')),
          _route('msr:energy-use', '전력 사용량', 'DOWN', UP, _edge('INFLUENCES', 'sv:fan-speed', 'msr:energy-use', 1, 'low'))]


@pytest.mark.parametrize('fan, better, worse', [
    (85, ['인터록 여유 ↑'], ['전력 사용량 ↑']),       # 지금 60 %보다 올린다 — 문서의 방향 그대로
    (30, ['전력 사용량 ↓'], ['인터록 여유 ↓']),       # 지금보다 낮춘다 — 거꾸로
    (60, [], []),                                       # 지금 값 그대로 — 아무 지표도 움직이지 않는다
])
def test_값을_바꾼_안의_득과_실은_지금_값에서_올리는지_낮추는지로_정한다(fan, better, worse):
    """팬을 30 %로 낮추는 안(86 ℃까지 오른다)의 「좋아지는 것」에 「인터록 여유 ↑」가 그대로 남고, 점수에도 성과 지표 +0.52가 더해져 있었다."""
    from hydcommon import bsc
    changed, _ = approval._parameterized(FAN, {'fan_pct': fan})
    effects, _ = bsc.evaluate_paths(approval.redirected(ROUTES, changed, {'fan_pct': 60.0, 'load_pct': 90.0}), {}, {})
    said = lambda good: [f"{x['name']} {'↑' if x['dir'] == 1 else '↓'}" for x in effects if x['good'] is good]      # noqa: E731
    assert (said(True), said(False)) == (better, worse)
    assert ROUTES[0]['edges'][0]['sign'] == 1 and ROUTES[0]['dir'] == 1      # 지식의 줄은 그대로다


def test_지금_값을_모르거나_다른_조치_방법의_영향이면_지식_그대로_둔다():
    changed, _ = approval._parameterized(FAN, {'fan_pct': 30})
    assert approval.redirected(ROUTES, changed, None) == ROUTES
    assert approval.redirected([dict(r, skill='skill:other') for r in ROUTES], changed, {'fan_pct': 60.0}) == [dict(r, skill='skill:other') for r in ROUTES]


MODE_RULE = {'rule': 'rule:remote-auto-only', 'decision': 'dec:compliance', 'effect': 'EXCLUDE', 'when': 'plc_mode != REMOTE_AUTO', 'applies': ['skill:fan'], 'ord': 1,
             'annotation': 'PLC 운전 모드가 REMOTE_AUTO가 아니면 원격 조치 SOP-COOL-11~13을 쓰지 않는다.', 'tests': [{'variable': 'plc_mode', 'operator': '!=', 'value': 'REMOTE_AUTO', 'name': 'PLC 운전 모드'}]}


def _assess(monkeypatch, facts, violations):
    """승인 검사 한 번: 원천을 다시 읽어 계산하는 자리(current_options)만 대역이고 까닭을 짓는 코드는 실제 것이다."""
    now = {'id': 'skill:fan', 'name': '팬 최대 운전', 'kind': 'control', 'actions': FAN['actions'], 'approver': {'id': 'role:operator', 'level': 1}, 'steps': [{'id': 's'}], 'selectedBy': [{'rule': 'r'}],
           'forecast': [], 'forecastContext': {}, 'violations': violations, 'feasible': not violations, 'economicComparison': {'total_cost': 1}}
    monkeypatch.setattr(approval, 'current_options', lambda *a, **k: {'rules': [MODE_RULE], 'skills': {'skill:fan': FAN}, 'facts': facts, 'provenance': [], 'forecasts': {}, 'suppliers': {},
                                                                      'result': {}, 'current': now, 'roles': {'role:operator': {'id': 'role:operator', 'level': 1}}})
    monkeypatch.setattr(approval.forecasting, 'consent_changes', lambda *a, **k: [])
    seen = dict(now, violations=[], feasible=True, evaluation_mode='execution', execution_checked=True)
    return approval.assess(None, None, {'id': 'DEC-1', 'asset': 'HYD-01', 'options': [seen], 'evaluation_mode': 'execution', 'execution_checked': True, 'facts': {'plc_mode': 'REMOTE_AUTO'}}, 'skill:fan', 'role:operator')


def test_현장_제어라_막힌_승인은_화면의_이름으로_까닭을_한_번_말하고_푸는_자리를_가리킨다(monkeypatch):
    """「지금 규칙으로는 고른 조치를 실행할 수 없습니다. 조치 후보에 제외 규칙이 걸려 …」 — 같은 말이 세 번이고 까닭도, 현장 패널을 원격 자동으로 돌리라는 말도 없었다."""
    from procsvc import current_approval
    report = _assess(monkeypatch, {'plc_mode': 'LOCAL'}, [{**{k: MODE_RULE[k] for k in ('rule', 'effect', 'when', 'annotation')}}])
    assert report['allowed'] is False and len(report['reasons']) == 1, report['reasons']
    said = current_approval.refused(report['reasons'])
    assert '운전 모드가 지금 「현장 제어」라' in said and '현장 패널에서 「원격 자동」으로 바꾼 뒤 승인하세요' in said and '결함 시뮬레이션' in said, said
    assert 'REMOTE_AUTO' not in said and '제외 규칙' not in said and said.count('승인하세요') == 1, said


def test_다른_규칙에_걸려_막힌_승인은_그_규칙을_말하고_설비_코드를_내지_않는다(monkeypatch):
    why = '이 조치대로 운전하면 보호 정지(인터록)에 걸린다고 예측했습니다: OVERTEMP'
    [said] = _assess(monkeypatch, {'plc_mode': 'REMOTE_AUTO'}, [{'rule': 'forecast:predicted-interlock', 'effect': 'EXCLUDE', 'annotation': why}])['reasons']
    assert '유온 높음' in said and 'OVERTEMP' not in said, said
