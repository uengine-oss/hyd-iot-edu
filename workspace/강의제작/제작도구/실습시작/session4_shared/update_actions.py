"""고친 매뉴얼의 바뀐 절만 출처로 찾아 다시 넣기 — 두 판 견주기 · 바뀐 곳 찾기 쿼리 실행 · 걸린 조각만 다시 뽑기를 더한다. 미리 만들어 둔 코드 — 고치지 않는다.

두 판을 절마다 견주는 일과 걸린 조각을 앞 편 기능으로 다시 뽑아 바뀐 절에서 온 줄만 바꿔 넣는 실행은 누가 해도 같아서 여기서 한다. 무엇을 찾을지(바뀐 곳 찾기 쿼리)와
지난 지식을 어떻게 둘지(넣는 기능)는 app/features/에서 정한다.
"""
from collections import OrderedDict

from app.utils import docs as D
from app.utils import extract_actions as EX
from app.utils import graph as GR
from app.utils import load_actions as LA
from app.utils.common import Asker, block, call, lead

TITLE = '고친 매뉴얼의 바뀐 절만 출처로 찾아 다시 넣기'
CHANGES = D.OUTPUT / 'changes.json'
HITS = D.OUTPUT / 'changed.json'
FRESH = D.OUTPUT / 'reextracted.json'
CHANGED_QUERY = D.FEATURES / 'changed.cypher'


def revisions():
    """문서마다 (그래프에 넣어 둔 판, 지금 쓰는 판) — 넣어 둔 판은 앞 편 결과(data/extracted/sop_rows.csv)의 판."""
    loaded = {}
    for _, r in D.table(LA.EXTRACTED):
        loaded.setdefault(r['문서_번호'], r['판'])
    files = {(d['문서_번호'], d['판']): d for d in D.document_list()}
    now = {d['문서_번호']: d for d in D.document_list() if d['상태'] == '사용 중'}
    out = OrderedDict()
    for doc, rev in loaded.items():
        if doc in now and now[doc]['판'] != rev and (doc, rev) in files:
            out[doc] = (files[(doc, rev)], now[doc])
    return out


def diff(_):
    found = revisions()
    if not found:
        return '두 판 견주기', [lead('그래프에 넣어 둔 판과 지금 쓰는 판이 다른 문서가 없어요', 'info')]
    changes, blocks = {}, []
    for doc, (old, new) in found.items():
        parts = D.compare(D.document_text(old['파일']), D.document_text(new['파일']))
        moved = [title for title, state, _, _ in parts if state != '같음']
        changes[doc] = {'old_rev': old['판'], 'new_rev': new['판'], 'sections': moved}
        same = [t for t, state, _, _ in parts if state == '같음']
        blocks.append(lead(f'{doc} {old["판"]}판 → {new["판"]}판 — 절 {len(parts)}개 가운데 바뀐 절 {len(moved)}개: {", ".join(moved) or "없음"}', 'ok',
                           f'그대로인 절 {len(same)}개는 맨 아래에 접어 두었어요' if same else ''))
        for title, state, before, after in parts:
            if state != '같음':
                blocks.append(block('table', title=f'{title} — {state}(빠진 말은 줄을 긋고, 더한 말은 칠했어요)', columns=['지난 판', '새 판'],
                                    rows=[[{'diff': (before, after), 'side': 'old'}, {'diff': (before, after), 'side': 'new'}]]))
        if same:
            blocks.append(block('fold', title=f'{doc} — 그대로인 절 {len(same)}개', text='\n'.join(same)))
    D.write_json(CHANGES, changes)
    return '두 판 견주기', blocks


def changed(_):
    changes = D.read_json(CHANGES)
    if not changes:
        return '바뀐 곳 찾기', [lead('먼저 python run.py diff로 두 판을 견줍니다', 'info')]
    url = GR.endpoint()
    queries = GR.statements(CHANGED_QUERY)
    if not queries:
        return '바뀐 곳 찾기', [lead('app/features/changed.cypher에 아직 쿼리가 없어요', 'info')]
    first, last, query = queries[0]
    hits, blocks = [], []
    for doc, c in changes.items():
        params = {'doc': doc, 'old_rev': c['old_rev'], 'new_rev': c['new_rev'], 'sections': c['sections']}
        result, error = GR.send(url, query, params)
        if error:
            raise D.Stop([(f'app/features/changed.cypher:{first}', error.get('message', ''))])
        cols = result['columns']
        rows = [dict(zip(cols, r['row'])) for r in result['data']]
        hits += [dict(r, 문서_번호=doc) for r in rows]
        given = ' · '.join(f'${k} = {", ".join(v) if isinstance(v, list) else v}' for k, v in params.items())
        blocks.append(lead(f'{doc}: 바뀐 절({", ".join(c["sections"])})에서 온 지식 {len(rows)}줄', 'ok' if rows else 'info', f'쿼리에 넘긴 값: {given}'))
        blocks.append(block('table', columns=cols, rows=[[LA.cell_text(v) for v in r['row']] for r in result['data']] or [['찾은 줄이 없어요'] + [''] * (len(cols) - 1)]))
    sops = sorted({str(h.get('SOP') or h.get('sop') or '') for h in hits} - {''})
    D.write_json(HITS, {'hits': hits, 'sops': sops})
    if hits and not sops:
        blocks.append(lead('찾은 줄에 SOP 칸이 없어요 — 다시 뽑을 SOP를 알려면 쿼리가 SOP 번호를 SOP라는 이름으로 돌려줘야 해요', 'warn'))
    return '바뀐 곳 찾기', blocks


def reextract(_):
    hit = D.read_json(HITS) or {}
    changes = D.read_json(CHANGES) or {}
    sops = hit.get('sops') or []
    if not sops:
        return '걸린 조각만 다시 뽑기', [lead('다시 뽑을 SOP가 없어요 — 먼저 python run.py changed로 바뀐 곳을 찾습니다', 'info')]
    old_rows = [r for _, r in D.table(LA.EXTRACTED)]      # 견줄 바탕은 그래프에 넣어 둔 줄(앞 편 결과) — 다시 돌려도 같은 바탕에서 시작한다
    chunks = EX.chunks_now(tuple(changes))
    # 조각은 모두 넘기고 그 SOP 번호가 나오는 조각에만 뽑음을 표시한다 — 나머지 조각은 목차와 같이 읽을 절(회복 판정 같은)로 쓰인다
    picked = [dict(c, 뽑음=any(s in str(c['글']) for s in sops)) for c in chunks]
    asker = Asker()
    fresh = EX.check_list(call('extract', 'extract', picked, asker), EX.ROW_KEYS, 'SOP 줄', 'extract')
    by_id = {c['조각_번호']: c for c in chunks}
    for r in fresh:
        c = by_id.get(r.get('조각_번호'))
        for k in ('문서_번호', '판', '절'):
            if c and not r.get(k):
                r[k] = c[k]
        r['순서'] = str(r.get('순서') or '').strip()
    fresh = [r for r in EX.numbered(fresh) if r['SOP'] in sops]
    new_rev = {doc: c['new_rev'] for doc, c in changes.items()}
    files = {(d['문서_번호'], d['판']): d['파일'] for d in D.document_list()}
    texts = {}

    def from_changed(r):
        """근거 문장이 바뀐 절에 드는 줄인가 — 그 줄의 문서 · 판을 절마다 나눠 근거 문장이 글자 그대로 든 절을 찾는다."""
        c = changes.get(r.get('문서_번호'))
        key = (r.get('문서_번호', ''), r.get('판', ''))
        if not c or not str(r.get('근거_문장') or '').strip():
            return False
        if key not in texts:
            texts[key] = D.sections(D.document_text(files[key])) if key in files else []
        return any(D.quoted(r['근거_문장'], title + '\n' + body) for title, body in texts[key] if title in c['sections'])

    # 다시 뽑은 SOP에서 바꾸는 것은 바뀐 절에서 온 줄뿐이다 — 그대로인 절에서 온 줄은 지난 판 줄(과 그 판정)을 그대로 둔다.
    # LLM은 같은 문장도 뽑을 때마다 말을 조금씩 달리 적어서, SOP를 통째로 바꾸면 매뉴얼이 바뀌지 않은 줄까지 글이 달라지고 판정을 다시 하게 된다.
    touched = [r for r in old_rows if r.get('문서_번호') in new_rev and r['SOP'] in sops]
    leaving = [r for r in touched if from_changed(r)]
    leaving_ids = {r['줄'] for r in leaving}
    kept = []
    for r in old_rows:
        if r['줄'] in leaving_ids:
            continue
        if r.get('문서_번호') in new_rev:
            r = dict(r, 판=new_rev[r['문서_번호']])      # 그대로인 절에서 온 줄은 어느 판에서 왔는지만 새 판으로
        kept.append(r)
    coming = [r for r in fresh if from_changed(r)]
    # 바뀐 절에서 온 줄인데 다시 뽑기에 같은 SOP · 항목이 없으면 지우지 않고 남겨 판정에 넘긴다 — 매뉴얼이 지운 것인지 뽑기가 놓친 것인지는 사람이 원문을 보고 가른다.
    # 판은 새 판으로 적어 둔다: 지난 근거 문장은 새 판에 없으니 지난 판정은 쓰이지 않고(load_actions.judged) 고르기에 다시 오른다.
    missed = [dict(r, 판=new_rev[r['문서_번호']]) for r in leaving if not any(c['SOP'] == r['SOP'] and c['항목'] == r['항목'] for c in coming)]
    kept += missed
    taken = {r['줄'] for r in kept}
    last = {}
    for r in kept:
        try:
            last[(r['SOP'], r['항목'])] = max(last.get((r['SOP'], r['항목']), 0), int(r['줄'].rsplit(':', 1)[1]))
        except ValueError:
            pass
    for r in coming:      # 남는 줄과 이름(SOP:항목:번호)이 겹치면 그 항목의 끝 번호 뒤로 — 남는 줄의 판정이 이 줄에 붙지 않게
        if r['줄'] in taken:
            n = last.get((r['SOP'], r['항목']), 0) + 1
            last[(r['SOP'], r['항목'])] = n
            r['줄'] = f'{r["SOP"]}:{r["항목"]}:{n}'
        taken.add(r['줄'])
    D.write_table(EX.ROWS_FILE, EX.FIRST, kept + coming)
    D.write_json(FRESH, [r['줄'] for r in coming + missed])
    staying = len(touched) - len(leaving)
    blocks = [lead(f'다시 뽑은 SOP {len(sops)}개({", ".join(sops)}) — 바뀐 절에서 온 줄 {len(leaving)}개를 새로 뽑은 줄 {len(coming)}개로 바꿨어요',
                   'ok' if coming else 'warn',
                   [f'그대로인 절에서 온 줄 {staying}개와 나머지 SOP의 줄은 지난 판 그대로 두고 판만 새 판으로 적었어요(다시 뽑으면 같은 문장도 말이 조금씩 달라져서)',
                    asker.summary(), '뽑은 줄은 output/sop_rows.csv에 적었어요'])]
    if not coming:
        blocks.append(lead('새로 뽑은 줄 가운데 근거 문장이 바뀐 절에 있는 줄이 없어요 — 바뀐 절의 지식이 뽑혔는지 뽑기 기능을 봅니다', 'warn'))
    for sop in sops:
        old_by = {(r['항목'], r['줄'].rsplit(':', 1)[1]): r for r in leaving if r['SOP'] == sop}
        rows = []
        for r in (r for r in coming if r['SOP'] == sop):
            old = old_by.pop((r['항목'], r['줄'].rsplit(':', 1)[1]), None)
            before = old['내용'] if old else None
            pair = [before, r['내용']] if before is None or before == r['내용'] else [{'diff': (before, r['내용']), 'side': 'old'}, {'diff': (before, r['내용']), 'side': 'new'}]
            rows.append([r['줄'], pair[0] if pair[0] is not None else {'quiet': '없던 줄'}, pair[1], r['근거_문장'] or '—'])
        for old in old_by.values():
            rows.append([old['줄'], old['내용'], {'quiet': '다시 뽑히지 않음 — 지난 줄을 남겨 판정에 넘겨요'}, old['근거_문장'] or '—'])
        if rows:
            blocks.append(block('table', title=f'{sop} — 바뀐 절에서 온 줄, 지난 판과 새로 뽑은 것', columns=['줄', '지난 판', '새로 뽑은 것', '근거 문장'], rows=rows))
    return '걸린 조각만 다시 뽑기', blocks


def pick(args):
    """새로 뽑힌 줄만 볼 줄 고르기에 넘긴다(다시 뽑기 뒤) — 다시 뽑기 전이면 모든 줄."""
    fresh = set(D.read_json(FRESH) or [])
    if not fresh:
        return LA.pick(args)
    rows = [r for r in LA.current_rows() if r['줄'] in fresh]
    original = LA.current_rows
    try:
        LA.current_rows = lambda: rows
        title, blocks = LA.pick(args)
    finally:
        LA.current_rows = original
    return '새로 뽑힌 줄에서 볼 줄 고르기', blocks


def rebuild(url):
    """비어 있는 랩 DB에 앞 편에서 넣은 지식을 다시 넣는다 — 앞 편 기능(app/features/link.py · load.py)과 판정 표로."""
    rows = [r for _, r in D.table(LA.EXTRACTED)]
    links = call('link', 'link_rows', rows, GR.nodes(url))
    D.write_table(LA.LINKS_FILE, ['줄', 'SOP', '항목', '이름', '노드', '레이블', '방법', '까닭'], links)
    reviews = LA.reviews(rows)
    links = LA.relinked(rows, reviews, url)      # 판정 표에서 수정한 줄은 고친 이름으로 — 앞 편 넣기와 같게
    statements = call('load', 'build_statements', rows, links, reviews)
    for i, s in enumerate(statements, 1):
        query, params = (s, {}) if isinstance(s, str) else s
        _, error = GR.send(url, query, params)
        if error:
            raise D.Stop([(f'앞 편 지식 다시 넣기 {i}번째 쿼리', error.get('message', ''))])
    return [f'앞 편에서 넣은 지식을 다시 넣었어요(SOP 줄 {len(rows)}개 · 쿼리 {len(statements)}개)']


def db(args):
    return '랩 DB 켜기', LA.prepare_db(args, rebuild)


COMMANDS = OrderedDict(LA.COMMANDS)
COMMANDS['db'] = ('랩 DB 켜기', db)
COMMANDS['diff'] = ('두 판 견주기', diff)
COMMANDS['changed'] = ('바뀐 곳 찾기', changed)
COMMANDS['reextract'] = ('걸린 조각만 다시 뽑기', reextract)
COMMANDS['pick'] = ('사람이 볼 줄 고르기', pick)
