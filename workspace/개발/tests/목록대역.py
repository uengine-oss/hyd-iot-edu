"""GET /api/instances?page=true 의 대역(고침/마_약속.md 「화면이 읽을 칸」): 줄마다 kind, 묶음의 수는 counts, 이어 읽기는 before."""
JOBS = {'ask_agent', 'manual_extraction', 'manual_source_extraction', 'manual_golden_check', 'golden_questions', 'legacy_column_meaning', 'timeseries_question', 'business_question', 'rule_question'}


def page(rows, q):
    one = lambda k: (q.get(k) or [''])[0]
    rows = [{**r, 'kind': r.get('kind') or ('job' if r.get('proc_def_id', '').split('.')[0] in JOBS else 'case')} for r in rows]
    if one('page') != 'true':
        return [r for r in rows if not one('status') or r['status'] == one('status')]
    find = one('q').lower(); rows = [r for r in rows if not find or find in f"{r['proc_inst_name']} {r['proc_inst_id']}".lower()]      # counts 는 kind · status 를 뺀 나머지 조건에 맞는 수(procdb.page_instances)
    counts = {k: {s: sum(r['kind'] == k and r['status'] == s for r in rows) for s in ('RUNNING', 'COMPLETED', 'CANCELLED')} for k in ('case', 'job')}
    st, kind = one('status'), one('kind')
    rows = [r for r in rows if (not kind or r['kind'] == kind) and (not st or (r['status'] != 'RUNNING' if st == 'ENDED' else r['status'] == st))]
    rows.sort(key=lambda r: str(r.get('start_date') or ''), reverse=True)
    i = next((n + 1 for n, r in enumerate(rows) if r['proc_inst_id'] == one('before')), 0)
    cut = rows[i:i + int(one('limit') or 100)]
    more = len(rows) > i + len(cut)
    return {'instances': cut, 'has_more': more, 'before': cut[-1]['proc_inst_id'] if more else None, 'counts': counts}
