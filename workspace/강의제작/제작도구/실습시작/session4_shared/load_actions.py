"""검토해서 그래프에 넣기 — 뽑은 SOP를 그래프에 잇고 사람이 볼 줄을 골라 판정한 뒤 넣고, 보전팀 질문으로 확인한다. 명령마다 학생 기능(app/features/)을 불러 실행하고 결과를 블록으로 돌려준다. 미리 만들어 둔 코드 — 고치지 않는다.

맞다 · 틀리다는 가르지 않는다. 질문의 답은 답안지(app/features/expected_answers.csv)의 답 옆에 나란히 놓아 사람이 본다.
넣을 수 없는 곳(Neo4j가 돌려준 오류)은 그 쿼리를 짚어 알린다.
"""
from collections import OrderedDict
import re
import webbrowser

from app.utils import db as local_db
from app.utils import docs as D
from app.utils import graph as GR
from app.utils.common import Blank, block, call, lead
from app.utils.extract_actions import check_list      # 학생 기능이 돌려준 목록의 꼴 검사 — 추출 · 넣기가 한 벌을 쓴다

TITLE = '검토해서 그래프에 넣기'     # 영상 · 가이드 이름과 같다(4-5). 녹화 도구가 F5 뒤 이 제목의 앞머리를 본다 — 바꾸면 단계표 · 대본 조작 칸의 F5 제목도
EXTRACTED = D.DATA / 'extracted' / 'sop_rows.csv'      # 앞 편(SOP 추출)에서 받은 결과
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
    """SOP 줄 — 이 폴더에서 다시 뽑은 것(output/)이 있으면 그것, 없으면 앞 편에서 받은 것(data/extracted/).
    다시 뽑은 뒤에 받은 줄에 새 문서가 더해 왔으면(실전반 덧붙임 ZIP을 합친 때) 그 문서의 줄을 말없이 빼고 쓰지 않고 멈춘다."""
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
            why = f'판정 때 본 내용 「{v["내용"]}」 → 지금 「{row["내용"]}」'
        elif texts[key] and D.quoted(evidence, texts[key]) is False:
            why = f'판정의 근거 문장 「{evidence}」이 지금 원문({key[0]} {key[1]}판)에 없어요'
        else:
            why = ''
        out.append((v, why))
    return out


def reviews(rows):
    """판정 표에서 지금도 쓰는 판정(judged가 까닭 없이 둔 것)."""
    return [v for v, why in judged(rows) if not why]


def stale_reviews(rows):
    """판정 표에 있지만 쓰지 않는 판정 — [(줄, 까닭)]. 화면에 보여, 다시 판정할 줄이나 내용을 옮겨 적지 않은 판정을 놓치지 않게 한다."""
    return sorted((v['줄'], why) for v, why in judged(rows) if why)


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
        filled.append(f'비어 있던 랩 DB에 2회차 설비 · 부품 그래프를 넣었어요(쿼리 {sent}개)')
        if after_graph:
            filled += after_graph(url)
    nodes, rels = GR.counts(url)
    blocks = [lead('랩 DB가 켜져 있어요 — Neo4j Browser에서 그래프를 봅니다', 'ok', filled or '이미 들어 있는 그래프를 그대로 씁니다'),
              block('table', title='랩 DB에 든 노드', columns=['레이블', '개수'], rows=[[k, v] for k, v in nodes.items()], narrow=True),
              block('table', title='랩 DB에 든 관계', columns=['관계', '개수'], rows=[[k, v] for k, v in rels.items()], narrow=True),
              lead('Neo4j Browser 주소', 'info', [state['browser'], 'Username: neo4j / Password: 비워 둠'])]
    if not getattr(args, 'no_open', False):
        webbrowser.open(state['browser'])
    return blocks


def db(args):
    return '랩 DB 켜기', prepare_db(args)


NEW_UNIT = D.DATA / 'graph' / 'new_unit.cypher'      # 나중에 들어온 설비의 그래프 쿼리 — 받았을 때만 있다


def add(_):
    """나중에 들어온 설비를 돌아가는 랩 DB에 더한다(비우지 않는다). 쿼리는 MERGE라 여러 번 더해도 늘지 않는다."""
    if not NEW_UNIT.exists():
        raise D.Stop([(D.rel(NEW_UNIT), '더할 설비의 그래프 쿼리 파일이 없어요 — 새로 들어온 설비 자료를 받았을 때 쓰는 명령입니다')])
    url = GR.endpoint()
    before = GR.counts(url)
    sent = GR.run_file(url, NEW_UNIT)
    after = GR.counts(url)
    def rows_of(i):
        return [[k, before[i].get(k, 0), after[i].get(k, 0), {'delta': after[i].get(k, 0) - before[i].get(k, 0)}] for k in sorted(set(before[i]) | set(after[i]))]
    return '새 설비 더하기', [
        lead(f'{D.rel(NEW_UNIT)}의 쿼리 {sent}개를 보냈어요', 'ok'),
        block('table', title='노드 — 더하기 전과 뒤', columns=['레이블', '전', '뒤', '바뀐 수'], rows=rows_of(0), narrow=True),
        block('table', title='관계 — 더하기 전과 뒤', columns=['관계', '전', '뒤', '바뀐 수'], rows=rows_of(1), narrow=True)]


def link(_):
    rows = current_rows()
    url = GR.endpoint()
    found = check_list(call('link', 'link_rows', rows, GR.nodes(url)), LINK_KEYS, '개체 연결', 'link_rows')
    D.write_table(LINKS_FILE, ['줄', 'SOP', '항목', '이름', '노드', '레이블', '방법', '까닭'], found)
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
    return '개체 연결로 그래프의 설비 · 부품에 잇기', blocks


def pick(_, rows=None):
    """볼 줄 고르기 — rows를 주면 그 줄만(고친 판에서 다시 추출한 뒤 새로 뽑힌 줄), 아니면 지금 SOP 줄 전부."""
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
    blocks = [lead(f'SOP 줄 {len(rows)}개 가운데 볼 줄 {len(picked)}개' + (f' · 판정한 줄 {done}개' if done else ''), 'ok',
                   ['고른 줄은 output/review_list.csv에 적었어요'] + (['판정은 app/features/review_log.csv에서 읽어요'] if done else [])),
              block('table', columns=['줄', '내용', '근거 문장', '고른 까닭'] + (['판정', '고친 내용'] if done else []), rows=table_rows)]
    stale = stale_reviews(rows)
    if stale:
        blocks.append(block('problems', tone='info', title=f'판정 표에 있지만 쓰지 않은 판정 {len(stale)}개 — 판정한 뒤 그 줄의 내용이나 원문이 바뀌었어요. 지금 내용과 원문으로 다시 판정합니다',
                            items=stale))
    orphans = orphan_reviews(rows) if whole else []
    if orphans:
        blocks.append(block('problems', tone='warn', title=f'판정 표에 있지만 지금 SOP 줄에 없는 줄 {len(orphans)}개 — 줄 이름이 sop_rows.csv의 줄 열과 같아야 그 판정이 쓰여요',
                            items=orphans[:12]))
    if whole:
        blocks += links_note(rows, links)
    return '사람이 볼 줄 고르기', blocks


def relinked(rows, verdicts, url):
    """판정 표에서 「수정」으로 고친 줄은 고친 내용으로 다시 잇는다(개체 연결 기능을 그 줄만 다시 부른다) — 고친 이름이 그래프에도 고친 대로 이어지게."""
    fixed = {v['줄']: v['고친_내용'] for v in verdicts if v.get('판정') == '수정' and (v.get('고친_내용') or '').strip()}
    links = links_now()
    if not fixed:
        return links
    again = check_list(call('link', 'link_rows', [dict(r, 내용=fixed[r['줄']]) for r in rows if r['줄'] in fixed], GR.nodes(url)),
                       LINK_KEYS, '다시 개체 연결', 'link_rows')
    redone = {r['줄'] for r in again}
    return [l for l in links if l['줄'] not in redone] + again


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


def load(_):
    rows = current_rows()
    verdicts = reviews(rows)
    # 넣는 줄은 모두 판정이 있어야 한다 — 판정이 없는 줄을 넣으면 그래프에서 누가 어떻게 보고 넣었는지(출처)가 비고,
    # 판정 표의 줄 이름이 어긋나 판정이 쓰이지 않은 줄(「않는다」를 되살린 수정 같은)이 뽑힌 글 그대로 들어간다.
    judged_lines = {v['줄'] for v in verdicts}
    lacking = [r['줄'] for r in rows if r['줄'] not in judged_lines]
    if lacking:
        raise D.Stop([(D.rel(REVIEW), f'판정이 없는 줄 {len(lacking)}개(처음 몇 줄: {", ".join(lacking[:5])}) — 넣는 줄은 모두 판정이 있어야 해요. '
                                      '고른 줄은 판정을 말해 적고, 고르지 않은 줄은 볼 줄로 고르지 않았다는 까닭과 함께 채택으로 적은 뒤 넣습니다. '
                                      '판정 뒤에 내용이나 원문이 바뀐 줄은 python run.py pick에 「쓰지 않은 판정」으로 보입니다')]
                     + orphan_reviews(rows)[:6])
    statements = call('load', 'build_statements', rows, relinked(rows, verdicts, GR.endpoint()), verdicts)
    if not isinstance(statements, list) or not all(isinstance(s, (str, tuple)) for s in statements):
        raise D.Stop([('build_statements', '쿼리 글(또는 (쿼리, 값 dict)) 목록을 돌려줘야 해요')])
    url = GR.endpoint()
    before = GR.counts(url)
    before_keys = base_keys(url)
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
    def rows_of(i):
        return [[k, before[i].get(k, 0), after[i].get(k, 0), {'delta': after[i].get(k, 0) - before[i].get(k, 0)}] for k in sorted(set(before[i]) | set(after[i]))]
    return '그래프에 넣기', [
        lead(f'쿼리 {len(statements)}개를 보냈어요 — ' + (' · '.join(f'{name} {total[k]}개' for k, name in GR.STATS if total.get(k)) or '새로 생기거나 지운 것 없음'), 'ok',
             '보낸 쿼리는 output/load.cypher에 적었어요'),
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
    url = GR.endpoint()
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
    ('look', ('넣을 SOP 줄', lambda _: ('넣을 SOP 줄', [lead(f'SOP 줄 {len(current_rows())}개', 'info', '앞 실습에서 뽑은 것: data/extracted/sop_rows.csv')]))),
    ('db', ('랩 DB 켜기', db)),
    ('link', ('개체 연결로 그래프의 설비 · 부품에 잇기', link)),
    ('pick', ('사람이 볼 줄 고르기', pick)),
    ('load', ('그래프에 넣기', load)),
    ('ask', ('보전팀 질문 묻기', ask)),
    ('add', ('새 설비 더하기', add)),
])

# 앞 편의 명령(넣을 문서 고르기 · 청크로 나누기 · 추출)도 이 폴더에서 그대로 쓴다 — 다시 뽑으면 output/sop_rows.csv가 생기고 link · pick · load가 그 줄을 쓴다
from app.utils import extract_actions as EX      # noqa: E402
for _name in ('sources', 'chunks', 'extract'):
    COMMANDS[_name] = EX.COMMANDS[_name]
