"""학생 흐름의 AI 단계가 실제로 돌 때 저장된 답의 자리를 찾는 규칙(course_policy) — 검사가 통과시킨 것은 실행도 된다."""
from types import SimpleNamespace

import pytest

from procsvc import course_policy as CP

COURSE, PBL = CP.Policy(CP.Phase('course')), CP.Policy(CP.Phase('pbl', expires='2099-01-01T00:00:00+09:00'))


@pytest.mark.parametrize('did, tool, agent, pattern, drafts, slot', [
    ('Process_1', CP.DECIDE_TOOL, 'agent:cooling', 'COOLER_DEGRADATION', 0, 'c3_cooling/T_agent'),
    ('my_pm', CP.DECIDE_TOOL, 'agent:pm-plan', 'PM_DUE', 0, 'c3_pm/T_agent'),
    ('my_buy', CP.DECIDE_TOOL, 'agent:spare-buy', 'SPARE_BELOW_MIN', 0, 'c3_spare/T_agent'),
    ('my_shift', CP.HANDOVER_TOOL, 'agent:handover', None, 0, 'handover/draft-1'),
    ('my_shift', CP.HANDOVER_TOOL, 'agent:handover', None, 1, 'handover/draft-2'),              # 다시 써 오라고 되돌아온 두 번째 초안
    ('my_shift', CP.HANDOVER_TOOL, 'agent:handover', None, 7, 'handover/draft-3'),
    ('ShiftHandover', CP.HANDOVER_TOOL, 'agent:u-1', None, 0, 'handover/draft-1'),              # 내 에이전트를 제공 그림에
    ('my_shift', CP.HANDOVER_TOOL, 'agent:u-1', None, 0, 'handover/draft-1'),                   # 내 에이전트를 내가 그린 그림에(11회차, 사용자 2026-12-23)
    ('my_shift', CP.HANDOVER_TOOL, 'agent:u-1', None, 1, 'handover/draft-2'),
])
def test_고른_에이전트와_경보로_저장된_답의_자리를_찾는다(did, tool, agent, pattern, drafts, slot):
    assert COURSE.ai_slot(did, 'any', {'pattern': pattern}, tool=tool, agent=agent, drafts=drafts) == slot
    assert PBL.ai_slot(did, 'any', {'pattern': pattern}, tool=tool, agent=agent, drafts=drafts) is None      # PBL 은 늘 실제 AI


@pytest.mark.parametrize('did, tool, agent, pattern', [
    ('Process_1', CP.DECIDE_TOOL, 'agent:cooling', 'PM_DUE'), ('Process_1', CP.DECIDE_TOOL, 'agent:u-1', 'COOLER_DEGRADATION'), ('Process_1', CP.DECIDE_TOOL, 'agent:cooling', None),
    ('Process_1', 'formHandler:u_A1', 'agent:cooling', 'COOLER_DEGRADATION'),
    ('anomaly_response', CP.DECIDE_TOOL, 'agent:cooling', 'COOLER_DEGRADATION'), ('manual_golden_check', 'formHandler:x', 'sys:agent', None),
])
def test_저장된_답이_없으면_비용이_드는_실행을_열지_않는다(did, tool, agent, pattern):
    with pytest.raises(CP.AccessDenied, match='PBL 기간'):
        COURSE.ai_slot(did, 'any', {'pattern': pattern}, tool=tool, agent=agent)


def test_기본_제공_흐름의_자리와_질문_규칙은_그대로다():
    assert COURSE.ai_slot('c3_cooling', 'T_agent') == 'c3_cooling/T_agent' and COURSE.ai_slot('shift_handover', 'task:draft-r2') == 'handover/draft-2'
    activity = next(t for (d, t), s in CP.AI_SLOTS.items() if s == 'question')
    assert COURSE.ai_slot('ask_agent', activity, {'question': '유온은?'}) == 'question'
    with pytest.raises(CP.AccessDenied, match='질문은 1~'):
        COURSE.ai_slot('ask_agent', activity, {'question': ' '})


def test_자리마다_그_자리를_원래_맡는_에이전트를_안다():
    """다른 에이전트가 맡은 실행에 저장된 답이 나가면 워커가 그렇다고 말한다 — 그 기준이 되는 표."""
    assert CP.SLOT_AGENTS == {'c3_cooling/T_agent': 'agent:cooling', 'c3_pm/T_agent': 'agent:pm-plan', 'c3_spare/T_agent': 'agent:spare-buy', 'question': 'sys:agent',
                              'handover/draft-1': 'agent:handover', 'handover/draft-2': 'agent:handover', 'handover/draft-3': 'agent:handover'}


def test_다시_쓴_초안의_차례는_같은_세대에서_끝난_초안으로_센다():
    def row(i, status, generation=0, tool=CP.HANDOVER_TOOL):
        return {'id': i, 'proc_inst_id': 'p', 'tool': tool, 'status': status, 'generation': generation}
    rows = [row('a', 'DONE'), row('b', 'CANCELLED'), row('c', 'DONE', tool='formHandler:handover_sender'), row('d', 'IN_PROGRESS')]
    repo = SimpleNamespace(list_workitems=lambda proc_inst_id, limit: rows)
    assert CP.earlier_drafts(repo, rows[-1]) == 1
    assert CP.earlier_drafts(repo, row('e', 'IN_PROGRESS', generation=1)) == 0                 # 다시 수행은 같은 초안을 새로 하는 것이다
    assert CP.earlier_drafts(repo, row('f', 'IN_PROGRESS', tool=CP.DECIDE_TOOL)) == 0
