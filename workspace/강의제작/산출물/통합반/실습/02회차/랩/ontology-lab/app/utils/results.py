from pathlib import Path
import traceback
HERE = Path(__file__).resolve().parents[2]

class Stop(Exception):
    """단계를 멈추는 알려진 까닭(표 꼴 어긋남 · 표를 고친 뒤 아직 넣지 않음 · 없는 파일). 글은 그대로 화면에 빨갛게 쓴다."""


class Blank(Stop):
    """`app/features/`의 표에 이 단계 몫이 아직 비었음(예: 클래스 표나 질문 표에 줄이 아직 없음). 그 표를 채운 뒤 실행한다."""


def rel(path):
    """화면에 쓰는 경로 — 이 폴더 기준 상대 경로(절대 경로를 쓰지 않는다)."""
    p = Path(path)
    try:
        return p.resolve().relative_to(HERE).as_posix()
    except ValueError:
        return p.name


def table(title, columns, rows, note=''):
    """표. rows = [[칸, …]] 또는 [dict]. 행이 많으면 접고, 글자 거르기 · 정렬을 붙인다."""
    rows = [[r.get(c, '') for c in columns] if isinstance(r, dict) else list(r) for r in rows]
    return {'kind': 'table', 'title': title, 'columns': list(columns), 'rows': rows, 'note': note}


def note(text):
    return {'kind': 'note', 'text': text}


def error(title, text):
    return {'kind': 'error', 'title': title, 'text': text}


def where(exc):
    """예외가 난 곳 가운데 이 폴더 안 파일의 마지막 줄(파일:줄)."""
    for frame in reversed(traceback.extract_tb(exc.__traceback__)):
        try:
            return f'{Path(frame.filename).resolve().relative_to(HERE).as_posix()}:{frame.lineno}'
        except ValueError:
            continue
    return ''


# ───────────── 그림 블록(app/ui/render.py가 그린다) — 값은 모두 실행한 기능이 넘긴 실제 결과다 ─────────────
def verdict(state, text, detail=''):
    """결과 화면 맨 위의 결론 한 줄. state = 'ok'(맞음) · 'warn'(볼 곳 있음) · 'bad'(다름) · 'info'(본 것)."""
    return {'kind': 'verdict', 'state': state, 'text': text, 'detail': detail}


def node(id, kind, text=None, sub='', props=None, mark='', badge='', at=None):
    """그림의 노드 하나. kind = 종류(색을 정한다), props = 마우스를 올리면 보일 속성, mark = ask · bad · new · gone · dim, at = 그림 도구가 준 자리 (x, y)."""
    return {'id': str(id), 'kind': kind, 'text': str(id if text is None else text), 'sub': sub, 'props': props or {}, 'mark': mark, 'badge': badge, 'at': at}


def edge(a, b, text='', mark=''):
    """그림의 관계 하나(a → b). mark = hit(따라간 길) · bad · dim · gone."""
    return {'a': str(a), 'b': str(b), 'text': text, 'mark': mark}


def graph(title, nodes, links, note='', columns=None, marks=None):
    """노드와 관계 그림. columns = 왼쪽부터 놓을 종류 차례(없으면 관계 방향을 따라 시작 쪽이 왼쪽), marks = 범례에 쓸 표시의 뜻 {mark: 글}."""
    return {'kind': 'graph', 'title': title, 'nodes': nodes, 'links': links, 'note': note, 'columns': columns, 'marks': marks or {}}


def cards(title, items, note='', wide=False):
    """카드 묶음. items = [{'title', 'badge', 'state'(ok · bad · warn), 'icon'(ok · bad · warn · lock · open), 'kind'(색), 'text', 'lines': [글 또는 (머리, 「 · 」로 이은 값)]}]."""
    return {'kind': 'cards', 'title': title, 'items': items, 'note': note, 'wide': wide}


def pair(title, left, right, note=''):
    """두 그림을 나란히."""
    return {'kind': 'pair', 'title': title, 'items': [left, right], 'note': note}


def folded(block):
    """근거 표를 접어 둔다(눌러서 편다)."""
    block['fold'] = True
    return block


def graph_node(n, mark='', badge=''):
    """graph.json 꼴의 노드({'labels', 'props'})를 그림의 노드로 — 글은 식별자, 아래 작은 글은 이름(없으면 태그)."""
    p = n['props']
    sub = p.get('name') or p.get('tag') or ''
    return node(p.get('id'), n['labels'][0], sub='' if sub == p.get('id') else str(sub), props=p, mark=mark, badge=badge)
