"""저장된 AI 답이 말하는 값과 이 PC의 지금 값이 다를 때의 안내가 승인 카드에서 어떻게 읽히는가. 문장은 실제 재생기(worker/ai_replay.py)가 저장소의 저장된 답으로 만들고,
화면은 실제 파일을 브라우저에 싣는다(case_world — 서버 답만 대역)."""
import copy

import pytest

import case_world as S
from test_ai_replay import COURSE, _now_view, _recorded, ai_replay
from test_www_case_screen import browser, case      # noqa: F401 — 같은 브라우저 · 같은 여는 길


def pm_notice():
    """정기 정비를 새로 시작한 기본 상태(씰 키트 7개)에서 저장된 답(1개일 때)을 냈을 때."""
    old, seen = _recorded('c3_pm/T_agent', 'submit_decision'), _recorded('c3_pm/T_agent', 'evaluate_cards')
    now = copy.deepcopy(_now_view(seen, keep=[o['id'] for o in ai_replay._created(seen)['options']], drop_rules=('rule:pm-seal-kit-reorder-warning', 'rule:pm-bundled-seal-kit-shortage')))
    now['document'].update(recommended=ai_replay._created(old)['recommended'], facts=dict(now['document']['facts'], spare_available=7))
    gap = ai_replay.decision_gap(old, now, seen)
    return ai_replay.notice_parts({'library': COURSE, 'rules': gap['rules'], 'facts': gap['facts'], 'gone': []})


def handover_notice():
    return ai_replay.notice_parts({'library': COURSE, 'typed': [('shift_label', '다음 교대', '야간 → 주간')], 'reads': [
        ('업무 DB 조회(ent.assets)', None), ('업무 DB 조회(ent.work_orders)', (2, 5)), ('업무 DB 조회(ent.spare_stock · ent.parts)', (4, 4)),
        ('업무 DB 조회(ent.purchase_requests · ent.goods_receipts)', (2, 3)), ('시계열 DB 조회(public.tag_1s)', (19, 19))]})


def mine_notice():
    return ai_replay.notice_parts({'library': COURSE, 'reads': [('업무 DB 조회(ent.work_orders)', (2, 5))]}, ('내 교대 에이전트', ['my-shift-check']))


def noticed(view, step, parts):
    pid = view['instance']['proc_inst_id']
    at = next(e['timestamp'] for e in reversed(view['events']) if e['todo_id'] == f'{pid}#{step}')
    view['events'] = [e for e in view['events'] if (e.get('data') or {}).get('type') != 'notice']      # 장면에 원래 있던 안내는 빼고 이 안내 하나만
    view['events'].append({'id': 'ev-notice', 'job_id': 'n9', 'todo_id': f'{pid}#{step}', 'proc_inst_id': pid, 'crew_type': 'agent', 'event_type': 'task_working', 'timestamp': at,
                           'data': {'type': 'notice', 'kind': 'replay', 'content': ' '.join(t for _, t in parts), 'parts': [{'kind': k, 'text': t} for k, t in parts]}})


PM_LINES = ['씰 키트 가용 재고: AI가 판단할 때 1개, 지금 7개.',
            'AI가 판단할 때 「같은 기종 두 대 묶어 시행」을 제외한 규칙이 지금은 걸리지 않습니다: 「두 대를 묶어 시행하려면 씰 키트가 2개 이상 있어야 한다」.',
            'AI가 판단할 때 조치 후보 4개 모두에 붙었던 경고가 지금은 없습니다: 「씰 키트 가용 재고가 3개 미만이면 출고 뒤 재주문점(2개) 아래로 내려가므로 제안에 구매 경보 예정을 표시한다」.']
SHIFT_LINES = ['인계할 교대: AI가 글을 쓸 때 「다음 교대」, 지금 「야간 → 주간」.', '정비 요청 기록: AI가 글을 쓸 때 2건, 지금 5건.', '예비품 재고 · 부품 기록: 4건으로 같지만, 적힌 값이 AI가 글을 쓸 때와 다릅니다.',
               '구매 요청 · 입고 기록: AI가 글을 쓸 때 2건, 지금 3건.', '센서 기록: 19건으로 같지만, 적힌 값이 AI가 글을 쓸 때와 다릅니다.']


@pytest.mark.parametrize('scene, step, parts, lines', [('정비승인', 'T_agent', pm_notice, PM_LINES), ('인계검토', 'A1', handover_notice, SHIFT_LINES)], ids=['정기 정비 승인', '교대 인계자 검토'])
def test_저장된_답과_지금_값이_다른_곳은_하나가_한_줄이고_센_수와_같다(case, scene, step, parts, lines):      # noqa: F811
    """2026-12-23 화면 검토 1-23: 「다른 곳 1건 보기」를 열면 안 넷과 규칙 다섯이 세미콜론으로 이어진 열 줄 가까운 덩어리였다."""
    c = case(scene)
    noticed(c.w.view, step, parts())
    c.open()
    fold = c.p.locator('#todoPanel .turn details.fold', has_text='다른 곳').first
    assert fold.locator('summary').inner_text().strip() == f'다른 곳 {len(lines)}건 보기'
    fold.locator('summary').click()
    c.p.wait_for_function("[...document.querySelectorAll('#todoPanel .turn-notice-line')].every(n => n.innerText.trim())")      # 접기는 바로 열리고 속 글은 다음 장면에 그려진다
    assert [x.strip() for x in fold.locator('.turn-notice-line').all_inner_texts()] == lines
    assert not c.errors, c.errors


def test_내_에이전트가_맡은_인계안을_읽고_고르는_자리에_저장된_답이라는_말이_접히지_않고_보인다(case):      # noqa: F811
    """11회차: 키 없는 PC에서는 내 스킬을 어떻게 적어도 같은 인계안이 나온다. 그 말이 AI 단계의 옆 판에만 있으면, 인계안을 읽고 [전달]을 고르는 사람은 모르고 지나간다."""
    c = case('인계검토')
    noticed(c.w.view, 'A1', mine_notice())
    c.open()
    lines = [x.strip() for x in c.p.locator('#todoPanel .turn .turn-notice').all_inner_texts()]
    assert lines == ['AI 키가 없을 때 쓰는 재생 모드에서는 저장된 답이 나옵니다. 이 글과 실행 기록은 「내 교대 에이전트」(스킬: my-shift-check)에서 나온 것이 아니어서, 목표나 스킬을 고쳐도 같은 답을 냅니다. '
                     '적은 대로 일하는지는 실제 AI로 실행할 때 확인할 수 있습니다.', 'AI가 쓴 글에 지금 값과 다른 곳이 있습니다.'], lines
    assert c.p.locator('#todoPanel .turn .turn-notice').first.is_visible() and c.p.locator('#todoPanel .turn details.fold', has_text='다른 곳 1건').count() == 1
    assert not c.errors, c.errors
