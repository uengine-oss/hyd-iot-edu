"""세 명령이 함께 쓰는 일 — app/features/의 기능 불러오기, LLM 부르기, 결과 블록 만들기. 미리 만들어 둔 코드 — 고치지 않는다."""
import hashlib
import importlib
import json
import sys
import traceback

from app.utils import llm_client
from app.utils.docs import FEATURES, ROOT, Stop, rel


class Blank(Exception):
    """아직 만들지 않은 기능 — 무엇을 만들면 되는지 알린다."""


def block(kind, **values):
    return dict(kind=kind, **values)


def lead(text, tone='info', sub=''):
    return block('lead', text=text, tone=tone, sub=sub)


def feature(module, function):
    """app/features/<module>.py의 <function> — 없으면 Blank, 불러오다 오류가 나면 그 파일:줄을 짚어 멈춘다."""
    path = FEATURES / f'{module}.py'
    if not path.exists():
        raise Blank(f'app/features/{module}.py가 아직 없어요 — 이 명령은 그 파일의 {function}(…)를 부릅니다.')
    name = f'app.features.{module}'
    sys.modules.pop(name, None)
    try:
        mod = importlib.import_module(name)
    except Exception as exc:
        raise Stop([(where(exc), f'app/features/{module}.py를 불러오지 못했어요 — {type(exc).__name__}: {exc}')])
    if not hasattr(mod, function):
        raise Blank(f'app/features/{module}.py에 {function}(…)가 아직 없어요.')
    return getattr(mod, function)


def call(module, function, *args):
    """기능을 불러 실행한다 — 기능 안에서 오류가 나면 그 파일:줄을 짚어 멈춘다(llm_client가 멈춘 것은 그대로 올린다)."""
    fn = feature(module, function)
    asker = next((a for a in args if isinstance(a, Asker)), None)
    try:
        return fn(*args)
    except (Blank, llm_client.Stop):
        raise
    except Stop as stop:      # 기능이 스스로 멈춘 것과 ask가 멈춘 것
        raise Stop(stop.problems + (asker.refuse(stop.problems[0][1]) if asker else []))
    except Exception as exc:
        why = f'{type(exc).__name__}: {exc}'
        raise Stop([(where(exc), f'app/features/{module}.py의 {function}에서 멈췄어요 — {why}')] + (asker.refuse(why) if asker else []))


def where(exc):
    """오류가 난 자리 가운데 이 폴더 안의 마지막 파일:줄."""
    found = '실행'
    for frame in traceback.extract_tb(exc.__traceback__):
        if str(ROOT) in frame.filename:
            found = f'{rel(frame.filename)}:{frame.lineno}'
    if isinstance(exc, SyntaxError) and exc.filename:
        found = f'{rel(exc.filename)}:{exc.lineno}'
    return found


ANNOUNCE = 'LLM에 보냅니다(요청 해시 {digest}, 이 폴더 기록 {n}번째 · 안내용 상한 {cap}개) — 첫 요청은 1분쯤 걸릴 수 있습니다.'   # 보낼 때 터미널에 찍는 줄
MAX_REQUESTS = 200   # 이 폴더에서 LLM에 보낼 요청의 안내용 상한 — 결과를 보고 지시를 고쳐 다시 돌리면 쿨러 매뉴얼 한 편에도 열 개 안팎이 나간다
ANSWER_TOKENS = 16_000   # 요청마다 답의 길이 상한 — LLM은 생각하는 몫까지 여기에 세어서, 4,000쯤이면 SOP가 든 청크의 답이 잘린다


class Asker:
    """기능에 넘기는 ask(글, 형식) — 부를 때마다 LLM에 한 번 보내고 답 글을 돌려준다. 같은 글 · 같은 형식이면 받아 둔 답을 쓴다.
    형식(받을 답의 JSON 스키마)을 주면 요청에 함께 넘긴다(구조화 출력) — 답 글은 그 칸 이름과 꼴의 JSON이다.
    답이 길이 상한에서 잘렸거나 쓸 내용이 없으면 그 답을 기능에 넘기지 않고 멈춘다 — 잘린 답으로 뽑으면 줄이 빠진 채 지나가기 때문이다.
    기능이 답을 받아 보고 멈췄으면 그 답에 적어 둔다(refuse) — 기능을 고치지 않고 다시 돌리면 같은 답에서 또 멈추니 그 글만 새로 보내고, 기능을 고쳤으면 받아 둔 답을 먼저 쓴다."""

    def __init__(self):
        self.sent = 0
        self.reused = 0
        self.last = None      # 기능에 마지막으로 넘긴 답의 기록 파일

    def __call__(self, text, form=None):
        if not isinstance(text, str):
            raise Stop([('ask', f'ask(글)에는 LLM에 보낼 글(str) 하나를 넘깁니다 — 지금 넘긴 것은 {type(text).__name__}예요. '
                                '지시와 청크를 나눠 두었으면 한 글로 이어 붙여 넘깁니다.')])
        if not text.strip():
            raise Stop([('ask', 'LLM에 보낼 글이 비어 있어요 — ask(글)에는 보낼 글 하나를 넘깁니다.')])
        self.last = None
        reply = llm_client.ask(text, form=form)
        if not reply.get('sent') and reply.get('refused_by') == features_mark():
            print('지난번에 기능이 이 답을 받고 멈췄어요 — 같은 글을 한 번 더 보냅니다.')
            reply = llm_client.ask(text, again=True, form=form)
        if reply.get('sent'):
            self.sent += 1
        else:
            self.reused += 1
        if reply.get('finish_reason') == 'length':
            raise Stop([(reply['file'], f'LLM의 답이 길이 상한({llm_client.MAX_TOKENS:,}토큰)에서 잘려 끝까지 오지 않았어요. '
                                        '한 번에 받는 양을 줄이게(청크를 더 작게 나누거나 부탁을 나눠) 고친 뒤 다시 실행합니다.')])
        if reply.get('off_form'):
            raise Stop([(reply['file'], f'받을 형식을 함께 넘겼는데 LLM이 그 형식대로 답하지 않았어요({reply["off_form"]}). 같은 명령을 다시 실행하면 한 번 더 보냅니다. '
                                        '또 그러면 지금 쓰는 LLM이 받을 형식을 함께 받는 기능(구조화 출력, structured outputs)을 지원하지 않는 것일 수 있으니, '
                                        '지원하는 모델 이름으로 .env의 LLM_MODEL을 바꿉니다.')])
        if reply.get('usable') is False:
            raise Stop([(reply['file'], f'LLM이 쓸 수 있는 답을 주지 않았어요({reply.get("note", "답 글이 비어 있음")}). '
                                        '같은 명령을 다시 실행하면 한 번 더 보냅니다.')])
        self.last = ROOT / reply['file']
        return reply.get('response_text') or ''

    def refuse(self, why):
        """기능이 마지막 답을 받은 뒤 멈췄을 때 — 그 답의 기록에 어느 판의 기능이 왜 멈췄는지 적고, 다시 돌리면 어떻게 되는지 화면에 더할 줄을 돌려준다."""
        if self.last is None:
            return []
        data = json.loads(self.last.read_text(encoding='utf-8'))
        data.update(refused_by=features_mark(), refused_why=why[:300])
        self.last.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        if data.get('attempt', 1) >= llm_client.MAX_SAME:
            return [(rel(self.last), f'멈추기 바로 앞에 받은 LLM의 답이에요. 같은 글을 이미 {llm_client.MAX_SAME}번 보냈으니 더 보내지 않습니다 — 이 화면의 글을 Codex에 붙여 기능을 고칩니다')]
        return [(rel(self.last), '멈추기 바로 앞에 받은 LLM의 답이에요. 같은 명령을 다시 실행하면 이 답은 쓰지 않고 새로 받습니다')]

    def summary(self):
        return f'LLM에 새로 보낸 것 {self.sent}번 · 받아 둔 답을 쓴 것 {self.reused}번'


def features_mark():
    """app/features에 지금 있는 기능 · 지시의 표지 — 파일이 하나라도 바뀌면 달라진다."""
    seen = hashlib.sha256()
    for path in sorted(p for p in FEATURES.rglob('*') if p.is_file() and '__pycache__' not in p.parts):
        seen.update(rel(path).encode('utf-8') + b'\0' + path.read_bytes() + b'\0')
    return seen.hexdigest()[:12]


KEY_STEP = '4-4 실습 가이드의 「LLM 키 넣기」 단계'      # 키를 넣는 길과 키 없이 완성본으로 보는 길을 적은 곳
NO_KEY = ('키가 없어 LLM에 보내지 않았어요(.env가 없거나 LLM_API_KEY가 비어 있음). 키를 넣었으면 같은 명령을 다시 실행합니다. '
          f'키를 넣는 길과, 키가 없을 때 완성본 폴더에서 결과를 보는 차례는 {KEY_STEP}에 있어요.')


def model_message(exc):
    text = str(getattr(exc, 'message', exc))
    return NO_KEY if text.startswith('키가 없어') else text
