"""만든 대본 창이 수업에서 멈추거나 학생에게 보이지 않는지 본다.
쓰는 법: <py> 대본창시험.py "<대본 창.pyw>"         화면 한쪽에 붙은 모양으로 — 다 안 들어가는 장면, 글자가 많이 작아진 장면, 사진이 빠진 장면, F9만 눌러 끝까지 가는 길, 쉬는 시간의 시계,
                                               「막히면」에서 하던 장면으로 돌아오기, 복사 단추, 「빠르게」, 「▶」 줄(프로그램 켜기와 키 넣기는 흉내로 본다). 창을 화면 밖에 띄우고 F키도 화면 자리도 잡지 않아 PC를 쓰는 중에도 된다.
                                               장면을 넷으로 나눠 창 여덟이 함께 돈다(한 창으로 다 넘기면 4분이 넘는다)
        <py> 대본창시험.py "<대본 창.pyw>" --띄움   떠 있는 모양으로 같은 것을 본다
        <py> 대본창시험.py "<대본 창.pyw>" --빔    두 번째 화면을 1초에 60장 찍어 대본이 비치는지 본다 — 한쪽에 붙은 채로, 그다음 떠 있는 채로(넘기면서, 끌고 다니면서, 그리고 일부러 숨기기를 끄고 — 마지막 것은 걸려야 맞다).
                                               화면에 창이 뜨고 빔이 덮이니 PC를 쓰지 않을 때만 한다. 방금 입력이 있었으면 멈춘다"""
import ctypes
import glob
import json
import math
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import types
import urllib.request
from ctypes import wintypes as w
from pathlib import Path
u = ctypes.windll.user32


def 불러오기(파일, 바탕=None):
    m = types.ModuleType('대본창')
    exec(compile(Path(파일).read_text(encoding='utf-8'), str(파일), 'exec'), m.__dict__)
    m.기억자리 = Path(tempfile.mkdtemp()) / '기억.json'      # 강사가 어디까지 했는지 적힌 진짜 기억은 건드리지 않는다
    if 바탕:
        m.종이 = 바탕

    def 바로멈춤(s, *오류):      # 창은 오류를 알림으로 띄우고 기다린다 — 시험에서는 그대로 멎어 버리니 적고 끝낸다
        traceback.print_exception(*오류)
        for x in 붙은것:
            x.떼기()
        os._exit(3)
    m.대본창.report_callback_exception = 바로멈춤
    붙은것, 원래 = [], m.붙기.__init__
    m.붙기.__init__ = lambda s: (원래(s), 붙은것.append(s))[0]
    m.준비()
    return m


class 없는것:
    """키를 듣는 척만 한다."""
    def __init__(s, *a, **k):
        s.줄, s.못쓰는것 = queue.Queue(), []

    def __call__(s, *a, **k):
        return True

    def __getattr__(s, 이름):
        return s


class 가짜빔:
    켜짐, 판 = False, None

    def __init__(s, *a):
        pass

    def 켜기(s, *a):
        s.켜짐 = True
        return True

    def 끄기(s):
        s.켜짐 = False

    def 비추기(s):
        pass

    def 빼기(s, *a):
        return True


class 가짜붙기:
    def 붙이기(s, 창, 화면칸, 쪽, 폭):
        l, t, r, b = 화면칸
        return (l, t, l + 폭, b - 60) if 쪽 == '왼쪽' else (r - 폭, t, r, b - 60)

    def 떼기(s):
        pass


def 넘기기(파일, 띄움=False):
    모양, 나눔 = ['--띄움'] if 띄움 else [], 4
    일들 = [subprocess.Popen([sys.executable, __file__, 파일, *모양, f'--몫={k}'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8') for k in [*(f'{n}/{나눔}' for n in range(나눔)), '길', '빠름', '누름', '복사']]
    나옴 = [p.communicate() for p in 일들]
    for p, (글, 오류) in zip(일들, 나옴):
        if p.returncode:
            raise SystemExit(f'시험이 멈췄다 {p.args[-1]}\n{글}{오류}')
    *몫들, 빠름, 누름, 복사 = [json.loads(글) for 글, _ in 나옴]
    넘침, 작음, 사진빠짐 = ([어디 for _, 어디 in sorted(sum((x[이름] for x in 몫들[:-1]), []))] for 이름 in ('넘침', '작음', '사진빠짐'))
    본것, 모두, 길 = sum(x['본것'] for x in 몫들[:-1]), 몫들[-1]['모두'], 몫들[-1]
    print('넘겨 본 장면', 본것, '/', 모두)
    print('창에 다 안 들어가는 장면', len(넘침), *넘침, sep='\n  ')
    print('글자가 많이 작아진 장면', len(작음), *작음, sep='\n  ')
    print('사진이 빠진 장면(「사진」을 누르면 크게 뜬다)', len(사진빠짐), *사진빠짐, sep='\n  ')
    print('「막히면」에서 하던 장면으로', '돌아온다' if all(길['돌아옴']) else f'돌아오지 못한다 {길["돌아옴"]}', '| 나갔다 오면 시계', 길['시계'])
    print('F9만 눌러', '끝까지 갔다' if 길['끝까지'] else f'끝까지 가지 못했다 — {길["마지막"]}', '| 쉬는 시간', len(길['쉼']), '곳', '시계가 멈춘다' if all(길['쉼']) else '시계가 멈추지 않는다')
    print('복사 단추', f'{len(복사)}가지를 눌러 그대로 복사된다' if all(복사.values()) else f'그대로 복사되지 않는다 {[x for x, 됨 in 복사.items() if not 됨]}')
    print('「빠르게」', '꼭 할 것만 차례로 나오고, 다시 누르면 한 글자도 빠지지 않는다' if all(빠름.values()) else f'안 되는 것 {[x for x, 됨 in 빠름.items() if not 됨]}')
    print('「▶」 줄', '모두 된다' if all(누름.values()) else f'안 되는 것 {[x for x, 됨 in 누름.items() if not 됨]}')
    return 1 if not all(누름.values()) or not all(빠름.values()) or not all(복사.values()) or 본것 != 모두 or 넘침 or not 길['끝까지'] or not all(길['쉼']) or not all(길['돌아옴']) or 길['시계'] != ['6분째', '0분째'] else 0


def 복사시험(파일):
    """복사할 글을 하나씩 눌러 그대로 들어갔는지 보고, 마지막에는 누르자마자 창을 닫아 본다(그러면 오류가 났었다). 클립보드까지 따로인 자리(창 스테이션)로 옮겨 가서 해, 쓰던 사람이 복사해 둔 것은 그대로다."""
    ctypes.windll.kernel32.CreateMutexW.restype = u.CreateWindowStationW.restype = u.CreateDesktopW.restype = w.HANDLE
    ctypes.windll.kernel32.WaitForSingleObject(w.HANDLE(ctypes.windll.kernel32.CreateMutexW(None, False, '대본창시험_복사')), 60000)      # 그 자리는 하나뿐이라, 두 시험을 함께 돌리면 차례를 기다린다
    if not u.SetProcessWindowStation(w.HANDLE(u.CreateWindowStationW(None, 0, 0x10000000, None))) or not u.SetThreadDesktop(w.HANDLE(u.CreateDesktopW('시험', None, None, 0, 0x10000000, None))):
        raise SystemExit('따로 시험할 자리를 만들지 못했다')
    m = 불러오기(파일)
    m.키듣기, m.빔, m.붙기, m.화면바꾸기, m.대본창.살피기 = 없는것, 가짜빔, 가짜붙기, lambda n: False, lambda s: None
    m.빔.비추기, m.빔.판 = (lambda s: time.sleep(.016)), property(lambda s: a)
    m.u.GetClipboardData.restype, m.k.GlobalLock.restype, m.k.GlobalLock.argtypes = w.HANDLE, ctypes.c_void_p, [ctypes.c_void_p]
    a, 답 = m.대본창(), {}
    if not any(y['복사'] for x in m.자료['실습'] for y in x['장면']):      # 복사할 것이 없는 수업
        print('{}')
        return 0
    속 = lambda 글: m.여기.joinpath(*글).read_text(encoding='utf-8').strip() if isinstance(글, list) else 글      # 키 글처럼 창 옆의 파일에서 읽는 것
    m.여기 = Path(파일).resolve().parent
    없음, 없는글 = [], [(i, j, n) for i, x in enumerate(m.자료['실습']) for j, y in enumerate(x['장면']) for n, (_, 글, _) in enumerate(y['복사']) if isinstance(글, list) and not m.여기.joinpath(*글).is_file()]
    for i, j, n in 없는글:      # 키 없이 지은 판 — 빈 글이나 {키}라는 글자를 복사하지 않고 없다고 알려야 한다
        a.열기(i, j)
        a.복사차례 = n
        a.복사()
        없음.append('없습니다' in a.참고.cget('text') and '복사됨' not in a.복사단추.cget('text'))
        m.자료['실습'][i]['장면'][j]['복사'][n][1] = '없는 글'
    모두 = list({str(글): (i, j, n, 이름, 속(글)) for i, x in enumerate(m.자료['실습']) for j, y in enumerate(x['장면']) for n, (이름, 글, _) in enumerate(y['복사'])}.values())
    것들 = [x for x in 모두 if isinstance(m.자료['실습'][x[0]]['장면'][x[1]]['복사'][x[2]][1], list)]
    것들 += [x for x in 모두 if x not in 것들][:12]

    def 누르기():
        i, j, n, _, _ = 것들[len(답) % len(것들)]
        a.열기(i, j)
        a.복사차례 = n
        if len(답) == len(것들):
            a.after_idle(a.끝내기)      # 누르자마자 ✕
        a.복사()
        if len(답) < len(것들):
            a.after(80, 보기)

    def 보기():
        *_, 이름, 글 = 것들[len(답)]
        m.u.OpenClipboard(None)
        칸 = m.u.GetClipboardData(13)
        붙음 = ctypes.wstring_at(m.k.GlobalLock(칸)) if 칸 else ''
        m.u.CloseClipboard()
        답[이름, 글] = 붙음.replace('\r\n', '\n') == 글.replace('\r\n', '\n') and '복사됨' in a.복사단추.cget('text')
        누르기()
    a.after(200, 누르기)
    a.after(20000, lambda: (print('복사 시험이 20초 안에 끝나지 않았다', file=sys.stderr, flush=True), os._exit(5)))
    a.mainloop()
    print(json.dumps({f'{이름[:20]} · {n}': 됨 for n, ((이름, _), 됨) in enumerate(답.items())} | ({f'키 없이 지어 없는 글 {len(없음)}개는 없다고 알린다': all(없음)} if 없음 else {}), ensure_ascii=False))
    return 0


def 빠름시험(m, a):
    """「빠르게」를 켜고 F9만 누르면 꼭 할 장면만 차례로 들르고(F8은 거꾸로), 건너뛰어도 되는 말은 글에도 복사 단추에도 없다. 바꿔 본 것을 되돌리는 단계는 하던 중이면 지나치지 않는다. 끄면 원고의 말이 한 글자도 빠지지 않는다."""
    답, a.맞추기, 글 = {}, lambda: None, lambda: a.글.get('1.0', 'end')
    벗긴 = lambda t: re.sub(r'\{\{|\}\}|\*\*|[⟦⟧]', '', t)
    짧은 = lambda t: 벗긴(' '.join(x.strip() for x in re.split(r'\{\{.+?\}\}', t) if x.strip()))

    def 넘김(누름):
        앞 = a.i, a.j
        for _ in range(30):      # 글이 길면 먼저 내린다
            누름()
            if (a.i, a.j) != 앞:
                return a.j if a.i == 앞[0] else None

    def 간길(j, 누름, 끝):
        a.장면(j) if a.i == i else a.열기(i, j)
        길 = [j]
        while 길[-1] is not None and 길[-1] != 끝 and len(길) < 300:
            길.append(넘김(누름))
        return 길
    for i, x in enumerate(m.자료['실습']):
        if not x['장']:
            continue
        장면들, b = x['장면'], x['번호']
        끝 = next(j for j, y in enumerate(장면들) if y['끝'] or y['이어서'])
        꼭 = [j for j in range(끝 + 1) if not 장면들[j]['빼도됨'] and not 장면들[j]['건너뜀']]
        a.열기(i, 0)
        for 켬 in (False, True):
            if a.빠름 != 켬:
                a.빠름바꾸기()
            본글 = []
            for j, y in enumerate(장면들):
                a.장면(j)
                t, 말들, 빼 = 글(), [z for z in y['말'] if isinstance(z, str)], 켬 and not y['빼도됨']
                본글.append('{{' not in t and '}}' not in t and all((짧은(z) if 빼 else 벗긴(z)) in t for z in 말들) and len(a.복사할것()) == sum(not (빼 and c[2]) for c in y['복사']) and
                          not (빼 and any(len(벗긴(z)) > 8 and 벗긴(z) in t for 말 in 말들 for z in re.findall(r'\{\{(.+?)\}\}', 말))) and all((z[-3] in t) != (빼 and z[-1]) for z in [*([None, *c] for c in ([z[0], z[1], z[3]] for z in y['할일'])), *(z for z in y['말'] if isinstance(z, list))]) and ((a.남은글.cget('text') != '') == (j <= 끝)))
            답[f'{b} {"빠르게" if 켬 else "다 보기"} 글 — 어긋난 장면 {[j + 1 for j, 됨 in enumerate(본글) if not 됨]}'] = all(본글)
        앞으로, 뒤로 = 간길(0, a.다음, 끝), 간길(끝, a.이전, 0)
        답[f'{b} F9는 꼭 할 장면만 들른다(간 길 {앞으로[:3]}… {len(앞으로)}곳, 꼭 {len(꼭)}곳)'] = 앞으로 == 꼭
        답[f'{b} F8은 거꾸로 간다'] = 뒤로 == 꼭[::-1]
        for 묶 in dict.fromkeys(y['묶음'] for y in 장면들 if y['묶음']):
            안 = [j for j, y in enumerate(장면들) if y['묶음'] == 묶]
            다음곳 = 간길(안[0], a.다음, 안[-1])
            답[f'{b} 「{묶}」 단계는 하던 중이면 끝까지 간다'] = 다음곳 == [j for j in 안 if not 장면들[j]['빼도됨'] or j == 안[0]] and (not 장면들[안[-1]]['정리로'] or 넘김(a.다음) == 장면들[안[-1]]['갈곳'])
        a.빠름바꾸기()
        답[f'{b} 끄면 다시 모든 장면을 들른다'] = 간길(0, a.다음, 끝) == list(range(끝 + 1))
    return 답


def 누름시험(m, a):
    """키는 내가 받아서 푼 폴더에만 들어가고, 연습용 · 완성본에는 들어가지 않는다. VS Code는 빈 창으로 켠다."""
    곳, 답, 켠것 = Path(tempfile.mkdtemp()), {}, []
    m.여기, m.받는곳 = 곳 / '바탕화면/실습', lambda: 곳 / '다운로드'
    for p in ('바탕화면/실습/수업용/ontology-lab', '바탕화면/실습/연습용/ontology-lab', '바탕화면/실습/완성본/ontology-lab', '다운로드/ontology-lab', '다운로드/실습자료 · 2-4/ontology-lab', '다운로드/다른것'):
        (곳 / p).mkdir(parents=True)
        (곳 / p / 'run.py').write_text('')
    a.키넣기()
    답['수업용에 키가 없으면 알린다'] = '키가 없습니다' in a.참고.cget('text')
    (곳 / '바탕화면/실습/수업용/graph-lab').mkdir()
    for 랩 in ('graph-lab', 'ontology-lab'):      # 키가 든 폴더가 여럿이어도 저마다 제 이름의 폴더로 간다
        (곳 / f'바탕화면/실습/수업용/{랩}/.env').write_text(f'LLM_API_KEY={랩}')
    a.키넣기()
    답['받은 폴더에만 키가 들어간다'] = {str(p.parent.relative_to(곳)).replace('\\', '/') for p in 곳.rglob('.env')} == {'바탕화면/실습/수업용/graph-lab', '바탕화면/실습/수업용/ontology-lab', '다운로드/ontology-lab', '다운로드/실습자료 · 2-4/ontology-lab'} and (곳 / '다운로드/ontology-lab/.env').read_text() == 'LLM_API_KEY=ontology-lab'
    (곳 / '다운로드/다른것/ontology-lab').mkdir()
    a.비켜두기(time.strftime('%Y-%m-%d'))
    그대로 = (곳 / '다운로드/ontology-lab').is_dir()
    a.비켜두기('2999-01-01')
    답['전에 푼 폴더만 비켜 둔다'] = 그대로 and not (곳 / '다운로드/ontology-lab').exists() and len(list((곳 / '다운로드').glob('ontology-lab (지난 것 *)/.env'))) == 1 and (곳 / '다운로드/다른것/ontology-lab').is_dir()
    m.os.startfile, 원래 = lambda p, arguments='', show_cmd=1: 켠것.append((Path(p).name, arguments, show_cmd)), m.os.startfile
    try:
        (m.여기 / '현장 9회 교재.pptx').write_text('')
        (m.여기 / '~$현장 9회 교재.pptx').write_text('')
        m.자료['포털'], 본포털 = '', m.자료.get('포털')
        a.켜기()
        셋, 켠것[:] = sorted(켠것), []
        (곳 / '포털/setup').mkdir(parents=True)
        (곳 / '포털/setup/시작.bat').write_text('')
        m.자료['포털'] = str(곳 / '포털')
        a.켜기()
    finally:
        m.os.startfile, m.자료['포털'] = 원래, 본포털
    답['교재 · VS Code · Docker를 켠다'] = 셋 == [('Code.exe', '--new-window', 1), ('Docker Desktop.exe', '', 1), ('현장 9회 교재.pptx', '', 1)]
    답['포털 폴더를 주면 포털도 작업 표시줄에 켠다'] = [x for x in 켠것 if x not in 셋] == [('시작.bat', '', 7)]
    연것, 원래열기, 원래잇기 = [], m.webbrowser.open, m.socket.create_connection
    try:
        m.webbrowser.open = 연것.append
        for 켜짐 in (False, True):
            def 잇기(*_):
                if not 켜짐:
                    raise ConnectionRefusedError
                return m.socket.socket()
            m.socket.create_connection = 잇기
            a.포털열기()
            답['포털이 켜져 있으면 연다' if 켜짐 else '꺼져 있으면 열지 않고 사진으로 하라고 한다'] = (연것 == ['http://localhost:8088/#/scenario']) if 켜짐 else (not 연것 and '사진을 보면서' in a.참고.cget('text'))
    finally:
        m.webbrowser.open, m.socket.create_connection = 원래열기, 원래잇기
    켠것[:] = []
    m.os.startfile = lambda p, arguments='', show_cmd=1: 켠것.append((Path(p).parent.name, Path(p).name, show_cmd))
    try:
        (m.여기 / '완성본/공장').mkdir()
        a.완성본열기()
        답['켤 것이 없는 완성본이면 알린다'] = not 켠것 and '「완성본」이 없습니다' in a.참고.cget('text')
        (m.여기 / '완성본/공장/열기.bat').write_text('')
        a.완성본열기()
        답['완성본을 작업 표시줄에 켠다'] = 켠것 == [('공장', '열기.bat', 7)]
    finally:
        m.os.startfile = 원래
    첫실습 = next(n for n, x in enumerate(m.자료['실습']) if x['장'])
    if 가이드 := m.자료['실습'][첫실습]['가이드파일']:
        (m.여기 / 가이드).write_text('가이드 글', encoding='utf-8')
        j, 연것[:] = next(j for j, y in enumerate(m.자료['실습'][첫실습]['장면']) if y['앵커']), []
        try:
            m.webbrowser.open = 연것.append
            a.열기(첫실습, j)
            a.가이드()
        finally:
            m.webbrowser.open = 원래열기
        with urllib.request.urlopen(연것[0]) as r:
            답['「가이드」가 옆의 파일을 그 단계로 연다'] = r.read().decode('utf-8').startswith('가이드 글<script>') and 연것[0].endswith(m.자료['실습'][첫실습]['장면'][j]['앵커'])
        어디 = lambda: json.loads(urllib.request.urlopen(연것[0].rsplit('/', 1)[0] + '/where').read())
        본것, 마지막 = [], m.자료['실습'][첫실습]['장면'][j]['보일곳']
        for n, y in enumerate(m.자료['실습'][첫실습]['장면']):
            a.장면(n)
            마지막 = y['보일곳'] or 마지막
            본것.append(어디() == 마지막)
        답['장면을 넘기면 열어 둔 가이드가 갈 곳이 바뀐다'] = all(본것)
    a.기억['어디까지'] = {}
    if 첫실습 and m.자료['실습'][-1]['장']:      # 준비가 맨 앞인 창 — 보다가 닫고 다시 켜면 F9가 첫 실습을 연다
        a.열기(0, 1)
        a.i = None
        a.다음()
        답['준비를 보다 닫아도 다음은 첫 실습'] = (a.i, a.j) == (첫실습, 0)
    답['누를 줄이 모두 창에 있다'] = all(callable(getattr(a, x[2], None)) for y in m.자료['실습'] for z in y['장면'] for x in z['할일'] if x[2])
    return 답


def 한몫(파일, 띄움, 몫):
    if 몫 == '복사':
        return 복사시험(파일)
    m = 불러오기(파일)
    m.키듣기, m.빔, m.붙기 = 없는것, 가짜빔, 가짜붙기
    m.마우스화면 = lambda: ((-4000, 0, -2080, 1080), (-4000, 0, -2080, 1020))      # 화면 밖
    m.기억자리.write_text('{"붙임": null, "사진": false}' if 띄움 else '{}', encoding='utf-8')
    m.대본창.돌기 = m.대본창.살피기 = lambda s: None      # 비추는 일이 없으면 돌기가 쉬지 않고 돌아 update()가 돌아오지 않는다
    더 = [0]
    m.time = types.SimpleNamespace(time=lambda: time.time() + 더[0], sleep=time.sleep, strftime=time.strftime, localtime=time.localtime)
    a, 자 = m.대본창(), m.자료['실습']
    글꼴, 줄임 = a.글꼴, [0]

    def 잰글꼴(n=0):
        줄임[0] = n
        글꼴(n)
    a.글꼴 = 잰글꼴

    def 그리기():
        a.update_idletasks()
        a.update()
    그리기()
    모든 = [(i, j) for i, x in enumerate(자) for j in range(len(x['장면']))]
    if 몫 in ('누름', '빠름'):
        print(json.dumps({'누름': 누름시험, '빠름': 빠름시험}[몫](m, a), ensure_ascii=False))
        return 0
    if 몫 != '길':
        k, 나눔 = map(int, 몫.split('/'))
        넘침, 작음, 사진빠짐 = [], [], []
        for i, j in 모든[k::나눔]:
            x, y = 자[i], 자[i]['장면'][j]
            a.열기(i, j)
            그리기()
            어디 = f'{x["번호"]} {j + 1}번째 장면 「{y["제목"]}」'
            if a.글.yview()[1] < .999:
                넘침.append(((i, j), 어디))
            elif 줄임[0] >= a.px(5):
                작음.append(((i, j), f'{어디} -{줄임[0]}'))
            보임 = len(a.안사진.winfo_children()) // 2 if a.안사진.winfo_ismapped() else 0
            if not 띄움 and 보임 < len(y['사진']):
                사진빠짐.append(((i, j), f'{어디} {len(y["사진"])}장 가운데 {보임}장'))
        a.destroy()
        print(json.dumps({'본것': len(모든[k::나눔]), '넘침': 넘침, '작음': 작음, '사진빠짐': 사진빠짐}, ensure_ascii=False))
        return 0
    돌아옴, i = [], next(n for n, x in enumerate(자) if x['장'])
    막힘 = next(j for j, y in enumerate(자[i]['장면']) if y['막힘'])
    for 누름 in (a.이전, a.다음):      # 「막히면」을 보고 F8, 또는 마지막까지 보고 F9
        a.열기(i, 7)
        a.목차()
        a.장면(막힘 if 누름 == a.이전 else len(자[i]['장면']) - 1)
        누름()
        돌아옴.append(a.j == 7)
    a.시작.clear()
    a.떠난.clear()
    시계 = []
    for 떠나 in (60, 1200):      # 잠깐 나왔다 오면 이어서 세고, 수업 전에 열어 본 것이면 처음부터 센다
        a.열기(i, 0)
        더[0] += 300
        a.처음()
        더[0] += 떠나
        a.열기(i, 0)
        a.빔상태()
        시계.append(a.시계.cget('text'))
    a.글꼴(a.px(9))
    a.맞추기 = lambda: None      # 창에 다 들어가는지는 다른 몫이 본다 — 여기서는 F9가 가는 길만 본다
    a.i = None
    a.시작.clear()
    a.떠난.clear()
    a.기억['어디까지'] = {}
    a.처음()
    길, 쉼 = [], []
    for _ in range(sum(len(x['장면']) for x in 자) * 2):
        a.다음()
        그리기()
        길.append('첫 화면' if a.i is None else (a.i, a.j))
        if a.i is not None and 자[a.i]['장면'][a.j]['쉼']:
            가 = a.시계.cget('text')
            더[0] += 600
            a.빔상태()
            쉼.append(가 == a.시계.cget('text'))
        if a.i is None and len(길) > 1 and 길[-2][0] == len(자) - 1:
            break
    a.destroy()
    print(json.dumps({'모두': len(모든), '돌아옴': 돌아옴, '시계': 시계, '쉼': 쉼, '마지막': 길[-1], '끝까지': 길[-1] == '첫 화면' and {x[0] for x in 길 if x != '첫 화면'} == set(range(len(자)))}, ensure_ascii=False))
    return 0


def 빔시험(파일):
    return max(빔한번(파일, 붙임) for 붙임 in ('오른쪽', None))


def 빔한번(파일, 붙임):
    class 입력(ctypes.Structure):
        _fields_ = [('크기', w.UINT), ('때', w.DWORD)]
    l = 입력(ctypes.sizeof(입력))
    u.GetLastInputInfo(ctypes.byref(l))
    if 붙임 and ctypes.windll.kernel32.GetTickCount() - l.때 < 45000:
        raise SystemExit('PC를 쓰는 중이라 하지 않는다')
    m = 불러오기(파일, '#ff00ff')      # 바탕을 눈에 띄는 색으로 — 새면 이 색이 빔에 보인다
    m.기억자리.write_text(json.dumps({'붙임': 붙임}), encoding='utf-8')
    a, 도구 = m.대본창(), glob.glob('C:/Users/*/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_*/ffmpeg-*/bin/ffmpeg.exe')[0]

    def 한일():      # update()는 비추는 일이 밀리면 돌아오지 않는다 — 진짜 창처럼 일을 하나씩 한다
        if not a.tk.dooneevent(2):
            time.sleep(.002)

    def 기다리기(초):
        끝 = time.time() + 초
        while time.time() < 끝:
            한일()

    def 찍기(초, 하는일):
        p = subprocess.Popen([도구, '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', 'ddagrab=output_idx=1:framerate=60', '-t', str(초), '-vf', 'hwdownload,format=bgra,scale=480:270:flags=area,format=rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
        통, n, 처음때 = [], 0, time.time()
        실 = threading.Thread(target=lambda: 통.append(p.stdout.read()))
        실.start()
        while 실.is_alive():
            if time.time() - 처음때 >= n * .02:
                하는일(n)
                n += 1
            한일()
        크 = 480 * 270 * 3
        장들 = [통[0][i:i + 크] for i in range(0, len(통[0]) - 크 + 1, 크)]
        return len(장들), sum(sum(1 for r, g, b in zip(f[0::9], f[1::9], f[2::9]) if r > 190 and g < 70 and b > 190) > 20 for f in 장들)

    그려짐 = []

    def 넘김(n):
        if n % 14 == 0:
            a.장면((a.j + 1) % 30)
            때 = time.time()
            a.after_idle(lambda: 그려짐.append(time.time() - 때))

    def 끌기(n):
        a.잡음 = (60, 20)
        a.제목.event_generate('<B1-Motion>', rootx=int(1900 + 1850 * math.sin(n * .05)), rooty=int(500 + 480 * math.cos(n * .085)))
    a.열기(1, 0)
    기다리기(.8)
    if not a.빔.켜짐:
        raise SystemExit('두 번째 화면이 없어 빔이 켜지지 않았다')
    본 = {'넘기면서': 찍기(3, 넘김), '끌고 다니면서': 찍기(3, 끌기)}
    if 붙임:      # 붙은 대본은 비출 자리 밖에 있다 — 숨기기를 끈 것이 보이려면 큰 사진을 띄운다
        a.사진창.configure(bg='#ff00ff')
        a.사진바꾸기()
        for x in a.사진판.winfo_children():
            x.configure(image='', bg='#ff00ff', width=60, height=20)
        기다리기(.3)
        u.SetWindowDisplayAffinity(w.HWND(m.겉창(a.사진창)), 0)
    u.SetWindowDisplayAffinity(w.HWND(m.겉창(a)), 0)
    m.돋.MagSetWindowFilterList(a.빔.렌즈, 0, 0, None)
    본['숨기기를 끄고(걸려야 맞다)'] = 찍기(1.5, lambda n: None)
    a.끝내기()
    for 때, (장, 걸림) in 본.items():
        print(f'{"붙은 채" if 붙임 else "떠 있는 채"} {때} 찍은 {장}장 가운데 대본이 비친 장 {걸림}')
    print(f'넘긴 뒤 글이 그려지기까지 가장 오래 걸린 때 {max(그려짐) * 1000:.0f}ms ({len(그려짐)}번)')
    return 0 if [x[1] > 0 for x in 본.values()] == [False, False, True] and max(그려짐) < .5 else 1


if __name__ == '__main__':
    몫 = [x.removeprefix('--몫=') for x in sys.argv[2:] if x.startswith('--몫=')]      # 넘기기가 스스로 나눠 부를 때만
    남은 = [x for x in sys.argv[2:] if not x.startswith('--몫=')]
    if len(sys.argv) < 2 or 남은 not in ([], ['--빔'], ['--띄움']):
        raise SystemExit(__doc__)
    sys.stdout.reconfigure(encoding='utf-8')
    띄움 = 남은 == ['--띄움']
    sys.exit(빔시험(sys.argv[1]) if 남은 == ['--빔'] else 한몫(sys.argv[1], 띄움, 몫[0]) if 몫 else 넘기기(sys.argv[1], 띄움))
