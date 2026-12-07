"""명령마다 할 일 — python run.py · db · constraints · load. 따로 확인 화면을 만들지 않는다: 랩 DB가 돌려준 것(만든 개수 · 결과 줄 · 오류)을 그대로 터미널에 보이고,
넣은 것은 Neo4j Browser에서 본다. 미리 만들어 둔 코드 — 고치지 않는다."""
import webbrowser

from app.utils import design as D
from app.utils import graphlab as G
from app.utils import db as local_db
from app.ui import show

FEATURES = D.FEATURES


def look(_):
    """받은 모델과, 넣을 때 쿼리에 넘기는 줄."""
    schema, graph = G.model()
    show.model(schema, graph, G.rows(schema, graph), G.keys(schema))


def db(args):
    state = local_db.prepare()
    if not args.no_open:
        webbrowser.open(state['browser'])
    return 0


def send_file(name, params=None, note=''):
    path = FEATURES / name
    if not path.is_file():
        raise D.Stop([D.Problem('쿼리 파일이 없어요', f'{D.rel(path)}가 없어요.')])
    found = G.statements(path)
    if not found:
        show.say(f'{D.rel(path)}에 쿼리가 아직 없어요 — 쿼리를 적은 뒤 다시 실행합니다.')
        return 1
    if params is not None:
        show.sent(params, note)
    done = G.run_file(path, params or {})
    return show.results(D.rel(path), done, len(found))


def constraints(_):
    return send_file('constraints.cypher')


def load(_):
    schema, graph = G.model()
    return send_file('load.cypher', G.rows(schema, graph), '받은 모델대로 원자료를 엮은 줄')


COMMANDS = {'look': look, 'db': db, 'constraints': constraints, 'load': load}


# ───────────── python run.py add — 돌아가는 랩 DB에 나중에 받은 설비만 더하기 ─────────────
NEW_UNIT = 'new_unit'      # 나중에 받은 자료가 든 data/ 아래 폴더


def add(_):
    """data/new_unit/의 표를 받은 표 뒤에 이어 받은 모델대로 엮고(파일은 바꾸지 않는다), 그 가운데 새로 생긴 인스턴스 · 연결만 add_unit.cypher에 넘긴다."""
    source = D.DATA / NEW_UNIT
    extra = {p.name: D.read_table(p) for p in sorted(source.glob('*.csv'))}
    if not extra:
        raise D.Stop([D.Problem('나중에 받은 표가 없어요', f'{D.rel(source)}에 표(.csv)가 없어요.')])
    schema, base = G.model()
    _, both = G.model(extra)
    have = ({(c, i) for c, items in base.instances.items() for i in items}, {(r, p) for r, pairs in base.links.items() for p in pairs})
    return send_file('add_unit.cypher', G.rows(schema, both, only=have), f'{D.rel(source)}의 줄을 받은 표 뒤에 이어 엮었을 때 새로 생긴 것만')


COMMANDS['add'] = add
