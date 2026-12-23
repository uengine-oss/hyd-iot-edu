"""시나리오 이야기(9 · 17~20 · 30~33장): 2호기를 언제 세울까, 왜 부품을 사고 누구에게 듣나, 싼 쪽이 정말 싼가, 바뀐 규칙을 어디에 넣나."""
from 조각 import *   # noqa: F401,F403


def s09():
    """2호기를 세울 수 있는 때 네 가지가 카드 한 장씩이다. 카드마다 위가 그때의 돌아간 시간이나 필요한 사람, 아래가 어떻게 되는지다. 파란 테두리 카드가 에이전트가 추천하는 오늘 밤이다."""
    f = Fig('09_언제세울까.svg'); W4 = 282
    칸 = (('bolt', '지금 바로', '1,950시간', '만들던 물건이 // 늦어질 수 있다', 'x'), ('moon', '오늘 밤', '1,959시간', '만들 물건이 없어서 // 손해가 없다', 'check'), ('calendar-event', '월간 정비', '2,230시간', '2,200시간을 // 넘어서 안 된다', 'x'), ('package', '3호기와 함께', '씰 키트 두 개', '새로 쓸 수 있는 // 것은 하나뿐이다', 'x'))
    for i, (k, t, n, a, o) in enumerate(칸):
        x = i * 306; c = x + W4 / 2; 고 = i == 1
        f.add(rect(x + 2, 34, W4 - 4, 475, 26, fill=PALE if 고 else FLAT, stroke=BLUE if 고 else 'none', sw=5 if 고 else 0))
        f.add(테동(k, c, 128, 42, 1.12) if 고 else [*남색테(c, 128, 40), 아이콘(k, c, 128, 46, NAVY, 1.7)])
        f.lab(t, '', c, 190, W4 - 20, t=23, tc=BLUE if 고 else None).lab(n, '', c, 236, W4 - 20, t=27, tc=BLUE if 고 else None)
        f.add(rect(x + 20, 312, W4 - 40, 174, 20, fill=WHITE, stroke='none', sw=0), 점(c, 354, 21, BLUE if 고 else GREY), 아이콘(o, c, 354, 29, WHITE, 3)).lab(a, '', c, 428, W4 - 24, t=18, mid=True)
    f.add(rect(338, 4, 218, 60, 30, fill=BLUE, stroke='none', sw=0)).lab('에이전트의 추천', '', 447, 34, 216, t=18, tc=WHITE, mid=True)
    return f


def s17():
    """왼쪽 창고 선반에 씰 키트가 세 개 있지만 이름표가 모두 붙어 있다. 오른쪽은 1호기에서 기름이 새도 갈아 줄 것이 없는 모습이다. 아래 일곱 칸이 채워 둘 개수이고, 둘째 칸 뒤의 점선보다 적으면 알림이 온다."""
    f = Fig('17_세개가있는데왜살까.svg')
    f.add(면(0, 0, 690, 290, FLAT)).lab('창고에는 씰 키트가 세 개 있다', '', 24, 16, 640, t=21, al='l')
    for i, t in enumerate(('다른 정비', '다른 정비', '2호기 몫')):
        c = 130 + i * 216; e = BLUE if i == 2 else NAVY
        f.add(rect(c - 66, 74, 132, 118, 18, fill=WHITE, stroke=e, sw=4), 아이콘('package', c, 132, 76, e, 1.6), rect(c - 72, 206, 144, 46, 12, fill=e, stroke='none', sw=0)).lab(t, '', c, 229, 144, t=17, tc=WHITE, mid=True)
    f.add(rect(30, 262, 630, 10, 5, fill=NAVY, stroke='none', sw=0))
    f.add(면(714, 0, 486, 290)).lab('새로 쓸 수 있는 것', '', 957, 16, 460, t=21).lab('0개', '', 957, 58, 300, t=46, tc=BLUE)
    f.add(rect(738, 168, 438, 100, 20, fill=WHITE, stroke='none', sw=0), 아이콘('droplet', 790, 218, 52, BLUE, 1.8)).lab('1호기에서 기름이 새도 // 갈아 줄 것이 없다', '', 834, 218, 338, t=18, al='l', mid=True)
    f.add(면(0, 314, 1200, 197, FLAT))
    for i in range(7): f.add(rect(44 + i * 98 + (34 if i > 1 else 0), 338, 82, 76, 16, fill=WHITE, stroke=BLUE, sw=3.5, stroke_dasharray='9 8'), 아이콘('package', 85 + i * 98 + (34 if i > 1 else 0), 376, 44, BLUE, 1.6))
    f.add(line(249, 328, 249, 436, stroke=NAVY, sw=4, stroke_dasharray='9 8'), 아이콘('bell-ringing', 62, 466, 36, NAVY, 2)).lab('두 개보다 적으면 알림이 온다', '', 90, 466, 400, t=17, al='l', mid=True)
    f.add(곧은(792, 376, 858, 376, BLUE, 6, 19), 테동('shopping-cart', 914, 376, 36, 1.15)).lab('일곱 개가 // 되게 산다', '', 970, 376, 224, t=22, al='l', tc=BLUE, mid=True)
    return f


def s18():
    """위가 구매 담당의 말, 가운데 다섯 걸음이 그 말을 순서대로 나눈 것이다. 걸음 아래 이름은 9회차에 배운 다섯 가지다. 주문한 다음부터를 묶은 아래 점선 칸이 되물어야 할 자리다."""
    f = Fig('18_구매담당의말.svg')
    f.add(사람(74, 74, 1.25)).lab('구매 담당', '맡는 쪽', 74, 136, 148, t=18, d=16, dc=BLUE)
    f.add(풍선(170, 6, 1026, 128, (128, 78), '왼', fill=FLAT, edge='none', r=24)).lab('“하나씩 찾아서 비교했어요. 그게 제일 번거롭죠. // 주문을 넣으면 며칠 있다가 물건이 와요.”', '', 206, 70, 970, t=20, al='l', mid=True)
    y = 274
    for i, (k, t, n) in enumerate((('bell-ringing', '알림이 온다', '시작 조건'), ('scale', '비교하고 정한다', '입력: 비교할 값'), ('shopping-cart', '주문한다', ''), ('truck-delivery', '물건이 온다', ''), ('building-warehouse', '창고에 넣는다', '출력: 새 부품'))):
        c = 118 + i * 241
        if i: f.add(곧은(c - 188, y, c - 54, y, NAVY, 5.5, 17))
        f.add(남색테(c, y, 40), 아이콘(k, c, y, 47, NAVY, 1.7)).lab(t, n, c, 330, 240, t=19, d=16, dc=BLUE)
    f.add(rect(8, 420, 452, 88, 24, fill=WHITE, stroke=GREY, sw=4, stroke_dasharray='12 10'), 남색테(66, 464, 27), 아이콘('flag', 66, 464, 34, NAVY, 1.8)).lab('완료 조건', '이번에도 안 나왔다', 116, 464, 330, t=20, d=16, al='l', mid=True)
    f.add(rect(492, 420, 700, 88, 24, fill=WHITE, stroke=BLUE, sw=4, stroke_dasharray='12 10'), 테동('message-question', 556, 464, 29, 1.2)).lab('주문한 다음에 잘 안되면 어떻게 할까?', '', 612, 464, 580, t=22, al='l', tc=BLUE, mid=True)
    return f


def s19():
    """위 두 칸이 다른 회사를 기다리기 때문에 새로 생긴 물음과 구매 담당의 답이다. 아래 두 줄은 정기 정비 때도 물어본 것이다."""
    f = Fig('19_주문한다음을되묻는다.svg')
    for x, k, q, a in ((0, 'clock-hour-4', '“약속한 날에 // 물건이 안 오면요?”', '재촉할지, 취소할지 // 구매 담당이 정한다'), (614, 'package', '“불량이 // 섞여서 오면요?”', '멀쩡한 것만 창고에 넣고, // 모자란 것은 구매 담당이 챙긴다')):
        f.add(면(x, 0, 586, 318), 테동(k, x + 72, 90, 38, 1.15), rect(x + 140, 22, 420, 136, 18, fill=WHITE, stroke=BLUE, sw=3)).lab(q, '', x + 350, 90, 410, t=22, tc=BLUE, mid=True)
        f.add(rect(x + 24, 196, 538, 100, 20, fill=WHITE, stroke='none', sw=0), 사람(x + 80, 238, .95)).lab(a, '', x + 134, 246, 426, t=18, al='l', mid=True)
    f.add(면(0, 342, 1200, 169, FLAT)).lab('정기 정비 때도 // 물어본 것', '', 116, 426, 196, t=18, tc=MUTED, mid=True)
    for i, (k, q, a) in enumerate((('x', '둘 다 마땅치 않으면', '안 사고 더 알아본다'), ('clock-hour-4', '하루가 지나도 못 정하면', '구매팀장이 찾는다'))):
        y = 388 + i * 77
        f.add(rect(230, y - 32, 946, 64, 18, fill=WHITE, stroke='none', sw=0), 아이콘(k, 270, y, 36, NAVY, 2)).lab(q, '', 304, y, 380, t=20, al='l', mid=True).add(곧은(700, y, 768, y, NAVY, 5.5, 17)).lab(a, '', 800, y, 360, t=20, al='l', mid=True)
    return f


def s20():
    """막대 하나가 공급사 한 곳이고, 길이가 일곱 개를 살 때 드는 돈이다. 남색이 부품값, 파란색이 불량이 났을 때의 손해, 하늘색이 온 물건을 다 검사하는 값이다. 부품값은 위가 짧지만 다 더하면 아래가 짧다."""
    f = Fig('20_싼쪽이정말쌀까.svg'); K, x0 = 1.66, 214
    for i, (n, p, 불, 칸, 합) in enumerate((('A공급사', '한 개 35만 원', '백 개 가운데 열두 개가 불량 → 한 개에 손해 30만 원꼴', ((245, NAVY, '부품값 245만 원'), (210, BLUE, '손해 210만 원'), (20, SKY, '')), '475만 원'), ('B공급사', '한 개 55만 원', '백 개 가운데 두 개가 불량 → 한 개에 손해 5만 원꼴', ((385, NAVY, '부품값 385만 원'), (35, BLUE, '')), '420만 원'))):
        y = 34 + i * 226; x = x0
        f.add(면(0, y - 34, 1200, 206, FLAT if i == 0 else PALE)).lab(n, p, 104, y + 46, 200, t=23, d=16, tc=BLUE if i else None, mid=True)
        for v, c, t in 칸:
            w = v * K; f.add(rect(x, y + 10, w - 4, 84, 10, fill=c, stroke='none', sw=0))
            if t: f.lab(t, '', x + w / 2, y + 52, w, t=20, tc=WHITE, mid=True)
            x += w
        f.lab('검사 20만 원' if i == 0 else '손해 35만 원', '', x - (17 if i == 0 else 29), y - 32, 170, t=15, tc=MUTED)
        f.lab(불, '', x0 + 4, y + 108, 760, t=16.5, al='l', tc=MUTED).lab(합, '', 1104, y + 52, 184, t=26, tc=BLUE if i else None, mid=True)
    f.add(rect(996, 240, 180, 42, 21, fill=BLUE, stroke='none', sw=0)).lab('에이전트의 추천', '', 1086, 261, 186, t=15, tc=WHITE, mid=True)
    for i, (c, t) in enumerate(((NAVY, '부품값'), (BLUE, '불량이 났을 때의 손해(하나에 250만 원)'), (SKY, '온 물건을 다 검사하는 값'))):
        x = (60, 210, 720)[i]; f.add(rect(x, 474, 26, 26, 7, fill=c, stroke='none', sw=0)).lab(t, '', x + 34, 487, 450, t=16.5, al='l', mid=True)
    return f


def s30():
    """위 왼쪽은 구매 담당이 승인하자마자 발주가 나간 길이고, 위 오른쪽이 나중에 안 구매팀장의 말이다. 아래 자의 가운데가 300만 원이고, 딱 300만 원까지는 왼쪽에 들어간다."""
    f = Fig('30_나중에알았다.svg'); y = 104
    f.add(면(0, 0, 620, 214, FLAT)); 상자(f, 24, y - 48, 190, 96, '구매 담당 // 승인', 'user', NAVY, 18); f.add(화살([(220, y), (292, y)], NAVY, 5.5, 18)); 상자(f, 302, y - 48, 170, 96, '발주 넣기', 'service', NAVY, 18)
    f.add(곧은(482, y, 520, y, NAVY, 5, 15), 아이콘('currency-won', 566, y - 14, 50, NAVY, 1.7)).lab('385만 원', '', 560, 122, 124, t=16.5).lab('구매팀장에게 묻는 일은 그림에 없었다', '', 310, 168, 590, t=17, tc=MUTED)
    f.add(면(644, 0, 556, 214), 풍선(668, 24, 372, 118, (1086, 96), '오른', fill=WHITE, edge=BLUE, sw=3.5), 사람(1122, 92, 1.2)).lab('“300만 원쯤 되면 // 제 승인도 받아 주세요”', '', 854, 83, 366, t=20, tc=BLUE, mid=True).lab('구매팀장', '', 1122, 152, 140, t=17)
    m = 356
    f.lab('딱 300만 원이면 어떻게 할까?', '', 600, 224, 700, t=22)
    f.add(rect(0, m - 22, 632, 44, 22, fill=NAVY, stroke='none', sw=0), rect(632, m - 22, 568, 44, 22, fill=BLUE, stroke='none', sw=0), rect(560, m - 22, 60, 44, 0, fill=NAVY, stroke='none', sw=0), rect(638, m - 22, 40, 44, 0, fill=BLUE, stroke='none', sw=0), rect(616, m - 23, 22, 46, 0, fill=WHITE, stroke='none', sw=0))
    f.add(점(600, m, 34, WHITE), circle(600, m, 27, fill=WHITE, stroke=NAVY, sw=5), 점(600, m, 13, NAVY)).lab('300만 원', '', 600, 276, 180, t=17.5)
    for x, t, c in ((330, '245만 원', NAVY), (948, '385만 원', BLUE)): f.add(점(x, m, 11, WHITE)).lab(t, '', x, 288, 160, t=16, tc=c if c == BLUE else None)
    f.add(면(0, 404, 620, 102, FLAT, 20), 면(644, 404, 556, 102, PALE, 20)).lab('300만 원까지는 그냥 발주한다', '딱 300만 원도 여기에 들어간다', 310, 455, 600, t=20, d=16, mid=True).lab('넘을 때만 구매팀장에게 묻는다', '', 922, 455, 540, t=20, tc=BLUE, mid=True)
    return f


def 길(f, y, 켠=None):
    """발주안 제안 → 구매 담당 승인 → 발주 넣기 길과, 구매팀장 승인을 넣어 볼 점선 자리 셋. 켠 = 고른 자리."""
    x = 55; 자리 = []
    for i, (w, t, k) in enumerate(((130, '', ''), (160, '발주안 제안', ''), (190, '구매 담당 // 승인', 'user'), (130, '', ''), (150, '발주 넣기', 'service'), (130, '', ''))):
        if i: f.add(화살([(x - 34, y), (x - 4, y)], NAVY, 5, 15))
        if t: 상자(f, x, y - 50, w, 100, t, k, NAVY, 18)
        else:
            on = 켠 is None or 켠 == len(자리)
            f.add(rect(x, y - 50, w, 100, 18, fill=PALE if on else WHITE, stroke=BLUE if on else GREY, sw=4.5, stroke_dasharray='11 9')); 자리.append(x + w / 2)
        x += w + 40
    return 자리


def s31():
    """위 길에서 파란 점선 네모 셋이 구매팀장 승인을 넣어 볼 자리다. 아래 두 물음에 다 그렇다고 답할 수 있는 자리를 고른다. 답은 다음 장에서 나온다."""
    f = Fig('31_어디에넣을까.svg'); y = 112
    f.add(면(0, 0, 1200, 264, FLAT))
    for c, t in zip(길(f, y), ('발주안을 // 내기 전', '승인한 다음', '발주를 // 넣은 다음')): f.add(아이콘('question-mark', c, y, 54, BLUE, 2.6)).lab(t, '', c, 178, 176, t=18, tc=BLUE)
    f.add(면(0, 292, 1200, 219)).lab('구매팀장 승인을 넣을 자리를 찾는 물음', '', 600, 308, 900, t=19, tc=MUTED)
    for x, k, t in ((24, 'currency-won', '300만 원이 넘는지 // 알 수 있나?'), (612, 'hand-stop', '안 된다고 하면 // 막을 수 있나?')):
        f.add(rect(x, 364, 564, 122, 22, fill=WHITE, stroke='none', sw=0), 테동(k, x + 82, 425, 38, 1.15)).lab(t, '', x + 150, 425, 400, t=24, al='l', mid=True)
    return f


def s32():
    """세로 칸 셋이 세 자리이고 가로 줄 둘이 물음이다. 두 물음에 다 그렇다고 답할 수 있는 파란 칸이 구매팀장 승인을 넣을 자리다."""
    f = Fig('32_알고막을수있을때.svg'); xs = [(298, 274), (600, 300), (928, 272)]
    f.add(rect(592, 4, 316, 503, 26, fill=PALE, stroke=BLUE, sw=5))
    for i, ((x, w), t) in enumerate(zip(xs, ('발주안을 // 내기 전', '구매 담당이 // 승인한 다음', '발주를 // 넣은 다음'))): f.lab(t, '', x + w / 2, 62, w, t=21, tc=BLUE if i == 1 else None, mid=True)
    for j, (k, q, 답) in enumerate((('currency-won', '300만 원이 넘는지 // 알 수 있나?', ((0, '얼마짜리인지 // 아직 모른다'), (1, '얼마인지 정해졌다'), (1, '얼마인지 안다'))), ('hand-stop', '안 된다고 하면 // 막을 수 있나?', ((1, '아직 막을 수 있다'), (1, '주문이 아직 // 안 나갔다'), (0, '벌써 주문이 // 나갔다'))))):
        y = 124 + j * 196
        f.add(면(0, y, 278, 176, FLAT, 22), 아이콘(k, 40, y + 88, 44, NAVY, 1.7)).lab(q, '', 60, y + 88, 218, t=16, al='l', mid=True)
        for i, ((x, w), (o, a)) in enumerate(zip(xs, 답)):
            f.add(rect(x + (8 if i == 1 else 0), y, w - (16 if i == 1 else 0), 176, 22, fill=WHITE if i == 1 else FLAT, stroke='none', sw=0), 점(x + w / 2, y + 52, 26, (BLUE if i == 1 else NAVY) if o else GREY), 아이콘('check' if o else 'x', x + w / 2, y + 52, 36, WHITE, 3)).lab(a, '', x + w / 2, y + 124, w - 8, t=18, tc=BLUE if i == 1 else None, mid=True)
    return f


def s33():
    """흐린 곳이 전부터 있던 자리, 파란 곳이 새로 그린 자리다. 승인한 금액을 읽는 마름모에서 300만 원 이하는 바로 발주로 가고, 그 밖에는 빗금 길로 구매팀장 승인에 간다. 구매팀장 승인에도 점선 시계와 반려하는 길이 붙었다. 흐린 마름모가 승인인지 반려인지 읽는 것이고, 구매 담당이 반려하는 길과 늦을 때의 시계는 줄여 그렸다."""
    f = Fig('33_같이늘어나는것.svg'); G, T = '#8A99AE', MUTED
    f.add(rect(2, 2, 1196, 507, 22, fill=WHITE, stroke=NAVY, sw=4))
    for y, h, c, t, ty in ((12, 276, FLAT, '담당자', 150), (296, 203, PALE, '시스템', 408)): f.add(면(12, y, 1176, h, c, 14)).lab(t, '', 74, ty, 116, t=16)
    f.add(사람(74, 114, .7), 아이콘('server', 74, 372, 48, NAVY, 1.8))
    y, y2, y3 = 84, 208, 356
    상자(f, 140, y - 38, 178, 76, '구매 담당 승인', 'user', G, 16, tc=T); f.add(화살([(322, y), (338, y)], G, 4.5, 12), 마름모(370, y, 28, G)).lab('승인?', '', 370, 18, 80, t=15, tc=T)
    f.add(화살([(400, y), (450, y)], G, 5, 15)).lab('승인', '', 424, 92, 80, t=14.5, tc=T)
    f.add(마름모(492, y, 34, BLUE)).lab('300만 원 이하?', '', 500, 10, 180, t=15.5, tc=BLUE)
    f.add(화살([(530, y), (1100, y), (1100, y3 - 44)], BLUE, 5.5, 17)).lab('300만 원 이하', '', 800, 36, 220, t=16, tc=BLUE)
    f.add(화살([(492, y + 37), (492, y2), (528, y2)], BLUE, 5.5, 16), 빗금(492, y + 58, True, BLUE, 1.1)); f.add(rect(538, y2 - 40, 232, 80, 14, fill=WHITE, stroke=BLUE, sw=4), 아이콘('user', 554, y2 - 24, 20, BLUE, 2)).lab('구매팀장 승인', '', 664, y2 - 2, 206, t=18.5, tc=BLUE, mid=True)
    f.add(화살([(774, y2), (826, y2)], BLUE, 5.5, 16), 마름모(864, y2, 32, BLUE)).lab('승인?', '', 864, 130, 100, t=15.5, tc=BLUE)
    f.add(화살([(900, y2), (1040, y2), (1040, y3 - 44)], BLUE, 5.5, 17)).lab('승인', '', 966, 158, 90, t=15.5, tc=BLUE)
    f.add(화살([(568, y2 + 64), (568, y3 - 42)], BLUE, 5.5, 17), 시계(568, y2 + 42, 20, True, BLUE)).lab('하루가 지나면', '', 600, 254, 180, t=14.5, al='l', tc=BLUE)
    상자(f, 460, y3 - 34, 216, 68, '구매 담당에게 알림', 'service', BLUE, 15.5); f.add(화살([(568, y3 + 38), (568, y3 + 66)], BLUE, 5, 15), 끝원(568, y3 + 94, 22, BLUE)).lab('알림 보냄', '', 600, y3 + 94, 130, t=15, al='l', tc=BLUE, mid=True)
    f.add(화살([(864, y2 + 35), (864, y3 - 42)], BLUE, 5.5, 17), 빗금(864, y2 + 56, True, BLUE, 1.1)); 상자(f, 778, y3 - 34, 172, 68, '반려 보고', 'service', BLUE, 16.5); f.add(화살([(864, y3 + 38), (864, y3 + 66)], BLUE, 5, 15), 끝원(864, y3 + 94, 22, BLUE)).lab('반려 종결', '', 896, y3 + 94, 120, t=15, al='l', tc=BLUE, mid=True)
    상자(f, 988, y3 - 34, 178, 68, '발주 넣기', 'service', G, 17, tc=T); f.add(화살([(1077, y3 + 38), (1077, y3 + 74)], G, 5, 15)).lab('입고 확인으로', '', 1096, y3 + 82, 170, t=15, tc=T)
    return f


def s35():
    """네 말이 이어지는 차례대로 놓였다. 정기 정비를 하면 예비품을 쓰고, 예비품이 모자라면 발주를 넣고, 입고되면 아래 화살표로 돌아가 예비품이 다시 채워진다."""
    f = Fig('35_용어.svg'); y = 96; W4 = 270
    칸 = (('tool', '정기 정비', 'Scheduled Maintenance', '설비가 멀쩡해도 // 때가 되면 // 부품을 가는 일'), ('package', '예비품', 'Spare Part', '필요할 때 // 바로 쓰려고 // 미리 사 두는 부품'), ('shopping-cart', '발주', 'Purchase Order', '공급사에 // 주문을 넣는 일'), ('building-warehouse', '입고', 'Goods Receipt', '주문한 물건이 // 창고에 // 들어오는 일'))
    for i, (k, t, e, d) in enumerate(칸):
        x = i * 310; c = x + W4 / 2; 고 = i == 1
        f.add(면(x, 0, W4, 390, PALE if 고 else FLAT), *(테동(k, c, 72, 42, 1.14) if 고 else [*남색테(c, 72, 40), 아이콘(k, c, 72, 47, NAVY, 1.7)]))
        f.lab(t, e, c, 134, W4, t=25, d=15.5, tc=BLUE if 고 else None)
        f.add(rect(x + 18, 236, W4 - 36, 134, 18, fill=WHITE, stroke='none', sw=0)).lab(d, '', c, 303, W4 - 30, t=18, mid=True)
        if i: f.add(아이콘('chevron-right', x - 20, 72, 36, NAVY, 3.2))
    f.add(꺾은((1065, 398), (1065, 452), (445, 452), (445, 400), col=BLUE, sw=6, size=20, r=26), rect(620, 422, 270, 62, 31, fill=WHITE, stroke=BLUE, sw=4)).lab('다시 채워진다', '', 755, 453, 260, t=20, tc=BLUE, mid=True)
    return f


def s34():
    """한 줄이 물음 하나다. 왼쪽이 처음 맡은 일을 만나면 던지는 물음이고, 오른쪽이 이 회차에서 그 물음으로 정한 것이다."""
    f = Fig('34_던지는물음.svg')
    for i, (k, q, a) in enumerate((('message-question', '안 하기로 하거나 늦어지면 // 어떻게 하나?', '설비보전팀장도 구매 담당도 // 되물어야 말해 줬다'), ('flag', '넘겨받은 쪽이 // 끝까지 챙기나?', '정비팀은 챙기고, // 공급사는 안 챙긴다'), ('arrows-exchange', '일을 맡기고 // 답을 받을 수 있나?', '공급사는 줄에 놓지 않고 // 입고 확인으로 그렸다'), ('hand-stop', '얼마인지 알고, // 아직 막을 수 있나?', '구매팀장 승인은 // 발주 넣기 바로 앞에'))):
        y = i * 130; m = y + 58
        f.add(면(0, y, 1200, 117, FLAT, 22), 테동(k, 70, m, 34, 1.15), 곧은(616, m, 692, m, BLUE, 5.5, 18), rect(712, y + 12, 474, 93, 18, fill=WHITE, stroke='none', sw=0))
        f.lab(q, '', 130, m, 480, t=22, al='l', tc=BLUE, mid=True).lab(a, '', 740, m, 436, t=19, al='l', mid=True)
    return f
