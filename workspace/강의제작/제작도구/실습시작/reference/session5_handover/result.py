"""결과를 정해 둔 형식에 담는 코드 — make_result(answer, tool_runs)가 {이름: 값}을 돌려준다. 근거는 모델이 쓰지 않고, 이 코드가 실행 기록의 도구 결과에서
값과 그 값을 잰 시각을 그대로 옮긴다(모델이 숫자를 옮겨 적다 기준과 잰 값을 섞지 않게). 나머지는 모델의 마지막 답(JSON 객체)에서 받는다."""
import json
import re

EVIDENCE = '근거'
EXPECT = {'lt': '미만', 'gt': '초과', 'gte': '이상'}


def _answer(answer):
    """마지막 답 글에서 { … } 꼴의 결과를 읽는다(앞뒤에 글이나 ``` 울타리가 붙어도 된다). 읽을 수 없으면 그렇다고 멈춘다."""
    found = re.search(r'\{.*\}', answer or '', re.S)
    if not found:
        raise ValueError('마지막 답에서 { … } 꼴의 결과를 찾지 못했습니다')
    value = json.loads(found.group(0))
    if not isinstance(value, dict):
        raise ValueError('마지막 답의 결과가 {이름: 값} 꼴이 아닙니다')
    return value


def _evidence_line(v):
    if v.get('average') is None:
        seen = f'구간 {v["from"]} ~ {v["to"]}에 든 값 {v["count"]}개 가운데 품질이 좋은 값 {v["kept_good"]}개(뺀 값 {v["removed_not_good"]}개)'
        return (f'- {v["name"]}({v["tag"]}) — {v["result"]}: {seen}, 마지막으로 잰 좋은 값 {v["last_good_measured_at"] or "없음"} '
                f'(기준 {v["threshold"]} {EXPECT.get(v["expect"], v["expect"])}, 남아야 하는 좋은 값 {v["min_good_values"]}개)')
    return (f'- {v["name"]}({v["tag"]}) — {v["result"]}: 최근 {v["window_seconds"]}초 평균 {v["average"]} · 기준 {v["threshold"]} {EXPECT.get(v["expect"], v["expect"])} · '
            f'좋은 값 {v["kept_good"]}개(뺀 값 {v["removed_not_good"]}개) · 마지막으로 잰 시각 {v["last_good_measured_at"]}')


def _facts_line(v):
    f, src = v.get('넣은_입력_데이터') or v.get('모은_입력_데이터') or {}, v.get('입력_데이터를_읽은_곳') or {}
    said = []
    if '운전_모드' in f:
        said.append(f'운전 모드 {f["운전_모드"]} · 팬 100 % 연속 {f["팬100_연속_시간"]}시간 · 지금 설정 팬 {f["지금_설정"]["팬_속도"]} % · 부하 {f["지금_설정"]["펌프_부하"]} % · '
                    f'쿨러 상태 {f["쿨러_상태"]} ({src.get("운전_모드 · 팬100_연속_시간 · 지금_설정 · 쿨러_상태", "")})')
    if '주변_온도' in f:
        said.append(f'주변 온도 {f["주변_온도"]} ℃ ({src.get("주변_온도", "")})')
    if '시간당_생산량' in f:
        said.append(f'시간당 생산량 {f["시간당_생산량"]}개 · 납기까지 {f["납기까지_시간"]}시간 ({src.get("시간당_생산량 · 납기까지_시간", "")})')
    lines = [f'- 판단 기능에 넣은 입력 데이터: {x}' for x in said]
    answer = v.get('판단_기능이_낸_것') or {}
    for j in answer.get('후보마다_판정', []):
        lines.append(f'- 판단 기능 판정: {j["조치"]} 예상 유온 {j["예상_유온"]} ℃ → {j["판정"]}' + (f' {j["감점액"]:,.0f}원' if j['판정'] == '감점' else '')
                     + (f' ({", ".join(j["맞은_규칙"])})' if j['맞은_규칙'] else ''))
    return lines


def _deadline_lines(v):
    if not v.get('orders'):
        return [f'- 납기 기록: {v.get("note", "남은 생산 오더 없음")}']
    return [f'- 남은 생산 오더 {o["order_id"]}({o["item"]}, {o["quantity"]}개) 납기 {o["due_at"]} — {o["hours_to_due"]}시간 남음'
            + (' · 그 시각에 돌고 있던 오더' if o['running'] else '') + f' (납기 기록 {o["line"]}줄)' for o in v['orders']]


def evidence(tool_runs):
    """실행 기록의 도구 결과 → 근거 글(줄마다 「- 」). 같은 도구를 같은 값으로 여러 번 불렀으면 마지막 결과 하나만 옮긴다."""
    last = {}
    for r in tool_runs:
        if r['status'] == 'ok' and isinstance(r['result'], dict) and r['tool'] in ('compare_evidence', 'judge_actions', 'read_deadlines'):
            last[(r['tool'], json.dumps(r['arguments'], ensure_ascii=False, sort_keys=True))] = r
    lines = []
    for (tool, _), r in last.items():
        v = r['result']
        if tool == 'compare_evidence' and 'result' in v:
            lines.append(_evidence_line(v))
        elif tool == 'judge_actions' and ('넣은_입력_데이터' in v or '모은_입력_데이터' in v):
            lines += _facts_line(v)
        elif tool == 'read_deadlines' and 'orders' in v:
            lines += _deadline_lines(v)
    return '\n'.join(lines) or '없음 — 값을 읽은 도구 결과가 없다'


def make_result(answer, tool_runs):
    fields = _answer(answer)
    fields[EVIDENCE] = evidence(tool_runs)
    return fields
