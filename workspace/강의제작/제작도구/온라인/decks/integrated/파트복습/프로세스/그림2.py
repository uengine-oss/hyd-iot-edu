"""색을 덜고 그림이 장면을 말하게 지은 그림(사용자 「너무 색이 과하게 아닌가」). 바탕은 희거나 옅은 면 하나이고, 진한 파랑은 그 장이 짚을 한 군데에만 쓴다. 교재.py가 부르는 그림은 「이름들」에 이름을 넣어야 쓰인다."""
import math  # noqa: F401
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from 새그림 import *   # noqa: E402,F401,F403
from 새그림 import Fig, 흐린선, 흐린글, 화, 알약, 원글, 판, 사물  # noqa: E402,F401
import 그림1 as 앞   # noqa: E402


이름들 = ('AI가그린그림', '되묻기', '기다리는일', '기다림', '프로세스란', '기호여섯', '점선과실선', '건마다', '판단과순서', '끝났나잘됐나', '줄에놓는쪽', '물어볼자리', '배달토큰', '넷은다르다', '그리는순서')
구 = 앞.구


def AI가그린그림():
    """두 줄 모두 옅은 바탕에 선으로 그린 그림. 위는 승인 없이 팬이 돌아 손보던 사람이 위험하고, 아래는 운전원이 반려했는데도 팬이 돈다. 빠진 자리만 파란 꼬리표다."""
    f = Fig('옅은_AI가그린그림.svg')
    for y, 색, 제, 결, 없, m in ((0, LIGHT, 'AI가 그려 왔다', '승인 없이 팬이 돈다', '승인이 없다', 432), (264, LIGHT, '승인을 넣었다', '반려해도 팬이 돈다', '마름모가 없다', 536)):
        c = y + 156
        f.add(면(0, y, 1200, 247, 색))
        f.lab(제, '', 34, y + 36, 320, t=23, al='l', mid=True)
        f.add(구.시작원(58, c, 26, True, NAVY), 화(88, c, 106, c, NAVY, 5, 17), 화(768, c, 818, c, NAVY, 5, 19), 구.끝원(848, c, 26))
        f.add(화(262, c, 296 if y else 606, c, NAVY, 5, 19), 화(464, c, 606, c, NAVY, 5, 19) if y else [])
        for x, w, 말, 종 in ((112, 150, '원인 진단', ''), *(((300, 164, '운전원 승인', 'user'),) if y else ()), (612, 156, '냉각 명령', 'service')):
            구.상자(f, x, c - 50, w, 104, 말, 종, NAVY, 17)
        f.add(판(m - 108, y + 34, 216, 52, BLUE, 26), poly([(m - 14, y + 84), (m + 14, y + 84), (m, y + 122)], fill=BLUE))      # 네모 윗변을 덮지 않게 띄운다
        f.lab(없, '', m, y + 60, 220, t=21, tc=WHITE, mid=True)
        f.add(사물.card_icon('fan', 962, c - 34, 1.2), 구.운전원(1096, c - 36, 1.05))
        f.lab(결, '', 1036, y + 212, 320, t=21, mid=True)
    f.add(circle(1156, 66, 21, fill=WHITE, stroke=NAVY, sw=4), 아이콘('exclamation-mark', 1156, 66, 28, NAVY, 3.2))
    f.add(앞.rect(1112, 274, 84, 46, 16, fill=WHITE, stroke='none', sw=0), poly([(1124, 316), (1148, 316), (1122, 336)], fill=WHITE))
    f.lab('반려', '', 1154, 297, 90, t=18, tc=BLUE, mid=True)
    return f


def 되묻기():
    """왼쪽 사람은 잘된 얘기만 한다. 오른쪽에서 되묻는 세 가지 곁에 반려한 종이, 시계, 「보류」라고 적힌 종이가 놓인다."""
    f = Fig('옅은_되묻기.svg')
    f.add(면(0, 0, 400, 511, LIGHT), poly([(150, 176), (214, 176), (190, 232)], fill=WHITE), rect(30, 40, 340, 140, 24, fill=WHITE, stroke='none', sw=0), 사람(200, 296, 1.6))
    f.lab('“확인하고 // 승인했어요.”', '', 200, 110, 330, t=26, mid=True).lab('다 잘됐을 때뿐', '', 200, 408, 380, t=28, tc=MUTED)
    for k, (말, 뜻) in enumerate((('“안 된다고 할 때는요?”', '누구에게 알리고, 어디서 끝나나'), ('“답이 늦으면요?”', '계속 기다리나, 그만두나'), ('“처음 보는 답이 오면요?”', '어느 쪽이 안전한가'))):
        y = 84 + k * 172
        f.lab(말, 뜻, 450, y, 600, t=33, d=22, al='l', tc=BLUE, mid=True)
        f.add(circle(1112, y, 72, fill=PALE, stroke='none', sw=0))
        if k == 1:
            f.add(구.시계(1112, y, 42, True, NAVY))
        else:
            f.add(종이(1068, y - 48, 88, 96, 18, edge=NAVY, sw=4), 글줄(1084, y + 20, 56, 2, 13))
            f.lab('보류' if k else '반려', '', 1111, y - 6, 90, t=18, tc=BLUE if k else NAVY, mid=True)
    f.add(line(450, 170, 1200, 170, stroke=GREY, sw=2.5), line(450, 342, 1200, 342, stroke=GREY, sw=2.5))
    return f


def 기다리는일():
    """1호기 건은 어디까지 왔는지 저장된 채 자리를 비운 운전원을 기다린다. 그동안 로봇은 2호기를 진단한다. 아래 띠의 엔진이 둘을 함께 챙긴다."""
    f = Fig('옅은_기다리는일.svg'); f.둔칸 = [(600, 451)]      # 맨 아래 띠가 두 건을 함께 받치는 엔진이다
    f.add(rect(2, 2, 586, 368, 26, fill=WHITE, stroke=GREY, sw=3), 면(610, 0, 590, 372, PALE))
    f.lab('1호기 건', '', 30, 40, 300, t=25, al='l', mid=True).lab('2호기 건', '', 640, 40, 300, t=25, al='l', mid=True)
    f.add(사물.card_icon('equip', 100, 158, 1.5), line(164, 158, 222, 158, stroke=SKY, sw=8), line(338, 158, 424, 158, stroke=흐린선, sw=6, stroke_dasharray='12 10'))
    f.add(circle(280, 158, 58, fill=PALE, stroke=BLUE, sw=5), 아이콘('device-floppy', 280, 158, 68, BLUE, 1.8), 구.운전원(484, 142, 1.1))
    f.lab('다른 설비에 있다', '', 470, 212, 232, t=16, tc=MUTED, mid=True)
    f.lab('저장하고 기다린다', '운전원 승인에서', 295, 308, 560, t=33, d=21, mid=True)
    f.add(로봇(800, 164, 1.6), 화(868, 158, 942, 158, BLUE, 7, 24), 사물.card_icon('equip', 1026, 158, 1.5))
    f.lab('그동안 진단한다', '에이전트가', 905, 308, 560, t=33, d=21, tc=BLUE, mid=True)
    f.add(면(0, 392, 1200, 119, LIGHT), 아이콘('settings', 688, 451, 72, BLUE, 1.8), 구.시계(76, 451, 34, True, BLUE))      # 10분을 기다리는 것은 1호기 건이라 시계는 그 밑에 둔다
    f.lab('엔진이 둘 다 챙긴다', '', 742, 451, 440, t=29, al='l', mid=True).lab('10분이 지나면 알린다', '', 126, 451, 440, t=29, al='l', mid=True)
    return f


def 기다림():
    """셋째 줄이 결론이라 그 줄만 옅은 파랑이다."""
    f = 앞.기다림()
    f.body = [x.replace(f'fill="{NAVY}"', f'fill="{PALE}"').replace('#8FA3BD', '#CBD6E2') for x in f.body]
    for k, x in enumerate(f.items):
        if x.startswith('기다림을'):
            f.styles[k][3] = NAVY
        elif x.startswith('훨씬'):
            f.styles[k][3] = BLUE
        elif x.startswith('일을 두 배로'):
            f.styles[k][0] = 29      # 세 줄의 이름은 같은 크기다
    return f


def 프로세스란():
    f = 앞.프로세스란()
    f.items = [x.replace('추천 |', '진단 · 추천 |', 1) if x.startswith('추천 |') else x for x in f.items]
    return f


def 기호여섯():
    f = 앞.기호여섯()
    k = next(i for i, x in enumerate(f.items) if '얇으면 시작' in x)
    f.items[k] = f.items[k].replace('얇으면 시작, 굵으면 끝', '시작 · 끝')
    f.styles[k][1] = 18
    return f


def 점선과실선():
    f = 앞.점선과실선()
    f.둔칸 = True      # 안 된다 · 된다가 짝이다
    for st, it in zip(f.styles, f.items):      # 왼쪽 두 줄은 파랑, 오른쪽 두 줄은 남색(9회차 32장)
        if it.startswith('안 된다'):
            st[3] = BLUE
        elif it.startswith('된다'):
            st[3] = WHITE
    f.lab('10분', '', 430, 344, 90, t=19, tc=BLUE, mid=True)
    return f


def 건마다():
    """세 줄의 바탕을 같게 둔다. 어디까지 갔는지는 토큰이 말한다."""
    f = 앞.건마다()
    f.body = [x.replace(f'fill="{PALE}"', f'fill="{LIGHT}"') for x in f.body]
    f.items = [x.replace('건마다 따로 적는 메모장: 프로세스 변수', '건마다 메모장에 적는 값: 프로세스 변수') for x in f.items]
    return f


def 판단과순서():
    """왼쪽은 로봇에게서 원인 셋이 저마다 다르게 나온다. 오른쪽은 시작부터 끝까지 다 있는 그림이라 따라 그려도 등록된다. 승인한 길로만 냉각 명령에 닿고, 반려한 길은 보고하고 끝난다."""
    f = Fig('옅은_판단과순서.svg')
    f.add(면(0, 0, 330, 511, LIGHT), 면(350, 0, 850, 511, PALE))
    f.lab('그때그때 다르다', '에이전트가 판단한다', 165, 24, 326, t=29, d=20).add(로봇(52, 296, 1.18))
    for y, 말 in ((182, '쿨러 핀이 막혔다'), (296, '팬이 고장 났다'), (410, '센서가 이상하다')):
        f.add(line(100, 296 + (y - 296) * .1, 122, 296 + (y - 296) * .68, stroke=SKY, sw=6), 판(122, y - 40, 204, 80, WHITE, 18))
        f.lab(말, '', 224, y, 206, t=18.5, mid=True)
    f.lab('늘 똑같아야 한다', '그림에 그린다', 775, 24, 800, t=30, d=20, tc=BLUE)
    y = 278
    for x, w, 말, 종 in ((440, 122, '원인 진단', ''), (584, 142, '운전원 승인', 'user'), (896, 118, '냉각 명령', 'service'), (1036, 78, '보고', 'service')):
        구.상자(f, x, y - 54, w, 108, 말, 종, NAVY, 16.5)
    f.add([화(a, y, b, y, NAVY, 5, 17) for a, b in ((420, 437), (564, 581), (728, 743), (822, 893), (1016, 1033), (1116, 1134))], 구.시작원(394, y, 24, True, NAVY), 구.마름모(782, y, 37, NAVY), 구.끝원(1156, y, 20))
    f.lab('승인', '', 857, y - 36, 92, t=14, tc=BLUE, mid=True)
    f.add(화(782, y + 39, 782, y + 106, NAVY, 5, 17), 구.빗금(782, y + 60, True, NAVY, 1.1), 화(828, y + 146, 864, y + 146, NAVY, 5, 17), 구.끝원(887, y + 146, 20))
    구.상자(f, 738, y + 109, 88, 74, '보고', 'service', NAVY, 16.5)
    f.lab('반려하면 명령 없이 // 보고하고 끝난다', '', 718, y + 146, 310, t=20, al='r', mid=True)
    f.add(path('M501 212 L501 164 L616 164', stroke=SKY, sw=6, stroke_dasharray='14 12'), path('M846 164 L955 164 L955 210', stroke=SKY, sw=6, stroke_dasharray='14 12'))
    f.lab('건너뛰는 길은 없다', '', 731, 164, 250, t=18.5, mid=True)
    return f


def 끝났나잘됐나():
    """앞의 두 칸은 회색, 뒤의 두 칸은 파랑. 밑의 괄호와 같은 짝이다."""
    f = Fig('옅은_끝났나잘됐나.svg')
    for k, (말, 뜻) in enumerate((('끝났나?', '남은 토큰이 없다'), ('조치했나?', '끝 이벤트의 이름'), ('통했나?', '온도를 다시 잰다'), ('남은 일은?', '정비 요청을 남긴다'))):
        x = 146 + k * 303
        f.add(면(x - 146, 0, 291, 400, PALE if k > 1 else LIGHT))
        if k != 1:
            f.add(circle(x, 142, 88, fill=WHITE, stroke='none', sw=0))
        f.lab(말, 뜻, x, 262, 288, t=36, d=20, tc=BLUE if k > 1 else NAVY)
    f.add(구.끝원(146, 142, 52), 판(322, 60, 254, 164, WHITE, 24), 구.끝원(364, 104, 21, BLUE), 구.끝원(364, 180, 21, NAVY), 구.온도계(740, 78, 112, .38, w=30), 화(794, 104, 794, 172, BLUE, 7, 22), 아이콘('tool', 1055, 142, 104, NAVY, 1.7))
    f.lab('처리 완료', '', 396, 104, 176, t=21, al='l', tc=BLUE, mid=True).lab('반려 종결', '', 396, 180, 176, t=21, al='l', mid=True)
    for x, 말, tc in ((297, '어디서 끝났는지 보면 안다', NAVY), (903, '네모로 그려 넣어야 한다', BLUE)):
        f.add(path(f'M{x - 280} 416 L{x - 280} 432 L{x + 280} 432 L{x + 280} 416', stroke=tc, sw=6))
        f.lab(말, '', x, 446, 580, t=26, tc=tc)
    return f


큰, 중, 작 = 27, 19, 15      # 결론 · 이름 · 설명 — 톤.py가 20 · 17 · 14로 고른다


def 줄에놓는쪽():
    """위 두 칸은 10회차 21장과 같다: 가게는 답을 하니 줄에 놓고, 공급사는 답이 없어 줄에 놓지 않는다. 아래는 시스템 줄이다. 입고 기록이 올라오면 다음 일로 가고, 약속한 날이 지나면 실선 시계 쪽 길로 가서 알리고 끝난다(10회차 22장)."""
    f = Fig('여유_줄에놓는쪽.svg'); f.둔칸 = True
    for x, 왼, 오, 답, 끝, 온 in ((0, ('device-mobile', '배달 앱'), ('building-store', '가게'), '화면을 보고 답한다', '줄에 놓는다', 1), (611, ('device-desktop', '우리 포털'), ('building-factory-2', '공급사'), '답이 안 온다', '줄에 놓지 않는다', 0)):
        f.add(면(x, 0, 589, 218, LIGHT, 24))
        for cx, (아, 이) in ((x + 106, 왼), (x + 483, 오)):
            f.add(circle(cx, 66, 46, fill=WHITE, stroke='none', sw=0), 아이콘(아, cx, 66, 56, NAVY, 1.7)).lab(이, '', cx, 118, 190, t=중)
        f.add(화(x + 172, 48, x + 414, 48, NAVY, 4.5, 18))
        f.add(화(x + 414, 88, x + 172, 88, BLUE, 4.5, 18) if 온 else [line(x + 414, 88, x + 208, 88, stroke=흐린선, sw=5, stroke_dasharray='12 10'), 아이콘('x', x + 186, 88, 34, NAVY, 3)])
        f.lab('', 답, x + 295, 98, 250, d=작, dc=BLUE if 온 else NAVY).lab(끝, '', x + 295, 184, 380, t=큰, tc=BLUE if 온 else NAVY, mid=True)
    f.add(면(0, 238, 1200, 273, PALE, 24), 아이콘('server-2', 92, 350, 66, NAVY, 1.7)).lab('시스템', '', 92, 396, 160, t=중)
    구.상자(f, 214, 266, 236, 104, '입고 확인', 'service', BLUE, 중)
    f.add(화(464, 318, 716, 318, NAVY, 4.5, 18)).lab('', '입고 기록이 올라오면', 588, 272, 250, d=작, dc=NAVY).lab('다음 일로 간다', '', 728, 318, 240, t=중, al='l', mid=True)
    f.add(구.시계(450, 370, 29, False, BLUE), 구.화살([(450, 403), (450, 446), (558, 446)], BLUE, 4.5, 18)).lab('약속한 날이 지나면', '', 438, 446, 240, t=중, al='r', tc=BLUE, mid=True)
    구.상자(f, 566, 400, 268, 92, '구매 담당에게 알림', 'service', BLUE, 중)
    f.add(화(846, 446, 890, 446, BLUE, 4.5, 18), 구.끝원(922, 446, 25, BLUE)).lab('지연 종결', '', 958, 446, 180, t=중, al='l', tc=BLUE, mid=True)
    return f


def 물어볼자리():
    """일이 왼쪽에서 오른쪽으로 간다. 세 자리에 두 가지를 물으면 가운데만 둘 다 된다."""
    f = Fig('여유_물어볼자리.svg')
    자 = (400, 800, 1100)
    f.add(면(686, 0, 228, 511, PALE, 22))
    f.add(line(330, 92, 1170, 92, stroke=흐린선, sw=5), head(1194, 92, 0, 흐린선, 22))
    for x, 아, 말 in ((516, '로봇', '발주안'), (632, '사람', '구매 담당'), (968, 'send', '발주')):
        f.add(circle(x, 92, 40, fill=WHITE, stroke=NAVY, sw=3.5))
        f.add(로봇(x, 96, .78) if 아 == '로봇' else 사람(x, 87, .68) if 아 == '사람' else 아이콘(아, x, 92, 44, NAVY, 1.8))
        f.lab('', 말, x - (8 if 아 == '사람' else 0), 142, 128, d=작)
    f.add([circle(x, 92, 13, fill=WHITE, stroke=흐린선, sw=4) for x in (자[0], 자[2])], circle(자[1], 92, 48, fill=WHITE, stroke=BLUE, sw=5), 사람(자[1], 86, .86))
    f.lab('', '구매팀장', 자[1], 150, 150, d=작)
    for x, 말 in zip(자, ('발주안을 // 내기 전', '구매 담당이 // 승인한 다음', '발주를 // 넣은 다음')):      # 누가 승인했는지까지 적는다(10회차 32장)
        f.lab(말, '', x, 186, 200, t=중, tc=BLUE if x == 자[1] else NAVY)
    f.add([line(0, y, 1200, y, stroke=GREY, sw=2) for y in (272, 356)])
    for y, 말, 답 in ((314, '얼마인지 알 수 있나?', (0, 1, 1)), (398, '막을 수 있나?', (1, 1, 0))):
        f.lab(말, '', -10, y, 320, t=중, al='l', mid=True)
        f.add([표시(x, y, 20, bool(a)) for x, a in zip(자, 답)])
    f.lab('여기서 묻는다', '', 자[1], 466, 226, t=큰, tc=BLUE, mid=True)
    return f


def 배달토큰():
    f = 앞.배달토큰()
    f.둔칸 = True      # 회색 칸도 줄이다
    return f


def 넷은다르다():
    """두 갈래의 이름을 회색이 아니라 남색과 파랑으로 둔다."""
    f = 앞.넷은다르다()
    for st, it in zip(f.styles, f.items):
        if it.startswith('작업 하나의 안쪽'):
            st[3] = NAVY
        elif it.startswith('작업과 작업 사이'):
            st[3] = BLUE
    return f


def 그리는순서():
    """걸음 셋의 이름은 같은 크기다. 승인한 길에는 「승인」, 시계 곁에는 「10분」을 적는다(9회차 33장). 글이 17개를 넘지 않게 끝 이름 둘을 한 글상자에 담는다."""
    f = 앞.그리는순서()
    남 = [i for i, x in enumerate(f.items) if not x.startswith(('처리 완료', '반려 종결'))]
    assert len(f.items) - len(남) == 4
    f.items, f.styles = [f.items[i] for i in 남], [f.styles[i] for i in 남]
    for st, it in zip(f.styles, f.items):
        if it.startswith(('줄을 나눈다', '시작과 끝을')):
            st[0] = 19
    f.lab('처리 완료 //  // 반려 종결', '', 452, 444, 170, t=19, al='r', tc=BLUE, mid=True).lab('처리 완료 //  // 반려 종결', '', 1066, 444, 140, t=19, al='l', tc=MUTED, mid=True)
    f.lab('승인', '', 890, 334, 80, t=16, al='l', tc=BLUE, mid=True).lab('10분', '', 640, 340, 80, t=16, al='r', tc=BLUE, mid=True)
    return f


FIGS = {k: v for k, v in globals().items() if callable(v) and getattr(v, '__module__', '') == __name__ and k in 이름들}
