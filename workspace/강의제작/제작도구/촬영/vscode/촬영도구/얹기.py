"""얹기 — 말 없이 찍어 맞춘 웹 VS Code take(맞춤.py 머리말 「나오는 것」)에, 녹화 때 그리지 않고 기록만 한 그림(강조 · 펜 그림 · 글상자 · 그림 한 장 — 기록에 hidden: true)과
대본을 쓴 뒤 정한 짚기(편 폴더 짚기.json — 아래 「짚기」)를 그 시각에 프레임에 얹은 새 take를 만든다.
그리는 쪽은 덧그림.mjs(녹화와 같은 화면 값으로 draw.mjs를 그림)다. 덮을 옛 그림이 없으므로 덮기 · 덮는 자리 검사는 없고, 녹화 때처럼 화살표(실제 마우스 — 프레임에 있음)를 그림 위로 다시 올린다.
언제: 합성.py가 굽기 전에 take마다 부른다(숨긴 그림이나 그 take의 큐에 짚기가 있을 때만). 사람이 직접 부를 때도 같은 명령이다.
사용(Git Bash, 이 폴더에서): PYTHONUTF8=1 <py> 얹기.py <take> <출력 take> [--짚기 <짚기.json>] [--다시]
  입력(take의 timing.json · 프레임 바이트 · 짚기로 찾은 글 상자와 시각 · 그리는 코드 지문)이 그대로면 출력 take를 다시 만들지 않는다(--다시면 지우고 다시 만든다). 같은 입력 · 같은 보관함에서는 늘 같은 바이트가 나온다(보관함을 지우고 브라우저 여럿으로 다시 그리면 그림 가장자리 몇 점이 다를 수 있다 — 아래 「빠르게」).
읽는 칸 — 만드는 쪽 꼴의 정본은 ctrl.mjs 머리말 「말 없는 take의 꼴」(녹화)과 맞춤.py 머리말 「나오는 것」(맞춘 take)이다. 여기에는 이 도구가 기대는 칸만 적고, 그 칸이 바뀌면 함께 고친다.
  actions[] {id, text, time, duration, 어림?, actionStart?} — 짚기 시작(말 시작 + 구절 때) · 짚기 끝 후보 · 합칠 때 검사의 말 차례.
  highlights · drawings의 숨긴 기록(hidden: true)과 figures {정의 id: 정의} — 다시 그릴 일로 바꾸는 것은 draw.mjs replayOps(timing) 한 곳이다(덧그림.mjs replay 갈래가 부른다 —
    기록 꼴이 바뀌면 그 함수만 고친다. 그림 한 장의 file은 take 폴더 기준이고, 맞춘 take에는 새 폴더 기준으로 고쳐 적혀 있다). 이 도구가 직접 읽는 칸은 강조 {cue, shape, rects(CSS px),
    start, end?}(짚기 끝 후보 · 검사)와 그림 {cue, time, op | note | image}(검사)다. 숨긴 기록과 화면에 그린 기록이 한 take에 섞여 있으면 멈춘다(말 없는 녹화는 모두 숨긴다).
    녹화 전에 띄운 그림(날짜 시각으로 남은 것)은 start를 뺀 음수 ms로 본다(덧그림.py와 같은 셈).
  textmap [{rec, file}] — file(글 지도 {rec, items: [{text, box: [x, y, w, h] 프레임 px, where, …}]})은 take 폴더 기준 경로. 짚기를 찾을 때와 합칠 때 검사에서 읽는다.
  frames · motions — 원래 프레임과 화살표 이동(화살표.py — 그림 아래 화살표를 찾아 다시 올린다).
  맞춤.json 닻 [{kind, cue, out, target, why}](맞춘 take 폴더) — 합칠 때 검사 「구절보다 늦게 섬」.
짚기 — 편 폴더 짚기.json의 꼴과 뜻(이 머리말이 정본이다). 녹화 때 모듈이 짚을 수 있는 대상(단계표의 짚기 — 화살표가 실제로 그 대상에 가야 한다)은 녹화 때 c.emph로 짚어
  숨긴 강조로 남기고, 녹화 전에는 글을 알 수 없는 대상(Codex 답 안의 글)만 대본을 쓴 작업자가 녹화 뒤 글 지도를 보고 「이 구절에서 이 글을 짚는다」로 적는다. 얹기는 한 take에서
  둘을 함께 그린다: [{cue, phrase, text, where?, shape?, to?, keep?, 대신?}]
  cue · phrase — 그 큐의 지금 말 글에 한 번만 있는 구절. 시작 = 그 take에서 그 큐 말 시작 + 구절 머리 때(phrase_at — 말시각(닻셈.py 말시각_파일 — <work>/말시각/<큐>@<음성 sha256 앞 16자>.json), 어림이면 글자 수 비율).
    말시각이 없거나 지금 음성과 다른 판이면 멈춘다(합성.py가 굽기 전에 말시각.py로 만든다).
  text — 글 지도 칸의 글에 든 글(빈칸 · 줄바꿈 없는 빈칸이 여럿이어도 빈칸 하나로 본다). where — editor · terminal · explorer · tab · codex · result · other 가운데 하나로 좁힌다.
  tag — codex 칸의 요소 이름(td · li · p · h2 …, 글 지도의 tag)으로 더 좁힌다. 표의 한 칸과 그 아래 본문에 같은 글이 있을 때 쓴다(2회차 06-1 wb0904 「오일 쿨러」).
  shape — band(기본) · underline · box · circle(고르는 기준은 영상 V-11). to — 끝 구절 {cue, phrase}. 없으면 시작 뒤 가장 이른 것: 다음 강조(녹화 강조 포함) · 다음 짚기의 시작,
    그 큐 말 끝, 조작 시작(actionStart), take 끝.
  keep — 녹화기는 다음 강조가 시작하면 앞 강조를 지운다(견주는 말만 keep). 짚기도 같아서, 시작할 때 떠 있는(같은 때 시작한 것까지) 녹화 강조를 그때 걷고(얹은 take의
    그 강조 끝도 그 때로 고쳐 적는다 — 한 녹화 강조가 떠 있는 동안 짚기가 여럿 시작하면 가장 이른 짚기가 걷는다) keep: true면 함께 둔다. 프레임에 구워진 강조(숨기지 않은
    기록 — 말이 구워진 옛 take)는 걷을 수 없으므로 그때 떠 있으면 멈춘다.
  대신 — true면 이 짚기가 서 있는 동안(시작 ~ to) 시작하는 그 큐의 녹화 강조를 그리지 않고 이 짚기로 바꿔 그린다(얹은 take에는 그 강조의 끝을 시작과 같게,
    endBy 「짚기 N 대신」으로 적는다). 녹화 짚기가 대상을 틀리게 칠했는데 다시 찍지 않고 고칠 때 쓴다 — 06-1 wb0905는 단계표가 오일 쿨러 세 줄을 범위
    「HYD-01 …」~「HYD-03 …」로 적어 사이 줄 열아홉 개가 칠해졌다. 녹화 강조는 화살표 이동이 끝난 뒤 서므로 그냥 짚기를 얹으면 그 사이 틀린 강조가 잠깐 보인다.
    to가 있어야 하고(없으면 바꿀 강조의 시작이 끝 후보가 된다), 그 동안 시작하는 그 큐의 녹화 강조가 없거나 프레임에 구워져 있으면 멈춘다.
  칸 찾기 — 시작 때 떠 있던 글 지도(rec ≤ 시작인 마지막 것)에서 text를 담은 칸이 꼭 하나여야 하고, 강조 상자는 그 칸의 box다(칸 단위 — 줄 안의 낱말 조각만 짚을 자리는
    녹화 때 c.emph로 짚어 숨긴 강조로 남긴다). 없거나 둘 이상이면 큐 · 구절 · 글과 찾은 칸들을 대며 멈춘다.
  짚는 동안 그 칸 자리의 화면이 글 지도를 찍은 때와 같아야 한다(화살표 그림 자리만 뺀다 — 차 PIN_DIFF 넘는 점이 칸 넓이의 PIN_PTS를 넘으면 굴렀거나 바뀐 것). 아니면 멈춘다.
  화살표는 옮기지 않는다(실제 마우스다). 편 폴더의 짚기는 하나도 빠짐없이 어느 take의 큐에 걸려야 한다(아니면 합성.py가 멈춘다).
나오는 것(<work>/<출력 take>/ — 보통 take 꼴이라 그 뒤 도구는 보통 take처럼 읽는다): timing.json(바꾸지 않은 프레임은 원래 파일을 가리키고, 그림이 얹힌 프레임만
  frames/o<시각 × 10>[-N].jpg — JPEG 95, 같은 그림은 한 파일, 0.1ms 안의 두 때가 다른 그림이면 뒤에 -N을 단다. 숨긴 기록은 hidden을 걷고 overlaid: true를 달며, 짚기는 highlights에
  {…, endBy: '짚기', pin: 번호}로 더한다),
  end-state.json(그대로), 얹기.json(take · 입력 지문 · 짚기 풀이 · 판 · 글상자 · 그림 한 장 둘레 boxes(합칠 때 글 지도 검사가 읽는다) · 쓴 파일 sha256).
빠르게 — 보관함 둘과 나란히(같은 입력이면 같은 바이트, 말 길이만 바뀐 고침은 얹기가 거의 0초):
  그리는 쪽 보관함 STORE_DRAW(<work>/그림보관/) — 덧그림.mjs가 그림 상태 지문(그때까지 부른 op 인자의 차례와 아직 움직이는 op의 「시각 − op 시각」 — 시각 자체는 들지 않는다)마다
    PNG 한 장을 두고, 같은 상태는 다시 찍지 않는다. 브라우저는 여유만큼 함께 띄운다(draw · DRAW_*). 그림마다 둘레는 그 옆 <key>.json(Render — 바이트 sha256과 함께).
  얹은 그림 보관함 STORE_OVER(<work>/얹기보관/) — 얹은 그림 한 장의 지문(얹는 코드 · 화면 값 · 판 · 화살표 그림, 원래 프레임 내용 sha256, 그림 상태 지문, 그림 둘레, 화살표 찾기 입력
    arrow_spec — 시각은 1µs · 자리는 0.001px로 둔 기록 자리와 그 앞 길)마다 JPEG 한 장과 기록 {sha256, arrow}. 있는 것은 바이트를 sha256으로 보고 가져와 출력 take에 하드 링크로
    잇고(보관함과 take는 같은 드라이브), 없는 것만 프로세스를 여럿 띄워(_얹기일 — 여유 메모리 ÷ OVER_GB · 쓸 코어) 만든다. 원래 프레임 sha256은 장토막.digests의 캐시로 센다.
  두 보관함은 지워도 다시 만든다. 그림이나 기록이 깨졌으면(바이트가 sha256과 다름 · 그림이 없음) 그 자리를 대며 멈춘다 — 그 그림과 기록을 지운 뒤 다시 돈다.
  옛 얹기(한 줄로 그림)와 견준 결과(2026-12-03, 06-1 3장 1006프레임): 그리는 브라우저 하나로 그린 보관함이면 얹은 그림이 바이트까지 같다 — 다른 17줄은 옛 판이 0.1ms 안의 두 때에
  같은 파일 이름을 써 뒤 그림으로 덮어쓴 자리(옛 결함)다. 브라우저 여럿이면 그림 590장 가운데 몇 장이 가장자리 1 ~ 10점 다르게 칠해져(Chromium 프로세스마다) 얹은 그림이 그 둘레에서
  최대 4(0~255) 다르다(평균 0.000).
멈추는 때(take · 큐 · 구절 · 글 · 시각을 댄다): 숨긴 기록과 그린 기록이 섞임, 다시 그릴 값이 없음(replayOps가 그 기록을 댄다), 그리는 쪽이 멈춤(화면 밖 · 앞 그림이 다 그려지기 전 · 다른 그림이 떠 있음),
  짚기의 큐가 그 take에 없거나 둘 이상, 구절이 말 글에 한 번이 아님, 말시각이 없거나 지금 음성과 다른 판, 글 지도가 없음, 찾는 글이 없거나 둘 이상,
  짚는 동안 그 자리 화면이 바뀜, 그림 아래 화살표를 기록 자리 둘레에서 찾지 못함, 출력 take가 원래 take와 같은 이름.

합칠 때 시각 검사(합성.py가 굽고 나서 부른다 — 검사() · 쓰는 법은 그 함수 머리말): 강조가 다음 말까지 남음, 그림 · 강조가 그 말이 끝난 뒤에 섬,
  조작 · 그림이 구절보다 늦게 섬, 화살표 끝이 화면 밖, 화살표가 짚는 글을 가림, 판 · 글상자 끝이 글 지도의 글을 자름, 판 · 글상자 아래 글을 짚음.
  검사를 고친 뒤에는 PYTHONUTF8=1 <py> 얹기.py --자가시험(갈래마다 결함을 심은 take와 깨끗한 짝 — 종료 0이어야 한다)."""
import ast, hashlib, io, json, math, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
import PIL

sys.stdout.reconfigure(encoding='utf-8')
from common import AUDIO, WORK
from 화살표 import gliding, match, ptr_css
import 닻셈

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / 'config.json').read_text(encoding='utf-8'))
VW = CFG['viewport']
S = 1920 / VW['width']                                      # 기록의 CSS px → 프레임 px(encode.py VIEW_W와 같은 셈)
CANVAS = (math.ceil(VW['width'] * VW['deviceScaleFactor']), math.ceil(VW['height'] * VW['deviceScaleFactor']))   # 녹화 실제 픽셀 2304×1296 — 프레임은 이것을 줄인 것
PTR_AT = (100, 100)                                         # 화살표 그림을 그리는 자리(CSS px)
PTR_ERR = 40                                                # 화살표 찾기에서 받는 RGB 차의 평균(0~255) — 덧그림.py와 같은 값
PIN_DIFF, PIN_PTS = 40, 0.01                                # 짚는 동안 그 칸 화면이 글 지도 때와 같은가: 차 40 넘는 점이 칸 넓이의 1%를 넘으면 바뀐 것(커서 깜빡임 2 × 20px는 넘지 않는다)
SCHEME = '얹기 1'
SCHEME_OVER = '얹은 그림 1'                                  # 얹은 그림 보관함의 지문 짓는 법 — 바꾸면 보관함을 한 번 새로 채운다
STORE_DRAW = WORK / '그림보관'                               # 그리는 쪽 보관함(덧그림.mjs — 그림 상태 지문마다 PNG 한 장과 그 둘레 기록). 지워도 다시 그린다
STORE_OVER = WORK / '얹기보관'                               # 얹은 그림 보관함(얹은 그림 지문마다 JPEG 한 장과 <지문>.json). 지워도 다시 얹는다
DRAW_GB, DRAW_CORES, DRAW_MAX = 0.5, 2, 8                   # 그리는 브라우저 하나 — 실측(2026-12-03, 06-1 3장 590장): 하나 0.25 GB · 한 장 141ms, 여섯을 함께 띄우면 5.2배
OVER_GB = 0.4                                               # 얹는 프로세스 하나(프레임 · 그림 몇 장과 줄이는 판)
_PW = HERE.parent.parent / '포털' / '촬영도구'                # 그리는 브라우저 판(Playwright가 받은 Chromium)도 입력이다 — 판이 바뀌면 그림이 조금 달라진다
_PW = (_PW / json.loads((_PW / 'config.json').read_text(encoding='utf-8'))['pc' if sys.platform == 'win32' else 'cloud']['playwright']).resolve()
BROWSER_FILES = [_PW / 'package.json', _PW.parent / 'playwright-core' / 'browsers.json']


def fail(msg):
    sys.exit(f'얹기 멈춤: {msg}')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def union(a, b):
    return b if a is None else a if b is None else (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def rec_t(t, ms):                                           # 그림 기록 시각 → take 시계(녹화 전에 띄운 것은 날짜 시각으로 남아 있다 — start를 빼면 음수)
    return ms - t['start'] if ms > t['duration'] else ms


# ── 덧그림.py와 함께 쓰는 것: 말 시각 · 그리기 · 그린 그림 · 지문 ──
def phrase_at(t, cue, phrase, who):
    """말 시각 {cue, phrase} → (그 take 시계에서 구절이 시작하는 ms, 그 큐의 말 기록). 큐가 그 take에서 한 번 말해지고 구절이 그 말 글에 한 번만 있어야 한다.
    글자 자리를 때로 바꾸는 셈은 닻셈.말.ms_at 한 곳이다 — 맞추기가 조작을 구절에 묶은 셈과 같아야 짚기 · 그림이 조작과 같은 때에 선다.
    그 말 기록이 어림(어림: true — 합성.py --어림의 음성 전 미리보기)이면 그 말 길이를 글자 수로 나눈 비율이고, 아니면 말시각(닻셈.py 말시각_파일 — <work>/말시각/<큐>@<음성 sha256 앞 16자>.json)이
    지금 음성(음성 캐시 <큐>.json)과 같은 판이어야 한다(닻셈.음성_읽기가 본다). 어긋나면 who를 대며 멈춘다."""
    acts = [a for a in t['actions'] if a['id'] == cue]
    if len(acts) != 1:
        raise SystemExit(f'{who}: 말 시각 {{cue: {cue}, phrase: {phrase}}} — 이 take에서 큐 {cue}의 말이 {len(acts)}번이다')
    a = acts[0]
    try:
        v = 닻셈.말(cue, a['text'], a['duration'], None, est=True) if a.get('어림') else 닻셈.음성_읽기(AUDIO, WORK / '말시각', [cue])[cue]
        n = v.text.count(phrase)
        if n != 1:
            raise SystemExit(f'{who}: 구절 「{phrase}」이 큐 {cue}의 지금 음성 글에 {n}번 있다 — 한 번만 나오는 구절을 준다')
        return a['time'] + v.ms_at(v.text.index(phrase)), a
    except 닻셈.셈오류 as e:                                  # 음성 · 말시각이 없거나 다른 판 — 큐를 댄 그 글에 부른 자리를 붙여 멈춘다
        raise SystemExit(f'{who}: {e}') from None


def 나란히(gb, cores_each, cap=None):
    """지금 함께 돌릴 수 — 여유 메모리 ÷ gb와 쓸 코어 ÷ cores_each 가운데 작은 것(1 이상, cap 이하). 쓸 코어는 환경변수 HYD_CORES(여러 편 · 여러 칸을 함께 돌리는 부모가
    자식마다 나눠 준 몫 — 합성.py · 덧그림.py --나란히), 없으면 이 PC의 코어 수다."""
    import psutil
    cores = int(os.environ.get('HYD_CORES') or os.cpu_count() or 4)
    n = max(1, min(int(psutil.virtual_memory().available / 2 ** 30 // gb), cores // cores_each))
    return n if cap is None else min(n, cap)


def 그림판(png):
    """보관함 그림 한 장 → 1920×1080 RGBA(uint8). 스크린샷은 2303 폭으로 온다 — 녹화처럼 2304 판에 두고 줄여야(Hamming) 자리가 맞는다.
    그림이 닿는 둘레(그림둘레의 bbox를 clip한 것) 밖은 줄인 뒤에도 0이다(줄임의 번짐이 2px 여유 안에 든다)."""
    im = Image.open(png).convert('RGBA')
    c = Image.new('RGBA', CANVAS, (0, 0, 0, 0)); c.paste(im, (0, 0))
    return np.asarray(c.resize((1920, 1080), Image.HAMMING))


def 그림둘레(png):
    """보관함 그림 한 장의 둘레 기록 <key>.json {sha256, bbox, core} — bbox는 투명하지 않은 점, core는 불투명도 128 넘는 점의 실제 픽셀 둘레(없으면 None). 기록이 있으면
    그림 바이트의 sha256이 기록과 같아야 하고(다르면 보관함이 깨진 것 — 그 자리를 대며 멈춘다), 없으면 그림을 풀어 재고 쓴다(임시 파일에 쓴 뒤 바꿔 끼운다)."""
    png = Path(png)
    data, rp = png.read_bytes(), png.with_suffix('.json')
    s = sha(data)
    if rp.is_file():
        rec = json.loads(rp.read_text(encoding='utf-8'))
        if rec.get('sha256') != s:
            raise SystemExit(f'그림 보관함이 깨졌다: {png}의 바이트가 둘레 기록 {rp.name}의 sha256과 다르다 — 그 그림과 기록을 지운 뒤 다시 돈다(다시 그린다)')
        return rec
    al = Image.open(io.BytesIO(data)).getchannel('A')
    b, c = al.getbbox(), al.point(lambda v: 255 if v >= 128 else 0).getbbox()
    rec = {'sha256': s, 'bbox': list(b) if b else None, 'core': list(c) if c else None}
    tmp = rp.with_name(f'{rp.name}.{os.getpid()}.tmp')
    tmp.write_bytes(json.dumps(rec).encode('utf-8')); os.replace(tmp, rp)
    return rec


class Render:
    """덧그림.mjs로 그린 그림 한 갈래(track). 그림은 그리는 쪽 보관함(STORE_DRAW)의 PNG이고, 그림마다 둘레는 그림둘레 기록에서 읽는다(처음 보는 그림만 풀어 잰다 — 나란히).
    load(그림) = 1920×1080 RGBA(float32 — 둘레 밖은 0), region(그림) = 그 그림의 둘레(프레임 px)와 둘레 안 RGBA(uint8)."""
    def __init__(self, root, name):
        m = json.loads((root / f'{name}.json').read_text(encoding='utf-8'))
        self.root, self.samples, self.durs = root, m['samples'], m['durs']
        self.marks, self.cores, self.boxes = m.get('marks', {}), m.get('cores', {}), m.get('boxes', [])
        self.shot = m.get('shot', {})
        self.ts = [s['t'] for s in self.samples]
        self.keys = {s['file']: s['key'] for s in self.samples}   # 그림 파일 → 그림 상태 지문(덧그림.mjs 머리말)
        self.cache, self.box, self.core, self._amax = {}, None, None, None
        self.bbox = {}                                      # 그림 파일 → 그 그림이 닿는 둘레(프레임 px, 없으면 None)
        k = 1920 / CANVAS[0]
        files = list(dict.fromkeys(s['file'] for s in self.samples))
        from concurrent.futures import ThreadPoolExecutor   # 그림 풀기 · sha256은 GIL을 놓는다
        with ThreadPoolExecutor(min(16, os.cpu_count() or 4)) as ex:
            recs = dict(zip(files, ex.map(lambda f: 그림둘레(root / f), files)))
        for f in files:                                     # 그림이 닿는 자리(모든 시각의 합 — 실제 픽셀의 투명하지 않은 둘레를 프레임 px로, 줄일 때 번지는 2px까지)와 반 넘게 가리는 자리(판 · 상자)
            b, c = recs[f]['bbox'], recs[f]['core']
            self.bbox[f] = clip((b[0] * k - 2, b[1] * k - 2, b[2] * k + 2, b[3] * k + 2)) if b else None
            if b:
                self.box = union(self.box, self.bbox[f])
            if c:
                self.core = union(self.core, clip((c[0] * k, c[1] * k, c[2] * k, c[3] * k)))

    @property
    def amax(self):                                         # 모든 시각의 불투명도 최댓값(실제 픽셀) — 그림마다 닿는 자리를 따로 잴 때(reach)만 그림을 다시 풀어 만든다
        if self._amax is None:
            for f in dict.fromkeys(s['file'] for s in self.samples):
                a = np.asarray(Image.open(self.root / f).getchannel('A'))
                self._amax = a.copy() if self._amax is None else np.maximum(self._amax[:a.shape[0], :a.shape[1]], a)
        return self._amax

    def reach(self, near):                                  # near(프레임 px) 안에서 그림이 닿은(불투명도 > 0) 둘레 — 프레임 px, 줄일 때 번지는 2px까지
        k = CANVAS[0] / 1920
        x0, y0, x1, y1 = (int(near[0] * k), int(near[1] * k), int(math.ceil(near[2] * k)), int(math.ceil(near[3] * k)))
        a = self.amax[y0:y1, x0:x1]
        ys, xs = np.nonzero(a > 0)
        if not len(ys):
            return None
        return clip(((x0 + xs.min()) / k - 2, (y0 + ys.min()) / k - 2, (x0 + xs.max() + 1) / k + 2, (y0 + ys.max() + 1) / k + 2))

    def region(self, file):
        if file not in self.cache:
            if len(self.cache) > 48:
                self.cache.clear()
            box = self.bbox[file]
            self.cache[file] = (box, None if box is None else 그림판(self.root / file)[box[1]:box[3], box[0]:box[2]].copy())
        return self.cache[file]

    def load(self, file):
        full = self.__dict__.setdefault('_full', {})          # 덧그림.py가 프레임마다 같은 그림을 거듭 읽는다 — 마지막 몇 장만 둔다
        if file not in full:
            if len(full) > 4:
                full.clear()
            box, reg = self.region(file)
            a = np.zeros((1080, 1920, 4), np.float32)
            if box is not None:
                a[box[1]:box[3], box[0]:box[2]] = reg
            full[file] = a
        return full[file]

    def at(self, ms):                                       # ms에 떠 있는 그림 파일(첫 op 앞이면 None)
        i = int(np.searchsorted(self.ts, ms, side='right')) - 1
        return None if i < 0 else self.samples[i]['file']


def clip(r, pad=0):
    return (max(0, int(r[0]) - pad), max(0, int(r[1]) - pad), min(1920, int(math.ceil(r[2])) + pad), min(1080, int(math.ceil(r[3])) + pad))


def draw(work, tracks, who):
    """덧그림.mjs에 일감(갈래들)을 주어 그리고 갈래마다 Render를 돌려준다. 그림은 그리는 쪽 보관함(STORE_DRAW)에 그림 상태 지문으로 쌓이고, 같은 상태는 다시 찍지 않는다.
    브라우저는 지금 여유만큼 함께 띄운다(DRAW_GB · DRAW_CORES · DRAW_MAX). 그리는 쪽이 멈추면 who를 대며 멈춘다."""
    par, t0 = 나란히(DRAW_GB, DRAW_CORES, DRAW_MAX), time.perf_counter()
    (work / '일감.json').write_bytes(json.dumps({'out': str(work), 'fps': 30, 'store': str(STORE_DRAW), 'par': par, 'tracks': tracks}, ensure_ascii=False).encode('utf-8'))
    if subprocess.run(['node', str(HERE / '덧그림.mjs'), str(work / '일감.json')], cwd=HERE).returncode:
        raise SystemExit(f'{who}: 덧그림.mjs가 멈췄다(위 줄)')
    out = {t['name']: Render(work, t['name']) for t in tracks}
    shot = [r.shot for r in out.values() if r.shot]
    print(f"그림 {sum(len(r.samples) for r in out.values())}장 — 새로 찍음 {sum(s.get('새로', 0) for s in shot)} · 보관함 {sum(s.get('보관함', 0) for s in shot)}"
          f"(브라우저 {par}개 · {time.perf_counter() - t0:.1f}초)", flush=True)
    return out


def code_digest(path, skip=(), only=None):
    """파이썬 파일에서 결과를 정하는 코드만의 지문 — 문서 글(docstring) · 주석 · 줄 자리는 빼고, skip에 든 이름의 함수 · 클래스(계획 · 명령 줄 · 잠금처럼 결과에 닿지 않거나
    결과가 다른 길로 지문에 드는 것)도 뺀다. only를 주면 맨 위의 그 이름(함수 · 클래스 · 값)만 남긴다. 파이썬 판이 다르면 지문도 다르다(env_digest)."""
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    named = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    if only is not None:
        tree.body = [n for n in tree.body if (isinstance(n, named) and n.name in only)
                     or (isinstance(n, ast.Assign) and all(isinstance(x, ast.Name) and x.id in only for x in n.targets))]
    for node in ast.walk(tree):
        body = getattr(node, 'body', None)
        if not isinstance(body, list):
            continue
        body = [n for n in body if not ((isinstance(n, named) and n.name in skip)
                                        or (isinstance(n, ast.Assign) and all(isinstance(x, ast.Name) and x.id in skip for x in n.targets)))]
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
            body = body[1:] or [ast.Pass()]
        node.body = body
    return sha(ast.dump(tree, include_attributes=False).encode('utf-8'))


_PAGE = []


def page_digest(keys=None):
    """그림을 정하는 그리는 쪽 코드의 지문 — 덧그림.mjs --지문(페이지에 넣는 함수 글 · STYLE · replay 갈래 replaySteps · 덧그림.mjs의 주석 뺀 나머지 글 self)에서 keys 몫(없으면 모두).
    draw.mjs의 녹화 제어 쪽을 고쳐도 그대로다. 덧그림.py는 replay 갈래(replayOps · replaySteps — 얹기만 쓴다)를 뺀 몫을 준다."""
    if not _PAGE:
        r = subprocess.run(['node', str(HERE / '덧그림.mjs'), '--지문'], cwd=HERE, capture_output=True, text=True, encoding='utf-8')
        if r.returncode or not r.stdout.strip():
            raise SystemExit(f'그리는 코드 지문을 읽지 못했다(node 덧그림.mjs --지문): {r.stderr[-400:]}')
        _PAGE.append(json.loads(r.stdout))
    use = sorted(_PAGE[0]) if keys is None else list(keys)
    if set(use) - set(_PAGE[0]):
        raise SystemExit(f'그리는 코드 지문에 없는 몫 {sorted(set(use) - set(_PAGE[0]))} — 덧그림.mjs --지문이 내는 몫은 {sorted(_PAGE[0])}')
    return sha(json.dumps({k: _PAGE[0][k] for k in use}, ensure_ascii=False, sort_keys=True).encode('utf-8'))


def env_digest():
    """그림 결과에 닿는 바깥 판: 화면 값 · 그리는 브라우저(Playwright · Chromium) · 파이썬 · numpy · Pillow(JPEG 굽기)."""
    h = hashlib.sha256(json.dumps(VW, sort_keys=True).encode('utf-8'))
    for p in BROWSER_FILES:
        h.update(p.read_bytes())
    h.update(f'{sys.version_info[:2]} numpy {np.__version__} Pillow {PIL.__version__}'.encode('utf-8'))
    return h.hexdigest()


def 손질지문(script, takes=(), code=(), files=(), extra=()):
    """이미 있는 재료에서 새 take를 같은 바이트로 다시 만드는 도구(굽기전 손질 — 편 폴더의 그 편 전용 스크립트, 데스크톱엮기.py)의 입력 지문: 스크립트 글 전체,
    읽는 take마다 timing.json과 그것이 가리키는 프레임 바이트, 함께 부르는 촬영도구 코드(code — 이 폴더 기준 파일)의 구문 지문, 그대로 읽는 파일(files — 녹화 ·
    엮기 json · 음성 기록 · 말시각처럼 take가 아닌 입력, 이름표와 바이트 — 경로만 주면 파일 이름이 이름표이고, 이름이 출력마다 다른 파일(합본 mp4)은 (이름표, 경로)로 준다),
    결과에 닿는 그 밖의 값(extra — 글, 예: ffmpeg 판 · 큐 차례), 파이썬 · numpy · Pillow 판(JPEG 굽기).
    files · extra가 비면 셈에 아무것도 더하지 않는다(그 칸이 생기기 전에 남긴 지문과 같다)."""
    h = hashlib.sha256('손질 1'.encode('utf-8'))
    h.update(Path(script).read_bytes())
    for name in takes:
        d = WORK / name
        raw = (d / 'timing.json').read_bytes()
        h.update(name.encode('utf-8')); h.update(raw)
        for f in sorted({fr['file'] for fr in json.loads(raw)['frames']}):
            h.update(f.encode('utf-8')); h.update((d / f).resolve().read_bytes())
    for c in code:
        h.update(code_digest(HERE / c).encode('utf-8'))
    for f in files:
        label, f = f if isinstance(f, tuple) else (Path(f).name, f)
        h.update(label.encode('utf-8')); h.update(Path(f).read_bytes())
    for x in extra:
        h.update(str(x).encode('utf-8'))
    h.update(f'{sys.version_info[:2]} numpy {np.__version__} Pillow {PIL.__version__}'.encode('utf-8'))
    return h.hexdigest()


def 손질그대로(out, record, fp):
    """출력 take(<work>/<out>)의 기록 파일(record)이 같은 입력 지문(fingerprint)을 갖고, 기록의 written({출력 폴더 기준 경로: sha256})이 모두 그대로 있으면 True —
    그러면 굽기전 손질은 다시 만들지 않는다. 기록이 없거나 지문 · 쓴 파일이 다르면 False(다시 만든다)."""
    p = WORK / out / record
    if not p.is_file():
        return False
    rec = json.loads(p.read_text(encoding='utf-8'))
    if rec.get('fingerprint') != fp or not rec.get('written'):
        return False
    return all((WORK / out / f).is_file() and sha((WORK / out / f).read_bytes()) == s for f, s in rec['written'].items())


# ── take ──
class Take:
    def __init__(self, name):
        self.name, self.dir = name, WORK / name
        if not (self.dir / 'timing.json').is_file():
            fail(f'take {name}에 timing.json이 없다: {self.dir}')
        self.raw = (self.dir / 'timing.json').read_bytes()
        self.t = json.loads(self.raw)
        fr = sorted(self.t['frames'], key=lambda f: f['sourceTimestamp'])
        self.frames = [(f, f['sourceTimestamp'] * 1000 - self.t['start'], (self.dir / f['file']).resolve()) for f in fr]
        self.xs = [x for _, x, _ in self.frames]
        self.cache = {}

    def last_le(self, ms):                                  # ms에 떠 있는 프레임(그보다 앞이면 첫 프레임)
        return self.frames[max(0, int(np.searchsorted(self.xs, ms, side='right')) - 1)]

    def img(self, path):
        if path not in self.cache:
            if len(self.cache) > 32:
                self.cache.clear()
            if not path.is_file():
                fail(f'{self.name}: 프레임 파일이 없다 {path}')
            self.cache[path] = np.asarray(Image.open(path).convert('RGB')).astype(np.int16)
        return self.cache[path]


def hidden_count(t, who):
    """숨긴 기록 수 — 숨긴 것과 화면에 그린 것이 한 take에 섞여 있으면 멈춘다(그린 것을 다시 그리게 된다)."""
    recs = t.get('drawings', []) + t.get('highlights', [])
    n = sum(1 for d in recs if d.get('hidden'))
    if 0 < n < len(recs):
        fail(f'{who}: 숨긴 그림 기록 {n}개와 화면에 그린 기록 {len(recs) - n}개가 섞여 있다 — 말 없는 녹화는 모두 숨긴다')
    return n


def norm(s):
    return ' '.join(s.replace(' ', ' ').split())


def textmap_at(take, ms, who):
    """ms에 떠 있던 글 지도(rec ≤ ms인 마지막 것) → (rec, items, 파일)."""
    tm = sorted(take.t.get('textmap') or [], key=lambda x: x['rec'])
    hits = [x for x in tm if x['rec'] <= ms]
    if not hits:
        fail(f'{who}: {ms:.0f}ms 앞에 글 지도가 없다(take {take.name} textmap {len(tm)}개) — 말 없는 녹화(갈래 R)가 화면이 설 때마다 글 지도를 남겨야 한다')
    f = (take.dir / hits[-1]['file']).resolve()
    if not f.is_file():
        fail(f'{who}: 글 지도 파일이 없다 {f}')
    return hits[-1]['rec'], json.loads(f.read_text(encoding='utf-8'))['items'], f


def resolve_pins(take, pins):
    """이 take의 큐에 걸린 짚기 → 강조 op와 풀이 기록. pins = [(짚기 번호, 칸)]."""
    t, cues = take.t, {a['id'] for a in take.t['actions']}
    rows, ops = [], []
    mine = [(j, p) for j, p in pins if p['cue'] in cues]
    starts = []
    for j, p in mine:
        who = f"짚기 {j}(큐 {p['cue']} · 구절 「{p['phrase']}」 · 글 「{p['text']}」, take {take.name})"
        bad = set(p) - {'cue', 'phrase', 'text', 'where', 'tag', 'shape', 'to', 'keep', '대신'}
        if bad or not all(isinstance(p.get(k), str) and p[k] for k in ('cue', 'phrase', 'text')):
            fail(f'{who}: 짚기 칸은 {{cue, phrase, text, where?, tag?, shape?, to?, keep?, 대신?}}다 — 모르는 칸 {sorted(bad)} 또는 빈 글')
        if p.get('shape', 'band') not in ('band', 'underline', 'box', 'circle'):
            fail(f"{who}: shape는 band · underline · box · circle — {p['shape']}")
        for k in ('keep', '대신'):
            if not isinstance(p.get(k, False), bool):
                fail(f"{who}: {k}은 true · false다 — {p[k]}")
        if p.get('대신') and p.get('to') is None:
            fail(f'{who}: 대신은 끝 구절 to와 함께 쓴다 — 없으면 바꿔 그릴 녹화 강조의 시작이 이 짚기의 끝이 된다')
        if p.get('to') is not None and not (isinstance(p['to'], dict) and set(p['to']) == {'cue', 'phrase'}):
            fail(f'{who}: to는 {{cue, phrase}}다 — {p["to"]}')
        x, a = phrase_at(t, p['cue'], p['phrase'], who)
        starts.append(x)
    hl = t.get('highlights', [])
    ends_to = [phrase_at(t, p['to']['cue'], p['to']['phrase'], f"짚기 {j} to")[0] if p.get('to') is not None else None for j, p in mine]
    # 대신: 이 짚기가 서 있는 동안 시작하는 그 큐의 녹화 강조는 그리지 않는다(머리말 「짚기」)
    dropped = {}
    for n, (j, p) in enumerate(mine):
        if p.get('대신'):
            ids = [i for i, h in enumerate(hl) if h.get('cue') == p['cue'] and h.get('start') is not None and starts[n] <= rec_t(t, h['start']) < ends_to[n]]
            who = f"짚기 {j}(큐 {p['cue']} · 구절 「{p['phrase']}」 · 대신, take {take.name})"
            if not ids:
                fail(f'{who}: {starts[n]:.0f} ~ {ends_to[n]:.0f}ms에 시작하는 그 큐의 녹화 강조가 없다 — 바꿔 그릴 것이 없으면 대신을 뺀다')
            if not all(hl[i].get('hidden') for i in ids):
                fail(f'{who}: 바꿔 그릴 녹화 강조가 프레임에 구워져 있다(숨기지 않은 기록) — 그리지 않을 수 없다')
            for i in ids:
                dropped.setdefault(i, n)
    other_starts = [h['start'] for i, h in enumerate(hl) if h.get('start') is not None and i not in dropped]
    # 녹화기는 다음 강조가 시작하면 앞 강조를 지운다(견주는 말만 keep) — 짚기도 시작할 때 떠 있는 녹화 강조를 걷는다. 같은 때 시작한 녹화 강조도
    # 녹화기에서처럼 뒤에 온 짚기가 바꿔 그린다. 한 녹화 강조가 떠 있는 동안 짚기가 여럿 시작하면 가장 이른 짚기만 걷는다 — 뒤 짚기에게는 이미 화면에 없다
    # (06-2 wd0104 — 폴더 강조 하나 위에서 파일 넷을 차례로 짚자 둘째 짚기가 없는 강조를 걷으려다 덧그림이 멈췄다)
    def live_at(x):
        return [i for i, h in enumerate(hl) if i not in dropped and h.get('start') is not None and rec_t(t, h['start']) <= x
                and (h.get('end') is None or rec_t(t, h['end']) > x)]
    gone = {}
    for n in sorted(range(len(mine)), key=lambda n: (starts[n], n)):
        if not mine[n][1].get('keep'):
            for i in live_at(starts[n]):
                gone.setdefault(i, n)
    for n, ((j, p), x) in enumerate(zip(mine, starts)):
        who = f"짚기 {j}(큐 {p['cue']} · 구절 「{p['phrase']}」 · 글 「{p['text']}」, take {take.name})"
        a = next(a for a in t['actions'] if a['id'] == p['cue'])
        if p.get('to') is not None:
            end, why = ends_to[n], '구절(to)'
        else:
            cands = [(a['time'] + a['duration'], '그 큐 말 끝'), (t['duration'], 'take 끝')]
            cands += [(s, '다음 강조') for s in other_starts + starts if s > x]
            cands += [(b[k], '조작') for b in t['actions'] for k in ('actionStart',) if b.get(k) is not None and b[k] > x]
            end, why = min(cands)
        if not end > x:
            fail(f'{who}: 끝({end:.0f}ms)이 시작({x:.0f}ms)보다 앞이다')
        rec, items, f = textmap_at(take, x, who)
        q = norm(p['text'])
        found = [it for it in items if q in norm(it['text']) and (p.get('where') is None or it.get('where') == p['where'])
                 and (p.get('tag') is None or it.get('tag') == p['tag'])]
        if len(found) != 1:
            near = [f"{it.get('where')} 「{it['text'][:40]}」 {it['box']}" for it in found[:6]]
            fail(f"{who}: {x:.0f}ms에 떠 있던 글 지도({f.name}, {rec:.0f}ms)에서 그 글{'(' + p['where'] + ')' if p.get('where') else ''}을 담은 칸이 {len(found)}개다"
                 + (' — ' + ' · '.join(near) if near else '') + ' — 글을 더 길게 주거나 where · tag로 좁힌다')
        bx, by, bw, bh = found[0]['box']
        # 프레임에 구워진 강조(숨기지 않은 기록)는 걷을 수 없다
        live = [i for i in live_at(x) if gone.get(i) == n]
        if live and not all(t['highlights'][i].get('hidden') for i in live):
            fail(f"{who}: 시작({x:.0f}ms)에 프레임에 구워진 녹화 강조({', '.join(str(t['highlights'][i].get('cue')) for i in live)})가 떠 있다 — 걷을 수 없으니"
                 ' 그 강조가 걷힌 뒤의 구절을 고르거나, 함께 보일 말이면 keep: true를 준다')
        rows.append({'pin': j, 'cue': p['cue'], 'phrase': p['phrase'], 'text': p['text'], 'where': found[0].get('where'), 'found': found[0]['text'],
                     'box': [bx, by, bw, bh], 'textmap': f.name, 'rec': rec, 'start': round(x, 1), 'end': round(end, 1), 'endBy': why, 'shape': p.get('shape', 'band'),
                     'cleared': live, 'replaced': [i for i, m in dropped.items() if m == n], 'who': who})
        if rows[-1]['replaced']:
            ops.append({'t': round(x, 1), 'drop': rows[-1]['replaced']})
        if live:
            ops.append({'t': round(x, 1), 'clear': live})
        ops.append({'t': round(x, 1), 'id': f'z{j}', 'shape': p.get('shape', 'band'), 'rects': [[bx, by, bw, bh]]})
        if end < t['duration']:
            ops.append({'t': round(end, 1), 'id': f'z{j}', 'unmark': True})
    return rows, ops


class Overlay:
    def __init__(self, take, out, pins):
        if out == take:
            fail(f'{take}: 출력 take가 원래 take와 같은 이름이다 — 원래 take는 남긴다')
        self.src, self.out_name, self.out = Take(take), out, WORK / out
        t = self.src.t
        self.hidden = hidden_count(t, f'take {take}')
        self.pin_rows, pin_ops = resolve_pins(self.src, pins)
        self.tracks = [{'name': 'pointer', 'kind': 'pointer', 'at': list(PTR_AT)}]
        if self.hidden or pin_ops:
            self.tracks.append({'name': 'layer', 'kind': 'replay', 'timing': str(self.src.dir / 'timing.json'), 'replay': bool(self.hidden), 'extra': pin_ops,
                                'frames': [round(x, 1) for x in self.src.xs]})

    def fingerprint(self):
        h = hashlib.sha256(SCHEME.encode('utf-8'))
        h.update(json.dumps({'tracks': self.tracks, 'pins': self.pin_rows}, ensure_ascii=False, sort_keys=True).encode('utf-8'))
        h.update(self.src.raw)
        for p in sorted({p for _, _, p in self.src.frames}):    # 원래 프레임 바이트까지 — 같은 이름으로 다시 만든 take도 바뀌면 알아챈다
            h.update(p.read_bytes())
        h.update(code_digest(HERE / '얹기.py', skip=CHECK_ONLY).encode('utf-8'))
        h.update(code_digest(HERE / '화살표.py').encode('utf-8'))
        h.update(page_digest().encode('utf-8')); h.update(env_digest().encode('utf-8'))
        return h.hexdigest()

    def at(self, ms):
        """기록 이동으로 본 그 시각의 화살표 그림 왼쪽 위(프레임 px). 시각은 1µs, 자리는 0.001px로 둔다 — 말 길이가 바뀌어 같은 만큼 밀린 시각이
        소수 끝자리에서 달라도 화살표 찾기 입력(얹은 그림 지문에 든다)이 같게."""
        p = ptr_css(self.src.t, round(ms, 3))
        return (round(p[0] * S + self.ptr['off'][0], 3), round(p[1] * S + self.ptr['off'][1], 3))

    def arrow_spec(self, f, near):
        """원래 프레임 f에서 near(프레임 px 상자) 둘레의 화살표를 찾는 입력 가운데 프레임 그림 밖에서 정해지는 것(화살표자리가 쓴다) — 화살표가 그 둘레에 들 수 없으면 None.
        이동 기록이 있는 take는 기록 자리 g · 찾는 폭 win · 다시 찾을 때 따라갈 그 앞 길 q, 이동이 없는 take는 near와 그 near로 처음 찾은 프레임(화살표는 처음 자리에 그대로다)."""
        t, (h, w) = self.src.t, self.ptr['msk'].shape
        if t.get('motions'):
            g, win = self.at(f[1]), 90 if gliding(t, round(f[1], 3)) else 30
            if not hit((g[0] - win, g[1] - win, g[0] + w + win, g[1] + h + win), near):
                return None
            return {'frame': str(f[2]), 'g': g, 'win': win, 'q': [self.at(f[1] + d) for d in (-200, -150, -100, -50, 40)]}
        first = self.still_first.setdefault(tuple(near), f)
        return {'still': list(near), 'first': str(first[2])}

    def arrow(self, f, near, what):
        """원래 프레임 f에서 near 둘레에 든 화살표 자리(왼쪽 위 프레임 px 상자) — 없으면 None, 찾지 못하면 what을 대며 멈춘다(화살표자리)."""
        return 화살표자리(self.arrow_spec(f, near), near, self.ptr, lambda p: self.src.img(Path(p)), f'take {self.src.name} {f[1]:.0f}ms {what}')

    def check_pins(self):
        """짚는 동안 그 칸의 화면이 글 지도를 찍은 때와 같은가 — 굴렀거나 바뀐 글이면 상자가 낡았다. 화살표(실제 마우스)는 찾은 그 그림 자리만 뺀다."""
        src = self.src
        for r in self.pin_rows:
            bx, by, bw, bh = r['box']
            box = clip((bx, by, bx + bw, by + bh))
            본 = src.last_le(r['rec'] + 1)                       # 답 끝으로 건너뛰어 맞춘 자리는 글 지도 때가 그 화면이 서는 때보다 1ms 안쪽으로 앞선다
            ref = src.img(본[2])
            for fr in src.frames:
                if not (r['start'] <= fr[1] < r['end']):
                    continue
                d = np.abs(src.img(fr[2])[box[1]:box[3], box[0]:box[2]] - ref[box[1]:box[3], box[0]:box[2]]).max(axis=2) > PIN_DIFF
                for f2 in (fr, 본):                             # 두 프레임에 있는 화살표 자리는 뺀다
                    a = self.arrow(f2, box, f"{r['who']} 짚는 칸 견주기")
                    if a:
                        d[max(0, a[1] - 2 - box[1]):max(0, a[3] + 2 - box[1]), max(0, a[0] - 2 - box[0]):max(0, a[2] + 2 - box[0])] = False
                if d.sum() > PIN_PTS * d.size:
                    fail(f"{r['who']}: 짚는 동안({r['start']:.0f} ~ {r['end']:.0f}ms) {fr[1]:.0f}ms 화면이 그 칸 {list(box)}에서 글 지도 때({r['rec']:.0f}ms)와 다르다"
                         f"({int(d.sum())}점) — 그 사이 굴렀거나 바뀐 글이라 짚을 수 없다(to로 더 일찍 끝내거나 그 뒤 글 지도로 짚는다)")

    def over_all(self, jobs):
        """얹은 그림 지문 → 기록 {sha256, arrow}. 보관함(STORE_OVER)에 있는 것은 바이트가 기록의 sha256과 같은지 보고(다르거나 그림이 없으면 그 자리를 대며 멈춘다) 그대로 쓰고,
        없는 것만 나란히 만든다(_얹기일 — 프레임 차례로 나눠, 같은 프레임의 화살표는 한 번만 찾는다). jobs = {지문: (프레임 경로, 그림 경로, 둘레, 화살표 입력, who)}."""
        from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
        t0 = time.perf_counter()

        def kept(ck):
            p = 보관자리(ck)
            rp = p.with_suffix('.json')
            if not rp.is_file():
                return None
            rec = json.loads(rp.read_text(encoding='utf-8'))
            if not p.is_file() or sha(p.read_bytes()) != rec.get('sha256'):
                raise SystemExit(f'얹은 그림 보관함이 깨졌다: {p} — 그림이 없거나 바이트가 기록 {rp.name}의 sha256과 다르다. 그 그림과 기록을 지운 뒤 다시 돈다(다시 얹는다)')
            return rec
        with ThreadPoolExecutor(min(16, os.cpu_count() or 4)) as ex:
            recs = dict(zip(jobs, ex.map(kept, jobs)))
        todo = [(ck, str(보관자리(ck))) + jobs[ck] for ck, r in recs.items() if r is None]
        n = 0
        if todo:
            n = min(나란히(OVER_GB, 1), max(1, len(todo) // 8))
            k = -(-len(todo) // (n * 4))                     # 프로세스마다 일감 넷쯤 — 고르게 끝나게
            chunks = [todo[i:i + k] for i in range(0, len(todo), k)]
            if n == 1:
                _얹기시작(self.ptr)
                done = [_얹기일(c) for c in chunks]
            else:
                with ProcessPoolExecutor(n, initializer=_얹기시작, initargs=(self.ptr,)) as ex:
                    done = list(ex.map(_얹기일, chunks))
            for d in done:
                if '멈춤' in d:
                    raise SystemExit(d['멈춤'])
                recs.update(d)
        print(f"얹은 그림 {len(jobs)} — 보관함 {len(jobs) - len(todo)} · 새로 {len(todo)}" + (f"(프로세스 {n}개)" if todo else '') + f" · {time.perf_counter() - t0:.1f}초", flush=True)
        return recs

    def build(self, again=False):
        fp = self.fingerprint()
        rep = self.out / '얹기.json'
        if rep.is_file() and not again:
            old = json.loads(rep.read_text(encoding='utf-8'))
            if old.get('fingerprint') == fp and (self.out / 'timing.json').is_file() and sha((self.out / 'timing.json').read_bytes()) == old.get('timing_sha256') \
                    and all((self.out / f).is_file() and sha((self.out / f).read_bytes()) == s for f, s in old['written'].items()):
                print(f"얹기 그대로: {self.out_name} — 입력이 같다(지문 {fp[:12]})", flush=True)
                return old
        tmp = WORK / f'{self.out_name}.만드는중{os.getpid()}'
        if tmp.exists():
            shutil.rmtree(tmp)
        (tmp / 'frames').mkdir(parents=True)
        try:
            return self.make(tmp, fp)
        except BaseException:                               # 멈추면 반쯤 쓴 폴더를 남기지 않는다(멈춘 까닭은 그대로 위로 올린다)
            shutil.rmtree(tmp, ignore_errors=True)
            raise

    def 그려졌나(self, R):
        """강조마다 다 칠해진 때의 그림에 그 강조가 실제로 있는가 — 없으면 말하는 동안 강조가 통째로 빠진 영상이 되므로 그 자리를 대며 멈춘다(덧그림.mjs 머리말 「다 그림」 지문)."""
        t = self.src.t; end = {}; skip = set()
        for r in self.pin_rows:
            skip.update(r['replaced'])
            for i in r['cleared']:
                end[i] = r['start']
        marks = [(rec_t(t, h['start']), min(end.get(i, 9e12), 9e12 if h.get('end') is None else rec_t(t, h['end'])), [[v * S for v in b] for b in h['rects']], f"큐 {h.get('cue')} {h.get('shape')}")
                 for i, h in enumerate(t.get('highlights', [])) if h.get('hidden') and i not in skip and h.get('start') is not None]
        marks += [(r['start'], r['end'], [r['box']], r['who']) for r in self.pin_rows]
        for s, e, rects, who in marks:
            if e - s < 450:                                     # 칠하는 움직임(0.24초)이 끝나자마자 걷히는 강조는 재지 않는다
                continue
            box, reg = R.region(R.at(min(e - 1, s + 400)) or R.samples[0]['file'])
            for x, y, w, h in rects:
                a = clip((x, y, x + w, y + h), 10)
                if a[2] - a[0] < 4 or a[3] - a[1] < 4:          # 화면 밖
                    continue
                if box is None or not hit(a, box) or not reg[max(0, a[1] - box[1]):max(0, a[3] - box[1]), max(0, a[0] - box[0]):max(0, a[2] - box[0]), 3].any():
                    fail(f'take {self.src.name} {s:.0f}ms {who}: 다 칠해진 때의 그림에 그 강조가 없다 — 칸 {[round(v) for v in (x, y, w, h)]}(프레임 px)')

    def make(self, tmp, fp):
        work = tmp / '_그림'; work.mkdir()
        renders = draw(work, self.tracks, f'얹기 멈춤: {self.src.name}')
        rp = renders['pointer']
        shot = self.src.t.get('찍은화면')   # 다른 화면 값으로 찍은 take(단계실행.mjs 화면값맞춤) — 화살표가 프레임에서 그만큼 크다
        self.ptr = 화살표그림(rp.load(rp.samples[0]['file']), (1920 / shot['width']) / S if shot else 1.0)
        self.still_first = {}                               # 이동이 없는 take: near → 그 near로 처음 화살표를 찾은 프레임(arrow_spec)
        self.check_pins()
        R = renders.get('layer')
        if R:
            self.그려졌나(R)
        t = json.loads(self.src.raw)
        rel = lambda p: Path(os.path.relpath(p, self.out)).as_posix()
        x0 = self.src.xs[0]                                 # 첫 프레임 앞의 그림(녹화 전에 띄운 것)은 첫 프레임에 얹힌 모습으로만 보인다
        times = sorted(set(self.src.xs) | ({s['t'] for s in R.samples if s['t'] > x0} if R else set()))
        orig_at = {x: f for f, x, _ in self.src.frames}
        # 1. 차례 — 때마다 (원래 프레임, 그림) 짝을 정하고, 짝마다 얹은 그림 지문(프레임 · 그림 상태 · 화살표 찾기 입력 · 얹는 코드)을 센다
        plan, pairs, shown = [], {}, False                  # shown = 바로 앞에 둔 프레임에 그림이 얹혀 있는가
        for x in times:
            f = self.src.last_le(x)
            file = R.at(x) if R else None
            box = R.bbox.get(file) if file else None
            if box is None:                                 # 그림이 없는 때 — 원래 프레임 그대로. 그림이 걷힌 때가 원래 프레임 사이면 그 때에 원래 화면을 다시 둔다(아니면 걷히다 만 그림이 다음 프레임까지 남는다)
                if x in orig_at:
                    plan.append(('원래', x, f))
                elif shown:
                    plan.append(('다시', x, f))
                shown = False
                continue
            shown = True
            key = (str(f[2]), file)
            if key not in pairs:
                pairs[key] = (f, file, box, self.arrow_spec(f, box))
            plan.append(('얹음', x, key))
        fsha = 프레임지문({k[0] for k in pairs} | {s['first'] for *_, s in pairs.values() if s and 'still' in s})
        base = hashlib.sha256(SCHEME_OVER.encode('utf-8'))
        for part in (code_digest(HERE / '얹기.py', only=OVER_CODE), code_digest(HERE / '화살표.py'), env_digest(), rp.keys[rp.samples[0]['file']]):
            base.update(part.encode('utf-8'))
        ck, jobs = {}, {}
        for key, (f, file, box, spec) in pairs.items():
            sk = None if spec is None else {k: (fsha[v] if k == 'first' else v) for k, v in spec.items() if k != 'frame'}   # 경로 대신 내용 — 프레임 sha256은 따로 든다
            h = base.copy()
            h.update(json.dumps([fsha[key[0]], R.keys[file], list(box), sk], sort_keys=True).encode('utf-8'))
            ck[key] = h.hexdigest()
            jobs.setdefault(ck[key], (key[0], file, box, spec, f'take {self.src.name} {f[1]:.0f}ms 그림 위로 올릴 화살표'))
        recs = self.over_all(jobs)
        # 2. 쓰기 — 얹은 그림은 보관함 그림을 그 이름으로 잇는다(하드 링크). 이름 · 같은 그림 한 파일은 차례대로 처음 나온 때의 것
        frames, written, by_sha, by_key, arrows, made = [], {}, {}, {}, 0, 0
        for kind, x, v in plan:
            if kind == '원래':
                frames.append({**orig_at[x], 'file': rel(v[2])}); continue
            if kind == '다시':
                frames.append({'time': round(x), 'sourceTimestamp': (t['start'] + x) / 1000, 'file': rel(v[2])}); continue
            if v not in by_key:
                r = recs[ck[v]]
                arrows += r['arrow'] is not None
                s = r['sha256']
                if s not in by_sha:
                    name, n = f"frames/o{round(x * 10):09d}.jpg", 1
                    while name in written:                  # 0.1ms 안의 두 때(그림 시각과 그 둘레 프레임 시각)가 다른 그림이면 이름이 겹친다 — 겹치면 뒤에 번호를 단다
                        n += 1; name = f"frames/o{round(x * 10):09d}-{n}.jpg"
                    try:
                        os.link(보관자리(ck[v]), tmp / name)
                    except OSError as e:
                        fail(f'{self.out_name}: 얹은 그림 보관함의 {보관자리(ck[v])}를 {name}으로 잇지 못했다({e}) — 보관함과 take가 같은 드라이브여야 한다')
                    by_sha[s] = name; written[name] = s
                by_key[v] = by_sha[s]
                made += 1
            row = dict(orig_at[x]) if x in orig_at else {'time': round(x), 'sourceTimestamp': (t['start'] + x) / 1000}
            row['file'] = by_key[v]
            frames.append(row)
        t['frames'] = frames
        for m in t.get('textmap') or []:                    # 글 지도 파일은 원래 take 폴더 기준이었다 — 새 폴더 기준으로
            m['file'] = rel((self.src.dir / m['file']).resolve())
        for d in t.get('drawings', []):                     # 얹었으니 보통 기록처럼 — 뒤 도구(빼기 검사 · 시각 검사)가 화면에 있는 그림으로 읽는다
            if d.pop('hidden', False):
                d['overlaid'] = True
        for h in t.get('highlights', []):
            if h.pop('hidden', False):
                h['overlaid'] = True
        for r in self.pin_rows:
            for i in r['cleared']:                          # 짚기가 시작하며 걷은 녹화 강조 — 기록의 끝을 화면대로
                t['highlights'][i].update(end=r['start'], endBy=f"짚기 {r['pin']} 시작")
            for i in r['replaced']:                         # 짚기가 대신 그린 녹화 강조 — 그리지 않았으니 끝을 시작과 같게
                t['highlights'][i].update(end=t['highlights'][i]['start'], endBy=f"짚기 {r['pin']} 대신")
        for r in self.pin_rows:
            t.setdefault('highlights', []).append({'cue': r['cue'], 'shape': r['shape'], 'rects': [[v / S for v in r['box']]], 'start': r['start'], 'end': r['end'] if r['end'] < t['duration'] else None,
                                                   'endBy': '짚기', 'pin': r['pin'], 'overlaid': True})
        (tmp / 'timing.json').write_bytes(json.dumps(t, ensure_ascii=False, indent=1).encode('utf-8'))
        shutil.copy2(self.src.dir / 'end-state.json', tmp / 'end-state.json')
        boxes = R.boxes if R else []
        rec = {'take': self.src.name, 'out': self.out_name, 'fingerprint': fp, 'pins': self.pin_rows, 'boxes': boxes,
               'ops': {'숨긴 기록': self.hidden, '짚기': len(self.pin_rows)},
               'frames': len(frames), 'composed': made, 'arrow_pasted': arrows, 'written': written, 'timing_sha256': sha((tmp / 'timing.json').read_bytes())}
        (tmp / '얹기.json').write_bytes(json.dumps(rec, ensure_ascii=False, indent=1).encode('utf-8'))
        shutil.rmtree(work)
        if self.out.exists():
            shutil.rmtree(self.out)
        os.replace(tmp, self.out)
        print(f"얹기 끝: {self.out_name} ← {self.src.name} — 프레임 {len(frames)}(그림을 얹은 그림 {made} · 새로 쓴 그림 {len(written)} · 화살표를 다시 올린 그림 {arrows}), "
              f"짚기 {len(self.pin_rows)}", flush=True)
        return rec


def edge_match(img, rgb, msk, area, least=20):
    """화면 오른쪽 · 아래 끝에 걸친 화살표 조각 찾기 — area 안의 자리마다 화면 안에 든 거의 불투명한 점(least개 넘게)만 견준 RGB 차의 평균이 가장 작은 자리. 돌려주는 것: (차, x, y)."""
    H, W = img.shape[:2]
    h, w = msk.shape
    best = (np.inf, int(area[0]), int(area[1]))
    for y in range(max(0, int(area[1])), min(H - 1, int(area[3])) + 1):
        for x in range(max(0, int(area[0])), min(W - 1, int(area[2])) + 1):
            if x + w <= W and y + h <= H:                   # 화면 안에 다 든 자리는 match가 이미 봤다
                continue
            m = msk[:H - y, :W - x]
            if m.sum() < least:
                continue
            d = np.abs(img[y:y + m.shape[0], x:x + m.shape[1]].astype(np.float32) - rgb[:m.shape[0], :m.shape[1]]).sum(axis=2)[m].mean() / 3
            if d < best[0]:
                best = (float(d), x, y)
    return best


def grow(m):
    p = np.pad(m, 1)
    return p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


# ── 얹기: 화살표 찾기 · 얹은 그림 한 장 · 얹은 그림 보관함(나란히 도는 프로세스도 이 함수들을 쓴다) ──
def 화살표그림(a, k=1.0):
    """그린 화살표 한 장(1920×1080 RGBA float32 — Render.load) → 찾고 다시 얹는 값: rgb · msk(거의 불투명한 점) · paste(닿은 점을 한 점 넓힘) · off(그린 자리 PTR_AT에서 그림 왼쪽 위까지).
    k = 그 take를 찍은 화면에서 화살표가 config 화면보다 큰 배(Neo4j Browser를 VP 1536으로 찍으면 1.2 — 화살표는 CSS 크기가 같아 프레임에서 그만큼 크다). 묶기가 좌표를
    config 화면 값으로 옮긴 take(timing 찍은화면)는 그림만 그 배로 키워 찾고 얹는다."""
    ys, xs = np.nonzero(a[..., 3] > 0)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    q = a[y0:y1, x0:x1]
    if abs(k - 1) > 1e-6:
        im = PIL.Image.fromarray(np.clip(q, 0, 255).astype(np.uint8), "RGBA")
        q = np.asarray(im.resize((round(q.shape[1] * k), round(q.shape[0] * k)), PIL.Image.LANCZOS)).astype(np.float32)
    off = ((float(x0) - PTR_AT[0] * S) * k, (float(y0) - PTR_AT[1] * S) * k)
    return {'rgb': q[..., :3], 'msk': q[..., 3] >= 0.9 * 255, 'paste': grow(q[..., 3] > 0), 'off': off}


def 화살표자리(spec, near, P, img_of, who):
    """화살표 찾기 — spec(Overlay.arrow_spec)과 프레임 그림(img_of(경로))으로 화살표 자리(왼쪽 위 프레임 px 상자)를 돌려준다. spec이 None이면 None.
    이동 기록이 있는 take는 기록 자리 둘레에서 찾고, 못 찾으면 그 앞 길을 따라(빠른 긴 이동은 화면이 기록보다 50 ~ 150ms 늦다 — 덧그림.py와 같은 셈) 화면 끝에 걸친 자리까지
    다시 찾고, 그래도 못 찾으면 who를 대며 멈춘다. 이동이 없는 take는 그 near로 처음 찾은 프레임에서 near 안을 한 번 찾는다(없으면 그 자리에 화살표가 없다 — None)."""
    if spec is None:
        return None
    h, w = P['msk'].shape
    if 'still' in spec:
        e, x, y = match(img_of(spec['first']), P['rgb'], P['msk'], (near[0] - w, near[1] - h, near[2], near[3]), edge=True)
        return (x, y, x + w, y + h) if e <= PTR_ERR else None
    img, g, win = img_of(spec['frame']), spec['g'], spec['win']
    area = (g[0] - win, g[1] - win, g[0] + win, g[1] + win)
    e, x, y = match(img, P['rgb'], P['msk'], area)
    if e > PTR_ERR:
        for q in spec['q']:
            area = union(area, (q[0] - 40, q[1] - 40, q[0] + 40, q[1] + 40))
        e, x, y = match(img, P['rgb'], P['msk'], area, edge=True)
    if e > PTR_ERR and (area[2] + w > 1920 or area[3] + h > 1080):   # 화면 끝에 반 넘게 걸친 화살표 조각 — match(edge)는 반 넘게 보이는 자리만 센다
        e, x, y = edge_match(img, P['rgb'], P['msk'], area)
    if e > PTR_ERR:
        raise SystemExit(f"얹기 멈춤: {who}: 화살표를 기록 자리 ({g[0]:.0f}, {g[1]:.0f}) ±{win}과 그 앞 길에서 찾지 못했다(가장 가까운 ({x}, {y}) 차 {e:.1f} > {PTR_ERR})")
    return (x, y, x + w, y + h)


def 띠몫(u, ov):
    """그림 ov(RGBA)에서 노란 띠(draw.mjs STYLE yellow · bandAlpha)인 점의 불투명도에 곱할 몫. 형광펜은 종이만 물들인다 — 밝은 바탕은 그대로, 글자는 거의 0이라 제 색으로 남는다
    (고르게 덮으면 강사가 읽는 그 줄이 가장 바랬다. 셈은 이론 강조표시.py paper · 포털 encode.py on_paper와 같다). 흰 글씨가 든 어두운 칸은 물들일 바탕이 없어 전처럼 고르게 덮는다.
    u = 그 자리의 원래 프레임(RGB). 띠가 없으면 None."""
    y = (ov[..., 3] > 0) & (ov[..., 3] <= 180) & (np.abs(ov[..., 0] - 255) <= 4) & (np.abs(ov[..., 1] - 214) <= 8) & (ov[..., 2] <= 12)
    if not y.any():
        return None
    low = u.min(axis=2).astype(np.float32) / 255
    low *= low
    near = np.asarray(Image.fromarray((low * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(14)))   # 둘레의 밝기 — 어두운 칸인지
    return np.where(y & (near >= 100), low, 1)[..., None]


def 얹은그림(a, reg, box, b, P):
    """원래 프레임 a(uint8 RGB)의 그림 둘레 box 안에 그림 reg(uint8 RGBA — box 크기)를 얹고, 화살표 자리 b(없으면 None)의 화살표 점을 원래 프레임에서 다시 얹는다
    (화살표는 그림보다 위다 — ui.mjs z-index가 draw.mjs보다 하나 크다). 섞는 셈은 float32이고 둘레 밖은 원래 프레임 그대로다."""
    x0, y0, x1, y1 = box
    o = a.copy()
    ov = reg.astype(np.float32)
    al = ov[..., 3:4] / 255
    k = 띠몫(a[y0:y1, x0:x1], ov)
    if k is not None:
        al = al * k
    o[y0:y1, x0:x1] = np.clip(np.rint(ov[..., :3] * al + a[y0:y1, x0:x1].astype(np.float32) * (1 - al)), 0, 255).astype(np.uint8)
    if b is not None:
        bx1, by1 = min(b[2], 1920), min(b[3], 1080)
        m = P['paste'][:by1 - b[1], :bx1 - b[0]]
        o[b[1]:by1, b[0]:bx1][m] = a[b[1]:by1, b[0]:bx1][m]
    return o


OVER_CODE = ('그림판', '화살표자리', '얹은그림', '띠몫', '_얹기일', 'edge_match', 'grow', 'match', 'CANVAS', 'S', 'VW', 'PTR_ERR', 'PTR_AT')   # 얹은 그림 한 장을 정하는 코드(얹은 그림 지문)


def 보관자리(ck):
    return STORE_OVER / ck[:2] / f'{ck}.jpg'


def 프레임지문(paths):
    """원래 프레임(다시 쓰지 않는 녹화 원본 · 덧그림 take 그림) 경로들 → {경로: 내용 sha256}. 장토막.digests의 캐시(크기 · 고친 시각 · 파일 번호)를 폴더마다
    <얹기보관>/_프레임지문/<폴더 경로 sha256 앞 16자>.json에 둔다."""
    import 장토막
    out, by_dir = {}, {}
    for p in paths:
        by_dir.setdefault(str(Path(p).parent), []).append(str(p))
    for d, ps in by_dir.items():
        got, _, _ = 장토막.digests(ps, STORE_OVER / '_없음', STORE_OVER / '_프레임지문' / f"{sha(d.encode('utf-8'))[:16]}.json")
        out.update(got)
    return out


_W = {}                                                     # 얹는 프로세스 하나의 값 — 화살표 그림 · 프레임 · 그림 · 찾은 화살표


def _얹기시작(P):
    _W.clear(); _W.update(P=P, frames={}, regs={}, arrows={})


def _얹기일(items):
    """보관함에 없는 얹은 그림들을 만들어 보관함에 둔다(얹은 그림 한 장마다 JPEG 95와 기록 — 그림을 쓴 뒤 기록을 쓰고, 둘 다 임시 파일에 쓴 뒤 바꿔 끼운다).
    items = [(지문, 둘 자리(보관자리), 프레임 경로, 그림 경로, 둘레, 화살표 입력, who)]. 돌려주는 것: {지문: {sha256, arrow}} 또는 {'멈춤': 글}."""
    P, F, G, A = _W['P'], _W['frames'], _W['regs'], _W['arrows']

    def img(p):
        if p not in F:
            if len(F) > 8:
                F.clear()
            F[p] = np.asarray(Image.open(p).convert('RGB'))
        return F[p]
    out = {}
    try:
        for ck, dest, frame, png, box, spec, who in items:
            if png not in G:
                if len(G) > 32:
                    G.clear()
                G[png] = 그림판(png)[box[1]:box[3], box[0]:box[2]].copy()
            ak = json.dumps(spec, sort_keys=True)
            if ak not in A:
                A[ak] = 화살표자리(spec, box, P, img, who)
            b = A[ak]
            buf = io.BytesIO(); Image.fromarray(얹은그림(img(frame), G[png], box, b, P)).save(buf, 'JPEG', quality=95)
            data = buf.getvalue()
            rec = {'sha256': sha(data), 'arrow': list(b) if b else None}
            p = Path(dest); p.parent.mkdir(parents=True, exist_ok=True)
            for f, b_ in ((p, data), (p.with_suffix('.json'), json.dumps(rec).encode('utf-8'))):
                tmp = f.with_name(f'{f.name}.{os.getpid()}.tmp')
                tmp.write_bytes(b_); os.replace(tmp, f)
            out[ck] = rec
    except SystemExit as e:
        return {'멈춤': str(e)}
    return out


def needs(take, pins):
    """이 take에 얹을 것이 있는가 — 숨긴 그림 · 강조, 또는 이 take가 말한 큐에 걸린 짚기."""
    t = json.loads((WORK / take / 'timing.json').read_text(encoding='utf-8'))
    cues = {a['id'] for a in t['actions']}
    return any(d.get('hidden') for d in t.get('drawings', []) + t.get('highlights', [])) or any(p['cue'] in cues for _, p in pins)


def load_pins(path):
    pins = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(pins, list):
        fail(f'{path}: 짚기는 [{{cue, phrase, text, where?, shape?, to?}} …] 목록이다')
    return list(enumerate(pins))


# ── 합칠 때 시각 검사 ──
LATE_MS = 300          # 조작이 맞추기가 정한 때(말 구절)보다, 그림이 그 큐 말 끝보다 이만큼 넘게 늦게 서면 늦음
LINGER_MS = 600        # 강조가 다음 말 시작보다 이만큼 넘게 남으면 남음 — 다음 큐의 첫 가리킴이 말 시작 + 250ms(녹화기 pointDelay — ctrl.mjs 머리말 first_op)에 화살표를 옮기며 강조를 지우므로
                       # 0.26 ~ 0.3초 남는 것은 녹화기 차례다(06-2 한 명령 시험: 150으로 두니 그 몫만 9건)
REST_MS = 300          # 화살표가 짚는 글을 가림은 화살표가 이만큼 넘게 멈춰 있는 동안만 본다(지나가는 화살표 · 강조가 걷히는 순간에 닿은 화살표는 뺀다)
COVER_FRAC = 0.15      # 멈춘 화살표 그림이 짚는 글 상자와 이만큼(화살표 넓이 비) 넘게 겹치면 가림
CUT_FRAC = (0.05, 0.95)  # 글 칸이 판 · 글상자와 이 사이만큼 겹치면 판 끝이 그 글을 자른다(조각이 보인다)
APPEAR = ('draw', 'show', 'ring', 'trace')                 # 무엇이 나타나는 펜 그림 op(걷기 · 지우기는 말이 끝난 뒤여도 된다)


def on_item(rb, it, pad=3):                                 # 강조 상자 rb(프레임 px)가 글 지도 칸 it의 글 위에 있는가(칸 둘레 안)
    x, y, w, h = it['box']
    return rb[0] >= x - pad and rb[1] >= y - pad and rb[2] <= x + w + pad and rb[3] <= y + h + pad


def 검사(takes, timeline):
    """합칠 때 시각 검사 — takes = [(합성 차례의 take 이름, 쓴 끝 ms)], timeline = encode.py verification.json의 cue_timeline(큐 → 합본 말 시작).
    돌려주는 것: [{검사, take, ms, 합본, 말}] — 모두 어긋남이다(합성.py가 굽기를 마친 뒤 찍고 종료 코드 1로 알린다). 시각은 take 시계 ms와 합본 시각(그 앞 큐 말 시작에서 셈 — 어림).
    - 강조가 다음 말까지 남음: 강조가 시작한 때의 말(그 앞에서 시작한 마지막 큐) 다음 큐의 말 시작보다 LINGER_MS 넘게 남는다(끝 기록이 없으면 그 take에서 쓴 끝까지 남는다).
      문장 단위가 아니라 큐 단위다(한 큐 안 다음 문장까지 남는 것은 보지 않는다 — 말시각이 없는 옛 음성에서도 같은 잣대로 돌게).
    - 말이 끝난 뒤에 섬: 나타나는 그림 op(그리기 · 띄우기 · 고리 · 덧긋기 · 글상자 띄우기) · 강조가 그 기록의 큐 말이 끝나고 LATE_MS 넘게 뒤에 선다(큐 밖 · 녹화 전 기록은 보지 않는다).
    - 구절보다 늦게 섬: 맞춘 take(얹은 take면 얹기.json take의 것)의 맞춤.json 닻 가운데 조작 닻(first_op · phrase · commit — 가리킴 · 실행)이 맞추기가 말 구절로 정한 때(target)보다
      LATE_MS 넘게 늦게 나갔다(out) — 앞 조작이 말보다 길어 맞추기가 당기지 못한 자리라, 그 조작과 그 조작이 띄운 그림 · 강조가 말보다 늦게 선다. 맞춤.json이 없는 take(말이 구워진 take)는 보지 않는다.
    - 화살표 끝이 화면 밖: 화살표 이동의 끝 자리(프레임 px)가 1920 × 1080 밖이다.
    - 화살표가 짚는 글을 가림: 강조가 떠 있는 동안 화살표가 REST_MS 넘게 멈춘 자리마다, 화살표 그림(20 × 27 CSS px)이 강조 상자와 화살표 넓이의 COVER_FRAC 넘게 겹친다.
    - 판 · 글상자 끝이 글을 자름: 글 지도가 있는 take에서, 얹은 판 · 글상자가 떠 있는 동안의 글 지도 칸이 그 둘레와 CUT_FRAC 사이만큼 겹친다(글 조각이 판 밖으로 보인다).
    - 판 · 글상자 아래 글을 짚음: 글 지도가 있는 take에서, 판 · 글상자가 떠 있을 때 선 강조가 그 둘레와 겹치는 화면 글(글 지도 칸의 글 위 — 판의 칸 글은 화면 글이 아니다)을 짚는다."""
    out = []
    when = {r['id']: r['speech'][0] for r in timeline}
    for name, end in takes:
        t = json.loads((WORK / name / 'timing.json').read_text(encoding='utf-8'))
        acts = sorted([a for a in t['actions'] if a['time'] < end], key=lambda a: a['time'])
        rec = json.loads((WORK / name / '얹기.json').read_text(encoding='utf-8')) if (WORK / name / '얹기.json').is_file() else None

        def stamp(ms):
            prev = [a for a in acts if a['time'] <= ms] or acts[:1]
            if not prev or prev[-1]['id'] not in when:
                return None
            a = prev[-1]
            mm, ss = when[a['id']].split(':')
            g = max(0.0, int(mm) * 60 + float(ss) + (ms - a['time']) / 1000)
            return f'{int(g // 60):02}:{g % 60:06.3f}'

        def add(kind, ms, msg):
            out.append({'검사': kind, 'take': name, 'ms': round(ms), '합본': stamp(ms), '말': msg})
        speech = [(a['time'], a['time'] + a['duration'], a['id']) for a in acts]
        hls = [h for h in t.get('highlights', []) if h.get('start') is not None and 0 <= h['start'] < end and h.get('endBy') != '그리지 못함']
        for h in hls:
            s, e = h['start'], end if h.get('end') is None else min(h['end'], end)
            cur = [k for k, sp in enumerate(speech) if sp[0] <= s]
            if cur and cur[-1] + 1 < len(speech) and e > speech[cur[-1] + 1][0] + LINGER_MS:
                n = speech[cur[-1] + 1]
                add('강조가 다음 말까지 남음', s, f"{h.get('cue')} {h['shape']} 강조({s:.0f} ~ {e:.0f}ms)가 다음 말 {n[2]}({n[0]:.0f}ms)보다 {(e - n[0]) / 1000:.1f}초 남는다")
        recs = [(rec_t(t, d['time']), d, f"펜 그림 「{d['pen']}」 {d['op']}") for d in t.get('drawings', []) if d.get('op') in APPEAR]
        recs += [(rec_t(t, d['time']), d, '글상자') for d in t.get('drawings', []) if d.get('note')]
        recs += [(h['start'], h, f"강조 {h['shape']}") for h in hls]
        for x, d, what in recs:
            if not 0 <= x < end:
                continue
            sp = next((sp for sp in speech if sp[2] == d.get('cue')), None)
            if sp and x > sp[1] + LATE_MS:
                add('말이 끝난 뒤에 섬', x, f"{d.get('cue')} {what}이 그 말이 끝나고 {(x - sp[1]) / 1000:.1f}초 뒤({x:.0f}ms)에 선다")
        mj = WORK / (rec['take'] if rec else name) / '맞춤.json'
        for r in json.loads(mj.read_text(encoding='utf-8'))['닻'] if mj.is_file() else []:
            if r['kind'] in ('first_op', 'phrase', 'commit') and r.get('target') is not None and r['out'] < end and r['out'] - r['target'] > LATE_MS:
                add('구절보다 늦게 섬', r['out'], f"{r['cue']} {r['why']}: 화면이 {(r['out'] - r['target']) / 1000:.1f}초 늦게 따라온다({r['out']:.0f}ms) — 앞 조작이 말보다 길다")
        for m in t.get('motions', []):
            px, py = m['x'] * S, m['y'] * S
            if m['start'] < end and not (0 <= px < 1920 and 0 <= py < 1080):
                add('화살표 끝이 화면 밖', m['end'], f"화살표 이동({m['start']:.0f} ~ {m['end']:.0f}ms)의 끝 ({px:.0f}, {py:.0f})이 화면 밖이다")
        if t.get('motions'):
            for h in hls:
                s, e = h['start'], end if h.get('end') is None else min(h['end'], end)
                rects = [(x * S, y * S, (x + w) * S, (y + hh) * S) for x, y, w, hh in h['rects']]
                ms_ = sorted(t['motions'], key=lambda m: m['start'])
                rests = [(m['end'], ms_[i + 1]['start'] if i + 1 < len(ms_) else end) for i, m in enumerate(ms_)]
                rests = ([(-1e9, ms_[0]['start'])] if ms_ else []) + rests
                for r0, r1 in rests:                        # 화살표가 멈춰 있는 동안 가운데 강조가 떠 있는 몫
                    a0, a1 = max(r0, s), min(r1, e)
                    if a1 - a0 <= REST_MS:
                        continue
                    ms = a0
                    p = ptr_css(t, ms)
                    a = (p[0] * S, p[1] * S, (p[0] + 20) * S, (p[1] + 27) * S)
                    area = (a[2] - a[0]) * (a[3] - a[1])
                    ov = sum(max(0, min(a[2], r[2]) - max(a[0], r[0])) * max(0, min(a[3], r[3]) - max(a[1], r[1])) for r in rects)
                    if ov > COVER_FRAC * area:
                        add('화살표가 짚는 글을 가림', ms, f"{h.get('cue')} {h['shape']} 강조({s:.0f} ~ {e:.0f}ms) 위에 화살표({a[0]:.0f}, {a[1]:.0f})가 그 넓이의 {ov / area:.0%} 겹친다")
                        break
        if not (rec and t.get('textmap')):
            continue
        tm = sorted(t['textmap'], key=lambda m: m['rec'])     # 판 · 글상자 둘레(얹을 때 잰 것)마다 그동안 떠 있던 글 지도
        lives, on = [], {}
        for b in sorted(rec['boxes'], key=lambda b: b['t']):
            if b['k'] in on:
                lives.append((b['k'],) + on.pop(b['k']) + (b['t'],))
            if b['box']:
                on[b['k']] = (b['t'], b['box'])
        lives += [(k,) + v + (end,) for k, v in on.items()]
        seen = set()
        for k, t0, B, t1 in lives:
            if t0 >= end:
                continue
            what = f"{ {'fig': '판', 'note': '글상자', 'image': '그림 한 장'}[k]} {[round(v) for v in B]}({t0:.0f} ~ {t1:.0f}ms)"
            maps = [m for m in tm if m['rec'] <= t0][-1:] + [m for m in tm if t0 < m['rec'] < t1]
            for i, m in enumerate(maps):
                items = json.loads((WORK / name / m['file']).resolve().read_text(encoding='utf-8'))['items']
                until = maps[i + 1]['rec'] if i + 1 < len(maps) else t1
                for it in items:
                    x, y, w, hh = it['box']
                    frac = max(0, min(B[2], x + w) - max(B[0], x)) * max(0, min(B[3], y + hh) - max(B[1], y)) / max(1, w * hh)
                    if CUT_FRAC[0] < frac < CUT_FRAC[1] and (k, t0, it['text'], tuple(it['box'])) not in seen:
                        seen.add((k, t0, it['text'], tuple(it['box'])))
                        add('판 · 글상자 끝이 글을 자름', max(t0, m['rec']), f"{what}가 {it.get('where')} 글 「{it['text'][:40]}」 {it['box']}의 {frac:.0%}를 덮는다 — 조각이 보인다")
                for h in hls:                                 # 이 글 지도가 떠 있는 동안 선 강조
                    if not (max(t0, m['rec']) <= h['start'] < min(until, t1)):
                        continue
                    for r in h['rects']:
                        rb = (r[0] * S, r[1] * S, (r[0] + r[2]) * S, (r[1] + r[3]) * S)
                        under = [it for it in items if on_item(rb, it) and hit(rb, B)]
                        if under and (h.get('cue'), h['start']) not in seen:
                            seen.add((h.get('cue'), h['start']))
                            add('판 · 글상자 아래 글을 짚음', h['start'], f"{h.get('cue')} {h['shape']} 강조가 {what} 아래 {under[0].get('where')} 글 「{under[0]['text'][:40]}」을 짚는다")
    return out


def 자가시험():
    """검사()가 심은 결함을 갈래마다 잡고 깨끗한 짝에서는 내지 않는지 본다 — <work>/_얹기자가시험_<pid>/에 timing.json · 얹기.json · 맞춤.json · 글 지도만 지어(프레임 없음)
    돌리고 지운다. 종료 코드 0 = 모두 잡음, 1 = 놓침 · 헛잡음."""
    root = WORK / f'_얹기자가시험_{os.getpid()}'
    base = lambda: {'start': 0, 'duration': 20000, 'frames': [], 'motions': [], 'highlights': [], 'drawings': [], 'result': {'cut': 20000},
                    'actions': [{'id': 'q1', 'time': 1000, 'duration': 4000}, {'id': 'q2', 'time': 6000, 'duration': 4000}, {'id': 'q3', 'time': 11000, 'duration': 4000}]}
    anchor = lambda out: {'닻': [{'kind': 'cue_start', 'cue': 'q2', 'out': 6000, 'target': 6000, 'why': '큐 시작'},
                                 {'kind': 'phrase', 'cue': 'q2', 'out': out, 'target': 7000, 'why': '구절 「시험 구절」 — 7000'}]}
    hl = lambda s, e, rect, c='q1': {'cue': c, 'shape': 'band', 'rects': [[v / S for v in rect]], 'start': s, 'end': e, 'endBy': '시험'}
    mv = lambda t0, x, y_: {'start': t0, 'end': t0 + 300, 'x': x / S, 'y': y_ / S, 'from': {'x': 10, 'y': 10}, 'planned_ms': 300}
    board = {'take': f'{root.name}/맞춘_take_없음', 'boxes': [{'t': 1000, 'k': 'fig', 'box': [100, 100, 600, 400]}, {'t': 8000, 'k': 'fig', 'box': None}]}
    item = lambda txt, box, where='editor': {'text': txt, 'box': box, 'where': where}
    # (이름, 갈래, 심은 take 고치기, 깨끗한 take 고치기, 얹기.json, 글 지도 칸들) — 깨끗한 짝은 심은 것과 한 곳만 다르다. 고치기가 dict를 돌려주면 그 파일들을 take 폴더에 쓴다
    cases = [
        ('남음', '강조가 다음 말까지 남음', lambda t: t['highlights'].append(hl(2000, 7000, [500, 500, 200, 30])), lambda t: t['highlights'].append(hl(2000, 5500, [500, 500, 200, 30])), None, None),
        ('말끝뒤', '말이 끝난 뒤에 섬', lambda t: t['drawings'].append({'cue': 'q1', 'time': 5600, 'pen': '판', 'op': 'draw', 'ids': ['a']}),
         lambda t: t['drawings'].append({'cue': 'q1', 'time': 4000, 'pen': '판', 'op': 'draw', 'ids': ['a']}), None, None),
        ('구절', '구절보다 늦게 섬', lambda t: {'맞춤.json': anchor(7000 + LATE_MS + 200)}, lambda t: {'맞춤.json': anchor(7000 + LATE_MS - 100)}, None, None),
        ('화살표밖', '화살표 끝이 화면 밖', lambda t: t['motions'].append(mv(2000, 1930, 500)), lambda t: t['motions'].append(mv(2000, 1900, 500)), None, None),
        ('가림', '화살표가 짚는 글을 가림', lambda t: (t['highlights'].append(hl(2000, 4000, [500, 500, 200, 30])), t['motions'].append(mv(2500, 540, 505))),
         lambda t: (t['highlights'].append(hl(2000, 4000, [500, 500, 200, 30])), t['motions'].append(mv(2500, 540, 560))), None, None),
        ('자름', '판 · 글상자 끝이 글을 자름', lambda t: None, lambda t: None, board, ([item('잘린 줄', [550, 200, 200, 30])], [item('밖 줄', [700, 200, 200, 30])])),
        ('판아래', '판 · 글상자 아래 글을 짚음', lambda t: t['highlights'].append(hl(2000, 4000, [200, 200, 300, 30])), lambda t: t['highlights'].append(hl(2000, 4000, [300, 300, 100, 40])),
         board, ([item('판 아래 줄', [200, 200, 300, 30])], [item('판 아래 줄', [200, 200, 300, 30])])),
    ]
    timeline = [{'id': a['id'], 'speech': [f"00:{a['time'] / 1000:06.3f}"]} for a in base()['actions']]
    bad = 0
    try:
        for name, kind, plant, clean, rec, maps in cases:
            got = {}
            for side, fix in (('심음', plant), ('깨끗', clean)):
                t = base(); extra = fix(t)
                d = root / f'{name}_{side}'; d.mkdir(parents=True)
                for fn, obj in (extra.items() if isinstance(extra, dict) else ()):
                    (d / fn).write_text(json.dumps(obj, ensure_ascii=False), encoding='utf-8')
                if rec:
                    its = maps[0] if side == '심음' else maps[1]
                    (d / '글지도').mkdir()
                    (d / '글지도' / '0001.json').write_text(json.dumps({'rec': 500, 'items': its}, ensure_ascii=False), encoding='utf-8')
                    t['textmap'] = [{'rec': 500, 'file': '글지도/0001.json'}]
                    (d / '얹기.json').write_text(json.dumps(rec, ensure_ascii=False), encoding='utf-8')
                (d / 'timing.json').write_text(json.dumps(t, ensure_ascii=False), encoding='utf-8')
                got[side] = [f for f in 검사([(f'{root.name}/{d.name}', 20000)], timeline) if f['검사'] == kind]
            ok = bool(got['심음']) and not got['깨끗']
            bad += not ok
            print(f"{'✓' if ok else '✗'} [{kind}] 심음 {len(got['심음'])} · 깨끗 {len(got['깨끗'])}" + (f" — {got['심음'][0]['말']}" if got['심음'] else ''), flush=True)
        # 그리는 쪽 — op 시각이 0.1ms보다 잘아도(빠르게를 건 take) 다 칠해진 그림에 강조가 있고, 그림이 비면 그려졌나()가 멈춘다
        d = root / '소수시각'; (d / 'frames').mkdir(parents=True); Image.new('RGB', (1920, 1080), '#fff').save(d / 'frames/0.jpg')
        t = base(); t['frames'] = [{'time': 0, 'sourceTimestamp': 0, 'file': 'frames/0.jpg'}]
        t['highlights'] = [{**hl(2000.441, 4000.941, [500, 500 + 60 * k, 200, 30]), 'hidden': True} for k in range(2)]; t['highlights'][1]['start'] = 2600.941
        (d / 'timing.json').write_text(json.dumps(t, ensure_ascii=False), encoding='utf-8'); (root / '_그림').mkdir()
        o = Overlay(f'{root.name}/소수시각', f'{root.name}/없음', []); R = draw(root / '_그림', [x for x in o.tracks if x['name'] == 'layer'], '자가시험')['layer']; 결 = []
        for 비움 in (False, True):
            if 비움:
                R.cache.clear(); R.bbox = dict.fromkeys(R.bbox)
            try:
                o.그려졌나(R); 결.append('지나감')
            except SystemExit:
                결.append('멈춤')
        ok = 결 == ['지나감', '멈춤']; bad += not ok
        print(f"{'✓' if ok else '✗'} [다 칠해진 강조가 그림에 없음] 그대로 {결[0]} · 비운 그림 {결[1]}", flush=True)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print('자가시험 통과 — 심은 결함을 갈래마다 잡고, 깨끗한 짝에는 없다' if not bad else f'놓침 · 헛잡음 {bad}', flush=True)
    return 1 if bad else 0


CHECK_ONLY = ('CHECK_ONLY', '검사', 'on_item', '자가시험', 'main', 'needs', 'load_pins', 'fingerprint', 'LATE_MS', 'LINGER_MS', 'REST_MS', 'COVER_FRAC', 'CUT_FRAC', 'APPEAR',
              '손질지문', '손질그대로', '나란히')   # 출력 take에 닿지 않는 것 — 얹기 지문의 코드에서 뺀다


def main(argv):
    argv = list(argv)
    if argv == ['--자가시험']:
        sys.exit(자가시험())
    pins = []
    if '--짚기' in argv:
        i = argv.index('--짚기')
        if i + 1 >= len(argv):
            sys.exit(__doc__)
        pins = load_pins(argv[i + 1]); del argv[i:i + 2]
    again = '--다시' in argv
    argv = [a for a in argv if a != '--다시']
    if len(argv) != 2 or any(a.startswith('--') for a in argv):
        sys.exit(__doc__)
    Overlay(argv[0], argv[1], pins).build(again)


if __name__ == '__main__':
    main(sys.argv[1:])
