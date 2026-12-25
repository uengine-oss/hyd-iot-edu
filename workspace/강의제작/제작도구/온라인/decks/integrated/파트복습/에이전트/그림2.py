"""색을 덜고 그림이 장면을 말하게 지은 그림(사용자 「너무 색이 과하게 아닌가」). 바탕은 희거나 옅은 면 하나이고, 진한 파랑은 그 장이 짚을 한 군데에만 쓴다. 교재.py가 부르는 그림은 「이름들」에 이름을 넣어야 쓰인다."""
import math
import re
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from 새그림 import *   # noqa: E402,F401,F403
from 새그림 import Fig, 흐린선, 흐린글, 화, 알약, 원글, 판, 사물  # noqa: E402,F401
import 그림1 as 앞   # noqa: E402
import 새꼴   # noqa: E402


def 선네모(x, y, w, h, r=18, 색=NAVY, 속=WHITE, 굵기=4):
    return rect(x, y, w, h, r, fill=속, stroke=색, sw=굵기)


이름들 = ('두물음', '사건하나', '루프', '정해둔이름', '숨은지시', '조금씩맡긴다', '허용목록', '위험한셋', '승인피로', '쓸수있는값', '종료조건', '더하기와읽기', '지난대화', '찾아주기', '도구설명', '실행기록', '답안지평가', '스킬폴더', '늘같은칸', '다음말', '코드냐에이전트냐', '멀티에이전트', '멈춰서정하기', '여섯가지', '환각', '프롬프트', '도구호출', '섞인지시', '점진적공개')


def _글(f, 앞글, 제=None, 설=None, tc=None, dc=None, t=None, d=None):
    """이미 얹은 글 하나를 찾아 말 · 색 · 크기만 바꾼다."""
    k = next(i for i, x in enumerate(f.items) if x.startswith(앞글))
    a, b, c = re.fullmatch(r'(.*?) ?\|(.*?)\| ?([-\d.]+,[-\d.]+,[-\d.]+)', f.items[k], re.S).groups()
    f.items[k] = f'{a if 제 is None else 제} | {b.strip() if 설 is None else 설} | {c}'.replace(' |  | ', ' | | ')
    for i, v in ((0, t), (1, d), (3, tc), (4, dc)):
        if v is not None:
            f.styles[k][i] = v
    return f


def 두물음():
    """한 줄의 장면. 화면 속 막대(코드가 매긴 순위)가 로봇에게 가고, 로봇이 까닭을 설명하면, 사람이 펌프 앞에서 정한다. 사람 자리만 옅은 면이다."""
    f = Fig('옅은_두물음.svg')
    f.add(면(812, 0, 388, 511, PALE))
    for x, 물, 이, 일, 파 in ((190, '① 늘 같은 답이어야 하나?', '코드', '비교하고 순위를 매긴다', 0), (600, '둘 다 아니면', 'LLM', '더 찾아보고 설명한다', 0), (1006, '② 되돌릴 수 없나?', '사람', '할지 말지 정한다', 1)):
        f.lab(물, '', x, 22, 384, t=22, tc=MUTED if x == 600 else NAVY).lab(이, 일, x, 384, 384, t=34, d=21, tc=BLUE if 파 else NAVY)
    f.add(선네모(84, 118, 212, 150, 14), rect(172, 268, 36, 26, 0, fill=NAVY, stroke='none', sw=0), rect(136, 292, 108, 11, 5, fill=NAVY, stroke='none', sw=0))
    f.add([rect(108, 142 + k * 38, w, 24, 6, fill=SKY if k == 0 else '#D5DEE8', stroke='none', sw=0) for k, w in enumerate((160, 116, 72))])
    f.add(화(330, 214, 452, 214, NAVY, 5, 20), 로봇(600, 258, 1.7), 앞._말풍선(480, 76, 240, 58, (596, 158), LIGHT, r=18))
    f.lab('“이래서 추천해요.”', '', 600, 105, 244, t=18, mid=True)
    f.add(화(716, 214, 838, 214, NAVY, 5, 20), 사물.card_icon('worker', 936, 200, 1.6), 사물.card_icon('equip', 1090, 216, 1.35))
    f.lab('펌프 부하를 낮출까?', '', 1006, 326, 330, t=18, mid=True)
    return f


def 사건하나():
    """옅은 면 위에 불 꺼진 아파트. 집집마다 전화가 관리실 사람에게 몰린다. 고칠 곳은 지하의 파란 차단기 하나. 오른쪽 아래는 공장의 경보도 같다는 작은 그림."""
    f = Fig('옅은_사건하나.svg')
    f.add(면(0, 0, 742, 511, PALE), line(0, 398, 742, 398, stroke=NAVY, sw=4))
    f.add(선네모(70, 46, 236, 352, 6), [rect(96 + c * 50, 74 + r * 62, 32, 38, 4, fill='#C6D0DC', stroke='none', sw=0) for r in range(5) for c in range(4)])
    for k in range(5):
        y = 92 + k * 62
        f.add(path(f'M 326,{y} C 400,{y} 430,{250 + (y - 216) * .1} 500,{252 + (y - 216) * .12}', stroke=흐린선, sw=3), circle(326, y, 19, fill=WHITE, stroke=NAVY, sw=3), 아이콘('phone', 326, y, 23, NAVY, 2.2))
    f.add(선네모(520, 176, 176, 222, 8), 사물.card_icon('person', 608, 282, 1.5))
    f.lab('관리실', '', 608, 206, 170, t=19, mid=True).lab('전화 백 통', '', 446, 50, 200, t=24, mid=True)
    f.add(rect(150, 414, 76, 80, 12, fill=BLUE, stroke='none', sw=0), 아이콘('bolt', 188, 454, 52, WHITE, 2.3))
    f.lab('지하 차단기', '', 244, 454, 210, t=20, al='l', tc=BLUE, mid=True)
    f.lab('고칠 곳은 하나', '', 972, 136, 440, t=30, tc=BLUE, mid=True)
    f.add(line(800, 246, 1144, 246, stroke=GREY, sw=2.5))
    f.lab('공장에서도 같다', '', 972, 270, 400, t=21, tc=흐린글)
    f.add(사물.card_icon('equip', 838, 398, 1.25), [(circle(932, 344 + k * 48, 20, fill=WHITE, stroke=NAVY, sw=3), 아이콘('bell-ringing', 932, 344 + k * 48, 24, NAVY, 2.1)) for k in range(3)], 화(966, 392, 1020, 392, NAVY, 5, 18), circle(1092, 392, 58, fill=WHITE, stroke=BLUE, sw=5))
    f.lab('사건 // 하나', '', 1092, 392, 118, t=21, tc=BLUE, mid=True)
    return f


def 루프():
    """고리는 그대로. 오른쪽 두 면에 누가 정하는지 사람과 로봇이 선다."""
    f = 앞.루프()
    f.add(사람(1112, 108, 1.3), 로봇(1112, 392, 1.4))
    return f


def 정해둔이름():
    """같은 로봇이 이름을 모르면 0줄, 스키마를 먼저 보면 찾아낸다."""
    f = Fig('옅은_정해둔이름.svg')
    f.add(면(0, 0, 1200, 118, LIGHT), 아이콘('equal', 722, 59, 50, BLUE, 2.8))
    f.lab('우리가 정해 둔 이름', '', 34, 59, 330, t=22, al='l', tc=BLUE, mid=True).lab('고장 유형', '', 560, 59, 240, t=31, mid=True).lab('FailureMode', '', 920, 59, 320, t=31, mid=True)
    f.add(rect(2, 140, 586, 369, 26, fill=WHITE, stroke=GREY, sw=3), 면(610, 138, 590, 373, PALE))
    f.lab('이름을 모르면', '', 295, 162, 400, t=23, tc=MUTED).lab('스키마를 먼저 보면', '', 905, 162, 460, t=23)
    f.add(로봇(84, 266, .95), 앞._말풍선(146, 218, 400, 84, (128, 262), LIGHT, r=16), 로봇(694, 266, .95), 앞._말풍선(756, 218, 410, 84, (738, 262), WHITE, r=16))
    f.lab('(:쿨러고장)', '', 346, 260, 390, t=28, mid=True).lab('(:FailureMode)', '', 961, 260, 400, t=28, tc=BLUE, mid=True)
    f.lab('0줄', '오류가 났다는 말도 없다', 295, 410, 480, t=50, d=20, tc=MUTED, mid=True).lab('쿨러 냉각 성능 상실', '찾았다', 905, 408, 520, t=33, d=21, tc=BLUE, mid=True)
    return f


def _옮(f, 앞글, dx=0, dy=0, 몇째=0):
    """이미 얹은 글 하나를 dx · dy만큼 옮긴다."""
    k = [i for i, x in enumerate(f.items) if x.startswith(앞글)][몇째]
    a, b = f.items[k].rsplit('|', 1)
    x, y, w = (float(z) for z in b.split(','))
    f.items[k] = f'{a}| {x + dx / 12:.2f},{y + dy / 5.11:.2f},{w:.2f}'
    return f


def 숨은지시():
    """숨은 지시가 든 칸만 파랗고, 지킬 것 셋은 흰 바탕에 진한 글이다."""
    f = 앞.숨은지시()
    f.둔칸 = [(180, 180), (420, 200)]      # 사람이 보는 칸과 LLM이 읽는 칸은 짝이다
    f.add(rect(660, 100, 514, 232, 18, fill='none', stroke=BLUE, sw=5))
    f.add([rect(k * 407 + 1.5, 385.5, 383, 124, 26, fill=WHITE, stroke=GREY, sw=3) for k in range(3)])
    for 말 in ('믿을 수 있는', '연결 전에', '새 버전은'):
        _글(f, 말, tc=NAVY)
    return f


def 조금씩맡긴다():
    """계단 넷. 셋째 계단부터 진짜 일이라 거기가 가장 짙다. 넷째는 맡는 곳이 셋으로 늘고, 승인은 그대로 사람이 한다."""
    f = Fig('옅은_조금씩맡긴다.svg'); f.둔칸 = True
    for k, (말, 뜻, 색) in enumerate((('지나간 일로', '틀려도 괜찮다', LIGHT), ('옆에서 같이', '비교만 한다', PALE), ('승인을 붙여', '되돌릴 수 없는 일만', '#C5E0F7'), ('더 넓게', '승인 기록을 보고', PALE))):
        x, y = k * 303, 300 - k * 100
        f.add(면(x, y, 291, 511 - y, 색, 22))
        f.lab(말, 뜻, x + 24, y + 22, 266, t=33, d=19, al='l', tc=BLUE if k == 2 else NAVY, dc=NAVY)
    f.add(circle(66, 224, 46, fill=WHITE, stroke=흐린선, sw=4), 아이콘('history', 66, 224, 56, NAVY, 2))
    f.lab('시험한다', '', 128, 224, 170, t=22, al='l', mid=True).lab('그림자 운영', '', 448, 164, 280, t=23, tc=BLUE, mid=True).lab('여기부터 진짜 일', '', 752, 64, 290, t=23, tc=BLUE, mid=True)
    f.add(로봇(392, 446, 1.0), 사람(506, 440, 1.0))
    for x in (688, 991):
        f.add(로봇(x, 446, 1.0), 화(x + 50, 446, x + 92, 446, NAVY, 5, 18), 사람(x + 134, 440, 1.0))
    f.add([사물.card_icon('equip', x, 286, .92) for x in (964, 1054, 1144)])
    f.add(line(932, 340, 1176, 340, stroke=흐린선, sw=4), line(1054, 340, 1054, 392, stroke=흐린선, sw=4))
    return f


def 허용목록():
    """읽기는 허용 목록을 지나 로봇에게 가고, 등록은 거기서 막혀 사람이 누른다. 그 칸이 가장 짙고 글도 가장 크다(6회차 31장과 같은 짜임)."""
    f = Fig('옅은_허용목록.svg')
    f.add(면(0, 0, 340, 511, LIGHT))
    f.lab('정비 요청 서버', '', 170, 28, 330, t=25)
    f.add(판(20, 104, 300, 150, WHITE, 20), 판(20, 318, 300, 150, WHITE, 20), 아이콘('eye', 66, 179, 54, BLUE, 2), 아이콘('pencil', 66, 393, 54, NAVY, 2))
    f.lab('정비 요청 // 읽기', '읽기 전용', 106, 179, 212, t=22, d=17, al='l', tc=BLUE, mid=True).lab('정비 요청 // 등록', '쓰기', 106, 393, 212, t=22, d=17, al='l', mid=True)
    f.add(line(340, 179, 398, 179, stroke=BLUE, sw=9), 화(660, 179, 736, 179, BLUE, 9, 28), line(340, 393, 372, 393, stroke=흐린선, sw=8, stroke_dasharray='12 10'))
    f.add(종이(398, 3, 262, 505, 40, edge=BLUE, sw=5), 판(418, 118, 222, 122, PALE, 18), rect(420, 338, 218, 110, 18, fill='none', stroke=흐린선, sw=3.5, stroke_dasharray='10 8'))
    f.lab('허용 목록', '', 520, 30, 240, t=26, tc=BLUE).lab('읽기', '', 548, 179, 130, t=28, tc=BLUE, mid=True).lab('등록은 없다', '', 529, 393, 216, t=20, tc=MUTED, mid=True)
    f.add(표시(480, 179, 21), circle(398, 393, 30, fill=NAVY, stroke=WHITE, sw=5), 아이콘('x', 398, 393, 38, WHITE, 3))
    f.add(rect(747.5, 1.5, 451, 219, 26, fill=WHITE, stroke=GREY, sw=3), 로봇(832, 118, 1.5))
    f.lab('읽기만 // 고를 수 있다', '', 914, 112, 280, t=24, al='l', mid=True)
    f.add(면(746, 240, 454, 271, '#D0E6F9'), circle(820, 376, 56, fill=WHITE, stroke='none', sw=0), 사람(820, 369, 1.05))
    f.lab('등록이 꼭 필요해지면', '', 882, 312, 316, t=19, al='l', mid=True).lab('사람이 누른다', '한 번 하면 되돌릴 수 없다', 882, 392, 316, t=30, d=16.5, al='l', tc=BLUE, dc=NAVY, mid=True)
    return f


def 위험한셋():
    """앞의 둘은 겹쳐도 된다. 짙은 것은 셋째를 끊는 가위와, 보내기를 내가 누른다는 줄이다."""
    f = 앞.위험한셋()
    f.body = [x if 'y="372"' in x or 'M328' not in x and 'cx="468"' not in x else x.replace(BLUE, PALE).replace(SKY, '#D0E6F9') for x in f.body]
    f.body = [x.replace(f'stroke="{WHITE}"', f'stroke="{NAVY}"') if x.startswith('<g transform') and 'translate(459' in x else x for x in f.body]
    return _글(f, '남의 글을', tc=NAVY, dc=MUTED)


def 승인피로():
    f = 앞.승인피로()
    f.둔칸 = True
    f.짚 = [(968, 500)]
    return _옮(f, '승인했다', dx=-160, dy=-8)


def 쓸수있는값():
    """빠지는 다섯 칸 밑에 품질이 나쁨이라고 적는다."""
    f = 앞.쓸수있는값()
    for i, x in enumerate(f.items):
        if re.match(r'5[12]\.\d', x):
            if f.styles[i][3] == 옅은글:
                f.styles[i][3] = MUTED
    f.add(path('M392 446 L392 454 L546 454 L546 446', stroke=NAVY, sw=4), path('M556 446 L556 454 L956 454 L956 446', stroke=NAVY, sw=4))
    f.lab('품질: 좋음', '', 469, 485, 160, t=16, mid=True).lab('품질: 나쁨', '', 756, 485, 300, t=16, mid=True)
    return f


def 종료조건():
    """로봇 둘레를 휜 화살표 둘이 돈다(5회차 21장). 토막 난 고리에 세모를 얹었을 때는 도는 방향이 안 읽혔다."""
    f = 앞.종료조건()
    f.body = [x for x in f.body if 'stroke-dasharray' not in x and not ('<polygon' in x and SKY in x)]
    for a, b in ((-62, 74), (118, 254)):
        f.add(새꼴.흐름선([(220 + 118 * math.cos(math.radians(a + (b - a) * n / 40)), 196 + 118 * math.sin(math.radians(a + (b - a) * n / 40))) for n in range(41)], sw=7, size=26))
    return _글(f, '맡은 일을', 설='‘확인하지 못했다’도 답이다')


def 더하기와읽기():
    """두 친구가 저마다 적어 온 글을 로봇 하나가 함께 읽는다."""
    f = 앞.더하기와읽기()
    f.add([사람(x, 139, .58) for x in (456 + 262, 822 + 262)], circle(810, 352, 38, fill=WHITE, stroke=SKY, sw=5), 로봇(810, 357, .68))
    return f


def 지난대화():
    """새로 붙은 질문만 흰 바탕에 파란 테로 튄다."""
    f = 앞.지난대화()
    f.add(rect(526.5, 348.5, 407, 127, 16, fill=WHITE, stroke=BLUE, sw=5))
    return _글(f, '“그게 고장', tc=BLUE)


def 찾아주기():
    """두 방법은 잘하는 것이 다르니 결론의 색을 같게 둔다. 길 끝의 동그라미는 원인이다(5회차 12장처럼 흰 바탕에 파란 글)."""
    f = 앞.찾아주기()
    옛 = [line(400, 388, 590, y, stroke=SKY, sw=7) for y in (318, 388, 458)] + [circle(620, y, 30, fill=SKY, stroke=WHITE, sw=5) for y in (318, 388, 458)]
    전 = len(f.body); f.body = [x for x in f.body if x not in 옛]; assert 전 - len(f.body) == 6, 전 - len(f.body)
    k = next(i for i, x in enumerate(f.body) if 'cx="388"' in x)      # 고장 동그라미 밑으로 길이 들어가게
    f.body[k:k] = [line(388, 388, 624, y, stroke=SKY, sw=7) for y in (312, 388, 464)]
    for y in (312, 388, 464):
        f.add(circle(624, y, 32, fill=WHITE, stroke=BLUE, sw=4)).lab('원인', '', 624, y, 90, t=15, tc=BLUE, mid=True)
    return _글(f, '이어 둔 건', tc=NAVY)


def 도구설명():
    """맨 아래 줄은 도구마다 적는 세 가지라고 이름을 붙이고, 위의 두 도구와 세로로 줄이 맞지 않게 둔다."""
    f = 앞.도구설명()
    남 = [i for i, x in enumerate(f.items) if not x.startswith(('이름 |', '하는 일 |', '넣을 값 |'))]
    f.items, f.styles = [f.items[i] for i in 남], [f.styles[i] for i in 남]
    f.body = [x for x in f.body if '#4A5F80' not in x]
    f.lab('도구마다 적는 것', '', 34, 467, 280, t=21, al='l', tc=SKY, mid=True)
    for x, 말 in ((470, '이름'), (740, '하는 일'), (1030, '넣을 값')):
        f.lab(말, '', x, 467, 220, t=26, tc=WHITE, mid=True)
    f.add([line(x, 446, x, 489, stroke='#4A5F80', sw=3) for x in (330, 605, 885)])
    return f


def 실행기록():
    return _글(앞.실행기록(), '흔적이 있다', 제='흔적이 있다 // 냉각 효율 46.2 %', t=26)


def 답안지평가():
    """고치는 두 곳에 무엇을 고치는지 그림을 붙인다."""
    f = 앞.답안지평가()
    f.짚 = [(600, 459)]
    for 말, y, 아 in (('코드를 고친다', 92, 'code'), ('지시를 고친다', 295, 'file-text')):
        f.add(circle(872, y, 42, fill=WHITE, stroke='none', sw=0), 아이콘(아, 872, y, 50, NAVY, 2))
        k = next(i for i, x in enumerate(f.items) if x.startswith(말))
        a, b = f.items[k].rsplit('|', 1)
        f.items[k] = f"{a}| {(928 + 134) / 12:.2f},{b.split(',')[1]},{268 / 12:.2f}"
        f.styles[k][2] = 'l'
    return f


def 스킬폴더():
    f = 앞.스킬폴더()
    f.짚 = [(986, 433)]
    return f


def 늘같은칸():
    f = 앞.늘같은칸()
    f.짚 = [(1100, 500)]
    return f


def 다음말():
    """5회차의 그 장과 같은 차례다: 앞에 있는 글 → LLM → 올 말의 가능성. 고른 말은 아래 줄에 붙고, 위로 돌아가 또 고른다."""
    f = Fig('새_다음말.svg')
    빈 = lambda x, y: rect(x, y - 40, 112, 80, 16, fill=WHITE, stroke=BLUE, sw=4, stroke_dasharray='11 8')      # noqa: E731
    for y in (158, 432):
        f.lab('아침에 눈을', '', -10, y, 190, t=26, al='l', mid=True)
    f.add(빈(176, 158), 화(302, 158, 350, 158, BLUE, 5, 18), 로봇(420, 162, 1.35), 화(486, 158, 534, 158, BLUE, 5, 18), 면(556, 0, 644, 326))
    f.lab('?', '', 232, 158, 90, t=26, tc=BLUE, mid=True).lab('LLM', '', 420, 210, 120, t=19)
    f.lab('', '다음에 올 말과 그 가능성', 578, 18, 420, d=17, al='l')
    for k, (말, w) in enumerate((('떴다', 400), ('비볐다', 230), ('감았다', 116))):
        y = 100 + k * 82
        f.add(rect(724, y - 21, w, 42, 10, fill=BLUE if k == 0 else SKY, stroke='none', sw=0))
        f.lab(말, '', 578, y, 150, t=22, al='l', tc=BLUE if k == 0 else NAVY, mid=True)
    f.add(판(176, 392, 132, 80, BLUE, 16), 빈(322, 432))
    f.lab('떴다', '', 242, 432, 128, t=26, tc=WHITE, mid=True).lab('?', '', 378, 432, 90, t=26, tc=BLUE, mid=True)
    f.add(path('M660 344 L660 410 Q660 432 638 432 L470 432', stroke=BLUE, sw=5), head(452, 432, math.pi, BLUE, 18), 화(70, 392, 70, 200, BLUE, 5, 18))
    f.lab('붙이고, 또 고른다', '', 700, 432, 400, t=26, al='l', mid=True)
    return f


def 코드냐에이전트냐():
    f = 앞.코드냐에이전트냐()
    옛 = 로봇(424, 262, .62)
    f.body = [x for x in f.body if x not in 옛]
    f.add(로봇(384, 262, .62))
    return f


def 멀티에이전트():
    return _옮(앞.멀티에이전트(), '조사 에이전트', dy=-7)


def 멈춰서정하기():
    """위는 시간 줄. 큰 저장 동그라미에서 줄이 점선으로 몇 시간을 건너 사람에게, 다시 등록으로 이어진다. 아래 고르는 세 가지는 4회차 검토 장처럼 표시 하나씩을 단 같은 칸이다."""
    f = Fig('새_멈춰서정하기.svg'); f.둔칸 = True
    y = 128
    f.add(line(100, y, 432, y, stroke=SKY, sw=7), line(432, y, 800, y, stroke=SKY, sw=6, stroke_dasharray='14 13'), 화(850, y, 1030, y, SKY, 7, 26))
    for x, r in ((100, 54), (258, 46), (820, 62), (1090, 54)):
        f.add(circle(x, y, r, fill=PALE, stroke='none', sw=0))
    f.add(circle(446, y, 82, fill=BLUE, stroke='none', sw=0), 로봇(100, y + 4, 1.05), 아이콘('pencil', 258, y, 54, NAVY, 2), 아이콘('device-floppy', 446, y, 94, WHITE, 1.7), 사람(820, y - 6, 1.1), 아이콘('send', 1090, y, 58, NAVY, 1.9))
    for x, 말, 뜻, t in ((100, '조사한다', '', 21), (258, '써 둔다', '', 21), (446, '저장한다', '', 29), (820, '승인한다', '원래 기록부터 본다', 26), (1090, '등록한다', '이어서', 21)):
        f.lab(말, 뜻, x, 226 if t > 25 else 229, 330 if x == 820 else 190, t=t, d=18)      # 다섯 이름의 첫 줄이 나란하다
    f.lab('몇 시간 뒤', '', 648, y - 40, 220, t=21, tc=BLUE, mid=True)
    for k, (말, 뜻, 아, 색) in enumerate((('승인', '그대로 등록한다', 'check', BLUE), ('고쳐서 승인', '빈 칸을 채운다', 'pencil', BLUE), ('반려', '까닭을 꼭 적는다', 'x', NAVY))):
        x = k * 407
        f.add(면(x, 354, 386, 157, PALE if k < 2 else LIGHT), circle(x + 82, 432, 36, fill=색, stroke='none', sw=0), 아이콘(아, x + 82, 432, 42, WHITE, 2.6))
        f.lab(말, 뜻, x + 134, 432, 250, t=29, d=20, al='l', tc=색, mid=True)
    return f


def 여섯가지():
    """여섯째의 설명도 위 네 줄의 설명과 한 줄로 선다."""
    f = 앞.여섯가지()
    k = next(i for i, x in enumerate(f.items) if '안에 든 코드가' in x)
    a, b = f.items[k].rsplit('|', 1)
    x, y, w = (float(z) for z in b.split(','))
    f.items[k] = f'{a}| {x + 4 - (w - 326 / 12) / 2:.2f},{y:.2f},{326 / 12:.2f}'
    return f


def 환각():
    """5회차 7장처럼 달력 머리는 비우고, 흰 칸에 날짜를 한 줄로 적는다."""
    f = 앞.환각()
    남 = [i for i, x in enumerate(f.items) if not re.match(r'(\d+월|\d+일) ', x)]
    assert len(f.items) - len(남) == 6, len(남)
    f.items, f.styles = [f.items[i] for i in 남], [f.styles[i] for i in 남]
    for k, 말 in enumerate(('7월 3일', '6월 15일', '1월 1일')):
        f.lab(말, '', 115 + k * 250, 310, 250, t=44, mid=True)
    return f


def 프롬프트():
    """이 장의 주인공은 오른쪽 글이다. 왼쪽의 한 줄과 같은 크기로 적는다."""
    f = 앞.프롬프트()
    남 = [i for i, x in enumerate(f.items) if not any(말 in x for 말 in ('경보가 떴어', '핀 오염을 의심해', '먼저 볼지'))]
    assert len(f.items) - len(남) == 3
    f.items, f.styles = [f.items[i] for i in 남], [f.styles[i] for i in 남]
    for k, 말 in enumerate(('“1호기에 쿨러 성능 저하 경보가 떴어.', '냉각 효율이 46.2 %야. // 70 %보다 낮으면 핀 오염을 의심해.', '담당자가 뭘 먼저 볼지 정리해 줘.”')):
        f.lab(말, '', 620, 90 + k * 165, 546, t=22, al='l', tc=NAVY, mid=True)
    return f


def 도구호출():
    """④도 ①과 같은 세로줄에 선다."""
    f = 앞.도구호출()
    옛 = [circle(309.0, 334, 19, fill=NAVY, stroke='none', sw=0), 아이콘('number-4', 309, 334, 27, WHITE, 2.8)]
    전 = len(f.body); f.body = [x for x in f.body if x not in 옛]; assert 전 - len(f.body) == 2, 전 - len(f.body)
    f.add(circle(323, 334, 19, fill=NAVY, stroke='none', sw=0), 아이콘('number-4', 323, 334, 27, WHITE, 2.8))
    return _옮(f, '붙여 준다', dx=14)


def 섞인지시():
    """이 편의 다른 ✕처럼 남색 동그라미에 흰 ✕다."""
    f = 앞.섞인지시()
    옛 = [z for y in (61, 326) for z in (circle(992, y, 30, fill=SKY, stroke='none', sw=0), 아이콘('x', 992, y, 40, NAVY, 3.2))]
    전 = len(f.body); f.body = [x for x in f.body if x not in 옛]; assert 전 - len(f.body) == 4, 전 - len(f.body)
    return f.add([z for y in (61, 326) for z in (circle(992, y, 30, fill=NAVY, stroke='none', sw=0), 아이콘('x', 992, y, 40, WHITE, 3.2))])


def 점진적공개():
    """늘 읽는 것은 넷 모두의 이름과 설명이다. 그래서 네 줄이 같은 높이이고 모두 이름 밑에 설명 자리가 있다(6회차 11장). 고른 하나만 색이 다르다."""
    f = Fig('새_점진적공개.svg')
    f.add(면(440, 0, 400, 511, PALE))
    for x, 말, 뜻, tc in ((210, '늘', '이름과 설명 한 줄', NAVY), (640, '고르면', 'SKILL.md 본문', BLUE), (1030, '필요하면', '딸린 파일', NAVY)):
        f.lab(말, 뜻, x, 22, 390 if x < 900 else 330, t=33, d=21, tc=tc)
    for k, (말, 폭) in enumerate((('경보 대응', 176), ('점검 기록 정리', 0), ('정비 계획', 148), ('부품 구매', 190))):
        y, 켬 = 162 + k * 94, not 폭
        f.add(rect(25.5, y - 40, 369, 80, 16, fill=BLUE if 켬 else WHITE, stroke=BLUE if 켬 else '#C9D3DF', sw=3), 아이콘('folder', 68, y, 42, WHITE if 켬 else NAVY, 2))
        f.lab(말, '남은 정비를 추릴 때 쓴다' if 켬 else '', 100, y if 켬 else y - 12, 294, t=22, d=17, al='l', tc=WHITE if 켬 else NAVY, dc=WHITE, mid=True)
        if not 켬:
            f.add(rect(110, y + 12, 폭, 7, 3.5, fill=GREY, stroke='none', sw=0))
    f.add(poly([(396, 218), (396, 294), (440, 460), (440, 160)], fill=PALE), 종이(494, 152, 292, 330, 38, edge=흐린선, sw=2.5), 글줄(526, 206, 226, 9, 28, color=SKY, h=8))
    for y, 아 in ((222, 'book-2'), (396, 'code')):
        f.add(rect(944, y - 74, 172, 148, 18, fill=WHITE, stroke=SKY, sw=4, stroke_dasharray='12 9'), 아이콘(아, 1030, y, 84, NAVY, 1.8))
    return f


FIGS = {k: v for k, v in globals().items() if callable(v) and getattr(v, '__module__', '') == __name__ and k in 이름들}
