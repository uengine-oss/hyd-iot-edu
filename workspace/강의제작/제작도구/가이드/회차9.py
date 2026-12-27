"""9 · 10 · 11회차에서 bpmn.io로 그리는 실습 가이드가 함께 쓰는 것. 틀은 수업가이드.py, 본보기 원고는 9-3_휴학신청그리기.py다.
기호에 적을 이름과 주소는 확정 대본에서 읽어 온다(typed) — 영상 · 대본과 한 글이다. 손으로 옮겨 적지 않는다.
사진은 1280×720을 1.5배로 찍은 1920×1080이고 그림이 왼쪽 위에 작게 놓인다. 화면이 새로 바뀌는 자리(처음 연 화면 · 장마다의 다 그린 그림 · 다른 페이지)는 g.full로 전체를 보이고, 같은 종이에서 이어 그리는 사진은 board로 도구 줄까지 보이게 왼쪽 위만 크게 본다 — 전체로만 보이면 기호 이름이 10화소쯤이라 못 읽는다.
다른 편에서도 그대로 쓰는 사진: '9-3/na0102'(번역 창 · 쿠키 안내) · '9-3/na0402b'(받은 직후의 브라우저) · '9-3/na0404b'(파일 이름 바꾸는 순간) · '9-3/na0406b'(파일을 고르는 창). 그 창들을 찍은 도구는 작업 폴더의 가이드/사진도구에 있다.
그리는 편을 지을 때: 단계 하나는 기호 하나가 아니라 「무슨 일을 왜 더 그리나」 하나로 묶고, 할 일의 사진은 누르기 바로 앞의 화면(누를 곳에 상자), 결과의 사진은 다 하고 난 그림으로 둔다. 기호를 놓은 순간 · 이름 칸이 열린 순간처럼
학생이 「이렇게 된 게 맞나」 하고 멈추는 데가 할 일 사진의 자리다. 어긋났을 때 돌아오는 길은 그 단계의 note에 그 자리에서 실제로 나는 어긋남만 적고, 두루 쓰는 길(되돌리기 · 화살표 다시 잇기)은 9-3의 5번 표가 갖는다 — 뒤 편은 그 표를 가리킨다(웹 주소 끝에 #s5)."""
import ast
from 수업가이드 import *

SCRIPTS = HERE.parents[1] / '산출물/통합반/실습'
WEB, PAPER, TOOLS, FILES, TOKEN = '웹브라우저', 'bpmn.io의 종이', 'bpmn.io 왼쪽 도구 줄', 'bpmn.io 왼쪽 아래', '토큰 페이지'
FOLDER, PICK = '다운로드 폴더', '파일을 고르는 창'
MEMO, CORNER = '메모장', 'bpmn.io 오른쪽 아래'      # 10 · 11회차
DRAW = 'https://uengine-oss.github.io/hyd-iot-edu/9-3'      # 막혔을 때 보는 표(#s5)가 있는 가이드


# ───────────── 대본에서 읽어 오는 글 ─────────────
def cues(path):
    """대본의 큐 표를 {큐: (발화, 조작)}으로 — path는 '09회차/대본/04_….md'."""
    rows = re.findall(r'^\| ([a-z]{2}\d{4}) \| (.+?) \| (.+?) \|\s*$', (SCRIPTS / path).read_text(encoding='utf-8'), re.M)
    if not rows:
        raise SystemExit(f'큐가 하나도 없다: {path}')
    return {c: (say, do) for c, say, do in rows}


def typed(script, cue, n=0):
    """그 큐의 조작 칸에 `이렇게` 적힌 글 가운데 n번째 — 기호에 적을 이름, 주소, 파일 이름."""
    found = re.findall(r'`([^`]+)`', script[cue][1])
    if len(found) <= n:
        raise SystemExit(f'{cue}: 조작 칸에 적을 글이 {len(found)}개뿐이다 — {script[cue][1]}')
    return found[n]


def asks(path):
    """대본 끝의 「학생이 보내는 부탁 글」을 {번호: 글}로 — ChatGPT에 붙여 넣는 글(copy에 넣는다)."""
    found = {int(n): text for n, text in re.findall(r'^- 부탁 (\d+): (.+?)\s*$', (SCRIPTS / path).read_text(encoding='utf-8'), re.M)}
    if not found:
        raise SystemExit(f'부탁 글이 하나도 없다: {path}')
    return found


# ───────────── 글과 사진 ─────────────
def linked(text):
    """@5번이라고 적은 자리를 그 단계로 가는 링크로 바꾼 문단."""
    return '<p>' + re.sub(r'@(\d+)번', r'<a href="#s\1">\1번</a>', inl(text)) + '</p>'


def board(g, name, cap, boxes=(), number=True, right=1240, bottom=450):
    """그림판의 왼쪽 위 — 도구 줄과 그림이 함께 보이는 만큼만 크게."""
    return g.zoom(name, (0, 0, right, bottom), cap, boxes, number)


def bigger(lead='재생 단추가 안 보이면 그림이 너무 작은 거예요.'):
    """토큰 페이지에서 단추가 안 나올 때 — 이 페이지는 그림이 0.5배보다 작으면 재생 · 일시정지 · 마름모 단추를 모두 숨긴다. 그림은 파일을 놓은 반쪽 창에 맞춰 열리고 창을 키워도 그대로라, 윈도 배율이 125 ~ 150%인 노트북에서는 큰 그림이 모두 걸린다.
    Token Simulation을 켜는 할 일에 붙인다. 9-3 · 9-5 · 9-8 · 10-2 · 10-5 · 10-8 · 11-2가 이 글 하나를 쓰고, 영상에 얹은 글상자와 같은 말이다. 네 너비에서 재는 도구는 작업 폴더의 가이드/사진도구/토큰네너비.mjs."""
    return note(lead + ' 그림 위에 마우스를 올리고, `Ctrl`을 누른 채 휠을 앞으로 굴려서 단추가 나올 때까지만 키우세요. 터치패드에서는 그림 위에 두 손가락을 대고 조금씩 벌리면 됩니다.',
                '키우고 나면 그림이 왼쪽 위로 밀려나서 시작 이벤트가 안 보일 때가 많아요. 종이의 빈 데를 잡고 오른쪽 아래로 끌면 다시 나옵니다.')


# ───────────── BPMN 기호(SVG) ─────────────
INK = '#22242a'


def start(x, y, r=19): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff" stroke="{INK}" stroke-width="2"/>'
def end(x, y, r=18): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff" stroke="{INK}" stroke-width="4.5"/>'
def dot(x, y, color='#2458a8', r=9): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="#ffffff" stroke-width="2"/>'


def task(x, y, w, h, name='', size=15.5):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#ffffff" stroke="{INK}" stroke-width="2"/>' + (words(x + w / 2, y + h / 2 + 5.5, name, size, True, '#141b26') if name else '')


def gate(x, y, s=26):
    """배타 게이트웨이 — 가운데가 (x, y)인 마름모."""
    k = s * .3
    return (f'<path d="M{x} {y - s}L{x + s} {y}L{x} {y + s}L{x - s} {y}z" fill="#ffffff" stroke="{INK}" stroke-width="2"/>'
            f'<path d="M{x - k} {y - k}L{x + k} {y + k}M{x + k} {y - k}L{x - k} {y + k}" stroke="{INK}" stroke-width="4"/>')


def slash(x, y):
    """기본 흐름의 빗금."""
    return f'<path d="M{x - 7} {y + 4}L{x + 7} {y - 4}" stroke="{INK}" stroke-width="2.4"/>'


def signs():
    """이론에서 배운 기호 다섯 가지 — 9회차 이론 24 · 26 · 28장."""
    cols = (('시작 이벤트', '무슨 일이 생기면', '시작하는지'), ('작업', '누가 맡아서 하는', '일 하나'), ('배타 게이트웨이', '여러 길 가운데', '한 길로만 가는 곳'), ('기본 흐름', '다른 길에 안 맞으면', '모두 가는 길'), ('끝 이벤트', '어떻게', '끝났는지'))
    x = lambda i: 90 + 180 * i
    return art(900, 166, '테두리가 얇은 동그라미는 시작 이벤트, 모서리가 둥근 네모는 작업, 엑스가 든 마름모는 배타 게이트웨이, 빗금이 그어진 화살표는 기본 흐름, 테두리가 굵은 동그라미는 끝 이벤트라는 그림',
               start(x(0), 44, 22), task(x(1) - 42, 18, 84, 52), gate(x(2), 44, 30), arrow(x(3) - 46, 44, x(3) + 46, 44, color=INK), slash(x(3) - 28, 44), end(x(4), 44, 21),
               *(words(x(i), 106, a, 16.5, True, '#141b26') + words(x(i), 130, b, 14) + words(x(i), 149, c, 14) for i, (a, b, c) in enumerate(cols)))


# ───────────── 10 · 11회차가 더 쓰는 것 ─────────────
def spoken(script, cue, n=0):
    """그 큐의 말에서 “이렇게” 따온 남의 말 가운데 n번째 — 설비보전팀장이 그림을 보고 한 말 같은 것."""
    found = re.findall(r'“([^”]+)”', script[cue][0])
    if len(found) <= n:
        raise SystemExit(f'{cue}: 따온 말이 {len(found)}개뿐이다 — {script[cue][0]}')
    return found[n]


def talk(path):
    """이론 대본에서 “이렇게” 따온 말을 나온 차례대로 — path는 '10회차/대본/01_….md'."""
    found = re.findall(r'“([^”]+)”', (HERE.parents[1] / '산출물/통합반/이론' / path).read_text(encoding='utf-8'))
    if not found:
        raise SystemExit(f'따온 말이 하나도 없다: {path}')
    return found


def memo5(name):
    """메모장에 적는 (물음 다섯 줄, 답까지 적은 온 글) — 영상이 찍은 글(촬영/bpmn/<name>.py의 물음 · 답) 그대로다. 그 파일은 부르면 창을 띄워 찍으므로 글만 읽어 온다."""
    got = {t.id: ast.literal_eval(s.value) for s in ast.parse((HERE.parent / '촬영/bpmn' / f'{name}.py').read_text(encoding='utf-8')).body if isinstance(s, ast.Assign)
           for t in s.targets if isinstance(t, ast.Name) and t.id in ('물음', '답')}
    heads, said = got['물음'], [''] * 5
    for i, a in enumerate(got['답']):
        if isinstance(a, tuple):
            said[a[0] - 1] += a[2]      # 11회차 — (몇 번 물음, 사진 이름, 이어 붙는 글)
        else:
            said[i] = '\n'.join('   ' + x for x in a)      # 10회차 — 물음마다 답 몇 줄
    return '\n\n'.join(heads), '\n\n'.join(f'{q}\n{a}' for q, a in zip(heads, said))


def says(who, text):
    """그 사람이 한 말 그대로 — 할 일이나 설명 사이에 둔다."""
    return f'<div style="margin:14px 0;padding:12px 18px 13px;background:#fff;border:1px solid #cbd6ea;border-radius:10px;max-width:47em;color:#1a212c"><b style="display:block;font-size:15px;color:#7a8493">{inl(who)}</b>“{inl(text)}”</div>'


def fold(label, *xs):
    """먼저 생각해 보게 접어 두는 글(복사할 글은 ask)."""
    return f'<details style="margin:4px 0 14px"><summary>{inl(label)}</summary><div style="padding:0 16px 4px">{paras(xs)}</div></details>'


def letter(x, y, r=19):
    """봉투가 든 시작 이벤트."""
    w, h = round(r * .58, 1), round(r * .4, 1)
    return start(x, y, r) + f'<path d="M{x - w} {y - h}H{x + w}V{y + h}H{x - w}zM{x - w} {y - h}L{x} {y + h * .3:.1f}L{x + w} {y - h}" fill="none" stroke="{INK}" stroke-width="1.6"/>'


def person(x, y):
    """사용자 작업의 사람 모양 — (x, y)는 네모의 왼쪽 위."""
    return f'<circle cx="{x + 15}" cy="{y + 12}" r="4.6" fill="none" stroke="{INK}" stroke-width="1.6"/><path d="M{x + 7} {y + 27}c0 -7 3.5 -9.5 8 -9.5s8 2.5 8 9.5z" fill="none" stroke="{INK}" stroke-width="1.6"/>'


def gear(x, y):
    """서비스 작업의 톱니바퀴 — (x, y)는 네모의 왼쪽 위."""
    c = f'cx="{x + 16}" cy="{y + 16}"'
    return f'<circle {c} r="8.2" pathLength="64" fill="none" stroke="{INK}" stroke-width="3" stroke-dasharray="4 4"/><circle {c} r="6.6" fill="#ffffff" stroke="{INK}" stroke-width="1.6"/><circle {c} r="2.4" fill="none" stroke="{INK}" stroke-width="1.6"/>'


def clock(x, y, r=18):
    """테두리가 점선인 경계 타이머 — 시간이 지나도 하던 일을 멈추지 않는다."""
    ring = lambda k, fill: f'<circle cx="{x}" cy="{y}" r="{k}" pathLength="112" fill="{fill}" stroke="{INK}" stroke-width="1.7" stroke-dasharray="5 3"/>'
    return ring(r, '#ffffff') + ring(r - 3.6, 'none') + f'<circle cx="{x}" cy="{y}" r="{r - 7.6}" fill="none" stroke="{INK}" stroke-width="1.7"/><path d="M{x} {y - r + 11}V{y}L{x + r - 12.5} {y + 2}" fill="none" stroke="{INK}" stroke-width="1.7"/>'


def solid(x, y, r=18):
    """테두리가 이어진 경계 타이머 — 시간이 지나면 하던 일을 그만둔다."""
    return re.sub(r' stroke-dasharray="[^"]*"', '', clock(x, y, r))


def signs2():
    """9회차 이론 24 · 29 · 30 · 31장에서 배운 기호 — signs() 밑에 이어서 둔다."""
    cols = (('풀과 레인', '누가 하는 일인지', '줄로 나눈 자리'), ('봉투가 든 시작', '밖에서 소식이 오면', '시작하는 일'), ('사용자 작업', '사람이 직접 답해야', '끝나는 일'), ('서비스 작업', '시스템이 알아서', '하는 일'), ('경계 타이머(점선)', '늦으면 알리고', '계속 기다린다'))
    x = lambda i: 90 + 180 * i
    return art(900, 166, '가로줄로 나눈 큰 상자는 풀과 레인, 봉투가 든 동그라미는 소식이 와서 시작하는 일, 사람 모양이 붙은 네모는 사용자 작업, 톱니바퀴가 붙은 네모는 서비스 작업, 네모 테두리에 붙은 점선 시계는 경계 타이머라는 그림',
               f'<path d="M{x(0) - 50} 14H{x(0) + 50}V74H{x(0) - 50}zM{x(0) - 38} 14V74M{x(0) - 38} 34H{x(0) + 50}M{x(0) - 38} 54H{x(0) + 50}" fill="#ffffff" stroke="{INK}" stroke-width="2"/>', letter(x(1), 44, 22),
               task(x(2) - 42, 18, 84, 52), person(x(2) - 42, 18), task(x(3) - 42, 18, 84, 52), gear(x(3) - 42, 18), task(x(4) - 42, 10, 84, 48), clock(x(4), 58),
               *(words(x(i), 106, a, 16.5, True, '#141b26') + words(x(i), 130, b, 14) + words(x(i), 149, c, 14) for i, (a, b, c) in enumerate(cols)))


# ───────────── 포털에 그림을 넣는 편(9-7 · 9-8) — 창 이름은 11회차와 같은 말로 부른다 ─────────────
SITE = DRAW.removesuffix('9-3')
MENU, FLOWS, STEP, DEPLOY = '포털 왼쪽 메뉴', '포털 · 흐름', '포털 · 단계를 정하는 창', '포털 · 배포 창'
SIM, CASES, CARD, PROGRESS = '포털 · 결함 시뮬레이션', '포털 · 처리 건', '포털 · 처리 건의 내가 할 일', '포털 · 처리 건의 진행 상황'
NEW = f'시작하기 전에 포털을 새 판으로 바꾸세요. [4-3 가이드의 2번]({SITE}4-3#s2) ‘새 판을 받아서 다시 켜기’를 그대로 하면 됩니다. 전에 받은 적이 있어도 이번에 한 번 더 하세요. 4-3의 1번에는 ‘설비 대장’이 보이면 2번을 건너뛰라고 되어 있지만, 이번에는 보여도 2번을 하세요. 지금까지 실습한 기록은 그대로 남아요.'      # 9-7 · 10-3 · 10-6 · 10-8 · 11-3 · 11-4 — 화면은 옛 판과 거의 같아 눈으로 가르지 못하니 조건 없이 받게 한다(11회차는 저장된 인계안이 2호기 답이고 「예약한 설비」가 맞게 나오는 판부터 두 쪽이 맞는다)
COOLING = '완성본 · 9-5 실습 · 쿨러 경보 그리기.bpmn'      # 9-5를 못 끝낸 학생이 클래스룸 9-7 · 9-8에서 받는 그림
