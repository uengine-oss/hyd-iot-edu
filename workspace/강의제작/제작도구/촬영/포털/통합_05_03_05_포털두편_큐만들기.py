# 통합반 5회차 포털 실습 두 편 — 03 「답을 찾아가는 과정 살펴보기」 · 05 「무엇을 어디서 읽어 판단했나」의 큐 JSON을 대본에서 만든다. 손으로 고치지 않는다.
#   <py> 통합_05_03_05_포털두편_큐만들기.py [<대본 폴더>]  → 같은 폴더의 통합_05_03_답을찾아가는과정_큐.json · 통합_05_05_무엇을어디서읽어판단했나_큐.json
#   <py> 통합_05_03_05_포털두편_큐만들기.py --고르기 <처음 큐>-<끝 큐> <출력.json> [<대본 폴더>]  → 그 범위(대본 표의 차례 기준)의 큐만 담은 사본(git 밖에 둔다)
#   대본 폴더를 주지 않으면 정본 자리(workspace/강의제작/산출물/통합반/실습/05회차/대본)를 읽는다. 03의 큐 id는 pa, 05는 pb로 시작한다.
# 본뜬 판은 3회차 통합_03_04_포털두편_큐만들기.py다. 대본 표의 한 줄(| 큐 | 발화 | 조작 |)이 큐 하나이고 차례는 표의 차례, 글은 발화 칸 그대로다.
# 구간: 대본 「## 절」 하나가 구간 하나다. 둘을 다르게 한다.
#   05는 2절부터 7절까지 한 구간으로 묶는다(PARTS의 join) — AI 판단이 2절 끝(처리 건 열기)부터 3절(승인 카드)까지 돌고, 카드의 승인 기한이 벽시계 10분(정의 PT10M)인데 카드가 뜬 뒤 7절까지
#   말이 8분 남짓이라, 구간마다 끊어 재고 이으면 7절에서 카드가 닫혀 있다.
#   03은 답이 온 뒤를 새 구간으로 끊는다(CUT) — 같은 질문에도 답의 꼴(목록인지 · 원인 차례 · 어느 근거에 이름이 다 있는지)이 물을 때마다 다르다(12-24에 지난 답 다섯을 견줌).
#   답이 뜬 화면을 두고 말을 그 답에 맞춘 뒤 음성을 사서 이어 찍는다.
# 쉼(gap)과 강조(hl)는 이 생성기 표 한 곳이 갖는다 — 5회차 대본은 정본이고 다른 세션이 말을 고치므로 대본에 녹화 값을 더 얹지 않았다.
#   쉼: AFTER[큐] = 그 큐의 말이 끝나고 다음 큐를 시작할 때까지(큐 1.3 · 구간 2.3 · 결과 뒤 2.0 · 잇기 0.6 — 3회차와 같은 값, 「영상」 「말 사이 쉼」).
#     map.mjs의 gap은 「이 큐 앞 쉼」이라 큐의 gap에는 바로 앞 큐의 AFTER를 넣는다. 첫 큐는 2.3. 편의 마지막 큐만 AFTER가 없다.
#   강조: OPS의 hl(underline · band · box). 대본 조작 칸에 모양 표시((밑줄) · (띠) · (테두리), 「(띠 둘)」은 둘)가 있는 큐는 그 표시와 hl의 수 · 모양이 같아야 한다.
#     keep은 앞 강조를 지우지 않고 함께 두는 자리다(True는 모두, 1은 먼저 뜬 하나만 남긴다 — map.mjs 머리말).
# 조작은 OPS(큐 id → 촬영도구/segs/map.mjs 조작 [조작, 대상, 시점])다. 시점은 {'at': '발화 속 구절'}(발화에 한 번만 나와야 한다)이거나 생략(앞 조작이 끝나면 바로).
#   입력창에 넣는 질문은 대본 조작 칸의 「입력창에 「…」를 넣」에서 읽는다(TYPE(ASKED)) — 재생 모드가 질문 글을 열쇠로 녹화를 찾으므로 글자 하나도 다르면 안 된다.
# 멈춘다(큐 id를 대며): 대본의 큐에 조작 표가 없을 때, 조작 표에 대본에 없는 큐가 있을 때, 시점 구절이 발화에 없거나 두 번 나오거나 차례가 거꾸로일 때,
#   조작 칸의 모양 표시와 그 큐의 hl 수 · 모양이 다를 때, 쉼 표(AFTER)에 큐가 빠졌거나 대본에 없는 큐가 있을 때, 대본 조작 칸에 「쉼:」이 있을 때(쉼은 이 표 한 곳이 갖는다),
#   TYPE(ASKED)인데 조작 칸에 「입력창에 「…」를 넣」이 없을 때.
# 대상은 main 59abc0fba의 포털 코드(ask.js · liveStream.js · trace.js · agents.js · app.js · instances.js · caseRecord.js · ui.js)와 2026-12-10 길뚫기 사진
#   (작업/2026-12-08_통합5-실습-새로짜기/포털대본/화면/A · B*.png — 그때 포털은 12-11 전수 점검 앞 판)에서 찾았다. 녹화 모듈은 촬영도구/segs/agent05p.mjs(→ map.mjs).
#   길뚫기는 take.sh rehearse로 한다(dry.mjs는 M.CUES · ui.mjs 조작을 쓰는 옛 모듈용이라 map.mjs 큐를 읽지 못한다).
# 녹화 전에 사람이 볼 것(되돌릴 수 없는 상태라 큐가 잡지 않는다):
#   - 포털은 음성을 먼저 사고 그 길이에 맞춰 찍는다(「영상」 「찍는 차례가 둘로 갈린다」) — 말에 그날 AI 답의 세부를 넣지 않는다(아래 리허설에서 고친 것).
#   - 두 편 모두 강사 녹화 모드(`bash scripts/start_all.sh --record` — 실제 AI 호출이라 돈이 든다)로 찍어 질문 셋의 재생본이 영상 속 답과 같게 한다. 05는 흐름 A(냉각)도 돌아
#     그 자리(c3_cooling/T_agent, it/agent-worker/replay/7a5adc7beac53689.json.gz)가 이 녹화로 덮이니, 녹화 뒤 그 파일만 `git restore`로 되돌리고 새 질문 재생본만 올린다(재생모드 6절).
#     되돌리는 까닭: 그 판(2026-11-23 녹화)은 지금 코드로 끝까지 재생되고 같은 판단을 내며(test_ai_replay 쓰기 자리 · 같은 판단 — 2026-12-19 실제 재생본으로 통과), 05가 읽는
#     세 줄(원인 진단 · 대안 평가 · 판단 제출)이 들어 있고, 1회차부터 키 없는 학생이 써 온 판이다 — 바꾸면 이미 낸 편의 학생 화면이 바뀐다.
#   - 03: 1호기 운전 중 · 쿨러 성능 100 %(질문 1의 답이 「경보 조건에 해당하지 않는다」여야 pa0205 말과 맞다 — 05를 먼저 찍었으면 쿨러 복구가 끝난 뒤),
#     질문하기의 「지난 질문」이 비어 있음(리허설이 남긴 질문은 「끝난 기록 지우기」).
#   - 05: 1호기 운전 중 · 쿨러 성능 100 %(pb0201 「지금은 쿨러 성능이 100퍼센트네요」), 열린 냉각 긴급 대응 처리 건 없음 — 리허설이 남긴 처리 건은 승인 카드를 반려로 닫고 [쿨러 복구].
# 리허설(2026-12-19, 실제 AI — 03은 세 번에 나눠, 05는 처음부터 끝까지 한 번에 통과)에서 고친 것과 남은 것:
#   - 그날 답에 기대던 말 → 어느 답에도 맞는 말(대본 · 이 표 함께): pa0302 근거 맨 위가 「구조 보기」가 아닐 수 있고 경보 줄 숫자도 답마다 다름 · pa0403 답할 수 없는 이유 글의 세부 ·
#     pb0501 「46.2」(잰 값) · pb0602 답의 시각 표기(UTC만 · UTC와 한국 시각)와 덧붙인 말.
#   - pb0302: 흘러나오는 줄은 AI 단계가 끝나면 사라지고(처리 건이 열리고 40~48초), 음성으로 이 큐는 약 50초 뒤라 짚을 수 없다 → 옆 판 「실행 기록」(늘 남음)에서 읽는다.
#     판단이 도는 동안에는 그 단계 줄을 눌러도 옆 판에 「판단」 탭이 없어 승인 카드를 기다린 뒤 누른다. pb0304는 옆 판을 닫고 카드, pb0401은 다시 열어 「판단」.
#   - pb0402: 「어느 시스템」 칸은 포털 이름(설비 제어 · 생산 관리 · 구매 · 재고 관리 — names.json)이고 「어떻게」 칸은 옆 판 폭을 넘어 잘린다 → 말은 화면 이름 → 배운 이름, 강조는 칸마다.
#   - 시점 기다림: pb0202 따라가기 판의 「냉각 효율」(「유온이 오르는 중」보다 늦게 붙음) · pb0801 「결함 진행 중: 복구」(누르고 몇 초 뒤 붙고 복구가 끝나면 사라짐).
#   - 질문하기 실시간 상자를 굴려도 도구 호출마다 맨 위로 돌아가던 포털 결함은 main 08812b4d0에서 고쳤다 — 떠 있는 스택에서 05 질문으로 120px 둔 채 호출 5건이 늘어도 120.
#   - 아직 그날 답에 기대는 대상(이번에는 맞음 — 다르면 그 큐에서 멈추니 녹화 답을 보고 그 큐만 다시): pa0204 「현재 값」이 든 판단 줄, pa0205 답의 「쿨러 핀 오염」 항목 ·
#     「경보 조건에 해당하지」 문단, pa0203 · pa0402가 기다리는 도구 줄(센서 기록 조회 · 업무 자료 목록 보기), pb0501 원인 후보 표 첫 줄(핀 오염 · 냉각 효율) · 둘째 줄(팬 진동).
import json, re, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
ARGS = sys.argv[1:]
PICK = ARGS[1:3] if ARGS[:1] == ['--고르기'] else None
REST = ARGS[3:] if PICK else ARGS
SRC = Path(REST[0]) if REST else ROOT / 'workspace/강의제작/산출물/통합반/실습/05회차/대본'
# (대본 파일 이름, 큐 id 머리, 출력, 묶는 절 {절: 함께 찍을 앞 절})
PARTS = [('03_실습_답을찾아가는과정살펴보기', 'pa', '통합_05_03_답을찾아가는과정_큐.json', {}),
         ('05_실습_무엇을어디서읽어판단했나', 'pb', '통합_05_05_무엇을어디서읽어판단했나_큐.json', {3: 2, 4: 2, 5: 2, 6: 2, 7: 2})]
CUT = {'pa0205', 'pa0403'}      # 이 큐부터 새 구간 — 답이 온 뒤(위 머리말 「구간」)
VOICE, MODEL = '1PdAOcPlPTz12RwMyFVp', 'eleven_v4'      # 영상 「음성」 — 강사 본인 복제 음성 가운데 지금 사는 계정에 있는 것(강의 README 「이 강의」)
READ_AS = {'Neo4j': '네오포제이'}      # 웹 VS Code의 큐만들기.py와 같은 소리(사용자 2026-11-30 「네오포제이로」) — 그대로 보내면 「제이」가 빠졌다(12-24 pb0501)
GAP_FIRST = 2.3
PAUSE = {'큐': 1.3, '구간': 2.3, '결과 뒤': 2.0, '잇기': 0.6}
SHAPE = {'밑줄': 'underline', '띠': 'band', '테두리': 'box'}
SHAPES = set(SHAPE.values())
TIMES = {'': 1, ' 둘': 2, ' 셋': 3}
ASKED = '〈대본 조작 칸의 입력 글〉'


def T(css, **k): return dict(css=css, **k)
def at(s): return [{'at': s}] if s else []
def P(t, s=None): return ['point', t, *at(s)]
def H(t, shape, s=None, keep=None): return ['point', {**t, 'hl': shape, **({'keep': keep} if keep else {})}, *at(s)]
def C(t, s=None): return ['click', t, *at(s)]
def TYPE(text, s=None): return ['type', text, *at(s)]
def SCROLL(t, s=None, **k): return ['scroll', {**t, **k}, *at(s)]      # top=창 위에서 대상 위끝까지 px, bottom=창 아래에서 대상 아래끝까지 px. 가장 안쪽의 굴러가는 칸을 굴린다
def W(t, secs=15): return ['wait', t, secs]
def LONG(t, secs): return ['wait', {**t, 'long': True}, secs]      # 서버 · AI가 일하는 자리 — 6초를 넘어도 리허설 실패가 아니다
def BOTH(css, *more, **k): return T(css, also=[{'css': c} for c in more], **k)


MENU = lambda m: T(f'#menuList summary[data-menu="{m}"]')      # 메뉴 묶음(접힌 채 시작한다 — 지금 화면이 든 묶음만 펴져 있다)
TAB = lambda t: T(f'#menuList a[data-tab="{t}"]')
HOME = T('#mainStages a.stat:nth-child(4) .stat-value')       # 포털 홈이 다 그려졌는지(3회차와 같다)

# 질문하기(ask.js): 스레드 = 내 질문 말풍선 → 누가 · 상태 알약 → (도는 동안) 실시간 상자 / (끝난 뒤) 답 → 근거 접기 → 처리 과정 접기(실시간 상자가 이 안으로 옮겨 간다)
TH = '[data-ask-thread]'
WHO = T(f'{TH} .ask-who')
WHO_TAG = lambda s=None: T(f'{TH} .ask-who .tag', **({'exact': s} if s else {}))
LOG = f'{TH} .lv-log'                                           # 실시간 상자의 줄 칸(liveStream.js agentWork → trace.js flat — max-height 320 · 안에서 굴러감)
TOOL = lambda name: T(f'{LOG} .tr-k-tool .tr-line > b', exact=name, nth=0, dy=-7)      # 도구 줄의 이름(plainWords.js toolName)
PLACEHOLDER = '에이전트가 자기 도구로 조회해 답할 수 있는 것을 묻습니다'
ANS = f'{TH} .ask-answer'
ANS_LI = lambda s: T(f'{ANS} li', contains=s, nth=0)
EVID_SUM = T(f'{TH} .ask-evidence > summary', anchor='left', dx=60)      # 「근거」 — 같은 줄 오른쪽 끝 개수 글에도 「근거」가 있어 구절로 잡지 못한다. 글 뒤 빈자리
PROC = f'{TH} .ask-process'
PROC_SUM = T(f'{PROC} > summary', phrase='처리 과정', anchor='after')
EVHEAD = lambda tool, **k: T(f'{TH} .ask-evid > li > div > p:first-child', contains=tool, nth=0, **k)      # 「<도구> — 실행 기록에서 확인됨」
EVHEAD0 = lambda **k: T(f'{TH} .ask-evid > li > div > p:first-child', nth=0, **k)                          # 맨 위 근거의 머리(어느 도구든)
EVSUM = lambda s: T(f'{TH} .ask-evid > li > div > p.muted', contains=s, nth=0)                     # 「에이전트 요약: …」 · 대조 줄
# 원인 후보 세 이름이 실제 조회 결과에 다 든 지식 그래프 조회 근거 하나(몇째인지는 답마다 다르다). 요약에까지 셋이 다 든 근거는 답 다섯 가운데 둘뿐이고, 결과에 다 든 근거는 다섯 모두에 있었다(12-24)
CAUSES3 = dict(css=f'{TH} .ask-evid > li', has='pre[data-lang="cypher"]', at='[data-ask-shape]', all=['쿨러 핀 오염', '주변 온도 상승', '팬 구동 불량'])
IN3 = lambda css, **k: T(css, within=CAUSES3, **k)
INSTR = f'{PROC} .lv-log .tr-k-start'                           # 「담당 배정」 줄과 그 안의 「에이전트에게 준 지시」 원문 접기(trace.js rowsOf task_started fold)
INSTR_TEXT = lambda **k: T(f'{INSTR} details.raw[open] pre', **k)
HIST_CUR = '[data-ask-history] .row[aria-current="true"]'

# 에이전트 · 스킬(agents.js): 왼쪽 목록 → 오른쪽 상세(머리 · 목표 → 스킬 / 도구 서버 → 맡은 단계 → 설정 접기 · 원문 접기)
AGL = '#view-agents .pane-side .rows'
AGD = '[data-ag-detail]'
AGROW = lambda n: T(f'{AGL} > .row', contains=n, nth=0, phrase=n, anchor='after')      # 두 줄 칸(이름 · 쓰는 것)이라 누르기만 한다 — 짚으면 화살표가 아랫줄 글을 덮는다
SRV = lambda n: T(f'{AGD} .pane-grid .row .row-title', exact=n)
SET_SUM = T(f'{AGD} .pane-fold > details.fold > summary', contains='역할 · 성격 · 모델 · 작업 규칙', phrase='설정', anchor='after')
RULE_H4 = T(f'{AGD} h4.ag-sub', exact='작업 규칙 전문')
RULES = f'{AGD} .pane-fold .longtext'                            # 작업 규칙 전문(it/process/procsvc/work_rules.py constitution → 마크다운)
RULE_LI = lambda s, **k: T(f'{RULES} li', contains=s, nth=0, **k)

# 결함 시뮬레이션(app.js labCardHtml · renderUnits · followFault)
U = '#units .unit[data-asset="HYD-01"]'
STATE = f'{U} [data-f="state"] .tag'
FACT = f'{U} [data-f="fact"]'                                   # 「유온 … ℃ · 쿨러 성능 … %」
RESTORE = f'{U} button[data-act="restore"]'
GO_CASE = f'{U} > footer .go'                                   # 카드 아래 고정 줄 「처리 건에서 보기」(그 설비에 열린 처리 건이 있을 때만)
RISE_B = T('#labFollow .lv-step[data-step="rise"] .line-text > b', exact='유온이 오르는 중')

# 처리 건(instances.js 머리 · 내가 할 일, caseRecord.js 진행 상황 · 옆 판)
CASE_NAME = T('#view-instances .case-title > span', contains='냉각 긴급 대응')
CASE_TAG = '#view-instances .case-title > .tag'
CASE = '#view-instances .case-progress'
STEP = lambda s: T(f'{CASE} .step-row .step-title', exact=s)
TURN = '#todoPanel section.turn'
FACTCELL = lambda s: T('#todoPanel .turn-facts > div', contains=s, nth=0)
LOGLINE = lambda s: T(f'dialog[open]:has([data-cr-sheet-close]) .line', contains=s, nth=0)      # 옆 판 「실행 기록」의 한 줄(굵은 제목 + 밑의 도구 서버 이름 — 끝난 단계라 다시 그려지지 않는다)
CR = 'dialog[open]:has([data-cr-sheet-close])'                  # 단계 옆 판(3회차와 같다). 보기 탭 [data-cr-tab] judge · log · task · data · io · raw
PROVC = lambda k, s, **o: T(f'{CR} table.cr-table tbody tr td:nth-child({k})', contains=s, nth=0, **o)      # 가져온 데이터 표의 k째 칸(1 값 · 2 읽은 값 · 3 어느 시스템 · 4 어떻게 — 4는 옆 판 폭을 넘어 오른쪽이 잘려 줄 전체에는 긋지 않는다)
EVH = T(f'{CR} h4.cr-h', contains='원인 후보와 증거')
EV = f'{CR} table.cr-table[data-causes]'          # 원인 후보와 증거 표(knowledgeHtml — 원인 · 점수 · 증거 · 잰 값 · 기준 · 판정. 원인 · 점수 칸은 그 원인의 첫 줄에만 있어 칸은 줄 끝에서 센다)
CE, VS = ['최근 30초 냉각 효율 평균'], ['최근 2분 팬 진동 평균', '미만']      # 쿨러 핀 오염의 증거 두 줄(글은 포털 고침 12-23 — 팬 구동 불량의 줄도 「최근 2분 팬 진동 평균」이라 기준 「미만」으로 가른다) — 줄 차례는 포털 쿼리가 정하지 않아 그래프를 다시 넣으면 바뀐다(12-19는 CE가 위, 12-22는 팬 진동이 위). 그래서 줄의 글로 고른다
EVC = lambda s, k: T(f'td:nth-last-child({k})', within=dict(css=f'{EV} tbody tr', at='td', all=s))      # 그 줄의 끝에서 k째 칸: 4 증거 · 3 잰 값 · 2 기준 · 1 판정
OK = lambda s: T('td:last-child .tag', exact='맞음', within=dict(css=f'{EV} tbody tr', at='td', all=s))
NO = lambda s: T('td:last-child .tag', exact='맞지 않음', within=dict(css=f'{EV} tbody tr', at='td', all=[s]))      # 빠진 후보의 판정(12-24 녹화본은 시간고침.py로 더했다)

OPS = {
 # ── 03. 1절 이번 시간에 할 일 — 포털 홈(학생 첫 화면)
 'pa0101': [W(HOME, 20)],
 'pa0102': [],
 # 2절 답할 수 있는 질문 — 질문하기를 열고, 보내고, 답이 끝날 때까지 이 구간에 든다
 'pa0104': [C(MENU('agents'), '‘AI 에이전트’를 눌러서'), C(TAB('ask'), '‘질문하기’를 눌러'), W(T('#askText'), 15),
            P(T('#askText', ph=PLACEHOLDER), '오른쪽 아래에 질문을 적는'), H(T('#askAgent'), 'box', '그 칸 왼쪽 아래를')],
 'pa0201': [C(T('#askText'), '먼저 이렇게 물어볼게요'), TYPE(ASKED)],
 'pa0202': [C(T('#askSend'), '오른쪽 아래 화살표를'), LONG(WHO_TAG('조회 중'), 90), LONG(T(f'{LOG} .tr-k-wait .tr-shimmer'), 60),
            P(T(f'{LOG} .tr-k-wait .tr-shimmer'), '‘다음 행동을 정하는 중’이라고')],
 # 화면을 먼저 올려 상자가 입력창에 가리지 않게 한다
 'pa0203': [LONG(TOOL('지식 그래프 구조 보기'), 60), SCROLL(WHO, '제 화면에서는', top=70),
            H(TOOL('지식 그래프 구조 보기'), 'underline', '‘지식 그래프 구조 보기’를'),
            LONG(TOOL('지식 그래프 조회'), 60), SCROLL(TOOL('지식 그래프 조회'), '조금 내려가면', top=360), H(TOOL('지식 그래프 조회'), 'underline', '‘지식 그래프 조회’가'),
            LONG(TOOL('센서 기록 조회'), 60), SCROLL(TOOL('센서 기록 조회'), '그 아래 ‘센서 기록 조회’는', top=420), H(TOOL('센서 기록 조회'), 'underline')],
 # 센서 기록을 부르기 바로 앞에 한 말을 짚는다(글은 답마다 달라 줄 머리만). 답이 73초 만에 오기도 해(12-24) 큐가 시작되자마자 긋고, 답이 말보다 먼저 뜨면 촬영도구/시간고침.py로 답이 뜬 화면을 말 뒤로 미룬다
 'pa0204': [H(T(f'{LOG} .tr-k-note .tr-line > b', exact='AI 에이전트의 말', before={'css': f'{LOG} .tr-k-tool .tr-line', 'contains': '센서 기록 조회'}), 'underline', '그런데 어떤 센서를'), LONG(WHO_TAG('답변 완료'), 240)],
 'pa0205': [P(WHO_TAG('답변 완료'), '‘답변 완료’라고 떴네요'), SCROLL(ANS_LI('쿨러 핀 오염'), '원인 후보가 세 가지', top=150),
            H(ANS_LI('쿨러 핀 오염'), 'box', '첫 번째인 쿨러 핀 오염만'),
            H(T(f'{ANS} li', re='지금 냉각 효율.*?(?=입니다)'), 'band', '바로 뒤에 1호기에서', keep=True),      # 12-24 16:56 답 — 값이 그 항목 안에 이어 적혀 있다(따로 아래에 모아 적는 답도 있다)
            H(T(f'{ANS} p, {ANS} li', re='[^.:]*경보 조건[^.]*(않|아니)[^.]*'), 'band', '아래에도 경보가 뜰 상황이')      # 답마다 표현이 다르다(「경보 조건에 해당하지 않습니다」 · 「경보 조건 전체가 성립하지 않습니다」 · 「경보 조건이 아니며」) — 맨 뒤 하나
           ],
 # 3절 정말 찾아보고 답했는지 — 근거(ask.js resultHtml) · 처리 과정(답이 끝난 뒤라 상자가 다시 그려지지 않는다)
 'pa0301': [SCROLL(EVID_SUM, '답 맨 아래까지 내려가면', top=330), P(EVID_SUM, '‘근거’와'), P(PROC_SUM, '‘처리 과정’이 있어요'),
            C(EVID_SUM, '‘근거’부터 펼쳐')],
 # 근거는 에이전트가 답에 적는 것이라 무엇을 어떤 차례로 들지가 실행마다 다르다(12-19 리허설: 구조 보기가 근거에 없었다) — 어느 답에도 있는 대상만 짚는다
 'pa0302': [SCROLL(EVHEAD0(), '맨 위에 있는 근거를', top=150), P(EVHEAD0()),      # 목록 앞에 에이전트의 긴 메모가 붙는 답이 있다 — 굴리지 않으면 첫 근거가 질문 칸 뒤로 숨는다(12-24 16:56 답)
            H(EVHEAD0(phrase='실행 기록에서 확인됨'), 'underline', '‘실행 기록에서 확인됨’이라고'),
            SCROLL(IN3('p:first-child', nth=0), '조금 내려가서', top=150), P(IN3('p:first-child', nth=0), '‘지식 그래프 조회’를'),
            H(IN3('p.muted', nth=0), 'band', '‘에이전트 요약’은'),
            C(IN3('details.raw > summary', contains='실제 조회 결과', phrase='실제 조회 결과', anchor='after'), '‘실제 조회 결과’를 펼쳐'),
            SCROLL(IN3('details.raw[open] [data-ask-shape]', nth=0), top=170),      # 표는 상자 안에서 위아래 · 옆으로 굴러간다. 옆으로 미는 것은 짚을 때 저절로 한다(map.mjs 화면 밖 대상)
            SCROLL(IN3('td', exact='주변 온도 상승', nth=0), '오른쪽으로 밀어', top=228), P(IN3('td', exact='주변 온도 상승', nth=0)),
            H(IN3('td', exact='주변 온도 상승', nth=0), 'underline', '주변 온도 상승이 있고'), H(IN3('td', exact='쿨러 핀 오염', nth=0), 'underline', '쿨러 핀 오염도 있네요', keep=True),
            H(IN3('td', exact='팬 구동 불량', nth=0), 'underline', '팬 구동 불량도 있죠')],
 # 이 줄은 답에 조회 결과에 없는 숫자가 있을 때만 뜬다 — 말을 따로 사 두고, 안 뜬 날은 이 큐를 빼고 찍는다(대본 ※)
 'pa0306': [SCROLL(EVSUM('조회 결과에서 찾지 못한'), '어떤 근거 아래에는', top=200),
            H(EVSUM('조회 결과에서 찾지 못한'), 'underline', '‘조회 결과에서 찾지 못한 수치·ID’라는')],
 'pa0307': [C(IN3('details.raw > summary', contains='쿼리', phrase='쿼리', anchor='after'), '‘쿼리’도 펼쳐'), H(IN3('pre[data-lang="cypher"]'), 'box', '온톨로지에 정해 둔 이름을')],
 'pa0304': [C(EVID_SUM, '‘근거’를 접고'), C(PROC_SUM, '‘처리 과정’을 펼쳐'), SCROLL(PROC_SUM, '이게 실행 기록이에요', top=90),
            H(T(f'{PROC} .lv-log .tr-k-tool .tr-line', contains='지식 그래프 구조 보기', nth=0), 'band', '맨 처음에 스키마부터')],
 # 상자를 맨 위로(top 400 — 맨 윗줄이라 굴림 끝에서 멈춘다) 올린 뒤 지시 원문을 편다. 글은 ask_agent_v1.json의 instruction 앞부분
 'pa0305': [SCROLL(T(INSTR), '‘처리 과정’ 맨 위로', top=400),
            C(T(f'{INSTR} details.raw > summary', contains='에이전트에게 준 지시', phrase='에이전트에게 준 지시', anchor='after'), '‘에이전트에게 준 지시’를 펼쳐'),
            H(INSTR_TEXT(phrase='노드 이름을 추측하지 말고 메타데이터를 먼저 읽으세요'), 'underline', '노드 이름을 추측하지 말고')],
 # 4절 답이 없는 질문 — 보내고 답이 끝날 때까지 이 구간에 든다
 'pa0401': [C(T('#askText'), '질문을 적는 칸에 이렇게'), TYPE(ASKED, '‘1호기 쿨러 팬 모터를'), C(T('#askSend'), '이 에이전트가 볼 수 있는'),
            LONG(T(LOG), 60), LONG(TOOL('지식 그래프 구조 보기'), 90)],      # 첫 도구 줄이 뜬 다음에 pa0402의 말이 시작된다
 'pa0402': [SCROLL(WHO, '답을 기다리면서', top=70, ifLong=True), H(TOOL('지식 그래프 구조 보기'), 'underline', '‘지식 그래프 구조 보기’로'),
            LONG(TOOL('업무 자료 목록 보기'), 60), H(TOOL('업무 자료 목록 보기'), 'underline', '‘업무 자료 목록 보기’도'),
            LONG(WHO_TAG('답변 완료'), 240)],
 # 왼쪽 꼬리표는 「답변 완료」보다 몇 초 늦게 바뀐다
 'pa0403': [LONG(T(f'{HIST_CUR} .tag', exact='답할 수 없음'), 30), P(T(f'{HIST_CUR} .row-title'), '왼쪽 ‘지난 질문’에서'), H(T(f'{HIST_CUR} .tag', exact='답할 수 없음'), 'box', '‘답할 수 없음’이라고 나왔죠'),
            H(T(f'{TH} .ask-a .alert section'), 'box', '오른쪽 답을 보면')],      # 이유 글은 답마다 세부가 달라(12-19 리허설) 글 전체를 짚는다
 'pa0404': [H(WHO_TAG('답변 완료'), 'box', '‘답변 완료’라고 돼'), P(T(f'{TH} .ask-a .alert'), '어디까지 찾아봤고 뭐가')],
 # 5절 에이전트 · 스킬 — 인공지능 에이전트의 도구 서버 · 작업 규칙
 'pa0501': [C(TAB('agents'), '‘에이전트 · 스킬’을 누르고'), W(T(f'{AGL} > .row'), 15),
            C(AGROW('인공지능 에이전트'), '‘인공지능 에이전트’를 눌러'), W(T(f'{AGD} .pane-title h2', contains='인공지능 에이전트'), 15)],
 'pa0502': [P(T(f'{AGD} .pane-grid .row .tag', exact='연결됨', nth=0), '‘연결됨’이라고 적힌'),
            H(SRV('지식 그래프'), 'underline', '‘지식 그래프’에,'), H(SRV('업무 자료 (생산 · 구매 · 정비)'), 'underline', '‘업무 자료’에 들어'),
            H(SRV('판단 서비스'), 'underline', '‘판단 서비스’에 있고요'), P(T(f'{AGD} .pane-grid .panel-sec h3', contains='도구 서버'), '이렇게 붙여 준 도구만')],
 # 작업 규칙 전문은 접힌 긴 글이라 [전체 보기] 단추로 편다
 'pa0503': [C(SET_SUM, '‘설정’을 펼쳐 주세요'), SCROLL(RULE_H4, '아까 본 건 질문에', top=150), P(RULE_H4, '‘작업 규칙 전문’은'),
            C(T(f'{AGD} .pane-fold [data-longtext-toggle]', nth=0), '가운데 동그란 단추를'),
            SCROLL(RULE_LI('추측 대신 도구로 확인'), '끝까지 펼쳐 볼게요', top=300),
            H(RULE_LI('추측 대신 도구로 확인', phrase='추측 대신 도구로 확인하세요'), 'underline', '추측하지 말고 도구로'),
            H(RULE_LI('모르면 모른다고', phrase='모르면 모른다고 결과에 적으세요'), 'underline', '모르면 모른다고 적으라고', keep=True)],
 'pa0504': [SCROLL(RULE_LI('설비 명령(PLC 쓰기)'), '맨 아래까지 내려가면', top=300),
            H(RULE_LI('설비 명령(PLC 쓰기)', phrase='설비 명령(PLC 쓰기), 업무 시스템 조치 실행, 사람 대신 승인'), 'band', '‘설비 명령’으로 시작하는')],
 # 6절 묶기 — 말만
 'pa0601': [],
 'pa0602': [],

 # ── 05. 1절 이번 시간에 할 일 — 포털 홈(학생 첫 화면)
 'pb0101': [W(HOME, 20)],
 'pb0102': [],
 'pb0103': [],
 # 2 · 3절(한 구간) 쿨러 열화 주입 → 경보 → 처리 건 → AI 판단이 끝나 승인 카드가 뜰 때까지
 'pb0201': [C(MENU('plant'), '‘유압 설비’를 펼치고'), C(TAB('scenario'), '‘결함 시뮬레이션’을 눌러'), W(T(U), 15),
            H(T(U), 'box', '맨 왼쪽이 1호기예요'), H(T(FACT), 'underline', '지금은 쿨러 성능이'),
            P(T(f'{U} button[data-act="degrade"]', anchor='center', dx=80), '검은색 ‘쿨러 열화 주입’을'), C(T(f'{U} button[data-act="degrade"]'), '같이 볼게요. 눌러')],
 # 따라가기 줄은 1초마다 다시 그려진다(liveStream.js steps draw) — 강조는 다시 그려지지 않는 #labFollow에 구절로 잰다
 'pb0202': [H(T(FACT), 'band', '쿨러 성능은 떨어지고'), W(T('#labFollowPanel'), 15), SCROLL(T('#labFollowPanel'), '그 아래 작은 글씨를', top=420), W(RISE_B, 15),
            W(T('#labFollow', contains='냉각 효율'), 15),      # 「유온이 오르는 중」보다 조금 늦게 붙는다(12-19 리허설 — 말 없이 돌면 그 틈에 멈췄다)
            P(T('#labFollow', phrase='냉각 효율'), '냉각 효율도 따로'), H(T('#labFollow', phrase='냉각 효율'), 'underline', '냉각 효율은 1호기에서'),      # 말이 나오고 3초쯤 뒤 1호기 카드에 안내 두 줄이 붙으며 이 줄이 밀려 내려간다 — 밀린 뒤에 긋는다
            H(T(STATE), 'box', '1호기 이름 옆에 있는'), LONG(T(STATE, exact='경보 발생'), 180)],
 'pb0203': [H(T(STATE, exact='경보 발생'), 'box', '‘경보 발생’으로 바뀌었네요'), LONG(T(GO_CASE), 60), P(T(GO_CASE), '‘처리 건에서 보기’가'), C(T(GO_CASE), '생겼죠. 눌러'),
            LONG(CASE_NAME, 30), P(CASE_NAME, '‘냉각 긴급 대응’이라는'),
            LONG(T(CASE_TAG, exact='AI 판단 중'), 20), H(T(CASE_TAG, exact='AI 판단 중'), 'box', '제목 옆을 보세요')],
 'pb0301': [P(T(f'{CASE} > header h3', exact='진행 상황'), '오른쪽 ‘진행 상황’을'), P(STEP('센서 경보로 시작'), '‘센서 경보로 시작’ 아래에'),
            H(T(f'{CASE} .step-sub', contains='경보 규칙에 걸려', nth=0), 'band', '냉각 효율과 유온이'),
            P(STEP('원인 진단 · 냉각 조치 제안'), '‘원인 진단 · 냉각 조치 제안’은'),
            H(T(f'{CASE} [data-cr-steps] > .step', contains='원인 진단 · 냉각 조치 제안', nth=0, phrase='냉각 긴급 대응 에이전트'), 'underline', '‘냉각 긴급 대응 에이전트’가'),
            LONG(T('#todoPanel .turn h3', contains='승인할까요?'), 180)],      # 이 큐 끝에서 카드를 기다린다 — 다음 말(「카드가 떴네요」)이 카드보다 앞서지 않게
 # 흘러나오는 줄은 AI 단계가 끝나면 사라진다 — 옆 판 「실행 기록」(늘 남음)에서 읽는다. 판단이 도는 동안에는 그 줄을 눌러도 옆 판에 「판단」 탭이 없었다(12-19 리허설)
 'pb0302': [P(T('#todoPanel .turn h3', contains='승인할까요?'), '카드가 떴네요'),
            C(T(f'{CASE} .step-row', contains='원인 진단 · 냉각 조치 제안', nth=0, phrase='원인 진단 · 냉각 조치 제안', anchor='after'), '‘원인 진단 · 냉각 조치 제안’ 줄을'),
            W(T(f'{CR} [data-cr-tab="log"]'), 15), C(T(f'{CR} [data-cr-tab="log"]'), '‘실행 기록’을 눌러'),
            LONG(LOGLINE('원인 진단을 마쳤습니다'), 60), H(LOGLINE('원인 진단을 마쳤습니다'), 'band', '‘원인 진단’은 우리가'),
            LONG(LOGLINE('대안 평가'), 60), H(LOGLINE('대안 평가'), 'band', '‘대안 평가’는 우리가')],
 # 두 조회 줄은 LLM이 그때그때 부른 것이라 없는 날이 있다(대본 — 여러분 화면에는 없을 수도) — 없으면 이 큐에서 멈추니 말을 그날 기록에 맞춘다
 'pb0305': [H(LOGLINE('생산 주문 조회를 마쳤습니다'), 'band', '‘생산 주문 조회’와'), H(LOGLINE('정비 시간 계획 조회를 마쳤습니다'), 'band', '‘정비 시간 계획 조회’가', keep=True),
            H(LOGLINE('판단 제출을 마쳤습니다'), 'band', '그다음 ‘판단 제출’에서')],
 'pb0303': [H(LOGLINE('원인 진단을 마쳤습니다'), 'box', '‘원인 진단’과 ‘대안 평가’'), H(LOGLINE('대안 평가'), 'box', '‘판단 서비스’라고 작게', keep=True)],
 'pb0304': [C(T(f'{CR} [data-cr-sheet-close]'), '오른쪽 창을 닫고'), SCROLL(T(TURN), top=90), P(T(TURN), '‘내가 할 일’ 카드를'), H(T('#todoPanel .turn h3'), 'underline', '‘팬 최대 운전을 승인할까요?’'),
            P(T('#todoPanel button', contains='다른 안 고르기', nth=0, anchor='center', dy=30), '‘다른 안 고르기’에서'),
            P(T('#tdGo', anchor='center', dy=30), '아직 승인은 누르지')],      # 단추 바로 밑 빈자리 — 단추에 올리면 누르기 직전처럼 보인다
 # 4절 값을 어디서 읽어 왔나 — 옆 판 「판단」 → 「데이터 · 지식」의 가져온 데이터
 'pb0401': [C(T(f'{CASE} .step-row', contains='원인 진단 · 냉각 조치 제안', nth=0, phrase='원인 진단 · 냉각 조치 제안', anchor='after'), '‘원인 진단 · 냉각 조치 제안’ 줄을'),
            W(T(f'{CR} [data-cr-tab="judge"]'), 15), P(T(f'{CR} [data-cr-tab="judge"]'), '이번에는 ‘판단’이'),
            H(T(f'{CR} .cr-judge .result-main'), 'band', '원인을 쿨러 핀 오염으로'),
            C(T(f'{CR} [data-cr-tab="data"]'), '‘데이터 · 지식’을 눌러'), W(T(f'{CR} h4.cr-h', contains='가져온 데이터'), 15)],
 'pb0402': [P(T(f'{CR} h4.cr-h', contains='가져온 데이터'), '맨 위에 ‘가져온 데이터’가'),
            H(PROVC(1, '긴급 오더 남은 시간'), 'band', '‘긴급 오더 남은 시간’은'), H(PROVC(3, '생산 관리'), 'underline', '‘생산 관리’에서', keep=1),
            H(PROVC(1, 'PLC 운전 모드'), 'band', '‘PLC 운전 모드’는'), H(PROVC(3, '설비 제어'), 'underline', '‘설비 제어’에서', keep=1),
            P(T(f'{CR} table.cr-table tbody tr', contains='PLC 운전 모드', nth=0, phrase='원격 자동'), '값이 ‘원격 자동’이죠')],
 # 5절 원인 후보와 증거 — 냉각 효율 줄을 왼쪽부터(띠는 남기고 칸마다 밑줄을 바꾼다)
 'pb0501': [SCROLL(EVH, '조금 아래로 내려가면', top=140), P(EVH, '‘원인 후보와 증거’ 표에서'),
            W(EVC(CE, 1), 5), W(EVC(VS, 1), 5),
            H(EVC(CE, 4), 'band', '냉각 효율 줄을 왼쪽부터'),
            H(EVC(CE, 3), 'underline', '‘잰 값’ 칸에 숫자가', keep=1), H(EVC(CE, 2), 'underline', '바로 옆 ‘기준’ 칸에는', keep=1),
            H({**EVH, 'phrase': '센서 기록에서 잰 값'}, 'underline', '표 제목에도', keep=1)],
 'pb0502': [H(OK(CE), 'box', '‘맞음’이라고 돼'), P(EVC(VS, 4), '바로 아래 팬 진동도'), H(OK(VS), 'box', '‘맞음’이네요'),
            H(OK(CE), 'box', '두 가지가 다 맞으니까', keep=True),
            H(NO('팬 구동 불량'), 'box', '팬이 정상이니까'), H(NO('주변 온도 상승'), 'box', '주변 온도는 기준보다')],
 # 6절 질문 3 — 보내고 답이 끝날 때까지 기다린 뒤 pb0602가 읽는다
 'pb0601': [C(T(f'{CR} [data-cr-sheet-close]'), '오른쪽 창을 닫고'), C(MENU('agents'), '‘AI 에이전트’를 펼쳐서'), C(TAB('ask'), '‘질문하기’를 눌러'),
            W(T('#askText'), 15), C(T('#askText'), '질문 칸에 이렇게'), TYPE(ASKED, '‘1호기 냉각 효율의'), C(T('#askSend'), '언제 잰 거야'),
            LONG(WHO_TAG('답변 완료'), 240)],
 'pb0602': [P(WHO_TAG('답변 완료'), '답이 왔네요'), H(T(f'{ANS} > :first-child', re=r'20\d\d-\d\d-\d\d[T ][\d:.]+( ?UTC)?(\([^)]*\))?'), 'band', '첫 번째 줄에 나온'),
            H(T(f'{TH} .ask-q > .muted'), 'underline', '위에 질문을 보낸', keep=True), P(EVID_SUM, '아래에 있는 ‘근거’를')],      # 답의 시각 표기 · 덧붙인 말은 답마다 다르다(12-19) — 첫 줄과 보낸 시각만 짚는다
 # 7절 사람이 정할 일 — 승인 카드 다시 보기
 'pb0701': [C(TAB('instances'), '‘처리 건’을 눌러서'), C(T('#instList .row', contains='냉각 긴급 대응', nth=0, phrase='냉각 긴급 대응', anchor='after'), '‘냉각 긴급 대응’으로'),
            W(T('#todoPanel .turn h3', contains='승인할까요?'), 15), P(T('#todoPanel .turn h3'), '카드를 보세요'), H(FACTCELL('예측'), 'box', '제 화면에선 유온이')],
 'pb0703': [H(T('#todoPanel .turn-head p', contains='승인하면 쿨러 팬 속도를', nth=0), 'band', '승인을 누르면 되고')],
 # 8절 되돌리고 묶기 — 쿨러 복구(누르면 열화로 열린 처리 건이 스스로 닫힌다)
 'pb0801': [C(MENU('plant'), '‘유압 설비’를 펼치고'), C(TAB('scenario'), '‘결함 시뮬레이션’으로 들어가세요'), W(T(U), 15),
            C(T(RESTORE), '‘쿨러 복구’를 눌러'), W(T('#scenarioMsg', contains='쿨러 복구'), 15),
            W(T('#labGuide-HYD-01', re='되돌리는 중|아직 꺼지지'), 15),      # 단추 밑 안내 두 줄이 붙으며 카드가 길어져 아래 글이 밀린다 — 붙은 다음에 긋는다. 1호기가 「운전 중」으로 돌아오면 사라진다
            H(T('#scenarioMsg', contains='처리 건에도 기록했습니다'), 'underline', '아까 열린 처리 건에')],
 'pb0802': [],
 'pb0803': [],
}

# 쉼: 그 큐의 말이 끝난 뒤 다음 큐까지(위 머리말). 한 문맥으로 이어지면 잇기, 결과가 막 뜬 뒤면 결과 뒤, 절이 바뀌면 구간
AFTER = {
 'pa0101': '큐', 'pa0102': '구간', 'pa0104': '큐',
 'pa0201': '큐', 'pa0202': '결과 뒤', 'pa0203': '큐', 'pa0204': '결과 뒤', 'pa0205': '구간',
 'pa0301': '결과 뒤', 'pa0302': '큐', 'pa0306': '큐', 'pa0307': '큐', 'pa0304': '큐', 'pa0305': '구간',
 'pa0401': '큐', 'pa0402': '결과 뒤', 'pa0403': '큐', 'pa0404': '구간',
 'pa0501': '결과 뒤', 'pa0502': '큐', 'pa0503': '큐', 'pa0504': '구간',
 'pa0601': '큐',
 'pb0101': '큐', 'pb0102': '큐', 'pb0103': '구간',
 'pb0201': '결과 뒤', 'pb0202': '결과 뒤', 'pb0203': '구간',
 'pb0301': '큐', 'pb0302': '큐', 'pb0305': '큐', 'pb0303': '큐', 'pb0304': '구간',
 'pb0401': '결과 뒤', 'pb0402': '구간',
 'pb0501': '잇기', 'pb0502': '구간',
 'pb0601': '결과 뒤', 'pb0602': '구간',
 'pb0701': '큐', 'pb0703': '구간',
 'pb0801': '구간', 'pb0802': '큐',
}


def rows(md, head):
    """대본 본문(# 촬영 본문 끝 앞)의 절과 큐 줄 → [(절 번호, 절 이름, 큐 id, 발화, 조작 칸)]. 조작 칸은 비어 있을 수 있다."""
    body, out, sec, name = md.split('# 촬영 본문 끝', 1)[0], [], 0, ''
    for line in body.splitlines():
        if line.startswith('## '):
            sec, name = sec + 1, line[3:].strip()
            continue
        m = re.match(rf'\| ({head}\d{{4}}) \| (.+?) \| (.*?) ?\|$', line)
        if m:
            out.append((sec, name, m.group(1), m.group(2).strip(), m.group(3).strip()))
    return out


def marks(note):
    """조작 칸의 모양 표시 → Counter(모양: 수). 「(밑줄)」 · 「(띠 — …)」은 하나, 「(띠 둘)」 · 「(… 띠 둘)」은 둘, 「(띠 셋 — …)」은 셋."""
    want = Counter()
    for shape, n in re.findall(r'[(\s](밑줄|띠|테두리)( 둘| 셋)?(?:\)| — )', note):
        want[SHAPE[shape]] += TIMES[n]
    return want


def build(md, script, head, join):
    rs, cues = rows(md, head), []
    ids = [r[2] for r in rs]
    if not ids:
        sys.exit(f'{script}: 큐 줄(| {head}NNNN | 발화 | 조작 |)이 없다')
    if len(set(ids)) != len(ids):
        sys.exit(f'{script}: 대본에 같은 큐 id가 두 번 — {sorted(i for i, n in Counter(ids).items() if n > 1)}')
    if set(ids) - set(OPS):
        sys.exit(f'{script}: 조작 표(OPS)에 없는 대본 큐 — {[i for i in ids if i not in OPS]}')
    missing = [i for i in ids[:-1] if i not in AFTER]
    if missing:
        sys.exit(f'{script}: 쉼 표(AFTER)에 없는 큐 — {missing}')
    if ids[-1] in AFTER:
        sys.exit(f'{ids[-1]}: 편의 마지막 큐에는 쉼(AFTER)을 두지 않는다')
    bad = {i: AFTER[i] for i in ids if i in AFTER and AFTER[i] not in PAUSE}
    if bad:
        sys.exit(f'{script}: 모르는 쉼 {bad} — {" · ".join(PAUSE)}')
    title = re.match(r'# \[실습\] (.+?) · \d+분', md)
    if not title:
        sys.exit(f'{script}: 첫 줄 「# [실습] <제목> · N분」을 읽지 못했다')
    secs = sorted({r[0] for r in rs})
    seg_of, n = {}, 0
    for s in secs:
        if s in join:
            if join[s] not in seg_of:
                sys.exit(f'{script}: {s}절을 묶을 앞 절 {join[s]}이 대본에 없거나 뒤에 있다 — {join}')
            seg_of[s] = seg_of[join[s]]
        else:
            n += 1
            seg_of[s] = n
    gap, cut = GAP_FIRST, 0
    for k, (sec, name, cid, text, note) in enumerate(rs):
        cut += cid in CUT
        if re.search(r'쉼\s*:', note):
            sys.exit(f'{cid}: 대본 조작 칸에 「쉼:」이 있다 — 쉼은 이 생성기의 AFTER 표 한 곳이 갖는다')
        ops, last = [list(o) for o in OPS[cid]], -1.0
        for o in ops:
            if o[0] == 'type' and o[1] == ASKED:
                q = re.findall(r'입력창에 「(.+?)」를 넣', note)
                if len(q) != 1:
                    sys.exit(f'{cid}: 조작 칸에 「입력창에 「…」를 넣」이 {len(q)}번 — 넣을 질문을 읽지 못했다')
                o[1] = q[0]
            v = o[-1]
            if isinstance(v, dict) and 'at' in v:
                hits = text.count(v['at'])
                if hits != 1:
                    sys.exit(f'{cid}: 시점 구절 「{v["at"]}」이 발화에 {hits}번(한 번이어야 한다)')
                f = text.index(v['at']) / len(text)
                if f < last:
                    sys.exit(f'{cid}: 조작 시점이 거꾸로 — 「{v["at"]}」')
                last = f
            if o[0] == 'point' and isinstance(o[1], dict) and o[1].get('hl') and o[1]['hl'] not in SHAPES:
                sys.exit(f'{cid}: 모르는 강조 모양 「{o[1]["hl"]}」')
        want = marks(note)
        got = Counter(o[1]['hl'] for o in ops if o[0] == 'point' and o[1].get('hl'))
        if want and want != got:
            sys.exit(f'{cid}: 조작 칸의 모양 표시 {dict(want)} ≠ 조작 표의 hl {dict(got)}')
        cues.append({'id': cid, 'segment': seg_of[sec] + cut, 'section': name, 'text': text, 'gap': gap, 'ops': ops})
        gap = PAUSE[AFTER[cid]] if cid in AFTER else None
    return title.group(1), cues


def dump(doc, path):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')


def main():
    made = []
    for script, head, out, join in PARTS:
        title, cues = build((SRC / f'{script}.md').read_text(encoding='utf-8'), script, head, join)
        made.append((script, out, title, cues))
    ids = [c['id'] for *_, cues in made for c in cues]
    if set(OPS) - set(ids):
        sys.exit(f'두 대본에 없는 큐의 조작: {sorted(set(OPS) - set(ids))}')
    if set(AFTER) - set(ids):
        sys.exit(f'두 대본에 없는 큐의 쉼: {sorted(set(AFTER) - set(ids))}')
    if PICK:
        a, z = PICK[0].split('-')
        for script, out, title, cues in made:
            order = [c['id'] for c in cues]
            if a in order and z in order and order.index(a) <= order.index(z):
                part = cues[order.index(a):order.index(z) + 1]
                dump({'voice_id': VOICE, 'model_id': MODEL, 'read_as': READ_AS, 'note': f'{out}의 {PICK[0]} 사본(--고르기)', 'cues': part}, PICK[1])
                print(f'{PICK[0]}: 큐 {len(part)} · 구간 {sorted({c["segment"] for c in part})} · 글자 {sum(len(c["text"]) for c in part)} → {PICK[1]}')
                return
        sys.exit(f'--고르기 범위가 한 편의 큐 차례에 없다: {PICK[0]}')
    hl = lambda cs: sum(1 for c in cs for o in c['ops'] if o[0] == 'point' and o[1].get('hl'))
    for script, out, title, cues in made:
        dump({'voice_id': VOICE, 'model_id': MODEL, 'read_as': READ_AS,
              'note': f'통합반 5회차 실습 {title}. {script}.md에서 {Path(__file__).name}로 만든다 — 손으로 고치지 않는다. '
                      '모듈 segs/agent05p.mjs → segs/map.mjs. gap은 앞 말이 끝나고 이 말을 시작할 때까지의 초(생성기의 AFTER 표).',
              'cues': cues}, HERE / out)
        by = {}
        for c in cues:
            by.setdefault(c['segment'], []).append(c)
        for n, cs in by.items():
            names = ' + '.join(dict.fromkeys(c['section'] for c in cs))
            print(f'구간 {n} {names}: 큐 {len(cs)} · 조작 {sum(len(c["ops"]) for c in cs)} · 강조 {hl(cs)} · 글자 {sum(len(c["text"]) for c in cs)}')
        print(f'{out}: 큐 {len(cues)} · 구간 {len(by)} · 강조 {hl(cues)} · 글자 {sum(len(c["text"]) for c in cues)}')


if __name__ == '__main__':
    main()
