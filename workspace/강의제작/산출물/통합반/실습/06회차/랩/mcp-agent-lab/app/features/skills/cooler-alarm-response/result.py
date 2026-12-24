"""결과를 정해 둔 형식에 담는 코드 — make_result(answer, tool_runs)가 {이름: 값}을 돌려준다. 근거는 모델이 쓰지 않고, 이 코드가 실행 기록의 도구 결과에서
값과 그 값을 잰 시각을 그대로 옮긴다(모델이 숫자를 옮겨 적다 기준과 잰 값을 섞지 않게). 사람이 정할 것도 모델이 쓰지 않고, 이 코드가 판단 기능이 해도 된다고
낸 조치(순위)와 그 조치마다 매뉴얼의 승인 줄(「승인: …」 · 절의 「승인은 …이 한다」)을 옮긴다(모델이 쓰면 자료에 없는 승인자를 지어낼 수 있다).
나머지는 모델의 마지막 답(JSON 객체)에서 받는다."""
import json
import re
from pathlib import Path

EVIDENCE = '근거'
DECIDE = '사람이 정할 것'
EXPECT = {'lt': '미만', 'lte': '이하', 'gt': '초과', 'gte': '이상'}


def _answer(answer):
    """마지막 답 글에서 { … } 꼴의 결과를 읽는다(앞뒤에 글이나 ``` 울타리가 붙어도 된다). 읽을 수 없으면 그렇다고 멈춘다."""
    found = re.search(r'\{.*\}', answer or '', re.S)
    if not found:
        raise ValueError('마지막 답에서 { … } 꼴의 결과를 찾지 못했습니다')
    value = json.loads(found.group(0))
    if not isinstance(value, dict):
        raise ValueError('마지막 답의 결과가 {이름: 값} 꼴이 아닙니다')
    return value


def _evidence_lines(v):
    """값 도구가 원인 후보 하나에 돌려준 결과 → 그 원인의 결과 한 줄과, 그 아래 증거마다 한 줄. 무엇을 재는지와 단위는 도구가 그래프에서 읽어 준 그대로 붙인다."""
    lines = [f'- 원인 후보 {v["name"]}({v["cause"]}) — {v["result"]}']
    for e in v['evidence']:
        unit = f' {e["unit"]}' if e.get('unit') else ''
        what = f'{e["measures"]} {e["tag"]}' if e.get('measures') else e['tag']
        rule = f'기준 {e["threshold"]}{unit} {EXPECT.get(e["expect"], e["expect"])}'
        if e.get('average') is None:
            seen = f'구간 {e["from"]} ~ {e["to"]}에 든 값 {e["count"]}개 가운데 품질이 좋은 값 {e["kept_good"]}개(뺀 값 {e["removed_not_good"]}개)'
            lines.append(f'  - {e["name"]}({what}) — {e["result"]}: {seen}, 마지막으로 잰 좋은 값 {e["last_good_measured_at"] or "없음"} '
                         f'({rule}, 남아야 하는 좋은 값 {e["min_good_values"]}개)')
        else:
            lines.append(f'  - {e["name"]}({what}) — {e["result"]}: 최근 {e["window_seconds"]}초 평균 {e["average"]}{unit} · {rule} · '
                         f'좋은 값 {e["kept_good"]}개(뺀 값 {e["removed_not_good"]}개) · 마지막으로 잰 좋은 값 {e["last_good_measured_at"]}')
    return lines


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
    """실행 기록의 도구 결과 → 근거 글(줄마다 「- 」, 원인 후보의 증거는 그 원인 줄 아래 「  - 」). 같은 도구를 같은 값으로 여러 번 불렀으면 마지막 결과 하나만 옮긴다."""
    last = {}
    for r in tool_runs:
        if r['status'] == 'ok' and isinstance(r['result'], dict) and r['tool'] in ('compare_evidence', 'judge_actions', 'read_deadlines'):
            last[(r['tool'], json.dumps(r['arguments'], ensure_ascii=False, sort_keys=True))] = r
    lines = []
    for (tool, _), r in last.items():
        v = r['result']
        if tool == 'compare_evidence' and 'result' in v:
            lines += _evidence_lines(v)
        elif tool == 'judge_actions' and ('넣은_입력_데이터' in v or '모은_입력_데이터' in v):
            lines += _facts_line(v)
        elif tool == 'read_deadlines' and 'orders' in v:
            lines += _deadline_lines(v)
    return '\n'.join(lines) or '없음 — 값을 읽은 도구 결과가 없다'


def _manuals():
    """랩의 data/manuals/ 폴더 — 이 파일에서 위로 올라가며 찾는다. 없으면 그렇다고 멈춘다(승인자를 지어내지 않게)."""
    for folder in Path(__file__).resolve().parents:
        if (folder / 'data/manuals').is_dir():
            return folder, folder / 'data/manuals'
    raise ValueError('data/manuals 폴더를 찾지 못해 매뉴얼의 승인 줄을 읽을 수 없습니다')


def approvals():
    """매뉴얼마다 조치 방법(### SOP-… 이름) → (이름, 승인하는 사람, 파일:줄). 조치 절의 「승인: …」 줄이 먼저이고, 없으면 그 조치가 든 절(##)의
    「승인은 …이(가) 한다」 문장을 쓴다. 둘 다 없는 조치는 넣지 않는다(승인자를 지어내지 않는다)."""
    root, folder = _manuals()
    found = {}
    for path in sorted(folder.glob('*.md')):
        rel = path.relative_to(root).as_posix()
        section, sops = None, []
        for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            head = re.match(r'^(#{2,3})\s+(\S+)\s*(.*)$', line)
            if head and head[1] == '##':
                section, sops = None, []
            elif head and head[2].startswith('SOP-'):
                sops.append(head[2])
                found.setdefault(head[2], [head[3].strip(), None, None])
            own = re.match(r'^승인\s*:\s*([^.。]+)', line.strip())
            if own and sops:
                found[sops[-1]][1:] = [own[1].strip(), f'{rel}:{number}']
            whole = re.search(r'승인은\s*(.+?)(?:이|가)\s*한다', line)
            if whole and not sops:
                section = (whole[1].strip(), f'{rel}:{number}')
            if section and sops and found[sops[-1]][1] is None:
                found[sops[-1]][1:] = list(section)
    return {sop: tuple(v) for sop, v in found.items() if v[1]}


def decisions(tool_runs):
    """사람이 정할 것 — 판단 기능이 해도 된다고 낸 조치(순위 차례) 가운데 고를 것과, 그 조치마다 매뉴얼에 적힌 승인하는 사람. 판단 기능의 순위가
    실행 기록에 없으면 정할 것을 지어내지 않고 그렇다고 적는다."""
    ranked = None
    for r in tool_runs:
        if r['status'] == 'ok' and r['tool'] == 'judge_actions' and isinstance(r['result'], dict):
            answer = r['result'].get('판단_기능이_낸_것') or {}
            if isinstance(answer.get('순위'), list):
                ranked = answer['순위']
    if not ranked:
        return '판단 기능이 낸 순위가 실행 기록에 없어 고를 조치를 정하지 못했다 — 아침 담당이 판단 기능부터 다시 돌려 본다'
    table = approvals()
    names = [f'{x["조치"]} {table[x["조치"]][0]}'.strip() if x['조치'] in table else x['조치'] for x in ranked]
    pick = (f'고를 것: {" · ".join(names)} 가운데 무엇을 할지(판단 기능이 해도 된다고 낸 순위 차례)' if len(names) > 1
            else f'고를 것: {names[0]} — 할지 말지(판단 기능이 해도 된다고 낸 조치는 이것 하나)')
    by_role = {}
    for x in ranked:
        who, where = table[x['조치']][1:] if x['조치'] in table else ('매뉴얼에 승인 줄이 없음 — 아침 담당이 확인', '')
        by_role.setdefault(who, []).append((x['조치'], where))
    said = [f'{" · ".join(s for s, _ in v)} — {who}' + (f'({_places(w for _, w in v)})' if any(w for _, w in v) else '') for who, v in by_role.items()]
    return f'{pick} · 승인: {" / ".join(said)}'


def _places(spots):
    """['data/manuals/a.md:56', 'data/manuals/a.md:64'] → 'data/manuals/a.md:56 · 64'(같은 파일의 줄은 한데 모은다)."""
    files = {}
    for spot in spots:
        if spot:
            name, _, line = spot.rpartition(':')
            files.setdefault(name, []).append(line)
    return ' · '.join(f'{name}:{" · ".join(dict.fromkeys(lines))}' for name, lines in files.items())


def make_result(answer, tool_runs):
    fields = _answer(answer)
    fields[EVIDENCE] = evidence(tool_runs)
    fields[DECIDE] = decisions(tool_runs)
    return fields
