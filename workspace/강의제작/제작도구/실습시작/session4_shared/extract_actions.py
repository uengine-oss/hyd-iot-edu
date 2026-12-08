"""매뉴얼에서 SOP 뽑기 — 명령마다 학생 기능(app/features/)을 불러 실행하고 결과를 블록으로 돌려준다. 미리 만들어 둔 코드 — 고치지 않는다.

맞다 · 틀리다는 가르지 않는다. 뽑은 줄을 3회차 SOP 표(data/session3_sop_table.csv)의 같은 SOP 옆에 나란히 놓고,
근거 문장이 원문에 글자 그대로 있는지만 컴퓨터가 센다. 뜻이 맞게 옮겨졌는지는 사람이 본다.
"""
from collections import OrderedDict

from app.utils import docs as D
from app.utils.common import Asker, Blank, block, call, lead

TITLE = '매뉴얼에서 SOP 뽑기'
SOURCE_KEYS = ('문서_번호', '판', '파일', '넣음', '까닭')
CHUNK_KEYS = ('조각_번호', '문서_번호', '판', '절', '글')
ROW_KEYS = ('SOP', '칸', '순서', '내용', '근거_문장')
ROWS_FILE = D.OUTPUT / 'sop_rows.csv'
EXTRACTED = D.DATA / 'extracted' / 'sop_rows.csv'      # 뒤 편 랩: 앞 편에서 받은 결과(이 폴더에서 다시 뽑으면 output/에 그 문서의 줄만 바꿔 쓴다)
FIRST = ['줄', '문서_번호', '판', '절', '조각_번호', 'SOP', '칸', '순서', '내용', '근거_문장']


def check_list(value, keys, what, where):
    if not isinstance(value, list):
        raise D.Stop([(where, f'{what} 목록(list)을 돌려줘야 해요 — 지금은 {type(value).__name__}')])
    bad = []
    for i, item in enumerate(value, 1):
        if not isinstance(item, dict):
            bad.append((f'{where}의 {i}번째', f'{what} 하나는 dict여야 해요'))
            continue
        missing = [k for k in keys if k not in item]
        if missing:
            bad.append((f'{where}의 {i}번째', f'키가 없어요: {", ".join(missing)}'))
    if bad:
        raise D.Stop(bad[:12])
    return value


def sources_now():
    found = call('sources', 'choose_sources', D.DATA, D.FEATURES)
    return check_list(found, SOURCE_KEYS, '문서', 'choose_sources')


def chosen():
    """넣는 문서 — choose_sources에서 넣음이 참인 것에 글을 더해."""
    out = []
    for doc in sources_now():
        if doc['넣음'] in (True, '넣음', '예', 'true', 'True', 1):
            out.append(dict(doc, 글=D.document_text(doc['파일'])))
    return out


def chunks_now(numbers=()):
    documents = chosen()
    if numbers:
        documents = [d for d in documents if d['문서_번호'] in numbers]
        if not documents:
            raise D.Stop([('python run.py extract', f'넣는 문서에 {", ".join(numbers)}가 없어요 — 넣는 문서: {", ".join(d["문서_번호"] for d in chosen())}')])
    found = check_list(call('chunks', 'make_chunks', documents), CHUNK_KEYS, '조각', 'make_chunks')
    ids = [c['조각_번호'] for c in found]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        raise D.Stop([('make_chunks', f'조각 번호가 겹쳐요: {", ".join(map(str, twice[:5]))} — 조각마다 다른 번호를 붙입니다')])
    return found


def look(_):
    """폴더의 문서와 보전팀 질문."""
    rows = D.document_list()
    blocks = [lead(f'문서 목록에 {len(rows)}줄, 보전팀 질문은 data/maintenance_request.md에 있어요'),
              block('table', title='문서 목록(data/document_list.csv)', columns=['문서 번호', '제목', '판', '시행일', '상태', '파일'],
                    rows=[[r['문서_번호'], r.get('제목', ''), r['판'], r.get('시행일', ''), r['상태'], r['파일']] for r in rows])]
    return '폴더의 문서', blocks


def sources(_):
    found = sources_now()
    D.write_json(D.OUTPUT / 'sources.json', found)
    used = [d for d in found if d['넣음'] in (True, '넣음', '예', 'true', 'True', 1)]
    return '넣을 문서 고르기', [
        lead(f'넣는 문서 {len(used)}편 · 빼는 문서 {len(found) - len(used)}편', 'ok'),
        block('table', columns=['문서 번호', '판', '파일', '넣음', '까닭'],
              rows=[[d['문서_번호'], d['판'], d['파일'], '넣음' if d in used else '뺌', d['까닭']] for d in found])]


def chunks(_):
    found = chunks_now()
    D.write_json(D.OUTPUT / 'chunks.json', found)
    per = OrderedDict()
    for c in found:
        per.setdefault(f'{c["문서_번호"]} {c["판"]}판', []).append(c)
    blocks = [lead(f'조각 {len(found)}개 — ' + ' · '.join(f'{k} {len(v)}개' for k, v in per.items()), 'ok')]
    blocks.append(block('table', columns=['조각 번호', '문서', '판', '절', '글자 수', '첫 줄'],
                        rows=[[c['조각_번호'], c['문서_번호'], c['판'], c['절'], len(str(c['글'])), str(c['글']).strip().splitlines()[0][:60] if str(c['글']).strip() else '']
                              for c in found]))
    for c in found[:40]:
        blocks.append(block('fold', title=f'{c["조각_번호"]} · {c["절"]} — 조각 글', text=str(c['글'])))
    return '조각으로 나누기', blocks


def numbered(rows):
    """줄마다 「SOP:칸:번호」 — 수행 단계는 순서, 그 밖은 그 SOP · 칸 안에서 나온 차례."""
    seen = {}
    for r in rows:
        key = (r['SOP'], r['칸'])
        seen[key] = seen.get(key, 0) + 1
        r['줄'] = f'{r["SOP"]}:{r["칸"]}:{r["순서"] or seen[key]}'
    return rows


def session3():
    """3회차 SOP 표 — {SOP: [(칸, 순서, 내용)]}."""
    out = OrderedDict()
    for _, r in D.table(D.DATA / 'session3_sop_table.csv', ROW_KEYS):
        out.setdefault(r['SOP'], []).append((r['칸'], r['순서'], r['내용']))
    return out


def extract(args):
    numbers = tuple(getattr(args, 'documents', None) or ())
    found_chunks = chunks_now(numbers)
    by_id = {c['조각_번호']: c for c in found_chunks}
    asker = Asker()
    rows = check_list(call('extract', 'extract', found_chunks, asker), ROW_KEYS, 'SOP 줄', 'extract')
    for r in rows:
        c = by_id.get(r.get('조각_번호'))
        for k in ('문서_번호', '판', '절'):
            if c and not r.get(k):
                r[k] = c[k]
        r['순서'] = str(r.get('순서') or '').strip()
    rows = numbered(rows)
    texts = {}
    for doc in chosen():
        texts[doc['문서_번호']] = doc['글']
    for r in rows:
        ok = D.quoted(r['근거_문장'], texts.get(r.get('문서_번호'), ''))
        r['원문'] = '' if ok is None else ('원문에 있음' if ok else '원문에 없음')
    done = {r.get('문서_번호') for r in rows} | set(numbers)
    base = ROWS_FILE if ROWS_FILE.exists() else EXTRACTED
    kept = [r for _, r in D.table(base)] if base.exists() else []
    kept = [r for r in kept if r.get('문서_번호') not in done]
    D.write_table(ROWS_FILE, FIRST, kept + rows)
    return '조각마다 SOP 뽑기', show(rows, asker)


def show(rows, asker):
    answer = session3()
    sops = OrderedDict()
    for r in rows:
        sops.setdefault(r['SOP'], []).append(r)
    missing = sum(1 for r in rows if r['원문'] == '원문에 없음')
    blocks = [lead(f'SOP {len(sops)}개 · 줄 {len(rows)}개 — 근거 문장이 원문에 없는 줄 {missing}개', 'warn' if missing else 'ok', asker.summary() + ' · output/sop_rows.csv에 적음')]
    extra = [k for k in (rows[0].keys() if rows else []) if k not in FIRST + ['원문']]
    for sop, items in sops.items():
        meta = f'{items[0].get("문서_번호", "")} {items[0].get("판", "")}판 · {items[0].get("절", "")}'
        if sop in answer:
            mine = {}
            for r in items:
                mine.setdefault(r['칸'], []).append(r)
            theirs = {}
            for slot, order, text in answer[sop]:
                theirs.setdefault(slot, []).append((order, text))
            slots = list(OrderedDict.fromkeys([s for s, _, _ in answer[sop]] + list(mine)))
            table_rows = []
            for slot in slots:
                left = ' / '.join((f'{o}. ' if o else '') + t for o, t in theirs.get(slot, [])) or '—'
                right = ' / '.join((f'{r["순서"]}. ' if r['순서'] and slot == '수행_단계' else '') + r['내용'] for r in mine.get(slot, [])) or '—'
                srcs = ' / '.join(r['근거_문장'] for r in mine.get(slot, []) if r['근거_문장']) or '—'
                mark = [r['원문'] for r in mine.get(slot, []) if r['원문']]
                more = [' / '.join(str(r.get(k, '')) for r in mine.get(slot, []) if r.get(k)) for k in extra]
                table_rows.append([slot, left, right, srcs, {'verdict': '원문에 없음' if '원문에 없음' in mark else ('원문에 있음' if mark else '—')}] + more)
            blocks.append(block('table', title=f'{sop} — 3회차 표와 나란히', note=meta,
                                columns=['칸', '3회차 표', '뽑은 것', '근거 문장', '근거'] + extra, rows=table_rows))
        else:
            blocks.append(block('table', title=sop, note=meta, columns=['칸', '내용', '근거 문장', '근거'] + extra,
                                rows=[[r['칸'] + (f' {r["순서"]}' if r['순서'] else ''), r['내용'], r['근거_문장'] or '—',
                                       {'verdict': r['원문'] or '—'}] + [str(r.get(k, '')) for k in extra] for r in items]))
    return blocks


COMMANDS = {
    'look': ('폴더의 문서', look),
    'sources': ('넣을 문서 고르기', sources),
    'chunks': ('조각으로 나누기', chunks),
    'extract': ('조각마다 SOP 뽑기', extract),
}
