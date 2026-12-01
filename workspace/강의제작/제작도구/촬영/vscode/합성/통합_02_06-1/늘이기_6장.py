"""06-1 6장 늘이기 — 막연한 부탁을 보낸 take(wv06a-b1)에서 Codex는 8초 만에 일을 끝내는데, 그 일을 풀어 주는 말 wv0602는 25초다.
그래서 말이 「들여다보는 중이죠 · 영어가 섞인 글이 휙휙 지나가는데」라고 할 때 화면은 이미 일을 끝내고 한국어 답을 쓰고 있었다(2026-12-02 독립 화면 대조 wv0602).
말은 그대로 두고 화면의 차례만 말에 맞춘 take wv06a-b1r를 만든다 — 음성을 새로 사지 않는다(공통 C-6 「합본에서 화면을 손본다」).
사용(Git Bash): PYTHONUTF8=1 <py> 늘이기_6장.py   — 부를 때마다 wv06a-b1r를 지우고 같은 입력에서 같은 바이트로 다시 만든다. 촬영도구/합성.py가 이 편 폴더의 편.json 「굽기전」대로 굽기 전에 부른다.
- 하는 일: 녹화 시계 τ(ms)를 새 시계로 옮긴다. τ ≤ A는 그대로(말 wv0602의 「지금 화면에 올라오는 글이」에 맞춘 화살표 이동 · 빨간 테두리가 여기까지),
  A < τ ≤ B(Codex가 일하는 동안 — 「Working for 4s ~ 8s」, 영어 줄 「Ran Get-ChildItem …」 · 「Ran Get-Content … field_notes.md」)는 k배로 느리게(B가 D만큼 늦게 오게),
  B < τ ≤ C(일을 접고 한국어 답을 써 내려가는 동안)는 D만큼 늦게, C < τ ≤ C + D(답이 다 선 뒤 말없이 같은 화면 — 입력칸 커서만 깜박임)의 프레임은 버리고, 그 뒤는 그대로 둔다.
  그래서 take 길이 · 말 · 조작 · 강조 시각은 바뀌지 않고, 합본 길이도 그대로다. encode.py의 HOLDS(멈춰 늘리기)로는 말 없는 꼬리를 줄 수 없어(빼기 CUTS는 말 안을 받지 않는다) 프레임 시각을 옮긴다.
- 버리는 프레임은 화면이 그대로인 것만이다 — 버리는 프레임마다 그 앞에 남긴 마지막 프레임과 견주어, 입력칸 커서 자리 밖에서 다른 점이 있으면 멈춘다.
- 멈추는 때: A ~ C + D 안에 화살표 이동 · 강조 시작이나 끝 · 그림 기록 · 말이나 조작의 시작 · 끝이 있음(옮기면 말과 어긋난다), 위의 버리는 프레임이 그대로가 아님, 원래 take가 없음.
- 바꾸지 않는 것: 프레임 그림(새 take의 timing.json이 원래 take의 파일 ../wv06a-b1/frames/…을 가리킨다), 말 · 조작 · 강조 · 화살표 기록, end-state.json.
- 확인: wv06a-b1r/늘이기.json(값 · 옮긴 프레임 수 · timing.json sha256), wv06a-b1r/늘이기확인.jpg(위 = 원래, 아래 = 늘인 것 — 말의 구절마다 그 때 화면의 Codex 칸)."""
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
tt = {**t, 'frames': new}
blob = json.dumps(tt, ensure_ascii=False, indent=1).encode('utf-8')
(out / 'timing.json').write_bytes(blob)
shutil.copy2(src / 'end-state.json', out / 'end-state.json')
moved = sum(1 for f in fr if A < rel(f) <= C)
rec = {'take': TAKE, 'out': OUT, 'A_ms': A, 'B_ms': B, 'C_ms': C, 'D_ms': D, 'k': round(K, 4),
       'frames_in': len(fr), 'frames_out': len(new), 'moved': moved, 'dropped': len(dropped), 'dropped_files': dropped,
       'timing_sha256': hashlib.sha256(blob).hexdigest(),
       'why': '독립 화면 대조 wv0602 — 말이 「일하는 중」이라고 할 때 화면이 이미 답을 쓰고 있던 것을, 말은 그대로 두고 Codex가 일하는 화면을 느리게 · 답이 선 뒤 말없이 서 있던 화면을 줄여 맞춘다'}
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
print(json.dumps({k: v for k, v in rec.items() if k != 'dropped_files'}, ensure_ascii=False))
