# 통합반 6회차 포털 실습 두 편 — 03 「스킬을 펼쳐 읽고 일하는 과정 확인」 · 05 「MCP 서버에서 도구 직접 불러 보기」의 큐 JSON을 대본에서 만든다. 손으로 고치지 않는다.
#   <py> 통합_06_03_05_포털두편_큐만들기.py [<대본 폴더>] · --고르기 <처음 큐>-<끝 큐> <출력.json> [<대본 폴더>]   — 쓰는 법 · 꼴 · 멈추는 때는 5회차 생성기(통합_05_03_05_포털두편_큐만들기.py) 머리말 그대로다.
#   그 파일의 함수(대상 · 시점 · 강조 · 쉼 · 검사)를 불러 쓰고, 이 파일에는 6회차의 조작(OPS)과 쉼(AFTER)만 있다. 녹화 모듈도 같다(촬영도구/segs/agent05p.mjs).
# 두 편 모두 재생 모드(키 없음)로 찍는다 — 질문이 없어 실제 AI가 필요 없고, 키 없는 학생의 화면과 같다. 냉각 재생본(it/agent-worker/replay/7a5adc7beac53689.json.gz)의 실행 기록은
#   스킬 읽기 → 원인 진단 → 대안 평가 → 판단 제출 → 결과뿐이다(생산 주문 · 정비 시간 조회 없음 — 대본 sk0701 · sk0702가 그 화면의 말이다).
# 녹화 전에 사람이 볼 것: 03은 1호기 운전 중 · 쿨러 성능 100 %, 열린 냉각 긴급 대응 처리 건 없음에서 시작한다. 05는 03을 찍은 그 스택에서 이어 찍는다 — 호출 기록(mp0702)과
#   「처리 건에서 보기」(mp0703)가 03의 처리 건을 읽는다(호출 기록은 최근 것이 위라 「원인 진단」을 고르면 맨 위가 그 건이다).
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = next(p for p in (HERE / '통합_05_03_05_포털두편_큐만들기.py', *(d / 'workspace/강의제작/제작도구/촬영/포털/통합_05_03_05_포털두편_큐만들기.py' for d in HERE.parents)) if p.is_file())
_s = importlib.util.spec_from_file_location('포털큐_공용', BASE)
G = importlib.util.module_from_spec(_s)
_s.loader.exec_module(G)
T, P, H, C, TYPE, SCROLL, W, LONG = G.T, G.P, G.H, G.C, G.TYPE, G.SCROLL, G.W, G.LONG
MENU, TAB, HOME, AGL, AGD, AGROW, U, STATE, GO_CASE, RESTORE, CASE, STEP, CR, LOGLINE = G.MENU, G.TAB, G.HOME, G.AGL, G.AGD, G.AGROW, G.U, G.STATE, G.GO_CASE, G.RESTORE, G.CASE, G.STEP, G.CR, G.LOGLINE

G.HERE = HERE
if not G.REST:
    G.SRC = next(d for d in HERE.parents if (d / 'workspace').is_dir()) / 'workspace/강의제작/산출물/통합반/실습/06회차/대본'
G.PARTS = [('03_실습_스킬을펼쳐읽고일하는과정확인', 'sk', '통합_06_03_스킬을펼쳐읽고일하는과정_큐.json', {}),
           ('05_실습_MCP서버에서도구직접불러보기', 'mp', '통합_06_05_MCP서버에서도구직접불러보기_큐.json', {})]

AGH2 = lambda n: T(f'{AGD} .pane-title h2', contains=n)
SKILL_ROW = f'{AGD} .pane-grid [data-skill-doc]'
RAW = f'{AGD} .pane-fold details.raw'                                    # 원문 접기 안의 「실행 지시문」(UI.raw)
PRE = lambda s, **k: T(f'{RAW}[open] pre', phrase=s, **k)
SK = lambda n: T(f'{AGL} > .row', contains=n, nth=0)                     # 스킬 탭 왼쪽 목록의 한 줄(이름 · 설명)
DOC = f'{AGD} .doc .prose'
OL = lambda n: T(f'{DOC} ol > li:nth-child({n})')
STEP_AI = T(f'{CASE} .step-row', contains='원인 진단 · 냉각 조치 제안', nth=0, phrase='원인 진단 · 냉각 조치 제안', anchor='after')

LINK = lambda n: T(f'{AGD} .row', contains=n, nth=0, phrase=n, anchor='after')                      # 에이전트 화면의 도구 서버 한 줄(「연결됨」)
SV = lambda n: T('#mcpServers > .row', contains=n, nth=0, phrase=n, anchor='after')
SVD = lambda n: T('#mcpDetail .pane-title h2', contains=n)
TL = lambda t: f'#mcpPane .mcp-tool[data-tool="{t}"]'
NAME = lambda t, **k: T(f'{TL(t)} .mcp-tool-head b', **k)
TRY = lambda t: T(f'{TL(t)} [data-try]')
INFO = lambda t: f'{TL(t)} details.mcp-info'
ARG = lambda t, f: T(f'{INFO(t)} table tbody tr', contains=f, nth=0)
IN = T('#mcpPane [data-key="asset"]')
RUN = T('#mcpCall')
RES = '#mcpResult'
CALL = '#mcpCallList .mcp-calls > li:first-child'

G.OPS = {
 # ── 03. 1절 — 포털 홈(학생 첫 화면)
 'sk0101': [W(HOME, 20)], 'sk0102': [], 'sk0103': [],
 # 2절 스킬이 없는 에이전트
 'sk0201': [C(MENU('agents'), '‘AI 에이전트’를 눌러서 펼치고'), C(TAB('agents'), '‘에이전트 · 스킬’을 눌러 주세요'), W(T(f'{AGL} > .row'), 15), H(T(f'{AGL} > .row', nth=0, also=[{'css': f'{AGL} > .row:nth-child(5)'}]), 'box', '가운데 목록에 에이전트가')],
 'sk0202': [C(AGROW('인공지능 에이전트'), '‘인공지능 에이전트’를 눌러'), W(AGH2('인공지능 에이전트'), 15)],
 'sk0203': [P(T(f'{AGD} .pane-grid .panel-sec:first-child h3'), '오른쪽에 ‘스킬’이라고'),
            H(T(f'{AGD} .pane-grid .panel-sec:first-child p.muted', contains='붙은 스킬이 없습니다'), 'band', '‘붙은 스킬이 없습니다’라고'),
            P(T(f'{AGD} .pane-title > p', nth=0), '목표와 작업 규칙만')],
 # 3절 스킬이 붙은 에이전트 — 원문 접기의 「실행 지시문」(12-11부터 상자가 줄을 바꿔 보인다)
 'sk0301': [C(AGROW('냉각 긴급 대응 에이전트'), '‘냉각 긴급 대응 에이전트’를'), W(AGH2('냉각 긴급 대응 에이전트'), 15)],
 'sk0302': [H(T(SKILL_ROW, nth=0), 'box', '이번에는 스킬이 하나 있죠'), P(T(f'{SKILL_ROW} .row-meta', nth=0), '바로 밑에 영어로')],
 'sk0303': [C(T(f'{AGD} .pane-fold > details.fold > summary', contains='단계별 실행 설정', phrase='원문', anchor='after'), '‘원문’을 펼치고'),
            C(T(f'{RAW} > summary', contains='실행 지시문', nth=0, phrase='실행 지시문', anchor='after'), '‘실행 지시문’을 눌러'),
            H(PRE('- 목표:'), 'underline', '위쪽에 이 에이전트의 목표가'), P(PRE('## 배정된 스킬'), '그 아래에 ‘배정된 스킬’이')],
 'sk0304': [H(PRE('`cooling-emergency-response`: 쿨러 성능 저하 경보 — 원인 진단 · 냉각 조치 제안'), 'band', '그 옆에 ‘쿨러')],
 'sk0305': [H(PRE('업무에 해당하는 스킬을 먼저 읽고 그 절차를 따르세요.'), 'underline', '‘업무에 해당하는 스킬을')],
 # 4절 스킬 목록
 'sk0401': [C(T('#view-agents [data-ag-tab="skills"]'), '‘스킬’을 눌러 주세요'), W(SK('정기 정비 계획'), 15), H(T(AGL), 'box', '가운데 목록에 스킬이'), P(T(f'{AGL} > .row .row-meta', nth=0), '이름 바로 밑에는')],
 'sk0402': [H(SK('정기 정비 계획'), 'band', '두 번째 스킬의 설명을'), H(SK('교대 인수인계 대조'), 'band', '세 번째에 있는 ‘교대'), H(SK('예비품 구매'), 'band', '맨 아래에 있는 ‘예비품')],
 'sk0403': [],
 # 5절 스킬 문서
 'sk0501': [C(T(f'{AGL} > .row', contains='냉각 긴급 대응', nth=0, phrase='냉각 긴급 대응', anchor='after'), '‘냉각 긴급 대응’을 눌러'), W(T(DOC), 15), P(T(f'{AGD} .doc-bar .mono'), '오른쪽 ‘스킬 문서’에'),
            C(T(f'{AGD} [data-longtext-toggle]', nth=0), '가운데에 있는 화살표를')],
 'sk0502': [H(T(f'{DOC} > p', nth=0), 'band', '맨 위에 무슨 일을'),
            P(T(f'{DOC} h2', exact='절차'), '그 아래 ‘절차’에는'), P(T(f'{DOC} h2', exact='결과'), '맨 아래 ‘결과’에는')],
 'sk0503': [P(T(f'{DOC} h2', exact='절차'), '가운데 있는 ‘절차’를'), H(OL(1), 'band', '첫 번째, 어떤 경보가'), H(OL(2), 'band', '두 번째, ‘원인 진단’'), H(OL(3), 'band', '세 번째, 필요하면'),
            H(OL(4), 'band', '네 번째, ‘대안 평가’'), H(OL(5), 'band', '다섯 번째, ‘판단 제출’')],
 'sk0504': [],
 # 6절 경보 한 건
 'sk0601': [C(MENU('plant'), '‘유압 설비’를 펼치고'), C(TAB('scenario'), '‘결함 시뮬레이션’을 눌러 주세요'), W(T(U), 15), C(T(f'{U} button[data-act="degrade"]'), '‘쿨러 열화 주입’을 눌러')],
 'sk0602': [LONG(T(STATE, exact='경보 발생'), 180), LONG(T(GO_CASE), 60)],
 'sk0603': [C(TAB('instances'), '‘처리 건’을 눌러'), W(T('#instList .row', contains='냉각 긴급 대응', nth=0), 15), P(T('#instList .row .row-meta', contains='HYD-01', nth=0), '그 아래에 HYD-01'), C(T('#instList .row', contains='냉각 긴급 대응', nth=0, phrase='냉각 긴급 대응', anchor='after'), '눌러서 열어 주세요'),
            LONG(STEP('원인 진단 · 냉각 조치 제안'), 30), P(STEP('원인 진단 · 냉각 조치 제안'), '‘원인 진단 · 냉각 조치 제안’이에요'), LONG(T('#todoPanel .turn h3', contains='승인할까요?'), 180), P(T(G.TURN), '‘내가 할 일’ 카드가')],
 'sk0604': [C(STEP_AI, '‘원인 진단 · 냉각 조치 제안’을 눌러'), W(T(f'{CR} [data-cr-tab="log"]'), 15), C(T(f'{CR} [data-cr-tab="log"]'), '‘실행 기록’을 누르면')],
 'sk0605': [LONG(LOGLINE('스킬 문서를 읽었습니다'), 30), H(LOGLINE('스킬 문서를 읽었습니다'), 'band', '‘스킬 문서를 읽었습니다’라고')],
 # 7절 맞춰 보기
 'sk0701': [H(LOGLINE('원인 진단을 마쳤습니다'), 'band', '‘원인 진단’,'), H(LOGLINE('대안 평가'), 'band', '‘대안 평가’, ‘판단'), H(LOGLINE('판단 제출을 마쳤습니다'), 'band', '‘판단 제출’이 적어')],
 'sk0702': [H({**LOGLINE('원인 진단을 마쳤습니다'), 'phrase': '판단 서비스'}, 'underline', '‘원인 진단’하고 ‘대안'),
            H({**LOGLINE('대안 평가'), 'phrase': '판단 서비스'}, 'underline', '밑에 작은 글씨로 ‘판단', keep=True)],
 # 8절 되돌리기
 'sk0801': [C(T(f'{CR} [data-cr-sheet-close]'), '마치기 전에'), C(MENU('plant'), '‘유압 설비’를 펼치고'), C(TAB('scenario'), '‘결함 시뮬레이션’으로 다시'), W(T(U), 15), C(T(RESTORE), '‘쿨러 복구’를 눌러'), W(T('#scenarioMsg', contains='쿨러 복구'), 15)],
 'sk0802': [], 'sk0803': [],

 # ── 05. 1절 — 포털 홈
 'mp0101': [W(HOME, 20)], 'mp0102': [C(MENU('agents'), '‘AI 에이전트’를 펼치고'), C(TAB('agents'), '‘에이전트 · 스킬’을 누른'), W(T(f'{AGL} > .row'), 15), C(AGROW('냉각 긴급 대응 에이전트'), '‘냉각 긴급 대응 에이전트’를 눌러'), W(AGH2('냉각 긴급 대응 에이전트'), 15),
            P(LINK('지식 그래프'), '‘연결됨’이라고 적힌'), P(LINK('업무 자료'), '업무 자료, 판단'), P(LINK('판단 서비스'), '판단 서비스예요')], 'mp0103': [],
 # 2절 서버 목록
 'mp0201': [C(TAB('mcp'), '‘도구 연결’을 눌러'), W(T('#mcpServers > .row'), 15)],
 'mp0202': [H(T('#mcpServers'), 'box', '가운데 목록에 MCP 서버가'), P(T('#mcpServers > .row .row-meta', nth=0), '이름 밑에는 도구가'), P(SV('지식 그래프'), '아까 본 지식 그래프와'), P(SV('판단 서비스'), '판단 서비스, 업무'), P(SV('업무 자료'), '업무 자료 말고도'), P(SV('정비 업무 자료'), '정비 업무 자료와 구매'), P(SV('구매 업무 자료'), '구매 업무 자료가 더')],
 # 3절 판단 서비스의 도구와 설명
 'mp0301': [C(SV('판단 서비스'), '‘판단 서비스’를 눌러'), W(SVD('판단 서비스'), 15), W(T(TL('diagnose')), 15), H(T('#mcpDetail .pane-title > p', phrase='HTTP 연결'), 'underline', '‘HTTP 연결’이라고'), P(NAME('diagnose'), '맨 위에 ‘원인 진단’이'),
            SCROLL(NAME('evaluate_cards'), '아래로 쭉 내려', top=300), P(NAME('evaluate_cards'), '‘대안 평가’와'), SCROLL(NAME('submit_decision'), '‘판단 제출’도', top=300), P(NAME('submit_decision'), '있어요. 쿨러 경보를'), SCROLL(NAME('diagnose'), '다시 맨 위로', top=260)],
 'mp0302': [C(TRY('diagnose'), '‘써 보기’를 누르고'), W(T(f'{INFO("diagnose")} > summary'), 15), P(T(f'{INFO("diagnose")} > summary', phrase='에이전트가 읽는 설명 · 입력 형식'), '‘에이전트가 읽는 설명'), C(T(f'{INFO("diagnose")} > summary', phrase='에이전트가 읽는 설명 · 입력 형식', anchor='left', dx=-10), '화살표를 눌러서')],
 'mp0303': [SCROLL(T(f'{INFO("diagnose")} > summary'), '이게 판단 서비스가', top=120), H(T(f'{INFO("diagnose")} .mcp-more > p', nth=0), 'box', '보내 준 도구 설명이에요'), P(ARG('diagnose', 'asset'), '그 아래 표를'), H({**ARG('diagnose', 'asset'), 'phrase': '설비 코드 (HYD-01 | HYD-02 | HYD-03)'}, 'band', 'asset에는 설비 코드를'),   # 표가 판보다 넓어 줄 전체는 화면 밖으로 나간다(12-19 리허설)
            H({**ARG('diagnose', 'pattern'), 'phrase': '이상 패턴 코드 (예: COOLER_DEGRADATION'}, 'band', 'pattern에는 어떤 경보가')],
 # 4절 직접 불러 보기
 'mp0401': [C(SV('정비 업무 자료'), '‘정비 업무 자료’를 누르고'), W(SVD('정비 업무 자료'), 15), C(T('#mcpPane .mcp-tool', contains='정비 이력 조회', nth=0, phrase='써 보기'), '‘써 보기’를 눌러 주세요'), W(IN, 15)],
 'mp0402': [P(IN, '설비 코드를 넣는 칸이'), H(T('#mcpPane .mcp-try label', contains='설비', nth=0, phrase='HYD-01 | HYD-02 | HYD-03'), 'underline', '그 위에 괄호'), C(IN, 'HYD-01을 입력하고'), TYPE('HYD-01'), C(RUN, '‘실행해 보기’를 눌러')],
 'mp0403': [LONG(T(RES, contains='결과를 받았습니다'), 30), H(T(RES, phrase='결과를 받았습니다'), 'underline', '‘결과를 받았습니다’라고'), SCROLL(T(f'{RES} h4.mcp-h', contains='records', nth=0), '영어로 적힌 부분은', top=200),
            P(T(f'{RES} h4.mcp-h', contains='records', nth=0), 'records라고 적힌'), H(T(f'{RES} .mcp-rows', nth=0, anchor='below', dx=220), 'box', '여기 보이는 게 1호기')],
 'mp0404': [SCROLL(IN, '이번엔 3호기', top=300), C(IN, '맨 끝 숫자를 3으로'), ['clear', IN], TYPE('HYD-03'), C(RUN, '‘실행해 보기’를 다시'), LONG(T(RES, contains='HYD-03'), 30), SCROLL(T(f'{RES} h4.mcp-h', contains='records', nth=0), 'records 표까지', top=200), H(T(f'{RES} .mcp-rows', nth=0, anchor='below', dx=220), 'box', '3호기 정비 이력이 나왔네요')],
 # 5절 없는 설비
 'mp0501': [SCROLL(IN, '그럼 여기에 없는', top=300), C(IN, '맨 끝 숫자를 9로'), ['clear', IN], TYPE('HYD-09'), C(RUN, '‘실행해 보기’를 눌러 보세요'), LONG(T(RES, contains='도구가 오류를 돌려줬습니다'), 30)],
 'mp0502': [H(T(RES, phrase='도구가 오류를 돌려줬습니다'), 'underline', '‘도구가 오류를 돌려줬습니다’라고'), H(T(f'{RES} .mcp-shape', phrase='그 대상의 자료가 없습니다'), 'band', '9호기 자료가 없다고'),
            H(T(f'{RES} .mcp-shape', phrase='HYD-01 · HYD-02 · HYD-03'), 'band', '어떤 설비 코드를 쓸 수', keep=True)],
 'mp0503': [],
 # 6절 써 볼 수 없는 도구
 'mp0601': [C(SV('판단 서비스'), '‘판단 서비스’를 다시 누르고'), W(SVD('판단 서비스'), 15), SCROLL(NAME('submit_decision'), '오른쪽에 있는 도구 목록을', top=260), H(T(f'{TL("submit_decision")} .mcp-tool-head .tag'), 'box', '‘써 보기 불가’라고 적혀'),
            P(T(f'{TL("submit_decision")} [data-try]', anchor='left', dx=-14), '‘써 보기’ 단추도'), H(T(f'{TL("submit_decision")} .mcp-why'), 'band', '바로 아래에 이유가')],
 'mp0602': [SCROLL(T('#mcpPane .mcp-tool', contains='구매 판단 등록', nth=0), '조금 더 내려', top=300), P(T('#mcpPane .mcp-tool .mcp-tool-head b', contains='구매 판단 등록', nth=0), '‘구매 판단 등록’도')],
 'mp0603': [],
 # 7절 호출 기록
 'mp0701': [SCROLL(T('#mcpDetail [data-mcp-tab="calls"]'), '화면을 다시 맨 위로', top=200), C(T('#mcpDetail [data-mcp-tab="calls"]'), '‘호출 기록’을 눌러'), W(T(CALL), 15), P(T(f'{CALL} .line-text > b'), '맨 위에 있는 게')],
 'mp0702': [P(T(f'{CALL} .line-text > b'), '여러 도구를 부른'), P(T('#mcpCallTool'), '위쪽에 ‘도구’ 바로'), ['select', T('#mcpCallTool'), 'diagnose', {'at': '‘원인 진단’을 골라'}], W(T(CALL, contains='원인 진단'), 15),
            H(T(f'{CALL} .line-sub'), 'underline', '‘냉각 긴급 대응’이라고 적힌'), H(T(f'{CALL} dd code', nth=0, phrase='HYD-01'), 'band', 'asset에는 1호기'), H(T(f'{CALL} dd code', nth=0, phrase='COOLER_DEGRADATION'), 'band', 'pattern에는 쿨러'), P(T(f'{CALL} dd code', nth=1), '그 아래 ‘결과’에')],
 'mp0703': [C(T(f'{CALL} .mcp-call-acts a'), '‘처리 건에서 보기’를'), LONG(T(f'{CR} [data-cr-tab="log"]'), 30), C(T(f'{CR} [data-cr-tab="log"]'), '‘실행 기록’을 눌러'), W(LOGLINE('원인 진단을 마쳤습니다'), 15), H(LOGLINE('원인 진단을 마쳤습니다'), 'band', '‘원인 진단을 마쳤습니다’라고')],
 'mp0704': [H(LOGLINE('스킬 문서를 읽었습니다'), 'box', '바로 윗줄을')],
 # 8절 묶기
 'mp0801': [C(T(f'{CR} [data-cr-sheet-close]'), '이번 시간에 본')], 'mp0802': [],
}
G.AFTER = {
 'sk0101': '큐', 'sk0102': '큐', 'sk0103': '구간', 'sk0201': '큐', 'sk0202': '결과 뒤', 'sk0203': '구간', 'sk0301': '결과 뒤', 'sk0302': '큐', 'sk0303': '큐', 'sk0304': '잇기', 'sk0305': '구간',
 'sk0401': '큐', 'sk0402': '큐', 'sk0403': '구간', 'sk0501': '결과 뒤', 'sk0502': '큐', 'sk0503': '큐', 'sk0504': '구간', 'sk0601': '큐', 'sk0602': '결과 뒤', 'sk0603': '결과 뒤', 'sk0604': '결과 뒤', 'sk0605': '구간',
 'sk0701': '큐', 'sk0702': '구간', 'sk0801': '큐', 'sk0802': '큐',
 'mp0101': '큐', 'mp0102': '큐', 'mp0103': '구간', 'mp0201': '결과 뒤', 'mp0202': '구간', 'mp0301': '큐', 'mp0302': '결과 뒤', 'mp0303': '구간', 'mp0401': '결과 뒤', 'mp0402': '큐', 'mp0403': '큐', 'mp0404': '구간',
 'mp0501': '결과 뒤', 'mp0502': '큐', 'mp0503': '구간', 'mp0601': '큐', 'mp0602': '큐', 'mp0603': '구간', 'mp0701': '큐', 'mp0702': '큐', 'mp0703': '큐', 'mp0704': '구간', 'mp0801': '큐',
}

if __name__ == '__main__':
    G.main()
