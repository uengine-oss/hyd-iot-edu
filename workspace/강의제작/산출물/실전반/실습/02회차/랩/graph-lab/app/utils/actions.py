"""명령마다 할 일 — python run.py · db · load · ask · clear. 따로 확인 화면을 만들지 않는다: 랩 DB가 돌려준 것(만든 개수 · 결과 줄 · 오류)을
그대로 터미널에 보이고, 넣은 그래프는 Neo4j Browser에서 본다. draft는 스키마 초안 기능을 이 폴더에서 다시 돌린다. 미리 만들어 둔 코드 — 고치지 않는다."""
import webbrowser

from app.utils import db as local_db
from app.utils import draft as DR
from app.utils import graphlab as G
from app.utils import mapping as M
from app.utils import schema as S
from app.utils.tables import DATA, FEATURES, OUTPUT, READ_NOTES, Problem, Stop, data_tables, read_expected, rel
from app.ui import show

RECEIVED = DATA / 'model'      # 받은 스키마(스키마 초안 기능이 낸 것)
DRAFTED = DR.SCHEMA_DIR       # 이 폴더에서 python run.py draft로 다시 뽑은 스키마(output/schema/)
LOAD_FILE = OUTPUT / 'load.cypher'
QUESTIONS = FEATURES / 'questions.cypher'


def current_schema():
    """넣는 스키마 — 이 폴더에서 다시 뽑은 것이 있으면 그것, 없으면 받은 것. 어느 쪽인지 늘 먼저 밝힌다."""
    folder, note = (DRAFTED, '이 폴더에서 python run.py draft로 다시 뽑은 스키마') if (DRAFTED / 'classes.csv').is_file() else (RECEIVED, '받은 스키마')
    show.say(f'[넣는 스키마] {rel(folder)}/ — {note}')
    schema, problems = S.read(folder)
    if problems:
        raise Stop(problems)
    return schema


def look(_):
    show.schema(current_schema())
    show.columns(data_tables())
    return 0


def db(args):
    state = local_db.prepare()
    if not args.no_open:
        webbrowser.open(state['browser'])
    return 0


def prepared(extra=None):
    """(Bound, Graph) — 스키마와 매핑 표로 엮은 것. 넣기 전 검증에 걸리면 그 목록과 실마리를 보이고 멈춘다."""
    bound = M.bind(current_schema(), data_tables())
    return bound, M.build(bound, extra)


def send_all(url, found, params):
    """만든 쿼리를 차례로 보낸다(쿼리마다 따로 들어간다). Neo4j가 오류를 내면 그 쿼리에서 멈춘다 → 종료 코드."""
    for k, (note, query, param) in enumerate(found):
        rows = params.get(param) if param else None
        result, error = G.send(url, query, {'rows': rows} if param else {})
        show.sent(note, query, len(rows) if param else None, result, error)
        if error:
            show.say(f'  이 쿼리에서 멈췄어요. 앞의 쿼리 {k}개만 들어갔고, 이 쿼리는 Neo4j가 되돌렸고, 뒤의 쿼리 {len(found) - k - 1}개는 보내지 않았어요.')
            return 1
    return 0


def load(_):
    try:
        bound, graph = prepared()
    except Stop as stop:
        show.problems(stop.problems, '넣기 전 검증 — 넣지 않았어요')
        if getattr(stop, 'notes', None):
            show.problems(stop.notes, '걸린 까닭을 찾는 실마리')
        return 1
    show.built(bound, graph)
    found = M.queries(bound)
    OUTPUT.mkdir(exist_ok=True)
    LOAD_FILE.write_text(M.cypher_text(found), encoding='utf-8', newline='\n')
    url = G.endpoint()
    before = G.counts(url)
    show.say(f'\n[만든 쿼리 — {rel(LOAD_FILE)}에도 적었어요]')
    code = send_all(url, found, M.rows(bound, graph))
    show.counts(before, G.counts(url))
    return code


def ask(_):
    if not QUESTIONS.is_file():
        raise Stop([Problem('쿼리 파일이 없어요', f'{rel(QUESTIONS)}가 없어요.')])
    found = G.questions(QUESTIONS)
    numbered = sorted(n for n in found if n is not None)
    if not numbered:
        show.say(f'{rel(QUESTIONS)}에 쿼리는 {len(found[None])}개 있는데, 어느 질문의 쿼리인지 적은 줄이 없어요.\n'
                 '이 글을 Codex에게 붙여 주고, 쿼리마다 바로 위에 「// 질문 1」처럼 질문 번호를 적은 줄을 넣어 달라고 한 뒤 다시 실행합니다.' if None in found else
                 f'{rel(QUESTIONS)}에 「// 질문 1」 같은 줄 아래 적은 쿼리가 아직 없어요 — 쿼리를 적은 뒤 다시 실행합니다.')
        return 1
    _, expected = read_expected()
    url = G.endpoint()
    for number in numbered:
        first, last, query = found[number][0]
        where = f'{rel(QUESTIONS)}:{first}' + (f'~{last}' if last != first else '')
        values = [v for n, v in expected if n == number] or [None]
        for value in values:
            params = {'value': value} if value is not None and '$value' in query else {}
            result, error = G.send(url, query, params)
            show.answer(number, value, where, expected.get((number, value), []), result, error)
        if len(found[number]) > 1:
            show.say(f'  질문 {number} 아래 쿼리가 {len(found[number])}개라 첫 쿼리만 보냈어요.')
        show.say()
    if None in found:
        show.say(f'첫 「// 질문 N」 줄보다 위에 적은 글은 보내지 않았어요({rel(QUESTIONS)}:{found[None][0][0]}~{found[None][-1][1]}).')
    left = sorted({n for n, _ in expected if n not in found})
    if left:
        show.say(f'답안지에는 있는데 쿼리가 없는 질문: {", ".join(map(str, left))}')
    if READ_NOTES:
        show.problems(READ_NOTES, '알아 둘 것')
    return 0


def clear(_):
    """랩 DB의 노드와 관계를 모두 지운다(유일 제약은 남긴다) — 매핑을 고쳐 처음부터 다시 넣을 때."""
    url = G.endpoint()
    before = G.counts(url)
    result, error = G.send(url, 'MATCH (n) DETACH DELETE n', {})
    show.sent('랩 DB의 노드와 관계를 모두 지움', 'MATCH (n) DETACH DELETE n', None, result, error)
    show.counts(before, G.counts(url))
    return 1 if error else 0


COMMANDS = {'look': look, 'db': db, 'load': load, 'ask': ask, 'clear': clear}


# ───────────── python run.py add — 돌아가는 랩 DB에 나중에 받은 설비만 더하기 ─────────────
NEW_UNIT = DATA.parent / 'extra' / 'new_unit'      # 나중에 받은 설비 자료 — 랩 맨 위 extra/ 안. 받은 원자료(data/) 밖이라 load · draft가 읽는 원자료와 섞이지 않는다


def add(_):
    """extra/new_unit/의 표를 받은 표 뒤에 이어 같은 매핑 표로 엮고(파일은 바꾸지 않는다), 새로 생긴 노드 · 연결만 load와 같은 쿼리로 보낸다.
    이미 있는 노드는 MERGE가 찾아 이으므로 함께 쓰는 노드가 두 벌 생기지 않는다 — 레이블마다 개수 전후로 본다."""
    from app.utils.tables import read_table
    if not NEW_UNIT.is_dir():
        raise Stop([Problem('나중에 받은 설비 자료가 없어요', f'{rel(NEW_UNIT)}/ 폴더가 없어요. 받은 실습 폴더 맨 위 extra 폴더 안에 있던 것이라, '
                                                    '옮기거나 지웠으면 받은 ZIP에서 그 폴더째 같은 자리로 다시 꺼내 둔 뒤 실행합니다.')])
    extra = {p.name: read_table(p) for p in sorted(NEW_UNIT.glob('*.csv'))}
    if not extra:
        raise Stop([Problem('나중에 받은 표가 없어요', f'{rel(NEW_UNIT)}/에 표(.csv)가 없어요.')])
    try:
        bound = M.bind(current_schema(), data_tables())      # 엮기는 한 번 — 스키마를 두 번 읽으면 「[넣는 스키마]」 줄이 두 번 찍혔다
        base, both = M.build(bound), M.build(bound, extra)
    except Stop as stop:
        show.problems(stop.problems, '넣기 전 검증 — 넣지 않았어요')
        if getattr(stop, 'notes', None):
            show.problems(stop.notes, '걸린 까닭을 찾는 실마리')
        return 1
    have = ({(c, i) for c, items in base.instances.items() for i in items}, {(r, p) for r, pairs in base.links.items() for p in pairs})
    params = M.rows(bound, both, only=have)
    show.say(f'[{rel(NEW_UNIT)}의 줄을 받은 표 뒤에 이어 엮었을 때 새로 생긴 것]')
    show.say('  ' + ' · '.join(f'{name} {len(items)}개' for name, items in params.items()))
    url = G.endpoint()
    before = G.counts(url)
    show.say(f'\n[보낸 쿼리 — load와 같은 쿼리({rel(LOAD_FILE)})에 새로 생긴 줄만]')
    code = send_all(url, M.queries(bound), params)
    show.counts(before, G.counts(url))
    return code


COMMANDS['add'] = add
