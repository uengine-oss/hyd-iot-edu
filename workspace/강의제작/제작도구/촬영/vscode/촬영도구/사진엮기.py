"""실제 화면 사진 몇 장과 화살표 경로로 「녹화처럼 보이는」 영상을 만든다 — 녹화 도구가 닿지 않는 화면(탐색기 · 네이티브 VS Code · 브라우저 밖 창)의 데스크톱 장면용(촬영준비 「데스크톱 장면」).
화면이 누를 때마다 한 번씩 바뀌는 장면(받기 · 압축 풀기 · 폴더 열기 · 신뢰)은 사진으로 찍고(사진찍기.sh), 화살표 · 누름 · 글상자는 여기서 웹 VS Code 녹화와 같은 모양으로 그린다.
그러면 실제 마우스를 잘게 옮기거나 조작 표시(붉은 테두리)를 잘라 낼 일이 없고, 틀린 곳이 나와도 다시 찍지 않고 사진 한 장 · 시각 하나만 고쳐 다시 만든다.
만든 녹화는 데스크톱엮기.py가 말에 맞춰 엮는다(이 도구가 그 닻 파일까지 쓴다).

사용(Git Bash, 이 폴더에서 — 경로는 저장소 루트 기준):  FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 사진엮기.py <장면.json>
장면.json(편 폴더 합성/<편>/에 둔다) = {
  "dir": 사진 폴더(작업/촬영/vscode/사진/<편>_<장>/), "out": 만들 녹화(.mkv — 사진 폴더 안), "엮기": 만들 닻 파일(데스크톱엮기.py 입력 — 편 폴더 안), "take": take 이름,
  "cues": 그 편의 큐 파일(닻 파일에 옮겨 적는다),
  "src_h": 사진에서 쓸 위쪽 높이(아래 작업 표시줄을 뺀다 — 모자란 아래는 쓴 높이의 맨 아랫줄을 늘려 1080을 채운다. 창 가장자리 한 줄이라 화면이 꾸며지지 않는다),
  "arrow": [x, y] 처음 화살표 끝 자리(사진 px),
  "steps": [ … ]   — 차례대로:
    {"show": "<사진 이름>", "fade": ms(기본 0)}   화면을 그 사진으로 바꾼다(fade 동안 겹쳐 녹임 — 화면 밖 조작으로 창이 바뀌는 자리)
    {"wait": ms}                                   그대로 둔다(말에 맞춰 늘이고 줄이는 일은 데스크톱엮기.py가 한다 — 넉넉히 둔다)
    {"move": [x, y]}                               화살표를 옮긴다
    {"click": "<사진 이름>"}                       화살표 끝을 누른다: 120ms 뒤 화면이 그 사진으로 바뀐다
    {"dbl": "<사진 이름>"}                         두 번 누른다(바뀌는 때는 click과 같다)
    {"note": {"title": 머리 줄, "lines": [줄 …], "at": [x, y]}, "n": 처음 보일 줄 수}   글상자를 띄운다(200ms 나타남)
    {"note_n": n}                                  글상자의 줄을 n줄까지 보인다(새 줄 200ms 나타남)
    {"note_off": true}                             글상자를 걷는다(200ms)
    {"band": [[x, y, w, h], …]}                    짚을 글에 노란 띠를 긋는다(왼쪽부터 220ms — 웹 VS Code 녹화의 강조와 같은 색 · 빠르기). 앞 띠는 걷는다. "keep": true면 앞 띠를 둔 채 더한다
    {"band_off": true}                             띠를 걷는다(200ms). 화면이 바뀌는 step(show · click · dbl)에서는 저절로 걷힌다
  아무 step에나 "anchor": {"cue": 큐 id, "at": "발화 속 구절"}을 달면 그 step이 시작하는 녹화 시각을 닻으로 적는다(click · dbl은 누르는 시각).
}
- 화살표는 웹 VS Code 녹화의 표시 포인터와 같다(촬영도구 ui.mjs — 같은 SVG 꼴 · 크기, 이동 시간 200 + 0.4 × 거리를 260 ~ 620ms로, smoothstep).
  다만 한 프레임 사이에 75px 넘게 뛰지 않게 이동 시간을 늘린다(영상 V-14 「순간이동 없음」). 화면이 바뀌어도 화살표 자리는 이어진다.
- 글상자는 웹 VS Code 녹화의 글상자와 같은 모양이다(촬영도구 draw.mjs STYLE — 판 rgba(17,24,39,.93) · 흰 글 · 맑은 고딕 27px · 줄 간격 1.55 · 머리 줄 흐림 .82).
- 띠의 상자는 사진 px다. 글보다 위아래로 3 ~ 5px 넉넉하게 준다.
- 멈추는 때: 사진이 없거나 크기가 1920 × 1080이 아님, 모르는 step, 화살표가 화면 밖, 닻이 둘 이상 같은 시각, 큐 파일이 없음.
- 남기는 것: <out>(30fps · 1920 × 1080 · x264 crf 8), <엮기>(rec · take · cues · crop [0, 0, 1920, 1080] · anchors), <out>.steps.json(step마다 녹화 시각 · 화살표 · 화면 — 다시 만들 때 견줘 보는 근거).
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
from common import ROOT, ffmpeg as find_ffmpeg
FPS, W, H = 30, 1920, 1080
DT = 1000 / FPS
MAX_STEP = 75                                    # 한 프레임 사이 화살표가 움직일 수 있는 거리(px) — DoD 80px 밑으로 여유
CSS = W / 1843                                   # 웹 VS Code 녹화의 CSS px → 프레임 px(촬영도구 config.json viewport 1843)
ARROW = [(1, 1), (1, 25), (7, 20), (12, 31), (17, 29), (12, 18), (22, 18)]   # ui.mjs SVG 꼴(viewBox 25 × 34, 그리는 크기 20 × 27 CSS px)
FONT = 'C:/Windows/Fonts/malgunbd.ttf'          # 글상자 글(굵기 600 — 맑은 고딕에는 굵게 한 벌뿐)


def fail(msg):
    sys.exit(f'사진 엮기 멈춤: {msg}')


def ffmpeg():
    return find_ffmpeg()                         # 환경변수 FFMPEG(common.py)


def arrow_sprite():   # (RGBA 그림, 끝점 오프셋) — 4배로 그려 줄인다
    s, k = 20 / 25 * CSS, 4
    pts = [(x * s * k, y * s * k) for x, y in ARROW]
    w, h = int(26 * s * k), int(35 * s * k)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon(pts, fill=(255, 255, 255, 255))
    d.line(pts + pts[:1], fill=(17, 17, 17, 255), width=max(1, round(1.7 * s * k)), joint='curve')
    im = im.resize((w // k, h // k), Image.LANCZOS)
    return im, (1 * s, 1 * s)


def note_image(title, lines):   # 웹 VS Code 글상자(draw.mjs STYLE)와 같은 모양 — 그림자까지 담은 RGBA와 판의 왼쪽 위 오프셋
    k = CSS * (1844 / 1920)      # draw.mjs의 k(innerWidth/1920) × CSS
    size, lh = round(27 * k), round(27 * k * 1.55)
    f = ImageFont.truetype(FONT, size)
    padx, pady, rad, sh = round(26 * k), round(14 * k), round(12 * k), round(40 * k)
    rows = ([(title, 0.82)] if title else []) + [(l, 1.0) for l in lines]
    tw = max(f.getlength(t) for t, _ in rows)
    bw, bh = int(tw + 2 * padx), int(len(rows) * lh + 2 * pady + (round(6 * k) if title else 0))
    m = sh * 2
    im = Image.new('RGBA', (bw + 2 * m, bh + 2 * m), (0, 0, 0, 0))
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([m, m + round(8 * k), m + bw, m + bh + round(8 * k)], rad, fill=(0, 0, 0, round(255 * .45)))
    im = Image.alpha_composite(im, shadow.filter(ImageFilter.GaussianBlur(sh / 2)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([m, m, m + bw, m + bh], rad, fill=(17, 24, 39, round(255 * .93)))
    y = m + pady
    for i, (t, a) in enumerate(rows):
        d.text((m + padx, y + (lh - size) / 2 - round(2 * k)), t, font=f, fill=(255, 255, 255, round(255 * a)))
        y += lh + (round(6 * k) if title and i == 0 else 0)
    return im, (m, m)


YELLOW, BAND_A, BAND_R = (255, 214, 0), 0.42, 4          # 강조 띠 — draw.mjs STYLE yellow · bandAlpha · radius


def lay_band(a, rect, wide, alpha):
    """프레임 a(uint8 RGB) 위에 띠 하나 — 왼쪽부터 wide(0~1)만큼, 진하기 alpha(0~1). 종이만 물들고 글자는 제 색으로 남는다(셈은 얹기.py 띠몫과 같다)."""
    x, y, w, h = (int(round(v)) for v in rect); x1, y1 = min(W, x + w), min(H, y + h); x, y = max(0, x), max(0, y)
    if x1 <= x or y1 <= y or wide <= 0 or alpha <= 0:
        return
    m = Image.new('L', (x1 - x, y1 - y), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, x1 - x - 1, y1 - y - 1], BAND_R, fill=255)
    m = np.asarray(m).astype(np.float32) / 255; m[:, int(round((x1 - x) * wide)):] = 0
    u = a[y:y1, x:x1]; low = (u.min(axis=2).astype(np.float32) / 255) ** 2
    near = np.asarray(Image.fromarray((low * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(14)))
    al = (m * BAND_A * alpha * np.where(near >= 100, low, 1))[..., None]
    a[y:y1, x:x1] = np.clip(np.rint(np.array(YELLOW, np.float32) * al + u.astype(np.float32) * (1 - al)), 0, 255).astype(np.uint8)


def load(folder, name, src_h):
    p = folder / f'{name}.png'
    if not p.exists():
        fail(f'사진이 없다: {p}')
    im = Image.open(p).convert('RGB')
    if im.size != (W, H):
        fail(f'{p}: 크기가 {im.size} — 1920 × 1080 사진만 받는다')
    a = np.asarray(im)[:src_h]
    return np.concatenate([a, np.repeat(a[-1:], H - src_h, axis=0)]) if src_h < H else a.copy()


def glide_ms(a, b):
    d = float(np.hypot(b[0] - a[0], b[1] - a[1]))
    if d < 1:
        return 0, d
    ms = max(260, min(620, 200 + 0.4 * d / CSS))           # ui.mjs moveCore와 같은 셈(거리는 CSS px)
    ms = max(ms, 1.5 * d / MAX_STEP * DT)                  # smoothstep의 가장 빠른 때가 평균의 1.5배 — 한 프레임 MAX_STEP 밑으로
    return ms, d


def build(spec_path):
    spec = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    folder, out, src_h = ROOT / spec['dir'], ROOT / spec['out'], spec.get('src_h', H)
    if not spec.get('cues') or not (ROOT / spec['cues']).is_file():
        fail(f'{spec_path}: 「cues」(그 편의 큐 파일, 저장소 루트 기준)가 없거나 그 파일이 없다: {spec.get("cues")}')
    arrow, tip = arrow_sprite()
    pos = list(map(float, spec['arrow']))
    cache = {}
    def img(n):
        if n not in cache:
            cache[n] = load(folder, n, src_h)
        return cache[n]
    # 1) step → 시간표(프레임 단위 사건). 화면 = (지금 사진, 겹쳐 녹이는 앞 사진, 녹임 끝 시각), 화살표 경로, 글상자 상태
    t, screen, prev, fade_end, fade_ms = 0.0, None, None, 0.0, 0
    moves, shows, notes, anchors, log, bands = [], [], [], [], [], []   # bands = (그은 때, 걷기 시작한 때, 걷는 ms, 상자)
    def lift(at, ms):                                       # 지금 그어진 띠를 모두 걷는다
        for j, b in enumerate(bands):
            if b[1] is None:
                bands[j] = (b[0], at, ms, b[3])
    note = None
    for k, st in enumerate(spec['steps']):
        at = t
        if 'show' in st:
            fade_ms = st.get('fade', 0)
            shows.append((t, st['show'], fade_ms)); img(st['show']); lift(t, 0)
            t += fade_ms
        elif 'wait' in st:
            t += st['wait']
        elif 'move' in st:
            ms, d = glide_ms(pos, st['move'])
            if not (0 <= st['move'][0] < W and 0 <= st['move'][1] < H):
                fail(f'step {k}: 화살표가 화면 밖 {st["move"]}')
            moves.append((t, ms, tuple(pos), tuple(st['move'])))
            pos = list(map(float, st['move'])); t += ms
        elif 'click' in st or 'dbl' in st:
            n = st.get('click') or st.get('dbl')
            img(n)
            t += 180 if 'dbl' in st else 0
            shows.append((at + 120 + (180 if 'dbl' in st else 0), n, 0)); lift(shows[-1][0], 0)
            t += 120
        elif 'band' in st:
            if not st.get('keep'):
                lift(t, 0)
            bands += [(t, None, 0, r) for r in st['band']]; t += 220
        elif 'band_off' in st:
            lift(t, 200); t += 200
        elif 'note' in st:
            note = {'title': st['note'].get('title'), 'lines': st['note']['lines'], 'at': st['note']['at']}
            notes.append((t, dict(note), st.get('n', 0)))
            t += 220
        elif 'note_n' in st:
            notes.append((t, dict(note), st['note_n'])); t += 220
        elif 'note_off' in st:
            notes.append((t, None, 0)); t += 220
        else:
            fail(f'step {k}: 모르는 step {st}')
        if 'anchor' in st:
            anchors.append({'cue': st['anchor']['cue'], 'at': st['anchor']['at'], 'ms': round(at)})
        log.append({'step': k, 'ms': round(at), 'arrow': [round(pos[0]), round(pos[1])], **{x: st[x] for x in st if x != 'anchor'}})
    total = t + 500
    if len({a['ms'] for a in anchors}) != len(anchors):
        fail('닻 둘 이상이 같은 녹화 시각이다')
    if not shows or shows[0][0] != 0:
        fail('첫 step은 show여야 한다(시작 화면)')
    # 2) 프레임 그리기
    notes_img = {}
    def note_at(ms):   # (그림, 자리, 투명도) 또는 None
        cur = None
        for i, (t0, nd, n) in enumerate(notes):
            if t0 > ms:
                break
            cur = (i, t0, nd, n)
        if not cur or cur[2] is None:
            if cur and cur[2] is None and ms - cur[1] < 200 and cur[0] > 0:   # 걷는 중
                pt0, pnd, pn = notes[cur[0] - 1]
                return draw_note(pnd, max(pn, 1) if pn else len(pnd['lines']), 1 - (ms - cur[1]) / 200)      # 줄 수를 적지 않은 글상자(0)는 모든 줄이다 — 걷을 때도
            return None
        i, t0, nd, n = cur
        a = 1.0
        first = i == 0 or notes[i - 1][1] is None
        if first and ms - t0 < 200:
            a = (ms - t0) / 200
        return draw_note(nd, max(n, 1) if n else len(nd['lines']), a, grow=(not first and ms - t0 < 200, (ms - t0) / 200))
    def draw_note(nd, n, a, grow=(False, 1)):
        key = (nd['title'], tuple(nd['lines'][:n]))
        if key not in notes_img:
            notes_img[key] = note_image(nd['title'], nd['lines'][:n])
        im, off = notes_img[key]
        return im, (nd['at'][0] - off[0], nd['at'][1] - off[1]), a
    def arrow_pos(ms):
        p = list(map(float, spec['arrow']))
        for t0, dur, a, b in moves:
            if ms < t0:
                break
            if dur == 0 or ms >= t0 + dur:
                p = list(b); continue
            x = (ms - t0) / dur; u = x * x * (3 - 2 * x)
            p = [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]
        return p
    def screen_at(ms):
        cur, before = None, None
        for t0, n, f in shows:
            if t0 > ms:
                break
            before, cur = cur, (t0, n, f)
        t0, n, f = cur
        if f and before and ms - t0 < f:
            a = (ms - t0) / f
            return (img(before[1]).astype(np.float32) * (1 - a) + img(n).astype(np.float32) * a).astype(np.uint8)
        return img(n)
    def with_bands(a, ms):
        now = [b for b in bands if b[0] <= ms and (b[1] is None or ms < b[1] + b[2])]
        if not now:
            return a
        a = a.copy()
        for t0, t1, dur, r in now:
            u = min(1.0, (ms - t0) / 220); lay_band(a, r, 1 - (1 - u) ** 2, 1.0 if t1 is None or ms < t1 else 1 - (ms - t1) / dur)
        return a
    nframes = int(np.ceil(total / DT))
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen([ffmpeg(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '8', '-preset', 'fast', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
    last, jumps = None, 0
    for fi in range(nframes):
        ms = fi * DT
        frame = Image.fromarray(with_bands(screen_at(ms), ms)).convert('RGBA')
        nt = note_at(ms)
        if nt:
            im, (x, y), a = nt
            if a < 1:
                im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * max(0, a))))
            frame.alpha_composite(im, (int(round(x)), int(round(y))))
        ap = arrow_pos(ms)
        if last is not None and np.hypot(ap[0] - last[0], ap[1] - last[1]) > MAX_STEP:
            jumps += 1
        last = ap
        frame.alpha_composite(arrow, (int(round(ap[0] - tip[0])), int(round(ap[1] - tip[1]))))
        p.stdin.write(frame.convert('RGB').tobytes())
    p.stdin.close()
    if p.wait():
        fail(f'ffmpeg 끝 코드 {p.returncode}')
    if jumps:
        fail(f'화살표가 한 프레임 사이 {MAX_STEP}px 넘게 뛴 곳 {jumps}곳 — 도구 결함')
    eng = ROOT / spec['엮기']
    eng.write_bytes(json.dumps({'rec': spec['out'], 'take': spec['take'], 'cues': spec['cues'], 'crop': [0, 0, W, H], 'anchors': anchors},
                               ensure_ascii=False, indent=1).encode('utf-8'))
    Path(str(out) + '.steps.json').write_bytes(json.dumps(log, ensure_ascii=False, indent=1).encode('utf-8'))
    print(f'만듦 {spec["out"]} — {nframes}프레임 · {total / 1000:.1f}초 · 사진 {len(cache)}장 · 화살표 이동 {len(moves)}번(한 프레임 최대 {MAX_STEP}px 안) · 닻 {len(anchors)}개 → {spec["엮기"]}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    build(sys.argv[1])
