"""python run.py draft — 스키마 초안을 내는 기능을 실행한다.

1. app/features/draft_schema.py의 make_request(data 폴더, app/features 폴더)를 불러 수업 모델에 보낼 부탁을 받는다.
2. 그 부탁을 수업 모델에 한 번 보낸다(app/utils/llm_client.py — 같은 부탁이면 다시 보내지 않고 받아 둔 답을 쓴다).
3. 받은 답(JSON — 꼴은 run.py 맨 위 설명)을 스키마 표 넷으로 output/schema/에 적는다.
4. 스키마의 꼴과, app/features/questions.md의 질문마다 스키마에서 답할 길이 있는지, 직전 초안과 달라진 곳을 보인다.
맞다 · 틀리다는 가르지 않는다 — 길의 볼 것을 기대 답(expected.csv) 한 줄과 나란히 놓아 사람이 본다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
import importlib
import traceback

from app.utils import llm_client
from app.utils import schema as S
from app.utils.tables import DATA, FEATURES, OUTPUT, READ_NOTES, Problem, Stop, read_expected, read_text, rel

SCHEMA_DIR = OUTPUT / 'schema'
REQUEST_FILE = OUTPUT / 'draft_request.md'      # 방금 보낸 부탁 글 — 무엇을 보냈는지 편집기에서 연다
NO_KEY = ('키가 없어 수업 모델에 보내지 않았어요(.env가 없거나 LLM_API_KEY가 비어 있음). 키를 받았으면 .env.example을 복사해 이름을 .env로 바꾸고, '
          'LLM_API_KEY= 뒤에 강의에서 받은 키를 붙여 넣어 저장한 뒤 같은 명령을 다시 실행합니다.')


class ModelStop(Exception):
    """수업 모델에 보내지 못함 — llm_client가 알리는 말을 들고 멈춘다(그 말을 결과 화면에도 보이려고 llm_client의 멈춤을 이것으로 바꾼다)."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.message = NO_KEY if str(message).startswith('키가 없어') else str(message)


llm_client.Stop = ModelStop


def block(kind, **values):
    return dict(kind=kind, **values)


def stopped(lead, stop, extra=()):
    return [block('lead', text=lead, tone='stop'), block('problems', items=stop.problems), *extra]


def make_request():
    """학생 기능이 만든 부탁 — 글 하나 또는 [{"role", "content"}] 목록. 불러오지 못하거나 멈추면 그 파일:줄과 함께 멈춘다."""
    where = 'app/features/draft_schema.py'
    try:
        module = importlib.import_module('app.features.draft_schema')
        function = getattr(module, 'make_request', None)
        if not callable(function):
            raise Stop([Problem('기능을 찾지 못했어요', f'{where}에 make_request(data_folder, features_folder) 함수가 없어요.')])
        request = function(DATA, FEATURES)
    except Stop:
        raise
    except Exception as e:
        frames = [f for f in traceback.extract_tb(e.__traceback__) if f.filename.replace('\\', '/').endswith('app/features/draft_schema.py')]
        line = e.lineno if isinstance(e, SyntaxError) else frames[-1].lineno if frames else None      # 문법 오류는 그 자리를 예외가 들고 온다
        place = f'{where}:{line}' if line else where
        raise Stop([Problem('부탁을 만들다 멈췄어요', f'{place}에서 {type(e).__name__}: {e}')])
    good_list = isinstance(request, list) and request and all(
        isinstance(m, dict) and m.get('role') in ('system', 'user', 'assistant') and isinstance(m.get('content'), str) for m in request)
    if not (isinstance(request, str) and request.strip()) and not good_list:
        raise Stop([Problem('부탁의 꼴이 아니에요', f'{where}의 make_request가 돌려준 것이 글 하나도, {{"role": …, "content": …}} 목록도 아니에요'
                            f'(돌려준 것: {type(request).__name__}).')])
    return request


def request_text(request):
    if isinstance(request, str):
        return request
    return ''.join(f'## {m["role"]}\n\n{m["content"]}\n\n' for m in request)


def data_size():
    """받은 원자료(data/ 바로 아래 파일들)의 글자 수 — 부탁에 원자료를 통째로 담았는지 견줘 보라고 함께 보인다."""
    return sum(len(read_text(p)) for p in DATA.iterdir() if p.is_file())


def previous():
    """직전에 뽑은 초안 — 없거나 읽지 못하면 None."""
    if not (SCHEMA_DIR / 'classes.csv').is_file():
        return None
    try:
        return S.read(SCHEMA_DIR)[0]
    except Stop:
        return None


def draft(_=None):
    try:
        request = make_request()
    except Stop as stop:
        return '스키마 초안 받기', stopped('스키마 초안을 내는 기능을 실행하지 못했어요', stop)
    text = request_text(request)
    OUTPUT.mkdir(exist_ok=True)
    REQUEST_FILE.write_text(text, encoding='utf-8', newline='\n')
    before = previous()
    try:
        reply = llm_client.ask(request)
    except ModelStop as e:
        return '스키마 초안 받기', [block('lead', text='수업 모델에 보내지 못했어요', tone='stop', detail=e.message)]
    try:
        rows = S.rows_from_reply(reply.get('response_text') or '', reply['file'])
    except Stop as stop:
        return '스키마 초안 받기', stopped('받은 답을 스키마 표로 옮기지 못했어요', stop)
    S.write_tables(rows, SCHEMA_DIR)
    schema, problems = S.read(SCHEMA_DIR)
    questions = S.read_questions(FEATURES / 'questions.md')
    paths, extra = S.paths_for(schema, questions)
    _, expected = read_expected()
    blocked = [q for q in paths if q.problems]
    sizes = f'보낸 부탁 {len(text):,}글자 · 받은 원자료 파일 모두 {data_size():,}글자'
    if problems or blocked or not questions:
        lead = block('lead', tone='stop', text='초안을 받았어요 — 스키마 표에 고칠 곳이 있어요' if problems else
                     (f'초안을 받았어요 — 질문 {", ".join(str(q.number) for q in blocked)}에 답할 길이 없어요' if blocked else
                      '초안을 받았어요 — app/features/questions.md에 「1. 질문 글」처럼 번호를 붙인 질문이 아직 없어요'),
                     detail='기준(criteria.md)이나 부탁을 고쳐 python run.py draft로 다시 받습니다.')
    else:
        lead = block('lead', tone='ok', text=f'초안을 받았어요 — 클래스 {len(schema.classes)}개 · 속성 {sum(len(c.props) for c in schema.classes)}개 · '
                                             f'관계 {len(schema.relations)}개, 질문 {len(paths)}개 모두 스키마에 답할 길이 있어요')
    blocks = [lead, block('text', text=f'{sizes}. 보낸 부탁: {rel(REQUEST_FILE)} · 받은 답: {reply["file"]} · 스키마 표: {rel(SCHEMA_DIR)}/')]
    if problems:
        blocks.append(block('problems', items=problems))
    blocks += [block('notes', title='알아 둘 것', items=list(READ_NOTES))] if READ_NOTES else []
    blocks.append(block('schema', schema=schema, title='받은 스키마 초안'))
    changes = S.differences(before, schema)
    if before is not None:
        blocks.append(block('table', title='직전 초안과 달라진 곳', header=['무엇', '직전', '이번'], rows=[list(c) for c in changes])
                      if changes else block('text', text='직전 초안과 같아요.'))
    for q in paths:
        blocks.append(block('path', number=q.number, text=q.text, chain=chain(q), show=[r.label() for r in q.show], problems=q.problems,
                            expected=expected_rows(q.number, expected)))
    if extra:
        blocks.append(block('notes', items=[Problem('질문 목록에 없는 번호의 길이 있어요', 'questions.md에 없는 번호라 보지 않았어요.', extra)]))
    blocks.append(block('fold', title='표마다 까닭까지 보기', tables=tables_of(schema)))
    return '스키마 초안 받기', blocks


def expected_rows(number, expected):
    """그 질문의 물을 값마다 기대 답 첫 줄 — [(물을 값, 첫 줄의 값들, 모두 몇 줄)]."""
    out = []
    for (n, value), rows in expected.items():
        if n == number:
            out.append((value, [v.strip() for v in rows[0][1].split('|')], len(rows)))
    return out


def chain(q):
    """답할 길 그림 — [(관계 이름 · 방향 또는 None, 클래스 이름, 그 클래스에 거는 말)]."""
    if q.start is None:
        return []
    marks = {}
    for ref, op, want, text in q.conditions:
        marks.setdefault(ref.cls.name, []).append(text)
    first = f'{q.start.label()} {q.op} 물을 값' + (f'(질문 글의 「{q.op_word}」로 읽음)' if q.op_word else '')
    out = [(None, q.start.cls.name, [first] + marks.get(q.start.cls.name, []))]
    for r, forward in q.path:
        there = r.end if forward else r.start
        out.append(((r.name, forward), there.name, marks.get(there.name, [])))
    return out


def tables_of(schema):
    yes = lambda b: '예' if b else '아니오'
    return [('클래스', ['클래스', '의미', '식별자', '까닭'], [[c.name, c.meaning, c.identifier, c.why] for c in schema.classes]),
            ('속성', ['클래스', '속성', '자료형', '필수', '까닭'], [[p.cls.name, p.name, p.kind, yes(p.required), p.why] for c in schema.classes for p in c.props]),
            ('관계', ['관계', '시작 → 종료', '카디널리티', '까닭'], [[r.name, f'{r.start.name} → {r.end.name}', ':'.join(r.cardinality), r.why] for r in schema.relations])]
