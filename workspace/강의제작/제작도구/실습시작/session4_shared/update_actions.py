"""새 판본 갱신 — 고친 매뉴얼의 바뀐 절에서 온 지식만 출처로 찾아 다시 넣는다. 두 판 견주기 · 바뀐 곳 찾기 쿼리 실행 · 걸린 청크만 다시 추출하기를 더한다. 미리 만들어 둔 코드 — 고치지 않는다.

두 판을 절마다 견주는 일과, 바뀐 곳 찾기 쿼리가 찾은 줄의 SOP를 앞 편 기능으로 다시 뽑아 그 줄만 바꿔 넣는 실행은 누가 해도 같아서 여기서 한다.
무엇을 바꿀지(바뀐 곳 찾기 쿼리 — 돌려준 SOP · 근거_문장이 바꿀 줄이다)와 지난 지식을 어떻게 둘지(넣는 기능)는 app/features/에서 정한다.
"""
from collections import OrderedDict
import re

from app.utils import docs as D
from app.utils import extract_actions as EX
from app.utils import graph as GR
from app.utils import load_actions as LA
from app.utils.common import Asker, block, call, lead

TITLE = '새 판본 갱신'
CHANGES = D.OUTPUT / 'changes.json'
HITS = D.OUTPUT / 'changed.json'
FRESH = D.OUTPUT / 'reextracted.json'
CHANGED_QUERY = D.FEATURES / 'changed.cypher'


sections, section_of = LA.sections, LA.section_of      # 절 나누기와 근거 문장의 절 찾기 — 넣기와 한 벌(넣는 기능은 app/utils/actions.py의 section_of를 쓴다)


def compare(old_text, new_text):
    """두 판을 절마다 견준다 — [(절 머리, '같음' · '바뀜' · '새로' · '빠짐', 옛 글, 새 글)]."""
    old, new = dict(sections(old_text)), dict(sections(new_text))
    out = []
    for title, body in sections(new_text):
        if title not in old:
            out.append((title, '새로', '', body))
        else:
            out.append((title, '같음' if old[title] == body else '바뀜', old[title], body))
    out += [(title, '빠짐', body, '') for title, body in sections(old_text) if title not in new]
    return out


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
        return '두 판 비교하기', [lead('그래프에 넣어 둔 판과 지금 쓰는 판이 다른 문서가 없어요', 'info')]
    changes, blocks = {}, []
    for doc, (old, new) in found.items():
        parts = compare(D.document_text(old['파일']), D.document_text(new['파일']))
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
    return '두 판 비교하기', blocks


HIT_KEYS = ('SOP', '근거_문장')      # 바뀐 곳 찾기 쿼리가 돌려줄 열 — 무엇을 다시 뽑을지(SOP)와 어느 줄을 바꿀지(근거 문장)를 이 둘로 안다


def hit_key(sop, evidence):
    return (str(sop or '').strip(), D.squash(evidence or ''))


def changed(_):
    changes = D.read_json(CHANGES)
    if not changes:
        return '바뀐 곳 찾기', [lead('먼저 python run.py diff로 두 판을 비교합니다', 'info')]
    url = GR.ready()
    queries = GR.statements(CHANGED_QUERY)
    if not queries:
        return '바뀐 곳 찾기', [lead('app/features/changed.cypher에 아직 쿼리가 없어요', 'info')]
    first, last, query = queries[0]
    old_keys = {hit_key(r['SOP'], r['근거_문장']) for _, r in D.table(LA.EXTRACTED) if r.get('근거_문장')}
    hits, blocks = [], []
    for doc, c in changes.items():
        params = {'doc': doc, 'old_rev': c['old_rev'], 'new_rev': c['new_rev'], 'sections': c['sections']}
        result, error = GR.send(url, query, params)
        if error:
            raise D.Stop([(f'app/features/changed.cypher:{first}', error.get('message', ''))])
        cols = result['columns']
        lacking = [k for k in HIT_KEYS if k not in cols]
        if lacking:
            raise D.Stop([(f'app/features/changed.cypher:{first}', f'돌려준 열에 없는 것: {", ".join(lacking)} — 다시 뽑을 SOP와 바꿀 줄을 SOP · 근거_문장 두 열로 알아봅니다(지금 열: {", ".join(cols)})')])
        rows = [dict(zip(cols, r['row'])) for r in result['data']]
        hits += [dict(r, 문서_번호=doc) for r in rows]
        given = ' · '.join(f'${k} = {", ".join(v) if isinstance(v, list) else v}' for k, v in params.items())
        blocks.append(lead(f'{doc}: 바뀐 절({", ".join(c["sections"])})에서 온 지식 {len(rows)}줄', 'ok' if rows else 'info', f'쿼리에 넘긴 값: {given}'))
        blocks.append(block('table', columns=cols, rows=[[LA.cell_text(v) for v in r['row']] for r in result['data']] or [['찾은 줄이 없어요'] + [''] * (len(cols) - 1)]))
    unmatched = [h for h in hits if hit_key(h.get('SOP'), h.get('근거_문장')) not in old_keys]
    if unmatched:      # 찾은 줄이 앞 편에서 넣은 줄과 짝지어지지 않으면 다시 추출해도 그 줄은 바뀌지 않는다 — 조용히 넘기지 않는다
        blocks.append(block('problems', tone='info', title=f'찾은 줄 가운데 앞에서 넣은 SOP 줄과 근거 문장이 맞지 않는 줄 {len(unmatched)}개 — 다시 추출해도 이 줄은 바뀌지 않아요',
                            items=[(str(h.get('SOP')), str(h.get('근거_문장') or '(근거 문장 없음)')) for h in unmatched[:12]]))
    D.write_json(HITS, {'hits': hits, 'sops': sorted({str(h['SOP']) for h in hits} - {''})})
    return '바뀐 곳 찾기', blocks


def holds(sop, text):
    """청크가 그 SOP를 담고 있나 — SOP 번호로 시작하는 머리 줄(#)이 있을 때만. 다른 절에서 번호를 언급만 한 청크(금지와 제한 절의 「SOP-COOL-11~13」 같은)는 아니다."""
    return re.search(r'(?m)^#+\s*' + re.escape(sop) + r'(?![\w-])', str(text)) is not None


def reextract(_):
    hit = D.read_json(HITS) or {}
    changes = D.read_json(CHANGES) or {}
    sops = hit.get('sops') or []
    if not sops:
        return '걸린 청크만 다시 추출하기', [lead('다시 추출할 SOP가 없어요 — 먼저 python run.py changed로 바뀐 곳을 찾습니다', 'info')]
    old_rows = [r for _, r in D.table(LA.EXTRACTED)]      # 견줄 바탕은 그래프에 넣어 둔 줄(앞 편 결과) — 다시 돌려도 같은 바탕에서 시작한다
    new_rev = {doc: c['new_rev'] for doc, c in changes.items()}
    files = {(d['문서_번호'], d['판']): d['파일'] for d in D.document_list()}
    # 바꿀 줄은 학생의 바뀐 곳 찾기 쿼리가 찾은 줄이다(SOP + 근거 문장) — 쿼리가 넓게 찾으면 그만큼 바뀌고 판정할 줄이 늘고,
    # 좁게 찾으면 놓친 줄은 지난 글로 남아 아래 「근거 문장이 새 판에 없는 줄」로 판정에 넘어간다. 미리 준 코드가 바꿀 줄을 대신 고르지 않는다.
    keys = {hit_key(h.get('SOP'), h.get('근거_문장')) for h in hit.get('hits') or []}
    leaving = [r for r in old_rows if r.get('문서_번호') in new_rev and hit_key(r['SOP'], r['근거_문장']) in keys]
    leaving_ids = {r['줄'] for r in leaving}
    chunks = EX.chunks_now(tuple(changes))
    # 청크는 모두 넘기고 그 SOP가 든 청크에만 뽑음을 표시한다 — 나머지 청크는 목차와 같이 읽을 절(회복 판정 같은)로 쓰인다
    picked = [dict(c, 뽑음=any(holds(s, c['글']) for s in sops)) for c in chunks]
    asker = Asker()
    fresh = [r for r in EX.numbered(EX.placed(call('extract', 'extract', picked, asker), chunks)) if r['SOP'] in sops]
    texts, whole = {}, {}

    def from_changed(r):
        """새로 뽑은 줄의 근거 문장이 새 판의 바뀐 절에 드나 — 새 판에만 있는 지식(새로 생긴 항목)은 그래프에 없으니 쿼리로 찾을 수 없어 이걸로 본다."""
        c = changes.get(r.get('문서_번호'))
        key = (r.get('문서_번호', ''), r.get('판', ''))
        if not c or not str(r.get('근거_문장') or '').strip():
            return False
        if key not in texts:
            texts[key] = sections(D.document_text(files[key])) if key in files else []
        # 근거 칸에 여러 절의 문장이 이어 적혔으면, 그 가운데 한 문장이라도 바뀐 절에 있으면 바뀐 절에서 온 줄이다
        return any(D.quoted(one, title + '\n' + body) for one in D.sentences(r['근거_문장'])
                   for title, body in texts[key] if title in c['sections'])

    def in_new(r):
        doc = r.get('문서_번호')
        if doc not in whole:
            whole[doc] = D.document_text(files[(doc, new_rev[doc])]) if (doc, new_rev[doc]) in files else ''
        return D.quoted(r['근거_문장'], whole[doc]) is not False

    # 다시 뽑은 SOP에서도 바꾸는 것은 찾은 줄뿐이다 — LLM은 같은 문장도 뽑을 때마다 말을 조금씩 달리 적어서, SOP를 통째로 바꾸면
    # 매뉴얼이 바뀌지 않은 줄까지 글이 달라지고 판정을 다시 하게 된다. 그대로 둔 줄은 어느 판에서 왔는지만 새 판으로 적는다.
    leaving_slots = {(r['SOP'], r['항목']) for r in leaving}
    # 바뀐 절에서 새로 온 줄이라도 같은 SOP · 항목에 같은 내용이 이미 있으면 새 지식이 아니다 — LLM이 그 지식의 근거로 이번에는 바뀐 절의 문장을 든 것뿐이라, 더하면 같은 지식이 두 줄이 된다
    have = {(r['SOP'], r['항목'], D.squash(r['내용'])) for r in old_rows if r['줄'] not in leaving_ids}
    again = [r for r in fresh if (r['SOP'], r['항목']) not in leaving_slots and from_changed(r) and (r['SOP'], r['항목'], D.squash(r['내용'])) in have]
    coming = [r for r in fresh if (r['SOP'], r['항목']) in leaving_slots or from_changed(r) and r not in again]
    coming_slots = {(r['SOP'], r['항목']) for r in coming}
    kept = []
    for r in old_rows:
        if r['줄'] in leaving_ids:
            continue
        kept.append(dict(r, 판=new_rev[r['문서_번호']]) if r.get('문서_번호') in new_rev else r)
    # 찾은 줄인데 다시 추출한 결과에 같은 SOP · 항목이 없으면 지우지 않고 남겨 판정에 넘긴다 — 매뉴얼이 지운 것인지 추출이 놓친 것인지는 사람이 원문을 보고 가른다.
    missed = [dict(r, 판=new_rev[r['문서_번호']]) for r in leaving if (r['SOP'], r['항목']) not in coming_slots]
    # 그대로 둔 줄 가운데 근거 문장이 새 판에 없는 줄 — 쿼리가 놓친 줄이다. 지난 판정은 새 판에 맞지 않으니(load_actions.judged) 판정에 넘긴다
    unseen = [r for r in kept if r.get('문서_번호') in new_rev and str(r.get('근거_문장') or '').strip() and not in_new(r)]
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
    D.write_json(FRESH, [r['줄'] for r in coming + missed + unseen])
    staying = sum(1 for r in old_rows if r.get('문서_번호') in new_rev and r['SOP'] in sops) - len(leaving)
    blocks = [lead(f'다시 뽑은 SOP {len(sops)}개({", ".join(sops)}) — 바뀐 곳 찾기가 찾은 줄 {len(leaving)}개를 새로 뽑은 줄 {len(coming)}개로 바꿨어요',
                   'ok' if coming else 'warn',
                   [f'그 SOP의 나머지 줄 {staying}개와 다른 SOP의 줄은 지난 판 그대로 두고 어느 판에서 왔는지만 새 판으로 적었어요(다시 뽑으면 같은 문장도 말이 조금씩 달라져서)',
                    *([f'이미 있는 지식을 바뀐 절의 문장으로 다시 든 줄 {len(again)}개는 더하지 않았어요: {", ".join(r["SOP"] + " " + EX.label(r["항목"]) for r in again)}'] if again else []),
                    asker.summary(), '뽑은 줄은 output/sop_rows.csv에 적었어요'])]
    if not coming:
        blocks.append(lead('바꿀 줄로 새로 뽑힌 것이 없어요 — 바뀐 곳 찾기가 찾은 줄과 추출 기능이 낸 항목을 봅니다', 'warn'))
    if unseen:
        blocks.append(block('problems', tone='warn', title=f'바뀐 곳 찾기에 걸리지 않았는데 근거 문장이 새 판에 없는 줄 {len(unseen)}개 — 지난 글 그대로라 판정에 넘겨요',
                            items=[(r['줄'], r['근거_문장']) for r in unseen[:12]]))
    blocks += EX.blank_lines(coming, EX.BLANK_READ)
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
            blocks.append(block('table', title=f'{sop} — 바꾼 줄, 지난 판과 새로 뽑은 것', columns=['줄', '지난 판', '새로 뽑은 것', '근거 문장'], rows=rows))
    return '걸린 청크만 다시 추출하기', blocks


def pick(args):
    """새로 뽑힌 줄(과 판정에 넘긴 줄)만 볼 줄 고르기에 넘긴다(다시 추출한 뒤) — 다시 추출하기 전이면 모든 줄."""
    fresh = set(D.read_json(FRESH) or [])
    if not fresh:
        return LA.pick(args)
    title, blocks = LA.pick(args, rows=[r for r in LA.current_rows() if r['줄'] in fresh], what='새로 뽑힌 줄')
    return '새로 뽑힌 줄에서 볼 줄 고르기', blocks


def rebuild(url):
    """비어 있는 랩 DB에 앞 편에서 넣은 지식을 다시 넣는다 — 앞 편 기능(app/features/link.py · load.py)과 판정 표로.
    개체 연결 결과 파일(output/links.csv)은 다음 넣기가 쓸 줄로 적는다 — 이 폴더에서 다시 뽑은 줄이 있는데 앞 편 줄의 결과로 덮어쓰면, 다시 뽑은 줄의 구성 요소 · 부품이 이어지지 않은 채 들어간다."""
    rows, nodes = [r for _, r in D.table(LA.EXTRACTED)], GR.nodes(url)
    links = LA.linked(rows, nodes)
    reviews = LA.reviews(rows)
    statements = call('load', 'build_statements', rows, links, reviews)
    for i, s in enumerate(statements, 1):
        query, params = (s, {}) if isinstance(s, str) else s
        _, error = GR.send(url, query, params)
        if error:
            raise D.Stop([(f'앞에서 넣은 지식 다시 넣기 {i}번째 쿼리', error.get('message', ''))])
    D.write_table(LA.LINKS_FILE, LA.LINK_COLUMNS, LA.linked(LA.current_rows(), nodes) if LA.ROWS_FILE.exists() else links)
    return [f'앞에서 넣은 지식을 다시 넣었어요(SOP 줄 {len(rows)}개 · 쿼리 {len(statements)}개)']


def db(args):
    return '랩 DB 켜기', LA.prepare_db(args, rebuild)


COMMANDS = OrderedDict(LA.COMMANDS)
COMMANDS['db'] = ('랩 DB 켜기', db)
COMMANDS['diff'] = ('두 판 비교하기', diff)
COMMANDS['changed'] = ('바뀐 곳 찾기', changed)
COMMANDS['reextract'] = ('걸린 청크만 다시 추출하기', reextract)
COMMANDS['pick'] = ('사람이 볼 줄 고르기', pick)
