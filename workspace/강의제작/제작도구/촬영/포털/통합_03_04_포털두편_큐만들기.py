# 통합반 3회차 포털 실습 두 편 — 04-1 「SOP와 판단 규칙 들여다보기」 · 04-2 「성과 견주기 들여다보기」의 큐 JSON을 대본에서 만든다. 손으로 고치지 않는다.
#   <py> 통합_03_04_포털두편_큐만들기.py [<대본 폴더>]  → 같은 폴더의 통합_03_04_1_SOP와판단규칙_큐.json · 통합_03_04_2_성과견주기_큐.json
#   <py> 통합_03_04_포털두편_큐만들기.py --고르기 <처음 큐>-<끝 큐> <출력.json> [<대본 폴더>]  → 그 범위(대본 표의 차례 기준)의 큐만 담은 사본(git 밖에 둔다)
#   대본 폴더를 주지 않으면 정본 자리(workspace/강의제작/산출물/통합반/실습/03회차/대본)를 읽는다. 조작 표(OPS)는 두 편이 함께 쓰고, 큐 id가 편을 가른다.
# 옛 한 편 판(통합_03_04_조치결과비교_큐만들기.py · 큐 t0101~)과 그 영상 · 가이드 사진 도구는 이 두 편이 나간 뒤 지웠다(2026-12-18, git 이력). 이 판의 큐 id는 pj로 시작한다.
# 대본 「## 절」 하나가 구간 하나이고, 표의 한 줄(| pjNNNN | 발화 | 조작 |)이 큐 하나다. 큐의 차례는 표의 차례다. 글은 발화 칸 그대로다.
# 쉼(gap, 초): 조작 칸의 「쉼: 큐 1.3 · 구간 2.3 · 결과 뒤 2.0 · 잇기 0.6」은 그 큐의 말이 끝난 뒤 다음 큐를 시작할 때까지의 쉼이다.
#   map.mjs의 gap은 「이 큐 앞 쉼」이므로, 큐의 gap에는 바로 앞 큐의 조작 칸 값을 넣는다. 첫 큐는 2.3이고, 「쉼:」이 없어도 되는 큐는 마지막 큐 하나뿐이다.
# 조작은 아래 표(OPS, 큐 id → 촬영도구/segs/map.mjs 조작 [조작, 대상, 시점])다. 시점은 {'at': '발화 속 구절'}이거나 생략(앞 조작이 끝나면 바로).
# 강조: 조작 칸에서 짚는 대상 뒤의 (밑줄) · (띠) · (테두리)마다 그 짚기 대상에 hl(underline · band · box)을 준다. 「(띠 둘)」 · 「(띠 셋 — …)」은 그 수만큼.
#   keep은 앞 강조를 지우지 않고 함께 두는 자리다(조작 칸의 「함께 둔다」 — True는 모두, 1은 먼저 뜬 하나만 남긴다).
# 멈춘다(큐 id를 대며): 대본의 큐에 조작 표가 없을 때, 조작 표에 대본에 없는 큐가 있을 때, 시점 구절이 발화에 없거나 차례가 거꾸로일 때,
#   조작 칸의 모양 표시 수 · 모양과 그 큐의 hl 수 · 모양이 다를 때, 「쉼:」을 읽지 못할 때.
# 승인 카드의 「AI 판단」 줄은 `#todoPanel [data-ai-slot]` 칸의 `<p><b>AI 판단</b> …`(instances.js fillAi)이라 그 칸 안의 p로 짚는다(녹화 도구의 선택자는 `:has(> …)`를 받지 않는다). 그 칸은 진행 상황이 그려진 뒤에 채워져, 승인 카드가 뜬 뒤 그 줄을 따로 기다린다 — 12-11부터 처리 건 화면 맨 위 설명 글에도 「AI 판단」이 들어가, `p`만 주면 그 설명 글이 먼저 잡혀 2026-12-17 녹화 두 편(pj0104 · pj0903)의 띠 · 커서가 설명 글로 갔다(녹화 기록을 고쳐 다시 합성함).
# 대상은 main 894ba38f9의 포털 코드(instances.js · caseRecord.js · hitl.js · enterprise.js · whatif.js · kpi.js · app.js)와 2026-12-10 떠 있던 포털 화면에서 찾았다.
#   녹화 모듈은 촬영도구/segs/act04p.mjs(→ map.mjs). 선택자(조치 방법 · 규칙 판단 · 조건별 손익 · 성과 지표)는 옛 한 편 판 생성기에서 가져왔다.
# 녹화 전에 사람이 볼 것(되돌릴 수 없는 상태라 큐가 잡지 않는다): 처리 건 0건(학생 첫 화면), 조치 방법 목록에 「이동식 송풍기 임시 냉각」이 없음, 1호기 운전 중.
#   시험 목표(pj0702)는 실제값보다 낮아야 「미달 → 달성」이 되므로 1을 넣는다(사진 판은 2 — 그때 실제값 2.54 ℃).
import json, re, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
ARGS = sys.argv[1:]
PICK = ARGS[1:3] if ARGS[:1] == ['--고르기'] else None
REST = ARGS[3:] if PICK else ARGS
SRC = Path(REST[0]) if REST else ROOT / 'workspace/강의제작/산출물/통합반/실습/03회차/대본'
PARTS = [('04_1_실습_SOP와판단규칙들여다보기', '통합_03_04_1_SOP와판단규칙_큐.json', '포털에서 SOP와 판단 규칙 들여다보기'),
         ('04_2_실습_성과견주기들여다보기', '통합_03_04_2_성과견주기_큐.json', '포털에서 성과 견주기 들여다보기')]
VOICE, MODEL = '1PdAOcPlPTz12RwMyFVp', 'eleven_v4'      # 영상 「음성」 — 강사 본인 복제 음성 둘 가운데 지금 사는 계정에 있는 것(강의 README 「이 강의」)
GAP_FIRST = 2.3
SHAPE = {'밑줄': 'underline', '띠': 'band', '테두리': 'box'}
TIMES = {'': 1, ' 둘': 2, ' 셋': 3}


def T(css, **k): return dict(css=css, **k)
def at(s): return [{'at': s}] if s else []
def P(t, s=None): return ['point', t, *at(s)]
def H(t, shape, s=None, keep=None): return ['point', {**t, 'hl': shape, **({'keep': keep} if keep else {})}, *at(s)]
def C(t, s=None): return ['click', t, *at(s)]
def SEL(t, label, s=None): return ['select', t, label, *at(s)]
def TYPE(text, s=None): return ['type', text, *at(s)]
def KEY(k, s=None): return ['key', k, *at(s)]
def CLEAR(): return ['clear']
def SCROLL(t, s=None, **k): return ['scroll', {**t, **k}, *at(s)]      # top=창 위에서 대상 위끝까지 px, bottom=창 아래에서 대상 아래끝까지 px
def W(t, secs=15): return ['wait', t, secs]
def LONG(t, secs): return ['wait', {**t, 'long': True}, secs]      # 서버 · AI가 일하는 자리 — 6초를 넘어도 리허설 실패가 아니다
def TEXT(css, **k): return T(css, also=[], text=True, **k)
def BOTH(css, *more, **k): return T(css, also=[{'css': c} for c in more], **k)


MID = dict(anchor='margin')
MENU = lambda m: T(f'#menuList summary[data-menu="{m}"]')
TAB = lambda t: T(f'#menuList a[data-tab="{t}"]')

# 1절. 결함 시뮬레이션(app.js renderUnits · followFault)과 처리 건(instances.js todoCard · caseRecord.js 옆 판)
U = '#units .unit[data-asset="HYD-01"]'
FOLLOW = '#labFollow'
INST = '#view-instances'
CR = 'dialog[open]:has([data-cr-sheet-close])'      # 처리 건 단계 옆 판(「판단」 보기)
REASON = '판단 근거를 살펴보려고 설비를 경보 상태로 둡니다.'
REASON2 = '순위와 성과 지표를 살펴보려고 설비를 경보 상태로 둡니다.'

# 2 · 3절. 조치 방법(hitl.js renderSkillList · renderSkillDetail · 새 조치 방법 폼)
SL, SK = '#skillList', '#skillDetail'
SROW = lambda i: f'{SL} .row[data-skill="skill:{i}"]'
FAN, FIN, CAB = 'sop-cool-11', 'sop-cool-14', 'sop-cool-15'
TOAST_DEL = T('#toaster .toast', contains='함께 지웠습니다', nth=0, anchor='left')   # 지운 뒤 알림(ui.js UI.toast · 8초) — 창 오른쪽 끝에 붙어 있어 기준점을 왼쪽에 둔다(뒤에 두면 창 밖)
OPENED = lambda name: LONG(T(f'{SK} .pane-title h2', contains=name), 30)   # 저장 뒤 상세가 열림 — 막 띄운 스택은 첫 그래프 쓰기가 10초를 넘기도 한다(12-17 리허설)
STEPS = f'{SK} ol.sk-steps'
STEP = lambda n, **k: T(f'{STEPS} li:nth-child({n})', **k)
SM = dict(anchor='margin', dx=-18)
KV1 = f'{SK} .panel-sec:not(.pane-fold) > dl.kv'
KV1ROW = lambda name: T(f'{KV1} dt', exact=name, also=['next'], text=True)
KFOLD = f'{SK} .pane-fold details.fold:not([data-skill-edit])'      # 접힌 「연결된 지식」(직접 더한 조치 방법에는 고치기 접기가 하나 더 있다)
KV2 = f'{KFOLD} dl.kv'
KV2ROW = lambda name: T(f'{KV2} dt', exact=name, also=['next'], text=True)
MINE = '이동식 송풍기 임시 냉각'
STEP_LINES = ['쿨러 앞 통로를 비우고 이동식 송풍기를 쿨러 핀 바깥쪽에 둔다.',
              '송풍기를 켜 핀 쪽으로 바람을 보낸다. 돌고 있는 쿨러 팬 가까이에 손이나 공구를 넣지 않는다.',
              '15분 동안 유온 TS1이 55 ℃ 미만으로 유지되는지 확인한다.']

# 4 · 5절. 규칙 판단(index.html #decForm, enterprise.js renderDecision)
DR = '#decResult'
FIELD = lambda i, **k: BOTH(f'#decForm label[for="{i}"]', f'#{i}', **k)
RUN = T('#decRun')
FACT = lambda n: f'{DR} .turn-facts > div:nth-child({n})'      # 결론 아래 숫자 넷(셋째가 「조치 후보」)
ASSUMED = lambda s: T(f'{DR} .panel-sec > p.muted', contains=s)
CHANGED = f'{DR} p[data-dec-change]'
OPTS = f'{DR} table.opts'
OROW = lambda code: T(f'{OPTS} tbody tr', contains=code)
EVID = lambda s: T(f'{DR} ul.evid li', contains=s, nth=0)      # 근거 줄(판정 원인의 증거 — 다른 원인 후보는 접혀 있다)
MORE = f'{DR} details.dec-more'
INP = f'{MORE} [data-dec-body="inputs"] table'
RUL = f'{MORE} [data-dec-body="rules"] table'
RROW = lambda s: T(f'{RUL} tbody tr', contains=s, nth=0)
REMOTE_ROW = dict(exact='PLC 운전 모드가 REMOTE_AUTO가 아니면 원격 조치 SOP-COOL-11~13을 쓰지 않는다.규정 적합성팬 최대 운전해당 없음')
MODE = T('#decMode')
FANH = T('#decFan', anchor='center')
NOW = '없음 — 설비의 지금 값으로 판단했습니다.'

# 6절. 조건별 손익(whatif.js) — 손익 내역의 조치 단추는 다섯이라 두 줄로 접힌다: 첫 단추는 아래가 아니라 왼쪽을 가리킨다(아래는 둘째 줄 글을 덮는다).
#   왼쪽 판(관점 중요도 칸 · 단추)은 붙박이라 그 안 대상으로 굴리지 못한다 — 오른쪽 「조치 후보별 관점 득실」 제목을 위 180px에 두면 「내부 프로세스」 칸과 단추가 함께 보인다(2026-12-10 실측)
WI = '#whatifView'
WO = f'{WI} .io-out'
WHEAD = f'{WO} .panel-head h2'
BASE_SAYS = '판단 순위와 손익 순위 모두 「팬 최대 운전」이 1순위입니다.'
WOPT = f'{WO} table.opts'
COL = lambda n, **k: BOTH(f'{WOPT} thead th:nth-child({n})', f'{WOPT} tbody tr:last-child td:nth-child({n})', **k)
WFACT = lambda name: T(f'{WO} .turn-facts dt', exact=name, also=['next'], text=True)
MON = f'{WO} .panel-sec:has(> .seg[aria-label="내역을 볼 조치"])'
ITEMS = f'{MON} > .table-container table'
ITEM = lambda name: T(f'{ITEMS} tbody tr', contains=name)
CARD = lambda name: T(f'{MON} .seg button', exact=name)
BND = f'{WO} .panel-sec:has([data-wi-bound])'
BT = f'{BND} table'
BTBOX = BOTH(f'{BND} > h3', BT, phrase='1순위가 바뀌는 값')
BR = f'{BT} tbody tr:nth-child(2)'      # 둘째 줄 = 납기 지연 위약금(pj0605가 확인한다)
BCELL = lambda n, **k: T(f'{BR} td:nth-child({n})', **k)
BGO = f'{BR} [data-wi-bound]'
PROW = lambda name: T(f'{WO} .panel-sec:has(> h3) table tbody tr', contains=name, nth=0)      # 「조치 후보별 관점 득실」 표의 그 조치 줄
PERSP = T(f'{WI} input[data-wi-persp]', nth=2, anchor='center')      # 관점 중요도 칸 넷(재무 · 고객 · 내부 프로세스 · 학습과 성장) 가운데 셋째 — id가 없어 숫자 키로 넣는다

# 7절. 성과 지표(kpi.js)
K = '#kpiView'
MARGIN = 'safety-margin'
KC = f'{K} .kpi-card[data-kpi="msr:{MARGIN}"]'
SH = 'dialog[data-kpi-sheet][open]'
SHFOLD = lambda s: T(f'{SH} details.fold > summary', contains=s, anchor='left')      # 접기 줄 오른쪽 끝에 개수가 붙어 「after」는 판 밖을 가리킨다
SHWHY = lambda s: T(f'{SH} .kpi-why li', contains=s, nth=0)
TRIAL = f'{K} details.kpi-trial'
TT = f'{TRIAL} table'
TROW = f'{TT} tbody tr:has([data-kpi-target="msr:{MARGIN}"])'
AL = f'{K} .alert:has([data-kpi-trial-reset])'
WHY = f'{AL} .kpi-why li'

# 8절. 실시간 모니터링(app.js renderTrends)
U1 = '#monUnits .unit[data-asset="HYD-01"] .unit-head'

OPS = {
 # 1. 추천안의 근거가 어디서 왔는지 묻기 — 포털 홈(학생 첫 화면) → 결함 시뮬레이션 → 처리 건
 'pj0101': [W(T('#mainStages a.stat:nth-child(4) .stat-value'), 20)],
 'pj0102': [C(MENU('plant'), '유압 설비 메뉴의'), C(TAB('scenario'), '결함 시뮬레이션에서'), W(T(U), 15), H(T(U), 'box', '1호기 카드의'),
            C(T(f'{U} button', contains='쿨러 열화 주입'), '쿨러 열화 주입을')],
 'pj0103': [W(T('#labFollowPanel'), 10), H(T('#labFollowPanel'), 'box', '1호기 카드 아래를'), LONG(T(FOLLOW, contains='처리 건이 열렸습니다'), 120)],
 'pj0104': [SCROLL(T('#labFollowPanel'), bottom=40), C(T(f'{FOLLOW} button, {FOLLOW} a', contains='처리 건에서 보기', nth=0), '처리 건에서 보기를'),
            LONG(T(INST, contains='승인할까요?'), 180), W(T(f'{INST} [data-ai-slot] p', contains='AI 판단', nth=0), 30), H(T(f'{INST} [data-ai-slot] p', contains='AI 판단', nth=0), 'band', '원인을 쿨러 핀 오염으로')],
 'pj0105': [C(T(f'{INST} [data-open-tab="judge"]', nth=0), '판단 근거 · 후보 비교 보기를'), W(T(f'{CR} table.opts'), 15),
            H(T(f'{CR} h4.cr-h', contains='후보 비교'), 'underline', '아래 후보 비교 표를'), H(T(f'{CR} table.opts tbody tr:first-child', phrase='SOP-COOL-11'), 'underline', 'SOP-COOL-11이')],
 'pj0106': [],      # 앞 큐의 강조를 그대로 둔다
 'pj0107': [C(T(f'{CR} [data-cr-sheet-close]'), '근거를 닫고'), C(T('#tdRejectOpen'), '반려를 누른 뒤'), W(T('#tdReason'), 5), C(T('#tdReason'), '사유를 한 줄'), TYPE(REASON),
            C(T('#tdRejectCard'), '반려 확정을'), W(T(INST, contains='승인 요청 반려'), 20)],
 # 2. 어떻게 하나 — 조치 방법에서 SOP 읽기
 'pj0201': [C(MENU('knowledge'), '지식 메뉴의'), C(TAB('skills'), '조치 방법을 엽니다'), W(T(f'{SL} .row:first-child .row-title', exact='팬 최대 운전'), 15),
            H(BOTH(f'{SL} .row:first-child', f'{SL} .row:nth-child(8)'), 'box', '이 목록의 한 줄 한 줄이'),
            C(T(f'{SROW(FAN)} .row-title', exact='팬 최대 운전', anchor='after'), '팬 최대 운전을 누르면'), OPENED('팬 최대 운전')],
 'pj0202': [H(T(STEPS), 'box', '절차를 보면 수행 단계가 세 개'), H(STEP(1, phrase='REMOTE_AUTO', **SM), 'underline', '화면에 REMOTE_AUTO라고'),
            H(T(f'{STEPS} li:nth-child(1) .sk-ref', exact='HM-8.5'), 'underline', '단계 끝에 붙은'), H(KV1ROW('대상 고장 유형'), 'band', '그 아래 적용 대상인'),
            H(T(f'{KV1} dd .muted', exact='(완화 조치)'), 'underline', '괄호 안에'), H(KV1ROW('승인 역할'), 'band', '승인 역할은'),
            H(T(f'{SROW(FAN)} .row-meta', phrase='설비 제어', **MID), 'underline', '목록에서 팬 최대 운전 밑에')],
 'pj0203': [C(T(f'{SROW(FIN)} .row-title', exact='쿨러 핀 세척', anchor='after'), '쿨러 핀 세척을 볼게요'), OPENED('쿨러 핀 세척'),
            H(TEXT(f'{STEPS} li:nth-child(1)', contains='설비를 정지하고 현장 패널에서 LOCAL로 전환한 뒤 잠금(LOTO)을 건다.'), 'band', '첫 번째 단계가'),
            H(STEP(2, phrase='고압수는 쓰지 않는다.', **SM), 'underline', '두 번째 단계의'),
            H(TEXT(f'{STEPS} li:nth-child(3)', contains='재가동 후 냉각 효율 CE가'), 'band', '세 번째 단계의'), H(T(STEPS), 'box', '이론에서는 따로')],
 'pj0204': [C(T(f'{SROW(CAB)} .row-title', exact='캐비닛 환기 보강', anchor='after'), '캐비닛 환기 보강입니다'), OPENED('캐비닛 환기 보강'),
            C(T(f'{KFOLD} > summary', phrase='연결된 지식', anchor='after'), '연결된 지식을 펴 보면'), W(T(KV2), 5), SCROLL(T(KV2), bottom=90),
            H(KV2ROW('해당 원인'), 'band', '해당 원인이')],
 'pj0205': [C(T(f'{SROW(FAN)} .row-title', exact='팬 최대 운전', anchor='after'), '다시 팬 최대 운전으로'), OPENED('팬 최대 운전'),
            C(T(f'{KFOLD} > summary', phrase='연결된 지식', anchor='after'), '연결된 지식을 펴 볼게요'), W(T(KV2), 5), SCROLL(T(KV2), bottom=60),
            H(KV2ROW('적용 규칙'), 'band', '적용 규칙에는'), H(KV2ROW('영향 지표'), 'band', '영향 지표에는')],
 # 3. 내 조치를 SOP로 하나 더하기 — 새 조치 방법(정비 요청만 만들 수 있다)
 'pj0301': [SCROLL(T('#skillNew'), top=120), H(T('#view-skills .page-head p', contains='이 목록에서 고릅니다'), 'underline', '위쪽에 AI가 조치 후보를'), C(T('#skillNew'), '새 조치 방법을 누릅니다'), W(T('#skName'), 10)],
 'pj0302': [C(T('#skName'), '이름을 적고'), TYPE(MINE), SEL(T('#skRole'), '설비보전팀장', '설비보전팀장을'),
            C(T('#skDesc'), '사람이 현장에'), TYPE('핀 세척을 하기 전까지 설비를 세우지 않고 쿨러 바깥에서 바람을 더해 유온을 낮춘다.'),
            C(T('#skSop'), '절차 번호에는'), TYPE('SOP-COOL-16'), SEL(T('#skFm'), '쿨러 냉각 성능 상실', '대상 고장 유형은'), SEL(T('#skRel'), '완화 조치', '관계는 완화 조치'),
            H(T('#skKind'), 'box', '종류는 처음부터')],
 'pj0303': [SCROLL(T('#skSteps'), bottom=140), C(T('#skSteps'), '절차에는 수행 단계를'), TYPE(STEP_LINES[0] + '\n', '첫 번째 줄은'), TYPE(STEP_LINES[1] + '\n', '두 번째 줄은'),
            TYPE(STEP_LINES[2], '세 번째 줄은'), C(T('#skSave'), '추가를 누르면'), OPENED(MINE),
            H(T(f'{SL} .row', contains=MINE), 'band', '목록에 방금 만든'), H(T(f'{SK} .pane-title h2 .tag', exact='직접 추가', anchor='after', dy=-10), 'box', '직접 추가라고')],
 'pj0304': [C(T(f'{KFOLD} > summary', phrase='연결된 지식', anchor='after'), '연결된 지식을 펴 보면'), W(T(KV2), 5), SCROLL(T(KV2), bottom=90),
            H(KV2ROW('적용 규칙'), 'band', '적용 규칙이')],
 # 4. 지금 해도 되나 — 규칙 판단
 'pj0401': [C(MENU('trial'), '판단 실험 메뉴의'), C(TAB('decision'), '규칙 판단을 엽니다'), W(T('#decAsset:has(option[value="HYD-01"]:checked)'), 15),
            W(T('#decPattern:has(option[value="COOLER_DEGRADATION"]:checked)'), 5), H(FIELD('decAsset'), 'box', '설비와 이상 패턴'), H(FIELD('decPattern'), 'box', '경보의 종류를', keep=True),
            C(RUN, '모의 판단을 누를게요'), W(ASSUMED(NOW), 15), W(T(f'{FACT(3)} dd', exact='5개 가능'), 5)],
 'pj0402': [H(TEXT(f'{DR} .panel-head h2'), 'band', '결론이 처리 건에서'), SCROLL(T(f'{DR} .panel-sec:has(ul.evid) > h3'), '아래 근거를 보면', top=90),
            H(EVID('최근 2분 팬 진동 평균 정상 범위'), 'band', '팬 진동은'), H(EVID('최근 30초 냉각 효율 평균 저하'), 'band', '냉각 효율이 떨어져'),
            SCROLL(T(f'{DR} .panel-sec:has(table.opts) > h3'), '그 위의 조치 후보 비교가', top=76), H(T(OPTS), 'box')],
 'pj0403': [H(T(FACT(3)), 'box', '조치 후보가 다섯 개이고'), SCROLL(T(f'{OPTS} thead'), '맨 아래에', top=70), H(OROW('SOP-COOL-16'), 'band'),
            H(OROW('SOP-COOL-14'), 'band', '쿨러 핀 세척은 있는데')],
 'pj0404': [C(T(f'{MORE} > summary', phrase='자세히 보기', anchor='after'), '자세히 보기의'), W(T(INP), 5), C(T(f'{MORE} [data-dec-pane="rules"]'), '적용한 규칙 탭에'),
            W(T(RUL), 5), SCROLL(T(f'{MORE} > summary'), top=64),
            H(BOTH(f'{RUL} thead th:nth-child(3)', f'{RUL} tbody tr:nth-child(6) td:nth-child(3)'), 'band', '오른쪽에 결과가'),
            H(RROW('쿨러 성능 저하 경보의 즉시 완화 절차 후보'), 'band', '쿨러 성능 저하 경보에'), H(RROW('쿨러 핀 오염 원인에 대한 근본 조치 후보'), 'band', '쿨러 핀 오염에', keep=True),
            H(RROW('이 고장 유형에 연결한 조치 방법을 후보로 낸다'), 'band', '방금 조치 방법 화면에서', keep=True), H(T(f'{RUL} tbody tr', **REMOTE_ROW), 'band', '원격 자동이 아니면')],
 # 5. 조건을 바꾸면 판정이 어떻게 달라지나
 'pj0501': [SCROLL(T('#decForm'), top=90), C(T('#decForm details.io-more > summary', phrase='조건 바꿔 보기', anchor='after'), '조건 바꿔 보기를 펴면'),
            H(T('#decForm details.io-more .fold-body'), 'box', '운전 모드나'), SEL(MODE, '원격 수동', '원격 수동으로'), C(RUN, '모의 판단을 누릅니다'),
            W(T(f'{FACT(3)} dd', exact='2개 가능 · 3개 제외'), 15), W(T(CHANGED, contains='1순위가 팬 최대 운전에서 쿨러 핀 세척으로 바뀌었습니다'), 5)],
 'pj0502': [H(T(FACT(3)), 'box', '설비 제어 세 개가'), SCROLL(T(f'{OPTS} thead'), '제외 옆에는', top=70),
            H(T(f'{OPTS} tbody tr:nth-child(3) .opts-why small', contains='제외 — PLC 운전 모드가'), 'underline'),
            H(OROW('SOP-COOL-13'), 'band', '여기 ‘부하 70퍼센트와'),
            H(OROW('SOP-COOL-14'), 'band', '정비 요청인 쿨러 핀 세척과'), H(OROW('SOP-COOL-16'), 'band', '제가 더한 조치는', keep=True)],
 'pj0503': [SEL(MODE, '현장 제어', '현장 제어로도'), C(RUN, '돌려 볼게요'), W(T(CHANGED, contains='1순위는 그대로 쿨러 핀 세척입니다'), 15), H(T(FACT(3)), 'box', '같은 세 개가')],
 'pj0504': [SEL(MODE, '지금 값 그대로', '지금 값 그대로로'), C(FANH, '30을 넣어 볼게요'), TYPE('30'), C(RUN, '팬을 이미 30시간째'),
            W(T(CHANGED, contains='부하 70 %와 야간 핀 세척으로 바뀌었습니다'), 15), SCROLL(T(f'{OPTS} thead'), top=70),
            H(OROW('SOP-COOL-11'), 'band', '조치 두 개에 감점이'), H(OROW('SOP-COOL-12'), 'band', keep=True),
            H(T(f'{OPTS} tbody tr:nth-child(2) .opts-why small', contains='감점 — 팬 100 % 연속 운전이 이미 24시간을 넘긴 경우'), 'underline', '화면에는 팬 수명 손실로'),
            H(T(f'{OPTS} tbody tr:first-child', contains='SOP-COOL-13'), 'band', '1순위가 부하 70퍼센트와')],
 'pj0505': [C(FANH, '딱 24시간을 넣으면'), CLEAR(), TYPE('24'), C(RUN, '어떨까요'), W(T(CHANGED, contains='팬 최대 운전으로 바뀌었습니다'), 15),
            H(OROW('SOP-COOL-11'), 'band', '감점이 붙지 않습니다'), C(FANH, '팬 연속 운전 시간은 비워서'), CLEAR(), KEY('Delete')],
 # 6. 무엇이 나은가 — 두 잣대로 견주기
 'pj0601': [C(MENU('trial'), '판단 실험에서'), C(TAB('whatif'), '조건별 손익을'), W(T('#wiLoad', exact='기준 계산'), 15), W(T('#wiAsset:has(option:first-child:checked)'), 5),
            W(T('#wiPattern:has(option[value="COOLER_DEGRADATION"]:checked)'), 5), C(T('#wiLoad'), '기준 계산을 누릅니다'), LONG(T(WHEAD, exact=BASE_SAYS), 40)],
 'pj0602': [H(T(WOPT), 'box', '표에 순위가'), H(COL(1, anchor='center'), 'band', '맨 앞의 순위는'), H(T(f'{WOPT} thead th', exact='정책 점수'), 'underline', '정책 점수는'),
            H(T(f'{WO} .turn-facts dt', exact='판단 1순위'), 'underline', '판단 순위라고'), H(COL(5), 'band', '오른쪽의 손익 순위는'), H(TEXT(WHEAD), 'band', '지금은 둘 다')],
 'pj0603': [SCROLL(T(f'{MON} > h3'), '아래 손익 내역에', top=70), H(T(f'{MON} .seg button[aria-pressed="true"]', exact='팬 최대 운전', anchor='left', dx=-14), 'box', '처음에는 팬 최대 운전이'),
            H(ITEM('고장 위험'), 'band', '고장 위험과'), H(ITEM('에너지비(팬)'), 'band', '전기 요금', keep=True), C(CARD('쿨러 핀 세척'), '쿨러 핀 세척을 고르면'),
            W(T(f'{MON} .seg button[aria-pressed="true"]', exact='쿨러 핀 세척'), 5), H(ITEM('생산 감소'), 'band', '첫 번째 줄의 생산 감소가'),
            H(ITEM('납기 지연 위약금'), 'band', '위약금,', keep=True), H(ITEM('정비 작업비'), 'band', '정비 작업비가', keep=True)],
 'pj0605': [C(T(f'{WI} [data-wi-tab="values"]'), '업무 값을 고르고'), LONG(T(BGO), 40), SCROLL(T(f'{BND} > h3'), '아래로 내려가면', top=99),
            W(BCELL(2, exact='납기 지연 위약금'), 5), H(BTBOX, 'box', '1순위가 바뀌는 값이라는'), H(T(BR, contains='납기 지연 위약금'), 'band', '납기 지연 위약금 줄을'),
            H(BCELL(3), 'underline', '지금은 시간당', keep=1), H(BCELL(4), 'underline', '얼마 아래로', keep=1), C(T(BGO), '이 값으로 계산을'), W(T('#wiReset'), 20),
            W(T(WHEAD, contains='판단 1순위는 「부하 70 %와 야간 핀 세척」, 손익 1순위는 「팬 최대 운전」입니다'), 10)],
 'pj0606': [SCROLL(T(WHEAD), top=120), H(TEXT(WHEAD), 'band', '결론이 둘로'), H(WFACT('판단 1순위'), 'band', '판단 1순위는'), H(WFACT('손익 1순위'), 'band', '손익 1순위는', keep=True),
            C(T('#wiReset'), '원래대로를 누르면'), W(T(WHEAD, exact=BASE_SAYS), 15)],
 'pj0607': [C(T(f'{WI} [data-wi-tab="rules"]'), '규칙을 고르고'), W(T('#wiPersp'), 15), SCROLL(T(f'{WO} h3', contains='조치 후보별 관점 득실'), '내려가면', top=180),
            H(PERSP, 'box', '내부 프로세스에 3을'), C(PERSP, '세 배로'), KEY('3'), C(T('#wiPersp'), '관점 비중으로 다시 계산을'),
            LONG(T(WHEAD, contains='판단 1순위는 「쿨러 핀 세척」'), 40), SCROLL(T(WHEAD), top=120), H(TEXT(WHEAD), 'band', '판단 1순위가'),
            SCROLL(T(f'{WO} h3', contains='조치 후보별 관점 득실'), '핀을 닦으면 유온이', top=90), H(PROW('쿨러 핀 세척'), 'band', '이 관점에서 잃는 게'),
            C(T('#wiReset'), '원래대로를 눌러 둡니다'), W(T(WHEAD, exact=BASE_SAYS), 15)],
 # 7. 회사 목표의 어디에 닿나 — 성과 지표
 'pj0701': [C(MENU('system'), '시스템 메뉴의'), C(TAB('kpi'), '성과 지표를 엽니다'), LONG(T(f'{K} .kpi-stats'), 40), W(T(f'{K} [data-kpi-period="24h"][aria-pressed="true"]'), 5),
            W(T(KC), 10), H(T(KC), 'box', '인터록 여유가 미달입니다'), H(T(f'{KC} .stat-note', phrase='목표 10 ℃'), 'underline', '목표값은 10도인데')],
 'pj0702': [C(T(f'{TRIAL} > summary', phrase='목표값 바꿔 보기', anchor='after'), '목표값 바꿔 보기를 펴면'), W(T(TT), 5), SCROLL(T(TROW), bottom=160),
            H(T(TROW, contains='인터록 여유'), 'band', '인터록 여유 줄에'), C(T(f'{TROW} input', anchor='center'), '낮은 값을 넣고'), KEY('1'),
            C(T(f'{K} [data-kpi-trial-run]'), '시험 판정을'), LONG(T(f'{AL} h2', exact='시험 목표 1개를 적용해 판정한 결과입니다'), 30), SCROLL(T(AL), top=140),
            H(TEXT(WHY), 'band', '미달이 달성으로'), C(T(f'{AL} [data-kpi-trial-reset]'), '원래대로를 누르면'), LONG(T(f'{K} [data-kpi-group="missed"] .stat-value', exact='1개'), 30),
            C(T(f'{K} [data-kpi-group="missed"]'), '위의 미달을'), W(T(KC), 10)],      # 시험 판정에서 미달이 0개가 되면 화면이 달성 묶음으로 옮겨 가고, 원래대로 뒤에도 거기 머문다(kpi.js groupAuto)
 'pj0703': [SCROLL(T(KC), top=150), C(T(f'{KC} [data-kpi-trace]'), '원인 찾기를 누르면'), LONG(T(f'{SH} .sheet-body', contains='원인 처리 건'), 30),
            H(SHWHY('판정 원인 「쿨러 핀 오염」'), 'underline', '판정 원인은'), C(SHFOLD('영향 경로'), '영향 경로도 펴 볼게요'), W(SHWHY('쿨러 핀 오염도 → 냉각 효율 → 유온 → 인터록 여유'), 5),
            SCROLL(SHWHY('쿨러 핀 오염도 → 냉각 효율 → 유온 → 인터록 여유'), bottom=200),
            H(SHWHY('쿨러 핀 오염도 → 냉각 효율 → 유온 → 인터록 여유'), 'band', '쿨러 핀 오염도가'), H(SHWHY('팬 속도 → 유온 → 인터록 여유'), 'band', '팬 속도에서')],
 'pj0704': [C(SHFOLD('이 목표가 받치는 목표'), '이 목표가 받치는 목표도'), W(SHWHY('무재해 운전 → 설비 가용성 확보'), 5), SCROLL(SHWHY('무재해 운전 → 설비 가용성 확보'), bottom=80),
            H(T(f'{SH} .sheet-head p.muted', contains='무재해 운전'), 'underline', '무재해 운전이라는'), H(SHWHY('무재해 운전 → 설비 가용성 확보'), 'band', '그 무재해 운전이')],
 # 8. 돌려놓고 넘어가기
 'pj0801': [C(MENU('plant'), '유압 설비 메뉴의'), C(TAB('scenario'), '결함 시뮬레이션에서'), W(T(U), 15),
            C(T(f'{U} button', contains='쿨러 복구'), '쿨러 복구를 누르면'), C(MENU('knowledge'), '조치 방법에서'), C(TAB('skills')),
            C(T(f'{SL} .row', contains=MINE), '그 조치를 고르고'), OPENED(MINE), C(T('#skillMore-trigger'), '더 보기에서'), C(T('#skDelete'), '지우기를 누른 뒤'),
            C(T('dialog.confirm-dialog[open] button[value="ok"]'), '한 번 더 확인합니다'), W(TOAST_DEL, 30)],
 # 지우는 데 10초 남짓 걸려, 알림을 말하는 문장을 알림이 뜬 뒤의 큐로 뗐다(2026-12-17 화면 대조 — 말이 알림보다 7초 앞서 목록에 지운 조치가 그대로 보였다). 알림은 8초 떠 있다(hitl.js timeout 8000)
 'pj0804': [H(TOAST_DEL, 'box', '오른쪽 아래 알림을')],
 'pj0802': [C(MENU('plant'), '실시간 모니터링을'), C(TAB('trends'), '열어 보면'), W(T(f'{U1} b', exact='HYD-01'), 15),
            LONG(T(f'{U1} [data-f="state"] .tag', exact='운전 중'), 180)],
 # 운전 중을 기다리는 동안 말이 먼저 「운전 중이고」를 말해, 그 문장을 기다림 뒤의 큐로 뗐다(2026-12-17 화면 대조 — 04-2 pj1002는 경보 발생 화면에서 25초 앞서 말했다)
 'pj0805': [H(T(f'{U1} [data-f="state"] .tag', exact='운전 중'), 'box', '1호기가 다시 운전 중이고')],
 'pj0803': [P(T('#view-trends .page-head p'), '이번 시간에 처음 받은')],      # 강조 없는 이동 — 앞 큐의 테두리를 지운다
 # ── 04-2. 1절 추천안 다시 띄우기(04-1의 1절과 같은 화면 — 처리 건 목록에 04-1의 반려 건이 하나 있다)
 'pj0901': [W(T('#mainStages a.stat:nth-child(4) .stat-value'), 20)],
 'pj0902': [C(MENU('plant'), '유압 설비 메뉴에서'), C(TAB('scenario'), '결함 시뮬레이션을 열고'), W(T(U), 15), H(T(U), 'box', '1호기에서'),
            C(T(f'{U} button', contains='쿨러 열화 주입'), '쿨러 열화 주입을'), W(T('#labFollowPanel'), 10), LONG(T(FOLLOW, contains='처리 건이 열렸습니다'), 120)],
 'pj0903': [SCROLL(T('#labFollowPanel'), bottom=40), C(T(f'{FOLLOW} button, {FOLLOW} a', contains='처리 건에서 보기', nth=0), '처리 건에서 보기를'),
            LONG(T(INST, contains='승인할까요?'), 180), W(T(f'{INST} [data-ai-slot] p', contains='AI 판단', nth=0), 30), H(T(f'{INST} [data-ai-slot] p', contains='AI 판단', nth=0), 'band', '팬 최대 운전을 추천했네요'),
            C(T(f'{INST} [data-open-tab="judge"]', nth=0), '판단 근거 · 후보 비교 보기를'), W(T(f'{CR} table.opts'), 15),
            H(T(f'{CR} table.opts tbody tr:first-child'), 'band', '아래 후보 비교 표에서'), H(T(f'{CR} dl[data-cr-facts] > div', contains='좋아지는 것'), 'box', '위쪽에는')],
 'pj0904': [C(T(f'{CR} [data-cr-sheet-close]'), '근거를 보던 창을 닫고'), C(T('#tdRejectOpen'), '반려를 누릅니다'), W(T('#tdReason'), 5), C(T('#tdReason'), '사유를 한 줄'), TYPE(REASON2),
            C(T('#tdRejectCard'), '반려 확정을'), W(T(INST, contains='승인 요청 반려'), 20)],
 # 4절. 돌려놓고 넘어가기 — 유압 설비 메뉴는 pj1001이 펴 둔 채라 pj1002는 화면만 바꾼다
 'pj1001': [C(T(f'{SH} [data-kpi-sheet-close]'), '이제 실습하면서 바꾼 걸'), C(MENU('plant'), '유압 설비 메뉴를'), C(TAB('scenario'), '결함 시뮬레이션에서'), W(T(U), 15),
            C(T(f'{U} button', contains='쿨러 복구'), '쿨러 복구를 누릅니다')],
 'pj1002': [C(TAB('trends'), '실시간 모니터링을'), W(T(f'{U1} b', exact='HYD-01'), 15),
            LONG(T(f'{U1} [data-f="state"] .tag', exact='운전 중'), 180)],
 'pj1004': [H(T(f'{U1} [data-f="state"] .tag', exact='운전 중'), 'box', '1호기가 다시 운전 중이고')],
 'pj1003': [P(T('#view-trends .page-head p'), '이번 시간에 본')],
}


def rows(md):
    """대본 본문(# 촬영 본문 끝 앞)의 절과 큐 줄 → [(구간 번호, 절 이름, 큐 id, 발화, 조작 칸)]."""
    body, out, seg, name = md.split('# 촬영 본문 끝', 1)[0], [], 0, ''
    for line in body.splitlines():
        if line.startswith('## '):
            seg, name = seg + 1, line[3:].strip()
            continue
        m = re.match(r'\| (pj\d{4}) \| (.+?) \| (.+?) \|$', line)
        if m:
            out.append((seg, name, m.group(1), m.group(2).strip(), m.group(3).strip()))
    return out


def marks(note):
    """조작 칸의 모양 표시 → Counter(모양: 수). 「(밑줄)」 · 「(띠 — …)」은 하나, 「(띠 둘)」 · 「(… 띠 둘)」은 둘, 「(띠 셋 — …)」은 셋."""
    want = Counter()
    for shape, n in re.findall(r'[(\s](밑줄|띠|테두리)( 둘| 셋)?(?:\)| — )', note):
        want[SHAPE[shape]] += TIMES[n]
    return want


def build(md, name):
    rs, cues = rows(md), []
    ids = [r[2] for r in rs]
    if not ids:
        sys.exit(f'{name}: 큐 줄(| pjNNNN | 발화 | 조작 |)이 없다')
    if len(set(ids)) != len(ids):
        sys.exit(f'대본에 같은 큐 id가 두 번: {sorted(i for i, n in Counter(ids).items() if n > 1)}')
    if set(ids) - set(OPS):
        sys.exit(f'조작 표(OPS)에 없는 대본 큐: {[i for i in ids if i not in OPS]}')
    gap = GAP_FIRST
    for k, (seg, name, cid, text, note) in enumerate(rs):
        ops, last = OPS[cid], -1.0
        for o in ops:
            v = o[-1]
            if isinstance(v, dict) and 'at' in v:
                if v['at'] not in text:
                    sys.exit(f'{cid}: 발화에 없는 구절 「{v["at"]}」')
                f = text.index(v['at']) / len(text)
                if f < last:
                    sys.exit(f'{cid}: 조작 시점이 거꾸로 — 「{v["at"]}」')
                last = f
        want = marks(note)
        got = Counter(o[1]['hl'] for o in ops if o[0] == 'point' and o[1].get('hl'))
        if want != got:
            sys.exit(f'{cid}: 조작 칸의 모양 표시 {dict(want)} ≠ 조작 표의 hl {dict(got)}')
        cues.append({'id': cid, 'segment': seg, 'section': name, 'text': text, 'gap': gap, 'ops': ops})
        m = re.search(r'쉼: (큐|구간|결과 뒤|잇기) (\d+(?:\.\d+)?)', note)
        if not m and k != len(rs) - 1:
            sys.exit(f'{cid}: 조작 칸에 「쉼: 큐 · 구간 · 결과 뒤 · 잇기 <초>」가 없다')
        gap = float(m.group(2)) if m else None
    return cues


def dump(doc, path):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')


def main():
    made = []
    for script, out, title in PARTS:
        cues = build((SRC / f'{script}.md').read_text(encoding='utf-8'), script)
        made.append((script, out, title, cues))
    ids = [c['id'] for *_, cues in made for c in cues]
    if len(set(ids)) != len(ids):
        sys.exit(f'두 편에 같은 큐 id: {sorted(i for i, n in Counter(ids).items() if n > 1)}')
    if set(OPS) - set(ids):
        sys.exit(f'두 대본에 없는 큐의 조작: {sorted(set(OPS) - set(ids))}')
    if PICK:
        a, z = PICK[0].split('-')
        for script, out, title, cues in made:
            order = [c['id'] for c in cues]
            if a in order and z in order and order.index(a) <= order.index(z):
                part = cues[order.index(a):order.index(z) + 1]
                dump({'voice_id': VOICE, 'model_id': MODEL, 'note': f'{out}의 {PICK[0]} 사본(--고르기)', 'cues': part}, PICK[1])
                print(f'{PICK[0]}: 큐 {len(part)} · 구간 {sorted({c["segment"] for c in part})} · 글자 {sum(len(c["text"]) for c in part)} → {PICK[1]}')
                return
        sys.exit(f'--고르기 범위가 한 편의 큐 차례에 없다: {PICK[0]}')
    hl = lambda cs: sum(1 for c in cs for o in c['ops'] if o[0] == 'point' and o[1].get('hl'))
    for script, out, title, cues in made:
        dump({'voice_id': VOICE, 'model_id': MODEL,
              'note': f'통합반 3회차 실습 {title}. {script}.md에서 {Path(__file__).name}로 만든다 — 손으로 고치지 않는다. '
                      '모듈 segs/act04p.mjs → segs/map.mjs. gap은 앞 말이 끝나고 이 말을 시작할 때까지의 초(앞 큐 조작 칸의 「쉼:」).',
              'cues': cues}, HERE / out)
        by = {}
        for c in cues:
            by.setdefault((c['segment'], c['section']), []).append(c)
        for (n, name), cs in by.items():
            print(f'구간 {n} {name}: 큐 {len(cs)} · 조작 {sum(len(c["ops"]) for c in cs)} · 강조 {hl(cs)} · 글자 {sum(len(c["text"]) for c in cs)}')
        print(f'{out}: 큐 {len(cues)} · 구간 {len(by)} · 강조 {hl(cues)} · 글자 {sum(len(c["text"]) for c in cues)}')


if __name__ == '__main__':
    main()
