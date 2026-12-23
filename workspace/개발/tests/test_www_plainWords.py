"""포털 이름 사전(it/portal/www/plainWords.js) — 값 이름 · 비교 기호 · 도구 이름이 한 곳에서 정해지는지. node 로 실제 사전을 부른다."""
import json

import pytest

from conftest import WWW
from www_node import run

FILES = ['ui.js', 'plainWords.js', 'toolNames.js']


@pytest.mark.parametrize('key, case_fields, expected', [
    # 처리 건 정의의 칸 설명(에이전트 출력 계약 문장)이 화면 사전 이름을 덮지 않는다(W1-02 — 처리 기록을 한 번 그리면 「판정한 원인 노드 id …」로 바뀌었다)
    ('cause', {'cause': '판정한 원인 노드 id (예: cause:cooler-fin-fouling)'}, '판정 원인'),
    ('asset', {'asset': '경보가 난 설비 (상관 키, 예: HYD-01)'}, '설비'),
    ('decision_id', {'decision_id': 'submit_decision 이 돌려준 조치 카드 묶음 id'}, '판단 기록 번호'),
    # 사전에 없는 칸(학생 흐름이 만든 칸)은 그 흐름이 붙인 화면 이름
    ('oil_iso', {'oil_iso': 'ISO 청정도'}, 'ISO 청정도'),
    ('oil_iso', {}, 'oil iso'),
])
def test_값_이름은_화면_사전이_이기고_사전에_없는_칸만_처리_건_이름을_쓴다(key, case_fields, expected):
    assert run(FILES, "hydWords.caseFields = DATA.cf; out(hydWords.fieldName(DATA.key))", {'cf': case_fields, 'key': key}) == expected


@pytest.mark.parametrize('first, key, case_fields, name, unit', [
    (True, 'load', {'load': '프레스 하중'}, '프레스 하중', ''),          # 학생 현장 처리 건: 그 흐름이 붙인 이름이 이기고 실습장 단위(%)도 붙이지 않는다
    (True, 'cycle', {'cycle': '압축기 가동 횟수'}, '압축기 가동 횟수', ''),
    (True, 'load', {}, '펌프 부하', '%'),                               # 이름을 붙이지 않은 칸은 사전 그대로
    (False, 'load', {'load': '프레스 하중'}, '펌프 부하', '%'),          # 실습장(가상 설비) 처리 건은 사전이 이긴다
])
def test_학생_현장_처리_건은_그_흐름이_붙인_칸_이름이_실습장_사전보다_먼저다(first, key, case_fields, name, unit):
    """2026-11-25 감사: 학생 흐름의 load(kN)가 「펌프 부하 350 %」로, cycle 이 「정비 회차 … 회」로 보였다 — 서버 plant_case 가 false 인 처리 건은
    그 흐름의 칸 이름을 먼저 쓴다(caseRecord 가 hydWords.caseFieldsFirst 를 정한다)."""
    got = run(FILES, "hydWords.caseFields = DATA.cf; hydWords.caseFieldsFirst = DATA.first; out([hydWords.fieldName(DATA.key), hydWords.unit(DATA.key)])",
              {'cf': case_fields, 'key': key, 'first': first})
    assert got == [name, unit]


@pytest.mark.parametrize('op, sym', [('>=', '≥'), ('<=', '≤'), ('==', '='), ('!=', '≠'), ('lt', '<'), ('lte', '≤'), ('gt', '>'), ('gte', '≥'),
                                     ('eq', '='), ('ne', '≠'), ('<', '<'), ('~', '~')])
def test_비교_기호는_식_기호와_규칙_낱말_연산자를_한_표로_바꾼다(op, sym):
    """W1-11: 비교 기호가 네 벌이라 승인 증거에 「lte」 원문이 보였다."""
    assert run(FILES, "out(hydWords.sym(DATA))", op) == sym


@pytest.mark.parametrize('tool, name, known', [
    ('mcp__hyd-dmn__gather_facts', '판단 사실 모으기', True),               # 화면마다 「사실 수집」 · 「판단 사실 수집」으로 달랐다(W3-09)
    ('mcp__enterprise-maint__pm_status', '정비 계수기 · 계획 조회', True),   # 업무 서버 세 벌(전부 · 정비 · 구매)은 도구 이름으로 찾는다
    ('mcp__enterprise-purchase__describe_schema', '업무 자료 구조 보기', True),
    ('mcp__neo4j__write_neo4j_cypher', '지식 그래프 쓰기', True),
    ('hyd-dmn/evaluate_cards', '대안 평가 (후보 · 규정 · 득실 · 순위)', True),   # 워커 기록의 「서버/도구」 꼴
    ('shell', '명령 실행', True),
    ('mcp__student__foo', '도구 이름 읽는 중', False),                  # 사전 · 등록 목록에 없으면 지어내지 않고 그 상태를 말한다
])
def test_도구_이름은_사전_하나에서_나오고_UI_toolName도_같은_이름이다(tool, name, known):
    got = run(FILES, "out([hydWords.toolName(DATA), UI.toolName(DATA), hydWords.knownTool(DATA)])", tool)
    assert got == [name, name, known]


@pytest.mark.parametrize('key, unit', [('ts1_slope', '℃/설비 초'), ('vs1_slope', '(mm/s)/설비 초'), ('ts1', '℃')])
def test_감지기_기울기_단위는_설비_시간_1초당이다(key, unit):
    """G3b-25: 감지기 기울기는 설비 시간(TIME_SCALE 배속) 1초당인데 「℃/s」로 보였다."""
    assert run(FILES, "out(hydWords.unit(DATA))", key) == unit


def test_그래프에_있는_시스템_구동기_이름은_이름_사전_한_곳에서_오고_감지기는_sys_cep_와_같은_이름이다():
    """넘김 FW → FT: plainWords 의 시스템 표가 names.json(portal_names.PLAIN)과 같은 말을 따로 가져 「센서 경보 감지기」 · 「이상 감지기 (CEP)」 두 이름이 보였다.
    사전 값을 바꿔 실으면 화면 이름도 따라와야 한 곳이다(사본이면 옛 값이 남는다)."""
    import json
    from www_node import WWW
    names = {k: v + ' (사전)' for k, v in json.loads((WWW / 'names.json').read_text(encoding='utf-8')).items()}
    ids = sorted(k for k in names if k.startswith(('sys:', 'actr:')))
    got = run(FILES, "UI.names = DATA.names; out({ each: DATA.ids.map(i => [i, hydWords.system(i), UI.who(i)]), detector: hydWords.system('detector') })",
              {'names': names, 'ids': ids})
    assert ids and all(sys_name == who == names[i] for i, sys_name, who in got['each']), got['each']
    assert got['detector'] == names['sys:cep']


def _recorded_tool_output(slot, tool):
    """저장된 AI 응답 재생 기록(it/agent-worker/replay)에서 그 도구가 실제로 돌려준 응답 — 판단 시스템의 지금 응답 꼴이다."""
    import gzip, json
    from www_node import WWW
    for f in (WWW.parents[1] / 'agent-worker' / 'replay').glob('*.json.gz'):
        rec = json.load(gzip.open(f))
        if rec['slot'] == slot:
            return next(e['tool_output'] for e in rec['runs'][0]['events'] if e['kind'] == 'tool_end' and e.get('tool') == tool)
    raise AssertionError(f'재생 기록에 {slot}이 없다')


def test_대안_평가_줄은_판단_시스템이_실제로_돌려준_꼴에서_조치_후보_수와_추천을_읽는다():
    """06 촬영 검토(2026-11-03): 응답은 맨 위에 options · recommended 인데 화면은 result.options 를 찾아 늘 「형식을 확인할 수 없습니다」였다."""
    got = run(FILES, "out(hydWords.got('mcp__hyd-dmn__evaluate_cards', DATA))", _recorded_tool_output('c3_cooling/T_agent', 'mcp__hyd-dmn__evaluate_cards'))
    assert got.startswith('비교 완료 · 조치 후보 4개'), got
    assert '당시 추천 ‘' in got and '읽지 못했습니다' not in got


@pytest.mark.parametrize('said, shown', [
    ('업무 DB 조회(ent.work_orders): AI가 글을 쓸 때 2건, 지금 5건.', '정비 요청 기록: AI가 글을 쓸 때 2건, 지금 5건.'),
    ('업무 DB 조회(ent.spare_stock · ent.parts): 4건으로 같지만', '예비품 재고 · 부품 기록: 4건으로 같지만'),
    ('시계열 DB 조회(public.tag_1s): 19건으로 같지만', '센서 기록: 19건으로 같지만'),
    ('지식 지도 조회(KnowledgeSource · ManualSection): AI가 글을 쓸 때 8건', '지식 출처 · 매뉴얼 절 지식: AI가 글을 쓸 때 8건'),
    ('업무 DB 조회(ent.work_orders · ent.my_table): 1건', '업무 DB 조회(정비 요청 표 ent.work_orders · ent.my_table): 1건'),      # 모르는 표는 지어내지 않고 원래 이름
    ('my_schema.logs 조회: 1건', 'my_schema.logs 조회: 1건'),
])
def test_알림이_가리키는_조회는_표_이름이_아니라_무슨_기록인지로_읽힌다(said, shown):
    """2026-12-23 화면 검토 1-23(교대 인수인계): 「업무 DB 조회(정비 요청 표 ent.work_orders) — 판단 때 2건 · 지금 5건; …」이 한 덩어리였다."""
    assert run(FILES, "out(hydWords.tableWords(DATA))", said) == shown


def test_파일_읽기_결과는_읽은_글자_수만_말한다():
    got = run(FILES, "out(hydWords.got('Read', DATA))", _recorded_tool_output('c3_cooling/T_agent', 'Read'))
    assert got.startswith('받은 글 ') and got.endswith('자'), got


EVIDENCE = {'name': '최근 30초 냉각 효율 평균 저하', 'tag': 'CE', 'expect': 'lt', 'threshold': 70, 'value': 46.2, 'passed': True, 'status': 'PASS'}


@pytest.mark.parametrize('change, say, limit, verdict', [
    ({}, '최근 30초 냉각 효율 평균 46.2 %', '70 % 미만', '맞음'),
    ({'value': 84.0, 'passed': False, 'status': 'FAIL'}, '최근 30초 냉각 효율 평균 84 %', '70 % 미만', '맞지 않음'),      # 멀쩡한 설비가 「저하 84 %」로 읽혔다
    ({'value': 69.96}, '최근 30초 냉각 효율 평균 69.96 %', '70 % 미만', '맞음'),                                           # 「70 %, 기준 70 % 미만, 맞음」으로 어긋나 보이지 않게
    ({'value': None, 'passed': None, 'status': 'UNKNOWN'}, '최근 30초 냉각 효율 평균', '70 % 미만', '확인하지 못함'),
    ({'name': '최근 2분 팬 진동 평균 상승', 'tag': 'VS1', 'expect': 'gte', 'threshold': 0.9, 'value': 0.566, 'passed': False, 'status': 'FAIL'}, '최근 2분 팬 진동 평균 0.566 mm/s', '0.9 mm/s 이상', '맞지 않음'),
    ({'name': '냉각 효율 저하', 'aggregate': 'min', 'window_seconds': 120}, '최근 2분 냉각 효율 최솟값 46.2 %', '70 % 미만', '맞음'),      # 문서 검토의 제안은 기간과 셈을 칸으로 준다
    ({'name': '베어링 온도 과다', 'tag': 'BT9', 'expect': 'gt', 'threshold': 80, 'value': 91.2}, '베어링 온도 과다 · 잰 값 91.2', '80 초과', '맞음'),      # 화면 사전이 모르는 학생 설비의 태그: 이름은 그대로, 값은 갈라서
    ({'name': '사람 입력 분석 결과: 산가 기준 이탈 (담당자)', 'source': 'human_input', 'tag': None, 'expect': 'eq', 'threshold': 1.0, 'value': 1.0, 'measured': 2.4, 'unit': 'mgKOH/g'},
     '사람 입력 분석 결과: 산가 기준 이탈 (담당자) · 잰 값 2.4 mgKOH/g', '', '맞음'),                                       # 사람이 넣은 값은 판정용 1.0 이 아니라 넣은 값
])
def test_증거는_조건의_이름에_잰_값을_잇지_않고_무엇을_쟀나와_기준을_갈라_말한다(change, say, limit, verdict):
    """2026-12-23 화면 검토 1-8: 「최근 30초 냉각 효율 평균 저하 46.2 %」가 46.2 % 떨어졌다는 말로 읽혔다. 원인을 가르치는 핵심 줄이라, 이름(조건)과 값을 가르는 말을 한 함수가 갖는다."""
    names = json.loads((WWW / 'names.json').read_text(encoding='utf-8'))
    got = run(FILES, "UI.names = DATA.names; out(hydWords.evidence(DATA.x))", {'names': names, 'x': {**EVIDENCE, **change}})
    assert (got['say'], got['limit'], got['verdict']) == (say, limit, verdict)


@pytest.mark.parametrize('rule, tag, want', [
    ('TS1 < 52 and slope(TS1) <= 0', 'TS1', ['경보는 유온이 52 ℃ 아래로 내려가야 꺼집니다', False, True]),
    ('PS1 >= 170', 'PS1', ['경보는 토출 압력이 170 bar 이상으로 올라가야 꺼집니다', False, False]),
    ('slope(TS1) <= 0', 'TS1', None),          # 오르내림만 보는 규칙에는 값의 문턱이 없다
    (None, 'TS1', None)], ids=['유온', '압력', '문턱 없음', '규칙 없음'])
def test_경보가_꺼지는_문턱을_해제_규칙에서_읽는다(rule, tag, want):
    got = run(FILES, "const n = hydWords.clearNeed(DATA[0], DATA[1]); out(n && [n.text, n.met(53.4), n.met(49.8)])", [{'evidence': {'definition': {'clearRule': rule}}}, tag])
    assert got == want
