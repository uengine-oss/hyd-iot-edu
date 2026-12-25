"""프로세스 파트 복습의 새 화면(2026-12-23). 장마다 결론 하나를 가장 크게 보이고, 화면을 나누는 방법과 진하기를 장마다 다르게 한다. BPMN 기호(얇은 시작 · 굵은 끝 · 점선 시계 · 빗금)는 9회차 교재의 조각(구)을 그대로 쓴다."""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from 새그림 import *   # noqa: E402,F401,F403
from 새그림 import Fig, 옅은글, 흐린글, 흐린선, 화, 알약, 원글, 판  # noqa: E402,F401
from 조각 import 빌림   # noqa: E402
구, _그림2 = 빌림('day09', '그림2')      # BPMN 기호와 배달 주문 그림은 9회차 교재의 것을 그대로 쓴다
옅남, 옅파 = '#22395C', '#5E9BD8'


def _속(f, x, y, r, 무엇, 배=1.0):
    """흰 동그라미 안에 누구인지. 에이전트 · 운전원 · 시스템."""
    f.add(circle(x, y, r, fill=WHITE, stroke='none', sw=0))
    k = r / 60 * 배
    f.add({'에이전트': lambda: 로봇(x, y + 5 * k, 1.15 * k), '운전원': lambda: 구.운전원(x, y + 2 * k, 1.12 * k), '시스템': lambda: 아이콘('server-2', x, y, 70 * k, NAVY, 1.9)}[무엇]())


def 기다림():
    """띠 셋. 파란 토막이 일한 시간, 옅은 토막이 기다린 시간. 가운데는 일을 두 배로 빨리 해도 거의 그대로, 맨 아래는 기다림을 반으로 줄여 훨씬 짧다."""
    f = Fig('새_기다림.svg')
    def 띠(y, 일, 쉼, h, 옅):
        x = 312
        for i in range(4):
            f.add(rect(x, y, 일, h, 10, fill=BLUE, stroke='none', sw=0)); x += 일
            if i < 3:
                f.add(rect(x + 4, y, 쉼 - 8, h, 10, fill=옅, stroke='none', sw=0)); x += 쉼
        return x
    f.add(면(0, 0, 1200, 196, LIGHT), 면(0, 344, 1200, 167, NAVY))
    띠(80, 30, 250, 86, '#CBD6E2'); 띠(230, 15, 250, 80, '#CBD6E2'); 띠(384, 30, 125, 86, '#8FA3BD')
    f.lab('일 하나', '', 30, 123, 280, t=28, al='l', mid=True).lab('일한 시간', '', 340, 42, 160, t=19, tc=BLUE, mid=True).lab('기다린 시간', '', 467, 123, 220, t=20, mid=True)
    f.lab('일을 두 배로 빨리', '거의 그대로', 30, 270, 284, t=22, d=20, al='l', mid=True)
    f.lab('기다림을 // 반으로', '', 30, 427, 280, t=26, al='l', tc=WHITE, mid=True).lab('훨씬 짧다', '', 850, 427, 330, t=40, al='l', tc=WHITE, mid=True)
    return f


def 프로세스란():
    """파란 면 하나에 경보에서 온도까지 다섯 동그라미가 이어진다. 에이전트 아래의 짧은 괄호는 작업 하나, 전체를 덮는 긴 괄호가 프로세스다."""
    f = Fig('새_프로세스란.svg')
    f.add(면(0, 0, 1200, 392, BLUE))
    X = (120, 380, 600, 820, 1080)
    f.add(line(X[0], 104, X[4], 104, stroke=SKY, sw=9), [head((a + b) / 2 + 12, 104, 0, SKY, 28) for a, b in zip(X, X[1:])])
    f.add(circle(X[0], 104, 66, fill=NAVY, stroke='none', sw=0), 아이콘('bell-ringing', X[0], 104, 72, WHITE, 1.9))
    for x, 누 in zip(X[1:4], ('에이전트', '운전원', '시스템')):
        _속(f, x, 104, 64, 누)
    f.add(circle(X[4], 104, 66, fill=WHITE, stroke='none', sw=0), 구.온도계(X[4] - 10, 58, 68, .4, w=22), 화(X[4] + 30, 78, X[4] + 30, 126, BLUE, 6, 18))
    for x, 말 in zip(X, ('경보가 울렸다', '추천', '승인', '명령', '온도가 내려갔다')):
        f.lab(말, '', x, 182, 240, t=20.5, tc=WHITE)
    f.add(path('M306 230 L306 246 L454 246 L454 230', stroke=SKY, sw=6)).lab('작업 하나', '', 380, 250, 200, t=19, tc=옅은글)
    f.add(path('M56 234 L56 306 L1144 306 L1144 234', stroke=WHITE, sw=8)).lab('프로세스', '', 600, 314, 400, t=36, tc=WHITE)
    for k, (아, 말) in enumerate((('tool', '정기 정비'), ('shopping-cart', '예비품 구매'), ('school', '휴학 신청'))):
        x = k * 407
        f.add(면(x, 412, 386, 99, LIGHT, 20), 아이콘(아, x + 80, 461, 54, NAVY, 2))
        f.lab(말, '', x + 124, 461, 250, t=24, al='l', mid=True)
    return f


def 코드에넣으면():
    """왼쪽 남색 코드 창에 하는 일 하나와, 파랗게 묶인 순서 셋. 오른쪽은 그래서 번거로운 세 가지가 번호와 큰 글로."""
    f = Fig('새_코드에넣으면.svg')
    f.add(면(0, 0, 500, 511, NAVY))
    f.lab('에이전트 코드', '', 250, 40, 460, t=24, tc=WHITE, mid=True)
    f.add(판(28, 78, 444, 88, 옅남, 16), 판(28, 184, 444, 300, BLUE, 20))
    f.lab('원인을 찾아 추천한다', '', 250, 122, 430, t=23, tc=옅은글, mid=True)
    for k, 말 in enumerate(('멈추고 묻는다', '승인을 기다린다', '명령을 보낸다')):
        f.lab(말, '', 166, 262 + k * 72, 300, t=24, al='l', tc=WHITE, mid=True)
    f.lab('순서', '', 92, 334, 130, t=29, tc=WHITE, mid=True).add(line(152, 212, 152, 456, stroke=SKY, sw=4))
    for k, (말, 뜻) in enumerate((('바뀌면 코드를 고친다', '시험하고 다시 올린다'), ('기다리는 코드를 또 짠다', '사람에게 묻는 에이전트마다'), ('어디까지 왔는지 안 보인다', '기록이 세 군데에 있다'))):
        y = 85 + k * 170
        f.add(circle(580, y, 38, fill=BLUE, stroke='none', sw=0), 아이콘(f'number-{k + 1}', 580, y, 48, WHITE, 2.8))
        f.lab(말, 뜻, 644, y, 554, t=30, d=21, al='l', mid=True)
        if k < 2:
            f.add(line(540, y + 85, 1200, y + 85, stroke=GREY, sw=2.5))
    return f


def 넷은다르다():
    """왼쪽 옅은 면은 작업 하나 안에서 쓰는 셋. 오른쪽 파란 면은 네모와 네모 사이의 화살표가 가장 굵고, 그것이 프로세스다."""
    f = Fig('새_넷은다르다.svg')
    f.add(면(0, 0, 670, 511, LIGHT), 면(690, 0, 510, 511, BLUE))
    f.lab('작업 하나의 안쪽', '', 335, 34, 600, t=31, tc=MUTED)
    for k, (아, 이, 뜻) in enumerate((('list-numbers', 'SOP', '사람이 / 따라 한다'), ('book', '스킬', '에이전트가 / 읽는다'), ('table', '결정표', '값을 넣으면 / 답이 나온다'))):
        x = 118 + k * 217
        f.add(circle(x, 214, 76, fill=WHITE, stroke='none', sw=0), 아이콘(아, x, 214, 90, NAVY, 1.7))
        f.lab(이, 뜻, x, 322, 214, t=28, d=20)
    f.lab('작업과 작업 사이', '', 945, 34, 500, t=31, tc=옅은글)
    f.add(rect(722, 166, 130, 96, 18, fill=WHITE, stroke='none', sw=0), rect(1040, 166, 130, 96, 18, fill=WHITE, stroke='none', sw=0), 화(866, 214, 1026, 214, WHITE, 18, 50))
    f.lab('작업', '', 787, 214, 130, t=22, mid=True).lab('작업', '', 1105, 214, 130, t=22, mid=True)
    f.lab('프로세스', '끝나면 누구에게, 늦으면 어떻게', 945, 322, 500, t=46, d=21, tc=WHITE, dc=옅은글)
    return f


def 순서를꺼내면():
    """왼쪽은 에이전트가 진단과 순서를 다 이고 있다. 오른쪽 파란 면은 순서가 맨 위에 따로 있고, 남색 프로세스 엔진이 그것을 읽어 아래 셋에게 넘긴다. 셋은 저마다 제 일만 한다."""
    f = Fig('새_순서를꺼내면.svg')
    f.add(면(0, 0, 360, 511, LIGHT))
    알약(f, 180, 92, 260, 84, '순서', BLUE, WHITE, 27, r=16)
    알약(f, 180, 184, 260, 84, '진단', NAVY, WHITE, 27, r=16)
    f.add(로봇(180, 330, 1.9)).lab('혼자 다 챙긴다', '', 180, 422, 350, t=26, tc=MUTED)
    f.add(면(424, 0, 776, 511, BLUE), 화(368, 256, 414, 256, NAVY, 8, 24), 판(452, 22, 720, 112, WHITE, 22))
    f.add(rect(482, 58, 40, 40, 8, fill=BLUE, stroke='none', sw=0), rect(576, 58, 40, 40, 8, fill=BLUE, stroke='none', sw=0), 화(526, 78, 570, 78, BLUE, 6, 18))
    f.lab('순서', '누가 먼저, 누구를 기다리나, 늦으면 어떻게', 636, 78, 534, t=31, d=18, al='l', tc=BLUE, mid=True)
    f.add(line(812, 134, 812, 160, stroke=SKY, sw=7), line(562, 230, 1062, 230, stroke=SKY, sw=7), [line(x, 230, x, 262, stroke=SKY, sw=7) for x in (562, 812, 1062)], line(812, 216, 812, 230, stroke=SKY, sw=7), rect(642, 158, 340, 62, 31, fill=NAVY, stroke='none', sw=0), 아이콘('settings', 690, 189, 42, SKY, 2.2))
    f.lab('프로세스 엔진', '', 838, 189, 260, t=24, tc=WHITE, mid=True)
    for x, 누, 말 in ((562, '에이전트', '진단만'), (812, '운전원', '승인만'), (1062, '시스템', '명령과 // 온도 재기만')):
        _속(f, x, 324, 64, 누)
        f.lab(말, '', x, 446, 250, t=24, tc=WHITE, mid=True)
    return f


def 다섯가지():
    """다섯 줄. 왼쪽은 파란 이름과 물음, 오른쪽 남색 기둥은 휴학 신청에서의 답."""
    f = Fig('새_다섯가지.svg')
    f.add(면(730, 0, 470, 511, NAVY))
    f.lab('휴학 신청이라면', '', 965, 34, 440, t=22, tc=SKY, mid=True)
    for k, (이, 물, 답) in enumerate((('시작 조건', '무슨 일이 생기면 시작하나?', '신청서를 낸다'), ('입력', '시작할 때 무엇을 받나?', '학번, 휴학하려는 이유'), ('맡는 쪽', '누가 무엇을 맡나?', '학과 검토, 교무처 승인'), ('출력', '하고 나면 무엇이 남나?', '휴학 처리 기록'), ('완료 조건', '언제 끝났다고 보나?', '학생이 결과를 받았다'))):
        y = 106 + k * 89
        f.add(circle(36, y, 30, fill=BLUE, stroke='none', sw=0), 아이콘(f'number-{k + 1}', 36, y, 38, WHITE, 2.8))
        f.lab(이, '', 84, y, 220, t=27, al='l', tc=BLUE, mid=True).lab('', 물, 300, y, 420, d=21, al='l', dc=NAVY, mid=True).lab(답, '', 762, y, 432, t=23, al='l', tc=WHITE, mid=True)
        if k < 4:
            f.add(line(0, y + 44.5, 706, y + 44.5, stroke=GREY, sw=2.5), line(762, y + 44.5, 1168, y + 44.5, stroke='#4A5F80', sw=2))
    f.lab('', '다섯 가지 물음', 0, 34, 400, d=20, al='l', mid=True)
    return f


def 기호여섯():
    """위 왼쪽 사람과 오른쪽 프로그램이 가운데 그림 한 장을 함께 읽는다. 아래 남색 띠에 흰 기호 여섯."""
    f = Fig('새_기호여섯.svg')
    f.add(poly([(196, 116), (340, 6), (340, 256)], fill=PALE), poly([(1004, 116), (860, 6), (860, 256)], fill=PALE), 구.운전원(110, 106, 1.45))
    f.add(rect(1010, 42, 168, 116, 14, fill=NAVY, stroke='none', sw=0), rect(1082, 156, 24, 28, 0, fill=NAVY, stroke='none', sw=0), rect(1046, 182, 96, 12, 6, fill=NAVY, stroke='none', sw=0), 아이콘('route', 1094, 100, 72, SKY, 2.2))
    f.lab('사람', '순서를 확인한다', 112, 196, 224, t=24, d=16.5).lab('프로그램', '일을 넘겨준다', 1094, 198, 212, t=24, d=16.5)
    f.add(종이(330, 3, 540, 256, 34, edge=BLUE, sw=5), 구.시작원(380, 134, 26, True, NAVY), 구.화살([(410, 134), (434, 134)], NAVY, 5, 16), 구.화살([(566, 134), (590, 134)], NAVY, 5, 16), 구.화살([(726, 134), (748, 134)], NAVY, 5, 16), 구.마름모(780, 134, 30, NAVY))
    구.상자(f, 438, 88, 126, 92, '진단', '', NAVY, 21); 구.상자(f, 594, 88, 130, 92, '승인', 'user', NAVY, 21)
    f.add(구.화살([(780, 102), (780, 68), (806, 68)], NAVY, 5, 15), 구.화살([(780, 166), (780, 204), (806, 204)], NAVY, 5, 15), 구.빗금(780, 184, True, NAVY, .8), 구.끝원(832, 68, 20), 구.끝원(832, 204, 20))
    f.add(면(0, 282, 1200, 229, NAVY))
    X = [118, 322, 512, 706, 900, 1092]; y = 362
    f.add(circle(X[0] - 38, y, 31, fill='none', stroke=WHITE, sw=4), circle(X[0] + 38, y, 27, fill='none', stroke=WHITE, sw=12), rect(X[1] - 58, y - 38, 116, 76, 14, fill='none', stroke=WHITE, sw=5), poly([(X[2], y - 48), (X[2] + 48, y), (X[2], y + 48), (X[2] - 48, y)], fill='none', stroke=WHITE, sw=5), 아이콘('x', X[2], y, 46, WHITE, 2.8), 화(X[3] - 62, y, X[3] + 60, y, WHITE, 7, 26))
    f.add(rect(X[4] - 64, y - 40, 128, 80, 8, fill='none', stroke=WHITE, sw=5), line(X[4] - 38, y - 40, X[4] - 38, y + 40, stroke=WHITE, sw=4), line(X[4] - 38, y, X[4] + 64, y, stroke=WHITE, sw=4))
    f.add(circle(X[5], y, 43, fill='none', stroke=WHITE, sw=4.5, stroke_dasharray='9 7'), circle(X[5], y, 33, fill='none', stroke=WHITE, sw=4.5, stroke_dasharray='7 6'), line(X[5], y, X[5], y - 20, stroke=WHITE, sw=5), line(X[5], y, X[5] + 15, y + 6, stroke=WHITE, sw=5))
    for x, 말, 뜻 in zip(X, ('동그라미', '네모', '마름모', '화살표', '레인', '시계'), ('얇으면 시작, 굵으면 끝', '맡아서 하는 일', '길이 갈린다', '순서', '누가 하나', '늦으면')):
        f.lab(말, 뜻, x, 424, 236 if x == X[0] else 198, t=24, d=15 if x == X[0] else 18, tc=WHITE, dc=옅은글)
    return f


def 배달토큰():
    """9회차 정본의 배달 주문 그림에 토큰(파란 점)을 얹었다. 토큰은 「주문 받기」 네모 안에 있다."""
    f = _그림2.s36()
    f.add(circle(334, 287, 12, fill=BLUE, stroke=SKY, sw=4))
    return f


def 정하는건사람():
    """왼쪽 큰 파란 네모에서 운전원이 네 가지 가운데 하나를 고른다. 네모에서 나가는 화살표는 하나이고, 그 위에 남긴 답이 얹혀 있다. 마름모는 그 답만 읽고 한 길로 보낸다."""
    f = Fig('새_정하는건사람.svg')
    f.add(면(0, 0, 500, 511, BLUE)); _속(f, 82, 78, 52, '운전원')
    f.lab('운전원 승인', '', 156, 58, 340, t=30, al='l', tc=WHITE, mid=True).lab('', '여기서 정한다', 156, 102, 330, d=21, al='l', dc=옅은글, mid=True)
    for k, 말 in enumerate(('추천한 그대로 승인', '다른 안을 골라 승인', '값을 고쳐서 승인')):
        f.add(판(28, 156 + k * 80, 444, 70, WHITE, 14))
        f.lab(말, '', 56, 191 + k * 80, 400, t=24, al='l', mid=True)
    f.add(판(28, 410, 444, 74, NAVY, 14))
    f.lab('반려', '', 56, 447, 400, t=24, al='l', tc=WHITE, mid=True)
    f.add(화(508, 300, 716, 300, NAVY, 9, 28), 구.마름모(806, 300, 82, NAVY))
    f.lab('남긴 답', '승인이나 반려', 606, 240, 190, t=24, d=18, tc=BLUE, mid=True).lab('답만 읽는다', '', 806, 136, 280, t=30, tc=BLUE, mid=True).lab('승인?', '', 806, 190, 120, t=20, mid=True)
    f.add(구.화살([(892, 300), (940, 300), (940, 190), (984, 190)], BLUE, 8, 26), 구.화살([(806, 386), (806, 440), (984, 440)], NAVY, 7, 24), 구.빗금(806, 408, True, NAVY, 1.3))
    f.add(면(996, 130, 204, 120, PALE, 18), 면(996, 380, 204, 120, LIGHT, 18))
    f.lab('승인한 길', '', 1098, 190, 202, t=24, tc=BLUE, mid=True).lab('승인이 // 아닌 길', '', 1098, 440, 202, t=22, mid=True)
    return f


def 점선과실선():
    """맨 위 큰 물음. 왼쪽 옅은 면은 점선 시계라 네모 안 토큰이 그대로 있고, 오른쪽 남색 면은 실선 시계라 토큰이 떠나고 없다."""
    f = Fig('새_점선과실선.svg')
    f.lab('시간이 지나면 그만 기다려도 되나?', '', 600, 34, 1100, t=31, mid=True)
    f.add(면(0, 78, 590, 433, PALE), 면(610, 78, 590, 433, NAVY))
    for x, 답, 말, 이, 예, 진 in ((0, '안 된다', '점선: 계속 기다린다', '운전원 승인', '생산관리자에게 알린다', 0), (610, '된다', '실선: 그만둔다', '은행 앱 쓰기', '로그아웃된다', 1)):
        f.lab(답, '', x + 295, 98, 560, t=22, tc=SKY if 진 else MUTED).lab(말, '', x + 295, 138, 580, t=33, tc=WHITE if 진 else BLUE)
        f.add(rect(x + 56, 232, 318, 148, 24, fill=WHITE, stroke=BLUE if not 진 else SKY, sw=6))
        f.lab(이, '', x + 234, 292, 250, t=23, mid=True)
        f.add(circle(x + 94, 292, 21, fill='#E3E8EF' if 진 else BLUE, stroke='none' if 진 else SKY, sw=0 if 진 else 5))
        f.add(구.시계(x + 340, 380, 46, not 진, BLUE), 화(x + 396, 380, x + 462, 380, WHITE if 진 else BLUE, 8, 26), circle(x + 500, 380, 24, fill=BLUE, stroke=SKY, sw=6))
        f.lab(예, '', x + 295, 440, 570, t=25, tc=WHITE if 진 else NAVY)
    return f


def 그리는순서():
    """같은 그림에 세 번 더해 간다. 줄 셋을 나누고, 이름 붙인 시작과 끝을 놓고, 사이를 채운다. 셋째가 가장 크고 네모마다 이름이 있다. 새로 그린 것이 파랗다."""
    f = Fig('새_그리는순서.svg')
    A, B, C = (0, 208), (222, 294), (530, 670)
    for i, ((x, w), 말, 뜻) in enumerate(zip((A, B, C), ('줄을 나눈다', '시작과 끝을 놓는다', '사이를 채운다'), ('맡는 쪽', '시작 조건, 완료 조건', '작업, 갈림길, 시계'))):
        f.add(circle(x + 26, 46, 26, fill=BLUE, stroke='none', sw=0), 아이콘(f'number-{i + 1}', x + 26, 46, 34, WHITE, 2.8))
        f.lab(말, 뜻, x + 56, 46, (152, 240, 500)[i], t=(17, 18, 25)[i], d=15 if i < 2 else 19, al='l', mid=True)
        for j in range(3):
            f.add(면(x, 104 + j * 137, w, 131, PALE if i == 0 else LIGHT, 18))
    Y = (170, 307, 444)
    f.add(로봇(48, Y[0] + 5, .92), 구.운전원(48, Y[1] + 2, .92), 아이콘('server-2', 48, Y[2], 62, NAVY, 1.8))
    for y, 말 in zip(Y, ('AI // 에이전트', '담당자', '시스템')):
        f.lab(말, '', 86, y, 122, t=17, al='l', mid=True)
    for x, c in ((B[0], BLUE), (C[0], MUTED)):
        f.add(구.시작원(x + 40, Y[0], 25, True, c))
    for y, 이 in ((Y[2] - 32, '처리 완료'), (Y[2] + 32, '반려 종결')):
        f.add(구.끝원(B[0] + 258, y, 21, BLUE), 구.끝원(1040, y, 21, MUTED))
        f.lab(이, '', B[0] + 230, y, 150, t=18, al='r', tc=BLUE, mid=True).lab(이, '', 1066, y, 134, t=17, al='l', tc=MUTED, mid=True)
    길 = lambda *ps: 구.화살(list(ps), BLUE, 5, 15)      # noqa: E731
    네모 = lambda x, y, w, h, 말, t=17: (f.add(rect(x - w / 2, y - h / 2, w, h, 11, fill=WHITE, stroke=BLUE, sw=4.5)), f.lab(말, '', x, y, w + 24, t=t, mid=True))      # noqa: E731
    f.add(길((598, Y[0]), (640, Y[0])), 길((700, Y[0] + 36), (700, Y[1] - 50)), 길((760, Y[1] - 12), (788, Y[1] - 12)), 구.마름모(820, Y[1] - 12, 28, BLUE))
    f.add(길((850, Y[1] - 12), (882, Y[1] - 12), (882, Y[2] - 60)), 길((820, Y[1] + 18), (820, Y[2] + 32), (928, Y[2] + 32)), 구.빗금(820, Y[1] + 42, True, BLUE, 1))
    f.add(길((914, Y[2] - 32), (930, Y[2] - 32)), 길((1002, Y[2] - 32), (1016, Y[2] - 32)), 길((1002, Y[2] + 32), (1016, Y[2] + 32)))
    네모(700, Y[0], 116, 68, '진단', 20); 네모(700, Y[1] - 12, 116, 68, '승인', 20)
    네모(880, Y[2] - 32, 68, 50, '명령', 16); 네모(966, Y[2] - 32, 68, 50, '보고', 16); 네모(966, Y[2] + 32, 68, 50, '보고', 16)
    f.add(길((664, Y[1] + 44), (664, Y[2] - 60)), 길((664, Y[2] - 4), (664, Y[2] + 10)), 구.끝원(664, Y[2] + 32, 18, BLUE), 구.시계(664, Y[1] + 22, 21))
    네모(664, Y[2] - 32, 84, 50, '알림', 16)
    f.lab('알림 보냄', '', 688, Y[2] + 32, 126, t=16, al='l', tc=BLUE, mid=True)
    return f


def 엔진():
    """왼쪽 그림 두 장이 가운데 큰 톱니로 들어가고, 오른쪽 셋에게 일이 나간다. 엔진은 읽고, 맡기고, 옮긴다."""
    f = Fig('새_엔진.svg')
    f.add(구.작은그림(3, 3, 216, 184, BLUE), 구.작은그림(3, 270, 216, 184, MUTED, 꼴='곧게'))
    f.lab('쿨러 경보', '', 111, 196, 240, t=21, tc=BLUE).lab('휴학 신청', '', 111, 463, 240, t=21, tc=MUTED)
    f.add(화(236, 112, 326, 180, BLUE, 9, 28), line(236, 366, 300, 319, stroke=흐린선, sw=7, stroke_dasharray='13 11'), head(322, 303, math.atan2(-47, 64), 흐린선, 26))
    f.lab('등록, // 확인, // 배포', '', 300, 58, 120, t=18, tc=BLUE, mid=True)
    f.add(circle(594, 255, 252, fill=NAVY, stroke='none', sw=0), 아이콘('settings', 594, 142, 160, SKY, 1.5))
    f.lab('프로세스 엔진', '', 594, 232, 420, t=35, tc=WHITE).lab('읽고, 맡기고, 옮긴다', '', 594, 326, 440, t=27, tc=SKY, mid=True).lab('', '쿨러 얘기는 없다', 594, 392, 340, d=21, dc=옅은글, mid=True)
    for y, 누, 말 in ((84, '에이전트', '진단'), (255, '운전원', '승인'), (426, '시스템', '냉각 명령')):
        f.add(화(850 if y == 255 else 822, 255 + (y - 255) * .62, 902, 255 + (y - 255) * .92, BLUE, 8, 26), circle(980, y, 68, fill=PALE, stroke='none', sw=0))
        f.add(로봇(980, y + 5, 1.25) if 누 == '에이전트' else 구.운전원(980, y + 2, 1.15) if 누 == '운전원' else 아이콘('server-2', 980, y, 78, NAVY, 1.8))
        f.lab(말, '', 1060, y, 150 if y < 400 else 142, t=25 if y < 400 else 20, al='l', mid=True)
    return f


def 건마다():
    """왼쪽 파란 면에 순서 한 장. 오른쪽에 세 건이 저마다 굵은 줄을 타고, 토큰이 다른 자리에 있다."""
    f = Fig('새_건마다.svg')
    f.add(면(0, 0, 330, 511, BLUE), 구.작은그림(55, 60, 220, 226, BLUE))
    f.lab('순서는 한 장', '프로세스 정의 · 판본 1', 165, 330, 328, t=32, d=18.5, tc=WHITE, dc=옅은글)
    X = (600, 776, 952, 1128)
    for x, 말 in zip(X, ('진단', '승인', '명령', '보고')):
        f.lab(말, '', x, 34, 92, t=22, tc=MUTED, mid=True)
    f.lab('', '프로세스 인스턴스', 346, 34, 200, d=15.5, al='l', mid=True)
    for k, (말, 뜻, 온) in enumerate((('1호기 건', '승인할 차례', 1), ('2호기 건', '방금 열렸다', 0), ('3호기 건', '끝났다', 3))):
        y = 124 + k * 128
        f.add(면(350, y - 58, 850, 116, LIGHT if k < 2 else PALE, 22))
        f.add(아이콘('notes', 386, y, 40, BLUE, 2))
        f.lab(말, 뜻, 414, y, 172, t=22, d=16.5, al='l', mid=True)
        f.add(line(X[0], y, X[3], y, stroke=흐린선, sw=10), line(X[0], y, X[온], y, stroke=SKY, sw=12) if 온 else [])
        f.add([circle(x, y, 15, fill=SKY if i < 온 else WHITE, stroke=SKY if i < 온 else 흐린선, sw=5) for i, x in enumerate(X) if i != 온])
        f.add([circle(X[3], y, 32, fill=NAVY, stroke='none', sw=0), 아이콘('check', X[3], y, 42, WHITE, 3)] if 온 == 3 else [circle(X[온], y, 34, fill=BLUE, stroke=SKY, sw=10)])
    f.add(아이콘('notes', 386, 476, 42, BLUE, 2))
    f.lab('건마다 따로 적는 메모장: 프로세스 변수', '', 422, 476, 760, t=22, al='l', mid=True)
    return f


def 묻는차례():
    """시작 동그라미에서 끝 동그라미까지 굵은 길 하나. 윗줄에 셋, 돌아 내려와 아랫줄에도 왼쪽부터 셋. 여섯 번째가 남색이다."""
    f = Fig('새_묻는차례.svg')
    f.add(path('M40 74 L1124 74 Q1170 74 1170 120 L1170 188 Q1170 234 1124 234 L76 234 Q30 234 30 274 Q30 314 76 314 L1150 314', stroke=SKY, sw=11))
    f.add(circle(40, 74, 28, fill=WHITE, stroke=NAVY, sw=5), circle(1156, 314, 25, fill=WHITE, stroke=NAVY, sw=12), head(1120, 314, 0, SKY, 36), head(600, 234, math.pi, SKY, 34), head(442, 74, 0, SKY, 34), head(782, 74, 0, SKY, 34), head(442, 314, 0, SKY, 34), head(782, 314, 0, SKY, 34))
    for k, (말, 뜻) in enumerate((('순서를 꺼낼 만한가?', '여러 건이 몰리나'), ('다섯 가지 답은?', '시작부터 끝까지'), ('어디서 오래 멈추나?', '거기부터 바꾼다'), ('안 되면? 늦으면?', '그 길도 끝까지 그린다'), ('잘됐는지 뭘로 아나?', '재는 일도 네모로'), ('되돌릴 수 없는 일은?', '승인한 길로만'))):
        x, y = 254 + (k % 3) * 340, 74 if k < 3 else 314
        f.add(circle(x, y, 48, fill=NAVY if k == 5 else BLUE, stroke=WHITE, sw=8), 아이콘(f'number-{k + 1}', x, y, 58, WHITE, 2.6))
        f.lab(말, 뜻, x, y + (54 if k < 3 else 60), 338, t=24, d=20)
    return f


FIGS = {k: v for k, v in globals().items() if callable(v) and getattr(v, '__module__', '') == __name__ and k[0] != '_'}
