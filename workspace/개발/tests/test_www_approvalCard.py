"""승인 카드(it/portal/www/approvalCard.js) — 일반 승인 제안 검사 · 진 안의 이유 줄."""
import pytest
import json

from www_node import run

FILES = ['ui.js', 'plainWords.js', 'approvalCard.js']
A = {'name': 'A', 'reason': '팬 최대', 'score': 3.4}
B = {'name': 'B', 'reason': '부하 낮춤', 'score': 2.1}
CFG = {'options': 'proposal.options', 'key': 'name', 'recommended': 'proposal.recommended', 'losers': 'proposal.losers', 'docs': 'proposal.docs'}


@pytest.mark.parametrize('proposal, problems', [
    # 선택 칸(추천 · 지는 안 · 근거 자료)이 값에 없으면 문제가 아니다 — 서버 approval_part.CONFIG 와 같은 규칙(W1-27)
    ({'options': [A, B]}, 0),
    ({'options': [A], 'recommended': 'A', 'losers': [], 'docs': []}, 0),
    # 있는데 틀리면 문제다
    ({'options': [A], 'recommended': 'Z'}, 1),
    ({'options': [A], 'losers': 'not-a-list'}, 1),
    ({'options': [A], 'docs': [{'title': 'x', 'link': 'javascript:alert(1)'}]}, 1),
])
def test_일반_승인_제안은_선택_칸이_없어도_약속과_다르다고_하지_않는다(proposal, problems):
    got = run(FILES, "const m = hydApprove.proposal({ proposal: DATA.p }, DATA.cfg); out([m.usable, m.problems.length])", {'p': proposal, 'cfg': CFG})
    assert got == [True, problems]


def test_진_안의_이유는_승인_카드와_처리_기록이_같은_함수로_말한다():
    """W1-11 · W1-14: 진 이유 계산이 두 벌이라 승인 카드는 「납기에서 뒤짐」, 처리 기록은 「… +0.26는 앞섬」(조사 고정)으로 달랐다."""
    o = {'id': 'b', 'scoreParts': {'delivery': -0.67, 'forecast': 0.26}}
    rec = {'id': 'a', 'scoreParts': {'delivery': 0, 'forecast': 0}}
    got = run(FILES, "out(hydApprove.partDiff(DATA.o, DATA.rec, []))", {'o': o, 'rec': rec})
    # 점수 항목의 이름은 무엇을 견준 축인지 말한다 — 「예측에서 앞섬」은 무엇의 예측인지 화면에 없었다(06 화면 훑기 2026-11-20). 순위 식의 그 항목은 예측 유온이 한계(55 ℃)에서 떨어진 여유다
    assert got == '납기에서 뒤짐 · 예측 유온 여유에서 앞섬'


def test_값을_바꿔_승인한_뒤에도_그_안이_거는_정비의_이름은_AI가_낸_안들에서_찾는다():
    """학생이 넣은 조치 방법은 화면의 이름 사전에 없다. 값을 바꿔 승인해 판단에 그 안 하나만 남으면, 정비의 이름이 승인한 안의 이름으로 바뀌었다."""
    wash = {'id': 'skill:mine-wash', 'sopId': 'SOP-MINE-2', 'name': '필터 세척', 'actions': []}
    night = {'id': 'skill:mine-night', 'sopId': 'SOP-MINE-1', 'name': '부하를 낮추고 야간 세척',
             'actions': [{'kind': 'command', 'code': 'LOAD_SET', 'param': 'load_pct', 'value': 75}, {'kind': 'transaction', 'code': 'WO_CREATE', 'value': 'SOP-MINE-2'}]}
    say = lambda d: run(FILES, "out(hydApprove.outlook({}, 'A', DATA.options[0], DATA, {}).lines.join(' '))", d)      # noqa: E731
    first = {'options': [night, wash]}
    assert '필터 세척 정비 요청을 등록합니다' in say(first) and say({'options': [night], 'original_decision': first}) == say(first)
    # 자기 절차의 정비를 함께 거는 안: 할 일은 그 절차의 이름이다 — 바꾼 부하는 정비팀이 할 일이 아니다(업무 시스템에 등록되는 이름도 그렇다)
    for value in ('SOP-MINE-1', None):
        own = dict(night, actions=[night['actions'][0], dict(night['actions'][1], value=value)])
        tuned = dict(own, name=own['name'] + '(부하 75 %로 바꿈)')
        assert '부하를 낮추고 야간 세척 정비 요청을 등록합니다' in say({'options': [tuned], 'original_decision': {'options': [own, wash]}})


@pytest.mark.parametrize('picked, tuned, chip, gap', [
    ('fan', '', True, False), ('fan', '(팬 속도 70 %로 바꿈)', False, False), ('wash', '', False, True),
], ids=['추천안 그대로', '추천안의 값을 바꿈', '다른 안'])
def test_둘째_승인자의_표는_앞사람이_고른_안을_AI의_추천안이라고_하지_않는다(picked, tuned, chip, gap):
    """앞사람이 예측을 다시 보고 승인하면 판단에는 그 안 하나만 남고 추천은 다시 매긴 1등이 된다. 표가 거기서 추천을 찾다 못 찾으면 첫 안을 추천으로 봐, AI 가 추천하지 않은 「쿨러 핀 세척」에 「추천안」이 붙었다."""
    cards = {'fan': {'id': 'fan', 'name': '팬 최대 운전', 'feasible': True, 'score': 3.38, 'actions': []}, 'wash': {'id': 'wash', 'name': '쿨러 핀 세척', 'feasible': True, 'score': 2.18, 'actions': []}}
    first = {'id': 'D-1', 'recommended': 'fan', 'options': list(cards.values()), 'explanation': 'AI 가 판단할 때의 설명'}
    again = {**first, 'recommended': 'wash' if picked == 'fan' else 'fan', 'options': [dict(cards[picked], name=cards[picked]['name'] + tuned)], 'explanation': '다시 계산한 설명', 'original_decision': first}
    text = run(FILES, r"out(hydApprove.choicesHtml(DATA.d, DATA.id, { pending: true, only: DATA.id }).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' '))", {'d': again, 'id': picked})
    assert ('추천안 ' in text.replace('추천안보다', '')) is chip and ('추천안보다 점수가 1.2 낮습니다' in text) is gap and 'AI 가 판단할 때의 설명' in text, text


def test_판단_서비스가_고른_1순위는_AI_추천이_아니라_추천안_1순위와_규칙_문장으로_말한다():
    """J4 D1(2026-11-01): 순위는 판단 서비스(DMN 결정표 + 순위 식)가 결정론으로 계산하는데 화면이 「AI 에이전트 추천」 · 「에이전트 설명 전문」이라
    불렀다. 선례는 지금 지식에 있는 것만 세므로(승인해도 늘지 않게 고정) 실제 승인 이력처럼 읽히지 않게 그 사실을 적는다(독립 검증 2026-11-02).
    2026-11-20: 같은 부품을 「판단 엔진」 · 「판단 시스템」 · 「판단 서비스」 세 이름으로 부르던 것을 시스템 구성 상자의 이름 「판단 서비스」 하나로,
    머리 「판단 엔진 1순위 (AI가 고른 원인 · 근거로 계산)」은 「추천안 (1순위)」로, 「미리 넣은 사례 기준」은 작업자 말이라 사실을 말하는 문장으로."""
    opt = {'id': 'skill:sop-cool-11', 'name': '팬 최대 운전', 'feasible': True, 'rank': 1, 'actions': [],
           'precedent': {'n': 2, 'share': 0.5, 'reasons': []}}
    d = {'id': 'D-1', 'recommended': 'skill:sop-cool-11', 'options': [opt], 'evaluation_mode': 'execution', 'execution_checked': True,
         'explanation': '1순위 팬 최대 운전.'}
    got = run(FILES, r"out(hydApprove.choicesHtml(DATA, null, { pending: true }).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' '))", d)
    assert '추천안' in got and '판단 서비스의 설명 전문' in got, got
    assert 'AI 에이전트 추천' not in got and '에이전트 설명 전문' not in got and '판단 엔진' not in got, got
    assert '과거 같은 선택 2건(지금 지식에 있는 선례만 셉니다 — 승인해도 늘지 않습니다)' in got, got


STALE = {'rule': 'forecast:model-unavailable', 'effect': 'EXCLUDE',
         'annotation': '현재 조치 예측을 확인할 수 없습니다: 설비 상태가 15초 전 값이라 지금 예측에 쓸 수 없습니다(15초 이내만) — 설비 시뮬레이터와 수집이 도는지 확인하고 다시 판단하세요'}
FOLLOW = {'rule': 'rule:ts1-hard', 'effect': 'EXCLUDE', 'annotation': '확인되지 않은 조건 (forecast_ts1): 예측 유온이 인터록 한계 이상이면 제외', 'unknown': ['forecast_ts1']}


def test_모든_안이_같은_까닭으로_제외되면_그_까닭을_한_번만_화면_말로_낸다():
    """독립 검토 가-3: 네 안이 같은 사유로 제외됐는데 같은 긴 문장이 네 번 되풀이되고 내부 이름(forecast_ts1)과 학생이 할 수 없는 지시가 나왔다."""
    d = {'recommended': None, 'options': [{'id': f's{i}', 'name': n, 'feasible': False, 'violations': [STALE, FOLLOW]} for i, n in enumerate(['팬 최대 운전', '쿨러 핀 세척'])]}
    got = run(FILES, "const s = hydApprove.noneSummary(DATA); out([s.same, s.reasons, hydApprove.noneHtml(DATA)])", d)
    assert got[0] is True
    assert got[1] == ['현재 조치 예측을 확인할 수 없습니다: 설비 상태가 15초 전 값이라 지금 예측에 쓸 수 없습니다(15초 이내만)']      # 운영자에게 하는 말 · 다른 값을 몰라 따라 걸린 규칙은 뺀다
    visible = got[2].split('<details')[0]      # 접기 밖(첫 화면)
    assert '팬 최대 운전' in visible and '쿨러 핀 세척' in visible
    assert 'forecast_ts1' not in visible and '시뮬레이터' not in visible and visible.count('설비 상태가 15초 전 값') == 0      # 까닭은 판의 머리가 한 번 말한다 — 안마다 되풀이하지 않는다
    assert got[2].count('forecast_ts1') == 2      # 원문은 접기 안에 그대로(안마다 한 번)


def test_안마다_제외된_까닭이_다르면_한_문장으로_뭉뚱그리지_않는다():
    other = {'rule': 'rule:role', 'effect': 'EXCLUDE', 'annotation': '정비 인력이 없습니다'}
    d = {'recommended': None, 'options': [{'id': 'a', 'name': '팬 최대 운전', 'feasible': False, 'violations': [STALE]}, {'id': 'b', 'name': '쿨러 핀 세척', 'feasible': False, 'violations': [other]}]}
    got = run(FILES, "const s = hydApprove.noneSummary(DATA); out([s.same, s.reasons, s.per.map(r => r.reasons)])", d)
    assert got[0] is False and got[1] == [] and got[2][1] == ['정비 인력이 없습니다']


def test_한_안이_같은_지표를_좋게도_나쁘게도_움직이면_두_칸에_모순되게_적지_않고_따로_말한다():
    """2026-12-23 포털 점검: 「팬 최대 운전과 부하 80 %」의 전력 사용량이 「좋아지는 것」과 「감수할 것」에 모두 나왔다(팬은 더 쓰고, 부하를 낮추면 덜 쓴다)."""
    gain = lambda n, c=False: {'name': n, 'conditional': c}
    both = {'id': 'b', 'name': '팬 최대 운전과 부하 80 %', 'feasible': True, 'kind': 'control', 'actions': [], 'gains': [gain('전력 사용량'), gain('인터록 여유'), gain('품질', True)],
            'losses': [gain('전력 사용량'), gain('생산량')]}
    d = {'id': 'D-1', 'recommended': 'b', 'options': [both]}
    want = [['좋아지는 것', '인터록 여유', ''], ['감수할 것', '생산량', ''], ['좋아지기도 나빠지기도 하는 것', '전력 사용량', '']]      # 값 칸에는 조건 없이 걸리는 것만, 까닭 줄에는 조건이 붙은 것도 따로
    facts, text = run(FILES, r"out([hydApprove.reasonFacts(DATA.options[0], DATA), hydApprove.whyLines(DATA.options[0], DATA).replace(/<\/span><span class=.opts-line.>/g, ' | ').replace(/<[^>]+>/g, '')])", d)
    assert facts == want, facts
    assert text == ' | '.join([f'{k} {v}' for k, v, _ in want] + ['조건에 따라 달라지는 것 — 품질']), text


def test_두_사람이_승인하고_미달이면_다시_판단하는_흐름도_저마다_자기_차례의_일을_말한다(monkeypatch):
    """2026-12-23 새 눈 검토: 승인(운전원) → 승인(팀장) → 냉각 명령 → 효과 확인 → 미달이면 다시 판단. 첫 승인의 문장이 다음 승인의 문장을 부르고, 그것이 되돌아온 길의 첫 승인을
    「다음 승인」으로 보고 다시 불러 끝나지 않았다(RangeError — 「내가 할 일」 판이 비었다). 팀장 판에는 「승인하면 운전원 승인으로」라고 나올 뻔했다."""
    from memory_world import COURSE, World, fan
    from procsvc import main
    from student_drawing import L, MSG, OK, make, report
    CO = COURSE["c3_cooling"][2]["tasks"]
    AGENT, APPROVE, COMMAND, OBSERVE = CO["T_agent"], CO["T_approve"], CO["T_cmd"], CO["T_reobs"]
    world = World(monkeypatch)
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "운전원 승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3), ("userTask", "A3", "팀장 승인", 1, 4), ("exclusiveGateway", "G2", "팀장도?", 1, 5),
         ("serviceTask", "C", "냉각 명령", 2, 6), ("serviceTask", "O", "효과 확인", 2, 7), ("exclusiveGateway", "H", "회복?", 2, 8), ("serviceTask", "R", "결과 보고", 2, 9), ("endEvent", "E", "끝", 2, 10),
         ("serviceTask", "X", "반려 보고", 0, 6), ("endEvent", "E2", "반려", 0, 7)]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("F4", "G", "A3", "승인"), ("FX", "G", "X", "반려"), ("F5", "A3", "G2"), ("F6", "G2", "C", "승인"), ("FZ", "G2", "X", "반려"),
         ("F7", "C", "O"), ("F8", "O", "H"), ("F9", "H", "R", "회복"), ("F10", "H", "A1", "미달"), ("F11", "R", "E"), ("FY", "X", "E2")]
    m = {"name": "두 승인 · 다시 판단", "start": {"kind": "alert", "patterns": ["COOLER_DEGRADATION"]}, "lanes": {}, "timers": {},
         "flows": {"F4": OK, "FX": {"default": True}, "F6": OK, "FZ": {"default": True}, "F9": {"op": "==", "value": True, "var": "recovered"}, "F10": {"default": True}},
         "tasks": {"A1": AGENT, "A2": APPROVE, "A3": dict(APPROVE, role="설비보전팀장"), "C": COMMAND, "O": OBSERVE, "R": report("정상", "회복"), "X": report("반려", "{approval_reason}")}}
    world.deploy(make("Process_d", "흐름", L, n, f, (), {"G": "FX", "G2": "FZ", "H": "F10"}), m, "Process_d")
    c = world.alert(); c.judge([fan()])
    view, d = (json.loads(json.dumps(x, ensure_ascii=False, default=str)) for x in (c.view, main.book[c.values["decision_id"]]))
    say = lambda step: run(FILES, "const r = hydApprove.outlook(DATA.def, DATA.step, DATA.d.options[0], DATA.d, {}); out([r.lines.join(' '), r.toast])", {"def": view["definition"], "step": step, "d": d})      # noqa: E731
    ids = {a["name"]: a["id"] for a in view["definition"]["activities"]}
    first, second = say(ids["운전원 승인"])[0], say(ids["팀장 승인"])[0]
    assert first.startswith("승인하면 팀장 승인으로 넘어갑니다. 그 승인까지 끝나면 쿨러 팬 속도를"), first
    assert second.startswith("승인하면 쿨러 팬 속도를") and "운전원 승인" not in second and "효과" in second, second
