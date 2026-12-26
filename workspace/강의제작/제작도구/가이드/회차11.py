"""11회차 포털 실습 가이드(11-3 · 11-4)가 함께 쓰는 것. 틀은 수업가이드.py, 9 · 10회차와 함께 쓰는 것은 회차9.py다.
복사할 글은 손으로 옮기지 않는다: 교대 메모 · ChatGPT 부탁 · 스킬 글은 확정 대본(11회차 03_1), 포털에 적는 글은 두 대본의 조작 칸과 말, 답안지는 영상이 찍는 메모장 글(촬영/bpmn/사진_11_03.py)에서 읽는다.
번호 · 날짜 · 유온은 학생마다 다르다 — 복사할 글에는 〔내 …〕 자리로 두고(BLANK), 학생이 제 화면의 것으로 바꾼다.

사진은 pic 하나로 넣는다. 파일(장면/<N-M>/<이름>.webp)이 없거나 상자가 아직 글이면 「사진 자리」가 되고(가이드검사가 센다 — 남은 가이드는 내지 않는다), 파일이 있고 상자가 다 좌표면 사진이 된다.
    pic(g, 'ub0103', '전체 화면의 설명', [상자 …])                                   전체 화면
    pic(g, 'ub0103', '전체 화면의 설명', [상자 …], crop=(…), near='크게 본 것의 설명')     전체 아래에 그 자리를 크게(회차5.seen)
    pic(g, 'ub0103', '크게 본 것의 설명', [상자 …], crop=(…))                          크게만
  상자 = (왼쪽, 위, 오른쪽, 아래[, 번호, 자리]) 좌표, 아직 모르면 무엇을 두를지 적은 글. crop도 아직 모르면 '글'로 둔다. 리허설의 강조 자리에서 좌표를 뽑는 법: 작업 폴더 녹화/11_03/상자.mjs <take>
hold(글) = 새 인계안을 받은 뒤에 채울 자리(이것도 가이드검사가 센다)."""
import ast

from 회차5 import seen
from 회차9 import *

A = cues('11회차/대본/03_1_실습_손으로확인하고스킬만들기.md')
B = cues('11회차/대본/03_2_실습_내그림으로한건넘기기.md')
RAW = (SCRIPTS / '11회차/대본/03_1_실습_손으로확인하고스킬만들기.md').read_text(encoding='utf-8').replace('\r', '')
SITE = 'https://uengine-oss.github.io/hyd-iot-edu/'
MENU, HOME, REC, CASES, DOCS, SOPS, MON, DATA, AGENTS, FLOWS, STEP, START = ('포털 왼쪽 메뉴', '포털 · 홈', '포털 · 업무 시스템 기록', '포털 · 처리 건', '포털 · 문서 등록', '포털 · 조치 방법', '포털 · 실시간 모니터링', '포털 · 데이터 원천', '포털 · 에이전트 · 스킬', '포털 · 흐름', '포털 · 단계를 정하는 창', '포털 · 처리 건 시작 창')
NEW = f'시작하기 전에 포털을 새 판으로 바꾸세요. [4-3 가이드의 2번]({SITE}4-3#s2) ‘새 판을 받아서 다시 켜기’를 그대로 하면 됩니다. 전에 받은 적이 있어도 이번에 한 번 더 하세요. 4-3의 1번에는 ‘설비 대장’이 보이면 2번을 건너뛰라고 되어 있지만, 이번에는 보여도 2번을 하세요. 지금까지 실습한 기록은 그대로 남아요.'      # 저장된 인계안이 2호기 답이고 「예약한 설비」가 맞게 나오는 판부터 두 쪽이 맞는다 — 화면은 옛 판과 거의 같아 눈으로 가르지 못하니 조건 없이 받게 한다
SHEET, SKILL, CHAT, KEYS = '메모장 · 답안지', '메모장 · 스킬', 'ChatGPT', '키보드'


# ───────────── 대본과 메모장 글에서 읽어 오는 것 ─────────────
def quoted(script, cue, n=0):
    """그 큐의 말에서 ‘이렇게’ 따온 글 가운데 n번째(끝의 마침표는 뺀 채로)."""
    found = re.findall(r'‘([^’]+)’', script[cue][0])
    if len(found) <= n:
        raise SystemExit(f'{cue}: 따온 글이 {len(found)}개뿐이다 — {script[cue][0]}')
    return found[n]


def _line(head):
    """대본 「학생이 보내는 부탁 글」의 그 줄 — 괄호로 적은 제작 안내는 뺀다."""
    asked = RAW.split('\n## 학생이 보내는 부탁 글', 1)[1].split('\n## ', 1)[0]; found = [x for x in asked.split('\n') if x.startswith(f'- {head}')]
    if len(found) != 1:
        raise SystemExit(f'대본에 「- {head}」로 시작하는 줄이 {len(found)}개다')
    return found[0].split(': ', 1)[1].split(' (줄을 바꿔')[0].strip()


def _block(head):
    """대본 「스킬 글」에서 그 제목 아래에 네 칸 들여 쓴 글."""
    out = []
    for x in RAW.split(head, 1)[1].split('\n'):
        if x.strip() and not x.startswith('    '):
            break
        out.append(x[4:])
    return '\n'.join(out).strip()


def _only(path, *names):
    """그 파일의 맨 바깥에 있는 이 이름들만 돌려서 얻는다 — 부르면 창을 띄워 찍는 스크립트라 통째로 부르지 않는다."""
    tree = ast.parse(path.read_text(encoding='utf-8')); got = {}
    keep = [x for x in tree.body if (isinstance(x, ast.FunctionDef) and x.name in names) or (isinstance(x, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in x.targets))]
    exec(compile(ast.Module(keep, []), str(path), 'exec'), got)
    lost = [n for n in names if n not in got]
    if lost:
        raise SystemExit(f'{path.name}에 없다: {" · ".join(lost)}')
    return got


NOTE = [x.strip() for x in _line('[교대 메모]').split(' / ')]      # 메모 세 줄(이론에서 본 그대로 — A공급사)
PORTAL_NOTE = [x.rstrip('.') for x in re.findall(r'‘([^’]+들음\.?)’', B['uc0203'][0])]      # 포털에 적는 세 줄(포털에 있는 이름 — A정밀)
SKILL1 = _block('처음 시험하는 판(9절)\n')
_two = '맞다, 다르다'; MORE = '확인하지 못했다'; LINES45 = _block('3번에 「확인하지 못했다」를 넣고 두 줄을 더한다\n')
SKILL2 = SKILL1.replace(f'{_two} 가운데', f'{_two}, {MORE} 가운데') + '\n' + LINES45
SKILL9 = _block('포털에 넣는 판(12 · 13절)\n'); SKILL8, _nine = SKILL9.rsplit('\n9. ', 1); NINE = '9. ' + _nine
if len(NOTE) != 3 or len(PORTAL_NOTE) != 3 or MORE not in SKILL2.split('\n')[3]:
    raise SystemExit('대본의 교대 메모나 스킬 글의 꼴이 바뀌었다 — 회차11.py의 읽는 법을 맞춘다')

BLANK = {'정비': '〔내 정비 요청 번호〕', '시점': '예정된 정비 시간 〔날짜와 시각〕', 'A': '〔내 A정밀 발주 번호〕', 'B': '〔내 B-OEM 발주 번호〕', '유온': '〔화면의 유온〕', '시작': '〔시작한 시각〕', '끝': '〔끝난 시각〕', '본': '〔지금 시각〕'}
_memo = _only(HERE.parent / '촬영/bpmn/촬영도구/메모쓰기.py', '글판')['글판']
_steps = {n: p for n, _, _, p, _ in _memo(_only(HERE.parent / '촬영/bpmn/사진_11_03.py', '메', '고', '답', '답고', '스', '스고', '답안지')['답안지'], BLANK)}


def sheet(step):
    """그 걸음까지 적은 답안지의 온 글(걸음 이름은 사진_11_03.py)."""
    return ''.join(t for _, t in _steps[step]).replace('찾아본 시간만: 6분', '걸린 시간: 〔몇 분〕')


def bit(name, step='다시저장'):
    """답안지에 적은 조각 하나 — bit('근3')처럼."""
    return next(t for n, t in _steps[step] if n == name).strip(' \n—')


def bits(*names, step='다시저장'):
    """이어진 조각 여럿을 적힌 그대로(앞의 줄바꿈만 빼고)."""
    return ''.join(t for n, t in _steps[step] if n in names).lstrip('\n')


def records():
    """ChatGPT에 주는 [찾아 둔 기록] — 대본의 보기에서 번호와 시각만 내 것으로 바꿀 자리로 둔다."""
    rows = _line('[찾아 둔 기록]').split(' / '); text = '\n'.join(x.strip() for x in rows)
    for old, new in (('WO-1223-01', BLANK['정비']), ('PR-1223-01', BLANK['B']), ('PR-1223-02', BLANK['A']), ('예정된 정비 시간 오늘 밤 11시', BLANK['시점'])):
        if old not in text:
            raise SystemExit(f'대본의 [찾아 둔 기록] 보기에 「{old}」가 없다')
        text = text.replace(old, new)
    return text


ASK4 = f"{_line('부탁 4')}\n\n[스킬]\n{SKILL1}\n\n[교대 메모]\n" + '\n'.join(NOTE) + f'\n\n[찾아 둔 기록]\n{records()}'
ASK5 = f"{_line('부탁 5')}\n\n[스킬]\n{SKILL2}"


# ───────────── 사진 자리 ─────────────
def _later(text):
    return f'<figure style="border:2px dashed #b9c4d2;border-radius:9px;padding:22px 20px;background:#f7f9fc;color:#66707f;font-size:15px;max-width:47em"><div class="later">{inl(text)}</div></figure>'


def pic(g, name, cap, marks=(), crop=None, near='', number=None):
    f = SCENES / (name if '/' in name else f'{g.no}/{name}'); f = f.with_name(f.name + '.webp')
    if not f.is_file() or isinstance(crop, str) or any(isinstance(m, str) for m in marks):
        what = [m if isinstance(m, str) else '좌표 있음' for m in marks]; many = len(what) > 1
        return _later(f'사진 자리 · `{name}` · {cap}' + (f' / 크게: {near}' if near else '') + (f' / 자를 데: {crop}' if isinstance(crop, str) else '') + (' / 상자: ' + ', '.join((f'{{{i}}}' if many else '') + m for i, m in enumerate(what, 1)) if what else ''))
    n = len(marks) > 1 if number is None else number
    return seen(g, name, crop, cap, near, marks, n) if near else g.zoom(name, crop, cap, marks, n) if crop else g.full(name, cap, marks, n)


def hold(text):
    return _later('새 인계안을 받은 뒤에 채울 자리 · ' + text)


# ───────────── 그림 ─────────────
KEPT, CHECK, PEOPLE = dict(fill='#e9f6ee', edge='#6bb68b'), dict(fill='#fdecec', edge='#e28a8a'), dict(fill='#fff6df', edge='#e3b04b')


def two_gains():
    """한 건을 내 손으로 해 보면 답안지와 방법이 함께 남고, 방법은 스킬이 되어 에이전트에게 가고, 에이전트가 써 온 글은 답안지로 채점한다 — 이론 14장."""
    return art(900, 236, '교대 메모를 내 손으로 확인하면 답안지와 확인하는 방법이 남는다. 방법은 스킬로 적어 에이전트에게 주고, 에이전트가 써 온 인계안은 답안지로 채점하는 그림',
               box(8, 84, 168, 68, '교대 메모 세 줄', '들은 말을 적은 것'), arrow(176, 118, 236, 118), box(240, 84, 168, 68, '내 손으로 확인', '기록을 열어 보기', **PEOPLE),
               arrow(408, 100, 470, 56), arrow(408, 136, 470, 180), box(474, 20, 168, 68, '답안지', '맞는 답과 근거', **KEPT), box(474, 148, 168, 68, '스킬', '확인하는 방법', **KEPT),
               arrow(642, 182, 712, 182), box(716, 148, 176, 68, '내 에이전트', '인계안을 써 와요'), arrow(804, 148, 804, 92), box(716, 20, 176, 68, '채점', '같은 답을 냈나?', **PEOPLE), arrow(642, 54, 712, 54))


def one_case():
    """한 건이 지나가는 길과 그 자리마다 내가 맡는 사람 — 11-2에서 그린 순서다."""
    back = '#1b7f4d'
    return art(900, 190, '에이전트가 인계안을 쓰면 넘기는 사람이 읽어 보고 넘긴다. 받는 사람은 읽어 보고 모자라면 인계안 작성으로 되돌리고, 다 알면 이어받는다. 이번 실습에서는 두 사람을 모두 내가 맡는 그림',
               box(8, 96, 190, 68, '인계안 작성', '내 인계안 에이전트'), arrow(198, 130, 258, 130), box(262, 96, 190, 68, '넘기는 사람 검토', '내가 낮 근무자가 되어', **PEOPLE), arrow(452, 130, 512, 130), box(516, 96, 190, 68, '받는 사람 확인', '내가 밤 근무자가 되어', **PEOPLE),
               arrow(706, 130, 776, 130), end(800, 130), words(850, 135, '이어받음', 15, True, '#141b26'), arrow(611, 96, 611, 46, color=back, head=False), arrow(611, 46, 103, 46, color=back, head=False), arrow(103, 46, 103, 92, color=back), words(357, 36, '모자라면 한 번만 다시', 15, True, back))
