"""python run.py draft — 스키마 초안을 내는 기능을 실행한다.

1. app/features/draft_schema.py의 make_request(data 폴더, app/features 폴더)를 불러 AI에 보낼 부탁을 받고,
   질문 목록(questions.md)과 답안지(expected.csv)를 읽어 서로 맞는지 본다 — 고칠 곳이 있으면 보내기 전에 멈춘다.
2. 그 부탁을 AI에 한 번 보낸다(app/utils/llm_client.py — 같은 부탁이면 다시 보내지 않고 받아 둔 답을 쓴다. 받아 둔 답이 쓸 수 없는 답이면 같은 부탁으로
   새로 받는다 — forget_bad_answer). 부탁 끝에는 답의 꼴(ANSWER_FORMAT — 답을 표로 옮기는 schema.py가 읽는 정해진 약속)을 이 코드가 그대로 붙인다.
   직전에 받은 초안이 있으면 그 표 셋과 「이름은 그대로 두고 필요한 것만 더하라」는 말(KEEP_NAMES)도 답의 꼴 앞에 붙인다 — 다시 그릴 때마다
   AI가 이름을 새로 지어 「직전 초안과 달라진 곳」이 이름 바뀜으로 가득 차고, 묻지 않은 칸까지 슬쩍 더했다(06-2 시험 v115: 첫 초안은
   속성을 한글 칸 이름으로, 질문을 더한 둘째 초안은 영어로 지었고 계통을 더했다). 학생 기능의 부탁이 직전에 보낸 때와 같으면 직전에 보낸 부탁을
   그대로 다시 써서, 같은 부탁이면 받아 둔 답을 쓴다는 약속을 지킨다(SENT_FILE).
3. 받은 답(JSON — 꼴은 ANSWER_FORMAT)을 스키마 표 넷으로 output/schema/에 적는다. 읽을 수 없는 줄이 있는 표는 거기에 두지 않는다 — 다음 부탁에 직전 초안으로
   실리고 그래프 실습의 load가 넣는 스키마라, 틀린 표가 다음 답과 다음 명령까지 틀어 놓는다. 그런 표는 그 답의 기록 옆(output/model_responses/)에 둔다.
4. 스키마의 꼴과, app/features/questions.md의 질문마다 스키마에서 답할 길이 있는지, 직전 초안과 달라진 곳을 보인다.
맞다 · 틀리다는 가르지 않는다 — 길의 볼 것을 답안지(expected.csv) 한 줄과 나란히 놓아 사람이 본다. 미리 만들어 둔 코드 — 고치지 않는다.
"""
import hashlib
import importlib
import json
import tempfile
import traceback

from app.utils import llm_client
from app.utils import schema as S
from app.utils.tables import DATA, FEATURES, OUTPUT, READ_NOTES, ROOT, Problem, Stop, read_expected, read_text, rel, squash

# AI에게 받을 답의 꼴 — 학생 기능이 만든 부탁 끝에 이 글을 그대로 붙여 보낸다. 답을 표로 옮기는 schema.py가 읽는 정해진 약속이라 판단할 몫이 아니고,
# 학생 기능이 옮겨 적게 두었더니 Codex가 줄여 옮겨 자료형 · 카디널리티 낱말과 출발의 「클래스.속성」 꼴이 빠져 표로 옮기지 못했다(06-2 시험 2026-12-09).
ANSWER_FORMAT = '''## 답의 꼴
아래 꼴의 JSON 하나로만 답한다.
{
  "클래스": [{"이름": "클래스 이름", "의미": "어떤 대상이 들어가는지 한 문장", "식별자": "인스턴스 하나만 가리키는 값(속성 하나나 여럿의 짝)", "까닭": "그렇게 정한 까닭 한 문장"}],
  "속성": [{"클래스": "클래스 이름", "이름": "속성 이름", "자료형": "글자 · 수 · 날짜 가운데 하나", "필수": "예 또는 아니오", "까닭": "그렇게 정한 까닭 한 문장"}],
  "관계": [{"이름": "관계 이름", "시작": "시작 클래스", "종료": "종료 클래스", "카디널리티": "1:1 · 1:N · N:1 · N:M 가운데 하나", "까닭": "그렇게 정한 까닭 한 문장"}],
  "질문": [{"번호": 1, "출발": "물을 값과 견줄 클래스.속성(앞뒤를 견주면 뒤에 < 나 >)", "따라갈_관계": ["출발에서 답까지 따라갈 관계 이름", "…"],
           "조건": ["더 거는 조건 — 클래스.속성 있음 · 클래스.속성 = 값 꼴만, 없으면 빈 목록"], "볼_것": ["답으로 볼 클래스.속성", "…"]}]
}
"따라갈_관계"에는 관계 이름만 차례로 적는다. 관계를 거꾸로 따라가도 되고, 방향은 관계의 시작 · 종료로 정해지니 따로 설명하지 않는다("조건"에도 쓰지 않는다).
"질문"에는 questions.md의 「1.」 질문마다 하나씩, 그 질문의 답을 스키마에서 찾아갈 길을 적는다(그 아래 「- 」 줄은 같은 질문에 값을 넣어 물은 말이라 길을 따로 짓지 않는다).
속성의 "필수"는 원자료에서 그 칸이 빌 수 있으면 "아니오"로 둔다(꼭 있어야 한다고 두면 넣을 때 빈 칸이 걸린다).
이름은 다음 실습에서 그래프 DB에 그대로 들어가니 그래프 DB 관례대로 짓는다 — 클래스는 첫 글자가 대문자인 영어, 관계는 대문자와 밑줄, 속성은 소문자로 시작하는 영어.
원자료의 칸 이름이 한글이어도 그 글자를 이름으로 쓰지 않고 뜻을 영어로 옮겨 짓는다(칸 이름이 「납품일」이면 deliveryDate). "식별자" · "출발" · "볼_것"에서 속성을 부를 때도 그 영어 이름을 쓴다.
'''
# 다시 그릴 때 직전 초안과 함께 붙이는 말 — 이름이 흔들리면 「직전 초안과 달라진 곳」이 이름 바뀜으로 가득 차 정작 새로 생긴 것이 묻힌다.
KEEP_NAMES = '''## 직전 초안
바로 전에 받은 스키마 초안의 표 셋이다. 여기 있는 클래스 · 속성 · 관계는 이름을 바꾸지 않고 그대로 쓴다(아래 「답의 꼴」의 이름 관례에 맞지 않는 이름만 관례대로 고친다).
기준과 질문 목록에 비춰 맞지 않는 곳은 고치고, 질문에 답하는 데 새로 필요한 것만 더한다. 지금 질문에 쓰이지 않는 것은 더하지 않는다.
'''

SCHEMA_DIR = OUTPUT / 'schema'
REQUEST_FILE = OUTPUT / 'draft_request.md'      # 방금 보낸 부탁 글 — 무엇을 보냈는지 편집기에서 연다
SENT_FILE = OUTPUT / 'draft_sent.json'           # 직전에 보낸 부탁과 그때 학생 기능이 만든 부탁의 지문 — 학생 부탁이 그대로면 같은 부탁을 다시 보낸다(받아 둔 답)
NO_KEY = (f'키가 없어 LLM에 보내지 않았어요(.env가 없거나 LLM_API_KEY가 비어 있음). 보낼 글은 {rel(REQUEST_FILE)}에 남겼어요.\n'      # 할 일마다 한 줄
          '키가 있으면 .env.example을 복사해 이름을 .env로 바꾸고 LLM_API_KEY= 뒤에 넣어 저장한 뒤 같은 명령을 다시 실행합니다'
          '(수업에서 받은 키가 아니면 OPENAI_BASE_URL · LLM_MODEL도 그 키를 내준 서비스의 접속 주소와 모델 이름으로 바꿉니다).\n'
          '키가 없으면 따로 받는 완성본 폴더에서 같은 명령으로 실행 결과를 봅니다.')
# 쓸 수 없는 초안을 받은 뒤 할 일 — 같은 글을 한 번 더 보낼 수 있을 때와, 두 번(llm_client.MAX_SAME) 다 보냈을 때
RETRY = '같은 명령을 한 번 더 실행하면 LLM에게 새로 받습니다.\n그래도 같으면 기준(criteria.md)이나 보낼 글을 고쳐 다시 받습니다.'
USED_UP = ('같은 글로 두 번 받았는데 제대로 된 초안이 오지 않았어요. 이제는 같은 명령을 다시 실행해도 새로 받지 않습니다.\n'
           '여기 나온 글을 그대로 Codex에게 붙여 주고 기준(criteria.md)이나 보낼 글을 고쳐 달라고 한 뒤, python run.py draft를 다시 실행합니다.')


class ModelStop(Exception):
    """AI에 보내지 못함 — llm_client가 알리는 말을 들고 멈춘다(그 말을 결과 화면에도 보이려고 llm_client의 멈춤을 이것으로 바꾼다)."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.message = next((say for head, say in (('키가 없어', NO_KEY), ('같은 요청을 이미', USED_UP)) if str(message).startswith(head)), str(message))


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
        raise Stop([Problem('보낼 글을 만들다 멈췄어요', f'{place}에서 {type(e).__name__}: {e}')])
    good_list = isinstance(request, list) and request and all(
        isinstance(m, dict) and m.get('role') in ('system', 'user', 'assistant') and isinstance(m.get('content'), str) for m in request)
    if not (isinstance(request, str) and request.strip()) and not good_list:
        raise Stop([Problem('보낼 글의 꼴이 아니에요', f'{where}의 make_request가 돌려준 것이 글 하나도, {{"role": …, "content": …}} 목록도 아니에요'
                            f'(돌려준 것: {type(request).__name__}).')])
    return request


def with_format(request, before=None):
    """부탁 끝에 (직전 초안이 있으면 그 표와 KEEP_NAMES를,) 답의 꼴을 붙인다 — 글 하나면 그 끝에, 목록이면 마지막 사용자 말 끝에(없으면 사용자 말 하나를 더한다)."""
    tail = (before + '\n\n' if before else '') + ANSWER_FORMAT
    if isinstance(request, str):
        return request.rstrip() + '\n\n' + tail
    out = [dict(m) for m in request]
    users = [i for i, m in enumerate(out) if m['role'] == 'user']
    if users:
        out[users[-1]]['content'] = out[users[-1]]['content'].rstrip() + '\n\n' + tail
    else:
        out.append({'role': 'user', 'content': tail})
    return out


def to_send(own, before):
    """(보낼 부탁, 직전 초안을 함께 실었는지, 학생 부탁의 지문). before = 직전 초안(previous의 스키마) — 있으면 그 표 셋(클래스 · 속성 · 관계)을 KEEP_NAMES와
    함께 싣고, 없거나 읽지 못했으면 처음 받는 초안처럼 보낸다. 학생 기능의 부탁(own)이 직전에 보낸 때와 같으면 직전에 보낸 부탁을 그대로 쓴다 —
    직전 초안은 받을 때마다 바뀌므로 늘 새로 실으면, 아무것도 고치지 않고 다시 돌려도 부탁이 달라져 같은 부탁이면 받아 둔 답을 쓴다는 약속이 깨진다."""
    key = hashlib.sha256(json.dumps(own, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()
    try:
        sent = json.loads(SENT_FILE.read_text(encoding='utf-8')) if SENT_FILE.is_file() else {}
    except (OSError, ValueError) as e:
        # 읽지 못한 기록을 없는 것으로 치면, 아무것도 고치지 않은 부탁도 새 부탁으로 보내 받아 둔 답을 쓴다는 약속이 말없이 깨진다 — 그 자리를 대며 멈춘다
        raise Stop([Problem('직전에 보낸 글의 기록을 읽지 못했어요', f'{rel(SENT_FILE)}: {e}. 이 파일은 draft가 쓰는 기록이에요. '
                            '지우고 다시 실행하면 직전 초안을 실어 새로 보냅니다.')])
    if sent.get('own') == key and 'request' in sent:
        return sent['request'], bool(sent.get('kept')), key
    if before is None:
        return with_format(own), False, key
    tables = '\n\n'.join(f'### {n}\n{read_text(SCHEMA_DIR / n).strip()}' for n in ('classes.csv', 'properties.csv', 'relations.csv'))
    return with_format(own, KEEP_NAMES + '\n' + tables), True, key


def request_text(request):
    if isinstance(request, str):
        return request
    return ''.join(f'## {m["role"]}\n\n{m["content"]}\n\n' for m in request)


def previous():
    """직전에 뽑은 초안 → (스키마 또는 None, 읽지 못한 까닭 또는 None). 없으면 (None, None) — 처음 받는 초안이다.
    있는데 읽지 못하면 견주지 못한 까닭을 화면에 밝힌다(말없이 「직전 초안과 달라진 곳」을 빼지 않는다)."""
    if not (SCHEMA_DIR / 'classes.csv').is_file():
        return None, None
    try:
        schema, problems = S.read(SCHEMA_DIR)
    except Stop as stop:
        return None, stop.problems
    return (None, problems) if problems else (schema, None)


def expected_problems(asks, expected, table):
    """답안지가 질문 목록과 맞지 않는 곳 — 질문 목록에 없는 번호, 「- 」 줄 수와 물을_값 가짓수가 다른 질문, 「- 」 줄 글 전체를 적은 물을_값.
    물을_값은 「- 」 줄마다 바뀌는 값 하나라, 물을 값 하나의 답 여러 줄은 물을_값이 같아야 하고(답을 줄마다 가르려고 물을_값에 답의 값을 붙이면 가짓수가 는다),
    줄 글 전체가 아니다(그 값을 질문의 빈칸에 넣어 묻기 때문)."""
    values = {}
    for (number, value), rows in expected.items():
        values.setdefault(number, []).append((value, rows[0][0]))
    unknown = [f'{table.where(values[n][0][1])} — 질문 {n}' for n in sorted(n for n in values if n not in asks)]
    counts, whole = [], []
    for number, lines in sorted(asks.items()):
        got = values.get(number, [])
        if lines and len(got) != len(lines):
            shown = ', '.join(f'「{v}」' for v, _ in got[:3]) + (' …' if len(got) > 3 else '')
            counts.append(f'질문 {number} — 물어볼 말 {len(lines)}줄({lines[0][0]}부터) · 답안지의 물을_값 {len(got)}가지' + (f'({shown})' if got else ''))
        texts = {squash(text) for _, text in lines}
        whole += [f'{table.where(line)} — 질문 {number} · 「{value[:30]}{"…" if len(value) > 30 else ""}」' for value, line in got if squash(value) in texts]
    out = []
    if whole:
        out.append(Problem('답안지의 물을_값에 물어볼 말 전체를 적었어요',
                           f'{rel(table.path)}의 물을_값은 questions.md의 「- 」 줄 글 전체가 아니라 그 줄에서 줄마다 바뀌는 값 그 글자만 적어요(「1호기(HYD-01)에는 …」 줄이면 HYD-01).', whole))
    if unknown:
        out.append(Problem('답안지에 질문 목록에 없는 번호가 있어요', f'{rel(table.path)}의 번호는 questions.md의 「1.」 질문 번호를 씁니다.', unknown))
    if counts:
        out.append(Problem('답안지의 물을_값이 질문 목록과 맞지 않아요',
                           f'{rel(table.path)}의 물을_값은 questions.md에서 그 질문 아래 「- 」 줄마다 하나예요. 물어볼 값 하나에 답이 여럿이면 '
                           '물을_값은 그대로 두고 답만 줄을 나눠 적어요.', counts))
    return out


def inputs():
    """AI에 보내기 전에 읽어 두는 질문 목록과 답안지 — 읽지 못하거나 서로 맞지 않으면 보내기 전에 멈춘다(보내고 나서 멈추면 받은 답을 쓰지 못한다).
    답안지가 아직 비었으면 견주지 않는다."""
    questions = S.read_questions(FEATURES / 'questions.md')
    table, expected = read_expected()
    if expected:
        problems = expected_problems(S.read_asks(FEATURES / 'questions.md'), expected, table)
        if problems:
            raise Stop(problems)
    return questions, expected


def draft(_=None):
    try:
        own = make_request()
    except Stop as stop:
        return '스키마 초안 받기', stopped('스키마 초안을 내는 기능을 실행하지 못했어요', stop)
    try:
        questions, expected = inputs()
    except Stop as stop:
        return '스키마 초안 받기', stopped('LLM에 보내기 전에 고칠 곳이 있어요', stop)
    before, unread = previous()
    try:
        request, kept, own_key = to_send(own, before)
    except Stop as stop:
        return '스키마 초안 받기', stopped('LLM에 보내기 전에 고칠 곳이 있어요', stop)
    text = request_text(request)
    OUTPUT.mkdir(exist_ok=True)
    REQUEST_FILE.write_text(text, encoding='utf-8', newline='\n')
    # 받아 둔 답이 쓸 수 없는 초안이면 다시 쓰지 않게 해 둔다 — 그래야 같은 명령을 다시 실행했을 때
    # 바로 아래 줄이 그 답을 되풀이하지 않고 같은 글로 새로 묻는다
    forget_bad_answer(request, questions)
    try:
        reply = llm_client.ask(request)
    except ModelStop as e:
        return '스키마 초안 받기', [block('lead', text='LLM에 보내지 못했어요', tone='stop', detail=e.message)]
    readable = check(reply, questions)[0]
    folder = SCHEMA_DIR if readable else (ROOT / reply['file']).with_suffix('')      # 읽을 수 없는 표는 그 답의 기록 옆에 둔다(맨 위 설명 3)
    # 글자 수 둘(부탁에 원자료를 통째로 담았는지 견줘 보는 값)과 파일 자리는 한 문장에 몰지 않고 이름 · 값으로 나눠 작게 — 한 문장에 몰아 쓴 줄은
    # 영상에서 읽히지 않았다(코딩랩 K-6, 2026-12-09)
    facts = [('보낸 글', f'{len(text):,}글자 · {rel(REQUEST_FILE)}'), ('받은 원자료', f'{data_size():,}글자 · data/'), ('받은 답', reply['file'])]
    try:
        schema, problems, paths, extra = to_tables(reply, questions, folder)
    except Stop as stop:
        return '스키마 초안 받기', [block('lead', tone='stop', text='받은 답을 스키마 표로 옮기지 못했어요', detail=next_step(request)),
                              block('facts', items=facts), block('problems', items=stop.problems)]
    if problems:
        return '스키마 초안 받기', [block('lead', tone='stop', text='받은 초안을 쓸 수 없어요 — 스키마 표에 읽을 수 없는 줄이 있어요', detail=next_step(request)),
                              block('facts', items=facts + [('옮긴 표', f'{rel(folder)}/ — {rel(SCHEMA_DIR)}/에는 넣지 않았어요')]),
                              block('problems', items=problems)]
    SENT_FILE.write_text(json.dumps({'own': own_key, 'kept': kept, 'request': request}, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    blocked = [q for q in paths if q.problems]
    counts = [('클래스', f'{len(schema.classes)}개'), ('속성', f'{sum(len(c.props) for c in schema.classes)}개'), ('관계', f'{len(schema.relations)}개'),
              ('질문', f'{len(paths)}개')]
    if blocked:
        lead = block('lead', tone='stop', facts=counts, text=f'초안을 받았어요 — 질문 {", ".join(str(q.number) for q in blocked)}에 답할 길이 없어요',
                     detail=next_step(request))
    elif not questions:
        lead = block('lead', tone='stop', facts=counts, text='초안을 받았어요 — app/features/questions.md에 「1. 질문 글」처럼 번호를 붙인 질문이 아직 없어요',
                     detail='질문을 적은 뒤 python run.py draft로 다시 받습니다.')
    else:
        lead = block('lead', tone='ok', facts=counts, text=f'초안을 받았어요 — 질문 {len(paths)}개 모두 스키마에 답할 길이 있어요')
    blocks = [lead, block('facts', items=facts + [('스키마 표', f'{rel(folder)}/')])]
    if kept:
        blocks.append(block('text', text='직전 초안을 함께 실어 보냈어요 — 이미 있는 이름은 그대로 두고, 질문에 답하는 데 새로 필요한 것만 더해 달라고 했어요.'))
    blocks += [block('notes', title='알아 둘 것', items=list(READ_NOTES))] if READ_NOTES else []
    blocks.append(block('schema', schema=schema, title='받은 스키마 초안'))
    changes = S.differences(before, schema)
    if unread:      # 그 표는 방금 이번 초안으로 바뀌었으니, 읽지 못한 줄의 자리는 대지 않는다
        blocks.append(block('text', text='직전 초안의 표를 읽을 수 없어서, 이번 초안과 달라진 곳은 견주지 않았어요.'))
    if before is not None:
        blocks.append(block('table', title='직전 초안과 달라진 곳', header=['무엇', '직전', '이번'], rows=[list(c) for c in changes])
                      if changes else block('text', text='직전 초안과 같아요.'))
    for q in paths:
        blocks.append(block('path', number=q.number, text=q.text, chain=chain(q), show=[r.label() for r in q.show], problems=q.problems,
                            expected=expected_rows(q.number, expected)))
    if extra:
        blocks.append(block('notes', items=[Problem('질문 목록에 없는 번호의 길이 있어요', 'questions.md에 없는 번호라 보지 않았어요.', extra)]))
    # 접힌 칸 제목은 무엇의 까닭인지로 짓는다 — 「표마다」는 이 편에서 줄곧 원자료 표를 가리켜 원자료 표마다 까닭이 있는 것으로 읽혔다(2회차 06-2 윤문)
    blocks.append(block('fold', title='클래스 · 속성 · 관계마다 까닭 보기', tables=tables_of(schema)))
    return '스키마 초안 받기', blocks


def answers_to(request):
    """이 글을 LLM에 보내 받은 답의 기록 [(경로, 내용)] — 이 폴더에서 받은 것만, 보낸 차례로."""
    body = llm_client.body_of(llm_client.as_messages(request), llm_client.settings()['LLM_MODEL'])
    found = llm_client.mine(llm_client.records(llm_client.request_hash(body)), llm_client.folder_mark(create=False))
    return [(path, record) for path, record in found if record.get('method') == llm_client.SENT]


def forget_bad_answer(request, questions):
    """이 글에 받아 둔 답이 쓸 수 없는 초안이면 그 기록에 usable: false를 적는다 — llm_client는 그런 기록을 다시 쓰지 않으므로 바로 뒤의 ask가 같은 글로 새로 받는다.
    적지 않으면 같은 명령을 몇 번을 다시 실행해도 그 틀린 답이 「받아 둔 답」으로 되풀이된다. 이미 두 번(MAX_SAME) 보낸 글이면 그대로 둔다 — ask가 마지막 답을
    돌려주고, 화면은 글을 고쳐야 새로 받는다고 알린다(USED_UP)."""
    sent = answers_to(request)
    if not sent or len(sent) >= llm_client.MAX_SAME:
        return
    path, record = sent[-1]
    if llm_client.usable(record) and not check(record, questions)[1]:
        record = dict(record, usable=False, note='쓸 수 없는 초안이라 같은 글로 새로 받음')
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        print('앞에 받은 초안이 제대로 되지 않아, 같은 글로 새로 받습니다.')


def next_step(request):
    """쓸 수 없는 초안을 받은 뒤 할 일을 알리는 글."""
    return RETRY if len(answers_to(request)) < llm_client.MAX_SAME else USED_UP


def to_tables(reply, questions, folder):
    """받은 답을 folder에 스키마 표 넷으로 옮겨 적고 읽는다 → (스키마, 읽을 수 없는 곳, 질문마다 답할 길, 질문 목록에 없는 번호의 길). 표로 옮길 수 없는 답이면 멈춘다."""
    if reply.get('finish_reason') == 'length':      # 잘린 답을 표로 옮기려 하면 「꼴이 아니에요」로 엉뚱한 까닭을 짚는다
        raise Stop([Problem('LLM의 답이 길이 한도에서 잘려 끝까지 오지 않았어요', 'LLM은 답을 쓰기 전에 생각한 글까지 답 길이로 셉니다. '
                            '새로 받아도 또 잘리면 보낼 글에 싣는 표 요약이나 질문을 줄입니다.')])
    S.write_tables(S.rows_from_reply(reply.get('response_text') or '', reply.get('file')), folder)
    schema, problems = S.read(folder)
    return (schema, problems, *S.paths_for(schema, questions))


def check(reply, questions):
    """받은 답을 임시 폴더에서 표로 옮겨 본다 → (표를 다 읽을 수 있나, 질문마다 답할 길까지 있나)."""
    try:
        with tempfile.TemporaryDirectory() as folder:
            _, problems, paths, _ = to_tables(reply, questions, folder)
    except Stop:
        return False, False
    return not problems, not problems and not any(q.problems for q in paths)


def data_size():
    """받은 원자료(data/ 바로 아래 파일들)의 글자 수 — 부탁에 원자료를 통째로 담았는지 견줘 보라고 함께 보인다."""
    return sum(len(read_text(p)) for p in DATA.iterdir() if p.is_file())


def expected_rows(number, expected):
    """그 질문의 물을 값마다 답안지 첫 줄 — [(물을 값, 첫 줄의 값들, 모두 몇 줄)]."""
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
    # 「물을 값」은 소리로 마시는 물로 들린다(사실표 01 「소리로 헷갈리는 말」) — 대본도 「물어볼 값」
    first = f'{q.start.label()} {q.op} 물어볼 값' + (f'(질문 글의 「{q.op_word}」로 읽음)' if q.op_word else '')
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
