"""단계 상세(it/portal/www/taskDetail.js) — 옆 판의 「받은 값 · 넘긴 값」 보기가 그리는 값."""
from www_node import run

FILES = ['ui.js', 'plainWords.js', 'trace.js', 'instanceSteps.js', 'approvalCard.js', 'taskDetail.js']

#: 판단 서비스가 판단을 등록할 때 다시 한 진단(판단 기록 origin.diagnosis — dmn-mcp _submitted_diagnosis 의 칸)
SERVER = {'top_cause': 'cause:cooler-fin-fouling', 'failure_mode': 'fm:cooler-cooling-loss',
          'causes': [{'id': 'cause:cooler-fin-fouling', 'name': '쿨러 핀 오염', 'score': 0.6, 'prior': 0.6, 'failureModeId': 'fm:cooler-cooling-loss',
                      'symptoms': ['냉각 효율 저하'], 'rules': [],
                      'evidence': [{'id': 'evd:ce-low', 'name': '냉각 효율 저하', 'tag': 'CE', 'expect': 'lt', 'threshold': 70,
                                    'value': 46.2, 'passed': True, 'status': 'PASS'}]}]}
#: AI 에이전트가 결과 칸에 옮겨 적으며 바꾼 원인 진단 결과
WRITTEN = {'topCause': 'cause:invented', 'causes': [{'id': 'cause:invented', 'name': '지어낸 원인', 'score': 0.9, 'prior': 0.9,
                                                     'evidence': [{'id': 'evd:x', 'name': '지어낸 근거', 'tag': 'TS1', 'value': 99.9, 'passed': True}]}]}


def test_원인_진단_결과의_요약은_판단_서비스가_다시_한_진단으로_말하고_AI가_옮겨_적은_글을_사실로_적지_않는다():
    """2026-11-22 탐사 N1 · F2: 표가 AI 가 옮겨 적은 원인 진단 결과(guide_card)를 원인으로 보였다 — 서버가 대조하지 않은 글이다. 원인은 판단 기록의 서버 진단으로만 말하고,
    판단을 등록하지 않은 단계는 AI 가 적은 것이라는 사실만 말한다(글은 원문 접기에만)."""
    got = run(FILES, "out([hydTaskDetail.brief('guide_card', DATA.w, { origin: { diagnosis: DATA.s } }), hydTaskDetail.brief('guide_card', DATA.w, null)])", {'w': WRITTEN, 's': SERVER})
    assert got[0] == '원인 쿨러 핀 오염' and got[1].startswith('AI 에이전트가 적은 진단 결과입니다') and '지어낸' not in ' '.join(got), got
