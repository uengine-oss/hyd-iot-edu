"""수업 경계의 정본 — 무엇을 열고 무엇을 막는지는 이 모듈 한 곳에서 판정한다. 포털 화면은 GET /api/course-access(판정 결과와
막힌 까닭 문장), AI 워커는 POST /internal/worker/course-decision 으로 이 판정을 서버에서 읽는다(화면 · 워커에 규칙 · 문장 사본 없음).
판정이 쓰는 값 가운데 다른 모듈이 먼저 정한 것은 그 자리를 가리킨다: 수업 모델 이름은 장부 정책(course_ledger.POLICY — 워커도 읽는
표준 라이브러리 모듈), 질문 길이는 질문 계약(ask.MAX_QUESTION_CHARS).

원칙(사용자 확정): 학생은 포털 기능을 다 실제로 써 본다. 통제하는 것은 AI가 답을 만드는 자리(수업 AI 자리)뿐이고, 막는 것은 악용
지점뿐이다 — 허용 밖 문서 · 대용량, 외부 도구 서버 등록, 수업 모델 밖 모델. 비용의 최종 방어는 강의 중계 키의 한도다.

단계 둘: 수업(course) · PBL(pbl). PBL로 바꾸는 것은 강사뿐이다 — 강사 서명이 붙은 단계 선언(course_phase.json, 이 파일 옆)을 저장소에
올리면 학생 PC는 받아서 시작할 때 읽는다. 학생 PC에는 단계를 바꾸는 화면 · API · 설정이 없고, 선언을 고치면 서명이 깨져 process가
뜨지 않는다(코드를 고쳐 다시 빌드하면 바뀐다 — 비용 방어는 중계 키 한도). 선언이 없으면 수업 단계, PBL 기한은 판정할 때마다 지금
시각과 견준다(켜 둔 PC도 기한이 지나면 그때부터 수업 단계).

흐름은 연다(사용자 2026-12-23): 학생 이름의 흐름(student_flow)은 넣기 · 단계 설정 · 등록 · 배포 · 시작이 모두 되고, 기본 제공 흐름은 읽기만 한다.
학생 흐름의 AI 단계는 저장된 답이 있는 단계일 때 그 답의 자리로 돈다(Policy.student_slot). 없으면 실행 때가 아니라 흐름 검사가 먼저
말한다 — 검사(bpmn_import.check)와 실행(ai_slot)이 같은 함수를 부른다. 인계안 작성은 누가 맡든, 누가 그린 그림이든 연다 — 키 있는 PC에서는 그
에이전트와 스킬로 실제 AI가 돌고, 키 없는 PC에서는 저장된 답이 나온다. 그 에이전트를 고쳐도 답이 바뀌지 않는다는 말은 워커가 한다(SLOT_AGENTS).

허용 목록은 손으로 적지 않는다 — 수업 AI 자리는 제공 흐름(course_flows.json · definitions/shift_handover.bpmn · .mapping.json ·
definitions/shift_handover_v1.json · ask_agent)에서, 제공 문서는 강사 서명 추출 묶음(course_extractions.json)에서 읽는다.
"""
import base64
import hashlib
import hmac
import json
import re
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from hydcommon.words import josa

from .course_ledger import POLICY as LEDGER_POLICY

# 수업 내용(흐름 A · B · C, 서명 추출 묶음, 단계 선언)은 이 규칙 옆에, 제공 교대 그림 · 정의는 정의 폴더(definitions)에 둔다 — 읽는 서비스는 process 뿐이다
HERE = Path(__file__).resolve().parent
DEFINITIONS = HERE.parent / 'definitions'
PHASE_FILE = HERE / 'course_phase.json'

# 강사 서명 공개 키 — 제공 문서 추출 묶음(manual_approved_cache)과 같은 키다. 비밀 키는 이미지 · 환경 변수 · 브라우저 · Git 어디에도
# 두지 않는다. 단계 선언은 서명 영역(PHASE_DOMAIN)이 달라 추출 묶음 서명을 단계 해제로 다시 쓸 수 없다.
PUBLIC_KEY = 'uiQXhElZ7HnRyuc_48KCdGsKa4k_oWppx0FKiK-dun0='
PHASE_KEYS = (PUBLIC_KEY,)
PHASE_DOMAIN = b'hyd-course-phase-v1\x00'
PHASE_CONTRACT = 'hyd-course-phase-v1'
PHASES = {'course': '수업', 'pbl': 'PBL'}

COURSE_MODEL = LEDGER_POLICY['model']   # 두 단계 모두 수업 모델 하나(다른 모델은 악용 지점) — 관문이 실제로 부르는 모델과 같은 값
TEXT_MAX = 200_000                       # 흐름 그림 · 흐름 연결(매핑) · DDL 글 한도(글자, 두 단계 공통 — 대용량은 악용 지점)
# 녹화 없이 키 없는 PC에서 학생 문장으로 멈추는 수업 AI 자리(확정 방향: 교대 보완 요청 2번째 뒤의 초안). 녹화 목록은 이 자리를 빠짐으로 세지 않는다
UNRECORDED_SLOTS = frozenset({'handover/draft-3'})


class AccessDenied(ValueError):
    """수업 경계 밖의 요청. 문장은 학생에게 그대로 보인다."""


class PhaseError(RuntimeError):
    """단계 선언 파일이 깨졌거나 서명이 맞지 않는다 — process 를 띄우지 않는다(조용히 수업 단계로 돌지 않음)."""


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf8')


def decode64(value):
    return base64.b64decode(value + '=' * (-len(value) % 4), altchars=b'-_', validate=True)


def question_max_chars() -> int:
    """질문 길이 한도 — 질문 계약(ask.MAX_QUESTION_CHARS) 한 곳. 판정할 때 읽는다(이 모듈을 가져올 때 처리 엔진 전체를 끌어오지 않게)."""
    from .ask import MAX_QUESTION_CHARS
    return MAX_QUESTION_CHARS


def _until(expires) -> datetime:
    until = datetime.fromisoformat(str(expires).replace('Z', '+00:00'))
    if until.tzinfo is None:
        raise ValueError('timezone required')
    return until


# ---------------------------------------------------------------- 단계(수업 / PBL)
@dataclass(frozen=True)
class Phase:
    name: str                    # course | pbl
    note: str = ''               # 강사가 적은 한 줄(PBL 이름 등)
    expires: str | None = None   # PBL 선언의 기한(ISO, 시간대 있음)
    expired: bool = False        # 기한이 지나 수업 단계로 돌아왔다

    @property
    def label(self):
        return PHASES[self.name]

    @property
    def pbl(self):
        return self.name == 'pbl'

    def at(self, now: datetime) -> 'Phase':
        """지금 시각의 단계: PBL 선언의 기한이 지났으면 수업 단계(지났다는 표시와 함께)."""
        if self.pbl and self.expires and _until(self.expires) <= now:
            return Phase('course', note=self.note, expires=self.expires, expired=True)
        return self


def load_phase(path=PHASE_FILE, keys=PHASE_KEYS, now=None) -> Phase:
    """단계 선언을 읽는다. 파일이 없으면 수업 단계. 서명 · 형식이 틀리면 PhaseError(학생이 고친 선언, 깨진 배포)."""
    path = Path(path)
    if not path.exists():
        return Phase('course')
    try:
        envelope = json.loads(path.read_text(encoding='utf8'))
        payload, signature = envelope['payload'], envelope['signature']
        if not isinstance(payload, dict) or not isinstance(signature, str):
            raise ValueError
    except (ValueError, KeyError, TypeError) as exc:
        raise PhaseError(f'{path.name}: 단계 선언 형식이 아닙니다(payload · signature)') from exc
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    for key in keys:
        try:
            Ed25519PublicKey.from_public_bytes(decode64(key)).verify(decode64(signature), PHASE_DOMAIN + canonical(payload))
            break
        except Exception:  # noqa: BLE001 — 다음 공개 키로; 모두 실패하면 아래에서 거절
            continue
    else:
        raise PhaseError(f'{path.name}: 단계 선언의 서명을 확인할 수 없습니다 — 이 파일은 고칠 수 없습니다(저장소의 원래 파일로 되돌리세요)')
    if payload.get('contract') != PHASE_CONTRACT or payload.get('phase') not in PHASES:
        raise PhaseError(f'{path.name}: 단계 선언의 계약 · 단계 이름이 다릅니다')
    expires = payload.get('expires')
    if payload['phase'] == 'pbl':
        try:
            _until(expires)
        except (ValueError, TypeError) as exc:
            raise PhaseError(f'{path.name}: PBL 선언에는 시간대가 있는 기한(expires)이 있어야 합니다') from exc
    return Phase(payload['phase'], note=str(payload.get('note') or ''), expires=expires).at(now or datetime.now(timezone.utc))


def sign_phase(payload: dict, private_key) -> dict:
    """강사 도구(workspace/개발/scripts/course_phase_sign.py)와 테스트가 쓰는 서명 — 비밀 키는 부르는 쪽이 쥔다."""
    signature = private_key.sign(PHASE_DOMAIN + canonical(payload))
    return {'payload': payload, 'signature': base64.urlsafe_b64encode(signature).decode().rstrip('=')}


# ---------------------------------------------------------------- 제공 자료에서 뽑는 목록
def _json(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


COURSE_FLOWS = _json(HERE / 'course_flows.json')          # 수업 흐름 A · B · C {id: [파일 이름, BPMN XML, 매핑]}
HANDOVER = {'xml': (DEFINITIONS / 'shift_handover.bpmn').read_text(encoding='utf8'),     # 제공 교대 BPMN(학생 랩 꾸러미와 같은 파일)
            'mapping': _json(DEFINITIONS / 'shift_handover.mapping.json')}
EXTRACTIONS = _json(HERE / 'course_extractions.json')     # 강사 서명 추출 묶음(문서 sha256 → 검토한 추출본)


SHIPPED_HANDOVER = _json(DEFINITIONS / 'shift_handover_v1.json')                          # 제공 정의 shift_handover


def _ai_slots():
    """기본 제공 흐름의 AI 단계 {(정의 id, 단계 id): 자리 이름}. 같은 자리는 키 없는 PC에서 같은 강사 녹화로 재생된다."""
    slots = {}
    for did, (_, _, mapping) in COURSE_FLOWS.items():
        for task, item in (mapping.get('tasks') or {}).items():
            if isinstance(item, dict) and item.get('agent'):
                slots[(did, task)] = f'{did}/{task}'
    # 제공 정의의 교대 초안 셋은 보완 요청 0 · 1 · 2번 뒤의 초안이다
    for n, task in enumerate(sorted(a['id'] for a in SHIPPED_HANDOVER['activities'] if a.get('agentMode')), 1):
        slots[(SHIPPED_HANDOVER['processDefinitionId'], task)] = f'handover/draft-{n}'
    question = _json(DEFINITIONS / 'ask_agent_v1.json')
    for a in question['activities']:
        if a.get('agentMode'):
            slots[(question['processDefinitionId'], a['id'])] = 'question'
    return slots


AI_SLOTS = _ai_slots()
if not UNRECORDED_SLOTS <= set(AI_SLOTS.values()):          # 녹화 없이 멈추는 자리는 지금 수업 AI 자리여야 한다(흐름을 고쳐 자리가 사라지면 가져올 때 멈춤)
    raise RuntimeError(f'course_policy.UNRECORDED_SLOTS에 수업 AI 자리가 아닌 이름이 있습니다: {sorted(UNRECORDED_SLOTS - set(AI_SLOTS.values()))}')
QUESTION_DEFINITION = next(d for (d, _), s in AI_SLOTS.items() if s == 'question')
HANDOVER_SLOTS = sorted(s for s in AI_SLOTS.values() if s.startswith('handover/'))
COURSE_DEFINITIONS = frozenset(COURSE_FLOWS) | {SHIPPED_HANDOVER['processDefinitionId']}     # 수업 단계에서 시작할 수 있는 기본 제공 흐름
ASSIGNABLE = frozenset({SHIPPED_HANDOVER['processDefinitionId']})                            # 내 에이전트를 배정해 볼 수 있는 기본 제공 흐름

# 저장된 답이 있는 AI 단계의 종류(작업 행 · 정의의 tool)와 그 답을 낸 에이전트
DECIDE_TOOL = 'formHandler:decide'                                                      # 판단 · 제안(bpmn_import 의 task:decide)
HANDOVER_TOOL = next(a['tool'] for a in SHIPPED_HANDOVER['activities'] if a.get('agentMode'))   # 교대 인계안 작성
DECIDE_ANSWERS = {item['agent']: {'slot': f'{did}/{task}', 'flow': mapping['name'], 'patterns': tuple(mapping['start'].get('patterns') or ())}
                  for did, (_, _, mapping) in COURSE_FLOWS.items() for task, item in mapping['tasks'].items()
                  if isinstance(item, dict) and item.get('agent')}
# 자리마다 그 자리를 원래 맡는 기본 제공 에이전트 — 다른 에이전트가 맡은 실행에 저장된 답이 나가면 워커가 그렇다고 말한다(ai_replay.notice_parts)
_ROLE_AGENT = lambda definition: next(r['endpoint'] for r in definition['roles'] if not r['endpoint'].startswith('role:'))   # noqa: E731
SLOT_AGENTS = ({x['slot']: agent for agent, x in DECIDE_ANSWERS.items()} | dict.fromkeys(HANDOVER_SLOTS, _ROLE_AGENT(SHIPPED_HANDOVER))
               | {'question': _ROLE_AGENT(_json(DEFINITIONS / 'ask_agent_v1.json'))})
if set(SLOT_AGENTS) != set(AI_SLOTS.values()):
    raise RuntimeError(f'course_policy.SLOT_AGENTS와 수업 AI 자리가 다릅니다: {sorted(set(SLOT_AGENTS) ^ set(AI_SLOTS.values()))}')


@lru_cache(maxsize=1)
def provided_ids() -> frozenset:
    """기본 제공 흐름의 id 전부 — 정의 폴더의 정의, 수업 흐름 셋, 화면이 안에서 여는 흐름(문서 추출 · 질문 검사 · 옛 DB 뜻 복원). 학생 흐름은 이 이름을
    쓰지 못한다. 안에서 여는 흐름의 id 는 그 모듈이 갖고 있어 판정할 때 읽는다(이 모듈을 가져올 때 처리 엔진 전체를 끌어오지 않게)."""
    from . import legacy_meaning, manual_extraction, manual_golden
    return (frozenset(_json(path)['processDefinitionId'] for path in DEFINITIONS.glob('*_v*.json')) | frozenset(COURSE_FLOWS)
            | {manual_extraction.DEFINITION_ID, manual_golden.DEFINITION_ID, legacy_meaning.DEFINITION_ID})


def student_flow(definition_id) -> bool:
    """학생 이름의 흐름인가 — 기본 제공 흐름의 id 가 아닌 모든 흐름(제공 교대 그림을 가져온 ShiftHandover 도 학생 흐름이다)."""
    return isinstance(definition_id, str) and bool(definition_id.strip()) and definition_id not in provided_ids()


DOCUMENTS = frozenset(EXTRACTIONS['payload']['documents'])
# 제공 문서 파일 이름(서명 묶음의 차례 — 적재 순서 A · B · C, 교대 실습 D). 포털은 이 목록으로 samples/<파일> 링크를 그린다(W2-21)
DOCUMENT_FILES = [d['filename'] for d in EXTRACTIONS['payload']['documents'].values()]
# 학생에게 보이는 까닭 문장이 쓰는 이름 — 화면이 PBL 선언이 있는 동안을 부르는 말(courseAccess.js 메뉴 아래 줄 「PBL 기간 · …까지」)과 기본 제공 흐름의
# 이름(제공 흐름 자료에서 읽는다 — 흐름 이름을 바꾸면 문장이 따라간다). 까닭은 학생이 막힌 행동을 하려 할 때만 그 자리에 보이므로 한 문장으로
# 무엇이 되고 무엇이 언제 열리는지만 말하고, 이 제품을 연습용이라 부르는 말(「수업」 · 「실습」 · 「강사」 · 「녹화」)을 쓰지 않는다.
OPEN_PHASE = 'PBL 기간'
HANDOVER_NAME = HANDOVER['mapping']['name']


def within_text_max(value, what: str) -> None:
    """대용량 한 곳(두 단계 공통): 흐름 그림 · 흐름 연결(매핑) · DDL 글이 TEXT_MAX 글자를 넘으면 AccessDenied(무엇 · 한도 · 지금 크기).
    글이 아닌 값(매핑)은 JSON 글로 잰다. process 의 흐름 가져오기 · 등록 · DDL 미리보기가 같이 부른다."""
    size = len(value) if isinstance(value, str) else len(canonical(value).decode('utf8'))
    if size > TEXT_MAX:
        raise AccessDenied(f"{josa(what, '은')} {TEXT_MAX:,}자 이하여야 합니다(지금 {size:,}자).")


def provided_document(sha256) -> bool:
    return isinstance(sha256, str) and sha256 in DOCUMENTS


# ---------------------------------------------------------------- 판정(단계마다 같은 함수)
class Policy:
    """한 PC의 지금 단계에서 내리는 판정. 거절은 AccessDenied(학생에게 보일 까닭)."""

    # 값마다 갈리는 판정의 까닭(수업 단계) — 거절 응답과 화면(view 의 reasons)이 같은 문장을 쓴다
    REASONS = {
        'ai_slot': f'이 AI 단계는 {OPEN_PHASE}에 실행합니다.',
        'assign': f'이 기본 제공 흐름의 단계에 내 에이전트를 배정하는 것은 {OPEN_PHASE}에 엽니다.',
        'start': f'이 기본 제공 흐름을 직접 시작하는 것은 {OPEN_PHASE}에 엽니다.',
        'edit_flow': '기본 제공 흐름은 읽기만 하므로, 고쳐 쓰려면 그림을 받아 「흐름 구분 이름」을 다르게 적고 [흐름 가져오기]로 넣으세요.',
        'define_flow': f'흐름 정의(JSON)를 직접 등록하는 것은 {OPEN_PHASE}에 엽니다.',
        'document': f'제공 문서(내용을 고치지 않은 원문)가 아닌 문서는 {OPEN_PHASE}에 등록합니다.',
    }

    def __init__(self, phase: Phase, clock=None):
        self._declared = phase
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    @property
    def phase(self) -> Phase:
        """판정 때마다 지금 시각으로 — 켜 둔 PC도 PBL 기한이 지나면 수업 단계."""
        return self._declared.at(self._clock())

    # -- AI가 답을 만드는 자리
    def ai_slot(self, definition_id, activity_id, inputs=None, *, tool=None, agent=None, drafts=0):
        """이 AI 단계를 실행해도 되는가 → 수업 AI 자리 이름. 수업 단계의 수업 밖 단계는 거절한다. PBL 단계에서는 어느 단계든 None 이다 — 자리 이름은
        워커가 저장된 응답(키 없는 PC의 재생 · 키 있는 PC의 같은 요청 저장 — 뿌리가 같은 한 장치)을 찾는 열쇠라, PBL 의 AI 단계(학생 지식 · 학생 도구
        서버로 판단하는 단계)에 수업 때의 응답이 끼어들지 않고 늘 실제 AI 로 돈다(사용자 2026-11-22 「재생모드는 수업한정인거고, 캐시랑 재생모드랑 …
        뿌리는 같다」). 학생 흐름의 단계는 tool(작업 행의 tool) · agent(그 행의 담당) · 경보 · drafts(이 처리 건이 앞서 낸 교대 초안 수)로 자리를 찾는다."""
        slot = AI_SLOTS.get((definition_id, activity_id))
        if slot == 'question':
            question, limit = (inputs or {}).get('question'), question_max_chars()
            if not isinstance(question, str) or not question.strip() or len(question) > limit:
                raise AccessDenied(f'질문은 1~{limit}자로 적습니다.')
        if self.phase.pbl:
            return None
        if slot is None and student_flow(definition_id):
            return self.student_slot(tool, agent, (inputs or {}).get('pattern'), drafts)
        if slot is None:
            raise AccessDenied(self.REASONS['ai_slot'])
        return slot

    def student_slot(self, tool, agent, pattern, drafts=0, names=None) -> str | None:
        """학생 흐름의 AI 단계 하나 → 저장된 답의 자리. 저장된 답이 없으면 AccessDenied — 흐름 검사(등록 전)와 실행이 같은 문장으로 말한다.
          판단 · 제안       답을 낸 에이전트이고 그 에이전트가 맡는 경보여야 한다(냉각 에이전트의 답은 쿨러 경보의 것이다).
          교대 · 인계안 작성 어느 에이전트든, 어느 그림이든 된다(학생이 만든 에이전트를 학생이 그린 그림에 붙여 본다 — 사용자 2026-12-23).
                            몇 번째 초안인지(drafts)로 자리를 고른다 — 되돌아가는 화살표로 다시 쓰는 그림도 보완 요청 뒤의 초안을 낸다.
          그 밖             저장된 답이 없다.
        names = {에이전트 id · 내 경보 코드: 이름}(문장에 쓴다). PBL 기간이면 None(늘 실제 AI)."""
        if self.phase.pbl:
            return None
        known = dict(pattern_names(), **(names or {}))
        named = lambda x: f"「{known.get(x) or x}」"
        if tool == DECIDE_TOOL:
            answer = DECIDE_ANSWERS.get(agent)
            if answer and pattern in answer['patterns']:
                return answer['slot']
            fit = next((aid for aid, x in DECIDE_ANSWERS.items() if pattern in x['patterns']), None)
            if fit:
                raise AccessDenied(f'{named(pattern)} 경보의 판단은 {named(fit)}에게 맡기세요. 다른 에이전트의 판단은 {OPEN_PHASE}에 실행합니다.')
            judged = ' · '.join(named(p) for x in DECIDE_ANSWERS.values() for p in x['patterns'])
            raise AccessDenied((f'{named(pattern)} 경보를 AI가 판단하는 단계는' if pattern else '경보 없이 시작한 흐름에서 AI가 판단하는 단계는')
                               + f' {OPEN_PHASE}에 실행합니다. 시작 조건을 {judged} 가운데서 고르세요.')
        if tool == HANDOVER_TOOL:
            return HANDOVER_SLOTS[min(int(drafts), len(HANDOVER_SLOTS) - 1)]
        raise AccessDenied(f"이 종류의 AI 단계는 {OPEN_PHASE}에 실행합니다. 「판단 · 제안」이나 「교대 · 인계안 작성」을 고르세요.")

    # -- 에이전트 설정(두 단계 공통: 모델은 수업 모델 하나)
    @staticmethod
    def agent_model_error(model):
        if model not in (None, '', COURSE_MODEL):
            return f'에이전트 모델은 이 포털에 연결된 모델({COURSE_MODEL}) 하나만 씁니다 — 다른 모델 이름은 받지 않습니다(비워 두면 그 모델).'
        return None

    def assign(self, definition_id):
        """단계별 담당 바꾸기 — 제공 교대 흐름과 학생 흐름의 AI 단계. 학생 흐름에서 고른 에이전트에 저장된 답이 있는지는 배정하는 길(agents_api)이
        student_slot 으로 본다."""
        if not self.phase.pbl and definition_id not in ASSIGNABLE and not student_flow(definition_id):
            raise AccessDenied(self.REASONS['assign'])

    # -- 흐름
    def start(self, definition_id):
        if not self.phase.pbl and definition_id not in COURSE_DEFINITIONS and not student_flow(definition_id):
            raise AccessDenied(self.REASONS['start'])

    def edit_flow(self, definition_id):
        """흐름 편집(가져오기 · 단계 설정 저장 · 검사 · 등록 · 배포 · 되돌리기 · 경보에서 내리기)의 대상 — 학생 흐름만."""
        if not self.phase.pbl and not student_flow(definition_id):
            raise AccessDenied(self.REASONS['edit_flow'])

    def define_flow(self):
        """정의 JSON 직접 등록 — 그림 검사(bpmn_import.check)를 거치지 않는 길이라 PBL 에서만 연다."""
        if not self.phase.pbl:
            raise AccessDenied(self.REASONS['define_flow'])

    def import_flow(self, xml, definition_id):
        if not isinstance(xml, str):
            raise AccessDenied('흐름 그림(.bpmn)의 글이 필요합니다.')
        within_text_max(xml, '흐름 그림(.bpmn)')
        self.edit_flow(definition_id)

    # -- 문서
    def document(self, sha256):
        if not self.phase.pbl and not provided_document(sha256):
            raise AccessDenied(self.REASONS['document'])

    # -- 경로 단위로 막는 행동(악용 지점 · 수업 밖 AI)
    # tool_servers.register = 내 도구 서버를 만들고 없애는 일 전부(등록 · 고치기 · 지우기 · 되돌리기 · 비밀 값 · 읽기로 확인). 만들 수 없는 단계에서는
    # 지울 수도 없다 — 지우면 되살릴 길이 없기 때문이다(사용자 2026-11-14). 저장된 서버의 [연결 검사]와 읽기 도구 [써 보기]는 어느 단계에서나 된다.
    ACTIONS = {
        'tool_servers.register': f'내 도구 서버의 등록 · 고치기 · 지우기와 비밀 값, 도구의 「읽기로 확인」은 {OPEN_PHASE}에 엽니다.',
        'documents.golden': f'「이 문서로 답할 수 있는 질문」 검사는 {OPEN_PHASE}에 엽니다.',
        'ddl.meanings': f'옛 DB 뜻 복원은 {OPEN_PHASE}에 엽니다.',
        'config.import': f'내 구성 파일 불러오기는 {OPEN_PHASE}에 엽니다.',
    }

    def action(self, key):
        if not self.phase.pbl and key in self.ACTIONS:
            raise AccessDenied(self.ACTIONS[key])

    def view(self):
        """포털이 읽는 표 — 화면은 이 표로만 단추를 막고, 학생이 그 단추를 누를 때 서버가 준 까닭을 보인다(문장 사본 없음)."""
        phase = self.phase
        course = not phase.pbl
        return {
            'phase': phase.name, 'label': phase.label, 'note': phase.note,
            'expires': phase.expires, 'expired': phase.expired,
            'model': COURSE_MODEL,
            'question_max_chars': question_max_chars(),
            'text_max': TEXT_MAX,
            'actions': {key: {'allowed': not course, 'reason': reason if course else None} for key, reason in self.ACTIONS.items()},
            # 수업 단계에서 막힌 기본 제공 흐름의 id(여기에 없으면 열린 것 — 학생 흐름은 늘 열린다). PBL 이면 None
            'closed': {'start': sorted(provided_ids() - COURSE_DEFINITIONS), 'assign': sorted(provided_ids() - ASSIGNABLE)} if course else None,
            'documents': 'provided' if course else None,
            'provided_documents': DOCUMENT_FILES,
            # 목록 판정의 까닭(값이 목록 밖일 때 화면이 그대로 보인다) — 거절 응답과 같은 문장
            'reasons': {key: self.REASONS[key] for key in ('assign', 'start', 'document')} if course else None,
            # 수업 AI 자리(키 없는 PC에서 강사 녹화로 재생) — recorded=False 는 녹화 없이 학생 문장으로 멈추는 자리
            'ai_slots': [{'slot': s, 'recorded': s not in UNRECORDED_SLOTS} for s in sorted(set(AI_SLOTS.values()))],
        }


# ---------------------------------------------------------------- 제공 교대 그림을 그대로 가져왔는가(이름 · 배치만 바꾼 것도 같다)
def flow_structure(xml) -> dict:
    """그림의 실행 구조 — 흐름 가져오기와 같은 파서(bpmn_import.parse_bpmn: 크기 · DOCTYPE · ENTITY 검사 포함)로 읽은 노드 종류 · id ·
    선 연결 · 분기 조건 · 기본 선 · 경계 타이머 · 읽지 않는 요소. 이름 · 좌표 · 레인 · 흐름 구분 이름 · 도구가 붙이는 꼬리표(incoming/outgoing ·
    exporter 등)는 실행을 바꾸지 않아 넣지 않는다 — 선에서 다시 만들 수 있는 incoming/outgoing 은 sequenceFlow 의 source · target 이 정본이다."""
    from . import bpmn_import
    parsed = bpmn_import.parse_bpmn(xml)
    return {
        'tasks': sorted((t['id'], t['bpmn_type']) for t in parsed['tasks']),
        'starts': sorted((s['id'], s['definition']) for s in parsed['starts']),
        'ends': sorted((e['id'], e['definition']) for e in parsed['ends']),
        'gateways': sorted((g['id'], g['gateway_type'], g['default']) for g in parsed['gateways']),
        'boundaries': sorted((b['id'], b['attached_to'], b['interrupting'], b['timer']) for b in parsed['boundaries']),
        'flows': sorted((f['id'], f['source'], f['target'], f['condition_xml']) for f in parsed['flows']),
        'problems': sorted(((p.get('where') or {}).get('id') or '', p['field']) for p in parsed['problems']),
    }


def provided_handover(xml) -> bool:
    """제공한 교대 그림을 이름 · 배치만 바꿔 가져왔는가 — 그러면 단계 설정을 제공한 것으로 채워 준다(imported_mapping)."""
    return flow_structure(xml) == flow_structure(HANDOVER['xml'])


def imported_mapping(xml, mapping, had_draft: bool) -> dict:
    """처음 가져온 그림이 제공한 교대 그림이면 그 그림과 함께 제공한 단계 설정으로 시작한다(흐름 이름은 그림에 적은 것). 그 밖의 그림과 다시 가져온
    그림은 그대로 — 학생이 고를 것을 대신 고르지 않는다."""
    if had_draft or not provided_handover(xml):
        return mapping
    return dict(deepcopy(HANDOVER['mapping']), name=mapping.get('name') or HANDOVER_NAME)


def pattern_names() -> dict:
    """경보 코드 → 화면 이름. 판정할 때 읽는다(이 모듈을 가져올 때 처리 엔진 전체를 끌어오지 않게)."""
    from .bpmn_import import PATTERN_NAMES
    return PATTERN_NAMES


def document_sha256(data_b64: str) -> str:
    return hashlib.sha256(base64.b64decode(data_b64, validate=True)).hexdigest()


# ---------------------------------------------------------------- 워커 요청 하나의 판정(수업 판정 · 관문 토큰이 같이 쓴다)
WORKER_AUTH_FAILED = '실행기 인증을 확인할 수 없습니다'


def require_worker(authorization) -> None:
    """워커만 부르는 내부 경로의 실행기 인증(인증 파일 키) 한 곳. 틀리면 401 — 수업 경계 · 장부 거절(403)과 갈라, 워커가 「수업 권한」이
    아니라 「연결 확인 필요(시작 파일 다시 실행)」로 멈추게 한다."""
    from fastapi import HTTPException
    from . import worker_credentials
    if not hmac.compare_digest((authorization or '').removeprefix('Bearer ').encode(), worker_credentials._key().encode()):
        raise HTTPException(401, WORKER_AUTH_FAILED)


def judged_claim(policy: Policy, runtime, body: dict, authorization):
    """실행기 인증 → 실행 서비스(같은 교육 공간) → 살아 있는 점유 → 그 처리 건 → 수업 AI 자리. → (점유 행, 처리 건 변수, 자리).
    거절: HTTPException(인증 401 · 실행 서비스 없음 503 · 점유 409 · 처리 건 409), AccessDenied(수업 경계 — 부르는 쪽이 403으로).
    인증이 먼저다 — 인증 없는 요청에는 실행 서비스 상태도 알리지 않는다."""
    from fastapi import HTTPException
    from . import engine, worker_credentials
    require_worker(authorization)
    if runtime is None or body.get('tenant_id') != runtime.tenant_id:
        raise HTTPException(503, '판정에 필요한 실행 서비스가 없습니다')
    row = worker_credentials._claim(runtime, body)
    inst = runtime.repo.get_instance(row['proc_inst_id'])
    if not inst or inst.get('tenant_id') != runtime.tenant_id:
        raise HTTPException(409, '이 작업의 처리 건이 없습니다')
    values = engine.variables(inst)
    return row, values, policy.ai_slot(inst['proc_def_id'], row['activity_id'], values, tool=row.get('tool'), agent=row.get('user_id'),
                                       drafts=earlier_drafts(runtime.repo, row))


def earlier_drafts(repo, row) -> int:
    """이 처리 건이 같은 세대에서 앞서 끝낸 교대 초안의 수 — 보완 요청으로 되돌아온 그림은 같은 단계가 새 행으로 다시 열린다(engine._advance).
    다시 수행(세대가 오른 새 행)은 같은 초안을 새로 하는 것이라 앞 세대의 행을 세지 않는다."""
    if row.get('tool') != HANDOVER_TOOL:
        return 0
    generation = int(row.get('generation') or 0)
    return sum(w['id'] != row['id'] and w.get('tool') == HANDOVER_TOOL and w.get('status') == 'DONE' and int(w.get('generation') or 0) == generation
               for w in repo.list_workitems(proc_inst_id=row['proc_inst_id'], limit=None))


# ---------------------------------------------------------------- process API에 붙이기
# 경로 하나가 곧 행동인 것(본문을 볼 필요 없음). 본문을 봐야 하는 판정(흐름 그림 · 매핑 · 문서 · 모델)은 그 라우트가 Policy 를 부른다.
_PATH_ACTIONS = (
    ('POST', re.compile(r'/api/mcp/servers'), 'tool_servers.register'),
    ('PUT', re.compile(r'/api/mcp/servers/[^/]+'), 'tool_servers.register'),
    ('DELETE', re.compile(r'/api/mcp/servers/[^/]+'), 'tool_servers.register'),      # 만들 수 있는 단계에서만 지운다(지우면 되살릴 길이 없다)
    ('POST', re.compile(r'/api/mcp/reset'), 'tool_servers.register'),                # 도구 서버 되돌리기 = 내 서버 · 비밀 값을 모두 지우는 일
    ('POST', re.compile(r'/api/mcp/servers/[^/]+/read-confirm'), 'tool_servers.register'),
    ('POST', re.compile(r'/api/mcp/check'), 'tool_servers.register'),
    ('PUT', re.compile(r'/api/mcp/secrets/[^/]+'), 'tool_servers.register'),
    ('DELETE', re.compile(r'/api/mcp/secrets/[^/]+'), 'tool_servers.register'),
    ('POST', re.compile(r'/api/kg/manuals/batches/[^/]+/golden-questions'), 'documents.golden'),
    ('POST', re.compile(r'/api/kg/ddl/meanings'), 'ddl.meanings'),
    ('POST', re.compile(r'/api/config/import'), 'config.import'),
)
# 흐름 id 가 주소에 있는 흐름 편집(가져오기 뒤의 단계 설정 저장 · 검사 · 등록 · 경보에서 내리기 · 정의 배포 · 되돌리기)
_FLOW_EDIT = re.compile(r'/api/(?:flows/(?P<a>[^/]+)/(?:mapping|check|register|withdraw)|process/definitions/(?P<b>[^/]+)/(?:deploy|rollback))')
# 제공 흐름을 서버 안에서 설치하는 길(course_bootstrap) 말고는 「수업 흐름」 표시를 보낼 수 없다
_CLASS_FLOW_PATHS = re.compile(r'/api/(?:flows/import|flows/[^/]+/(?:check|register)|process/definitions/[^/]+/deploy)')


def gate_reason(policy: Policy, method: str, path: str, body: dict, internal: bool):
    """쓰기 요청 하나의 판정(경로 · 흐름 id 수준). None = 통과, 문자열 = 학생에게 보일 거절 까닭."""
    try:
        for m, pattern, key in _PATH_ACTIONS:
            if method == m and pattern.fullmatch(path):
                policy.action(key)
        if _CLASS_FLOW_PATHS.fullmatch(path) and body.get('class_flow') and not internal:
            raise AccessDenied('기본 제공 흐름 표시(class_flow)는 시작할 때 기본 제공 흐름을 설치하는 길만 씁니다. 내 흐름은 그 표시 없이 등록하세요.')
        if internal:
            return None
        edit = _FLOW_EDIT.fullmatch(path)
        if edit and method in ('POST', 'PUT'):
            policy.edit_flow(edit.group('a') or edit.group('b'))
        elif method == 'POST' and path == '/api/process/definitions':
            policy.define_flow()
        elif method == 'POST' and path == '/api/instances/start' and body.get('definition_id') is not None:
            policy.start(body.get('definition_id'))
        elif method == 'PUT' and path == '/api/agent-assignments':
            policy.assign(body.get('definition_id'))
        elif method == 'DELETE' and path.startswith('/api/agent-assignments/'):
            policy.assign(path.split('/')[3])
    except AccessDenied as exc:
        return str(exc)
    return None


# 본문을 다 읽기 전에 크기로 막는 쓰기(대용량은 악용 지점 — 두 단계 공통). 정의 등록 · 처리 건 시작은 내용 검사(정의 50만 자 · 시작 값
# 25만 6천 자 — definition_registry · instances)보다 넉넉한 바이트(한국어 3바이트)로 먼저 막는다. 그 밖의 본문 크기는 포털 nginx 가 막는다.
BODY_MAX = {'/api/process/definitions': 2_000_000, '/api/instances/start': 1_000_000}


def body_too_large(path, headers):
    """(상태, 학생 문장) 또는 None. 길이를 적지 않은(쪼개 보내는) 본문은 크기를 미리 알 수 없어 받지 않는다."""
    limit = BODY_MAX.get(path)
    if limit is None:
        return None
    length = headers.get('content-length')
    if length is None or not length.isdigit():
        return 411, '요청 본문의 길이(Content-Length)를 적어 보내야 합니다'
    if int(length) > limit:
        return 413, f'요청이 너무 큽니다(최대 {limit // 1_000_000} MB, 지금 {int(length):,}바이트) — 정의 · 시작 값을 줄이세요'
    return None


def _needs_body(method, path):
    return method in ('POST', 'PUT') and (path == '/api/instances/start' or path == '/api/agent-assignments'
                                          or path == '/api/process/definitions' or bool(_CLASS_FLOW_PATHS.fullmatch(path)))


def mount(app, *, runtime_factory, phase: Phase | None = None, clock=None):
    """수업 경계를 process API에 붙인다: 판정 표(app.state.course), 화면용 GET /api/course-access, 워커용 판정, 쓰기 요청 문지기."""
    import asyncio
    from fastapi import HTTPException, Request
    from fastapi.responses import JSONResponse
    from starlette.middleware import Middleware
    from starlette.middleware.base import BaseHTTPMiddleware

    policy = Policy(phase if phase is not None else load_phase(), clock=clock)
    app.state.course = policy

    @app.get('/api/course-access')
    def course_access():
        return policy.view()

    def decide(body, authorization):
        try:
            _, _, slot = judged_claim(policy, runtime_factory(), body, authorization)
        except AccessDenied as exc:
            raise HTTPException(403, str(exc)) from None
        return {'allowed': True, 'slot': slot, 'phase': policy.phase.name, 'agent': SLOT_AGENTS.get(slot)}

    @app.post('/internal/worker/course-decision')
    async def course_decision(request: Request):
        try:
            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            raise HTTPException(422, '판정 요청 형식이 올바르지 않습니다') from None
        return await asyncio.to_thread(decide, body, request.headers.get('authorization'))

    async def gate(request, call_next):
        method, path = request.method, request.url.path.rstrip('/') or '/'
        if method in ('GET', 'HEAD', 'OPTIONS') or not path.startswith('/api/'):
            return await call_next(request)
        if method in ('POST', 'PUT'):
            refused = body_too_large(path, request.headers)
            if refused:
                return JSONResponse({'detail': refused[1]}, refused[0])
        body = {}
        if _needs_body(method, path):
            try:
                body = await request.json()
            except (ValueError, TypeError):
                body = {}
            if not isinstance(body, dict):
                body = {}
        internal = request.scope.get('state', {}).get('_course_bootstrap') == (method, path)
        reason = gate_reason(policy, method, path, body, internal)
        if reason:
            return JSONResponse({'detail': reason}, 403)
        return await call_next(request)

    # 기존 CORS 미들웨어가 거절 응답도 감싸도록 바깥이 아니라 안쪽에 둔다
    app.user_middleware.append(Middleware(BaseHTTPMiddleware, dispatch=gate))
    return policy
