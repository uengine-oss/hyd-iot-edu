"""통합반 3회차 실습1 「운전 조건과 성과 기준에 따른 조치 결과 비교하기」 가이드 사진 가운데, 영상(2026-11-20 판, 고장 없는 설비)과 지금 포털의 화면이
달라진 장면을 지금 포털에서 직접 찍고 빨간 표시를 그린다. 영상 프레임에서 뽑는 나머지 사진은 `사진_조치결과비교.py`가 맡는다(사진 하나에 만드는 곳 하나).
언제: 가이드의 시작 상태가 「쿨러 열화를 넣은 뒤」로 바뀐 2026-11-24부터(main 647216679 — 고장 없는 설비에서는 [모의 판단]이 판단을 보류한다).
      화면이 바뀐 장면은 다섯 묶음이다: 열화 주입과 카드 반려(새 준비 단계), 규칙 판단 결과(결론이 원인을 말한다), 1순위가 바뀌는 값(위약금을 낮추면 1순위가
      「부하 70 %와 야간 핀 세척」으로), 성과 지표(그날 최고 유온으로 재는 인터록 여유가 미달 — 목표를 낮춰 판정을 본다).

PYTHONUTF8=1 .venv314/Scripts/python.exe workspace/강의제작/제작도구/촬영/포털/사진_조치결과비교_화면.py --work 작업/<작업>/화면
    → `산출물/통합반/실습/03회차/랩/03일차_실습1_조치결과비교/images/<이름>.jpg`와 `실습시작/capture-provenance.json`의 그 사진 항목.
    그다음 `실습시작/build_session3_whatif.py`.
- 떠 있는 포털(촬영도구/config.json의 portal)에 HYD-01 쿨러 열화를 넣고, 열린 처리 건의 카드를 반려하고, 유온이 61.5 ℃를 넘은 뒤 판단 · 손익 · 성과 지표
  장면을 찍고, 끝나면(실패해도) [쿨러 복구]를 보낸다. 실제 AI가 카드를 내므로 수업 중계 호출 한 번이 든다(키가 없으면 재생 모드의 카드).
  HYD-01이 「운전 중」이 아니면 멈춘다 — 앞 결함이 남은 채 찍으면 학생의 화면과 다르다. 뒤쪽 장면에서 멈췄으면 포털에서 열화를 넣고 그 카드를
  반려한 뒤 `--판단부터`로 부르면 열화 주입 · 반려 사진은 앞 실행의 원본(`--work`의 png와 표시 json)을 쓰고 규칙 판단부터 찍는다.
- 화면은 영상과 같은 크기다(CSS 1280×720 × 배율 1.5 = 1920×1080 — 촬영도구/config.json의 viewport). 빨간 표시는 짚을 요소의 실제 상자(CSS 좌표 × 1.5)에
  여백을 더해 그리고, 그리기 전에 `사진_지식지도.mark_problems`로 표시가 글자를 가로지르지 않는지 본다. 하나라도 어기면 아무 사진도 쓰지 않는다.
- 원본 화면(`--work`, git 밖)은 늘 그대로 두고 표시는 원본에 다시 그린다. 근거에는 main 커밋, 찍은 시각, 원본 sha256, 표시 좌표가 남는다.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import subprocess
import sys
import time

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(HERE))
from 사진_지식지도 import INK, RED, WIDTH, mark_problems, text_pixels  # noqa: E402

LAB = 'workspace/강의제작/산출물/통합반/실습/03회차/랩/03일차_실습1_조치결과비교/images'
PROVENANCE = HERE.parent.parent/'실습시작/capture-provenance.json'
CONFIG = json.loads((HERE/'촬영도구/config.json').read_text(encoding='utf-8'))
SCALE = CONFIG['viewport']['deviceScaleFactor']
W, H = CONFIG['viewport']['width'], CONFIG['viewport']['height']
PAD = 5                       # 요소 상자 둘레의 여백(CSS px)
TOP = 60                      # 위 막대(sticky) 아래부터가 보이는 자리(CSS px) — 그 밑에 깔린 요소는 화면 안이어도 가려진다
WARM = 61.5                   # 판단 장면을 찍기 전 HYD-01 유온(℃) — 주입 뒤 3분쯤 62 ℃ 남짓에서 멈춘다(2026-11-24 실측)

# 가이드 절 이름은 build_session3_whatif.py의 절 제목과 같다(근거의 section 칸)
S1, S3, S5, S6 = '쿨러 열화 넣고 조치 방법 열기', '규칙 판단에서 모의 판단 해 보기', '조건별 손익: 값 하나 바꿔 다시 계산하기', '성과 지표: KPI 목표 바꿔 판정 보기'
#: 이 도구가 만드는 사진 — 사진_조치결과비교.py는 이 이름을 영상에서 뽑지 않는다
SCREEN = {'c00a-inject': S1, 'c00b-reject': S1, 'c05-judge': S3, 'c06-candidates': S3,
          'c16-values': S5, 'c17-compare': S5, 'c18-result': S5,
          'c20-kpi': S6, 'c22-target': S6, 'c23-judged': S6, 'c24-back': S6}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def playwright_module():
    """이 PC의 Python Playwright(requirements-dev.txt). 브라우저는 영상 녹화와 같은 Chromium이다."""
    from playwright.sync_api import sync_playwright
    return sync_playwright


class Shooter:
    def __init__(self, page, work):
        self.page, self.work, self.shots = page, work, {}

    def box(self, locator, pad=PAD):
        """요소 상자 → 1920×1080 프레임의 [x0, y0, x1, y1]. 화면 밖이면 멈춘다."""
        b = locator.bounding_box()
        if not b:
            raise SystemExit(f'요소가 화면에 그려지지 않았다: {locator}')
        x0, y0, x1, y1 = b['x'] - pad, b['y'] - pad, b['x'] + b['width'] + pad, b['y'] + b['height'] + pad
        if x0 < 0 or y0 < TOP or x1 > W or y1 > H:
            raise SystemExit(f'요소가 화면 밖이다({x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}): {locator}')
        return [round(x0 * SCALE), round(y0 * SCALE), round(x1 * SCALE), round(y1 * SCALE)]

    def settled(self, targets):
        """요소 상자들이 0.2초 간격으로 두 번 같을 때까지(굴린 화면이 다 멈출 때까지) 기다린 뒤 그 상자들. 최대 4초."""
        last = None
        for _ in range(20):
            boxes = [t.bounding_box() for t in targets]
            if not all(boxes):
                raise SystemExit(f'요소가 화면에 그려지지 않았다: {[str(t) for t, b in zip(targets, boxes) if not b]}')
            key = [round(b['y'], 1) for b in boxes]
            if key == last:
                return boxes
            last = key
            self.page.wait_for_timeout(200)
        return boxes

    def fit(self, targets):
        """짚을 요소가 모두 한 화면(위 막대 아래)에 들게 굴린다 — 요소들의 세로 구간 가운데를 보이는 자리 가운데로. 포털은 문서가 굴러가므로 휠로 굴리고,
        굴린 화면이 멈춘 뒤에 다시 잰다(움직이는 중에 재면 멈춘 뒤 아래로 벗어났다 — 2026-11-24 반려 확정 단추)."""
        for _ in range(6):
            boxes = self.settled(targets)
            top, bottom = min(b['y'] for b in boxes), max(b['y'] + b['height'] for b in boxes)
            if bottom - top > H - TOP - 2 * PAD:
                raise SystemExit(f'짚을 요소들이 한 화면({H - TOP}px)보다 길다({bottom - top:.0f}px): {targets}')
            if top >= TOP + PAD and bottom <= H - PAD:
                return
            self.page.mouse.move(W * 0.7, H * 0.6)
            self.page.mouse.wheel(0, (top + bottom) / 2 - (TOP + H) / 2)
        raise SystemExit(f'굴려도 짚을 요소가 한 화면에 들지 않는다: {targets}')

    def shoot(self, name, targets, also=()):
        """지금 화면을 원본으로 남기고, 짚을 요소들의 상자를 적어 둔다(그리기는 모두 찍은 뒤 한 번에). also는 표시하지 않고 화면에만 들일 요소다."""
        self.fit(list(targets) + list(also))
        self.page.mouse.move(W - 4, H - 4)      # 커서가 띄우는 설명 창 · 강조가 화면에 남지 않게 구석으로
        self.page.wait_for_timeout(600)
        self.fit(list(targets) + list(also))     # 커서를 옮긴 뒤 바뀐 자리가 없는지 한 번 더
        rects = [self.box(t) for t in targets]
        raw = self.work/f'{name}.png'
        self.page.screenshot(path=str(raw))
        self.shots[name] = (raw, rects, datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
        (self.work/f'{name}.json').write_text(json.dumps({'표시': rects, '찍은 시각': self.shots[name][2]}, ensure_ascii=False), encoding='utf-8')
        print(json.dumps({'찍음': name, '표시': rects}, ensure_ascii=False))

    def keep(self, name):
        """앞 실행에서 찍은 원본과 표시를 그대로 쓴다(--판단부터)."""
        raw, meta = self.work/f'{name}.png', self.work/f'{name}.json'
        if not raw.exists() or not meta.exists():
            raise SystemExit(f'{raw}: 앞 실행의 원본이나 표시 기록이 없다 — --판단부터 없이 처음부터 찍는다')
        m = json.loads(meta.read_text(encoding='utf-8'))
        self.shots[name] = (raw, m['표시'], m['찍은 시각'])


def press(button, timeout=30):
    """단추가 켜질 때까지 기다렸다 누른다 — 규칙 판단의 [모의 판단]은 고른 이상 패턴의 판단 가능 여부를 서버에서 읽기 전에는 꺼져 있어(enterprise.js
    「누르기 전에 그 까닭을 … [모의 판단]을 끈다」), 화면을 열자마자 누르면 아무 일도 일어나지 않았다(2026-11-24)."""
    button.wait_for()
    for _ in range(timeout * 2):
        if button.is_enabled():
            button.click()
            return
        time.sleep(0.5)
    raise SystemExit(f'{timeout}초가 지나도 단추가 켜지지 않았다: {button}')


def chosen(select, value, timeout=30):
    """고르기 칸에 그 값이 골라질 때까지 기다린다 — 화면을 열자마자 [모의 판단]을 누르면 이상 패턴 칸이 아직 비어 빈 패턴으로 요청이 갔고,
    서버가 「…의 원인 지식이 아직 없습니다 — 매뉴얼을 적재한 뒤」로 답했다(2026-11-24)."""
    for _ in range(timeout * 2):
        if select.input_value() == value:
            return
        time.sleep(0.5)
    raise SystemExit(f'{timeout}초가 지나도 {select}에 {value}가 골라지지 않았다(지금 「{select.input_value()}」)')


def plant(page, portal):
    s = page.evaluate("async () => await (await fetch('/svc/plant-sim/api/state')).json()")
    u = s['units']['HYD-01']
    return u['tags']['TS1'], u['status']['state'], u['status']['cooler_health']


def run(page, portal, work, resume=False):
    shot = Shooter(page, work)
    # 화면에 보이는 글만 — 접힌 알림 목록(숨김)에도 같은 글이 남아 있어, 그 줄을 먼저 잡고 기다리다 멈췄다(2026-11-24 「반려했습니다」)
    t = lambda text, exact=False: page.get_by_text(text, exact=exact).filter(visible=True)  # noqa: E731
    page.goto(portal + '#/scenario')
    page.get_by_role('button', name='쿨러 열화 주입').wait_for()
    ts1, state, health = plant(page, portal)
    if resume:
        # 열화 주입 · 반려는 앞 실행에서 찍었고 설비는 지금 열화 상태다(포털에서 열화를 넣고 그 카드를 반려해 둔 뒤 부른다)
        if health > 0.9 or ts1 < WARM:
            raise SystemExit(f'--판단부터: HYD-01이 열화 상태가 아니다(쿨러 성능 {health}, 유온 {ts1}) — 열화를 넣고 카드를 반려한 뒤 유온이 {WARM} ℃를 넘으면 부른다')
        shot.keep('c00a-inject')
        shot.keep('c00b-reject')
    return judge_on(page, portal, shot, t) if resume else inject_and_judge(page, portal, shot, t, state, health)


def inject_and_judge(page, portal, shot, t, state, health):
    if state != 'RUN' or health < 0.99:
        raise SystemExit(f'HYD-01이 고장 없이 도는 상태가 아니다(상태 {state}, 쿨러 성능 {health}) — [쿨러 복구] 뒤 운전 중으로 돌아오면 다시 돌린다')

    # 1. 열화 주입 → 처리 건이 열릴 때까지(실측 42초)
    page.get_by_role('button', name='쿨러 열화 주입').click()
    t('처리 건이 열렸습니다').wait_for(timeout=180_000)
    opened = t('처리 건이 열렸습니다').first
    opened.scroll_into_view_if_needed()
    # 다음에 누를 곳은 HYD-01 카드 아래에 생긴 「처리 건에서 보기」 — 아래 과정 칸의 같은 단추는 화면 아래로 잘린다(2026-11-24)
    card_link = page.locator('footer').filter(has_text='처리 건에서 보기').filter(visible=True).first.locator('a, button').first
    shot.shoot('c00a-inject', [page.get_by_role('button', name='쿨러 열화 주입'), card_link], also=[t('HYD-01', exact=True).first, opened])

    # 2. 처리 건 → AI 카드가 오면 반려(실측 카드까지 2분 45초)
    card_link.click()
    page.get_by_role('button', name='반려', exact=True).wait_for(timeout=480_000)
    page.get_by_role('button', name='반려', exact=True).click()
    reason = page.get_by_role('textbox').last
    reason.fill('판단 실험에서 조건을 바꿔 보려고 설비를 이 상태로 둡니다')
    confirm = page.get_by_role('button', name='반려 확정')
    confirm.scroll_into_view_if_needed()
    shot.shoot('c00b-reject', [reason, confirm])
    confirm.click()
    t('승인 뒤 조치는 실행하지 않습니다').first.wait_for(timeout=60_000)

    # 3. 유온이 멈출 때까지
    for _ in range(60):
        ts1, *_ = plant(page, portal)
        if ts1 >= WARM:
            break
        time.sleep(5)
    else:
        raise SystemExit(f'5분이 지나도 유온이 {WARM} ℃에 이르지 않았다({ts1})')
    return judge_on(page, portal, shot, t)


def judge_on(page, portal, shot, t):
    # 4. 규칙 판단
    page.goto(portal + '#/decision')
    judge = page.get_by_role('button', name='모의 판단')
    chosen(page.get_by_role('combobox').nth(1), 'COOLER_DEGRADATION')
    press(judge)
    t('1순위로 계산했습니다').wait_for(timeout=60_000)
    menu = page.locator('a[href="#/decision"]')
    selects = page.get_by_role('combobox')
    stat = page.locator('div', has_text='조치 후보').filter(has_text='개 가능').last
    page.evaluate('window.scrollTo(0, 0)')
    shot.shoot('c05-judge', [menu, selects.nth(0), selects.nth(1), judge, stat])
    table = page.locator('table', has_text='조치 후보').first
    more = page.get_by_text('자세히 보기', exact=True)
    more.scroll_into_view_if_needed()
    page.evaluate('window.scrollBy(0, -120)')
    shot.shoot('c06-candidates', [table, more])

    # 5. 조건별 손익
    page.goto(portal + '#/whatif')
    chosen(page.get_by_role('combobox').nth(1), 'COOLER_DEGRADATION')
    press(page.get_by_role('button', name='기준 계산'))
    t('조치 후보별 순위와 손익').wait_for(timeout=60_000)
    page.get_by_role('tab', name='업무 값').click()      # 「바꿔 볼 것」의 보기 넷은 탭이다(role=tab)
    row = page.locator('tr', has_text='납기 지연 위약금').filter(has_text='이 값으로 계산')
    row.wait_for(timeout=240_000)   # 서버가 값을 하나씩 바꿔 다시 계산해 찾는다(whatif.js boundaries) — 2026-11-24 이 PC 22초~1분 넘게
    field = page.locator('label', has_text='납기 지연 위약금').locator('xpath=..')
    row.scroll_into_view_if_needed()
    shot.shoot('c16-values', [field, row])
    row.locator('button', has_text='이 값으로 계산').first.click()
    t('판단 순위 2위 → 1위').wait_for(timeout=60_000)
    first = page.locator('tr', has_text='판단 순위 2위 → 1위')
    first.scroll_into_view_if_needed()
    shot.shoot('c17-compare', [field, first, t('기준 → 시험값')])
    page.evaluate('window.scrollTo(0, 0)')
    shot.shoot('c18-result', [page.locator('.panel-head').filter(has_text='판단 1순위는').first, t('시험값 1개를 적용한 결과입니다').first,
                              page.get_by_role('button', name='원래대로').filter(visible=True).first, page.get_by_role('button', name='기준 다시 계산')])
    page.get_by_role('button', name='원래대로').filter(visible=True).first.click()
    page.wait_for_timeout(1500)

    # 6. 성과 지표 — 새로 연 화면은 미달이 있으면 미달 칸이 눌려(kpi.js GROUPS의 첫 칸) 인터록 여유 카드가 보인다
    page.goto(portal + '#/kpi')
    card = page.locator('article.kpi-card', has_text='인터록 여유')
    card.wait_for(timeout=60_000)
    counts = page.locator('button.stat').first.locator('xpath=..')
    shot.shoot('c20-kpi', [page.locator('a[href="#/kpi"]'), counts, t('내부 프로세스', exact=True), card])
    page.get_by_text('목표값 바꿔 보기', exact=True).click()
    target_row = page.locator('tr', has_text='인터록 여유')
    trial = target_row.locator('input')
    trial.scroll_into_view_if_needed()
    trial.fill('2')
    judge_btn = page.get_by_role('button', name='시험 판정')
    shot.shoot('c22-target', [target_row, judge_btn])
    judge_btn.click()
    t('미달 → 달성').wait_for(timeout=60_000)
    page.evaluate('window.scrollTo(0, 0)')
    alert = page.locator('div', has_text='시험 목표 1개를 적용해 판정한 결과입니다').filter(has_text='원래대로').last
    shot.shoot('c23-judged', [counts, alert])
    alert.get_by_role('button', name='원래대로').first.click()
    page.wait_for_timeout(2500)
    page.locator('button.stat', has_text='미달').click()      # 시험 판정에서 미달이 0이 되어 달성 칸으로 넘어갔던 보기를 미달로
    card.wait_for(timeout=30_000)
    page.evaluate('window.scrollTo(0, 0)')
    shot.shoot('c24-back', [counts, card])
    return shot


def fit_marks(gray, rects):
    """표시 여백 맞추기: 상자(요소 둘레 PAD × 배율)를 요소 상자로 되돌린 뒤, 여백을 바꿔 가며 선 둘레에 글자가 없는 여백을 상자마다 고르고,
    상자끼리 붙으면 붙은 둘의 여백을 함께 줄여 본다. 끝내 못 맞추면 그 상자의 문제 목록을 돌려준다(그리지 않는다)."""
    import itertools
    import numpy as np
    text, ink = text_pixels(gray), gray < INK
    core = [[r[0] + PAD * SCALE, r[1] + PAD * SCALE, r[2] - PAD * SCALE, r[3] - PAD * SCALE] for r in rects]
    pads = [8, 6, 10, 12, 4, 14, 16, 3, 18, 20, 2, 24]
    grow = lambda c, d: [round(c[0] - d), round(c[1] - d), round(c[2] + d), round(c[3] + d)]  # noqa: E731
    ok = [[d for d in pads if not mark_problems(text, [grow(c, d)], None, ink)] for c in core]
    if not all(ok):
        return None, [f'{rects[i]}: 선 둘레에 글자가 없는 여백이 없다' for i, o in enumerate(ok) if not o]
    for _ in range(len(core)):
        for choice in itertools.islice(itertools.product(*ok), 20000):   # 앞쪽이 덜 바뀐 여백이다
            marks = [grow(c, d) for c, d in zip(core, choice)]
            if not mark_problems(text, marks, None, ink):
                return marks, []
        # 붙은 두 상자(제목과 그 바로 밑 카드처럼)는 하나로 합쳐 다시 본다
        marks = [grow(c, o[0]) for c, o in zip(core, ok)]
        pair = next(((i, j) for i in range(len(marks)) for j in range(i + 1, len(marks))
                     if mark_problems(text, [marks[i], marks[j]], None, ink) and not mark_problems(text, [marks[i]], None, ink)
                     and not mark_problems(text, [marks[j]], None, ink)), None)
        if pair is None:
            break
        i, j = pair
        u = [min(core[i][0], core[j][0]), min(core[i][1], core[j][1]), max(core[i][2], core[j][2]), max(core[i][3], core[j][3])]
        ou = [d for d in pads if not mark_problems(text, [grow(u, d)], None, ink)]
        if not ou:
            break
        core = [c for k, c in enumerate(core) if k not in (i, j)] + [u]
        ok = [o for k, o in enumerate(ok) if k not in (i, j)] + [ou]
    return None, mark_problems(text, [grow(c, o[0]) for c, o in zip(core, ok)], None, ink)


def draw(shot):
    """모두 찍은 뒤 표시 여백을 맞추고 검사 → 하나라도 못 맞추면 아무것도 쓰지 않는다 → 그리기 · 근거."""
    import numpy as np
    failures, fitted = [], {}
    for name, (raw, rects, _) in shot.shots.items():
        gray = np.asarray(Image.open(raw).convert('L')).astype(int)
        marks, problems = fit_marks(gray, rects)
        if marks is None:
            failures += [f'{name}: {p}' for p in problems]
        fitted[name] = marks
    if failures:
        raise SystemExit('사진을 쓰지 않았다:' + chr(10) + chr(10).join(failures))
    commit = subprocess.run(['git', 'rev-parse', '--short=9', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    lab = ROOT/LAB
    records = []
    for name, (raw, _, at) in shot.shots.items():
        rects = fitted[name]
        image = Image.open(raw).convert('RGB')
        d = ImageDraw.Draw(image)
        for rect in rects:
            d.rectangle(rect, outline=RED, width=WIDTH)
        target = lab/f'{name}.jpg'
        image.save(target, quality=92)
        records.append({'target': f'{LAB}/{name}.jpg', 'kind': '학생 실습 화면', 'section': SCREEN[name],
                        'source': f'포털 화면 직접 캡처(main {commit}, Playwright Chromium {W}×{H} × {SCALE:g})', 'captured_at': at,
                        'raw_frame_sha256': sha(raw), 'crop_box': None, 'rectangles': rects, 'pointer': None, 'sha256': sha(target)})
    old = json.loads(PROVENANCE.read_text(encoding='utf-8'))
    mine = {f'{LAB}/{n}.jpg' for n in SCREEN}
    keep = [x for x in old if x['target'] not in mine]
    PROVENANCE.write_text(json.dumps(keep + records, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(len(records), '사진. 눈으로 본 뒤 가이드를 만든다.')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--판단부터', dest='resume', action='store_true',
                        help='열화 주입 · 반려 장면은 앞 실행의 원본을 쓰고, 이미 열화 상태인 설비에서 규칙 판단부터 찍는다')
    parser.add_argument('--그리기만', dest='draw_only', action='store_true',
                        help='찍지 않고 앞 실행이 남긴 원본(--work의 png와 표시 json)으로 표시만 다시 그린다')
    args = parser.parse_args()
    work = args.work.resolve()
    if not work.is_relative_to((ROOT/'작업').resolve()):
        parser.error('원본 화면은 저장소 작업 폴더(작업/…)에 둔다.')
    work.mkdir(parents=True, exist_ok=True)
    if args.draw_only:
        shot = Shooter(None, work)
        for name in SCREEN:
            shot.keep(name)
        draw(shot)
        return
    portal = CONFIG['portal'].rstrip('/') + '/'
    with playwright_module()() as p:
        browser = p.chromium.launch(headless=True, args=['--hide-scrollbars', '--font-render-hinting=none'])
        page = browser.new_context(viewport={'width': W, 'height': H}, device_scale_factor=SCALE, locale='ko-KR',
                                   timezone_id='Asia/Seoul').new_page()
        try:
            shot = run(page, portal, work, resume=args.resume)
        except BaseException:
            page.screenshot(path=str(work/'_멈춘화면.png'))    # 멈춘 까닭을 보는 원본 — 사진으로 쓰지 않는다
            raise
        finally:
            # 찍다 멈춰도 설비를 고장 난 채 두지 않는다
            page.goto(portal + '#/scenario')
            code = page.evaluate("""async () => { const r = await fetch('/svc/process/api/scenario/A/restore', {method: 'POST',
                headers: {'content-type': 'application/json'}, body: JSON.stringify(pressedBy())}); return r.status; }""")
            print(json.dumps({'쿨러 복구': code}, ensure_ascii=False))
            browser.close()
    if len(shot.shots) != len(SCREEN):
        raise SystemExit(f'찍은 사진 {sorted(shot.shots)}가 목록 {sorted(SCREEN)}과 다르다')
    draw(shot)


if __name__ == '__main__':
    main()
