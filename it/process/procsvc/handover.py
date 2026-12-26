"""Shift handover contracts. Confirmation records communication, never repairs."""
from copy import deepcopy
from datetime import datetime
import json
import re

from hydcommon import topics
from hydcommon.timeutil import korea_text
from hydcommon.words import josa, particle

from . import ask

DEFINITION_ID = 'shift_handover'
DRAFT = 'shift-handover-draft-v1'
SENDER = 'shift-handover-sender-v1'
RECEIVER = 'shift-handover-receiver-v1'
#: 확인 항목의 이름표(결과 JSON 이 쓰는 값) → 사람이 부르는 이름. 맨 앞이 화면(taskDetail.js)과 지시가 쓰는 이름이다. 이름표 자리에 이 이름을 적어도 같은 항목으로 읽는다(tidy)
AREAS = {'equipment': ('설비 상태', '설비'), 'work_orders': ('정비 요청', '작업지시', '열린 작업지시'),
         'parts': ('부품 · 재고', '부품과 재고', '부품 및 재고', '부품', '재고'), 'work_notes': ('작업 메모', '메모')}
STATES = {'observed': ('확인함', '확인됨'), 'needs_check': ('확인 필요',), 'conflict': ('기록이 서로 다름', '불일치')}
READ = ('finding', 'next_action')      # 요약(handover_summary)과 함께 사람이 읽는 칸


def label_text(table) -> str:
    """적을 이름표와 그 뜻 한 줄: "equipment"(설비 상태), "work_orders"(정비 요청) … — 지시(result_correction)와 돌려보내는 까닭이 같은 줄을 쓴다."""
    return ', '.join(f'"{key}"({names[0]})' for key, names in table.items())


def _label(table, wrote):
    """이름표 자리에 적은 글 → 이름표(모르는 글이면 적은 그대로). 뜻을 적거나, 지시가 보인 꼴대로 둘을 함께 적어도("equipment"(설비 상태)) 알아본다."""
    if not isinstance(wrote, str):
        return wrote
    bare = lambda text: re.sub(r'[\s·_/"\'()-]', '', text).lower()
    known = {bare(name): key for key, names in table.items() for name in (key, *names)}
    head, _, rest = wrote.partition('(')
    return next((known[bare(text)] for text in (wrote, head, rest) if bare(text) in known), wrote)


#: 시작 칸 → (화면 이름, 글자 한도)
START_LIMITS = {'asset': ('설비', 80), 'shift_label': ('인계할 교대', 120), 'as_of': ('기준 시각', 80), 'work_notes': ('작업 메모', 4000)}
START_INPUTS = frozenset(START_LIMITS)


def optional_inputs(form):
    contract = (form or {}).get('contract')
    return {'sender_notes', 'receiver_notes'} if contract == DRAFT else {'receiver_notes'} if contract == SENDER else set()


def validate_start(values):
    """교대 인계안이 읽는 시작 값 넷을 본다. 학생이 시작 칸을 더 만든 것(점검자 …)은 그 흐름의 시작 폼이 본다(instances.start_definition) — 전에는 넷과
    똑같아야 받아서, 칸을 하나 더 만든 흐름은 등록은 되는데 시작이 되지 않았다."""
    if not isinstance(values, dict):
        raise ValueError('시작 값을 읽을 수 없습니다')
    for key, (name, maximum) in START_LIMITS.items():
        value = values.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{josa(name, '을')} 적으세요")
        if len(value) > maximum:
            raise ValueError(f"{josa(name, '은')} {maximum:,}자까지 적습니다(지금 {len(value):,}자)")
    if values['asset'].strip() not in topics.ASSETS:
        raise ValueError(f"「{values['asset']}」{particle(values['asset'], '은')} 없는 설비입니다. {' · '.join(topics.ASSETS)} 가운데 하나를 고르세요")
    try:
        moment = datetime.fromisoformat(values['as_of'].replace('Z', '+00:00'))
        if moment.utcoffset() is None: raise ValueError()
    except ValueError:
        raise ValueError('기준 시각을 읽을 수 없습니다. 날짜와 시각을 다시 고르세요(예: 2026-10-27T18:00:00+09:00)') from None


#: 도구가 준 시각 하나(2026-03-03T17:10:07.42Z · 2026-03-03 17:10:07 UTC · …+09:00). 바로 뒤 괄호에 같은 시각을 다시 적은 것((UTC) · (02:10 KST))까지 한 덩어리다
_STAMP = re.compile(r'(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)(Z| ?UTC(?![A-Za-z0-9_+-])|[+-]\d{2}:?\d{2})(?:\s*\([^()]*(?:UTC|KST|표준시|한국 ?시[각간])[^()]*\))?')
_KST = re.compile(r'(\d{1,2}:\d{2}(?::\d{2})?) ?(?:\(KST\)|KST)(?![A-Za-z])')


def _korea_times(text):
    def korea(m):
        at = f"{m[1]}T{m[2]}{'+00:00' if m[3].strip() in ('Z', 'UTC') else m[3]}"
        said = korea_text(at)
        return m[0] if said == at else said      # 읽을 수 없는 시각(13월)은 적은 그대로
    return _KST.sub(r'\1', _STAMP.sub(korea, text))


def _reading(output, change):
    """사람이 읽는 칸의 글마다 change 를 한 인계안(원래 것은 그대로 둔다). 글이 아닌 값은 건드리지 않는다 — 꼴은 validate_result 가 본다."""
    said = lambda box, fields: dict(box, **{k: change(box[k]) for k in fields if isinstance(box.get(k), str)})
    checks = output.get('checks')
    out = said(output, ('handover_summary',))
    return dict(out, checks=[said(c, READ) if isinstance(c, dict) else c for c in checks]) if isinstance(checks, list) else out


def tidy(form, output):
    """AI 가 낸 인계안에서 기계가 정확히 풀 수 있는 것을 푼다.
    ① 이름표 자리의 한국어 이름 → 이름표: 학생이 스킬에 「영어를 쓰지 마」라고만 적어도 AI 는 이름표까지 한국어로 적고, 같은 까닭으로 세 번 돌려보내져 멈췄다(2026-12-26 11회차).
       표에 없는 말은 바꾸지 않는다 — validate_result 가 무엇이 틀렸는지 말한다.
    ② 사람이 읽는 칸의 세계 표준시 → 한국 시각: 아홉 시간을 더하는 일을 AI 에게 맡기지 않는다. 근거(evidence)의 원문은 그대로다."""
    if (form or {}).get('contract') != DRAFT or not isinstance(output, dict):
        return output
    out = _reading(output, _korea_times)
    if isinstance(out.get('checks'), list):
        out['checks'] = [dict(c, **{k: _label(table, c[k]) for k, table in (('area', AREAS), ('state', STATES)) if k in c}) if isinstance(c, dict) else c for c in out['checks']]
    return out


#: 사람이 읽는 칸에 있으면 읽히지 않는 글자: 표 · 열 · 도구 이름(밑줄로 이은 영문) · 정비 시간 번호 · 지식 지도의 id · 줄여 적은 세계 표준시. 정비 요청 · 발주 · 부품 번호와 설비 이름은
#: 사람이 찾아볼 이름이라 넣지 않는다. 밑줄로 이었어도 끝이 숫자뿐이면 번호로, 뒤에 확장자가 붙으면 파일 이름으로 본다(학생 시스템의 wo_1023 · report_3.xlsx). 한글이 바로 붙어도 찾는다
_RAW = re.compile(r'(?<![A-Za-z0-9_.])ent\.[a-z_]+|(?<![A-Za-z0-9_])[a-z][a-z0-9]*(?:_+[a-z0-9]+)*_+[a-z0-9]*[a-z][a-z0-9]*(?![A-Za-z0-9_]|\.[A-Za-z0-9])'
                  r'|(?<![A-Za-z0-9-])MW-[A-Z0-9]+(?:-[A-Z0-9]+)+|(?<![A-Za-z0-9_])[a-z]+:[a-z0-9]+(?:-[a-z0-9]+)+|(?<![\dT:])\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z| ?UTC)(?![A-Za-z0-9_+-])')


def raw_words(output) -> dict[tuple[str, str], list[str]]:
    """사람이 읽는 글마다 tidy 가 풀지 못하고 남은 표 · 열 이름과 줄여 적은 세계 표준시: {(이름표 · 요약은 빈 글, 칸): 남은 글자}. 형식 검사가 아니다 — 워커가 같은 대화에서 그 글만
    한 번 다시 받고(runner._reword), 그래도 남으면 낸 그대로 받는다. 지시와 스킬에 「영어 이름은 근거에만 적는다」가 있어도 실제 AI 는 두 번 다 글에 옮겨 적었다(2026-12-26 11회차)."""
    checks = output.get('checks') if isinstance(output.get('checks'), list) else []
    texts = {('', 'handover_summary'): output.get('handover_summary')}
    texts |= {(str(_label(AREAS, c.get('area'))), k): c.get(k) for c in checks if isinstance(c, dict) for k in READ}
    return {at: words for at, text in texts.items() if isinstance(text, str) and (words := list(dict.fromkeys(_RAW.findall(_korea_times(text)))))}


def with_wording(output, again, places):
    """output 에서 places(raw_words 의 자리)의 글만 again 의 글로 바꾼 인계안. 다른 글과 근거 · 이름표 · 상태는 output 그대로다 — 글을 다듬다가 사실이나 줄 나눔이 바뀌지 않게.
    그 자리의 글이 다 오지 않았으면 ValueError."""
    checks = again.get('checks') if isinstance(again.get('checks'), list) else []
    box = {(str(_label(AREAS, c.get('area'))), k): c.get(k) for c in checks if isinstance(c, dict) for k in READ} | {('', 'handover_summary'): again.get('handover_summary')}
    lacking = [' '.join(at).strip() for at in places if not isinstance(box.get(at), str) or not box[at].strip()]
    if lacking:
        raise ValueError(f"다시 달라고 한 글이 오지 않았습니다: {', '.join(lacking)}")
    put = lambda area, holder, fields: dict(holder, **{k: box[(area, k)] for k in fields if (area, k) in places})
    return put('', dict(output, checks=[put(str(_label(AREAS, c.get('area'))), c, READ) for c in output['checks']]), ('handover_summary',))


def validate_result(form, inst, output):
    contract = (form or {}).get('contract')
    if contract == DRAFT:
        # The worker adds transport text/session metadata after reading the
        # structured result. These are not process-variable declarations.
        if set(output) - {'text', 'cliagents_session_id'} != {'handover_summary', 'checks', 'evidence'}:
            raise ValueError('인계안은 handover_summary·checks·evidence만 제출하세요')
        checks, evidence = output['checks'], output['evidence']
        wrote = [c.get('area') if isinstance(c, dict) else c for c in checks] if isinstance(checks, list) else checks
        if not isinstance(checks, list) or len(checks) != 4 or any(not isinstance(c, dict) for c in checks) or set(map(str, wrote)) != set(AREAS):
            raise ValueError(f'checks는 네 항목이고, area에는 다음 넷을 각각 한 번씩 따옴표 안의 글자 그대로 적습니다: {label_text(AREAS)}. 화면이 항목을 찾는 이름표라 '
                             f"한국어로 바꾸지 않습니다. 지금 적은 것: {json.dumps(wrote, ensure_ascii=False)[:300]}")
        if not isinstance(evidence, list) or len(evidence)>40:
            raise ValueError('조회 근거는 40개 이하 목록이어야 합니다')
        if evidence:
            ask.validate_answer(dict(status='answered', answer=output['handover_summary'], evidence=evidence))
        for check in checks:
            where, fields = check['area'], {'area', 'state', 'finding', 'next_action', 'evidence_indices'}
            if set(check) != fields:
                raise ValueError(f'{where} 항목에는 area·state·finding·next_action·evidence_indices 다섯 칸만 있어야 합니다(빠진 칸: {sorted(fields - set(check))}, 더 적은 칸: {sorted(set(check) - fields)})')
            if not isinstance(check['state'], str) or check['state'] not in STATES:
                raise ValueError(f"{where} 항목의 state에는 다음 가운데 하나를 따옴표 안의 글자 그대로 적습니다: {label_text(STATES)}. 지금 적은 것: {str(check['state'])[:80]!r}")
            if any(not isinstance(check[k], str) or not check[k].strip() or len(check[k])>2000 for k in ('finding', 'next_action')):
                raise ValueError('확인 사실과 다음 근무자가 확인할 일을 구체적으로 적으세요')
            refs = check['evidence_indices']
            if not isinstance(refs, list) or any(type(i) is not int or not 0 <= i < len(evidence) for i in refs):
                raise ValueError('근거 번호는 evidence의 0부터 시작하는 유효한 번호여야 합니다')
            if check['state'] != 'needs_check' and check['area'] != 'work_notes' and not refs:
                raise ValueError('조회 근거가 없으면 확인 필요(needs_check)로 남기세요')
    elif contract in (SENDER, RECEIVER):
        prefix = 'sender' if contract == SENDER else 'receiver'
        decision = output.get(prefix+'_decision')
        choices = ('approve', 'revise', 'reject') if contract == SENDER else ('confirm', 'revise')
        if decision not in choices:
            raise ValueError('검토 결과를 다시 고르세요')
        note = output.get(prefix+'_notes')
        if not isinstance(note, str) or not note.strip() or len(note)>2000:
            raise ValueError('확인한 내용이나, 보완 · 반려하는 까닭을 적으세요')
        if contract == RECEIVER and decision == 'confirm' and output.get('communication_only') is not True:
            raise ValueError('인계를 확인했다는 뜻일 뿐, 설비 조치 · 발주 · 정비를 끝냈다는 뜻이 아님을 확인란에 표시하세요')


UNMATCHED_SHOWN = 5     # 돌려보내는 글에 싣는 맞지 않는 근거 수
CALLS_SHOWN = 5         # 그 근거의 도구를 실제로 부른 인자를 싣는 수(서로 다른 것만)
ARGUMENT_CHARS = 700    # 인자 하나를 싣는 길이 — 넘는 인자(긴 SQL)는 싣지 않고 길이만 말한다(잘린 인자를 옮겨 적으면 또 맞지 않는다)


def _arguments(value) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return text if len(text) <= ARGUMENT_CHARS else f'({len(text):,}자 인자 — 이 작업의 그 호출 기록에 있는 그대로)'


def unmatched_evidence(evidence, checked, calls) -> str:
    """실제 호출과 맞지 않는 근거를 번호 · 도구 · 적은 인자와, 그 도구를 이 작업에서 성공적으로 부른 실제 인자로 적는다(돌려보내는 글).
    전에는 「모든 조회 근거가 … 일치해야 합니다」뿐이라 AI가 어느 근거가 틀렸는지 모르고 차례마다 모든 조회를 처음부터 다시 한 뒤 같은 곳을 또
    틀렸다(2026-11-23 실습 17: 근거 14개 중 8번째 하나 — 적은 인자 {"table":…,"offset":0,"limit":20}, 실제 호출 인자에는 offset 이 없음 — 가
    두 번 돌려보내지고 세 번째 차례는 호출 12번 · 입력 7.67 MB 로 한 번 실행의 한도에 닿았다)."""
    lines = []
    called = sorted({call['tool'] for call in calls if call.get('data') and call.get('ok')})
    wrong = [i for i, e in enumerate(checked) if not e['verified']]
    for i in wrong[:UNMATCHED_SHOWN]:
        item = evidence[i] if isinstance(evidence[i], dict) else {}
        same_tool = []
        for call in calls:
            if call.get('data') and call.get('ok') and ask._matches(dict(item, query=call.get('_input')), call):
                text = _arguments(call.get('_input'))
                if text not in same_tool:
                    same_tool.append(text)
        actual = (('이 작업에서 이 도구를 성공적으로 부른 인자: ' + ' · '.join(same_tool[:CALLS_SHOWN])
                   + (f' 외 {len(same_tool) - CALLS_SHOWN}개' if len(same_tool) > CALLS_SHOWN else '')) if same_tool
                  else f"이 작업에서 이 이름의 도구를 성공적으로 부른 기록이 없습니다 — 성공한 도구: {' · '.join(called) or '없음'}")
        lines.append(f"evidence[{i}] {ask.short_tool(item.get('tool'))} 에 적은 query {_arguments(item.get('query'))} — 이 인자 그대로 성공한 호출이 "
                     f'없습니다({actual})')
    more = f' 외 {len(wrong) - UNMATCHED_SHOWN}개' if len(wrong) > UNMATCHED_SHOWN else ''
    return (f'맞지 않는 근거 {len(wrong)}개: ' + '; '.join(lines) + more + '. 이 근거만 고치세요 — tool과 query를 실제로 부른 이름 · 인자와 글자 그대로 같게 하거나, '
            '그렇게 부른 적이 없는 근거는 빼고 evidence_indices를 맞추세요. 나머지 근거는 이미 실제 호출과 일치하므로 같은 조회를 다시 하지 않아도 됩니다.')


def validate_trace(repo, wi, form, output):
    if (form or {}).get('contract') != DRAFT or not output.get('evidence'):
        return
    calls = ask.tool_calls(repo.list_events(todo_id=wi['id']), repo.get_event_payload)
    verdict = ask.verdict(dict(answer=output['handover_summary'], evidence=output['evidence']), calls)
    evidence = verdict.get('evidence') or []
    if len(evidence) != len(output['evidence']):
        # 판정이 근거를 하나도 견주지 못했다 — 이 작업에 성공한 조회가 없다(ask.verdict)
        raise ValueError('인계안의 모든 조회 근거가 현재 작업의 성공한 실제 도구 호출과 일치해야 합니다 — 이 작업에서 성공한 조회 도구 호출이 하나도 없습니다')
    if any(not e['verified'] for e in evidence):
        raise ValueError('인계안의 모든 조회 근거가 현재 작업의 성공한 실제 도구 호출과 일치해야 합니다 — '
                         + unmatched_evidence(output['evidence'], evidence, calls))


def reconcile_trace(repo, wi, form, output):
    """Name each cited tool as it was actually called (ask.called_name), and derive a citation's actual query only from one
    identical, complete tool response.

    This does not repair the narrative or trust a model's guessed SQL. Ambiguous,
    truncated, altered or incomplete evidence keeps its query and must
    still pass the normal validator. The original output is never modified.
    """
    if (form or {}).get('contract') != DRAFT or not isinstance(output,dict) or not output.get('evidence'):
        return output, []
    from hydcommon.sql_read import guard
    calls = ask.tool_calls(repo.list_events(todo_id=wi['id']), repo.get_event_payload)
    output = dict(output, evidence=[dict(e, tool=ask.called_name(e.get('tool'), calls) or e.get('tool')) for e in output['evidence']])
    verdict = ask.verdict(dict(answer=output.get('handover_summary'), evidence=output['evidence']), calls)
    checked = verdict.get('evidence') or []
    if len(checked) != len(output['evidence']):return output, []
    proposed = deepcopy(output)
    changes = []
    def same(left,right):
        try:return json.dumps(left,sort_keys=True,allow_nan=False)==json.dumps(right,sort_keys=True,allow_nan=False)
        except (ValueError,TypeError):return False
    for index, evidence in enumerate(output['evidence']):
        if checked[index].get('verified'):continue
        query=evidence.get('query');claimed=evidence.get('result')
        if (ask.short_tool(evidence.get('tool'))!='enterprise/query' or not isinstance(query,dict)
                or set(query)!={'sql'} or not isinstance(claimed,dict) or set(claimed)!={'result','document'}
                or claimed.get('result')!='ok' or not isinstance(claimed.get('document'),dict)):
            return output, []
        doc=claimed['document'];required={'statement','columns','rows','row_count'}
        if not required <= set(doc) or not isinstance(doc['rows'],list) or type(doc['row_count']) is not int:
            return output, []
        try:guard(query['sql'])
        except (ValueError,TypeError):return output, []
        candidates=[]
        for call in calls:
            actual=call.get('_input');response=ask._envelope(call.get('_output'))
            if (call.get('tool')!='enterprise/query' or call.get('ok') is not True or not call.get('output_complete')
                    or not isinstance(actual,dict) or set(actual)!={'sql'} or not isinstance(response,dict)
                    or response.get('result')!='ok' or not isinstance(response.get('document'),dict)):
                continue
            source=response['document']
            if source.get('at_row_limit') is not False or not all(k in source and same(v,source[k]) for k,v in doc.items()):
                continue
            try:
                if guard(actual['sql']) != source.get('statement'):continue
            except (ValueError,TypeError):continue
            candidates.append(call)
        if len(candidates)!=1:return output, []
        actual=candidates[0]['_input']
        proposed['evidence'][index]['query']=deepcopy(actual)
        changes.append({'index':index,'tool':'enterprise/query','call_id':candidates[0]['id'],
                        'original_query':deepcopy(query),'actual_query':deepcopy(actual)})
    if changes:
        result=ask.verdict(dict(answer=proposed.get('handover_summary'),evidence=proposed['evidence']),calls)
        if len(result.get('evidence') or [])!=len(proposed['evidence']) or not all(e['verified'] for e in result['evidence']):
            return output, []
    return proposed, changes
