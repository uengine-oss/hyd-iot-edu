"""뽑은 SOP를 그래프에 넣고 질문으로 확인하기 — 명령마다 학생 기능(app/features/)을 불러 실행하고 결과를 블록으로 돌려준다. 미리 만들어 둔 코드 — 고치지 않는다.

맞다 · 틀리다는 가르지 않는다. 질문의 답은 맞는 답 표(app/features/expected_answers.csv)의 답 옆에 나란히 놓아 사람이 본다.
넣을 수 없는 곳(Neo4j가 돌려준 오류)은 그 쿼리를 짚어 알린다.
"""
from collections import OrderedDict
import webbrowser

from app.utils import db as local_db
from app.utils import docs as D
from app.utils import graph as GR
from app.utils.common import Blank, block, call, lead

TITLE = '지식 후보를 노드에 잇고 검토해 넣은 뒤 역량 질문으로 확인하기'
EXTRACTED = D.DATA / 'extracted' / 'sop_rows.csv'      # 앞 편(SOP 뽑기)에서 받은 결과
ROWS_FILE = D.OUTPUT / 'sop_rows.csv'                  # 이 폴더에서 다시 뽑았으면 이쪽
LINKS_FILE = D.OUTPUT / 'links.csv'
PICK_FILE = D.OUTPUT / 'review_list.csv'
REVIEW = D.FEATURES / 'review_log.csv'
EXPECTED = D.FEATURES / 'expected_answers.csv'
QUESTIONS = D.FEATURES / 'questions.cypher'
GRAPH_FILE = D.DATA / 'graph' / 'session2_graph.cypher'
LINK_KEYS = ('줄', '이름', '노드', '방법')
PICK_KEYS = ('줄', '까닭')


def current_rows():
    """SOP 줄 — 이 폴더에서 다시 뽑은 것(output/)이 있으면 그것, 없으면 앞 편에서 받은 것(data/extracted/)."""
    path = ROWS_FILE if ROWS_FILE.exists() else EXTRACTED
    return [r for _, r in D.table(path, ('줄', 'SOP', '칸', '내용', '근거_문장'))]


def check_list(value, keys, what, where):
    if not isinstance(value, list):
        raise D.Stop([(where, f'{what} 목록(list)을 돌려줘야 해요 — 지금은 {type(value).__name__}')])
    bad = [(f'{where}의 {i}번째', f'키가 없어요: {", ".join(k for k in keys if k not in item)}')
           for i, item in enumerate(value, 1) if not isinstance(item, dict) or any(k not in item for k in keys)]
    if bad:
        raise D.Stop(bad[:12])
    return value


def quotes(rows):
    """줄마다 근거 문장이 원문(그 줄의 문서 · 판)에 글자 그대로 있나 — {줄: True · False · None}."""
    files = {(d['문서_번호'], d['판']): d['파일'] for d in D.document_list()}
    texts, out = {}, {}
    for r in rows:
        key = (r.get('문서_번호', ''), r.get('판', ''))
        if key not in texts:
            texts[key] = D.document_text(files[key]) if key in files else ''
        out[r['줄']] = D.quoted(r['근거_문장'], texts[key])
    return out


def reviews(rows):
    """판정 표에서 지금도 쓰는 판정 — 판정할 때 본 내용(내용 칸)이 지금 그 줄의 내용과 같은 것만. 다시 뽑아 내용이 바뀐 줄의 지난 판정은
    지난 글에 내린 것이라 쓰지 않는다(그 줄은 다시 판정한다). 줄 이름(SOP:칸:순서)은 다시 뽑으면 다른 글을 가리킬 수 있어서다."""
    if not REVIEW.exists():
        return []
    now = {r['줄']: r['내용'] for r in rows}
    return [v for _, v in D.table(REVIEW, ('줄', '판정', '내용')) if now.get(v['줄']) == v['내용']]


def stale_reviews(rows):
    """판정 표에 있지만 지금 그 줄의 내용과 달라 쓰지 않는 판정의 줄 — 화면에 수를 보여, 다시 판정할 줄이나 내용을 옮겨 적지 않은 판정을 놓치지 않게 한다."""
    if not REVIEW.exists():
        return []
    now = {r['줄']: r['내용'] for r in rows}
    used = {v['줄'] for v in reviews(rows)}
    return sorted({v['줄'] for _, v in D.table(REVIEW, ('줄', '판정', '내용')) if v['줄'] in now and v['줄'] not in used})


def links_now():
    return [r for _, r in D.table(LINKS_FILE)] if LINKS_FILE.exists() else []


def prepare_db(args, after_graph=None):
    """랩 DB를 켜고, 비어 있으면 2회차 그래프(와 after_graph가 넣는 것)를 넣는다."""
    state = local_db.prepare()
    url = GR.endpoint()
    filled = []
    if GR.is_empty(url):
        sent = GR.run_file(url, GRAPH_FILE)
        filled.append(f'비어 있던 랩 DB에 2회차 설비 · 부품 그래프를 넣었어요(쿼리 {sent}개)')
        if after_graph:
            filled += after_graph(url)
    nodes, rels = GR.counts(url)
    blocks = [lead('랩 DB가 켜져 있어요 — Neo4j Browser에서 그래프를 봅니다', 'ok', ' · '.join(filled) or '이미 들어 있는 그래프를 그대로 씁니다'),
              block('table', title='랩 DB에 든 것', columns=['레이블 · 관계', '개수'],
                    rows=[[k, v] for k, v in nodes.items()] + [[k, v] for k, v in rels.items()]),
              lead('Neo4j Browser 주소', 'info', state['browser'] + ' — Username: neo4j / Password: 비워 둠')]
    if not getattr(args, 'no_open', False):
        webbrowser.open(state['browser'])
    return blocks


def db(args):
    return '랩 DB 켜기', prepare_db(args)


def link(_):
    rows = current_rows()
    url = GR.endpoint()
    found = check_list(call('link', 'link_rows', rows, GR.nodes(url)), LINK_KEYS, '잇기', 'link_rows')
    D.write_table(LINKS_FILE, ['줄', 'SOP', '칸', '이름', '노드', '레이블', '방법', '까닭'], found)
    by = OrderedDict()
    for r in found:
        by[r['방법']] = by.get(r['방법'], 0) + 1
    return '그래프의 설비 · 부품에 잇기', [
        lead(f'이을 이름 {len(found)}개 — ' + ' · '.join(f'{k} {v}' for k, v in by.items()), 'ok', 'output/links.csv에 적음'),
        block('table', columns=['줄', '매뉴얼의 이름', '이은 노드', '레이블', '방법', '까닭'],
              rows=[[r['줄'], r['이름'], r['노드'] or '—', r.get('레이블', ''), {'verdict': r['방법']}, r.get('까닭', '')] for r in found])]


def pick(_):
    rows = current_rows()
    ok = quotes(rows)
    picked = check_list(call('review_pick', 'pick_rows', rows, links_now(), ok), PICK_KEYS, '고른 줄', 'pick_rows')
    D.write_table(PICK_FILE, ['줄', '까닭'], picked)
    by_line = {r['줄']: r for r in rows}
    verdict = {r['줄']: r for r in reviews(rows)}
    unknown = [p['줄'] for p in picked if p['줄'] not in by_line]
    if unknown:
        raise D.Stop([('pick_rows', f'SOP 줄에 없는 줄을 골랐어요: {", ".join(unknown[:5])}')])
    table_rows = []
    for p in picked:
        r = by_line[p['줄']]
        v = verdict.get(p['줄'], {})
        mark = ok.get(p['줄'])
        table_rows.append([p['줄'], r['내용'], r['근거_문장'] or '—', {'verdict': '—' if mark is None else ('원문에 있음' if mark else '원문에 없음')},
                           p['까닭'], {'verdict': v.get('판정', '—')}, v.get('고친_내용', '')])
    done = sum(1 for p in picked if p['줄'] in verdict)
    stale = stale_reviews(rows)
    note = (f' · 판정 표에 있지만 내용이 지금 줄과 달라 쓰지 않는 판정 {len(stale)}개({", ".join(stale[:4])}{" …" if len(stale) > 4 else ""}) — 그 줄은 지금 내용으로 다시 판정합니다'
            if stale else '')
    return '사람이 볼 줄 고르기', [
        lead(f'SOP 줄 {len(rows)}개 가운데 볼 줄 {len(picked)}개 · 판정한 줄 {done}개', 'ok', 'output/review_list.csv에 적음 — 판정은 app/features/review_log.csv' + note),
        block('table', columns=['줄', '내용', '근거 문장', '근거', '고른 까닭', '판정', '고친 내용'], rows=table_rows)]


def relinked(rows, verdicts, url):
    """판정 표에서 「수정」으로 고친 줄은 고친 내용으로 다시 잇는다(잇기 기능을 그 줄만 다시 부른다) — 고친 이름이 그래프에도 고친 대로 이어지게."""
    fixed = {v['줄']: v['고친_내용'] for v in verdicts if v.get('판정') == '수정' and (v.get('고친_내용') or '').strip()}
    links = links_now()
    if not fixed:
        return links
    again = check_list(call('link', 'link_rows', [dict(r, 내용=fixed[r['줄']]) for r in rows if r['줄'] in fixed], GR.nodes(url)),
                       LINK_KEYS, '다시 잇기', 'link_rows')
    redone = {r['줄'] for r in again}
    return [l for l in links if l['줄'] not in redone] + again


def load(_):
    rows = current_rows()
    verdicts = reviews(rows)
    statements = call('load', 'build_statements', rows, relinked(rows, verdicts, GR.endpoint()), verdicts)
    if not isinstance(statements, list) or not all(isinstance(s, (str, tuple)) for s in statements):
        raise D.Stop([('build_statements', '쿼리 글(또는 (쿼리, 값 dict)) 목록을 돌려줘야 해요')])
    url = GR.endpoint()
    before = GR.counts(url)
    total = {}
    for i, s in enumerate(statements, 1):
        query, params = (s, {}) if isinstance(s, str) else s
        result, error = GR.send(url, query, params)
        if error:
            raise D.Stop([(f'build_statements가 낸 {i}번째 쿼리', f'{error.get("message", "")} — 쿼리 앞부분: {query[:160]}')])
        for key, value in (result.get('stats') or {}).items():
            if isinstance(value, int) and not isinstance(value, bool) and value:      # contains_updates(참 · 거짓)는 세지 않는다
                total[key] = total.get(key, 0) + value
    (D.OUTPUT / 'load.cypher').write_text('\n'.join((s if isinstance(s, str) else s[0]).rstrip(';') + ';' for s in statements) + '\n', encoding='utf-8', newline='')
    after = GR.counts(url)
    names = dict(GR.STATS)
    labels = sorted(set(before[0]) | set(after[0]))
    kinds = sorted(set(before[1]) | set(after[1]))
    return '그래프에 넣기', [
        lead(f'쿼리 {len(statements)}개를 보냈어요 — ' + (' · '.join(f'{names.get(k, k)} {v}' for k, v in total.items()) or '바뀐 것 없음'), 'ok', '보낸 쿼리는 output/load.cypher'),
        block('table', title='넣기 전과 뒤', columns=['레이블 · 관계', '전', '뒤'],
              rows=[[k, before[0].get(k, 0), after[0].get(k, 0)] for k in labels] + [[k, before[1].get(k, 0), after[1].get(k, 0)] for k in kinds])]


def cell_text(cell):
    if isinstance(cell, list):
        return ' / '.join(cell_text(c) for c in cell)
    if isinstance(cell, dict):
        return ', '.join(f'{k}: {v}' for k, v in cell.items())
    return '' if cell is None else str(cell)


def ask(_):
    url = GR.endpoint()
    found = GR.questions(QUESTIONS)
    expected = OrderedDict()
    for _, r in D.table(EXPECTED, ('번호', '답')) if EXPECTED.exists() else []:
        expected.setdefault(r['번호'], []).append(r)
    blocks = [lead(f'질문 {len([n for n in found if n is not None])}개를 랩 DB에 물었어요', 'ok')]
    for number in sorted(n for n in found if n is not None):
        for first, last, query in found[number]:
            result, error = GR.send(url, query, {})
            if error:
                blocks.append(block('problems', title=f'질문 {number} — 쿼리가 돌지 않았어요', items=[(f'app/features/questions.cypher:{first}', error.get('message', ''))]))
                continue
            cols = result['columns']
            answer = [[cell_text(cell) for cell in r['row']] for r in result['data']]
            mine = expected.get(str(number), [])
            blocks.append(block('table', title=f'질문 {number} — 맞는 답', columns=['맞는 답', '근거 문장'], rows=[[e['답'], e.get('근거_문장', '')] for e in mine] or [['맞는 답 표에 아직 없음', '']]))
            blocks.append(block('table', title=f'질문 {number} — 그래프의 답({len(answer)}줄)', columns=cols, rows=answer or [['답이 없어요'] + [''] * (len(cols) - 1)]))
    return '보전팀 질문 묻기', blocks


COMMANDS = OrderedDict([
    ('look', ('넣을 SOP 줄', lambda _: ('넣을 SOP 줄', [lead(f'SOP 줄 {len(current_rows())}개', 'info', '앞 편에서 뽑은 것: data/extracted/sop_rows.csv')]))),
    ('db', ('랩 DB 켜기', db)),
    ('link', ('그래프의 설비 · 부품에 잇기', link)),
    ('pick', ('사람이 볼 줄 고르기', pick)),
    ('load', ('그래프에 넣기', load)),
    ('ask', ('보전팀 질문 묻기', ask)),
])

# 앞 편의 명령(넣을 문서 고르기 · 조각 · 뽑기)도 이 폴더에서 그대로 쓴다 — 다시 뽑으면 output/sop_rows.csv가 생기고 link · pick · load가 그 줄을 쓴다
from app.utils import extract_actions as EX      # noqa: E402
for _name in ('sources', 'chunks', 'extract'):
    COMMANDS[_name] = EX.COMMANDS[_name]
