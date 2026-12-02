"""06-1 8장 덮기 — 11-28에 찍은 8장 take(wv08-b2)에는 그 전에 찍다 만 갖춘 부탁 대화 둘이 남아, 강사가 그 부탁을 쓰기 전부터 화면에 그 글이 보인다.
그 자리를 덮은 take wv08-b2p를 만든다(공통 C-6 「가린 자리를 바로 앞 화면의 같은 자리로 바꿔 끼우기」, 영상 V-2 「리허설이 남긴 상태」 — 2026-12-01 06-1 합성).
사용(Git Bash): PYTHONUTF8=1 <py> 덮기_8장.py   — 촬영도구/합성.py가 이 편 폴더의 편.json 「굽기전」대로 굽기 전에 부른다. 입력(이 스크립트 · wv08-b2 · wv07-b1 · wv06b-b1 ·
  화살표.py · numpy · Pillow 판 — 촬영도구/얹기.py 손질지문)이 같고 덮기.json에 적은 쓴 파일이 그대로면 다시 만들지 않고, 아니면 wv08-b2p를 지우고 같은 입력에서 같은 바이트로 다시 만든다.
- 바꾸지 않는 프레임은 새 take의 timing.json이 원래 take의 파일(../wv08-b2/frames/…)을 가리킨다. 바꾼 프레임만 wv08-b2p/frames/에 JPEG(품질 95)로 쓴다.
- 1단계(「새 대화」 화면이 뜨기 전 — 그 대화와 답이 Codex 칸에 열려 있다): 칸 R 안을 7장 끝 화면(wv07-b1 — 막연한 부탁 대화)의 같은 칸으로 바꾼다. 화살표가
  7장과 같은 자리(8장 첫 이동 전)면 7장 끝 프레임 그대로, 화살표가 떠난 뒤에는 7장 끝 프레임에서 화살표 밑을 6장 뒤 take(wv06b-b1, 같은 대화 · 같은 굴림)의
  프레임으로 채운 판 위에 그 프레임의 실제 화살표(8장 첫 화면에서 뜬 흰 몸통을 맞대 찾은 자리)만 얹는다. 단추 둘레 E에서는 8장 첫 화면과 달라진 점(테두리 · 눌림 ·
  선 화살표)만 원래 프레임에서 가져온다.
- 2단계(「새 대화」 화면 ~ 부탁을 보내 목록이 사라질 때): 새 대화 화면 위 「Tasks」 목록의 세 줄(그 대화 둘 · 「현장 메모 정리해 줘」)을 「현장 메모 정리해 줘」
  한 줄로 바꾼다 — 프레임마다 그 프레임의 셋째 줄(시각 글도 그 순간 그대로)을 첫 줄 자리로 올리고 둘째 · 셋째 줄 자리는 바탕으로 비운다. 목록 위에 걸친 화살표는 몸통을 찾아 그 점만, 보내는 순간 새 줄이 끼는 프레임은 바로 앞 덮은 목록 그대로(아래 「View all」 줄은 바탕) 둔다
- 3단계(부탁을 보내 입력칸이 빈 때 ~ 그 안 마지막 대목 밑줄이 걷힌 뒤 첫 프레임): 보낸 때 떠 있던 밑줄(wv0804 「모르는 것은 먼저 물어봐 줘」)이 빈 입력칸에 약 11초 남아
  「여기에 뭘 써야 하나」로 읽혔다(2026-12-02 06-1 디테일 그림 판정 5번). 그 밑줄 띠 자리를 밑줄이 걷힌 뒤 첫 프레임의 같은 자리로 바꾸고, 띠 둘레에 선 화살표는 몸통 점만 원래 프레임에서 둔다.
  다시 찍으면 구간 wv-08.mjs가 보내기 전에 강조를 걷으므로 같은 화면이 된다.
- 멈추는 때: 두 끝 화면이 R 밖에서 다름 · 단추 머리 줄 B에서 다름, 7장 끝과 6장 프레임이 채울 상자 둘레에서 다름, 화살표를 못 찾음, 「새 대화」 화면이 누른 때 뒤 0.4초
  안에 안 뜸, 목록 줄 자리에 글이 없거나 줄 사이가 바탕이 아님, 목록이 부탁을 보낸 때(wv0804 말 끝) 둘레 2초 안에 사라지지 않음, 보낸 때 떠 있는 강조가 밑줄 하나가 아님,
  3단계 프레임의 밑줄 띠 둘레 12px가 밑줄이 걷힌 뒤 프레임과 다름(그사이 입력칸이 바뀜 — 화살표 몸통은 뺀다).
- 확인: wv08-b2p/덮기.json(입력 · 값 · 바꾼 프레임과 sha256), wv08-b2p/덮기확인.jpg(위 = 원래, 아래 = 덮은 것 — 7장 끝 · 0초 · 이동 중 · 단추 · 누름 ·
  새 대화 · 쓰는 중 · 보낸 뒤 · 빈 입력칸 밑줄 가운데 · 화살표 떠남 · 밑줄 걷힘)."""
import hashlib, json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1] / '촬영도구'                    # 이 폴더 = 촬영/vscode/합성/<편>
sys.path.insert(0, str(TOOLS))
from 화살표 import cut_pointer, grow, locate, ptr_css   # 화살표 뜨기 · 찾기 · 기록 자리 — 덧그림.py와 같이 쓴다
CFG = json.loads((TOOLS / 'config.json').read_text(encoding='utf-8'))
WORK = (TOOLS / CFG['work']).resolve()
S = 1920 / CFG['viewport']['width']                    # CSS px → 프레임 px
TAKE, PREV, PLATE, PLATE_MS, OUT = 'wv08-b2', 'wv07-b1', 'wv06b-b1', 35000, 'wv08-b2p'
R = (1345, 70, 1915, 990)                              # Codex 칸 안(제목 줄 · 대화 · 입력칸) — 두 끝 화면이 다른 곳은 모두 이 안이어야 한다
B = (1866, 64, 1920, 100)                              # 새 대화 단추가 있는 머리 줄 — 두 끝 화면이 같아야 한다
E = (1860, 64, 1920, 142)                              # 단추 둘레(테두리 · 누를 때 바탕 · 그 옆에 선 화살표) — 8장 첫 화면과 달라진 점만 원래 프레임에서 가져온다
RING = 30                                              # 채울 상자 둘레 — 7장 끝과 6장 프레임이 여기서 같아야 바꿔 끼운 조각이 둘레와 이어진다
ROWS = [(101, 131), (131, 161), (161, 191)]            # 새 대화 화면 「Tasks」 목록의 세 줄(글 가운데 y ≈ 117 · 147 · 177, 30px 간격 — 마우스를 올렸을 때 뜨는 바탕 y 102 ~ 130까지 든다)
LX = (1340, 1915)                                      # 목록 줄의 가로 자리 — 칸 양쪽 경계선(x 1339 · 1915) 안쪽 전체(마우스 올림 바탕 x 1344 ~ 1909가 든다)

FONT = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 15)              # 확인 그림의 글씨(이 PC 전용 도구)

def fail(msg):
    sys.exit(f'덮기 멈춤: {msg}')


def take(name):
    t = json.loads((WORK / name / 'timing.json').read_text(encoding='utf-8'))
    fr = sorted(t['frames'], key=lambda f: f['sourceTimestamp'])
    return t, [(f, f['sourceTimestamp'] * 1000 - t['start']) for f in fr]


def img(name, f):
    return np.asarray(Image.open(WORK / name / f['file']).convert('RGB')).astype(np.int16)


def at(fl, ms):
    return [f for f, x in fl if x <= ms][-1] if fl[0][1] <= ms else fl[0][0]


def diff(a, b):
    return np.abs(a - b).max(axis=2) > 40


def sub(a, box):
    x0, y0, x1, y1 = box
    return a[y0:y1, x0:x1]


CORE = MASK = None   # 화살표의 흰 몸통(모양) · 붙일 자리 — 아래에서 8장 첫 화면의 실제 화살표로 뜬다(녹화마다 포인터 크기가 달라 정의로 그리지 않는다)

t8, f8 = take(TAKE)
t7, f7 = take(PREV)
t6, f6 = take(PLATE)
from 얹기 import 손질지문, 손질그대로   # 입력이 같으면 다시 만들지 않는다 — 지문 셈은 촬영도구/얹기.py 한 곳(덧그림 · 얹기와 같은 꼴)
FP = 손질지문(__file__, [TAKE, PREV, PLATE], code=('화살표.py',))
if 손질그대로(OUT, '덮기.json', FP):
    print(f'덮기 그대로: {OUT} — 입력(이 스크립트 · {TAKE} · {PREV} · {PLATE} · 화살표.py)이 같고 쓴 파일이 그대로다(지문 {FP[:12]})')
    sys.exit(0)
P7 = img(PREV, f7[-1][0])                              # 7장 끝 화면(합성이 쓰는 끝 = take 끝)
P8 = img(TAKE, at(f8, 0))                              # 8장 첫 화면
F6 = img(PLATE, at(f6, PLATE_MS))
d78 = diff(P7, P8)
inR = np.zeros_like(d78); inR[R[1]:R[3], R[0]:R[2]] = True
if (d78 & ~inR).sum():
    ys, xs = np.nonzero(d78 & ~inR); fail(f'7장 끝과 8장 첫 화면이 칸 R 밖에서 다르다({len(ys)}점, ({xs.min()},{ys.min()})~({xs.max()},{ys.max()}))')
if sub(d78, B).sum() > 30:
    fail(f'새 대화 단추 둘레 B가 7장 끝과 8장 첫 화면에서 다르다({sub(d78, B).sum()}점)')
m0 = t8['motions'][0]                                 # 8장 첫 이동: 7장과 같은 자리 → 새 대화 단추 옆
g0 = (m0['from']['x'] * S, m0['from']['y'] * S)
CORE, (ax, ay) = cut_pointer(P8, img(TAKE, at(f8, m0['end'] + 200)), g0)
CORE = np.pad(CORE, 2); ax, ay = ax - 2, ay - 2     # 붙일 자리는 몸통을 2px 넓힌다(검은 테 · 흐린 가장자리 · 소수 자리)
MASK = CORE.copy()
for _ in range(2):
    MASK = MASK | np.roll(MASK, 1, 0) | np.roll(MASK, -1, 0) | np.roll(MASK, 1, 1) | np.roll(MASK, -1, 1)
PH, PW = CORE.shape
OFF = (ax - g0[0], ay - g0[1])                         # 기록의 화살표 자리(CSS → 프레임 px)에서 몸통 왼쪽 위까지
A0, A7 = locate(P8, CORE, (ax, ay), 3), locate(P7, CORE, (ax, ay), 3)
if A0[0] > 25 or A7[0] > 25 or A0[1:] != (ax, ay) or A7[1:] != (ax, ay):
    fail(f'8장 첫 화살표와 7장 끝 화살표가 같은 자리가 아니다: 몸통 {ax},{ay} · 8장 {A0} · 7장 {A7}')
# 채움 판: 7장 끝 화면에서 화살표 밑(몸통 상자 ±4px)을 6장 뒤 take의 같은 자리로
P7c = P7.copy()
box = (ax - 4, ay - 4, ax + PW + 4, ay + PH + 4)
P7c[box[1]:box[3], box[0]:box[2]] = F6[box[1]:box[3], box[0]:box[2]]
ring = np.zeros_like(inR); ring[box[1] - RING:box[3] + RING, box[0] - RING:box[2] + RING] = True; ring[box[1]:box[3], box[0]:box[2]] = False
if (diff(P7, F6) & ring).sum():
    ys, xs = np.nonzero(diff(P7, F6) & ring); fail(f'7장 끝과 6장 프레임이 채울 상자 둘레 {RING}px에서 다르다({len(ys)}점, ({xs.min()},{ys.min()})~({xs.max()},{ys.max()})) — 같은 대화 · 같은 굴림의 프레임이 아니다')
# 「새 대화」 화면이 뜬 프레임 — 누른 때(wv0801 commit) 뒤 첫 큰 변화
click = next(a for a in t8['actions'] if a['id'] == 'wv0801')['commit']
outB = inR.copy(); outB[B[1]:B[3], B[0]:B[2]] = False
T_new = next((x for f, x in f8 if x >= click and (diff(img(TAKE, f), P8) & outB).sum() > 20000), None)
if T_new is None or not 0 <= T_new - click <= 400:
    fail(f'「새 대화」 화면이 누른 때({click}ms) 뒤 0.4초 안에 뜨지 않는다: {T_new}')
# 2단계: 프레임마다 셋째 줄(「현장 메모 정리해 줘」 — 시각 글 「14m」 · 「15m」도 그 순간 그대로)을 첫 줄 자리로 올리고 둘째 · 셋째 줄은 바탕으로 비운다
m2 = t8['motions'][2]                                 # 화살표가 단추 옆에서 입력칸으로 떠나는 이동
L0 = img(TAKE, at(f8, m2['end'] + 300))               # 화살표가 목록을 떠난 뒤의 목록 — 자리 검사와 바뀜 재기의 바탕
LY = (ROWS[0][0], ROWS[-1][1])
VIEW_ALL = (ROWS[-1][1], ROWS[-1][1] + 28)            # 보내는 순간 목록 아래에 뜨는 「View all (N)」 줄 자리
lst = lambda a: a[LY[0]:LY[1], LX[0]:LX[1]]
row3 = lambda a: a[ROWS[2][0]:ROWS[2][1], LX[0]:LX[1]]
clean3 = row3(L0)                                      # 바로 앞의 깨끗한 셋째 줄(화살표 · 마우스 올림 바탕 없음)
H1 = ROWS[0][1] - ROWS[0][0]
bg = np.median(L0[200:230, LX[0]:LX[1]].reshape(-1, 3), axis=0).astype(np.int16)
for k, (y0, y1) in enumerate(ROWS):
    if (L0[y0:y1, LX[0]:LX[1]].mean(axis=2) > 120).sum() < 50:
        fail(f'목록 {k + 1}째 줄 자리(y {y0}~{y1})에 글이 없다 — 목록 자리를 다시 잰다')
    if np.abs(L0[y0, LX[0]:LX[1]] - bg).max() > 12:
        fail(f'목록 줄 사이(y {y0})가 바탕이 아니다 — 목록 자리를 다시 잰다')
if np.abs(L0[VIEW_ALL[0]:VIEW_ALL[1], LX[0]:LX[1]] - bg).max() > 12:
    fail('목록 아래 줄 자리가 보내기 전에 바탕이 아니다 — 목록 자리를 다시 잰다')
if (diff(img(TAKE, at(f8, T_new + 100)), L0)[LY[0]:LY[1], LX[0]:E[0]]).sum():
    fail('새 대화 화면이 뜬 직후의 목록이 바탕 판과 다르다(단추 둘레 밖) — 그사이 목록이 바뀌었다')
sent = next(a for a in t8['actions'] if a['id'] == 'wv0804')
sent = sent['time'] + sent['duration']
moved = lambda f: (diff(img(TAKE, f), L0)[LY[0]:LY[1], LX[0]:E[0]]).sum()   # 바탕 판과 다른 점(단추 둘레 밖)
T_shift = next((x for f, x in f8 if x > m2['end'] and moved(f) > 50), None)          # 보내는 순간 목록에 새 줄이 끼기 시작한 때
T_gone = next((x for f, x in f8 if T_shift is not None and x >= T_shift and moved(f) > 8000), None)   # 대화 화면이 뜬 때
if T_gone is None or abs(T_gone - sent) > 2000 or T_gone - T_shift > 500:
    fail(f'목록이 부탁을 보낸 때({sent}ms) 둘레 2초 안에 사라지지 않거나, 바뀌기 시작해서 사라질 때까지 0.5초를 넘는다: {T_shift} → {T_gone}')
if any(LY[0] - 40 < m['y'] * S < LY[1] + 10 for m in t8['motions'] if m2['end'] < m['end'] and m['start'] < T_gone):
    fail('입력칸으로 간 뒤에 화살표가 다시 목록 자리로 온다 — 목록이 바뀌는 프레임에서 화살표를 붙여야 한다')
# 3단계 준비: 부탁을 보낸 때(T_gone) 떠 있던 마지막 대목 밑줄(wv0804 「모르는 것은 먼저 물어봐 줘」) — 그 띠 자리 BAND와 밑줄이 다 걷힌 뒤 첫 프레임(같은 빈 입력칸)
UL = [h for h in t8['highlights'] if h['start'] < T_gone < h['end']]
if len(UL) != 1 or UL[0]['shape'] != 'underline':
    fail(f'보낸 때({T_gone:.0f}ms)에 떠 있는 강조가 밑줄 하나가 아니다: {[(h["cue"], h["shape"], h["start"], h["end"]) for h in UL]}')
UL = UL[0]
C3f, C3x = next(((f, x) for f, x in f8 if x >= UL['end'] + 210), (None, None))   # 210 = 강조 지움 150ms + 여유(덧그림.py FADE와 같은 값)
if C3f is None:
    fail(f"밑줄이 걷힌({UL['end']}ms) 뒤 프레임이 없다")
PC3 = img(TAKE, C3f)
ref = img(TAKE, at(f8, (T_gone + UL['end']) / 2))      # 밑줄이 빈 입력칸에 선 프레임
zone = np.zeros(inR.shape, bool)                       # 밑줄이 그려질 자리(글 칸 아래 0 ~ 20px)
for r in UL['rects']:
    zone[int((r[1] + r[3]) * S) - 2:int((r[1] + r[3]) * S) + 20, int(r[0] * S) - 8:int((r[0] + r[2]) * S) + 8] = True
redm = zone & (ref[..., 0] > 150) & (ref[..., 1] < 110) & (ref[..., 2] < 110)
if redm.sum() < 300:
    fail(f'밑줄 자리에서 빨간 점을 찾지 못했다({redm.sum()}점) — 강조 기록 {UL["rects"]}')
ys, xs = np.nonzero(redm)
BAND = (int(xs.min()) - 3, int(ys.min()) - 3, int(xs.max()) + 4, int(ys.max()) + 4)   # 밑줄 띠(둥근 끝 · 흐린 가장자리까지)
RING3 = np.zeros(inR.shape, bool); RING3[BAND[1] - 12:BAND[3] + 12, BAND[0] - 12:BAND[2] + 12] = True; RING3[BAND[1]:BAND[3], BAND[0]:BAND[2]] = False

out = WORK / OUT
if out.exists():
    shutil.rmtree(out)
(out / 'frames').mkdir(parents=True)
t2 = json.loads((WORK / TAKE / 'timing.json').read_text(encoding='utf-8'))
patched, worst = [], 0.0
for f in t2['frames']:
    x = f['sourceTimestamp'] * 1000 - t8['start']
    if x >= C3x:
        f['file'] = f'../{TAKE}/' + f['file']
        continue
    a = img(TAKE, f)
    if x >= T_gone:                                    # 3단계: 빈 입력칸의 밑줄 띠를 걷힌 뒤 프레임의 같은 자리로(띠에 걸친 화살표 몸통은 원래대로)
        px, py = ptr_css(t8, x)
        g = (px * S + OFF[0], py * S + OFF[1])
        win = 90 if any(m['start'] <= x <= m['end'] + 100 for m in t8['motions']) else 30
        M = np.zeros(inR.shape, bool)
        if g[0] + PW > BAND[0] - 12 - win and g[0] < BAND[2] + 12 + win and g[1] + PH > BAND[1] - 12 - win and g[1] < BAND[3] + 12 + win:
            hit = locate(a, CORE, g, win)
            if hit[0] > 25:
                fail(f"{f['file']}({x:.0f}ms): 밑줄 둘레의 화살표를 찾지 못했다(가장 가까운 자리 {hit})")
            worst = max(worst, hit[0]); hx, hy = hit[1:]; w = min(PW, 1920 - hx)
            M[hy:hy + PH, hx:hx + w] = MASK[:, :w]
        Mc = grow(grow(M))                             # 둘레 검사에서는 화살표 가장자리 그림자(몸통 둘레 2px 밖)까지 뺀다
        if (diff(a, PC3) & RING3 & ~Mc).sum():
            ys, xs = np.nonzero(diff(a, PC3) & RING3 & ~Mc)
            fail(f"{f['file']}({x:.0f}ms): 밑줄 띠 {BAND} 둘레 12px가 밑줄이 걷힌 뒤 프레임({C3x:.0f}ms)과 다르다({len(ys)}점, ({xs.min()},{ys.min()})~({xs.max()},{ys.max()})) — 그사이 입력칸이 바뀌었다")
        o = a.copy()
        o[BAND[1]:BAND[3], BAND[0]:BAND[2]] = PC3[BAND[1]:BAND[3], BAND[0]:BAND[2]]
        o[M] = a[M]
        name = 'frames/' + Path(f['file']).name
        Image.fromarray(o.astype(np.uint8)).save(out / name, quality=95)
        f['file'] = name
        patched.append({'file': name, 'ms': round(x), 'stage': 3, **({'pointer': [int(v) for v in np.nonzero(M.any(axis=0))[0][[0, -1]]]} if M.any() else {}), 'sha256': hashlib.sha256((out / name).read_bytes()).hexdigest()})
        continue
    if x >= T_new:                                     # 2단계: 목록을 「현장 메모 정리해 줘」 한 줄로
        o, hit = a.copy(), None
        if x < T_shift:
            new = lst(a).copy()
            px, py = ptr_css(t8, x)
            g = (px * S + OFF[0], py * S + OFF[1])
            gliding = any(m['start'] <= x <= m['end'] + 100 for m in t8['motions'])
            win = 90 if gliding else 30                # 긴 이동 중에는 기록으로 어림한 자리가 수십 px 벌어진다
            if g[1] + PH > LY[0] - 4 - win and g[1] < LY[1] + 4 + win:   # 화살표가 목록 둘레에 있으면 실제 자리를 찾아, 목록에 걸치면 그 몸통 점만 원래 프레임에서
                hit = locate(a, CORE, g, win)
                if hit[0] > 25 and g[1] + PH > LY[0] - 4 and g[1] < LY[1] + 4:
                    fail(f"{f['file']}({x:.0f}ms): 목록 위 화살표를 찾지 못했다(가장 가까운 자리 {hit})")
                if hit[0] > 25 or not (hit[2] + PH > LY[0] and hit[2] < LY[1]):
                    hit = None
            # 셋째 줄을 첫 줄 자리로 — 화살표나 마우스 올림 바탕이 셋째 줄에 걸친 프레임은 바로 앞의 깨끗한 셋째 줄을 쓴다(화살표 조각이 함께 올라가지 않게)
            r3 = row3(a)
            busy = (np.abs(r3 - row3(L0)).max(axis=2) > 15)[:, :E[0] - LX[0]].sum() > 20 or (hit and hit[2] + PH > ROWS[2][0] and hit[2] < ROWS[2][1])
            if not busy:
                clean3 = r3
            new[:H1] = clean3
            new[H1:] = bg
            if hit:
                worst = max(worst, hit[0])
                M = np.zeros(a.shape[:2], bool); hx, hy = hit[1:]; w = min(PW, 1920 - hx)
                M[hy:hy + PH, hx:hx + w] = MASK[:, :w]
                lm = lst(M)
                new[lm] = lst(a)[lm]
            last = new
        else:                                          # 보내는 순간(새 줄이 끼는 프레임): 바로 앞 덮은 목록 그대로, 아래 「View all」 줄은 바탕
            new = last
            o[VIEW_ALL[0]:VIEW_ALL[1], LX[0]:LX[1]] = bg
        lst(o)[:] = new
        name = 'frames/' + Path(f['file']).name
        Image.fromarray(o.astype(np.uint8)).save(out / name, quality=95)
        f['file'] = name
        patched.append({'file': name, 'ms': round(x), 'stage': 2, **({'pointer': list(hit[1:])} if hit else {}), 'sha256': hashlib.sha256((out / name).read_bytes()).hexdigest()})
        continue
    px, py = ptr_css(t8, max(0.0, x))
    hit = locate(a, CORE, (px * S + OFF[0], py * S + OFF[1]))
    if hit[0] > 25:
        fail(f"{f['file']}({x:.0f}ms): 화살표를 찾지 못했다(가장 가까운 자리 {hit})")
    worst = max(worst, hit[0])
    o = a.copy()
    if hit[1:] == (ax, ay):                            # 화살표가 7장과 같은 자리 — 7장 끝 칸 그대로(화살표 포함)
        o[R[1]:R[3], R[0]:R[2]] = P7[R[1]:R[3], R[0]:R[2]]
    else:                                              # 채움 판 위에 이 프레임의 화살표만
        o[R[1]:R[3], R[0]:R[2]] = P7c[R[1]:R[3], R[0]:R[2]]
        hx, hy = hit[1:]
        w = min(PW, 1920 - hx)
        reg, src, mk = o[hy:hy + PH, hx:hx + w], a[hy:hy + PH, hx:hx + w], MASK[:, :w]
        reg[mk] = src[mk]
    dyn = grow(sub(diff(a, P8), E))                    # 8장 첫 화면(이 둘레에 화살표 없음)과 달라진 점 = 테두리 · 눌림 · 화살표
    sub(o, E)[dyn] = sub(a, E)[dyn]
    name = 'frames/' + Path(f['file']).name
    Image.fromarray(o.astype(np.uint8)).save(out / name, quality=95)
    f['file'] = name
    patched.append({'file': name, 'ms': round(x), 'stage': 1, 'pointer': list(hit[1:]), 'sha256': hashlib.sha256((out / name).read_bytes()).hexdigest()})
blob = json.dumps(t2, ensure_ascii=False, indent=1).encode('utf-8')
(out / 'timing.json').write_bytes(blob)
shutil.copy2(WORK / TAKE / 'end-state.json', out / 'end-state.json')
(out / '덮기.json').write_bytes(json.dumps({
    'fingerprint': FP, 'written': {'timing.json': hashlib.sha256(blob).hexdigest(), 'end-state.json': hashlib.sha256((out / 'end-state.json').read_bytes()).hexdigest(),
                                   **{p['file']: p['sha256'] for p in patched}},
    'take': TAKE, 'prev_end': f"{PREV}/{f7[-1][0]['file']}", 'plate': f"{PLATE}/{at(f6, PLATE_MS)['file']}", 'R': R, 'B': B, 'E': E, 'pointer_at_start': [ax, ay],
    'click_ms': click, 'new_chat_ms': round(T_new), 'list_plate': f"{TAKE}/{at(f8, m2['end'] + 300)['file']}", 'list_rows': ROWS, 'list_shift_ms': round(T_shift), 'list_gone_ms': round(T_gone),
    'underline': {'cue': UL['cue'], 'start': UL['start'], 'end': UL['end'], 'band': BAND, 'clean': f"{TAKE}/{C3f['file']}", 'clean_ms': round(C3x)}, 'patched': patched, 'locate_worst': round(worst, 1),
    'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, ensure_ascii=False, indent=1).encode('utf-8'))
# 확인 그림: 위 = 원래, 아래 = 덮은 것(오른쪽 칸만 — x 1280부터)
t3 = json.loads((out / 'timing.json').read_text(encoding='utf-8'))
fl3 = sorted([(f, f['sourceTimestamp'] * 1000 - t8['start']) for f in t3['frames']], key=lambda k: k[1])
m3 = next(m for m in t8['motions'] if m['start'] > T_gone)   # 보낸 뒤 화살표가 입력칸을 떠나는 이동
picks = [('7장 끝', None), ('0초', 0), ('2초', 2000), ('이동 중', 3850), ('이동 끝', 4150), ('단추', 5000), ('누름', click + 10), ('새 대화', T_new), ('화살표 떠남', m2['start'] + 250), ('쓰는 중', 60000), ('새 줄 끼는 중', T_shift), ('보낸 뒤', T_gone),
         ('빈 칸 밑줄 가운데', (T_gone + UL['end']) / 2), ('3단계 화살표 떠남', (m3['start'] + m3['end']) / 2), ('밑줄 걷힘 중', UL['end'] + 100), ('밑줄 걷힌 뒤', C3x)]
cols = []
for label, ms in picks:
    top = P7 if ms is None else img(TAKE, at(f8, ms))
    bot = P7 if ms is None else np.asarray(Image.open(out / at(fl3, ms)['file']).convert('RGB')).astype(np.int16)
    c = Image.new('RGB', (320, 2 * 450 + 30), 'white')
    ImageDraw.Draw(c).text((6, 4), f'{label} {"" if ms is None else str(round(ms)) + "ms"}', fill='black', font=FONT)
    c.paste(Image.fromarray(top[:, 1280:].astype(np.uint8)).resize((320, 450)), (0, 24))
    c.paste(Image.fromarray(bot[:, 1280:].astype(np.uint8)).resize((320, 450)), (0, 480))
    cols.append(c)
sheet = Image.new('RGB', (len(cols) * 330, cols[0].height), 'white')
for i, c in enumerate(cols):
    sheet.paste(c, (i * 330, 0))
sheet.save(out / '덮기확인.jpg', quality=85)
print(f'덮기 끝: {OUT} — 바꾼 프레임 {len(patched)}개(1단계 칸 0 ~ {T_new:.0f}ms · 누름 {click}ms, 2단계 목록 {T_new:.0f} ~ {T_gone:.0f}ms, '
      f'3단계 빈 입력칸 밑줄 {T_gone:.0f} ~ {C3x:.0f}ms {sum(p["stage"] == 3 for p in patched)}장), 화살표 맞춤 가장 큰 차 {worst:.1f}, 확인 그림 {OUT}/덮기확인.jpg')
