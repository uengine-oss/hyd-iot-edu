"""06-1 6장 늘이기 — 막연한 부탁을 보낸 take(wv06a-b1)에서 Codex는 8초 만에 일을 끝내는데, 그 일을 풀어 주는 말 wv0602는 25초다.
그래서 말이 「들여다보는 중이죠 · 영어가 섞인 글이 휙휙 지나가는데」라고 할 때 화면은 이미 일을 끝내고 한국어 답을 쓰고 있었다(2026-12-02 독립 화면 대조 wv0602).
말은 그대로 두고 화면의 차례만 말에 맞춘 take wv06a-b1r를 만든다 — 음성을 새로 사지 않는다(공통 C-6 「합본에서 화면을 손본다」).
사용(Git Bash): PYTHONUTF8=1 <py> 늘이기_6장.py   — 입력(이 스크립트 · wv06a-b1 · numpy · Pillow 판 — 촬영도구/얹기.py 손질지문)이 같고 늘이기.json에 적은 쓴 파일이 그대로면
  다시 만들지 않는다. 아니면 wv06a-b1r를 지우고 같은 입력에서 같은 바이트로 다시 만든다. 촬영도구/합성.py가 이 편 폴더의 편.json 「굽기전」대로 굽기 전에 부른다.
- 하는 일: 녹화 시계 τ(ms)를 새 시계로 옮긴다. τ ≤ A는 그대로(말 wv0602의 「지금 화면에 올라오는 글이」에 맞춘 화살표 이동 · 빨간 테두리가 여기까지),
  A < τ ≤ B(Codex가 일하는 동안 — 「Working for 4s ~ 8s」, 영어 줄 「Ran Get-ChildItem …」 · 「Ran Get-Content … field_notes.md」)는 k배로 느리게(B가 D만큼 늦게 오게),
  B < τ ≤ C(일을 접고 한국어 답을 써 내려가는 동안)는 D만큼 늦게, C < τ ≤ C + D(답이 다 선 뒤 말없이 같은 화면 — 입력칸 커서만 깜박임)의 프레임은 버리고, 그 뒤는 그대로 둔다.
  그래서 take 길이 · 말 · 조작 · 강조 시각은 바뀌지 않고, 합본 길이도 그대로다. encode.py의 HOLDS(멈춰 늘리기)로는 말 없는 꼬리를 줄 수 없어(빼기 CUTS는 말 안을 받지 않는다) 프레임 시각을 옮긴다.
- 버리는 프레임은 화면이 그대로인 것만이다 — 버리는 프레임마다 그 앞에 남긴 마지막 프레임과 견주어, 입력칸 커서 자리 밖에서 다른 점이 있으면 멈춘다.
- 덮기(2026-12-02 06-1 디테일 그림 판정 3번): 늘인 뒤 wv0602 흐린 테두리(강조 기록 21534 ~ 41392ms)가 답이 다 선 뒤에도 남아 답 첫 문단 · 「설비:」를 두르고 아래 변이 「구성 요소:」 줄을
  가로질렀다. 테두리 안 답 글이 다 선 때(COVER_FROM, 새 시계)부터 테두리가 걷힌 뒤 첫 프레임(같은 답 · 같은 굴림) 앞까지, 테두리 상자 자리 BOX를 그 프레임의 같은 자리로 바꾼다.
  그 앞(답을 쓰기 시작한 약 32 ~ 35.85초)은 테두리 아래 글이 바뀌는 중이라 바꿔 끼울 화면이 없다. 화살표는 테두리를 그릴 때 테두리 오른쪽 아래 바깥(몸통이 화면 밖)으로 간 뒤 움직이지 않아
  깨끗한 프레임에도 같은 자리에 있다(덧그림.py cover는 화면 밖으로 나간 화살표를 찾지 못해 멈춰서 여기서 한다). 다시 찍을 때는 구간 wv-06b.mjs가 「Worked for」가 뜨는 때 테두리를 걷게 고친다.
- 멈추는 때: A ~ C + D 안에 화살표 이동 · 강조 시작이나 끝 · 그림 기록 · 말이나 조작의 시작 · 끝이 있음(옮기면 말과 어긋난다), 위의 버리는 프레임이 그대로가 아님, 원래 take가 없음,
  wv0602 테두리 기록이 하나가 아님, 덮는 동안 화살표가 움직임, 덮는 프레임의 테두리 안 글이 깨끗한 프레임과 CONTENT 넘게 다름(답이 아직 써지는 중).
- 바꾸지 않는 것: 덮는 프레임 밖의 프레임 그림(새 take의 timing.json이 원래 take의 파일 ../wv06a-b1/frames/…을 가리키고, 덮은 프레임만 wv06a-b1r/frames/c<시각 × 10>.jpg — JPEG 95),
  말 · 조작 · 강조 · 화살표 기록, end-state.json.
- 확인: wv06a-b1r/늘이기.json(값 · 옮긴 프레임 수 · 덮은 프레임 · timing.json sha256), wv06a-b1r/늘이기확인.jpg(위 = 원래, 아래 = 늘이고 덮은 것 — 말의 구절마다 그 때 화면의 Codex 칸)."""
import hashlib, json, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1] / '촬영도구'                    # 이 폴더 = 촬영/vscode/합성/<편>
CFG = json.loads((TOOLS / 'config.json').read_text(encoding='utf-8'))
WORK = (TOOLS / CFG['work']).resolve()
TAKE, OUT = 'wv06a-b1', 'wv06a-b1r'
A = 21600      # 늘이기 시작 — 「지금 화면에 올라오는 글이」에서 화살표가 Codex 칸으로 가 빨간 테두리를 그리기 시작한 뒤(이동 21056 ~ 21532, 테두리 21534)
B = 25050      # Codex가 일을 끝낸 때 — 「Worked for 8s」(25033) 뒤, 진행 줄이 접히기(25067) 앞
C = 33450      # 답이 다 선 때 — 마지막으로 다시 그려진 답(33333)과 답 끝 단추(33400) 뒤
D = 7000       # 일을 접는 때를 늦출 길이 — 「휙휙 지나가는데」(31.76 ~ 32.80초)에 접히고, 답은 「맨 끝에 나오는 답 하나예요」(40.26 ~ 41.12초)에 다 선다
CARET = (1360, 905, 1380, 945)   # 입력칸 커서(프레임 px) — 버리는 프레임에서 여기만 달라도 된다
COVER_FROM = 35850               # 덮기 시작(새 시계) — 테두리 안 답 글이 다 선 뒤(그 뒤 40333ms에 글자 가장자리만 미세하게 다시 그려진다)
BOX = (1336, 188, 1920, 396)     # 덮는 자리(프레임 px x0, y0, x1, y1) — 흐린 테두리 네 변과 그 안(테두리는 글 자리 둘레 6 ~ 11px 바깥)
CONTENT = 90                     # 테두리 안 글이 깨끗한 프레임과 같은지 볼 문턱(0~255) — 글자 가장자리 다시 그림은 80 아래, 새 글자는 150 넘게 다르다
K = (B - A + D) / (B - A)
PHRASES = [('지금 화면에', 20980), ('폴더에서', 25400), ('열어 보고', 26990), ('들여다보는 중이죠', 29000), ('영어가 섞인', 30520),
           ('휙휙 지나가는데', 31760), ('이건 따라 읽지', 32800), ('글이 계속 바뀌고', 35500), ('우리가 읽을 건', 37980), ('답 하나예요', 40580)]   # wv0602 낱말 시각(받아쓰기) + 큐 머리 16819ms


def fail(msg):
    sys.exit(f'늘이기 멈춤: {msg}')


def move(x):   # 녹화 시계 → 새 시계(ms). 버리는 프레임이면 None
    if x <= A:
        return x
    if x <= B:
        return A + (x - A) * K
    if x <= C:
        return x + D
    if x <= C + D:
        return None
    return x


src = WORK / TAKE
if not (src / 'timing.json').exists():
    fail(f'원래 take가 없다: {src}')
sys.path.insert(0, str(TOOLS))
from 얹기 import 손질지문, 손질그대로   # 입력이 같으면 다시 만들지 않는다 — 지문 셈은 촬영도구/얹기.py 한 곳(덧그림 · 얹기와 같은 꼴)
FP = 손질지문(__file__, [TAKE])
if 손질그대로(OUT, '늘이기.json', FP):
    print(f'늘이기 그대로: {OUT} — 입력(이 스크립트 · {TAKE})이 같고 쓴 파일이 그대로다(지문 {FP[:12]})')
    sys.exit(0)
t = json.loads((src / 'timing.json').read_text(encoding='utf-8'))
lo, hi = A, C + D
inside = lambda x: x is not None and lo < x <= hi
bad = [f"화살표 이동 {m['start']} ~ {m['end']}" for m in t['motions'] if inside(m['start']) or inside(m['end'])]
bad += [f"강조 {h['cue']} {h['shape']} {h['start']} ~ {h['end']}" for h in t.get('highlights', []) if inside(h['start']) or inside(h['end'])]
bad += [f"그림 기록 {d}" for d in t.get('drawings', []) if inside(d['time'])]
for a in t['actions']:
    for k in ('time', 'actionStart', 'commit'):
        if inside(a.get(k)):
            bad.append(f"{a['id']} {k} {a[k]}")
if bad:
    fail('옮길 자리 안에 말 · 조작 · 강조 기록이 있다 — ' + ' · '.join(bad))
fr = sorted(t['frames'], key=lambda f: f['sourceTimestamp'])
rel = lambda f: f['sourceTimestamp'] * 1000 - t['start']
gray = lambda f: np.asarray(Image.open(src / f['file']).convert('L'), np.int16)
new, dropped, last = [], [], None
for f in fr:
    x = rel(f)
    y = move(x)
    if y is None:
        d = np.abs(gray(f) - gray(last)) > 25
        d[CARET[1]:CARET[3], CARET[0]:CARET[2]] = False
        if d.sum():
            ys, xs = np.nonzero(d)
            fail(f'버리려는 프레임 {f["file"]}({x:.0f}ms)이 그 앞 남긴 프레임 {last["file"]}과 다르다 — 바뀐 점 {d.sum()}개 ({xs.min()},{ys.min()})-({xs.max()},{ys.max()})')
        dropped.append(f['file'])
        continue
    last = f
    dt = y - x
    new.append({'file': f'../{TAKE}/{f["file"]}', 'time': round(f['time'] + dt), 'sourceTimestamp': round(f['sourceTimestamp'] + dt / 1000, 6)})
if [n['sourceTimestamp'] for n in new] != sorted(n['sourceTimestamp'] for n in new):
    fail('옮긴 프레임 시각이 차례대로가 아니다')
out = WORK / OUT
if out.exists():
    shutil.rmtree(out)
out.mkdir()
# 덮기: 테두리 안 답 글이 다 선 때(COVER_FROM, 새 시계)부터 테두리가 걷힌 뒤 첫 프레임 앞까지, 테두리 상자 자리를 그 프레임의 같은 자리로 바꾼다
hl = [h for h in t['highlights'] if h['cue'] == 'wv0602']
if len(hl) != 1 or hl[0]['shape'] != 'box' or len(hl[0]['rects']) != 1:
    fail(f'wv0602 흐린 테두리 기록이 하나가 아니다: {hl}')
hl = hl[0]
if hl['end'] <= C + D:
    fail(f"테두리가 걷힌 때({hl['end']}ms)가 옮긴 자리 안이다 — 새 시계로 옮겨 견줘야 한다")
newx = lambda n: n['sourceTimestamp'] * 1000 - t['start']
clean = next((n for n in new if newx(n) >= hl['end'] + 210), None)   # 210 = 강조 지움 150ms + 여유
if clean is None:
    fail(f"테두리가 걷힌({hl['end']}ms) 뒤 프레임이 없다")
if any(m['start'] < newx(clean) and m['end'] > COVER_FROM - 100 for m in t['motions']):
    fail(f'덮는 동안({COVER_FROM} ~ {newx(clean):.0f}ms) 화살표가 움직인다 — 깨끗한 프레임의 화살표 자리가 덮는 프레임과 다르다')
S = 1920 / CFG['viewport']['width']
r = [v * S for v in hl['rects'][0]]
inner = np.zeros((1080, 1920), bool)                    # 테두리가 두른 글 자리(테두리 선 · 그 바깥 16px는 뺀다) — 여기는 깨끗한 프레임과 글이 같아야 한다
inner[int(r[1]) + 1:int(r[1] + r[3]), int(r[0]) + 1:int(r[0] + r[2])] = True
CL = np.asarray(Image.open(out.parent / clean['file'][3:]).convert('RGB')).astype(np.int16)
covered, cover_worst = [], 0
for n in new:
    x = newx(n)
    if not COVER_FROM <= x < newx(clean):
        continue
    a = np.asarray(Image.open(out.parent / n['file'][3:]).convert('RGB')).astype(np.int16)
    d = np.abs(a - CL).max(axis=2)
    cover_worst = max(cover_worst, int(d[inner].max()))
    if (d[inner] > CONTENT).any():
        ys, xs = np.nonzero((d > CONTENT) & inner)
        fail(f"{n['file']}({x:.0f}ms): 테두리 안 글이 깨끗한 프레임({newx(clean):.0f}ms)과 다르다({len(ys)}점, ({xs.min()},{ys.min()})~({xs.max()},{ys.max()})) — 답이 아직 써지는 중이다")
    o = a.copy()
    o[BOX[1]:BOX[3], BOX[0]:BOX[2]] = CL[BOX[1]:BOX[3], BOX[0]:BOX[2]]
    name = f"frames/c{round(x * 10):09d}.jpg"
    (out / 'frames').mkdir(exist_ok=True)
    Image.fromarray(o.astype(np.uint8)).save(out / name, quality=95)
    n['file'] = name
    covered.append({'file': name, 'ms': round(x), 'sha256': hashlib.sha256((out / name).read_bytes()).hexdigest()})
if not covered:
    fail(f'덮을 프레임이 없다({COVER_FROM} ~ {newx(clean):.0f}ms)')
tt = {**t, 'frames': new}
blob = json.dumps(tt, ensure_ascii=False, indent=1).encode('utf-8')
(out / 'timing.json').write_bytes(blob)
shutil.copy2(src / 'end-state.json', out / 'end-state.json')
moved = sum(1 for f in fr if A < rel(f) <= C)
rec = {'take': TAKE, 'out': OUT, 'A_ms': A, 'B_ms': B, 'C_ms': C, 'D_ms': D, 'k': round(K, 4),
       'frames_in': len(fr), 'frames_out': len(new), 'moved': moved, 'dropped': len(dropped), 'dropped_files': dropped,
       'cover': {'from_ms': COVER_FROM, 'box': BOX, 'clean': clean['file'], 'clean_ms': round(newx(clean)), 'frames': len(covered), 'inner_worst': cover_worst, 'covered': covered},
       'timing_sha256': hashlib.sha256(blob).hexdigest(), 'fingerprint': FP,
       'written': {'timing.json': hashlib.sha256(blob).hexdigest(), 'end-state.json': hashlib.sha256((out / 'end-state.json').read_bytes()).hexdigest(),
                   **{c['file']: c['sha256'] for c in covered}},
       'why': '독립 화면 대조 wv0602 — 말이 「일하는 중」이라고 할 때 화면이 이미 답을 쓰고 있던 것을, 말은 그대로 두고 Codex가 일하는 화면을 느리게 · 답이 선 뒤 말없이 서 있던 화면을 줄여 맞춘다. '
              '06-1 디테일 그림 판정 3번 — 답이 다 선 뒤에도 남던 흐린 테두리를 걷힌 뒤 프레임으로 덮는다'}
(out / '늘이기.json').write_bytes(json.dumps(rec, ensure_ascii=False, indent=1).encode('utf-8'))

# 확인 그림: 구절마다 위 = 원래 take, 아래 = 늘인 take의 그 때 Codex 칸
def shown(frames, x, base):
    pick = [f for f in frames if (f['sourceTimestamp'] * 1000 - t['start']) <= x]
    return Image.open(base / (pick[-1] if pick else frames[0])['file']).convert('RGB').crop((1340, 180, 1920, 640))
FONT = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 16)
W, H = 290, 230
sheet = Image.new('RGB', (len(PHRASES) * (W + 4), 2 * (H + 24) + 4), 'white')
dr = ImageDraw.Draw(sheet)
for i, (p, x) in enumerate(PHRASES):
    for row, (frames, base) in enumerate(((fr, src), (new, out))):
        X, Y = i * (W + 4), row * (H + 26)
        sheet.paste(shown(frames, x, base).resize((W, H)), (X, Y + 24))
        dr.text((X + 2, Y + 2), f"{'원래' if row == 0 else '늘임'} {p} {x / 1000:.1f}s", fill='black', font=FONT)
sheet.save(out / '늘이기확인.jpg', quality=85)
print(json.dumps({**{k: v for k, v in rec.items() if k not in ('dropped_files', 'cover', 'why')}, 'cover': {k: v for k, v in rec['cover'].items() if k != 'covered'}}, ensure_ascii=False))
