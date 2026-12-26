"""포털 공용 화면 도우미(it/portal/www/ui.js) — 처리 건 행의 차례 · 승인 전달 상태 이름 · 사람 이름 · 문장 속 원래 id · 시각 형식.
node 에서 실제 ui.js 를 실어 부른다(www_node). 화면 순회(test_portal_ui)와 달리 떠 있는 스택이 필요 없다."""
import json

import pytest

from www_node import WWW, run

FILES = ['ui.js', 'plainWords.js']
T = '2026-10-30T05:44:45.305Z'


@pytest.mark.parametrize('rows, timeline, expected', [
    # 한 트랜잭션에서 연달아 끝나 시작 · 끝 시각이 같다 → 흐름 순서(view.flow_order)대로(W1-01: 결과 보고가 정비 오더보다 먼저 보였다)
    ([('R_ok', T, T), ('T_wo', T, T)], ['T_wo', 'R_ok'], ['T_wo', 'R_ok']),
    # 시각이 다르면 흐름 순서보다 시각이 먼저
    ([('R_ok', '2026-10-30T05:44:40Z', T), ('T_wo', T, T)], ['T_wo', 'R_ok'], ['R_ok', 'T_wo']),
    # 시작이 같고 끝이 다르면 끝 시각
    ([('B', T, '2026-10-30T05:45:00Z'), ('A', T, '2026-10-30T05:44:50Z')], ['B', 'A'], ['A', 'B']),
    # 시작 시각이 없는 행(아직 안 한 단계)은 뒤로, 흐름 표에 없는 행(타이머)은 같은 순간이면 뒤로
    ([('X', None, None), ('timer', T, T), ('A', T, T)], ['A'], ['A', 'timer', 'X']),
])
def test_처리_건_작업_행은_시각_순서이고_같은_순간이면_흐름_순서다(rows, timeline, expected):
    items = [{'activity_id': a, 'start_date': s, 'end_date': e} for a, s, e in rows]
    got = run(FILES, "out(DATA.items.sort(UI.workitemOrder({ flow_order: Object.fromEntries(DATA.timeline.map((a, i) => [a, i])) })).map(w => w.activity_id))",
              {'items': items, 'timeline': timeline})
    assert got == expected


@pytest.mark.parametrize('status, label', [
    ('PENDING', '전달 대기'), ('DELIVERED', '전달 완료'), ('FAILED', '전달 실패'), ('DISCARDED', '승인 폐기'),
    ('UNKNOWN_X', 'UNKNOWN_X'),        # 모르는 상태는 지어내지 않고 원래 값
])
def test_승인_전달_상태는_단계_보류와_다른_이름이다(status, label):
    """W1-04: 승인 전달 PENDING 이 단계 상태표의 「보류」로 보여 승인이 보류된 줄 알았다."""
    got = run(FILES, "out(UI.deliveryChip(DATA).replace(/<[^>]+>/g, ''))", status)
    assert got == label


@pytest.mark.parametrize('people, who, expected', [
    ({'user:me': '김운전'}, 'user:me', '김운전'),
    ({}, 'user:me', '담당자 (이름 확인 안 됨)'),        # 사람 목록을 못 읽었을 때 원래 id 를 보이지 않는다(W1-13)
    ({}, 'agent:u-030be032', 'AI 에이전트'),
    ({}, 'role:operator', '운전원'),
    ({}, '', '–'),
    ({}, None, '–'),
    ({}, 'sys:cmms', '정비 관리'),                       # 시스템 이름은 이름 사전 names.json 한 곳(W2-03 · 넘김 FW → FT — 화면이 실은 사전에서)
    ({}, 'detector', '센서 경보 감지기'),
    ({}, 'org:unknown-thing', 'org:unknown-thing'),       # 사람 · AI · 시스템이 아닌 모르는 id 는 그대로(지어내지 않음)
])
def test_사람_이름은_사람_목록에서_없으면_원래_id_대신_확인_안_됨(people, who, expected):
    got = run(FILES, "UI.names = DATA.names; Object.assign(UI.performers, DATA.people); out(UI.who(DATA.who))",
              {'people': people, 'who': who, 'names': json.loads((WWW / 'names.json').read_text(encoding='utf-8'))})   # 화면이 시작에 싣는 사전(UI.loadNames)
    assert got == expected


@pytest.mark.parametrize('text, expected', [
    ('조치 action:set-fan 을 고름', '조치 팬 속도 설정 을 고름'),     # 접두어 목록에 없던 action: · in: · sen: · dept: 도 이름으로(W2-02)
    ('입력 in:ce 가 70 미만', '입력 냉각 효율 가 70 미만'),
    ('부서 dept:sales', '부서 영업팀'),
    ('적재 ks:manual:abc%3A1:x 확인', '적재 HM-8 확인'),
    ('모르는 zz:abc 그대로', '모르는 zz:abc 그대로'),             # 사전에 없는 id 는 그대로
    ('시각 14:43:18 · https://x.y/a:b', '시각 14:43:18 · https://x.y/a:b'),   # 시각 · 주소는 id 가 아니다
])
def test_문장_속_원래_id는_사전에_있으면_이름으로_바뀐다(text, expected):
    names = {'action:set-fan': '팬 속도 설정', 'in:ce': '냉각 효율', 'dept:sales': '영업팀', 'ks:manual:abc%3A1:x': 'HM-8'}
    assert run(FILES, "UI.names = DATA.names; out(UI.idText(DATA.text))", {'names': names, 'text': text}) == expected


@pytest.mark.parametrize('value, expected', [('2026-10-30T05:43:18.120Z', 'HH:MM:SS'), ('nope', 'nope'), (None, '–')])
def test_시각은_시분초_한_형식이다(value, expected):
    """W1-14: 처리 기록 14:43:18 · 결과 보고 14시 43분 42초 — 한 화면 안에 두 형식이었다."""
    got = run(FILES, "out(UI.time(DATA))", value)
    if expected == 'HH:MM:SS':
        assert len(got) == 8 and got[2] == ':' and got[5] == ':' and got.replace(':', '').isdigit(), got
    else:
        assert got == expected


@pytest.mark.parametrize('code, name', [('COOLER_DEGRADATION', '쿨러 성능 저하'), ('PM_DUE', '정기 정비 도래'),
                                        ('TEMP_TRIP', 'TEMP_TRIP'), ('MY_PBL_ALERT', 'MY_PBL_ALERT')])
def test_경보_패턴_이름은_그래프_목록에서_읽고_화면_사본이_없다(code, name):
    """G3b-8: 경보 패턴 이름 사전이 화면에 사본으로 있었고 어디서도 안 나오는 TEMP_TRIP 까지 들었다 — 이제 agent /api/ontology/patterns(그래프 AnomalyPattern.name)에서."""
    graph = [{'code': 'COOLER_DEGRADATION', 'name': '쿨러 성능 저하'}, {'code': 'PM_DUE', 'name': '정기 정비 도래'}]
    got = run(FILES, "globalThis.API = { agent: '' }; globalThis.getJ = async () => DATA; globalThis.requireList = v => v; "
                     "const before = UI.patternName('COOLER_DEGRADATION'); await UI.loadPatterns(); out([before, UI.patternName(DATA2)])".replace('DATA2', repr(code)), graph)
    assert got == ['COOLER_DEGRADATION', name]


@pytest.mark.parametrize('me, html_has, html_not', [
    ({'id': 'user:me', 'name': '담당자', 'roles': []}, ['type="hidden"', 'value="user:me"'], ['<input data-x value', '<span', '담당자']),      # 담당자 id 를 숨은 값으로만 싣는다 — 화면에 칸을 그리지 않는다
    (None, ['type="hidden"', 'value=""', '담당자 정보를 읽지 못했습니다'], ['<input data-x value']),      # 못 읽었으면 자유 글 칸이 아니라 까닭 한 줄(서버는 등록된 사용자만 받는다, W1-08)
])
def test_담당자_값은_숨은_칸으로만_싣고_자유_글_칸을_그리지_않는다(me, html_has, html_not):
    got = run(FILES, "window.hydInbox = { me: () => DATA }; out(UI.actorInput('data-x', 'OP-17'))", me)
    assert all(h in got for h in html_has) and not any(n in got for n in html_not), got


@pytest.mark.parametrize('skill, expected', [
    ({'skill': 'cooling-emergency-response'}, 'cooling-emergency-response'),            # 한국어 이름 · 설명이 없는 기록: 등록 이름 그대로
    ({'name': 'pm-plan', 'description': '정기 정비 계획 스킬'}, '정기 정비 계획 스킬'),  # 한국어 설명이 있으면 그것
])
def test_스킬_이름은_한국어_이름이_없으면_등록된_이름을_그대로_보인다(skill, expected):
    """06 촬영 검토(2026-11-03): 처리 과정에 「스킬의 한국어 표시 이름 기록 없음」이 학생 화면에 보였다."""
    assert run(FILES, "out(UI.skillLabel(DATA).label)", skill) == expected


def test_기다리는_시스템_단계는_진행_중이고_일을_받기를_기다리는_것은_AI_단계뿐이다():
    """입고를 기다리는 시스템 단계(작업 행의 agent_orch 가 hyd-process, 상태 제출됨, 시작 기록 없음)를 「워커가 가져가기를 기다리는 AI 단계」로 읽어 진행 중이
    아니라고 판정했고, 단계 기록이 기다리는 내내 「결과 기록이 없습니다 — 단계 상태: 제출됨」이라고 했다. 일을 받기를 기다리는 것은 AI 에이전트 단계뿐이다."""
    rows = [{'id': 'gr', 'status': 'SUBMITTED', 'agent_orch': 'hyd-process'}, {'id': 'ai', 'status': 'IN_PROGRESS', 'agent_orch': 'cliagents'}, {'id': 'me', 'status': 'IN_PROGRESS'}]
    got = run(FILES, "out(DATA.map(w => { const x = UI.taskExecution(w, [], { status: 'RUNNING' }); return [x.live, x.awaiting]; }))", rows)
    assert got == [[True, False], [False, True], [True, False]]
    started = [{'todo_id': 'ai', 'event_type': 'task_started', 'job_id': 'j', 'timestamp': T}]
    assert run(FILES, "const x = UI.taskExecution(DATA.w, DATA.e, { status: 'RUNNING' }); out([x.live, x.awaiting])", {'w': rows[1], 'e': started}) == [True, False]
    assert run(FILES, "const x = UI.taskExecution(DATA, [], { status: 'COMPLETED' }); out([x.live, x.awaiting])", rows[0]) == [False, False]      # 끝난 처리 건의 줄은 진행 중이 아니다


def test_서버가_준_글의_작업지시와_PLC_명령_발행은_어느_화면에서나_정본_말로_읽히고_경계_타이머는_그대로다():
    """「작업지시 → 정비 요청」 · 「PLC 명령 발행 → 설비에 명령」 바꾸기가 에이전트 화면 안에만 있어(agents.js) 같은 서버 글이 다른 화면에서는 옛 말로 보였다.
    공용 UI.words 가 바꾼다(처리 건 · 흐름 · 기록이 모두 이 함수를 거친다 — idText 도). 「타이머」는 「경계 타이머」처럼 그대로 쓰는 말이 있어 공용으로 바꾸지 않는다."""
    got = run(FILES, "out([UI.words(DATA[0]), UI.idText(DATA[1]), UI.words(DATA[2])])",
              ['PLC 명령 발행 (Incident 경로)만 발행 · 작업지시 등록', 'enterprise 시스템 (작업지시)', '경계 타이머가 붙은 단계'])
    assert got == ['설비에 명령만 발행 · 정비 요청 등록', 'enterprise 시스템 (정비 요청)', '경계 타이머가 붙은 단계']
    # 지식 지도의 노드 이름 「정비 작업지시」(instances.cypher)는 앞의 「정비」까지 한 말로 바꾼다 — 「작업지시」만 바꾸면 「정비 정비 요청」이 됐다
    got = run(FILES, "out(DATA.map(x => UI.words(x)))", ['정비 작업지시', '정비 작업지시 발행', '정비작업지시'])
    assert got == ['정비 요청', '정비 요청 발행', '정비 요청']


@pytest.mark.parametrize('text, expected', [
    # 재생 모드 안내(ai_replay._Tools.writes): 워커가 등록 이름으로 부른 서버를 에이전트 화면의 칸 이름으로, 뒤 조사를 새 이름에 맞춰
    ('도구 서버에 「hyd-dmn」이 있어야 합니다. 도구 서버에 「hyd-dmn」을 다시 고른 뒤',
     '도구 서버에 「판단 서비스」가 있어야 합니다. 도구 서버에 「판단 서비스」를 다시 고른 뒤'),
    ('도구 서버 「enterprise」, 「neo4j」에 닿지 못해', '도구 서버 「업무 자료 (생산 · 구매 · 정비)」, 「지식 그래프」에 닿지 못해'),
    ('도구 서버 「my-erp」에 닿지 못해', '도구 서버 「my-erp」에 닿지 못해'),        # 학생이 지은 서버 이름은 그대로
    ('「인계안 작성」을 진행하려면', '「인계안 작성」을 진행하려면'),                 # 서버가 아닌 「」 글은 그대로
])
def test_까닭_글의_도구_서버_등록_이름은_화면_이름으로_조사까지_맞춘다(text, expected):
    """2026-12-11 전수 점검: 11회차 교대 흐름을 재생 모드로 돌리자 「hyd-dmn」을 고르라는 안내가 떴는데, 에이전트 화면의 도구 서버 칸은
    「판단 서비스」라 학생이 찾을 수 없었다. 멈춘 단계의 까닭(UI.logText → idText)이 서버 이름을 화면 이름 표(plainWords)로 바꾼다."""
    assert run(FILES, "out(UI.logText(DATA))", text) == expected


@pytest.mark.parametrize('text, expected', [
    ('실제 열린 작업지시와 현재 재고를 대조', '실제 열린 정비 요청과 현재 재고를 대조'),
    ('정비 작업지시를 등록했습니다. 작업지시가 열려 있고 작업지시는 하나, 작업지시로 넘김',
     '정비 요청을 등록했습니다. 정비 요청이 열려 있고 정비 요청은 하나, 정비 요청으로 넘김'),
    ('작업지시서 · 작업지시이력', '정비 요청서 · 정비 요청이력'),          # 뒤에 한글이 이어지면 조사가 아니다 — 낱말만 바꾼다
    ('수업 버튼을 눌러 열었습니다', '결함 시뮬레이션 단추를 눌러 열었습니다'),
    ('수업 버튼 [쿨러 열화 주입]', '결함 시뮬레이션 [쿨러 열화 주입]'),
    # 2026-12-23 화면 검토: 정비 시간은 시작한 때에서 9시간 뒤라 낮 2시 36분을 「야간」이라 불렀다. 문서에서 온 조치 이름의 「야간」은 그대로 둔다
    ('야간 정비 시간을 넘기면', '예정된 정비 시간을 넘기면'),
    ('부하 70 %와 야간 핀 세척', '부하 70 %와 야간 핀 세척'),
    ('시간당 지체상금 단가', '시간당 납기 지연 위약금 단가'),
    ('과열 인터록 트립 경보', '과열 보호 정지 경보'),
])
def test_낱말을_바꾸면_바로_뒤_조사도_새_낱말에_맞춘다(text, expected):
    """2026-12-11 전수 점검: 11회차 교대 처리 건의 결과 글 「실제 열린 작업지시와 현재 재고」가 공용 낱말 바꾸기(UI.words)를 거쳐
    「정비 요청와」로 보였다 — 받침 없는 낱말을 받침 있는 낱말로 바꾸며 조사는 그대로 두었다."""
    assert run(FILES, "out(UI.words(DATA))", text) == expected


@pytest.mark.parametrize('text, expected', [
    # 실제 AI 냉각 건(2026-12-11)의 판단 설명 — 판단 서비스가 준 UTC 원문을 그대로 옮겨 적었다
    ('예정된 정비 시간 2026-12-11T20:42:03.739549+00:00 시작에 핀 세척', '예정된 정비 시간 12. 12. 05:42 시작에 핀 세척'),
    # 강사 녹화의 교대 인계안 — Z 꼴과 범위
    ('업무 DB 조회는 2026-11-23T18:14:24.933679Z~2026-11-23T18:14:25.067919Z에 이루어졌습니다', '업무 DB 조회는 11. 24. 03:14~11. 24. 03:14에 이루어졌습니다'),
    ('기준시각은 2026-12-11T18:00:00+09:00이며', '기준시각은 12. 11. 18:00이며'),
    ('2026-12-11T18:00:00 (시간대 없음)', '2026-12-11T18:00:00 (시간대 없음)'),      # 어느 시계인지 모르는 시각은 지어 바꾸지 않는다
    ('관측은 2026-12-26T06:54:18.598000Z ~ 2026-12-26T06:54:27.598000Z(UTC)입니다', '관측은 12. 26. 15:54 ~ 12. 26. 15:54입니다'),      # 한국 시각으로 바꾼 뒤 「15:54(UTC)」로 남지 않는다
    ('창 시작은 2026-12-26T14:06:07Z UTC이고', '창 시작은 12. 26. 23:06이고'), ('2026-12-26 14:06:07 UTC(23:06 KST)', '2026-12-26 14:06:07 UTC(23:06 KST)'),
    ('기준은 2026-12-26T14:06:07Z(UTC 기준)이다', '기준은 12. 26. 23:06이다'), ('2026-12-26T14:06:07Z UTC+9로 보면', '12. 26. 23:06 UTC+9로 보면'),
    # 실제 AI의 11회차 인계안 근거(2026-12-26) — 시각 바로 뒤에 쌍점을 찍어 적어 기계 글자가 그대로 보였다
    ('읽은 시각 2026-12-26T04:59:23.776877Z: 과거 기준이며', '읽은 시각 12. 26. 13:59: 과거 기준이며'), ('2026-12-26T18:30:00+09:00:정비 시작', '12. 26. 18:30:정비 시작'),
    ('2026-12-26T18:30:00+09:00:30', '2026-12-26T18:30:00+09:00:30'), ('12-26 18:30: 정비 시작', '12. 26. 18:30: 정비 시작'), ('12-26 18:30:05 기록', '12-26 18:30:05 기록'),      # 초가 이어지는 쌍점은 시각의 일부다
])
def test_사람이_읽는_글의_기계_시각은_화면의_한국_시각_꼴로_보인다(text, expected):
    """2026-12-11 전수 점검: AI 설명 · 교대 인계안이 도구가 준 시각을 UTC ISO 원문 그대로 적어, 학생이 한국 시각과 9시간 다른 기계 글자를
    읽었다. 공용 화면 말(UI.words — 설명 · 기록 · 까닭이 거친다)과 교대 인계안 칸이 같은 함수(UI.timeText)로 바꾼다."""
    # timeText 는 시각만 바꾼다 — 정비 시간의 이름을 바꾸는 것은 words 의 일이다
    time_only = expected.replace('예정된 정비 시간', '야간 정비 시간') if '야간 정비 시간' in text else expected
    assert run(FILES, "out([UI.timeText(DATA), UI.words(DATA)])", text) == [time_only, expected]
