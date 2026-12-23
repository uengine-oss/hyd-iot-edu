"""매뉴얼에서 SOP 추출하기 — 명령마다 학생 기능(app/features/)을 불러 실행하고 결과를 블록으로 돌려준다. 미리 만들어 둔 코드 — 고치지 않는다.

맞다 · 틀리다는 가르지 않는다. 뽑은 줄을 3회차 SOP 표(data/session3_sop_table.csv)의 같은 SOP 옆에 나란히 놓고,
근거 문장이 원문에 글자 그대로 있는지만 컴퓨터가 센다. 뜻이 맞게 옮겨졌는지는 사람이 본다.
"""
from collections import OrderedDict

from app.utils import docs as D
from app.utils.common import Asker, Blank, block, call, lead

TITLE = '매뉴얼에서 SOP 추출하기'
SOURCE_KEYS = ('문서_번호', '판', '파일', '넣음', '까닭')
CHUNK_KEYS = ('청크_번호', '문서_번호', '판', '절', '글')
ROW_KEYS = ('SOP', '항목', '순서', '내용', '근거_문장')
ROWS_FILE = D.OUTPUT / 'sop_rows.csv'
EXTRACTED = D.DATA / 'extracted' / 'sop_rows.csv'      # 앞에서 뽑아 받은 줄 — 있으면 이 폴더에서 다시 뽑을 때 바탕으로 두고, 돌린 문서의 줄만 바꿔 output/에 쓴다
FIRST = ['줄', '문서_번호', '판', '절', '청크_번호', 'SOP', '항목', '순서', '내용', '근거_문장']
PUT = {True: True, '넣음': True, False: False, '뺌': False}      # 넣음 칸에 받는 값 — run.py 맨 위 설명과 source_choice.csv 맨 윗줄이 말하는 둘


def check_list(value, keys, what, where):
    if not isinstance(value, list):
        raise D.Stop([(where, f'{what} 목록(list)을 돌려줘야 해요 — 지금은 {type(value).__name__}')])
    bad, lacking = [], OrderedDict()
    for i, item in enumerate(value, 1):
        if not isinstance(item, dict):
            bad.append((f'{where}의 {i}번째', f'{what} 하나는 dict여야 해요'))
            continue
        missing = tuple(k for k in keys if k not in item)
        if missing:
            lacking.setdefault(missing, []).append(i)
    for missing, rows in lacking.items():      # 같은 키가 빠진 줄은 한 줄로 — 줄마다 같은 말을 되풀이하면 무엇이 빠졌는지가 묻힌다
        where_text = (f'{where}의 {rows[0]}번째' if len(rows) == 1 else f'{where}의 {what} {len(value)}개 모두' if len(rows) == len(value)
                      else f'{where}의 {what} {len(value)}개 가운데 {len(rows)}개(첫 줄 {rows[0]}번째)')
        bad.append((where_text, f'돌려준 값에 없는 것: {", ".join(missing)} — run.py 맨 위 설명의 「돌려줄 것」과 맞춥니다'))
    if bad:
        raise D.Stop(bad[:12])
    return value


def sources_now():
    """choose_sources가 돌려준 문서들 — 넣음 칸은 참 · 거짓으로 바꿔 둔다. 정해 둔 값 밖이면 그 문서를 짚어 멈춘다(넣을지 모르는 문서를 말없이 빼지 않는다)."""
    found = check_list(call('sources', 'choose_sources', D.DATA, D.FEATURES), SOURCE_KEYS, '문서', 'choose_sources')
    bad = [(f'choose_sources의 {i}번째 문서({d.get("문서_번호")})', f'넣음이 「{d["넣음"]}」({type(d["넣음"]).__name__})예요 — 넣음은 True · False(또는 표에 적는 말 그대로 「넣음」 · 「뺌」)로 돌려줍니다')
           for i, d in enumerate(found, 1) if not isinstance(d['넣음'], (bool, str)) or d['넣음'] not in PUT]
    if bad:
        raise D.Stop(bad[:12])
    for d in found:
        d['넣음'] = PUT[d['넣음']]
    return found


def chosen():
    """넣는 문서 — choose_sources에서 넣음이 참인 것에 글을 더해."""
    return [dict(doc, 글=D.document_text(doc['파일'])) for doc in sources_now() if doc['넣음']]


def chunks_now(numbers=()):
    documents = chosen()
    if numbers:
        documents = [d for d in documents if d['문서_번호'] in numbers]
        if not documents:
            raise D.Stop([('python run.py extract', f'넣는 문서에 {", ".join(numbers)}가 없어요 — 넣는 문서: {", ".join(d["문서_번호"] for d in chosen())}')])
    found = check_list(call('chunks', 'make_chunks', documents), CHUNK_KEYS, '청크', 'make_chunks')
    ids = [c['청크_번호'] for c in found]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        raise D.Stop([('make_chunks', f'청크 번호가 겹쳐요: {", ".join(map(str, twice[:5]))} — 청크마다 다른 번호를 붙입니다')])
    return found


def look(_):
    """폴더의 문서와 보전팀 질문."""
    rows = D.document_list()
    blocks = [lead(f'문서 목록에 {len(rows)}줄이 있어요', 'info', '보전팀이 보낸 질문은 data/maintenance_request.md에 있어요'),
              block('table', title='문서 목록(data/document_list.csv)', columns=['문서 번호', '제목', '판', '시행일', '상태', '파일'],
                    rows=[[r['문서_번호'], r.get('제목', ''), r['판'], r.get('시행일', ''), {'verdict': r['상태']}, {'quiet': r['파일']}] for r in rows])]
    return '폴더의 문서', blocks


def sources(_):
    found = sources_now()
    D.write_json(D.OUTPUT / 'sources.json', found)
    used = sum(1 for d in found if d['넣음'])
    head = (lead(f'넣는 문서 {used}편 · 빼는 문서 {len(found) - used}편', 'ok') if used else
            lead(f'넣는 문서가 없어요 — 문서 {len(found)}편을 모두 뺐어요', 'warn',
                 '넣기로 한 문서가 있으면, choose_sources가 그 문서의 넣음을 True로 돌려주는지와 넣을 문서를 고르는 표에 그 문서가 「넣음」으로 적혀 있는지 봅니다'))
    return '넣을 문서 고르기', [
        head,
        block('table', columns=['문서 번호', '판', '넣음', '까닭'],
              rows=[[d['문서_번호'], d['판'], {'verdict': '넣음'} if d['넣음'] else {'quiet': '뺌'}, d['까닭']] for d in found])]


def chunks(_):
    found = chunks_now()
    D.write_json(D.OUTPUT / 'chunks.json', found)
    if not found:
        given = [d['문서_번호'] for d in chosen()]
        return '청크로 나누기', [lead('청크가 0개예요', 'warn',
                                    f'make_chunks에 넣는 문서 {len(given)}편({", ".join(given)})을 넘겼는데 청크를 하나도 돌려주지 않았어요 — 문서 글을 무엇으로 나누는지 봅니다' if given
                                    else '넣는 문서가 없어 make_chunks에 넘긴 문서가 없어요 — 먼저 python run.py sources로 넣는 문서를 봅니다')]
    per = OrderedDict()
    for c in found:
        per.setdefault(f'{c["문서_번호"]} {c["판"]}판', []).append(c)
    blocks = [lead(f'청크 {len(found)}개 — ' + ' · '.join(f'{k} {len(v)}개' for k, v in per.items()), 'ok', '청크 글은 맨 아래에 접어 두었어요')]
    for doc, items in per.items():
        blocks.append(block('table', title=doc, columns=['청크 번호', '절', '글자 수'],
                            rows=[[c['청크_번호'], c['절'], f'{len(str(c["글"])):,}'] for c in items], narrow=True))
    for c in found[:40]:
        blocks.append(block('fold', title=f'{c["청크_번호"]} · {c["절"]} — 청크 글', text=str(c['글'])))
    return '청크로 나누기', blocks


def numbered(rows):
    """줄마다 「SOP:항목:번호」 — 수행 단계는 순서, 그 밖은 그 SOP · 항목 안에서 나온 차례."""
    seen = {}
    for r in rows:
        key = (r['SOP'], r['항목'])
        seen[key] = seen.get(key, 0) + 1
        r['줄'] = f'{r["SOP"]}:{r["항목"]}:{r["순서"] or seen[key]}'
    return rows


def session3():
    """3회차 SOP 표 — {SOP: [(항목, 순서, 내용)]}."""
    out = OrderedDict()
    for _, r in D.table(D.DATA / 'session3_sop_table.csv', ROW_KEYS):
        out.setdefault(r['SOP'], []).append((r['항목'], r['순서'], r['내용']))
    return out


def placed(value, chunks):
    """학생 extract가 돌려준 줄마다 그 줄을 뽑은 청크의 문서 · 판 · 절을 붙인다.
    줄의 청크_번호가 넘겨준 청크에 없으면 그 줄을 짚어 멈춘다 — 문서를 모른 채 두면 원문에 있는 근거 문장도 「원문에 없음」으로 보여,
    LLM이 지어낸 줄처럼 읽힌다."""
    rows = check_list(value, ROW_KEYS + ('청크_번호',), 'SOP 줄', 'extract')
    by_id = {str(c['청크_번호']): c for c in chunks}
    bad = []
    for i, r in enumerate(rows, 1):
        at = f'extract의 {i}번째 줄({r.get("SOP")} {r.get("항목")})'
        for k in ('내용', '근거_문장'):      # 글 하나 — 없으면 빈 글. 목록을 글로 바꿔 견주면 원문에 있는 문장도 「원문에 없음」으로 보인다
            if r[k] is None:
                r[k] = ''
            elif not isinstance(r[k], (str, int, float)):
                bad.append((at, f'{k}이 {type(r[k]).__name__}예요 — {k}은 글 하나로 돌려줍니다. 문장이 여럿이면 한 칸에 이어 적습니다'))
            else:
                r[k] = str(r[k]).strip()
        c = by_id.get(str(r.get('청크_번호')))
        if c is None:
            bad.append((at, f'청크_번호 「{r.get("청크_번호")}」인 청크를 넘겨준 적이 없어요 — 줄마다 그 줄을 뽑은 청크의 청크_번호를 그대로 돌려줍니다'))
            continue
        for k in ('문서_번호', '판', '절'):
            if not r.get(k):
                r[k] = c[k]
        r['순서'] = str(r.get('순서') or '').strip()
    if bad:
        raise D.Stop(bad[:12])
    return rows


def extract(args):
    numbers = tuple(getattr(args, 'documents', None) or ())
    found_chunks = chunks_now(numbers)
    if not found_chunks:
        return '청크마다 SOP 추출하기', [lead('extract에 넘길 청크가 없어요 — 뽑지 않았어요', 'warn', '먼저 python run.py chunks로 넣는 문서와 청크를 봅니다')]
    asker = Asker()
    rows = numbered(placed(call('extract', 'extract', found_chunks, asker), found_chunks))
    texts = {}
    for doc in chosen():
        texts[doc['문서_번호']] = doc['글']
    strange = sorted({str(r.get('문서_번호')) for r in rows if r.get('문서_번호') not in texts})
    if strange:      # 줄에 적힌 문서가 넣는 문서가 아니면 근거 문장을 견줄 원문이 없다 — 「원문에 없음」으로 두지 않고 멈춘다
        raise D.Stop([('extract', f'줄에 적힌 문서_번호 「{", ".join(strange)}」는 넣는 문서가 아니에요 — 넣는 문서: {", ".join(texts)}. '
                                  '문서_번호를 비워 두면 청크의 문서 번호가 붙습니다')])
    for r in rows:
        ok = D.quoted(r['근거_문장'], texts[r['문서_번호']])
        r['원문'] = '' if ok is None else ('원문에 있음' if ok else '원문에 없음')
    done = {c['문서_번호'] for c in found_chunks} | {r.get('문서_번호') for r in rows}      # 이번에 돌린 문서 — 줄이 하나도 안 나온 문서도 지난 줄을 남기지 않는다
    base = ROWS_FILE if ROWS_FILE.exists() else EXTRACTED
    kept = [r for _, r in D.table(base)] if base.exists() else []
    kept = [r for r in kept if r.get('문서_번호') not in done]
    D.write_table(ROWS_FILE, FIRST, kept + rows)
    return '청크마다 SOP 추출하기', show(rows, asker)


def label(slot):
    """항목 이름을 화면 글로 — 「적용_대상」 → 「적용 대상」."""
    return str(slot).replace('_', ' ')


def none(text):
    """원문에 없어 비운 항목 — 흐리게 보인다."""
    return str(text).startswith('매뉴얼에 없음')


def plain_cell(text):
    return {'quiet': text} if none(text) or not str(text).strip() else text


def evidence(items):
    """뽑은 줄들의 근거 문장 칸 — 비었으면 「—」."""
    return {'evidence': [(r['근거_문장'], r['원문'] != '원문에 없음') for r in items if r['근거_문장']]}


def side_by_side(theirs, mine):
    """3회차 표와 뽑은 것을 항목마다 나란히 — [(항목 글, 3회차 칸, 뽑은 칸, 그 자리에 놓인 뽑은 줄들)].
    수행 단계는 몇째 단계끼리 짝짓고, 한 항목에 값이 하나씩이면 다른 말만 칠한다. 차례가 없는 항목에 값이 여럿이면(금지 사항 둘처럼)
    어느 줄끼리 짝인지 정할 수 없어 칠하지 않고 줄마다 늘어놓는다 — 짝을 짐작해 칠하면 같은 뜻도 다르게 보인다."""
    out = []
    for slot in OrderedDict.fromkeys([s for s, _, _ in theirs] + [r['항목'] for r in mine]):
        left = [(o, t) for s, o, t in theirs if s == slot]
        right = [r for r in mine if r['항목'] == slot]
        if slot == '수행_단계':
            for order in OrderedDict.fromkeys([o for o, _ in left] + [r['순서'] for r in right]):
                a = next((t for o, t in left if o == order), None)
                at = [r for r in right if r['순서'] == order]
                out.append((f'{label(slot)} {order}'.strip(), *pair(a, ' / '.join(r['내용'] for r in at) if at else None), at))
        elif len(left) <= 1 and len(right) <= 1:
            out.append((label(slot), *pair(left[0][1] if left else None, right[0]['내용'] if right else None), right))
        else:
            out.append((label(slot), {'lines': [t for _, t in left]} if left else {'quiet': '—'},
                        {'lines': [r['내용'] for r in right]} if right else {'quiet': '—'}, right))
    return out


def pair(a, b):
    """두 글 — 같으면 그대로, 다르면 다른 말만 칠한다. 한쪽이 없으면 「—」."""
    if a is None or b is None:
        return (plain_cell(a) if a is not None else {'quiet': '—'}), (plain_cell(b) if b is not None else {'quiet': '—'})
    if a == b or none(a) and none(b):      # 둘 다 원문에 없어 비운 항목이면 까닭 글이 달라도 뜻이 같다 — 칠하지 않는다
        return plain_cell(a), plain_cell(b)
    return {'diff': (a, b), 'side': 'left'}, {'diff': (a, b), 'side': 'right'}


def plain(value):
    """학생 기능이 더 적은 값 하나를 읽는 글로 — 목록은 「 / 」로, dict는 빈 값을 빼고 「키: 값」을 「 · 」로 잇는다.
    그대로 str()로 두면 [{'문장': …, '절': […]}] 같은 파이썬 꼴이 화면에 그대로 나와 읽지 못한다."""
    if isinstance(value, (list, tuple)):
        return ' / '.join(t for t in (plain(v) for v in value) if t)
    if isinstance(value, dict):
        return ' · '.join(f'{k}: {plain(v)}' for k, v in value.items() if plain(v))
    return '' if value is None else str(value).strip()


def extras(items, keys):
    """학생 기능이 더 적어 돌려준 키(근거 문장이 나온 절 같은) — 항목마다 그 줄들의 값. 값이 여럿이면 칸 안에서 줄을 나눈다."""
    out = []
    for k in keys:
        values = [t for t in (plain(r.get(k)) for r in items) if t]
        out.append({'lines': values} if len(values) > 1 else values[0] if values else {'quiet': '—'})
    return out


def blank_lines(rows, rest):
    """내용 칸이 빈 줄 → 블록 목록(title = 「내용이 빈 줄 N」 + rest). LLM은 매뉴얼에 없는 항목을 「매뉴얼에 없음」이라고 적지 않고 비워 보내기도 하고, 있는 것을 빠뜨리기도 한다.
    화면에는 빈칸으로만 보이고 그대로 넣으면 글 없는 노드가 되니, 말없이 지나가지 않게 줄 이름을 댄다."""
    blank = [r for r in rows if not str(r['내용']).strip()]
    if not blank:
        return []
    return [block('problems', tone='info', title=f'내용이 빈 줄 {len(blank)}{rest}',
                  items=[(r['줄'], f'{r.get("절", "")} — 근거 문장 「{r["근거_문장"]}」' if r['근거_문장'] else f'{r.get("절", "")} — 근거 문장도 비어 있음') for r in blank[:12]])]


BLANK_READ = '개 — 매뉴얼에 없어서 비운 것인지 LLM이 빠뜨린 것인지 이대로는 알 수 없어요. 원문을 보고, 정말 없는 항목이면 「매뉴얼에 없음」이라고 적게 합니다'


def show(rows, asker):
    answer = session3()
    sops = OrderedDict()
    for r in rows:
        sops.setdefault(r['SOP'], []).append(r)
    if not rows:
        return [lead('뽑은 줄이 없어요 — extract가 빈 목록을 돌려줬어요', 'warn',
                     [asker.summary(), '이번에 돌린 문서의 지난 줄은 output/sop_rows.csv에서 뺐어요',
                      'LLM이 답한 것이 줄로 옮겨지지 않았는지, 청크마다 SOP를 뽑게 했는지 봅니다 — LLM의 답은 output/model_responses/에 있어요'])]
    missing = sum(1 for r in rows if r['원문'] == '원문에 없음')
    matched = [s for s in sops if s in answer]
    head = f'SOP {len(sops)}개 · 줄 {len(rows)}개를 뽑았어요 — ' + (f'근거 문장이 원문에 없는 줄 {missing}개' if missing else '근거 문장은 모두 원문에 있어요')
    sub = [asker.summary(), '뽑은 줄은 output/sop_rows.csv에 적었어요']
    if matched:
        sub.append(f'3회차 표에 있는 SOP {len(matched)}개는 3회차 표와 항목마다 나란히 놓고, 서로 다른 말을 칠했어요')
    blocks = [lead(head, 'warn' if missing else 'ok', sub), *blank_lines(rows, BLANK_READ)]
    keys = [k for k in (rows[0].keys() if rows else []) if k not in FIRST + ['원문']]
    for sop in matched + [s for s in sops if s not in answer]:
        items = sops[sop]
        meta = f'{items[0].get("문서_번호", "")} {items[0].get("판", "")}판 · {items[0].get("절", "")}'
        if sop in answer:
            table_rows = [[name, left, right, evidence(at)] + extras(at, keys) for name, left, right, at in side_by_side(answer[sop], items)]
            blocks.append(block('table', title=f'{sop} — 3회차 표와 나란히', note=meta,
                                columns=['항목', '3회차 표', '뽑은 것', '근거 문장'] + [label(k) for k in keys], rows=table_rows))
        else:
            blocks.append(block('table', title=sop, note=meta, columns=['항목', '내용', '근거 문장'] + [label(k) for k in keys],
                                rows=[[f'{label(r["항목"])} {r["순서"]}'.strip(), plain_cell(r['내용']), evidence([r])] + extras([r], keys) for r in items]))
    return blocks


COMMANDS = {
    'look': ('폴더의 문서', look),
    'sources': ('넣을 문서 고르기', sources),
    'chunks': ('청크로 나누기', chunks),
    'extract': ('청크마다 SOP 추출하기', extract),
}
