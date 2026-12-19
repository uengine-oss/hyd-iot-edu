# 통합반 4회차 포털 실습 03 「포털에서 보는 인제스천」의 큐 JSON을 대본에서 만든다. 손으로 고치지 않는다.
#   <py> 통합_04_03_인제스천들여다보기_큐만들기.py [<대본.md>]  → 같은 폴더의 통합_04_03_인제스천들여다보기_큐.json
#   <py> 통합_04_03_인제스천들여다보기_큐만들기.py --고르기 <처음 큐>-<끝 큐> <출력.json> [<대본.md>]  → 그 범위(대본 표의 차례 기준)의 큐만 담은 사본(git 밖에 둔다)
#   <py> 통합_04_03_인제스천들여다보기_큐만들기.py --보기 [<대본.md>]  → 파일을 쓰지 않고, 큐마다 「말 구절 → 조작 · 대상」을 찍는다(대본이 바뀌면 짚는 것이 아직 그 말과 맞는지 사람이 읽는다)
#   대본을 주지 않으면 정본 자리(workspace/강의제작/산출물/통합반/실습/04회차/대본/03_실습_포털에서들여다보기.md)를 읽는다.
# 누가 무엇을 갖나: 말 · 언제(시점 구절) · 강조 모양은 대본이, 무엇을(화면 대상)과 구간 · 쉼은 이 파일이 갖는다.
#   대본 표의 한 줄(| 큐 | 발화 | 조작 |)이 큐 하나이고 글은 발화 칸 그대로다. 조작 칸의 「구절」에서 하나가 시점 하나다 — OPS의 조작은 그 구절을 차례로 하나씩 받는다
#   (W · LONG과 바로(…)는 받지 않고 앞 조작에 이어서 한다). 그래서 대본에서 말과 조작 칸의 구절이 함께 바뀌면 이 파일은 그대로 두고 다시 만들면 된다.
# 구간: 대본 절이 바뀌는 자리와 SPLIT의 큐 앞에서 가른다(결과가 다 떠서 보는 쉼 자리 — 「영상」 「길」 구간). 적재(g0439)는 결과까지 마지막 구간에 든다.
# 쉼(gap = 이 큐 앞 쉼, map.mjs): 첫 큐와 절이 바뀌는 자리 2.3, 앞 큐가 누르기 · 고르기 · 긴 기다림으로 끝나 결과가 막 떴으면 2.0, 화제가 바뀌는 자리 2.0 · 한 문맥으로 잇는 자리 0.6은 AFTER, 나머지 1.3.
# 멈춘다(큐 id를 대며): 대본의 큐와 OPS의 큐가 다를 때, 조작 칸의 구절이 발화에 한 번이 아닐 때(따옴표 ‘ ’만 다른 것은 같게 본다)나 차례가 거꾸로일 때,
#   조작 칸의 구절마다 적힌 일(밑줄 · 띠 · 테두리와 「함께 둔다」, 누르기 · 고르기 · 굴리기)이 OPS와 수 · 차례 · 모양에서 다를 때, SPLIT · AFTER에 대본에 없는 큐가 있을 때.
# 대상은 main 08812b4d0의 포털 코드(fabric.js · hitl.js · liveStream.js · ui.js · app.js · main.js · index.html · knowledge.css)에서 찾고,
#   2026-12-19에 그 코드로 띄운 포털에서 42큐 리허설로 맞는지 봤다.
#   녹화 모듈은 촬영도구/segs/ingest04p.mjs(→ map.mjs). 길뚫기는 take.sh rehearse로 한다(dry.mjs는 옛 모듈용이라 map.mjs 큐를 읽지 못한다).
# 짚는 자리를 따로 준 까닭: 문장 가운데 구절은 글 끝 뒤에 화살표를 두면 이어지는 글을 덮어 구절 바로 밑(anchor below)을, 고르기 칸과 단계 글 칸은 칸 오른쪽 끝이 화면 가장자리라 칸 가운데(글 뒤 빈자리)를,
#   목록 줄(ROW)은 줄 오른쪽 바깥을 짚고, 바로 밑에 글이 붙은 제목은 글 끝보다 조금 위(dy 음수)를 짚는다.
# 녹화 전에 사람이 볼 것(되돌릴 수 없는 상태라 큐가 잡지 않는다): 처리 건 0건(g0401이 홈에서 기다린다), 제공 문서 HM-8 · PM-02 · PR-07 적재됨 · HI-01 적재 안 됨,
#   HM-8의 지금 판본이 처음 것(「기본 제공」 — g0418이 기다린다. 리허설이 남긴 판본이거나 이 PC에서 다시 적재한 판본이면 거기서 멈춘다), 최근 한 시간 동안 1호기 유온이 55 ℃를 넘은 적 없음(「0 분」 — g0411이 기다린다).
# 되돌리기: 구간 8을 돌린 뒤에는 문서 등록 「적재한 문서」의 HM-8 줄 더 보기 → 「이 판본 되돌리기」 → [되돌리기]. 구간 4까지만 돌리고 그만두면 검토 차례가 홈 「내가 할 일」에 남으니 적재까지 간 뒤 되돌린다.
# AI를 새로 부르지 않는다: HM-8은 강사가 검토 · 서명한 추출 묶음(it/process/procsvc/course_extractions.json)에 든 문서라, 키가 있는 PC에서도 그 묶음에서 결과를 꺼낸다(manual_api.py extract → approved_cache).
import json, re, sys
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
ARGS = sys.argv[1:]
MODE = ARGS[0] if ARGS[:1] in (['--고르기'], ['--보기']) else ''
PICK = ARGS[1:3] if MODE == '--고르기' else None
REST = ARGS[3:] if PICK else ARGS[1:] if MODE else ARGS
SCRIPT = Path(REST[0]) if REST else ROOT / 'workspace/강의제작/산출물/통합반/실습/04회차/대본/03_실습_포털에서들여다보기.md'
OUT = HERE / '통합_04_03_인제스천들여다보기_큐.json'
VOICE, MODEL = '1PdAOcPlPTz12RwMyFVp', 'eleven_v4'      # 영상 「음성」 — 강사 본인 복제 음성 가운데 지금 사는 계정에 있는 것(강의 README 「이 강의」)
READ_AS = {'DB': '디비'}                                  # 목소리가 「DB」를 끊어 읽는다(읽는소리.py 머리말) — 이 편은 「업무 DB · 시계열 DB · 두 DB 묶어 보기」를 거듭 말한다
GAP_FIRST = 2.3
PAUSE = {'큐': 1.3, '구간': 2.3, '결과 뒤': 2.0, '화제': 2.0, '잇기': 0.6}
SHAPE = {'밑줄': 'underline', '띠': 'band', '테두리': 'box'}


class Op(NamedTuple):
    op: list           # map.mjs 조작(시점은 만들 때 붙인다)
    beat: bool         # 조작 칸의 다음 「구절」에서를 받나


def T(css, **k): return dict(css=css, **k)
def H(t, shape, keep=False): return Op(['point', {**t, 'hl': shape, **({'keep': True} if keep else {})}], True)
def P(t): return Op(['point', t], True)
def C(t): return Op(['click', t], True)
def SEL(t, label): return Op(['select', t, label], True)
def SCROLL(t, **k): return Op(['scroll', {**t, **k}], True)      # top=창 위에서 대상 위끝까지 px, bottom=창 아래에서 대상 아래끝까지 px. 가장 안쪽의 굴러가는 칸을 굴린다
def W(t, secs=15): return Op(['wait', t, secs], False)
def LONG(t, secs): return Op(['wait', {**t, 'long': True}, secs], False)      # 서버가 일하는 자리 — 6초를 넘어도 리허설 실패가 아니다
def 바로(o): return o._replace(beat=False)      # 제 구절 없이 앞 조작에 이어서 한다
def TEXT(css, **k): return T(css, also=[], text=True, **k)      # 요소 상자가 아니라 그 안 글자만 칠하거나 두른다(줄 전체가 칸인 블록 요소)
def BOTH(css, *more, **k): return T(css, also=[{'css': c} for c in more], **k)      # 대상과 more를 함께 두르는 상자 하나(화살표는 대상에 둔다)


MENU = lambda m: T(f'#menuList summary[data-menu="{m}"]')      # 메뉴 묶음(접힌 채 시작한다)
TAB = lambda t: T(f'#menuList a[data-tab="{t}"]')
쉼자리 = T('#pageLocation', anchor='after', dx=56)      # 위 막대 빈자리(모듈 ctx.rest와 같다) — 바로(P(쉼자리))는 앞 큐의 강조를 지운다(말이 다른 이야기로 넘어갔는데 앞 대상의 테두리가 남는 자리)
HOME0 = T('#mainStages a.stat:nth-child(3) .stat-value', exact='0건 진행 중')

# 데이터 원천(fabric.js): 보기 탭 셋 → 원천과 표(왼쪽 표 목록 · 오른쪽 고른 표: 머리 → 열 → 최신 행 → 접기) / 두 DB 묶어 보기(왼쪽 조건 · 오른쪽 결과)
FAB = '#fabricView'
ENT_HEAD = T(f'{FAB} .fab-tables .rows-group', contains='업무 DB', phrase='업무 DB')
ASSETS = f'{FAB} button.row[data-fab-table="hyd-enterprise|assets"]'
PICKED = lambda n: f'{FAB} section.panel[aria-label="고른 표"] > .panel-sec:nth-child({n})'      # 2 열 · 3 최신 행
COLS, ROWS = PICKED(2) + ' .table-container', PICKED(3) + ' .table-container'
JOIN = T(f'{FAB} button[data-fab-tab="join"]')
RESULT_H2 = '#fabResult .panel-head h2'
ANS = '#fabResult .fab-answer'
ENT_TABLE = f'{ANS} > h3:nth-of-type(1) + .table-container'
ENT = ENT_TABLE + ' tbody'      # 설비 하나 묶어 보기의 업무 DB 묶음(assetAnswer): 1 지식 지도의 항목 · 2 이름 · 3 값 · 4 위치
TS = f'{ANS} > h3:nth-of-type(2) + .table-container tbody'       # 시계열 DB 묶음 — 판단 입력 다섯 줄이 맨 위(CE · FS1 · PS1 · TS1 · VS1)
TS5 = BOTH(f'{TS} tr:nth-child(1)', f'{TS} tr:nth-child(5)')
WHERE1 = T(f'{ENT} tr:nth-child(1) td:nth-child(4) small', contains='code =')
ASSET1 = T(f'{ENT} tr:nth-child(1) td:nth-child(1)', exact='설비')
ASSET_HEAD = {**ASSET1, 'also': [{'css': f'{ENT_TABLE} thead th:nth-child(1)'}]}      # 머리 「지식 지도의 항목」부터 첫 줄 「설비」까지
WHERE_HEAD = BOTH(f'{ENT} tr:nth-child(1) td:nth-child(4)', f'{ENT_TABLE} thead th:nth-child(4)')      # 머리 「위치」부터 첫 줄 위치 칸까지
Q2 = lambda row, col: f'{ANS} > .table-container tbody tr:nth-child({row}) td:nth-child({col})'      # 다른 질문의 답: 1 항목 · 2 값 · 3 원천 · 4 위치
LIMIT = f'{ANS} > p.muted'                                       # 「기준값 > 55℃ — 지식 그래프 '쿨러 성능 저하' 패턴」

# 문서 등록(hitl.js): 단계 줄 → 올리기 / AI 추출 / 검토(결과 머리 → 방금 서버가 한 일 → 자동 검증 → 접기 → 목록 + 상세 → 검토 확인) / 적재
PHASE = lambda name: T('#manualSteps .phase', exact=name, phrase=name)
PHASES = T('#manualSteps .phase', exact='올리기', also=[{'css': '#manualSteps'}])
HM8 = '#providedDocs button.row[data-provided="HM-8_cooler-fan-manual.md"]'
PROVIDED = BOTH('#manualPick button[data-pick-mode="provided"]', '#providedDocs .doc-prov', anchor='center', dy=14)      # 「제공 문서에서 고르기」와 그 아래 목록
LOADED = TEXT('#manualResult .result-label', exact='이미 적재된 문서', anchor='after', dy=-10)
RV = '#manualReview'
TRAIL = f'{RV} .doc-trail li[data-step="verify"]'                # 결과 머리 밑 둘째 줄 「추출 결과를 원문 · 지금 지식과 대조」
VALID = f'{RV} .doc-valid > p'
BAR = T(f'{RV} .doc-review .doc-review-bar')                     # 조치 방법 · 지식 후보 · 매뉴얼 절 탭 줄
KIND = lambda k, **o: T(f'{RV} button[data-review-kind="{k}"]', **o)
ITEM = lambda key: f'#manualItems [data-item="{key}"]'
PANE = lambda key: f'#manualPanes [data-pane="{key}"]'
FMODE = 'know:failure_modes:fm:cooler-cooling-loss'
CAUSE1, DRIVE = 'know:causes:cause:cooler-fin-fouling', 'know:causes:cause:fan-drive-fault'      # 원인 세 줄의 첫 줄 · 끝 줄(가운데가 AMBIENT)
EVID1, EVID4 = 'know:evidence:evd:cooler-fouling-ce-low', 'know:evidence:evd:fan-drive-vibration-high'
RULE1 = 'know:rules:rule:hm-8-4-fouling-diagnosis'
FAN11, MAX, VENT = 'proc:SOP-FAN-11', 'proc:SOP-COOL-11', 'proc:SOP-COOL-15'      # 조치 일곱 줄의 첫 줄 · 셋째 줄 「팬 최대 운전」 · 맨 아랫줄 「캐비닛 환기 보강」
RULE, AMBIENT = 'know:rules:rule:hm-8-8-remote-auto-only', 'know:causes:cause:ambient-temperature-rise'
ROW = lambda key: T(ITEM(key), anchor='right', dx=24)            # 목록 한 줄 — 화살표는 줄 오른쪽 바깥(이름 뒤는 작은 글을, 왼쪽은 아이콘을 덮고, 잘린 이름은 오른쪽 판까지 잰다)
ROWS_OF = lambda a, z: BOTH(ITEM(a), ITEM(z), anchor='right', dx=24)      # 목록 여러 줄
PRESS = lambda key: T(ITEM(key) + ' .row-title', anchor='after')      # 줄 전체가 단추인 목록은 짚던 이름 끝에서 누른다(「촬영_도구실습」 「큐」)
FIELD = lambda name: T(f'{PANE(MAX)} select[data-{name}="SOP-COOL-11"]', anchor='center')      # fm 대상 고장 유형 · rel 관계
LINKS = f'{PANE(MAX)} fieldset.fieldset'                         # 「이름과 연결」 묶음
STEP = lambda key, n: f'{PANE(key)} ol.doc-steps > li:nth-child({n})'
CITE = lambda key, n: T(f'{STEP(key, n)} details.fold > summary', phrase='원문 인용')
CITED = lambda key, n: T(f'{STEP(key, n)} details.fold .doc-quote')
TITLE = lambda key: TEXT(f'{PANE(key)} header h2', anchor='after', dy=-10)
INTITLE = lambda key, s: T(f'{PANE(key)} header h2', phrase=s, anchor='center', dy=-34)      # 밑에는 부제 글이 붙어 있다 — 화살표는 제목 위 빈자리
SUB = lambda key, s: T(f'{PANE(key)} header p', phrase=s, anchor='below')
QUOTE = lambda key: T(f'{PANE(key)} .doc-quote')
INQUOTE = lambda key, s: T(f'{PANE(key)} blockquote', phrase=s, anchor='below')
COMMIT = T('#manualCommitSteps li[data-step="commit"] b')
DONE = '지식 지도에 적재했습니다'

OPS = {
 # ── 1절 표와 계측값 — 포털 홈(학생 첫 화면) → 데이터 원천
 'g0401': [W(HOME0, 20)],
 'g0402': [],
 'g0403': [C(MENU('knowledge')), C(TAB('fabric')), W(T(f'{FAB} p.fab-line', contains='모두 연결돼 있고'))],
 'g0404': [H(T('#view-fabric .page-head h1'), 'underline')],
 'g0405': [H(ENT_HEAD, 'underline'), H(T(ASSETS), 'band'), C(T(ASSETS)), W(T(f'{ROWS} tbody tr:nth-child(1)'), 10), 바로(SCROLL(T(PICKED(3)), bottom=60))],
 'g0406': [H(T(COLS), 'box'), H(T(ROWS), 'box'), H(T(f'{ROWS} tbody tr:nth-child(1)'), 'band'), H(T(f'{ROWS} thead tr'), 'box'),
           H(BOTH(f'{ROWS} tbody tr:nth-child(1) td:nth-child(2)', f'{ROWS} tbody tr:nth-child(3) td:nth-child(2)'), 'box')],
 'g0407': [H(JOIN, 'box'), C(JOIN), W(T('#fabRun'), 10), H(T('#fabAsset'), 'box'), H(T('#fabQuery'), 'box', keep=True),
           C(T('#fabRun')), W(T(RESULT_H2, contains='두 원천에서 읽었습니다'), 10)],
 'g0408': [H(T(f'{ANS} > h3', contains='업무 DB'), 'underline'), H(BOTH(f'{ENT} tr:nth-child(1) td:nth-child(3)', f'{ENT} tr:nth-child(3) td:nth-child(3)'), 'box'),
           H(WHERE_HEAD, 'box'), H(WHERE1, 'underline', keep=True), H(ASSET_HEAD, 'box'), H(ASSET1, 'box'), H(WHERE1, 'underline', keep=True)],
 'g0409': [SCROLL(T(f'{ANS} > h3', contains='시계열 DB'), top=110), H(TS5, 'box'),
           H(BOTH(f'{TS} tr:nth-child(4) td:nth-child(2) code', f'{TS} tr:nth-child(4)', exact='TS1'), 'band'), H(T(f'{TS} tr:nth-child(4) td:nth-child(3)'), 'underline', keep=True),
           H(TS5, 'box'), H(T(f'{TS} tr:nth-child(1) td:nth-child(2) small', contains='판단 입력'), 'underline', keep=True),
           H(T(f'{TS} tr:nth-child(1) td:nth-child(1)', exact='센서'), 'box'), H(T(f'{TS} tr:nth-child(1) td:nth-child(4) small', contains='초 전'), 'underline')],
 'g0410': [H(BOTH(f'{TS} tr:nth-child(2) td:nth-child(2)', f'{TS} tr:nth-child(3) td:nth-child(2)'), 'box'), H(T(f'{TS} tr:nth-child(4) td:nth-child(2) code', exact='TS1'), 'underline'), H(TS5, 'box')],
 'g0411': [SCROLL(T('#fabResult .panel-head'), top=110), SEL(T('#fabQuery'), '고온 구간 로트와 실제 유온 기록'),
           H(TEXT(f'{FAB} .field-hint', contains='고온 구간으로 기록한 로트'), 'band'), C(T('#fabRun')), W(T(RESULT_H2, contains='물은 항목 6개의 값을 모두 읽었습니다'), 10),
           W(T(Q2(5, 2), exact='0 분'), 5)],      # g0413이 「여기에 0분이라고 나오면」이라고 한다 — 최근 한 시간에 1호기 유온이 55 ℃를 넘은 PC면 여기서 멈춘다
 'g0412': [H(TEXT(RESULT_H2), 'band'), H(T(f'{ANS} > .table-container thead th:nth-child(3)', exact='원천'), 'underline'), H(BOTH(Q2(1, 3), Q2(4, 3), exact='업무 DB'), 'box'),
           H(T(Q2(1, 1)), 'underline', keep=True), H(BOTH(Q2(5, 3), Q2(6, 3), exact='시계열 DB'), 'box'), H(T(Q2(1, 2)), 'box'), H(T(Q2(5, 2)), 'box', keep=True)],
 'g0413': [H(TEXT(LIMIT, contains='기준값'), 'band'), H(T(Q2(5, 1), contains='기준 초과 시간'), 'box'), H(T(Q2(5, 2), exact='0 분'), 'underline', keep=True),
           H(T(LIMIT, contains='기준값', phrase='지식 그래프', anchor='below'), 'underline'), H(BOTH(Q2(1, 2), Q2(6, 2)), 'box', keep=True)],
 'g0414': [바로(P(쉼자리))],

 # ── 2절 쿨러 매뉴얼을 다시 뽑게 하고, AI가 무엇을 뽑았는지 — 문서 등록
 # 제공 문서의 제목과 「적재됨」은 파일 · 적재 목록을 읽은 뒤에 붙는다. 「적재됨」 앞에 누르면 새 문서로 올라가 「이미 적재된 문서」가 뜨지 않는다
 'g0415': [C(TAB('knowledge')), W(T(f'{HM8} .row-title', exact='유압 파워유닛 쿨러 팬 정비 매뉴얼')), W(T(f'{HM8} .doc-state .tag', exact='적재됨'))],
 'g0416': [H(PHASES, 'box'), H(PHASE('올리기'), 'underline'), H(PHASE('AI 추출'), 'underline')],
 'g0417': [H(PHASE('검토'), 'underline'), H(PHASE('적재'), 'underline')],
 'g0418': [H(PHASE('올리기'), 'underline'), H(PROVIDED, 'box'), H(BOTH(HM8 + ' .row-title', HM8), 'band', keep=True), C(T(HM8 + ' .row-title', anchor='after')),
           W(T('#manualAgentExtract')), W(T('#manualStageNote', contains='기본 제공'), 5), 바로(P(LOADED))],      # 누른 자리에 화살표를 두면 바뀐 화면의 안내 글을 덮는다
 'g0419': [H(LOADED, 'band'),H(T('#manualAgentExtract'), 'box'), C(T('#manualAgentExtract')),
           LONG(T(RV), 30), W(T(f'{TRAIL} .lv-note', contains='원문의 그 자리에 있습니다'), 10)],
 'g0420': [H(PHASE('AI 추출'), 'underline'), H(PHASE('검토'), 'underline', keep=True), H(TEXT(f'{RV} .result-main'), 'band')],
 'g0421': [SCROLL(BAR, top=70), H(ROWS_OF(FAN11, VENT), 'box'), H(ROW(MAX), 'band'), C(PRESS(MAX)), W(T(PANE(MAX)), 5)],
 'g0422': [SCROLL(T(LINKS), top=84), H(FIELD('fm'), 'box'), H(FIELD('rel'), 'box', keep=True), H(FIELD('rel'), 'box')],
 'g0423': [H(BOTH(f'{LINKS} > legend', LINKS), 'box'), H(T(f'{PANE(MAX)} input[data-manual-name="SOP-COOL-11"]', anchor='center'), 'box')],
 'g0424': [H(T(f'{PANE(MAX)} .field > label', exact='대상 고장 유형'), 'underline')],
 'g0425': [H(FIELD('fm'), 'box')],
 'g0426': [SCROLL(T(f'{PANE(MAX)} ol.doc-steps'), top=150), H(CITE(MAX, 1), 'box'), C(CITE(MAX, 1)), W(CITED(MAX, 1), 5)],
 'g0427': [H(T(f'{STEP(MAX, 1)} textarea', anchor='center'), 'box'), H(CITED(MAX, 1), 'box', keep=True),
           H(T(f'{STEP(MAX, 1)} details.fold blockquote', phrase='REMOTE_AUTO', anchor='below'), 'underline', keep=True), H(T(f'{STEP(MAX, 1)} > .badge', exact='HM-8.5'), 'underline', keep=True)],

 # ── 3절 사람은 무엇만 보나
 'g0428': [SCROLL(T(f'{RV} .result-main'), top=120), H(T(f'{TRAIL} .line-text > b', anchor='after', dy=-14), 'band'),
           H(T(f'{TRAIL} .lv-note', phrase='원문의 그 자리에 있습니다', anchor='below'), 'underline')],
 'g0429': [H(T(f'{VALID} > .tag', exact='자동 검증 통과', anchor='center', dy=13), 'box'),
           H(T(f'{VALID} > span', contains='내용이 원문과 맞는지', phrase='내용이 원문과 맞는지는 아래에서 직접 검토하세요', anchor='below'), 'underline')],
 'g0430': [H(T(f'{TRAIL} .lv-note', phrase='사람이 확인할 곳 0건'), 'underline')],
 'g0431': [SCROLL(BAR, top=70), H(KIND('know', anchor='center', dy=18), 'box'), C(KIND('know', anchor='center')), W(T(ITEM(FMODE)), 10),
           H(ROW(FMODE), 'box'), H(ROWS_OF(CAUSE1, DRIVE), 'box'), H(ROWS_OF(EVID1, EVID4), 'box'), H(ROW(RULE1), 'box')],
 # 규칙 줄은 화면 아래쪽 절반에 둔다 — 가운데로 들이면 누른 뒤 오른쪽 판의 제목이 화면 위로 잘린다(2026-12-09 화면). 이 줄의 이름은 「…」로 잘린다
 'g0432': [바로(P(쉼자리)), SCROLL(T(ITEM(RULE)), top=480), H(ROW(RULE), 'band'), C(T(ITEM(RULE))),
           W(T(f'{PANE(RULE)} blockquote', contains='REMOTE_AUTO가 아닐 때 쓰지 않는다'), 5)],
 'g0433': [H(TITLE(RULE), 'band'), H(INTITLE(RULE, 'REMOTE_AUTO'), 'underline', keep=True), H(INTITLE(RULE, 'SOP-COOL-11~13'), 'underline', keep=True), H(QUOTE(RULE), 'box')],
 'g0434': [H(INQUOTE(RULE, '아닐 때'), 'underline'), H(INQUOTE(RULE, '쓰지 않는다'), 'underline', keep=True),
           H(INTITLE(RULE, '아니면'), 'underline', keep=True),
           H(T(f'{PANE(RULE)} header h2', phrase='쓰지 않는다', anchor='after', dx=6), 'underline', keep=True)],
 'g0435': [H(SUB(RULE, '제외'), 'underline')],
 'g0436': [H(TEXT(f'{PANE(RULE)} label.doc-check', anchor='after', dy=-8), 'box')],
 'g0437': [SCROLL(T(ITEM(AMBIENT)), top=300), H(ROW(AMBIENT), 'band'), C(PRESS(AMBIENT)), W(T(f'{PANE(AMBIENT)} blockquote', contains='사전 확률 0.2'), 5)],
 'g0438': [H(TITLE(AMBIENT), 'band'), H(SUB(AMBIENT, '사전 확률 0.2'), 'underline'),
           H(T(ITEM(DRIVE) + ' .row-meta', phrase='사전 확률 0.2', anchor='after', dx=118), 'underline', keep=True),      # 화살표는 그 줄 글이 끝난 뒤 빈자리
           H(QUOTE(AMBIENT), 'box'),
           H(INQUOTE(AMBIENT, '사전 확률 0.2로 본다'), 'underline', keep=True), H(SUB(AMBIENT, '사전 확률 0.2'), 'underline', keep=True)],
 'g0439': [SCROLL(BAR, top=70), 바로(C(KIND('proc', anchor='center'))), W(T(PANE(FAN11)), 5), C(PRESS(VENT)), W(T(PANE(VENT)), 5),
           SCROLL(T(f'{PANE(VENT)} ol.doc-steps'), top=150), C(CITE(VENT, 2)), W(T(f'{STEP(VENT, 2)} details.fold[open] blockquote', contains='환기 필터를 청소하고'), 5),
           H(BOTH(f'{STEP(VENT, 2)} textarea', f'{STEP(VENT, 2)} details.fold .doc-quote', anchor='center'), 'box'), H(TEXT(f'{RV} .doc-confirm label.doc-check'), 'box'), C(T('#manualReviewed')), C(T('#manualCommit')), W(COMMIT, 10),
           바로(P(COMMIT))],      # 누른 자리에 화살표를 두면 바뀐 화면의 문서 목록 줄 끝 「더 보기」 말풍선이 뜬다
 # 적재가 끝나 「지식 지도에 적재했습니다」가 뜬 뒤에 다음 말을 시작한다. 빠지는 항목이 있어 확인 창이 뜨면 여기서 멈춘다(묶음과 처음 판본이 같아 빠지는 것이 없어야 한다)
 'g0440': [H(COMMIT, 'band'), LONG(T('#manualCommitTitle', exact=DONE), 60)],
 'g0441': [H(TEXT('#manualCommitTitle', exact=DONE), 'band')],
 'g0442': [H(PHASES, 'box')],
}

# 절 안에서 구간을 가르는 큐(그 큐부터 새 구간). 앞 큐에서 본 화면이 멈춰 있는 자리다
SPLIT = ['g0407', 'g0411', 'g0421', 'g0431', 'g0439']
# 그 큐 뒤의 쉼을 따로 정한 자리(나머지는 머리말의 규칙). 화제 — 「이번에는 …」처럼 새 이야기로 넘어간다, 잇기 — 앞 말이 가리킨 것을 바로 받는다
AFTER = {'g0402': '화제', 'g0410': '화제', 'g0413': '화제', 'g0436': '화제', 'g0424': '잇기'}


def rows(md):
    """대본 본문(# 촬영 본문 끝 앞)의 큐 줄 → [(절 이름, 큐 id, 발화, 조작 칸)]"""
    out, name = [], ''
    for line in md.split('# 촬영 본문 끝', 1)[0].splitlines():
        if line.startswith('## '):
            name = line[3:].strip()
            continue
        m = re.match(r'\| (g04\d\d) \| (.+?) \| (.*?) ?\|$', line)
        if m:
            out.append((name, m.group(1), m.group(2).strip(), m.group(3).strip()))
        elif re.match(r'\|\s*g04', line):
            sys.exit(f'{SCRIPT.name}: 큐 줄을 읽지 못했다 — {line[:60]}')
    return out


ACTS = [('scroll', r'굴리|굴려|굴린|내린'), ('click', r'누르|누른|눌러|체크하'), ('select', r'고른')]


def beats(cid, cell):
    """조작 칸의 「구절」에서마다 그 문장이 시키는 일 → [(구절, 일)]. 일은 (모양, 함께 두나) 또는 scroll · click · select.
    여러 구절이 쉼표로 이어지다 끝에 모양이 한 번 나오면(「A」에서 … 칸, 「B」에서 … 칸에 테두리) 모두 그 모양이다. 「함께 둔다 · 함께 두르고」는 그 묶음의 둘째부터, 묶음이 하나면 그것에 걸린다."""
    hits, out, held = list(re.finditer(r'「([^」]+)」에서', cell)), [], []
    for k, m in enumerate(hits):
        said = cell[m.end():hits[k + 1].start() if k + 1 < len(hits) else len(cell)].split('. ')[0]
        plain = re.sub(r'\([^()]*\)|「[^」]*」|\[[^\]]*\]', ' ', said)
        shape = re.search('|'.join(SHAPE), plain)
        acts = sorted((a.start(), kind) for kind, p in ACTS if (a := re.search(p, plain)))
        if shape:
            group = held + [m.group(1)]
            out += [(p, (SHAPE[shape.group()], '함께' in said and (i > 0 or len(group) == 1))) for i, p in enumerate(group)]
            held = []
        elif not acts:
            held.append(m.group(1))
        elif held:
            break
        else:
            out.append((m.group(1), acts[0][1]))
    if held:
        sys.exit(f'{cid}: 조작 칸의 「{held[0]}」에서 무엇을 하는지(밑줄 · 띠 · 테두리 · 누르기 · 굴리기 · 고르기) 읽지 못했다')
    return out


def kind(op):
    return (op[1]['hl'], bool(op[1].get('keep'))) if op[0] == 'point' and op[1].get('hl') else op[0]


def spoken(cid, text, phrase):
    """조작 칸의 구절 → 발화 속 그 글(따옴표 ‘ ’ 「“ ”」는 빼고 찾는다). 한 번만 나와야 한다."""
    keep = [i for i, ch in enumerate(text) if ch not in '‘’“”']
    flat, want = ''.join(text[i] for i in keep), re.sub('[‘’“”]', '', phrase)
    if flat.count(want) != 1:
        sys.exit(f'{cid}: 조작 칸의 시점 구절 「{phrase}」이 발화에 {flat.count(want)}번(한 번이어야 한다)')
    a = flat.index(want)
    return keep[a], text[keep[a]:keep[a + len(want) - 1] + 1]


def result_up(ops):
    """큐가 누르기 · 고르기나 긴 기다림으로 끝나 결과가 막 떴나(뒤에 붙은 짧은 기다림과 바로 잇는 조작은 건너뛴다)."""
    for o in reversed(ops):
        if o.op[0] == 'wait' and o.op[1].get('long'):
            return True
        if o.op[0] != 'wait' and o.beat:
            return o.op[0] in ('click', 'select')
    return False


def build(md):
    rs = rows(md)
    ids = [r[1] for r in rs]
    if not ids:
        sys.exit(f'{SCRIPT}: 큐 줄(| g04NN | 발화 | 조작 |)이 없다')
    if len(set(ids)) != len(ids):
        sys.exit(f'대본에 같은 큐 id가 두 번 — {sorted({i for i in ids if ids.count(i) > 1})}')
    if set(ids) != set(OPS):
        sys.exit(f'대본의 큐와 조작 표(OPS)의 큐가 다르다 — 대본에만 {sorted(set(ids) - set(OPS))} · 조작 표에만 {sorted(set(OPS) - set(ids))}')
    if lost := sorted((set(SPLIT) | set(AFTER)) - set(ids)):
        sys.exit(f'SPLIT · AFTER에 대본에 없는 큐 — {lost}')
    cues, seen, seg, before = [], [], 0, None
    for name, cid, text, cell in rs:
        want, mine = beats(cid, cell), [o for o in OPS[cid] if o.beat]
        for i in range(max(len(want), len(mine))):
            a = f'「{want[i][0]}」에서 {want[i][1]}' if i < len(want) else '없음'
            b = f'{kind(mine[i].op)} — {mine[i].op[1].get("css")}' if i < len(mine) else '없음'
            if i >= len(want) or i >= len(mine) or want[i][1] != kind(mine[i].op):
                sys.exit(f'{cid}: {i + 1}번째 조작이 다르다 — 대본 조작 칸: {a} / 조작 표(OPS): {b}')
        ops, last, todo = [], -1, iter(want)
        for o in OPS[cid]:
            op = list(o.op)
            if o.beat:
                phrase = next(todo)[0]
                at, word = spoken(cid, text, phrase)
                if at < last:
                    sys.exit(f'{cid}: 조작 칸의 시점 구절 차례가 발화와 거꾸로 — 「{phrase}」')
                last = at
                op.append({'at': word})
                seen.append((cid, word, op))
            ops.append(op)
        new = before is None or name != before[0]
        if new or cid in SPLIT:
            seg += 1
        gap = GAP_FIRST if before is None else PAUSE['구간' if new else AFTER.get(before[1]) or ('결과 뒤' if result_up(OPS[before[1]]) else '큐')]
        cues.append({'id': cid, 'segment': seg, 'section': name, 'text': text, 'gap': gap, 'ops': ops})
        before = (name, cid)
    return cues, seen


def dump(note, cues, path):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'voice_id': VOICE, 'model_id': MODEL, 'read_as': READ_AS, 'note': note, 'cues': cues}, f, ensure_ascii=False, indent=1)
        f.write('\n')


def main():
    md = SCRIPT.read_text(encoding='utf-8')
    title = re.match(r'# \[실습\] (.+?)(?: · \d+분)?\s*$', md.splitlines()[0])
    if not title:
        sys.exit(f'{SCRIPT}: 첫 줄 「# [실습] <제목>」을 읽지 못했다')
    cues, seen = build(md)
    if MODE == '--보기':
        for cid, word, op in seen:
            t = op[1]
            print(f'{cid} 「{word}」 → {op[0]}{" " + t["hl"] if t.get("hl") else ""}{" 함께" if t.get("keep") else ""} · {t["css"]}' + ''.join(f' · {k} 「{t[k]}」' for k in ('contains', 'exact', 'phrase') if t.get(k)))
        return
    if PICK:
        a, z = PICK[0].split('-')
        order = [c['id'] for c in cues]
        if a not in order or z not in order or order.index(a) > order.index(z):
            sys.exit(f'--고르기 범위가 큐 차례에 없다: {PICK[0]}')
        part = cues[order.index(a):order.index(z) + 1]
        dump(f'{OUT.name}의 {PICK[0]} 사본(--고르기)', part, PICK[1])
        print(f'{PICK[0]}: 큐 {len(part)} · 구간 {sorted({c["segment"] for c in part})} · 글자 {sum(len(c["text"]) for c in part)} → {PICK[1]}')
        return
    dump(f'통합반 4회차 실습 {title.group(1)}. {SCRIPT.name}에서 {Path(__file__).name}로 만든다 — 손으로 고치지 않는다. '
         '모듈 segs/ingest04p.mjs → segs/map.mjs. gap은 앞 말이 끝나고 이 말을 시작할 때까지의 초.', cues, OUT)
    hl = lambda cs: sum(1 for c in cs for o in c['ops'] if o[0] == 'point' and o[1].get('hl'))
    for n in sorted({c['segment'] for c in cues}):
        cs = [c for c in cues if c['segment'] == n]
        print(f'구간 {n} {cs[0]["id"]}~{cs[-1]["id"]} ({cs[0]["section"]}): 큐 {len(cs)} · 조작 {sum(len(c["ops"]) for c in cs)} · 강조 {hl(cs)} · 글자 {sum(len(c["text"]) for c in cs)}')
    print(f'{OUT.name}: 큐 {len(cues)} · 구간 {cues[-1]["segment"]} · 강조 {hl(cues)} · 글자 {sum(len(c["text"]) for c in cues)} · 쉼 합 {sum(c["gap"] for c in cues):.1f}초')


if __name__ == '__main__':
    main()
