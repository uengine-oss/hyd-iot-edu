"""개체 연결 · 검토 · 적재 — 뽑은 SOP를 그래프에 잇고 사람이 볼 줄을 골라 판정한 뒤 넣고, 보전팀 질문으로 확인한다. 명령마다 학생 기능(app/features/)을 불러 실행하고 결과를 블록으로 돌려준다. 미리 만들어 둔 코드 — 고치지 않는다.

맞다 · 틀리다는 가르지 않는다. 질문의 답은 답안지(app/features/expected_answers.csv)의 답 옆에 나란히 놓아 사람이 본다.
넣을 수 없는 곳(Neo4j가 돌려준 오류)은 그 쿼리를 짚어 알리고, 오류 없이 지나갔지만 찾는 노드가 없어 아무 일도 하지 않은 쿼리도 짚어 알린다.
"""
from collections import OrderedDict
import re

from app.utils import db as local_db
from app.utils import docs as D
from app.utils import graph as GR
from app.utils.common import Blank, block, call, lead
from app.utils.extract_actions import blank_lines, check_list      # 내용이 빈 줄 알리기 · 학생 기능이 돌려준 목록의 꼴 검사 — 추출 · 넣기가 한 벌을 쓴다

TITLE = '개체 연결 · 검토 · 적재'      # 실습 1(잇기 · 볼 줄) · 실습 2(판정 · 넣기 · 질문)에 걸친 랩 — 옛 「검토해서 그래프에 넣기」는 실습 1 화면에서 「아직 넣지 않았다」는 말과 부딪혔다
EXTRACTED = D.DATA / 'extracted' / 'sop_rows.csv'      # 앞에서 SOP를 뽑아 받은 결과
ROWS_FILE = D.OUTPUT / 'sop_rows.csv'                  # 이 폴더에서 다시 뽑았으면 이쪽
LINKS_FILE = D.OUTPUT / 'links.csv'
PICK_FILE = D.OUTPUT / 'review_list.csv'
SEEN_FILE = D.OUTPUT / 'review_seen.csv'      # 한 번이라도 볼 줄로 고른 줄 — 앞에서 골라 판정했지만 이번 고르기에서는 고르지 않은 줄을 따로 보이려고. 판정_기다림 ○는 판정 없이 화면에 나온 적이 있는 줄(picked_unread)
VERSIONS_FILE = D.OUTPUT / 'row_versions.csv'      # 이 폴더에서 한 번이라도 쓴 SOP 줄의 글 — 다시 뽑아 줄이 바뀐 뒤에도 지난 판정이 어느 글에 내린 것인지 안다(miscopied)
REVIEW = D.FEATURES / 'review_log.csv'
EXPECTED = D.FEATURES / 'expected_answers.csv'
QUESTIONS = D.FEATURES / 'questions.cypher'
GRAPH_FILE = D.DATA / 'graph' / 'session2_graph.cypher'
LINK_KEYS = ('줄', '이름', '노드', '방법')
LINK_COLUMNS = ['줄', 'SOP', '항목', '이름', '노드', '레이블', '방법', '까닭']      # output/links.csv의 열
PICK_KEYS = ('줄', '까닭')


def current_rows():
    """SOP 줄 — 이 폴더에서 다시 뽑은 것(output/)이 있으면 그것, 없으면 앞 편에서 받은 것(data/extracted/).
    다시 뽑은 뒤에 받은 줄에 새 문서가 더해 왔으면(받은 줄을 새 판으로 바꾼 때) 그 문서의 줄을 말없이 빼고 쓰지 않고 멈춘다."""
    keys = ('줄', 'SOP', '항목', '내용', '근거_문장')
    if not ROWS_FILE.exists():
        return [r for _, r in D.table(EXTRACTED, keys)]
    rows = [r for _, r in D.table(ROWS_FILE, keys)]
    came = sorted({r.get('문서_번호', '') for _, r in D.table(EXTRACTED)} - {r.get('문서_번호', '') for r in rows} - {''}) if EXTRACTED.exists() else []
    if came:
        raise D.Stop([(D.rel(ROWS_FILE), f'받은 줄(data/extracted/sop_rows.csv)에 있는 문서 {", ".join(came)}의 줄이 이 폴더에서 다시 뽑은 줄(output/sop_rows.csv)에 없어요. '
                                         f'다시 뽑은 줄이 있으면 그쪽을 먼저 써서예요 — 받은 줄을 그대로 쓰려면 output/sop_rows.csv를 지우고, '
                                         f'다시 뽑은 줄에 이어 쓰려면 python run.py extract {" ".join(came)}로 그 문서도 이 폴더에서 뽑습니다')])
    return rows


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


def same_text(a, b):
    """판정 때 본 내용과 지금 내용이 같은 글인가 — 띄어쓰기와 끝 문장부호만 다른 것은 같은 글이다.
    판정 표는 사람이 말한 판정을 Codex가 옮겨 적는 표라, 내용 칸을 옮기며 끝에 마침표가 붙는 일이 잦다(「…잡는다.」의 마침표 한 글자로 판정이 버려지지 않게).
    다시 뽑아 말이 달라진 줄은 여전히 다른 글이다."""
    def norm(text):
        return D.squash(text).rstrip('.。!?…')
    return norm(a) == norm(b)


def judged(rows):
    """판정 표의 판정마다 (판정, 쓰지 않는 까닭 — 쓰면 빈 글). 지금 SOP 줄에 없는 줄의 판정은 뺀다.
    판정은 그 줄의 내용을 근거 문장에 비춰 내린 것이라 둘 다 그대로일 때만 쓴다 — 판정할 때 본 내용(내용 칸)이 지금 그 줄의 내용과 같고,
    판정의 근거 문장이 지금 그 줄의 원문(그 줄의 문서 · 판)에 글자 그대로 있어야 한다. 다시 뽑아 내용이 바뀐 줄, 매뉴얼이 고쳐져 근거 문장이
    원문에서 사라진 줄의 지난 판정은 지난 글에 내린 것이라 쓰지 않고 그 줄을 다시 판정한다. 줄 이름(SOP:항목:순서)은 다시 뽑으면 다른 글을
    가리킬 수 있고, 뽑은 내용이 글자까지 같아도 고친 판의 원문은 다른 것을 말할 수 있어서다."""
    if not REVIEW.exists():
        return []
    now = {r['줄']: r for r in rows}
    files = {(d['문서_번호'], d['판']): d['파일'] for d in D.document_list()}
    texts, out = {}, []
    for _, v in D.table(REVIEW, ('줄', '판정', '내용')):
        row = now.get(v['줄'])
        if row is None:
            continue
        key = (row.get('문서_번호', ''), row.get('판', ''))
        if key not in texts:
            texts[key] = D.document_text(files[key]) if key in files else ''
        evidence = (v.get('근거_문장') or '').strip()
        if not same_text(v['내용'], row['내용']):
            why = f'판정 표의 내용 「{v["내용"]}」이 지금 그 줄의 내용 「{row["내용"]}」과 달라요'
        elif texts[key] and D.quoted(evidence, texts[key]) is False:
            why = f'판정의 근거 문장 「{evidence}」이 지금 원문({key[0]} {key[1]}판)에서 글자 그대로 찾아지지 않아요'
        else:
            why = ''
        out.append((v, why))
    return out


def reviews(rows):
    """판정 표에서 지금도 쓰는 판정(judged가 까닭 없이 둔 것)."""
    return [v for v, why in judged(rows) if not why]


def stale_reviews(rows):
    """판정 표에 있지만 쓰지 않는 판정 → ([(줄, 까닭)], 새 판정으로 바뀐 지난 판정 수). 같은 줄에 지금 쓰는 판정이 따로 있으면
    그 지난 판정은 다시 판정을 마친 것이라 목록에 넣지 않고 수만 센다 — 판정 표는 지난 판정을 지우지 않고 남겨 두기 때문이다."""
    found = judged(rows)
    live = {v['줄'] for v, why in found if not why}
    stale = sorted((v['줄'], why) for v, why in found if why and v['줄'] not in live)
    return stale, sum(1 for v, why in found if why and v['줄'] in live)


def known_texts(rows):
    """줄 이름마다 이 폴더에 있었던 글들 — 앞에서 받은 줄(data/extracted/), 지금 줄, 이 폴더에서 다시 뽑아 쓴 적 있는 줄. 지금 줄을 더해 파일에 남긴다."""
    out = {}
    for source in ([r for _, r in D.table(VERSIONS_FILE)] if VERSIONS_FILE.exists() else []), ([r for _, r in D.table(EXTRACTED)] if EXTRACTED.exists() else []), rows:
        for r in source:
            texts = out.setdefault(r['줄'], [])
            if r['내용'] not in texts:
                texts.append(r['내용'])
    D.write_table(VERSIONS_FILE, ['줄', '내용'], [{'줄': k, '내용': t} for k, texts in out.items() for t in texts])
    return out


def miscopied(rows):
    """판정 표에 옮겨 적다 어긋난 판정 — [(줄, 까닭)]. 줄 이름은 맞는데 「내용」이 이 폴더에 있었던 그 줄의 어느 글과도 다르거나, 「근거_문장」이 그 문서의 어느 판 원문에도 없는 것이다.
    지난 판에 내린 판정(그 글 · 그 문장이 지난 판에 있다)과 가른다. 이런 판정은 쓰이지 않는데, 그 줄에 뒤에서 채택이 새로 붙으면 사람이 뺀 줄이 말없이 그래프에 들어간다.
    그래서 다른 판정이 있어도 바로 적을 때까지 넣지 않는다."""
    if not REVIEW.exists():
        return []
    now, known, texts, out = {r['줄']: r for r in rows}, known_texts(rows), {}, []
    for n, v in D.table(REVIEW, ('줄', '판정', '내용')):
        row = now.get(v['줄'])
        if row is None:      # 줄 이름이 없는 판정은 orphan_reviews가 알린다
            continue
        doc = row.get('문서_번호', '')
        if doc not in texts:
            texts[doc] = [D.document_text(d['파일']) for d in D.document_list() if d['문서_번호'] == doc]
        evidence = (v.get('근거_문장') or '').strip()
        if not any(same_text(v['내용'], t) for t in known.get(v['줄'], [])):
            why = f'내용 칸에 「{v["내용"]}」이라고 적혀 있는데 뽑은 줄은 「{row["내용"]}」이에요'
        elif evidence and texts[doc] and not any(D.quoted(evidence, t) for t in texts[doc]):
            why = f'근거 문장 「{evidence}」이 {doc} 원문에 글자 그대로 없어요'
        else:
            continue
        out.append((v['줄'], f'{D.rel(REVIEW)}:{n}의 판정 「{v["판정"]}」 — {why}'))
    return out


FIX_COPY = '뽑은 줄의 내용과 원문의 문장을 글자 그대로 다시 적어야 그 판정이 쓰여요'
UNREAD = re.compile(r'고르지\s*않|읽지\s*않')      # 사람이 읽지 않고 채택한 줄이라고 남긴 까닭


def picked_unread():
    """사람의 판정을 기다리던 볼 줄인데 까닭에는 고르지 않았다 · 읽지 않았다고 적힌 판정 — [(줄, 까닭)]. 판정이 빠진 줄이 읽지 않은 줄과 함께 채택으로 채워진 것이다.
    기다리던 줄은 고르기 화면에 판정 없이 나온 줄이다 — 이미 채택한 줄이 새 문서를 더한 뒤 무작위로 다시 골라진 것은 아니다."""
    if not (PICK_FILE.exists() and SEEN_FILE.exists() and REVIEW.exists()):
        return []
    picked = {r['줄'] for _, r in D.table(PICK_FILE)} & {r['줄'] for _, r in D.table(SEEN_FILE) if r.get('판정_기다림')}
    last = {v['줄']: (n, v) for n, v in D.table(REVIEW, ('줄', '판정', '내용'))}      # 같은 줄에 판정이 여럿이면 맨 뒤의 것
    return [(line, f'{D.rel(REVIEW)}:{n}의 판정 「{v["판정"]}」 — 볼 줄로 고른 줄인데 까닭에는 「{v.get("까닭", "")}」이라고 적혀 있어요. 사람이 읽고 판정합니다')
            for line, (n, v) in last.items() if line in picked and UNREAD.search(v.get('까닭') or '')]


def links_now():
    """개체 연결 결과(output/links.csv) — 없으면 멈춘다. 개체 연결 없이 고르거나 넣으면 못 이은 이름이 든 줄이 고른 줄에서 빠지고 부품 관계가 생기지 않는다."""
    if not LINKS_FILE.exists():
        raise D.Stop([(D.rel(LINKS_FILE), '개체 연결 결과가 없어요 — 먼저 python run.py link로 매뉴얼의 이름을 그래프의 노드에 잇습니다')])
    return [r for _, r in D.table(LINKS_FILE)]


def links_note(rows, links):
    """개체 연결 결과에 지금 SOP 줄에 없는 줄이 있으면 알린다 — 다시 뽑아 줄이 바뀐 뒤 개체 연결을 다시 하지 않은 때."""
    now = {r['줄'] for r in rows}
    gone = sorted({l['줄'] for l in links} - now)
    if not gone:
        return []
    return [block('problems', tone='info', title=f'개체 연결 결과(output/links.csv)에 지금 SOP 줄에 없는 줄 {len(gone)}개 — 다시 뽑은 뒤라면 python run.py link로 다시 잇습니다',
                  items=[(g, '지금 SOP 줄에 없음') for g in gone[:12]])]


def orphan_reviews(rows):
    """판정 표에 있지만 그 줄 이름이 지금 SOP 줄에 없는 판정 — [(파일:줄, 까닭)]. 줄 이름이 한 글자만 달라도 그 판정은 쓰이지 않으니 짚어 보인다."""
    if not REVIEW.exists():
        return []
    now = {r['줄'] for r in rows}
    return [(f'{D.rel(REVIEW)}:{n}', f'줄 「{v["줄"]}」({v.get("판정", "")}) — 지금 SOP 줄에 이 이름의 줄이 없어 이 판정은 쓰이지 않아요')
            for n, v in D.table(REVIEW, ('줄', '판정', '내용')) if v['줄'] not in now]


def prepare_db(args, after_graph=None):
    """랩 DB를 켜고, 비어 있으면 2회차 그래프(와 after_graph가 넣는 것)를 넣는다."""
    try:
        state = local_db.prepare()
    except local_db.DockerOff:
        raise
    except RuntimeError as e:      # 랩 DB를 띄우다 멈춤(시작 대기 시간을 넘음 · 다른 실습의 DB) — 파이썬 오류 대신 그 까닭을 안내로 보인다
        raise GR.Off(str(e))
    url = GR.endpoint()
    filled = []
    if GR.is_empty(url):
        sent = GR.run_file(url, GRAPH_FILE)
        filled.append(f'비어 있던 랩 DB에 2회차 지식 그래프(설비 · 부품)를 넣었어요(쿼리 {sent}개)')
        if after_graph:
            filled += after_graph(url)
    GR.write_shape(url)
    nodes, rels = GR.counts(url)
    blocks = [lead('랩 DB가 켜져 있어요 — Neo4j Browser에서 그래프를 봅니다', 'ok', filled or '이미 들어 있는 그래프를 그대로 씁니다'),
              block('table', title='랩 DB에 든 노드', columns=['레이블', '개수'], rows=[[k, v] for k, v in nodes.items()], narrow=True),
              block('table', title='랩 DB에 든 관계', columns=['관계', '개수'], rows=[[k, v] for k, v in rels.items()], narrow=True),
              lead('Neo4j Browser 주소', 'info', [state['browser'], 'Username: neo4j / Password: 비워 둠'])]
    return blocks      # Neo4j Browser는 저절로 열지 않는다 — 쓸 때 터미널 · 결과 화면의 주소를 연다. DB를 켤 때마다 탭이 열리면 방금 열린 결과 화면과 엇갈린다


def db(args):
    return '랩 DB 켜기', prepare_db(args)


NEW_UNIT = D.DATA / 'graph' / 'new_unit.cypher'      # 나중에 들어온 설비의 그래프 쿼리 — 받았을 때만 있다


def add(_):
    """나중에 들어온 설비를 돌아가는 랩 DB에 더한다(비우지 않는다). 쿼리는 MERGE라 여러 번 더해도 늘지 않는다."""
    if not NEW_UNIT.exists():
        raise D.Stop([(D.rel(NEW_UNIT), '더할 설비의 그래프 쿼리 파일이 없어요 — 새로 들어온 설비 자료를 받았을 때 쓰는 명령입니다')])
    url = GR.ready()
    before = GR.counts(url)
    sent = GR.run_file(url, NEW_UNIT)
    GR.write_shape(url)
    after = GR.counts(url)
    def rows_of(i):
        return [[k, before[i].get(k, 0), after[i].get(k, 0), {'delta': after[i].get(k, 0) - before[i].get(k, 0)}] for k in sorted(set(before[i]) | set(after[i]))]
    return '새 설비 더하기', [
        lead(f'{D.rel(NEW_UNIT)}의 쿼리 {sent}개를 보냈어요', 'ok'),
        block('table', title='노드 — 더하기 전과 뒤', columns=['레이블', '전', '뒤', '바뀐 수'], rows=rows_of(0), narrow=True),
        block('table', title='관계 — 더하기 전과 뒤', columns=['관계', '전', '뒤', '바뀐 수'], rows=rows_of(1), narrow=True)]


def linked(rows, graph, what='개체 연결'):
    """개체 연결 기능을 부르고 돌려준 「노드」가 정말 그래프에 있는 노드의 id인지 본다 — 없는 id를 그대로 두면 넣을 때 아무것도 이어지지 않은 채 지나간다."""
    found = check_list(call('link', 'link_rows', rows, graph), LINK_KEYS, what, 'link_rows')
    ids = {str(n.get('id')) for nodes in graph.values() for n in nodes}
    wrong = OrderedDict((str(r['노드']), r['줄']) for r in found if str(r['노드'] or '').strip() and not str(r['노드']).startswith('new:') and str(r['노드']) not in ids)
    if wrong:
        raise D.Stop([(f'link_rows의 {line}', f'「노드」에 적은 「{node[:80]}」은 그래프에 있는 노드의 id가 아니에요 — 이은 노드마다 dict 하나씩, 그 노드의 id 하나를 적습니다')
                      for node, line in list(wrong.items())[:8]])
    return found


def link(_):
    rows = current_rows()
    url = GR.ready()
    found = linked(rows, GR.nodes(url))
    D.write_table(LINKS_FILE, LINK_COLUMNS, found)
    by = OrderedDict()
    for r in found:
        by[r['방법']] = by.get(r['방법'], 0) + 1
    loose = [r for r in found if not str(r['노드']).strip() or str(r['노드']).startswith('new:')]
    groups = OrderedDict()      # 같은 이름을 같은 방법으로 이은 줄은 한 줄로 — 설비마다 있는 구성 요소에 이은 줄이 수십 줄로 늘어서지 않게
    for r in found:
        if r in loose:
            continue
        g = groups.setdefault((r['이름'], r['방법'], r.get('레이블', '')), dict(nodes=[], sops=[], why=[]))
        for key, value in (('nodes', r['노드']), ('sops', r.get('SOP') or r['줄'].split(':')[0]), ('why', r.get('까닭', ''))):
            if value and value not in g[key]:
                g[key].append(value)
    blocks = [lead(f'이을 이름 {len(found)}개 — 방법별로 ' + ' · '.join(f'{k} {v}개' for k, v in by.items()), 'ok',
                   ['이은 결과는 output/links.csv에 적었어요', '같은 이름을 같은 노드들에 이은 줄은 한 줄로 묶어 보였어요'])]
    if loose:
        blocks.append(block('table', title=f'사람이 볼 것 — 못 정했거나 새로 세울 이름 {len(loose)}개', columns=['줄', '매뉴얼의 이름', '방법', '까닭'],
                            rows=[[r['줄'], r['이름'], {'verdict': r['방법']}, r.get('까닭', '')] for r in loose]))
    blocks.append(block('table', title=f'이은 이름 {sum(1 for r in found if r not in loose)}개 — 같은 이름끼리 묶음', columns=['매뉴얼의 이름', '이은 노드', '방법', 'SOP', '까닭'],
                        rows=[[name, {'lines': g['nodes']} if len(g['nodes']) > 1 else g['nodes'][0], {'verdict': how},
                               g['sops'][0] + (f' 외 {len(g["sops"]) - 1}개' if len(g['sops']) > 1 else ''),
                               {'lines': g['why']} if len(g['why']) > 1 else (g['why'][0] if g['why'] else '')]
                              for (name, how, _), g in groups.items()]))
    return '개체 연결로 그래프의 구성 요소 · 부품에 잇기', blocks


def pick(_, rows=None, what='SOP 줄'):
    """볼 줄 고르기 — rows를 주면 그 줄만(고친 판에서 다시 추출한 뒤 새로 뽑힌 줄 — what은 그 줄을 부르는 말), 아니면 지금 SOP 줄 전부."""
    whole = rows is None
    rows = current_rows() if whole else rows
    ok = quotes(rows)
    links = links_now()
    picked = check_list(call('review_pick', 'pick_rows', rows, links, ok), PICK_KEYS, '고른 줄', 'pick_rows')
    D.write_table(PICK_FILE, ['줄', '까닭'], picked)
    by_line = {r['줄']: r for r in rows}
    verdict = {r['줄']: r for r in reviews(rows)}
    unknown = [p['줄'] for p in picked if p['줄'] not in by_line]
    if unknown:
        raise D.Stop([('pick_rows', f'SOP 줄에 없는 줄을 골랐어요: {", ".join(unknown[:5])}')])
    done = sum(1 for p in picked if p['줄'] in verdict)
    table_rows = []
    for p in picked:
        r = by_line[p['줄']]
        cells = [p['줄'], r['내용'], {'evidence': [(r['근거_문장'], ok.get(p['줄']) is not False)] if r['근거_문장'] else []}, p['까닭']]
        if done:      # 판정을 적기 전에는 판정 칸을 늘어놓지 않는다
            v = verdict.get(p['줄'], {})
            cells += [{'verdict': v['판정']} if v.get('판정') else {'quiet': '아직'}, v.get('고친_내용', '') or {'quiet': '—'}]
        table_rows.append(cells)
    before = {s['줄']: s.get('판정_기다림', '') for _, s in D.table(SEEN_FILE)} if whole and SEEN_FILE.exists() else {}
    seen = [l for l in before if l in by_line]
    if whole:
        waiting = {l for l, mark in before.items() if mark} | {p['줄'] for p in picked if p['줄'] not in verdict}
        D.write_table(SEEN_FILE, ['줄', '판정_기다림'], [{'줄': l, '판정_기다림': '○' if l in waiting else ''} for l in dict.fromkeys(seen + [p['줄'] for p in picked])])
    now = {p['줄'] for p in picked}
    earlier = [l for l in seen if l not in now and l in verdict]      # 앞에서 골라 판정했는데 이번에는 고르지 않은 줄
    beside = [l for l in by_line if l not in now and l not in seen and l in verdict and verdict[l]['판정'] != '채택'] if whole else []      # 고른 적 없지만 사람이 고치거나 뺀 줄
    wrong = miscopied(rows)
    stale, replaced = stale_reviews(rows)
    stale = [s for s in stale if s[0] not in {line for line, _ in wrong}]
    blocks = [lead(f'{what} {len(rows)}개 가운데 볼 줄 {len(picked)}개' + (f' · 그 가운데 판정한 줄 {done}개' if done else ''), 'ok',
                   ['고른 줄은 output/review_list.csv에 적었어요'] + (['판정은 app/features/review_log.csv에서 읽어요'] if done else [])
                   + ([f'앞에서 골라 판정했지만 이번 고르기에서는 고르지 않은 줄 {len(earlier)}개는 아래에 따로 보여요'] if earlier else [])
                   + ([f'판정 표에 남은 지난 판정 {replaced}개는 같은 줄의 새 판정으로 바뀌어 쓰지 않아요'] if replaced else [])),
              *([lead(f'판정 표에 잘못 옮겨 적은 판정이 {len(wrong)}개 있어요 — 이 판정은 쓰이지 않아요', 'warn', FIX_COPY), block('problems', tone='warn', title='어느 줄인가', items=wrong[:12])] if wrong else []),
              block('table', columns=['줄', '내용', '근거 문장', '고른 까닭'] + (['판정', '고친 내용'] if done else []), rows=table_rows)]
    if earlier:
        blocks.append(block('table', title=f'앞에서 골라 판정했지만 이번 고르기에서는 고르지 않은 줄 {len(earlier)}개 — 판정은 판정 표에 그대로 있어요',
                            columns=['줄', '내용', '판정', '고친 내용'],
                            rows=[[l, by_line[l]['내용'], {'verdict': verdict[l]['판정']}, verdict[l].get('고친_내용', '') or {'quiet': '—'}] for l in earlier]))
    if beside:
        blocks.append(block('table', title=f'볼 줄로 고르지 않았지만 고치거나 뺀 줄 {len(beside)}개', columns=['줄', '내용', '판정', '고친 내용'],
                            rows=[[l, by_line[l]['내용'], {'verdict': verdict[l]['판정']}, verdict[l].get('고친_내용', '') or {'quiet': '—'}] for l in beside]))
    if stale:
        blocks.append(block('problems', tone='info', title=f'판정 표에 있지만 쓰지 않은 판정 {len(stale)}개 — 줄마다 까닭을 보고, 지금 내용과 원문으로 다시 판정합니다',
                            items=stale))
    orphans = orphan_reviews(rows) if whole else []
    if orphans:
        blocks.append(block('problems', tone='warn', title=f'판정 표에 있지만 지금 SOP 줄에 없는 줄 {len(orphans)}개 — 줄 이름이 sop_rows.csv의 줄 열과 같아야 그 판정이 쓰여요',
                            items=orphans[:12]))
    if whole:
        blocks += links_note(rows, links)
    return '사람이 볼 줄 고르기', blocks


def sections(text):
    """[(절 머리, 절 글)] — 「## 」로 시작하는 줄마다 한 절(그 아래 ### 줄은 그 절에 든다). 첫 ## 앞 글은 머리말로 둔다."""
    out, title, body = [], '머리말', []
    for line in text.splitlines():
        if line.startswith('## '):
            if title != '머리말' or ''.join(body).strip():
                out.append((title, '\n'.join(body).strip()))
            title, body = line[3:].strip(), []
        else:
            body.append(line)
    out.append((title, '\n'.join(body).strip()))
    return out


def section_of(sentence, doc, rev, own, *also):
    """근거 문장이 그 문서 · 판의 원문에서 어느 절에 있나 → 절 머리(「## 」 줄의 글). 문장이 여럿이면 첫 문장이 있는 절, 못 찾으면 빈 글.
    own은 그 줄을 뽑은 절(줄의 「절」)이다 — 정기 점검표의 「승인: 설비보전팀장.」처럼 절마다 되풀이되는 문장은 그 절에서 먼저 찾아야 다른 점검의 절이 적히지 않는다.
    거기 없으면 also로 준 절, 그래도 없으면 문서에 처음 나온 절이다.
    넣는 기능이 쓰는 도구다 — 검토하며 근거 문장을 고친 줄은 처음 뽑은 절이 아니라 고친 문장이 실제로 있는 절을 적어야, 그 절이 바뀔 때 이 지식을 찾는다."""
    files = {(d['문서_번호'], d['판']): d['파일'] for d in D.document_list()}
    key = (str(doc), str(rev))
    if key not in files or not str(sentence or '').strip():
        return ''
    parts = sections(D.document_text(files[key]))
    parts = [p for name in (own, *also) if name for p in parts if p[0] in name or name in p[0]] + parts
    for one in D.sentences(sentence):
        for title, body in parts:
            if D.quoted(one, title + '\n' + body):
                return title
    return ''


BASE_LABELS = ('Asset', 'Component', 'Part', 'Sensor', 'Model')      # 2회차 그래프의 레이블(data/graph/)


def base_keys(url):
    """넣기 전에 있던 2회차 레이블 노드(elementId) — 넣은 뒤 견줘 새로 생긴 설비 · 구성 요소 · 부품을 찾는다."""
    _, found = GR.rows(url, 'MATCH (n) WHERE any(l IN labels(n) WHERE l IN $base) RETURN elementId(n) AS key', {'base': list(BASE_LABELS)})
    return [r['key'] for r in found]


def grown(url, before):
    """이번 넣기로 새로 생긴 2회차 레이블 노드와 그 노드가 이어진 곳 → 블록. 개수만 보면 어디에도 매달리지 않은 노드가 생겨도 맞아 보인다
    — 설비에 달리지 않은 구성 요소는 설비를 물을 때 찾아가지 못하니 따로 알린다(2회차 그래프의 구성 요소는 모두 설비에 달려 있다)."""
    _, new = GR.rows(url, 'MATCH (n) WHERE any(l IN labels(n) WHERE l IN $base) AND NOT elementId(n) IN $before '
                          'OPTIONAL MATCH (n)-[r]-(m) '
                          "RETURN [l IN labels(n) WHERE l IN $base][0] AS label, coalesce(n.name, n.id) AS name, "
                          "collect(DISTINCT type(r) + ' — ' + coalesce(m.name, m.id, labels(m)[0])) AS near ORDER BY label, name",
                     {'base': list(BASE_LABELS), 'before': before})
    _, loose = GR.rows(url, 'MATCH (c:Component) WHERE NOT (:Asset)-[:HAS_COMPONENT]->(c) RETURN coalesce(c.name, c.id) AS name ORDER BY name')
    blocks = [block('table', title='새로 생긴 설비 · 구성 요소 · 부품 — 이어진 곳', columns=['레이블', '이름', '이어진 곳'],
                    rows=[[r['label'], r['name'], ' · '.join(r['near']) or '이어진 곳 없음'] for r in new])] if new else []
    if loose:
        blocks.append(block('problems', tone='info', title=f'설비에 달리지 않은 구성 요소 {len(loose)}개 — 설비를 물을 때 이 구성 요소의 조치까지 따라가지 못해요. '
                                                         '넣는 기능이 이 이름을 왜 새 구성 요소로 세웠는지 봅니다',
                            items=[(r['name'], '어느 설비의 HAS_COMPONENT에도 없음') for r in loose[:12]]))
    return blocks


NAMED = ('구성_요소', '준비사항')      # 그래프의 설비 · 부품 쪽 노드에 이어야 하는 항목(개체 연결이 잇는 항목)
NONE_YET = '매뉴얼에 없음'
# 줄 하나가 넣은 지식과 이어졌나 — 그 줄의 노드(개체 연결의 노드 id, 또는 판정 · 뽑은 줄 · 개체 연결에 적힌 이름의 2회차 레이블 노드)에서
# 2회차 레이블이 아닌 노드만 거쳐 두 걸음 안에, 그 줄의 SOP 번호를 속성 값으로 가진 노드(조치 방법 같은)가 있는가. 어느 관계 · 방향으로 이었는지는 묻지 않는다.
# 이름은 띄어쓰기 · 괄호 차이를 지우고 견준다(SAME_NAME) — 판정 표에 「주 펌프 A」라고 적은 것이 그래프의 「주 펌프 (A)」에 이어졌으면 이어진 것이다.
# 고친 이름이 구성 요소면 한쪽이 다른 쪽 안에 든 이름도 본다(near) — 개체 연결이 그렇게도 잇는다. 부품은 「씰 키트」와 「씰 키트(고온형)」이 다른 부품이라 그렇게 보지 않는다
# 번호 앞에 말을 붙여 적은 값(「SOP:SOP-COOL-11」)도 그 SOP로 본다 — 넣는 기능마다 식별자를 적는 꼴이 다르다
SAME_NAME = (' ', '·', '(', ')')
JOINED = ('UNWIND $lines AS line '
          'OPTIONAL MATCH (x) WHERE any(l IN labels(x) WHERE l IN $base) AND (x.id IN line.ids '
          '  OR any(t IN [reduce(s = toLower(toStringOrNull(x.name)), c IN $same_name | replace(s, c, ""))] WHERE t IN line.names '
          '         OR line.near AND any(n IN line.names WHERE t CONTAINS n OR n CONTAINS t))) '
          'WITH line, x, EXISTS { MATCH p = (x)-[*1..2]-(y) WHERE none(n IN tail(nodes(p)) WHERE any(l IN labels(n) WHERE l IN $base)) '
          '                       AND any(k IN keys(y) WHERE toStringOrNull(y[k]) ENDS WITH line.sop) } AS joined '
          'WITH line, collect(CASE WHEN joined THEN coalesce(x.id, x.name, elementId(x)) END) AS ok '
          'RETURN line.line AS line, line.name AS name, ok, [i IN line.ids WHERE NOT i IN ok] AS missing')


def unlinked_lines(url, rows, links, verdicts):
    """판정이 채택 · 수정인 구성 요소 · 준비사항 줄 가운데 넣은 뒤 어느 노드에도 이어지지 않은 줄 → 블록 목록.
    넣는 기능이 개체 연결 결과를 다 쓰지 않거나, 판정에서 이름을 고친 줄을 그 이름으로 잇지 않아도 쿼리는 오류 없이 다 들어간다 —
    설비에서 조치까지 가는 길이 없는 것을 질문할 때에야 알게 되니, 넣자마자 줄 이름과 함께 알린다. 개체 연결이 여러 노드(설비마다 있는 구성 요소)에 이은 줄은 그 노드가 모두 이어졌는지 본다."""
    verdict = {v['줄']: v for v in verdicts if v.get('판정') in ('채택', '수정')}
    by_line = OrderedDict()
    for l in links:
        by_line.setdefault(l['줄'], []).append(l)
    lines, renamed = [], set()
    for r in rows:
        v = verdict.get(r['줄'])
        if not v or r['항목'] not in NAMED:
            continue
        fixed = (v.get('고친_내용') or '').strip() if v.get('판정') == '수정' else ''
        name = fixed or str(r['내용']).strip()
        if not name or name.startswith(NONE_YET):
            continue
        if fixed:      # 판정에서 이름을 정한 줄 — 개체 연결의 노드가 아니라 판정 표의 그 이름(뒤에 붙은 수량을 뗀 이름도)으로 찾는다
            renamed.add(r['줄'])
            ids, names = [], sorted({fixed, re.sub(r'\s*\d.*$', '', fixed).strip()} - {''})
        else:
            mine = by_line.get(r['줄'], [])
            ids = sorted({str(l['노드']).strip() for l in mine if str(l.get('노드') or '').strip() and not str(l['노드']).startswith('new:')})
            names = sorted({name, *(str(l.get('이름') or '').strip() for l in mine)} - {''})
        lines.append({'line': r['줄'], 'sop': r['SOP'], 'name': name, 'ids': ids, 'near': bool(fixed) and r['항목'] == '구성_요소',
                      'names': [''.join(c for c in n.lower() if c not in SAME_NAME) for n in names]})
    if not lines:
        return []
    _, found = GR.rows(url, JOINED, {'lines': lines, 'base': list(BASE_LABELS), 'same_name': list(SAME_NAME)})
    bad = [r for r in found if not r['ok'] or r['missing']]
    if not bad:
        return []
    # 개체 연결 결과에 아예 없는 줄 — 다시 뽑거나 새 문서를 더한 뒤 개체 연결을 다시 하지 않은 것이다. 넣는 기능을 들여다봐도 고칠 것이 없으니 할 명령을 바로 말한다
    absent = {r['line'] for r in bad if r['line'] not in by_line and r['line'] not in renamed}
    todo = ([f'{len(absent)}개는 개체 연결 결과(output/links.csv)에 없는 줄이에요. python run.py link로 지금 SOP 줄을 그래프에 잇고 다시 넣습니다'] if absent else []) + \
           (['넣는 기능이 개체 연결 결과(links)의 노드와, 판정 표에서 고친 이름을 모두 쓰는지 봅니다'] if len(absent) < len(bad) else [])
    items = [(r['line'], f'「{r["name"]}」 — ' + ('개체 연결 결과에 이 줄이 없어요' if r['line'] in absent else f'이어지지 않은 노드 {", ".join(r["missing"][:4])}' + (' …' if len(r['missing']) > 4 else '') if r['ok'] else '이어진 노드가 없어요'))
             for r in bad[:12]]
    return [block('problems', tone='warn', title=f'판정이 채택 · 수정인 구성 요소 · 준비사항 줄 {len(lines)}개 가운데 {len(bad)}개가 넣은 지식과 이어지지 않았어요. ' + '. '.join(todo),
                  items=items + ([('그 밖', f'{len(bad) - 12}줄 더')] if len(bad) > 12 else []))]


OWN = ('수행_단계', '작업_전제_조건', '안전_조건', '금지_사항', '완료_확인_기준')      # 줄마다 노드가 따로 있어야 하는 항목
AROUND = ('UNWIND $sops AS sop MATCH (s) WHERE any(k IN keys(s) WHERE toStringOrNull(s[k]) ENDS WITH sop) '
          'MATCH p = (s)-[*0..2]-(y) WHERE none(n IN nodes(p) WHERE any(l IN labels(n) WHERE l IN $base)) '
          'RETURN DISTINCT sop, elementId(y) AS node, properties(y) AS props')


def overwritten_lines(url, rows, verdicts):
    """판정이 채택 · 수정인 작업 단계 · 조건 · 금지 사항 줄 가운데 넣은 뒤 그 내용이 적힌 노드가 없는 줄 → 블록 목록.
    한 SOP에 금지 사항이 세 줄인데 넣는 기능이 「SOP 번호 + 항목」으로만 같은 노드인지 가리면, 뒤의 줄이 앞의 줄을 덮어써 한 줄만 남는다. 쿼리는 오류 없이 다 들어가고
    개수도 늘어나 맞아 보이니, 넣자마자 사라진 줄의 이름을 댄다. 속성 이름은 넣는 기능마다 다르니 묻지 않고, 줄의 내용이 그 SOP 둘레의 어느 노드에든 적혀 있는지로 본다.
    한 SOP 안에서 노드 하나는 한 줄의 몫이다 — 같은 문장이 안전 조건과 금지 사항에 다 있을 때 하나가 사라진 것도 찾는다. 글이 같은 줄끼리 SOP 여럿이 노드 하나를 함께 쓰는 것은 사라진 것이 아니다."""
    verdict = {v['줄']: v for v in verdicts if v.get('판정') in ('채택', '수정')}
    lines, same = [], set()
    for r in rows:
        v = verdict.get(r['줄'])
        if not v or r['항목'] not in OWN:
            continue
        text = ((v.get('고친_내용') or '').strip() if v.get('판정') == '수정' else '') or str(r['내용']).strip()
        key = (r['SOP'], r['항목'], r['순서'], text)
        if text and not text.startswith(NONE_YET) and key not in same:      # 한 항목에 같은 글이 두 번 뽑혔으면 한 줄로 본다
            same.add(key)
            lines.append((r['줄'], r['SOP'], text))
    if not lines:
        return []
    _, around = GR.rows(url, AROUND, {'sops': sorted({sop for _, sop, _ in lines}), 'base': list(BASE_LABELS)})
    plain = lambda text: D.squash(text).rstrip('.。!?…')
    said = {}      # 그 SOP 둘레의 노드마다 적힌 글 — {SOP: [(노드, 글)]}
    for n in around:
        said.setdefault(n['sop'], []).append((n['node'], '\n'.join(plain(cell_text(value)) for value in n['props'].values())))
    taken = {}      # {(SOP, 노드): 그 노드를 제 몫으로 쓴 줄}

    def settle(line, seen):
        """그 줄의 내용이 적힌 노드를 하나 맡긴다 — 같은 SOP의 다른 줄이 먼저 맡은 노드면 그 줄을 다른 노드로 옮길 수 있는지 본다."""
        for node, text in said.get(line[1], []):
            if node in seen or plain(line[2]) not in text:
                continue
            seen.add(node)
            if (line[1], node) not in taken or settle(taken[line[1], node], seen):
                taken[line[1], node] = line
                return True
        return False

    bad = [line for line in lines if not settle(line, set())]
    if not bad:
        return []
    items = [(line, f'「{text[:70]}{"…" if len(text) > 70 else ""}」 — 이 내용이 적힌 노드가 없어요') for line, _, text in bad[:12]]
    return [block('problems', tone='warn', title=f'판정이 채택 · 수정인 작업 단계 · 조건 · 금지 사항 줄 {len(lines)}개 가운데 {len(bad)}개가 그래프에 남지 않았어요. '
                                                 '한 SOP에 금지 사항이 세 줄이면 노드도 세 개여야 해요. 노드 하나에 적으면 나중에 넣은 줄이 앞줄을 덮어써요. 넣는 기능이 줄마다 다른 노드로 만드는지, 수정한 줄은 고친 내용으로 넣는지 봅니다',
                  items=items + ([('그 밖', f'{len(bad) - 12}줄 더')] if len(bad) > 12 else []))]


AT = re.compile(r'\s*\(line \d+, column \d+ \(offset: \d+\)\)')


def broken(queries, bad):
    """Neo4j가 받지 않은 쿼리 [(차례, 오류)] → 멈춘 자리와 까닭. 같은 까닭은 한 줄로 모으고, 그래프가 그대로라는 것을 함께 알린다."""
    same = OrderedDict()
    for i, error in bad:
        same.setdefault(AT.split(error.get('message', ''))[0], []).append((i, error.get('message', '')))
    out = [(f'build_statements가 낸 {hits[0][0]}번째 쿼리' + (f'와 같은 까닭으로 멈춘 쿼리 {len(hits) - 1}개' if len(hits) > 1 else ''),
            f'{hits[0][1]} — 쿼리 앞부분: {queries[hits[0][0] - 1][0][:160]}') for hits in list(same.values())[:6]]
    if len(same) > 6:
        out.append(('그 밖', f'까닭이 다른 곳이 {len(same) - 6}가지 더 있어요'))
    return out + [('그래프', '넣기 전 그대로예요. 틀린 쿼리가 하나라도 있으면 아무것도 넣지 않으니, 고친 뒤 다시 넣으면 됩니다')]


def load(args):
    rows = current_rows()
    verdicts = reviews(rows)
    # 넣는 줄은 모두 판정이 있어야 한다 — 판정이 없는 줄을 넣으면 그래프에서 누가 어떻게 보고 넣었는지(출처)가 비고,
    # 판정 표의 줄 이름이 어긋나 판정이 쓰이지 않은 줄(「않는다」를 되살린 수정 같은)이 뽑힌 글 그대로 들어간다.
    if wrong := miscopied(rows) + picked_unread():      # 사람이 뺀 줄 · 사람이 봐야 할 줄이 채택으로 새로 채워져 말없이 들어가지 않게, 다른 판정이 있어도 멈춘다
        raise D.Stop([(D.rel(REVIEW), f'판정 표에서 바로 적어야 할 판정 {len(wrong)}개 — {FIX_COPY}. 그 줄에 다른 판정을 덧붙였으면 사람이 정한 것인지도 봅니다')] + wrong[:12])
    judged_lines = {v['줄'] for v in verdicts}
    stale = dict(stale_reviews(rows)[0])      # 판정은 있지만 쓸 수 없는 줄 — 그 까닭
    unusable = [r['줄'] for r in rows if r['줄'] not in judged_lines and r['줄'] in stale]
    lacking = [r['줄'] for r in rows if r['줄'] not in judged_lines and r['줄'] not in stale]
    if lacking or unusable:
        problems = []
        if lacking:
            problems.append((D.rel(REVIEW), f'판정이 없는 줄 {len(lacking)}개(처음 몇 줄: {", ".join(lacking[:5])}) — 넣는 줄은 모두 판정이 있어야 해요. '
                                            '고른 줄은 판정을 말해 적고, 고르지 않은 줄은 사람이 읽지 않은 줄이라는 까닭과 함께 채택으로 적은 뒤 넣습니다'))
        if unusable:
            problems.append((D.rel(REVIEW), f'판정이 있지만 쓸 수 없는 줄 {len(unusable)}개 — 아래 까닭을 보고 그 줄을 지금 내용과 원문으로 다시 판정합니다'))
            problems += [(line, stale[line]) for line in unusable[:6]]
        raise D.Stop(problems + orphan_reviews(rows)[:6])
    links = links_now()
    statements = call('load', 'build_statements', rows, links, verdicts)
    if not isinstance(statements, list) or not all(isinstance(s, (str, tuple)) for s in statements):
        raise D.Stop([('build_statements', '쿼리 글(또는 (쿼리, 값 dict)) 목록을 돌려줘야 해요')])
    url = GR.ready()
    before = GR.counts(url)
    before_keys = base_keys(url)
    total, empty = {}, OrderedDict()      # empty: 찾는 노드가 없어 아무 일도 하지 않은 쿼리 — {쿼리 글: [넘긴 값 …]}
    queries = [(s, {}) if isinstance(s, str) else s for s in statements]
    if bad := GR.check(url, queries):
        raise D.Stop(broken(queries, bad))
    # 빠지는 줄이 있으면 확정하지 않는다 — 넣고 나서 알리면, 기능을 고쳐 다시 넣어도 잘못 들어간 노드가 남는다
    missing = None if getattr(args, 'anyway', False) else lambda tx: [*unlinked_lines(tx, rows, links, verdicts), *overwritten_lines(tx, rows, verdicts)]
    try:
        sent, stopped = GR.send_all(url, queries, missing)
    except GR.Held as held:
        return '그래프에 넣기', [lead('아직 넣지 않았어요 — 빠지는 줄이 있어요. 그래프는 넣기 전 그대로예요', 'stop',
                                ['아래에 나온 줄을 Codex에 붙여 넣고 넣는 기능을 고친 뒤, 이 명령을 다시 실행합니다',
                                 '빼려고 정한 줄이라 이대로 넣으려면 python run.py load --anyway를 실행합니다']), *held.blocks]
    if stopped:
        raise D.Stop(broken(queries, [stopped]))
    for (query, params), (result, found) in zip(queries, sent):
        if found == 0:
            empty.setdefault(' '.join(query.split()), []).append(' · '.join(f'{k} = {v}' for k, v in (params or {}).items() if isinstance(v, (str, int))))
        for key, value in (result.get('stats') or {}).items():
            if isinstance(value, int) and not isinstance(value, bool) and value:      # contains_updates(참 · 거짓)는 세지 않는다
                total[key] = total.get(key, 0) + value
    (D.OUTPUT / 'load.cypher').write_text('\n'.join((s if isinstance(s, str) else s[0]).rstrip(';') + ';' for s in statements) + '\n', encoding='utf-8', newline='')
    GR.write_shape(url)
    after = GR.counts(url)
    def rows_of(i):
        return [[k, before[i].get(k, 0), after[i].get(k, 0), {'delta': after[i].get(k, 0) - before[i].get(k, 0)}] for k in sorted(set(before[i]) | set(after[i]))]
    # 찾는 노드가 없어 아무 일도 하지 않은 쿼리는 모두 한 목록에 — 바뀐 것만 고치려고 일부러 지나가게 쓴 쿼리(WHERE로 거른 것)인지, 이으려다 못 이은 쿼리인지는
    # 쿼리 글의 꼴로 가르지 않는다(노드를 찾는 데 WHERE를 쓴 쿼리도 흔하다). 줄마다 이어졌는지는 아래 unlinked_lines가 따로 본다
    return '그래프에 넣기', [
        lead(f'쿼리 {len(statements)}개를 보냈어요 — ' + (' · '.join(f'{name} {total[k]}개' for k, name in GR.STATS if total.get(k)) or '새로 생기거나 지운 것 없음'), 'ok',
             ['보낸 쿼리는 output/load.cypher에 적었어요']),
        *([block('problems', tone='info', title=f'찾는 노드가 없어 아무 일도 하지 않은 쿼리 {sum(map(len, empty.values()))}개 — 바뀐 것만 고치려고 일부러 지나가게 쓴 쿼리면 그대로 두고, '
                                                '이으려던 쿼리면 아래 관계 표에서 생겼는지와, 넣는 기능이 노드를 무엇으로 찾는지 봅니다(개체 연결 결과의 「노드」는 그 노드의 id 속성이에요)',
                 items=[(f'같은 쿼리 {len(values)}개' if len(values) > 1 else '쿼리 1개', q[:160] + ('…' if len(q) > 160 else '') + (f' — 넘긴 값 {values[0][:120]}' if values[0] else ''))
                        for q, values in list(empty.items())[:6]])] if empty else []),
        *unlinked_lines(url, rows, links, verdicts),
        *overwritten_lines(url, rows, verdicts),
        *blank_lines([r for r in rows if r['줄'] in {v['줄'] for v in verdicts if v['판정'] == '채택'}], '개를 채택했어요. 넣을 글이 없는 줄이라 그대로 넣으면 글 없는 노드가 생겨요. 넣는 기능이 이 줄을 건너뛰는지 봅니다'),
        block('table', title='노드 — 넣기 전과 뒤', columns=['레이블', '전', '뒤', '바뀐 수'], rows=rows_of(0), narrow=True),
        block('table', title='관계 — 넣기 전과 뒤', columns=['관계', '전', '뒤', '바뀐 수'], rows=rows_of(1), narrow=True),
        *grown(url, before_keys)]


def cell_text(cell):
    """Neo4j가 돌려준 값 하나의 글 — 목록은 「 / 」로, 맵은 빈 값을 빼고 「키: 값」을 「 · 」로 잇는다."""
    if isinstance(cell, list):
        return ' / '.join(cell_text(c) for c in cell)
    if isinstance(cell, dict):
        return ' · '.join(f'{k}: {cell_text(v)}' for k, v in cell.items() if cell_text(v).strip())
    return '' if cell is None else str(cell)


def cell(value):
    """결과 화면의 칸 하나 — 값이 여럿인 목록은 칸 안에서 줄을 나눠 보인다."""
    if isinstance(value, list) and len(value) > 1:
        return {'lines': [cell_text(v) for v in value if cell_text(v).strip()] or ['']}
    return cell_text(value)


MEMO = D.DATA / 'maintenance_request.md'
NUMBERED = re.compile(r'^\s*(\d+)\.\s+(.+?)\s*$')


def question_texts():
    """보전팀 요청(data/maintenance_request.md)의 번호 붙은 질문 — {번호: 질문 글}. 요청에 없는 번호(학생이 더한 질문)는 질문 쿼리 파일의
    「// 질문 N — 글」 줄의 글로 보인다. 보전팀이 물은 말이 먼저다 — 쿼리 주석은 사람마다 달리 적는다."""
    out = {}
    if QUESTIONS.exists():
        for line in D.read_text(QUESTIONS).splitlines():
            m = re.match(r'^\s*//\s*질문\s*(\d+)\s*[—:-]\s*(.+?)\s*$', line)
            if m:
                out[int(m.group(1))] = m.group(2)
    if MEMO.exists():
        for line in D.read_text(MEMO).splitlines():
            m = NUMBERED.match(line)
            if m:
                out[int(m.group(1))] = m.group(2)
    return out


def ask(_):
    url = GR.ready()
    found = GR.questions(QUESTIONS)
    expected = OrderedDict()
    for _, r in D.table(EXPECTED, ('번호', '답')) if EXPECTED.exists() else []:
        expected.setdefault(r['번호'], []).append(r)
    texts = question_texts()
    numbers = sorted(n for n in found if n is not None)
    blocks = [lead(f'질문 {len(numbers)}개를 랩 DB에 물었어요', 'ok', '질문마다 답안지의 답과 그래프의 답을 함께 묶어 보였어요')]
    for number in numbers:
        inner = []
        mine = expected.get(str(number), [])
        inner.append(block('table', title='답안지', columns=['답', '근거 문장'],
                           rows=[[e['답'], e.get('근거_문장', '')] for e in mine] or [[{'quiet': '답안지에 아직 없음'}, '']]))
        for first, last, query in found[number]:
            result, error = GR.send(url, query, {})
            if error:
                inner.append(block('problems', title='쿼리가 돌지 않았어요', items=[(f'app/features/questions.cypher:{first}', error.get('message', ''))]))
                continue
            cols = result['columns']
            answer = [[cell(value) for value in r['row']] for r in result['data']]
            inner.append(block('table', title=f'그래프의 답 {len(answer)}줄', columns=cols, rows=answer or [[{'quiet': '답이 없어요'}] + [''] * (len(cols) - 1)]))
        blocks.append(block('question', label=f'질문 {number}', text=texts.get(number, ''), blocks=inner))
    return '보전팀 질문 묻기', blocks


COMMANDS = OrderedDict([
    ('look', ('넣을 SOP 줄', lambda _: ('넣을 SOP 줄', [lead(f'SOP 줄 {len(current_rows())}개', 'info', '앞에서 뽑은 것: data/extracted/sop_rows.csv')]))),
    ('db', ('랩 DB 켜기', db)),
    ('link', ('개체 연결로 그래프의 구성 요소 · 부품에 잇기', link)),
    ('pick', ('사람이 볼 줄 고르기', pick)),
    ('load', ('그래프에 넣기', load)),
    ('ask', ('보전팀 질문 묻기', ask)),
    ('add', ('새 설비 더하기', add)),
])

# 앞 편의 명령(넣을 문서 고르기 · 청크로 나누기 · 추출)도 이 폴더에서 그대로 쓴다 — 다시 뽑으면 output/sop_rows.csv가 생기고 link · pick · load가 그 줄을 쓴다
from app.utils import extract_actions as EX      # noqa: E402
for _name in ('sources', 'chunks', 'extract'):
    COMMANDS[_name] = EX.COMMANDS[_name]
