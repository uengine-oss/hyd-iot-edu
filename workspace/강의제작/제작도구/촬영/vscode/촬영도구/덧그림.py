"""덧그림 — 이미 찍은 웹 VS Code take에서 녹화 때 그린 그림 층(펜 그림 · 글상자 · 강조)을 지우고 바른 그림을 얹은 새 take를 만든다. 다시 찍지 않는다(공통 C-6 「합본에서 화면을 손본다」).
take에는 원본 프레임과 그림 기록(timing.json drawings — 큐 · 시각 · 펜 정의 id · op · ids)이 남아 있으므로, 옛 그림이 떠 있던 자리를 그 앞 화면으로 덮고 같은 op를 같은 시각에 새 정의로 다시 그린다.
사용(Git Bash, 이 폴더에서): PYTHONUTF8=1 <py> 덧그림.py <덧그림.json> [--다시]
  합성.py는 편 폴더에 덧그림.json이 있으면 굽기전 손질 다음, 굽기 전에 부른다. takes.txt에는 out 이름을 쓴다.
  입력(덧그림.json의 그 칸 · 원래 take의 timing.json과 프레임 바이트 · 이 도구와 그리는 쪽 파일 · 그리는 브라우저 판 · 정의 모듈)이 그대로면 out을 다시 만들지 않고, --다시면 지우고 다시 만든다. 같은 입력에서 늘 같은 바이트가 나온다.
덧그림.json = [{take, out, why, fixes: [fix, …], look?: [ms, …]}] — out은 config.json work 아래 새 take 이름(원래 take는 남긴다), look은 확인 그림에 더 넣을 시각.
  시각은 모두 그 take의 녹화 시계 ms다(timing.json의 drawings · highlights · motions와 같은 시계 — 프레임은 sourceTimestamp × 1000 − start, encode.py와 같은 셈). 좌표는 프레임 px(1920×1080)다.
fix(하나의 꼴 {kind, …}, 적은 차례대로 한다 — 앞 fix가 고친 프레임의 같은 자리를 또 고치면 멈춘다):
  pen   {kind: 'pen', def: '<segs/ 모듈>#<정의 이름>', old?: [x0, y0, x1, y1]} — 그 take에서 정의 id가 같은 펜 그림의 op(draw · show · ring · trace · unmark · erase · hide)를 모두 새 정의로 같은 시각에 다시 놓는다.
        그림이 떠 있는 동안(첫 op 앞 프레임 ~ hide 뒤 걷힘이 끝난 프레임) 덮는 자리 R을 첫 op 바로 앞 프레임(깨끗한 프레임)으로 덮고 새 그림을 얹는다. 녹화 기록의 ids가 새 정의에 다 있어야 한다
        (없으면 그리기 전에 멈춘다 — 기록을 그대로 다시 놓을 수 있게 정의를 짠다). ring의 keep은 기록에 없어 녹화 기본값(앞 고리를 지움)으로 놓는다.
        녹화를 시작하기 전에 띄운 그림(기록 시각이 녹화 시계 밖 — 06-2 · 07 길잡이)과 take 끝까지 걷히지 않는 그림은 이 take 안에 깨끗한 프레임 · 걷힌 뒤 프레임이 없어 멈춘다.
  note  {kind: 'note', from, to, notes: [{lines, title?, at?} | null, …], still?: true, old?} — [from, to) 안의 글상자 op(띄우기 · 걷기 — 한 번 띄워 걷기까지)를 차례대로 notes로 다시 놓는다
        (null = 걷기, 줄 수가 기록과 다르면 멈춘다 — 기록에는 줄 수만 있다). still이면 이미 떠 있는 글상자를 바꿀 때 상자를 지웠다 서서히 다시 띄우지 않고 바로 바꾼다(줄을 더할 때마다 깜빡이던 것).
  cover {kind: 'cover', from, to, box: [x0, y0, x1, y1], clean: ms, over?: {pen: '<모듈>#<이름>', ids: […]} | {mark: {shape, rects: [[x, y, w, h], …]}}} — [from, to) 동안 box를
        clean 시각의 프레임 같은 자리로 덮는다(엉킨 테두리 · 남은 밑줄 · 툴팁 · 번쩍임). over를 주면 from에 그 펜 그림 일부(show)나 강조 하나(draw.mjs mark — band · underline · circle · box)를 얹는다.
  still {kind: 'still', from, to, src: ms} — [from, to)의 프레임을 src 시각의 프레임 한 장으로 바꾼다(0.1~0.3초 깜빡임). 1초를 넘거나 그 앞뒤로 화살표가 움직이면 멈춘다.
그리기: 덧그림.mjs가 녹화 브라우저와 같은 띄우기 값 · 화면 값(config.json viewport — innerWidth 1844 · 배율 1.2497, 실제 픽셀 2304×1296)으로 draw.mjs를 불러 그린다. 판이 서서히 나타나고
  한 획씩 그어지는 움직임까지 녹화와 같은 차례 · 시간으로 찍히고, 그 그림을 2304×1296 판에서 1920×1080으로 줄여(Hamming) 얹는다. 옛 정의로 다시 그려 녹화 프레임과 견준 차는 다 그린 모습에서
  평균 0.4(0~255, JPEG 85로 맞춘 뒤 — r1201-wv01b 45 · 61.9 · 66초)였고, op의 기록 시각과 화면에 나타난 때의 차는 20~30ms라(한 프레임보다 짧다) 기록 시각에 그대로 놓는다.
  녹화 프레임은 화면이 바뀔 때만 찍혀 있으므로, 새 그림이 움직이는 동안은 1/30초마다 프레임을 끼워 넣는다(encode.py는 프레임마다 그 sourceTimestamp부터 다음 프레임까지 보인다).
덮는 자리 R: 옛 그림 자리(op마다 그 op 바로 앞 프레임과 그 op가 다 그려진 뒤 프레임 — 첫 op는 깨끗한 프레임, hide는 걷힌 뒤 프레임 — 이 다른 점을 16px 칸으로 이은 덩어리 가운데
  새 그림의 판 · 상자 자리에 칸이 든 것의 둘레, 판 그림자 끝까지 —
  옛 그림이 새 그림과 떨어진 자리였으면 old로 준다)와 새 그림이 닿는 자리를 합친 둘레. cover는 box 그대로다. 걷을 때(hide) 그 밖에서 함께 바뀐 자리는
  덧그림.json checks의 hide_elsewhere에 남긴다 — 옛 그림이 판 밖에 그린 것이 있었다면 거기 보인다.
안전 검사(하나라도 걸리면 그 take를 만들지 않고 자리 · 수를 대며 멈춘다):
  - R이 그동안 가만히 있었는지: 깨끗한 프레임과 걷힌 뒤 프레임(cover는 to에 떠 있는 프레임)을 R에서 견줘 한 점이라도 8 넘게 다르면 멈춘다(화살표가 있는 자리는 뺀다).
    JPEG은 바뀌지 않은 칸을 같은 바이트로 내므로 바뀌지 않았으면 차가 0이다.
  - 덮는 동안 R에 강조(highlights)가 새로 그려지거나 걷히면, 또는 글상자가 바뀌면(note로 다시 놓는 것이 아니면) 멈춘다 — 덮으면 그것도 지워지거나 남기 때문이다(cover가 걷으려는 강조처럼
    from 앞에 그려진 것은 덮는 것이 뜻이다).
  - 화살표: 덮는 동안 화살표가 R에 들어오면(motions로 본 자리) 프레임마다 실제 화살표를 찾아(화살표.py match — 덧그림.mjs가 같은 화면 값으로 그린 화살표 그림과 견줌) 그 점만 원래 프레임에서
    다시 얹는다. 찾지 못하면 멈춘다. 깨끗한 프레임에 있던 화살표가 그동안 떠나면 판의 그 자리는 걷힌 뒤 프레임으로 채운다(둘레가 같을 때만). 이동 기록이 없는 take는 화살표가 처음 자리에
    그대로이므로, 새 그림이 닿는 자리에서 찾아 새 그림 위로 다시 얹는다(그 밖이면 덮는 판에 이미 그대로 있다).
  - 새 그림의 op가 앞 op를 다 그리기 전에 오면(새 정의가 더 오래 그림) 덧그림.mjs가 멈춘다.
나오는 것(out 폴더): timing.json(바꾸지 않은 프레임은 원래 파일 ../<take>/frames/…을 가리키고, 바꾸거나 끼운 프레임만 frames/g<시각 × 10>.jpg — JPEG 95, 같은 그림은 한 파일), end-state.json(원래 그대로),
  덧그림.json(입력 · 입력 지문 · 검사 값 · 바꾼 · 끼운 프레임 수 · 쓴 파일 sha256), 덧그림확인.jpg(고친 것마다 위 = 원래, 아래 = 고친 것 — pen · note는 나타남 · 다 그림 · 고리 · 걷힘 직후 · 걷힌 뒤,
  cover · still은 앞 · 처음 · 가운데 · 끝 · 뒤, 그리고 look). 그리는 중간 파일(_그림/)은 다 쓰고 지운다."""
import hashlib, io, json, math, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
from common import WORK
from 화살표 import gliding, grow, match, ptr_css

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / 'config.json').read_text(encoding='utf-8'))
VW = CFG['viewport']
S = 1920 / VW['width']                                      # 기록의 CSS px → 프레임 px(encode.py VIEW_W와 같은 셈)
CANVAS = (math.ceil(VW['width'] * VW['deviceScaleFactor']), math.ceil(VW['height'] * VW['deviceScaleFactor']))   # 녹화 실제 픽셀 2304×1296 — 프레임은 이것을 줄인 것
FULL = (0, 0, 1920, 1080)
NOISE = 8                                                   # 같은 화면인지 견줄 때 한 점의 차 문턱(0~255)
BLOCK = 16                                                  # 옛 그림 자리를 잴 때 칸 크기(JPEG이 같은 바이트로 내는 단위)
LEAD = 20                                                   # 깨끗한 프레임 = 첫 op보다 이만큼 앞에 떠 있던 프레임(op 기록은 그림이 시작된 뒤 찍힌다)
FADE = 210                                                  # hide · 걷기 · 강조 지움의 서서히 사라짐(draw.mjs 200 · 150ms) + 여유
PTR_ERR = 40                                                # 화살표 찾기에서 받는 RGB 차의 평균(0~255)
PTR_AT = (100, 100)                                         # 화살표 그림을 그리는 자리(CSS px) — 기록 자리에서 그림 왼쪽 위까지의 차를 재는 기준
STILL_MAX = 1000
CELL = (640, 380)                                           # 확인 그림 한 칸(원래 · 고친 것 한 장씩)의 최대 크기
FONT = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 15)              # 확인 그림의 글씨(이 PC 전용 도구)
TOOL_FILES = [HERE / f for f in ('덧그림.py', '덧그림.mjs', 'draw.mjs', '화살표.py', 'ui.mjs', 'config.json')]
_PW = HERE.parent.parent / '포털' / '촬영도구'                # 그리는 브라우저 판(Playwright가 받은 Chromium)도 입력이다 — 판이 바뀌면 그림이 조금 달라진다
_PW = (_PW / json.loads((_PW / 'config.json').read_text(encoding='utf-8'))['pc' if sys.platform == 'win32' else 'cloud']['playwright']).resolve()
TOOL_FILES += [_PW / 'package.json', _PW.parent / 'playwright-core' / 'browsers.json']
PEN_OPS = ('draw', 'show', 'ring', 'trace', 'unmark', 'erase', 'hide')


def fail(msg):
    sys.exit(f'덧그림 멈춤: {msg}')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def hit(a, b):                                              # 두 상자 (x0, y0, x1, y1)가 겹치는가
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def union(a, b):
    return b if a is None else a if b is None else (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def clip(r, pad=0):
    return (max(0, int(r[0]) - pad), max(0, int(r[1]) - pad), min(1920, int(math.ceil(r[2])) + pad), min(1080, int(math.ceil(r[3])) + pad))


class Take:
    """원래 take — 프레임은 (기록, 시각 ms, 파일 절대 경로)로 시각 차례."""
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

    def first_ge(self, ms):
        i = int(np.searchsorted(self.xs, ms, side='left'))
        return self.frames[i] if i < len(self.frames) else None

    def img(self, path):
        if path not in self.cache:
            if len(self.cache) > 48:
                self.cache.clear()
            if not path.is_file():
                fail(f'{self.name}: 프레임 파일이 없다 {path}')
            self.cache[path] = np.asarray(Image.open(path).convert('RGB')).astype(np.int16)
        return self.cache[path]


def changed(a, b, box, keep_out=()):                       # box 안에서 NOISE 넘게 다른 점 — keep_out(상자들)은 뺀다 → (수, 그 둘레)
    x0, y0, x1, y1 = box
    d = np.abs(a[y0:y1, x0:x1] - b[y0:y1, x0:x1]).max(axis=2) > NOISE
    for k in keep_out:
        d[max(0, k[1] - y0):max(0, k[3] - y0), max(0, k[0] - x0):max(0, k[2] - x0)] = False
    ys, xs = np.nonzero(d)
    return len(ys), ((int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max()) + 1, int(y0 + ys.max()) + 1) if len(ys) else None)


def blobs(a, clean):
    """a가 clean과 다른 점을 16px 칸으로 모아 네 이웃으로 이은 덩어리들 → [(다른 점의 둘레(점 단위), 칸들의 프레임 px 상자 목록)]."""
    d = np.abs(a - clean).max(axis=2) > 0
    gh, gw = math.ceil(1080 / BLOCK), math.ceil(1920 / BLOCK)
    g = np.zeros((gh, gw), bool)
    ys, xs = np.nonzero(d)
    g[ys // BLOCK, xs // BLOCK] = True
    seen, out = np.zeros_like(g), []
    for sy, sx in zip(*np.nonzero(g)):
        if seen[sy, sx]:
            continue
        stack, cy, cx = [(sy, sx)], [], []
        seen[sy, sx] = True
        while stack:
            y, x = stack.pop(); cy.append(y); cx.append(x)
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < gh and 0 <= nx < gw and g[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; stack.append((ny, nx))
        x0, y0, x1, y1 = int(min(cx)) * BLOCK, int(min(cy)) * BLOCK, (int(max(cx)) + 1) * BLOCK, (int(max(cy)) + 1) * BLOCK
        cg = np.zeros(((y1 - y0) // BLOCK, (x1 - x0) // BLOCK), bool)
        cg[np.array(cy) - y0 // BLOCK, np.array(cx) - x0 // BLOCK] = True
        sub = d[y0:y1, x0:x1]
        m = sub & np.kron(cg, np.ones((BLOCK, BLOCK), bool))[:sub.shape[0], :sub.shape[1]]   # 이 덩어리 칸 안의 다른 점만
        py, px = np.nonzero(m)
        out.append(((x0 + int(px.min()), y0 + int(py.min()), x0 + int(px.max()) + 1, y0 + int(py.max()) + 1),
                    [(x * BLOCK, y * BLOCK, (x + 1) * BLOCK, (y + 1) * BLOCK) for y, x in zip(cy, cx)]))
    return out


def def_info(ref):                                          # 펜 그림 정의의 id와 칸 id들 — 덧그림.mjs가 모듈을 불러 알려 준다
    file = ref.split('#')[0]
    p = Path(file) if Path(file).is_absolute() else HERE / 'segs' / file
    if '#' not in ref or not p.is_file():
        fail(f"정의는 '<segs/ 모듈>#<정의 이름>'이다 — 모듈 {p}가 없거나 #이 없다: {ref}")
    r = subprocess.run(['node', str(HERE / '덧그림.mjs'), '--정의', ref], cwd=HERE, capture_output=True, text=True, encoding='utf-8')
    info = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else None
    if not info:
        fail(f'정의를 읽지 못했다: {ref} {r.stderr[-400:]}')
    return {**info, 'path': p}


class Render:
    """덧그림.mjs로 그린 그림 한 갈래(track) — 시각마다 1920×1080 RGBA(float)를 돌려준다."""
    def __init__(self, root, name):
        m = json.loads((root / f'{name}.json').read_text(encoding='utf-8'))
        self.root, self.samples, self.durs = root, m['samples'], m['durs']
        self.ts = [s['t'] for s in self.samples]
        self.cache, self.box, self.core = {}, None, None
        k = 1920 / CANVAS[0]
        for s in self.samples:                              # 그림이 닿는 자리(모든 시각의 합 — 실제 픽셀의 투명하지 않은 둘레를 프레임 px로, 줄일 때 번지는 2px까지)와 반 넘게 가리는 자리(판 · 상자)
            al = Image.open(root / s['file']).getchannel('A')
            b, c = al.getbbox(), al.point(lambda v: 255 if v >= 128 else 0).getbbox()
            if b:
                self.box = union(self.box, clip((b[0] * k - 2, b[1] * k - 2, b[2] * k + 2, b[3] * k + 2)))
            if c:
                self.core = union(self.core, clip((c[0] * k, c[1] * k, c[2] * k, c[3] * k)))

    def load(self, file):
        if file not in self.cache:
            if len(self.cache) > 24:
                self.cache.clear()
            im = Image.open(self.root / file).convert('RGBA')
            c = Image.new('RGBA', CANVAS, (0, 0, 0, 0)); c.paste(im, (0, 0))   # 스크린샷은 2303 폭으로 온다 — 녹화처럼 2304 판에 두고 줄여야 자리가 맞는다
            self.cache[file] = np.asarray(c.resize((1920, 1080), Image.HAMMING)).astype(np.float32)
        return self.cache[file]

    def at(self, ms):                                       # ms에 떠 있는 그림 파일(첫 op 앞이면 None)
        i = int(np.searchsorted(self.ts, ms, side='right')) - 1
        return None if i < 0 else self.samples[i]['file']


class Build:
    def __init__(self, entry):
        for k in ('take', 'out', 'fixes'):
            if k not in entry:
                fail(f"덧그림.json 칸에 {k}가 없다: {json.dumps(entry, ensure_ascii=False)[:200]}")
        if entry['out'] == entry['take']:
            fail(f"{entry['take']}: out이 원래 take와 같은 이름이다 — 원래 take는 남긴다")
        self.e, self.src, self.out = entry, Take(entry['take']), WORK / entry['out']
        self.v = [{'x': x, 'base': p, 'layers': [], 'orig': f} for f, x, p in self.src.frames]   # 고칠 프레임 목록(시각 차례) — fix가 끼우고 층을 얹는다
        self.plates, self.tracks, self.tasks, self.defs, self.checks, self.looks = {}, [], [], {}, [], []
        self.ptr = None

    def where(self, what):
        return f"{self.e['take']} {what}"

    # ── 계획: 그리기 전에 입력을 모두 본다 ──
    def plan(self):
        t = self.src.t
        self.tracks = [{'name': 'pointer', 'kind': 'pointer', 'at': list(PTR_AT)}]
        near = lambda a, b: [round(x, 1) for x in self.src.xs if a < x < b]
        for n, fx in enumerate(self.e['fixes']):
            k = fx.get('kind')
            if k == 'pen':
                info = self.defs.setdefault(fx.get('def', ''), def_info(fx.get('def', '')))
                ops = sorted([d for d in t['drawings'] if d.get('pen') == info['id']], key=lambda d: d['time'])
                if any(d['time'] > t['duration'] for d in ops):
                    fail(self.where(f"pen 「{info['id']}」: 녹화를 시작하기 전에 띄운 그림이다(기록 시각 {[d['time'] for d in ops if d['time'] > t['duration']]} — 녹화 시계 밖) — "
                                    f"이 take 안에 그림 앞의 깨끗한 프레임이 없어 다시 놓을 수 없다(cover로 그 자리만 덮거나, 앞 take의 끝 화면을 clean으로 주는 길을 더해야 한다)"))
                if not ops:
                    fail(self.where(f"pen: 그림 기록에 펜 그림 「{info['id']}」이 없다(timing.json drawings)"))
                life = []
                for d in ops:
                    if d['op'] not in PEN_OPS:
                        fail(self.where(f"pen 「{info['id']}」 {d['time']}ms: 모르는 op {d['op']}"))
                    miss = [i for i in (d.get('ids') or []) if i not in info['ids']]
                    if miss:
                        fail(self.where(f"pen 「{info['id']}」 {d['time']}ms {d['op']} {d.get('ids')}: 새 정의({fx['def']})에 없는 칸 {miss} — 기록을 그대로 다시 놓을 수 있게 정의를 짠다"))
                    life.append({'t': d['time'], 'op': d['op'], 'ids': d.get('ids')})
                    if d['op'] == 'hide':
                        self.add_life(f"pen「{info['id']}」@{life[0]['t']}", 'pen', life, near, fx); life = []
                if life:
                    fail(self.where(f"pen 「{info['id']}」: {life[0]['t']}ms부터 그린 그림이 take 끝까지 걷히지 않는다 — 걷힌 뒤 화면이 없어 덮는 자리를 견줄 수 없다"))
            elif k == 'note':
                for f in ('from', 'to', 'notes'):
                    if f not in fx:
                        fail(self.where(f'note: {f}가 없다'))
                ops = sorted([d for d in t['drawings'] if 'note' in d and fx['from'] <= d['time'] < fx['to']], key=lambda d: d['time'])
                rec = [d['note'] for d in ops]
                if len(ops) != len(fx['notes']) or not ops or rec[-1] != 0 or 0 in rec[:-1]:
                    fail(self.where(f"note [{fx['from']}, {fx['to']}): 글상자 하나를 띄워 걷기까지의 기록과 notes가 하나씩 맞아야 한다 — 기록 {rec}, notes {len(fx['notes'])}개"))
                life = []
                for i, (d, nt) in enumerate(zip(ops, fx['notes'])):
                    if (nt is None) != (d['note'] == 0) or (nt is not None and len(nt.get('lines') or []) != d['note']):
                        fail(self.where(f"note {d['time']}ms: 기록은 {d['note']}줄인데 notes[{i}]는 {nt}"))
                    life.append({'t': d['time'], **({'lines': nt['lines'], 'title': nt.get('title'), 'at': nt.get('at')} if nt else {}),
                                 **({'still': True} if fx.get('still') and nt and i > 0 else {})})
                self.add_life(f"note@{life[0]['t']}", 'note', life, near, fx)
            elif k == 'cover':
                for f in ('from', 'to', 'box', 'clean'):
                    if f not in fx:
                        fail(self.where(f'cover: {f}가 없다'))
                if not fx['from'] < fx['to']:
                    fail(self.where(f"cover: from < to여야 한다({fx['from']}, {fx['to']})"))
                name, o = None, fx.get('over')
                if o:
                    name = f'c{len(self.tracks)}'
                    if 'pen' in o:
                        info = self.defs.setdefault(o['pen'], def_info(o['pen']))
                        miss = [i for i in (o.get('ids') or []) if i not in info['ids']]
                        if miss or not o.get('ids'):
                            fail(self.where(f"cover over: ids가 없거나 정의에 없다 {miss}"))
                        self.tracks.append({'name': name, 'kind': 'pen', 'def': o['pen'], 'ops': [{'t': fx['from'], 'op': 'show', 'ids': o['ids']}], 'frames': near(fx['from'], fx['to'])})
                    elif 'mark' in o:
                        self.tracks.append({'name': name, 'kind': 'mark', 'ops': [{'t': fx['from'], **o['mark']}], 'frames': near(fx['from'], fx['to'])})
                    else:
                        fail(self.where(f'cover over: pen 또는 mark를 준다: {o}'))
                self.tasks.append(('cover', fx, name))
            elif k == 'still':
                for f in ('from', 'to', 'src'):
                    if f not in fx:
                        fail(self.where(f'still: {f}가 없다'))
                self.tasks.append(('still', fx, None))
            else:
                fail(self.where(f'모르는 fix 종류 {k} — pen · note · cover · still'))

    def add_life(self, what, kind, ops, near, fx):
        name = f'g{len(self.tracks)}'
        tr = {'name': name, 'kind': kind, 'ops': ops, 'frames': near(ops[0]['t'] - 4 * LEAD, ops[-1]['t'] + FADE + 300)}
        if kind == 'pen':
            tr['def'] = fx['def']
        self.tracks.append(tr)
        self.tasks.append(('life', {**fx, '_what': what, '_ops': ops}, name))

    # ── 프레임 목록 ──
    def shown(self, ms):
        return self.v[max(0, int(np.searchsorted([q['x'] for q in self.v], ms, side='right')) - 1)]

    def ensure(self, ms):                                   # ms에 프레임이 없으면 그때 떠 있는 프레임을 베껴 끼운다(앞 fix의 층까지)
        xs = [q['x'] for q in self.v]
        i = int(np.searchsorted(xs, ms))
        for j in (i - 1, i):
            if 0 <= j < len(xs) and abs(xs[j] - ms) < 0.05:
                return self.v[j]
        src = self.shown(ms)
        q = {'x': float(ms), 'base': src['base'], 'layers': list(src['layers']), 'orig': None}
        self.v.insert(i, q)
        return q

    def guard(self, frames, box, what):                     # 앞 fix가 같은 프레임의 같은 자리를 고쳤으면 멈춘다
        for q in frames:
            for L in q['layers']:
                if L[0] == 'still' or (L[0] == 'plate' and hit(L[1], box)):
                    fail(self.where(f"{what}: {q['x']:.0f}ms 프레임의 {box} 자리를 앞 fix가 이미 고쳤다 — 겹치는 fix는 하나로 합친다"))

    def others(self, what, a, b, R, kind):                  # 덮는 동안 R에 강조가 새로 그려지거나 걷히고, 글상자가 바뀌면 멈춘다
        t = self.src.t
        for h in t.get('highlights', []):
            if h.get('start') is None:
                continue
            end = h['end'] if h.get('end') is not None else t['duration']
            boxes = [(r[0] * S - 12, r[1] * S - 12, (r[0] + r[2]) * S + 12, (r[1] + r[3]) * S + 12) for r in h.get('rects') or []]
            if not any(hit(bx, R) for bx in boxes):
                continue
            starts, ends = a < h['start'] < b, a < end + FADE and end < b
            if starts or (ends and kind != 'cover'):
                fail(self.where(f"{what}: 덮는 동안({a:.0f} ~ {b:.0f}ms) 그 자리 {R}에 강조({h.get('cue')} {h.get('shape')} {h['start']} ~ {end}ms)가 {'그려진다' if starts else '걷힌다'} — 덮으면 그 강조가 지워지거나 남는다"))
        if kind != 'note':
            for d in t['drawings']:
                if 'note' in d and a < d['time'] < b:
                    fail(self.where(f"{what}: 덮는 동안 글상자가 바뀐다({d['time']}ms, {d['note']}줄) — 그 글상자도 note로 함께 다시 놓는다"))

    # ── 화살표 ──
    def pointer(self, r):
        a = r.load(r.samples[0]['file'])
        ys, xs = np.nonzero(a[..., 3] > 0)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        t = a[y0:y1, x0:x1]
        self.ptr = {'rgb': t[..., :3], 'msk': t[..., 3] >= 0.9 * 255, 'paste': grow(t[..., 3] > 0),
                    'off': (float(x0) - PTR_AT[0] * S, float(y0) - PTR_AT[1] * S)}

    def guess(self, ms):                                    # 이동 기록으로 본 화살표 그림 왼쪽 위(프레임 px)
        p = ptr_css(self.src.t, ms)
        return (p[0] * S + self.ptr['off'][0], p[1] * S + self.ptr['off'][1])

    def near_R(self, g, win, R):
        h, w = self.ptr['msk'].shape
        return hit((g[0] - win, g[1] - win, g[0] + w + win, g[1] + h + win), R)

    def find(self, img, g, win, what):
        h, w = self.ptr['msk'].shape
        e, x, y = match(img, self.ptr['rgb'], self.ptr['msk'], (g[0] - win, g[1] - win, g[0] + win, g[1] + win))
        if e > PTR_ERR:
            fail(self.where(f"{what}: 화살표를 찾지 못했다(기록 자리 ({g[0]:.0f}, {g[1]:.0f}) ±{win} 안 가장 가까운 자리 ({x}, {y}) 차 {e:.1f} > {PTR_ERR})"))
        return (x, y, x + w, y + h), e

    def ptr_at(self, frame, R, what):                       # 원래 프레임 하나에서 R 둘레의 화살표 자리(없으면 None) — 이동 기록이 있는 take만
        if not self.src.t['motions']:
            return None
        g = self.guess(frame[1])
        win = 90 if gliding(self.src.t, frame[1]) else 30
        return self.find(self.src.img(frame[2]), g, win, what)[0] if self.near_R(g, win, R) else None

    def ptr_layers(self, frames, R, key, clean, after, over_of, what):
        """덮는 동안(frames) 화살표가 R에 들어오는 프레임마다 화살표를 다시 얹는 층을 정한다. 깨끗한 프레임의 화살표가 떠나면 판의 그 자리를 걷힌 뒤 프레임으로 채운다."""
        P, hits, worst = self.ptr, {}, 0.0
        h, w = P['msk'].shape
        if self.src.t['motions']:
            for q in frames:
                bf = self.src.last_le(q['x'])                # 그 프레임 그림이 찍힌 원래 프레임
                if bf[2] != q['base']:
                    bf = next(f for f in self.src.frames if f[2] == q['base'])
                g = self.guess(bf[1])
                win = 90 if gliding(self.src.t, bf[1]) else 30
                if self.near_R(g, win, R):
                    b, e = self.find(self.src.img(q['base']), g, win, f"{what} {q['x']:.0f}ms")
                    if hit(b, R):
                        hits[id(q)] = b; worst = max(worst, e)
            p0 = self.ptr_at(clean, R, f'{what} 깨끗한 프레임')
            p0 = p0 if p0 and hit(p0, R) else None
        else:                                               # 이동이 없는 take — 화살표는 처음 자리에 그대로다. 새 그림이 닿는 자리에서만 찾는다
            area = None
            for q in frames:
                o = over_of(q)
                area = union(area, o[1] if o else None)
            p0 = None
            if area is not None:
                e, x, y = match(self.src.img(clean[2]), P['rgb'], P['msk'], (area[0] - w, area[1] - h, area[2], area[3]))
                if e <= PTR_ERR:
                    p0, worst = (x, y, x + w, y + h), e
                    for q in frames:
                        hits[id(q)] = p0
        if p0 is not None and any(hits.get(id(q)) != p0 for q in frames):   # 깨끗한 프레임의 화살표가 떠난다 — 판의 그 자리를 걷힌 뒤 프레임으로
            gb = clip(p0, 4)
            A, C = self.src.img(after[2]), self.src.img(clean[2])
            pa = self.ptr_at(after, gb, f'{what} 걷힌 뒤 프레임')
            if pa is not None and hit(pa, gb):
                fail(self.where(f"{what}: 걷힌 뒤 프레임({after[1]:.0f}ms)에도 화살표가 깨끗한 프레임 자리 {p0}에 있다 — 그 자리를 채울 화면이 없다"))
            n, where = changed(C, A, clip(gb, 24), keep_out=[gb] + ([clip(pa, 4)] if pa else []))
            if n:
                fail(self.where(f"{what}: 깨끗한 프레임의 화살표 자리 {p0}를 채울 걷힌 뒤 프레임({after[1]:.0f}ms)이 그 둘레에서 {n}점 다르다({where})"))
            self.plates[key][gb[1]:gb[3], gb[0]:gb[2]] = A[gb[1]:gb[3], gb[0]:gb[2]]
        layers = {}
        for q in frames:
            b = hits.get(id(q))
            if b is None:
                continue
            o = over_of(q)
            under = o is not None and hit(o[1], b) and bool((o[0][b[1]:b[3], b[0]:b[2], 3][P['paste'][:b[3] - b[1], :b[2] - b[0]]] > 0).any())
            if b != p0 or under:
                layers[id(q)] = ('ptr', b)
        return layers, worst, p0

    def keep_out(self, frames, R, what):                    # 견줄 두 프레임에서 화살표 자리
        out = []
        for f in frames:
            b = self.ptr_at(f, R, what)
            if b:
                out.append(clip(b, 4))
        return out

    # ── 고치기 ──
    def execute(self, renders):
        self.pointer(renders['pointer'])
        for kind, fx, name in self.tasks:
            if kind == 'life':
                self.life(fx, renders[name], name)
            elif kind == 'cover':
                self.cover(fx, renders.get(name), name)
            else:
                self.still(fx)

    def life(self, fx, r, name):
        """그림 한 번의 삶(첫 op ~ 걷기): 덮는 자리 R을 재고 검사한 뒤, 그동안의 프레임에 판 · 새 그림 · 화살표 층을 얹는다."""
        what, ops, src = fx['_what'], fx['_ops'], self.src
        t0, th = ops[0]['t'], ops[-1]['t']
        clean, after = src.last_le(t0 - LEAD), src.first_ge(th + FADE)
        if after is None:
            fail(self.where(f'{what}: 걷기({th}ms) 뒤에 프레임이 없다'))
        C = src.img(clean[2])
        old, elsewhere = (clip(fx['old']) if fx.get('old') else None), []
        for i, o in enumerate(ops):                         # op마다 그 op가 바꾼 화면(op 바로 앞 프레임 → 그 op가 다 그려진 뒤 · 다음 op 앞 프레임) — 새 판 · 상자 자리에 칸이 든 덩어리만
            a0 = clean if i == 0 else src.last_le(o['t'] - LEAD)
            a1 = after if i + 1 == len(ops) else src.last_le(min(ops[i + 1]['t'] - LEAD, o['t'] + 2500))
            for b, cells in blobs(src.img(a1[2]), src.img(a0[2])):
                if r.core and any(hit(c, r.core) for c in cells):
                    old = union(old, b)
                elif i + 1 == len(ops):
                    elsewhere.append(list(b))               # 걷을 때 다른 곳에서 바뀐 자리 — 옛 그림이 판 밖에 있었다면 여기 보인다(확인 그림과 함께 본다)
        if old is None:
            fail(self.where(f'{what}: 새 그림 자리 {r.box} 둘레에서 옛 그림을 찾지 못했다 — 옛 그림이 다른 자리였으면 fix에 old: [x0, y0, x1, y1]을 준다'))
        R = clip(union(old, r.box))
        n, where = changed(C, src.img(after[2]), R, keep_out=self.keep_out([clean, after], R, what))
        if n:
            fail(self.where(f'{what}: 덮을 자리 {R}가 그사이 바뀌었다 — 깨끗한 프레임({clean[1]:.0f}ms)과 걷힌 뒤 프레임({after[1]:.0f}ms)이 {n}점 다르다({where})'))
        self.others(what, clean[1], after[1], R, fx['kind'])
        key = f'{name}:plate'
        self.plates[key] = C.astype(np.float32)
        for s in r.samples:                                 # 새 그림이 움직이는 동안 끼울 프레임
            if clean[1] < s['t'] < after[1]:
                self.ensure(s['t'])
        frames = [q for q in self.v if clean[1] < q['x'] < after[1]]
        self.guard(frames, R, what)
        over_of = lambda q: (lambda f: None if f is None else (r.load(f), r.box))(r.at(q['x']))
        ptrs, worst, p0 = self.ptr_layers(frames, R, key, clean, after, over_of, what)
        for q in frames:
            q['layers'].append(('plate', R, key))
            if r.at(q['x']) is not None:
                q['layers'].append(('over', name, r.at(q['x'])))
            if id(q) in ptrs:
                q['layers'].append(ptrs[id(q)])
        self.checks.append({'fix': what, 'R': list(R), 'old': list(old), 'new': list(r.box) if r.box else None, 'hide_elsewhere': elsewhere, 'clean_ms': round(clean[1], 1), 'after_ms': round(after[1], 1),
                            'frames': len(frames), 'ops': [[o['t'], o.get('op') or ('걷기' if 'lines' not in o else f"{len(o['lines'])}줄"), d] for o, d in zip(ops, r.durs)],
                            'pointer_at_clean': list(p0) if p0 else None, 'pointer_pasted': len(ptrs), 'pointer_worst': round(worst, 1)})
        crop = clip(R, 30)
        self.looks.append((f'{what} 나타남', t0 + 120, crop))
        for o, d in zip(ops, r.durs):
            if o.get('op') in ('ring', 'trace'):
                self.looks.append((f"{what} {o['op']} {','.join(o.get('ids') or [])}", o['t'] + d, crop))
        drawn = [(o, d) for o, d in zip(ops, r.durs) if o.get('op') in ('draw', 'show') or 'lines' in o]
        for o, d in (drawn[:1] + drawn[-1:] if len(drawn) > 1 else drawn):
            self.looks.append((f"{what} {o.get('op') or '글상자'} {','.join(o.get('ids') or [])} 다 그림", o['t'] + d, crop))
        self.looks += [(f'{what} 걷힘 직후', th + 60, crop), (f'{what} 걷힌 뒤', after[1] + 1, crop)]

    def cover(self, fx, r, name):
        a, b, R = fx['from'], fx['to'], clip(fx['box'])
        what = f"cover {list(R)} [{a}, {b})"
        src = self.src
        clean, end = src.last_le(fx['clean']), src.last_le(b)
        C = src.img(clean[2])
        n, where = changed(C, src.img(end[2]), R, keep_out=self.keep_out([clean, end], R, what))
        if n:
            fail(self.where(f'{what}: 덮을 자리가 clean 프레임({clean[1]:.0f}ms)과 to에 떠 있는 프레임({end[1]:.0f}ms)에서 {n}점 다르다({where}) — 그사이 바뀐 화면을 덮게 된다'))
        self.others(what, a, b, R, 'cover')
        key = f'cover{a}:plate'
        self.plates[key] = C.astype(np.float32)
        self.ensure(a); self.ensure(b)                      # to부터는 원래대로 — 그때 떠 있던 프레임을 to에 다시 둔다
        if r:
            for s in r.samples:
                if a < s['t'] < b:
                    self.ensure(s['t'])
        frames = [q for q in self.v if a <= q['x'] < b]
        self.guard(frames, R, what)
        over_of = (lambda q: (lambda f: None if f is None else (r.load(f), r.box))(r.at(q['x']))) if r else (lambda q: None)
        ptrs, worst, p0 = self.ptr_layers(frames, R, key, clean, end, over_of, what)
        for q in frames:
            q['layers'].append(('plate', R, key))
            if r and r.at(q['x']) is not None:
                q['layers'].append(('over', name, r.at(q['x'])))
            if id(q) in ptrs:
                q['layers'].append(ptrs[id(q)])
        self.checks.append({'fix': what, 'R': list(R), 'clean_ms': round(clean[1], 1), 'to_frame_ms': round(end[1], 1), 'frames': len(frames),
                            'pointer_pasted': len(ptrs), 'pointer_worst': round(worst, 1)})
        crop = clip(R, 70)
        self.looks += [(f'{what} 앞', a - 1, crop), (f'{what} 처음', a + 1, crop), (f'{what} 가운데', (a + b) / 2, crop), (f'{what} 끝', b - 1, crop), (f'{what} 뒤', b + 1, crop)]

    def still(self, fx):
        a, b = fx['from'], fx['to']
        what = f"still [{a}, {b}) ← {fx['src']}"
        if not 0 < b - a <= STILL_MAX:
            fail(self.where(f'{what}: 길이가 0보다 크고 {STILL_MAX}ms 이하여야 한다 — 그보다 길면 화면이 서 있는 것이 보인다(멈춰 늘리기는 encode.py HOLDS)'))
        lo, hi = min(a, fx['src']), max(b, fx['src'])
        for m in self.src.t['motions']:
            if m['start'] < hi and m['end'] > lo - 50:
                fail(self.where(f"{what}: 그 앞뒤({lo} ~ {hi}ms)에 화살표가 움직인다({m['start']} ~ {m['end']}ms) — 한 장으로 세우면 화살표가 뛴다"))
        sq = self.shown(fx['src'])
        base, layers = sq['base'], list(sq['layers'])
        self.ensure(a); self.ensure(b)
        frames = [q for q in self.v if a <= q['x'] < b]
        self.guard(frames, FULL, what)
        img = self.src.img(base)
        before, end = self.src.last_le(a - 0.1), self.src.last_le(b)
        nb, wb = changed(img, self.src.img(before[2]), FULL)
        na, wa = changed(img, self.src.img(end[2]), FULL)
        for q in frames:
            q['base'], q['layers'] = base, layers + [('still', fx['src'])]
        self.checks.append({'fix': what, 'frames': len(frames), 'src_frame_ms': round(self.src.last_le(fx['src'])[1], 1),
                            'src_vs_before': [nb, wb], 'src_vs_to': [na, wa]})
        crop = clip(union(wb, wa) or (760, 340, 1160, 740), 90)
        self.looks += [(f'{what} 앞', a - 1, crop), (f'{what} 처음', a + 1, crop), (f'{what} 가운데', (a + b) / 2, crop), (f'{what} 끝', b - 1, crop), (f'{what} 뒤', b + 1, crop)]

    # ── 쓰기 ──
    def compose(self, q, renders):
        a = self.src.img(q['base'])
        o = a.astype(np.float32)
        for L in q['layers']:
            if L[0] == 'plate':
                x0, y0, x1, y1 = L[1]
                o[y0:y1, x0:x1] = self.plates[L[2]][y0:y1, x0:x1]
            elif L[0] == 'over':
                ov = renders[L[1]].load(L[2])
                al = ov[..., 3:4] / 255
                o = ov[..., :3] * al + o * (1 - al)
            elif L[0] == 'ptr':                             # 화살표 점만 원래 프레임에서
                x0, y0, x1, y1 = L[1]
                m = self.ptr['paste'][:y1 - y0, :x1 - x0]
                o[y0:y1, x0:x1][m] = a[y0:y1, x0:x1][m]
        return np.clip(np.rint(o), 0, 255).astype(np.uint8)

    def write(self, renders, fp):
        t = json.loads(self.src.raw)
        frames, written, by_sha, files = [], {}, {}, {}
        patched = inserted = 0
        for q in self.v:
            f = dict(q['orig']) if q['orig'] else {}
            if any(L[0] != 'still' for L in q['layers']):
                buf = io.BytesIO(); Image.fromarray(self.compose(q, renders)).save(buf, 'JPEG', quality=95)
                b = buf.getvalue(); s = sha(b)
                if s not in by_sha:
                    name = f"frames/g{round(q['x'] * 10):09d}.jpg"
                    (self.out / name).write_bytes(b)
                    by_sha[s] = name; written[name] = s
                f['file'] = by_sha[s]
            else:
                f['file'] = Path(os.path.relpath(q['base'], self.out)).as_posix()
            if q['orig']:
                patched += f['file'] != Path(os.path.relpath((self.src.dir / q['orig']['file']).resolve(), self.out)).as_posix()
            else:
                inserted += 1
                f['time'] = round(q['x'])
                f['sourceTimestamp'] = (t['start'] + q['x']) / 1000
            files[id(q)] = self.out / f['file']
            frames.append(f)
        t['frames'] = frames
        (self.out / 'timing.json').write_bytes(json.dumps(t, ensure_ascii=False, indent=1).encode('utf-8'))
        shutil.copy2(self.src.dir / 'end-state.json', self.out / 'end-state.json')
        self.sheet(files)
        rep = {'take': self.e['take'], 'out': self.e['out'], 'why': self.e.get('why'), 'fixes': self.e['fixes'], 'fingerprint': fp,
               'source_timing_sha256': sha(self.src.raw), 'checks': self.checks, 'frames': len(frames), 'patched': patched, 'inserted': inserted,
               'written': written, 'timing_sha256': sha((self.out / 'timing.json').read_bytes())}
        (self.out / '덧그림.json').write_bytes(json.dumps(rep, ensure_ascii=False, indent=1).encode('utf-8'))
        return patched, inserted, len(written)

    def sheet(self, files):                                 # 확인 그림: 칸마다 위 = 원래, 아래 = 고친 것
        looks = list(self.looks) + [(f'look {ms}', ms, FULL) for ms in self.e.get('look', [])]
        cells = []
        for label, ms, crop in looks:
            top = Image.open(self.src.last_le(ms)[2]).convert('RGB').crop(crop)
            q = self.shown(ms)
            bot = Image.open(files[id(q)]).convert('RGB').crop(crop)
            k = min(CELL[0] / top.width, CELL[1] / top.height)
            sz = (max(1, round(top.width * k)), max(1, round(top.height * k)))
            c = Image.new('RGB', (CELL[0], 2 * sz[1] + 52), 'white')
            ImageDraw.Draw(c).text((4, 2), f'{label} · {ms:.0f}ms', fill='black', font=FONT)
            c.paste(top.resize(sz, Image.LANCZOS), (0, 22)); c.paste(bot.resize(sz, Image.LANCZOS), (0, 26 + sz[1] + 4))
            cells.append(c)
        if not cells:
            return
        per = 4
        rows = [cells[i:i + per] for i in range(0, len(cells), per)]
        H = [max(c.height for c in r) for r in rows]
        out = Image.new('RGB', (per * (CELL[0] + 10), sum(H) + 10 * len(rows)), (210, 210, 210))
        y = 0
        for r, h in zip(rows, H):
            for i, c in enumerate(r):
                out.paste(c, (i * (CELL[0] + 10), y))
            y += h + 10
        out.save(self.out / '덧그림확인.jpg', quality=85)


def fingerprint(entry, take, defs):
    h = hashlib.sha256()
    h.update(json.dumps(entry, ensure_ascii=False, sort_keys=True).encode('utf-8'))
    for p in TOOL_FILES + sorted({d['path'] for d in defs.values()}):
        h.update(p.name.encode('utf-8')); h.update(p.read_bytes())
    h.update(take.raw)
    for f, x, p in take.frames:                             # 원래 프레임 바이트까지 — 굽기전 손질이 같은 이름으로 다시 만든 take도 바뀌면 알아챈다
        h.update(p.read_bytes())
    return h.hexdigest()


def build(entry, again):
    B = Build(entry)
    B.plan()
    fp = fingerprint(entry, B.src, B.defs)
    rep = B.out / '덧그림.json'
    if rep.is_file() and not again:
        old = json.loads(rep.read_text(encoding='utf-8'))
        if old.get('fingerprint') == fp and (B.out / 'timing.json').is_file() and sha((B.out / 'timing.json').read_bytes()) == old.get('timing_sha256') \
                and all((B.out / f).is_file() and sha((B.out / f).read_bytes()) == s for f, s in old['written'].items()):
            print(f"덧그림 그대로: {entry['out']} — 입력이 같다(지문 {fp[:12]})", flush=True)
            return
    if B.out.exists():
        shutil.rmtree(B.out)
    (B.out / 'frames').mkdir(parents=True)
    work = B.out / '_그림'
    work.mkdir()
    (work / '일감.json').write_bytes(json.dumps({'out': str(work), 'fps': 30, 'tracks': B.tracks}, ensure_ascii=False).encode('utf-8'))
    if subprocess.run(['node', str(HERE / '덧그림.mjs'), str(work / '일감.json')], cwd=HERE).returncode:
        fail(f"{entry['take']}: 덧그림.mjs가 멈췄다(위 줄)")
    renders = {t['name']: Render(work, t['name']) for t in B.tracks}
    B.execute(renders)
    patched, inserted, written = B.write(renders, fp)
    shutil.rmtree(work)
    print(f"덧그림 끝: {entry['out']} ← {entry['take']} — 프레임 {len(B.v)}개(바꾼 원래 프레임 {patched} · 끼운 프레임 {inserted} · 새로 쓴 그림 {written}), "
          f"확인 그림 {entry['out']}/덧그림확인.jpg", flush=True)
    for c in B.checks:
        print('  ' + json.dumps({k: v for k, v in c.items() if k != 'ops'}, ensure_ascii=False), flush=True)


def main(argv):
    flags = {a for a in argv if a.startswith('--')}
    rest = [a for a in argv if not a.startswith('--')]
    if len(rest) != 1 or flags - {'--다시'}:
        sys.exit(__doc__)
    spec_path = Path(rest[0]).resolve()
    if not spec_path.is_file():
        fail(f'덧그림.json이 없다: {spec_path}')
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    if not isinstance(spec, list) or not spec:
        fail(f'{spec_path}: [{{take, out, why, fixes}} …] 꼴이어야 한다')
    outs = [e.get('out') for e in spec]
    if len(set(outs)) != len(outs):
        fail(f'{spec_path}: 같은 out 이름이 둘 이상이다: {outs}')
    for e in spec:
        build(e, '--다시' in flags)


if __name__ == '__main__':
    main(sys.argv[1:])
