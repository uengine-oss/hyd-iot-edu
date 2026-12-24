"""구간 합성·측정. 구간별 원본 시간 유지(배속·중간 컷 없음), 구간 경계만 이어 붙인다. 합성.py가 부른다(장 정보 CHAPTERS를 그것이 준다 — 굽기는 장토막.py).
사용(합성.py 안): python encode.py <출력이름> <구간[:여기까지 쓸 ms]> ...   (구간 = config.json work 아래 폴더) — 실패 조각은 이어 찍은 큐 시작 시각에서 자른다.
ms를 주지 않으면 그 take의 timing.json result.cut(모듈이 구간 끝에서 강조 · 길잡이 · 그림을 걷기 직전 시각 — 단계조작.mjs 끝맺기, 옛 take는 wo-common seamOut)까지 쓰고, 그것도 없으면 끝까지 쓴다.
다음 구간이 녹화 전에 같은 그림을 다시 띄우므로, 걷는 프레임을 넣으면 이음새마다 그림이 사라졌다 다시 뜬다(06-2 합본 r1 — 54곳).
환경변수(모두 JSON 파일 경로): HOLDS 멈춰 늘리기 · CUTS 빼기 · TURNS 장 넘김 · VOICE_OVERRIDES 음성 교체 — 쓰는 법은 아래 그 자리의 주석, CHAPTERS 장 정보(장토막.py chapters).
ESTIMATE=1(합성.py --어림): 음성을 사기 전 미리보기 — 글자 수로 어림해 맞춘 말(맞춘 take의 말 기록에 어림: true)을 받아, 말마다 그 길이의 소리 없는 자리를 넣고(산 음성이 있는 큐도
  소리는 넣지 않는다) 큐 글을 어림 시각에 mp4의 자막 칸(mov_text — 화면에 굽지 않음)으로 싼다. 이 값 없이 어림 말을 받거나, 이 값으로 음성 교체 · 말 일부 빼기를 받으면 멈춘다.
나오는 것(<work>/<출력이름>/): mp4 · frames.concat · narration.wav · 자막.srt · verification.json · 장토막.json(장마다 지문 · 다시 씀) · _장토막/ · 넘김/ · 빼기이음/."""
import json, os, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
sys.stdout.reconfigure(encoding='utf-8')
from common import WORK as base, AUDIO as audio, ffmpeg
from 장토막 import bake
ff = ffmpeg()
name, specs = sys.argv[1], sys.argv[2:]
dest = base / name
dest.mkdir(exist_ok=True)
SR = 44100
VIEW_W = json.loads((Path(__file__).resolve().parent / 'config.json').read_text(encoding='utf-8'))['viewport']['width']   # 화살표 자리(CSS px) → 프레임 px
lines, cues, motions, clicks, segs = [], [], [], [], []
def stamp(ms):
    ms = round(ms); m, s = divmod(ms, 60000); return f'{m:02}:{s // 1000:02}.{s % 1000:03}'
offset = 0.0
# 멈춰 늘리기(환경변수 HOLDS = JSON [{segment, at, ms, why}]): 그 take의 시각 at(ms, 녹화 시계)에 떠 있던 화면을 ms만큼 멈춰 두고, 그 뒤의 화면 · 말 · 움직임을 ms만큼 늦춘다.
# 말만 고친 문장이 녹화 때 문장보다 길 때, 다시 찍지 않고 늘어난 만큼 화면을 멈춰 소리와 맞춘다(영상 V-14 · 공통 C-6의 「합본에서 손봄」 — 07 검토8).
hp = os.environ.get('HOLDS')
holds = json.loads(Path(hp).read_text(encoding='utf-8')) if hp else []
hold_used = set()
# 빼기(환경변수 CUTS = JSON [{segment, from, to, why, cue?, jump?}]): 그 take의 [from, to) ms(녹화 시계)를 화면 · 말 · 움직임에서 함께 뺀다 — HOLDS의 반대.
# 말 없는 Codex 기다림을 줄이거나, 대본에서 덜어 낸 큐 · 문장을 다시 찍지 않고 덜 때 쓴다(영상 길 18 · 촬영준비 길 7, 07 · 06-2 길이 줄이기).
# 큐를 통째로 덮는 빼기는 그 큐가 큐 JSON(HYD_CUES)에서 지워져 있어야 하고, 큐의 말 일부를 덮는 빼기는 cue에 그 큐 id를 적고 음성 캐시 기록의 cuts
# (줄이기.py가 문장을 덜어 내며 남긴 자르기 전 음성의 자른 자리 — 그 뒤 문장바꾸기.py가 그 큐를 고치면 함께 옮긴다)와 같은 자리(큐 머리부터 잰 ms, 멈춰 늘리기 포함)여야 한다. 화살표 이동이 경계에 걸리거나, 빼는 동안 화살표 · 펜 그림 · 글상자가 바뀌거나,
# 빼는 동안 그은 강조가 뒤에 남거나, 빼기 앞뒤에 떠 있는 화면의 글 · 그림이 바뀌면 멈춘다 — 끊김 없이 이어지는 자리를 다시 고르거나, 알고도 두는 것이면 jump에 까닭을 적는다.
# wait: true(줄이기.py가 말 없는 Codex 기다림에 단다)면 오른쪽 Codex 칸의 진행 줄이 바뀌는 것은 견주지 않는다.
cp = os.environ.get('CUTS')
cutlist = json.loads(Path(cp).read_text(encoding='utf-8')) if cp else []
cut_used = set()
# 장 넘김(환경변수 TURNS = JSON [{segment, image?, stand?}] — 영상 V-5의 편집점): segment(장의 첫 take) 앞의 이음새를 넘긴다. 앞 화면이 흐려지며 어두워지고, 길잡이 그림(image — 다음 칸을
# 짚은 1920×1080 투명 PNG, 넘김그림.mjs가 펜 그림 정의로 만든다. 경로는 TURNS 파일의 폴더 기준)이 stand ms(기본 1000) 서 있는 동안 뒤 배경이 다음 화면으로 바뀐 뒤, 새 화면이 또렷해진다.
# image가 없으면 0.4초 겹쳐 녹인다(장 안에서 화면이 조금 튀는 자리 · 다시 찍어 끼운 구간 — 노션 encode.py의 ~x). 앞뒤 take의 화면은 같지 않아도 된다.
# hold(ms)를 주면 넘기지 않고, 이 구간 머리 hold ms 동안 앞 구간의 끝 화면을 멈춰 보인다(그동안의 말이 앞 화면을 설명할 때 — 노션 encode.py의 ~hold=ms). 소리는 그대로다.
# 넘김은 앞 take의 마지막 말 · 조작 0.1초 뒤와 다음 take의 첫 말 · 조작 0.2초 앞 사이에만 놓는다. 기본 길이 2.0초는 구간 쉼 2.3초(영상 V-14)에 꼭 들어가 길이가 그대로이고, 사이가 모자라면
# 모자란 만큼만 화면을 멈춰 늘린다(합성 기록 turns의 pad_ms). 말이 넘김에 걸리면(다시 산 음성이 길어짐) 멈춘다. 넘김마다 다섯 때의 그림을 <출력>/넘김/<구간>.jpg에 남긴다 — 작업자가 한 장씩 본다.
tp = os.environ.get('TURNS')
turnlist = json.loads(Path(tp).read_text(encoding='utf-8')) if tp else []
turn_by = {}
for q in turnlist:
    seg = q['segment']
    if set(q) - {'segment', 'image', 'stand', 'hold', 'ms', 'out', 'in'} or (q.get('hold') is not None and (q.get('image') or not 0 < q['hold'])) or seg in turn_by or seg not in [x.partition(':')[0] for x in specs[1:]]:
        raise RuntimeError(f'장 넘김: 모르는 칸이 있거나, 같은 구간이 둘이거나, 구간 목록의 둘째부터에 없는 구간: {q}')
    if q.get('image'):
        g = Image.open(Path(tp).parent / q['image'])
        if g.mode != 'RGBA' or g.size != (1920, 1080) or g.getchannel('A').getextrema()[0] != 0:
            raise RuntimeError(f"장 넘김 {seg}: 길잡이 그림이 1920×1080 투명 PNG가 아님: {q['image']} ({g.mode} {g.size})")
    turn_by[seg] = q
turns, prev = [], None   # prev = 앞 구간의 화면들(앞 화면이 사라지는 동안 쓴다)
ease = lambda u: (lambda x: x * x * (3 - 2 * x))(min(1.0, max(0.0, u)))
CHECK = os.environ.get('CUTS_CHECK') == '1'   # 1이면 빼기 자리의 문제를 모두 찍고 합성하지 않는다(줄이기.py로 자리를 고를 때)
EST = os.environ.get('ESTIMATE') == '1'       # 소리 없는 미리보기(머리말 ESTIMATE)
problems = []
cue_file = {c['id']: c['text'] for f in filter(None, os.environ.get('HYD_CUES', '').split(';')) for c in json.loads(Path(f).read_text(encoding='utf-8'))['cues']}
if cutlist and not cue_file:
    raise RuntimeError('빼기(CUTS)는 큐 JSON(HYD_CUES)과 함께 준다 — 통째로 뺀 큐가 대본에서 지워졌는지 그 파일로 본다')
norm = lambda s: ' '.join(s.split())


def drawn(d):   # 그림 층 기록(timing.json drawings — draw.mjs) 한 줄을 빼기 검사의 말로. 꼴은 셋이다: 펜 그림 {pen, op, ids?}, 글상자 {note: 띄운 줄 수(0이면 걷기)}, 그림 한 장 {image, op}
    if 'image' in d:
        return f"그림 한 장 {d['image']} {d['op']}({d['time']}ms)"
    if 'op' in d:
        return f"펜 그림 {d['op']} {d.get('ids') or ''}({d['time']}ms)"
    if 'note' in d:
        return f"글상자 {'걷기' if d['note'] == 0 else str(d['note']) + '줄 띄우기'}({d['time']}ms)"
    raise RuntimeError(f"그림 층 기록의 꼴을 모른다(draw.mjs note_가 남기는 펜 그림 · 글상자가 아님) — 큐 {d.get('cue')} {d.get('time')}ms: {d}")


def show(frames, at):   # 그 시각에 떠 있는 화면
    return [f for f, x in frames if x <= at][-1] if frames[0][1] <= at else frames[0][0]


def place(frames, lo, hi):   # 화면들을 [lo, hi) ms 안에서 concat 줄로
    out = []
    for i, (f, x) in enumerate(frames):
        a, b = max(x, lo), min(frames[i + 1][1] if i + 1 < len(frames) else hi, hi)
        if i + 1 < len(frames) and frames[i + 1][1] <= lo:
            continue
        if b > a:
            out += [f"file '{f.as_posix()}'", 'option framerate 1000', f'duration {(b - a) / 1000:.6f}']
    return out


def turn(q, A, B, B_first, B_end):   # 앞 구간 A(prev)와 다음 구간 B의 화면들 사이에 넘김을 놓는다 → (concat 줄, 앞 구간에서 덮는 ms, 다음 구간에서 덮는 ms, 멈춰 늘리는 ms, 길이)
    guide = Image.open(Path(tp).parent / q['image']) if q.get('image') else None
    OUT, STAND, IN = (q.get('out', 450), q.get('stand', 1000), q.get('in', 550)) if guide else (0, q.get('ms', 400), 0)   # 길이는 이음새마다 고른다(ms) — 기본은 길잡이 넘김 0.45 + 1.0 + 0.55초, 겹침 0.4초
    T = OUT + STAND + IN
    freeA, freeB = max(0.0, A['end'] - A['last'] - 100), max(0.0, min(B_first, B_end) - 200)
    tail = min(freeA, OUT or T / 2)
    head = min(freeB, T - tail)
    tail += min(freeA - tail, T - tail - head)
    pad = T - tail - head
    if tail > A['end'] - A['head']:
        raise RuntimeError(f"장 넘김 {q['segment']}: 앞 구간이 짧아 두 넘김이 겹친다")
    sharp, soft = {}, {}

    def S(f):
        return sharp.setdefault(f, Image.open(f).convert('RGB')) if f not in sharp else sharp[f]

    def F(f):   # 흐리고 어둡게 한 배경 — 앞뒤 화면의 글이 겹쳐 읽히지 않게
        if f not in soft:
            soft[f] = ImageEnhance.Brightness(S(f).filter(ImageFilter.GaussianBlur(16))).enhance(0.32)
        return soft[f]
    d = dest / '넘김'; d.mkdir(exist_ok=True)
    out, n, pics = [], round(T * 30 / 1000), []
    marks = [round(k * T / n) for k in range(n + 1)]
    for k in range(n):
        u = (marks[k] + marks[k + 1]) / 2
        fa, fb = show(A['frames'], min(A['end'] - tail + u, A['end'])), show(B, max(0.0, u - tail - pad))
        if guide is None:
            im = Image.blend(S(fa), S(fb), ease(u / T))
        else:
            im = Image.blend(S(fa), F(fa), ease(u / OUT)) if u < OUT else Image.blend(F(fb), S(fb), ease((u - OUT - STAND) / IN)) if u >= OUT + STAND else Image.blend(F(fa), F(fb), ease((u - OUT) / STAND))
            g = ease((u - OUT * 0.3) / (OUT * 0.7)) * (1 - ease((u - OUT - STAND) / (IN * 0.6)))
            im = Image.composite(guide.convert('RGB'), im, guide.getchannel('A').point(lambda a, g=g: round(a * g)))
        f = d / f"{q['segment']}_{k:03}.jpg"
        im.save(f, quality=92)
        out += [f"file '{f.as_posix()}'", 'option framerate 1000', f'duration {(marks[k + 1] - marks[k]) / 1000:.6f}']
        pics.append(im)
    sheet = Image.new('RGB', (5 * 640 + 40, 360), 'white')
    for i, k in enumerate((0, n // 4, n // 2, n * 3 // 4, n - 1)):
        sheet.paste(pics[k].resize((640, 360)), (i * 650, 0))
    sheet.save(d / f"{q['segment']}.jpg", quality=80)
    return out, tail, head, pad, T


for spec in specs:
    seg, _, cut = spec.partition(':')
    t = json.loads((base / seg / 'timing.json').read_text(encoding='utf-8'))
    if t.get('silent'):   # 말 없이 찍은 take에는 말 길이가 없고 그림이 숨겨져 있다 — 맞추기(맞춤.py)와 얹기(얹기.py)를 거친 take를 준다(합성.py가 한다)
        raise RuntimeError(f'{seg}: 말 없이 찍은 take(silent: true)다 — 맞추기를 거친 take를 준다(합성.py <편 폴더> <출력>이 맞추기 · 얹기를 거쳐 부른다)')
    hid = [d for d in t.get('drawings', []) + t.get('highlights', []) if d.get('hidden')]
    if hid:
        raise RuntimeError(f'{seg}: 숨긴 그림 기록 {len(hid)}개가 아직 얹히지 않았다 — 얹기.py로 얹은 take를 준다(합성.py가 한다)')
    end_ms = float(cut) if cut else ((t.get('result') or {}).get('cut') or t['duration'])
    hs = [h for h in holds if h['segment'] == seg]
    for h in hs:
        if not 0 < h['at'] < end_ms or h['ms'] <= 0:
            raise RuntimeError(f"{seg}: 멈춰 늘리기 자리가 구간 밖이거나 길이가 0 이하: {h}")
        hold_used.add(holds.index(h))
    cs = sorted([c for c in cutlist if c['segment'] == seg], key=lambda c: c['from'])
    for c in cs:
        cut_used.add(cutlist.index(c))
        if not 0 <= c['from'] < c['to'] <= end_ms:
            raise RuntimeError(f"{seg}: 빼기 자리가 구간 밖이거나 길이가 0 이하(구간은 0~{end_ms:.0f}ms): {c}")
        if any(c['from'] <= h['at'] < c['to'] for h in hs):
            raise RuntimeError(f"{seg}: 빼는 자리 안에 멈춰 늘리기가 있다 — 둘 중 하나를 옮긴다: {c}")
    for c0, c1 in zip(cs, cs[1:]):
        if c1['from'] < c0['to']:
            raise RuntimeError(f"{seg}: 빼기 두 자리가 겹친다: {c0} · {c1}")
    hsh = lambda x, hs=hs: x + sum(h['ms'] for h in hs if x > h['at'])   # 멈춰 늘리기만 — at 뒤의 것만 늦춘다(at에 떠 있던 화면이 늘어난다)
    sh = lambda x, hsh=hsh, cs=cs: hsh(x) - sum(min(max(x - c['from'], 0), c['to'] - c['from']) for c in cs)   # 빼는 자리 안의 시각은 그 자리 첫머리로 모인다
    if t['error'] and not cut:
        raise RuntimeError(f'{seg}: errored take needs an explicit cut point: {t["error"][:120]}')
    for a in t['actions']:
        if a['time'] < end_ms and a['time'] + a['duration'] > end_ms:
            raise RuntimeError(f'{seg}: cut {end_ms} splits speech {a["id"]}')
    # 빼는 자리가 화면을 끊김 없이 잇는지 — 화살표 자리 · 펜 그림 · 강조를 빼기 앞뒤로 견준다
    def ptr(x, t=t):
        done = [m for m in t['motions'] if m['end'] <= x]
        if done:
            m = max(done, key=lambda m: m['end']); return m['x'], m['y']
        first = min(t['motions'], key=lambda m: m['start'], default=None)
        return (first['from']['x'], first['from']['y']) if first else None
    for c in cs:
        f0, f1, what = c['from'], c['to'], []
        for m in t['motions']:
            if m['start'] < f0 < m['end'] or m['start'] < f1 < m['end']:
                problems.append(f"{seg}: 빼기 경계에 화살표 이동이 걸린다({m['start']}~{m['end']}ms) — 화살표가 멈춘 자리로 경계를 옮긴다: {c}")
        p0, p1 = ptr(f0), ptr(f1)
        if p0 and p1 and max(abs(p0[0] - p1[0]), abs(p0[1] - p1[1])) > 3:
            what.append(f'화살표가 ({p0[0]:.0f},{p0[1]:.0f}) → ({p1[0]:.0f},{p1[1]:.0f})로 뛴다')
        what += [drawn(d) for d in t.get('drawings', []) if f0 <= d['time'] < f1]
        what += [f"빼는 자리에서 그은 강조({h['cue']} {h['shape']} {h['start']}~{h['end']}ms)가 뒤에 남는다" for h in t.get('highlights', []) if f0 <= h['start'] < f1 and h['end'] > f1]
        if what and not c.get('jump'):
            problems.append(f"{seg}: 빼기 앞뒤 화면이 이어지지 않는다 — " + ' · '.join(what) + f" — 자리를 다시 고르거나 jump에 까닭을 적는다: {c}")
        c['_seen'] = what
    fr = sorted(t['frames'], key=lambda f: f['sourceTimestamp'])
    # 녹화 시계 0(첫 프레임을 받은 때) 이전에 만들어진 프레임 가운데 마지막 하나만 시작 화면으로 쓴다. 그보다 앞선 것은 녹화 밖에서
    # 화면 상태를 되돌리기 전의 화면이다. 모두 시각 0에 두면 1ms짜리로 남아 이음새의 30fps 표본에 뽑혔다
    # (통합 668.183초 m05-6→7, 실전 112.100초 r06-2→3, 앞뒤 차 4.55 · 2.36). 버린 수는 합성 기록 segments.dropped_prestart에 남긴다.
    pre = [f for f in fr if f['sourceTimestamp'] * 1000 - t['start'] <= 0]
    dropped = max(0, len(pre) - 1)
    fr = fr[dropped:]
    times = [max(0.0, f['sourceTimestamp'] * 1000 - t['start']) for f in fr]
    keep = [(f, x) for f, x in zip(fr, times) if x < end_ms]
    # 빼기 앞뒤에 떠 있는 화면을 견준다 — 화살표 둘레 밖에서 글 · 그림이 바뀌면(빼는 동안 터미널 출력이 뜨거나 파일이 열림) 말과 화면이 어긋날 수 있어 멈춘다.
    # 빼기마다 앞(왼쪽) · 뒤(오른쪽) 화면과 바뀐 자리(빨간 테두리)를 <출력>/빼기이음/에 남긴다 — 작업자가 한 장씩 본다.
    for n, c in enumerate(cs):
        shown = lambda x: max([k for k in keep if k[1] <= x], key=lambda k: k[1])[0]
        A0, B0 = (Image.open(base / seg / shown(x)['file']).convert('L') for x in (c['from'], min(c['to'], end_ms - 1)))
        d = np.abs(np.asarray(A0, np.int16) - np.asarray(B0, np.int16)) > 40
        if c.get('wait'):   # 말 없는 Codex 기다림을 줄인 자리는 오른쪽 Codex 칸의 진행 줄이 바뀌는 것이 당연하다 — 그 칸 밖만 견준다
            d[:, int(A0.width * 1340 / 1920):] = False
        for p in (ptr(c['from']), ptr(c['to'])):
            if p:
                sx = A0.width / VIEW_W; px, py = int(p[0] * sx), int(p[1] * sx)
                d[max(0, py - 40):py + 60, max(0, px - 40):px + 50] = False
        ys, xs = np.nonzero(d)
        if len(ys) > 400:
            box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
            c['_seen'] = c.get('_seen', []) + [f'화면 글이 바뀐다(바뀐 점 {len(ys)}개, 자리 {box})']
            if not c.get('jump'):
                problems.append(f"{seg}: 빼기 앞뒤에 화면 글 · 그림이 바뀐다(바뀐 점 {len(ys)}개, 자리 {box}) — 빼는 동안 일어난 화면 변화가 말과 어긋나지 않는지 {dest.name}/빼기이음/ 그림으로 보고, 괜찮으면 jump에 까닭을 적는다: {c}")
        sheet = Image.new('RGB', (1920, 560), 'white')
        for i, im in enumerate((A0, B0)):
            sheet.paste(im.convert('RGB').resize((950, 534)), (i * 970, 26))
        if len(ys) > 400:
            dr = ImageDraw.Draw(sheet); k = 950 / A0.width
            dr.rectangle((970 + box[0] * k, 26 + box[1] * k, 970 + box[2] * k, 26 + box[3] * k), outline='red', width=3)
        (dest / '빼기이음').mkdir(exist_ok=True)
        sheet.save(dest / '빼기이음' / f"{seg}_{c['from']:.0f}.jpg", quality=80)
    for c in cs:   # 빼는 자리 안의 프레임은 버리고, to에 떠 있던 프레임(자리 안 마지막 프레임)만 to에 다시 둔다 — 빼기 뒤 첫 화면이 된다
        inside = [k for k in keep if c['from'] <= k[1] < c['to']]
        keep = [k for k in keep if not c['from'] <= k[1] < c['to']]
        if inside and c['to'] < end_ms and not any(k[1] == c['to'] for k in keep):
            keep = sorted(keep + [(inside[-1][0], float(c['to']))], key=lambda k: k[1])
    if turn_by:
        shots, E, head = [(base / seg / f['file'], sh(x)) for f, x in keep], sh(end_ms), 0.0
        # 이 take에서 말 · 조작 · 강조 · 그림이 있는 때(합본 시계로 옮긴 ms). 녹화를 시작하기 전에 띄운 그림의 기록(녹화 시계 밖)은 세지 않는다
        when = [(a['time'], a['time'] + a['duration']) for a in t['actions']] + [(a['actionStart'], a.get('actionEnd') or a['actionStart']) for a in t['actions'] if a.get('actionStart') is not None]
        when += [(m['start'], m['end']) for m in t['motions']] + [(h['start'], h['end']) for h in t.get('highlights', []) if h['start'] is not None] + [(x['time'], x['time']) for x in t.get('drawings', [])]
        when = [(a, b) for a, b in when if 0 <= a < end_ms and not any(c['from'] <= a and b is not None and b <= c['to'] for c in cs)]
        if seg in turn_by and turn_by[seg].get('hold') is not None:   # 이 구간 머리 동안 앞 구간 끝 화면을 멈춰 보인다
            head = min(float(turn_by[seg]['hold']), E)
            lines += [f"file '{prev['frames'][-1][0].as_posix()}'", 'option framerate 1000', f'duration {head / 1000:.6f}']
            turns.append({'segment': seg, 'from': offset, 'to': offset + head, 'hold_ms': round(head), 'ms': head})
        elif seg in turn_by:
            q = turn_by[seg]
            add, tail, head, pad, T = turn(q, prev, shots, min([sh(a) for a, _ in when], default=E), E)
            lines[prev['at']:] = place(prev['frames'], prev['head'], prev['end'] - tail) + add
            turns.append({'segment': seg, 'from': offset - tail, 'to': offset - tail + T, 'tail_ms': round(tail), 'head_ms': round(head), 'pad_ms': round(pad), 'ms': T, **({'image': q['image']} if q.get('image') else {})})
            offset += pad
        prev = {'at': len(lines), 'frames': shots, 'head': head, 'end': E, 'last': max([sh(b) for _, b in when if b is not None and b <= end_ms], default=0.0)}
        if seg in turn_by:
            lines += place(shots, head, E)
            keep = []   # 아래에서 다시 쓰지 않는다
    for i, (f, x) in enumerate(keep):
        nxt = keep[i + 1][1] if i + 1 < len(keep) else end_ms
        if sh(nxt) - sh(x) <= 0:   # 다음 화면과 같은 때에 선 화면은 보이지 않는다 — 1ms로 늘려 넣으면 그만큼 화면이 소리보다 밀렸다(07덧 어림 176장 · 0.18초, place()와 같게 뺀다)
            continue
        lines += [f"file '{(base / seg / f['file']).as_posix()}'", 'option framerate 1000', f'duration {(sh(nxt) - sh(x)) / 1000:.6f}']
    for a in t['actions']:
        if a['time'] >= end_ms:
            continue
        if a.get('어림') and not EST:
            raise RuntimeError(f"{seg} {a['id']}: 글자 수로 어림해 맞춘 말이다 — 소리 없는 미리보기(합성.py --어림, ESTIMATE=1)로만 굽는다. 음성을 산 뒤 다시 맞춰 굽는다")
        a0, a1 = a['time'], a['time'] + a['duration']
        ov = [(c, max(a0, c['from']), min(a1, c['to'])) for c in cs if max(a0, c['from']) < min(a1, c['to'])]
        if any(x0 <= a0 and x1 >= a1 for _, x0, x1 in ov):   # 큐를 통째로 뺀다 — 대본 · 큐 JSON에서도 지워져 있어야 한다
            if a['id'] in cue_file:
                raise RuntimeError(f"{seg} {a['id']}: 빼기가 이 큐의 말을 통째로 덮는데 큐 JSON(HYD_CUES)에 아직 있다 — 대본에서 지우고 큐 파일을 다시 만든다")
            continue
        g, expect = offset + sh(a0), None
        if ov:   # 큐의 말 일부를 뺀다 — 줄이기.py가 음성 캐시에 남긴 자른 자리(원래 음성의 ms)와 길이가 같아야 한다
            if a.get('어림'):
                raise RuntimeError(f"{seg} {a['id']}: 빼기가 어림 말의 일부를 덮는다 — 말 없이 찍은 take의 빼기는 맞추기가 정한다(CUTS에 적지 않는다)")
            meta = json.loads((audio / (a['id'] + '.json')).read_text(encoding='utf-8'))
            rec = meta.get('cuts') or []
            if any(c.get('cue') != a['id'] for c, _, _ in ov):
                raise RuntimeError(f"{seg} {a['id']}: 빼기가 이 큐의 말 일부를 덮는데 그 빼기의 cue가 이 큐가 아니다 — 문장을 덜 때는 줄이기.py가 만든 빼기를 쓰고, 큐 사이 쉼만 뺄 때는 말에 걸리지 않게 자리를 고른다")
            if len(rec) != len(ov):
                raise RuntimeError(f"{seg} {a['id']}: 음성 캐시의 자른 자리 수({len(rec)})가 이 큐에 걸린 빼기 수({len(ov)})와 다르다 — 줄이기.py로 그 문장을 덜어 낸다")
            for (c, x0, x1), r in zip(ov, sorted(rec, key=lambda r: r['from_ms'])):
                y0, y1 = hsh(x0) - hsh(a0), hsh(x1) - hsh(a0)
                if abs(y0 - r['from_ms']) > 30 or abs(y1 - r['to_ms']) > 30:
                    raise RuntimeError(f"{seg} {a['id']}: 빼는 자리 {y0:.0f}~{y1:.0f}ms(큐 머리부터)가 음성에서 자른 자리 {r['from_ms']}~{r['to_ms']}ms와 다르다")
            text = meta['before_cuts']['text']
            for r in rec:
                if text.count(r['drop']) != 1:
                    raise RuntimeError(f"{seg} {a['id']}: 덜어 낸 문장이 자르기 전 글에 한 번이 아니다: {r['drop'][:60]}")
                text = text.replace(r['drop'], '', 1)
            if norm(text) != norm(meta['text']):
                raise RuntimeError(f"{seg} {a['id']}: 자르기 전 글에서 덜어 낸 문장을 뺀 글이 음성 캐시의 지금 글과 다르다")
            expect = meta['before_cuts']['duration_ms'] - sum(r['to_ms'] - r['from_ms'] for r in rec)
        # 조작 시각은 녹화 시계 그대로 옮긴다(멈춰 늘리기 · 빼기를 거친 합본 시각 — 합성 기록 cue_timeline)
        cues.append({**a, 'segment': seg, 'g': g, 'cut_ms': sum(x1 - x0 for _, x0, x1 in ov), 'cut_expect_ms': expect,
                     'm': {k: offset + sh(a[k]) for k in ('actionStart', 'actionEnd', 'commit') if a.get(k) is not None}})
        if a.get('어림'):   # 음성이 없다 — 자막 글은 맞추기가 넣은 큐 파일 글, 길이는 어림 그대로
            continue
        # 자막 글은 지금 음성 캐시의 글이다. 녹화 뒤 음성만 다시 산 큐(녹화 때 글과 다름 — 문장을 덜어 낸 큐도)는 큐 JSON(HYD_CUES)의 글과 같아야 하고,
        # 아니면 멈춘다. 그 큐는 아래에서 녹화 때와 같은 시작에 넣고, 녹화 때 문장(덜어 낸 만큼 뺀 길이)보다 0.1초 넘게 길면 멈춘다(take timing의 옛 글로 자막을 만들던 결함, m05-610).
        meta_now = json.loads((audio / (a['id'] + '.json')).read_text(encoding='utf-8'))
        now = meta_now['text']
        if now != a['text']:
            if cue_file.get(a['id']) != now:
                raise RuntimeError(f"{seg} {a['id']}: 음성 캐시의 글이 녹화 때와 다르고, 큐 JSON(환경변수 HYD_CUES)의 글과도 맞지 않음 — 큐 JSON · 음성을 맞춘 뒤 합성한다")
            cues[-1].update(text=now, recached=True)
        elif ov:
            raise RuntimeError(f"{seg} {a['id']}: 말 일부를 뺐는데 음성 캐시의 글이 녹화 때 글 그대로다")
        elif abs(meta_now['duration_ms'] - a['duration']) > 60:
            # 글은 그대로이고 길이만 바뀐 음성(문장바꾸기.py의 쉼 늘리기) — 다시 산 음성처럼 다음 말까지의 자리를 재고 자막 길이를 지금 음성으로 고친다.
            # 이 갈래가 없으면 자막 끝이 녹화 때 길이로 남고 길이 검사를 건너뛴다(06-2 wo0756 화면 대조 고침에서 찾음).
            cues[-1].update(recached=True)
    for m in t['motions']:
        if m['end'] <= end_ms:
            v = [x for x in times if m['start'] <= x <= m['end']]
            g = [b - a for a, b in zip([m['start']] + v, v + [m['end']])]
            motions.append({'segment': seg, 'start_ms': round(offset + sh(m['start'])), 'duration_ms': m['end'] - m['start'], 'planned_ms': m.get('planned_ms'), 'frames': len(v), 'max_gap_ms': round(max(g))})
    st = json.loads((base / seg / 'end-state.json').read_text(encoding='utf-8'))
    segs.append({'segment': seg, 'used_ms': end_ms, 'recorded_ms': t['duration'], 'error': t['error'], 'end_url': st['url'], 'dropped_prestart': dropped,
                 **({'held': [{'at': h['at'], 'ms': h['ms']} for h in hs]} if hs else {}),
                 **({'cut': [{'from': c['from'], 'to': c['to'], 'at': stamp(offset + sh(c['from'])), 'why': c.get('why'), **({'jump': c['jump'], 'seen': c['_seen']} if c.get('jump') else {})} for c in cs]} if cs else {})})
    offset += sh(end_ms)
if len(hold_used) != len(holds):
    raise RuntimeError('구간 목록에 없는 멈춰 늘리기: ' + json.dumps([h for i, h in enumerate(holds) if i not in hold_used], ensure_ascii=False))
if len(cut_used) != len(cutlist):
    raise RuntimeError('구간 목록에 없는 빼기: ' + json.dumps([c for i, c in enumerate(cutlist) if i not in cut_used], ensure_ascii=False))
if problems or CHECK:
    print('\n'.join(problems) or '빼기 자리 문제 없음', f'\n(빼기 {len(cutlist)}곳 · 문제 {len(problems)} · 합본 길이 {offset / 60000:.2f}분)')
    sys.exit(1 if problems else 0)
for c in st['clicks']:
    clicks.append({'x': c['x'], 'y': c['y'], 'dx': round(c['px'] - c['x'], 2), 'dy': round(c['py'] - c['y'], 2), 'gliding': c.get('gliding')})
# 마지막 프레임의 duration은 다음 항목이 있어야 지켜진다. 끝에 같은 그림을 한 번 더 넣되 option framerate가 빠지면 ffmpeg가 무시해
# 마지막 정지 화면만큼 영상이 잘린다(v10 14.7초 · v11 6.6초, 끝인사 동안 화면이 멈춰 프레임이 없음).
lines += [lines[-3], 'option framerate 1000']
(dest / 'frames.concat').write_text('\n'.join(lines) + '\n', encoding='utf-8')
total = offset / 1000
cursor = 0
with wave.open(str(dest / 'narration.wav'), 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    # 음성 교체(환경변수 VOICE_OVERRIDES = JSON [{segment, time, file}]): 녹화한 문장 자리에 고친 문장을 넣는다.
    # 고친 문장이 원래 문장이 끝나던 시점에 끝나도록 오른쪽에 맞춘다(조작이 말 직후에 그대로 온다). 원래보다 길면 멈춘다.
    ovp = os.environ.get('VOICE_OVERRIDES')
    ov = json.loads(Path(ovp).read_text(encoding='utf-8')) if ovp else []
    if EST and ov:
        raise RuntimeError('어림 굽기(ESTIMATE=1)는 음성 교체(VOICE_OVERRIDES)를 받지 않는다 — 교체는 산 음성으로 합칠 때 준다')
    used = set()
    for i, a in enumerate(cues):
        # 고친 음성이 녹화 때 문장보다 길어도 다음 말 0.3초 전까지는 된다(그 뒤로 넘으면 두 말이 겹치거나 붙는다). 끝 큐는 영상 끝까지.
        room = (round(cues[i + 1]['g'] / 1000 * SR) if i + 1 < len(cues) else round(total * SR)) - round(a['g'] / 1000 * SR) - SR * 3 // 10
        src, s, pcm = audio / (a['id'] + '.mp3'), round(a['g'] / 1000 * SR), None
        hit = [i for i, o in enumerate(ov) if o['segment'] == a['segment'] and abs(o['time'] - a['time']) < 5]
        if a.get('어림'):   # 어림 말 — 그 길이만큼 소리 없는 자리(겹침 · 넘김 검사는 산 음성과 같은 셈으로 돈다)
            pcm = b'\0\0' * round(a['duration'] / 1000 * SR)
        elif hit:
            o = ov[hit[0]]; used.add(hit[0])
            src = (Path(ovp).parent / o['file']).resolve()
            pcm = subprocess.check_output([ff, '-v', 'error', '-i', str(src), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'])
            n, orig = len(pcm) // 2, round(a['duration'] / 1000 * SR)
            if n > max(orig + SR // 10, room):
                raise RuntimeError(f"Override longer than recorded speech and runs into the next cue: {a['segment']} {a['id']} {n / SR:.2f}s > {orig / SR:.2f}s (room {room / SR:.2f}s)")
            s += max(0, orig - n); a['override'] = o['file']
        elif a.get('recached'):
            pcm = subprocess.check_output([ff, '-v', 'error', '-i', str(src), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'])
            n, orig = len(pcm) // 2, round((a['duration'] - a['cut_ms']) / 1000 * SR)   # 문장을 덜어 낸 큐는 덜어 낸 만큼 짧아야 한다
            if n > max(orig + SR // 10, room):
                raise RuntimeError(f"다시 산 음성이 다음 말 0.3초 전을 넘음: {a['segment']} {a['id']} {n / SR:.2f}s > 남은 자리 {room / SR:.2f}s (녹화 때 문장 {orig / SR:.2f}s)")
            if a['cut_expect_ms'] is not None and abs(n / SR * 1000 - a['cut_expect_ms']) > 60:
                raise RuntimeError(f"문장을 덜어 낸 음성의 길이가 자르기 전 길이에서 자른 만큼 뺀 값과 다름: {a['segment']} {a['id']} {n / SR * 1000:.0f}ms ≠ {a['cut_expect_ms']}ms")
            a['duration'] = round(n / SR * 1000)   # 시작은 녹화 때 그대로 — 조작 시점이 큐 시작에서 잰 대사 속 구절 자리라서(m05-610: 고친 곳은 끝 문장, 조작은 앞 3.7초)
        if s < cursor:
            raise RuntimeError('Overlapping speech ' + a['id'])
        w.writeframesraw(b'\0\0' * (s - cursor))
        if pcm is None:
            pcm = subprocess.check_output([ff, '-v', 'error', '-i', str(src), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'])
        if EST:   # 어림 판은 소리가 없다 — 산 음성이 있는 큐(말이 구워진 take · 엮은 장면)도 그 길이만큼 자리만 잡는다
            pcm = bytes(len(pcm))
        w.writeframesraw(pcm); cursor = s + len(pcm) // 2
        for q in turns:   # 말이 넘김에 걸리면 길잡이 그림 위에서 말이 이어지거나 잘려 들린다
            if 'hold_ms' not in q and s / SR * 1000 < q['to'] and cursor / SR * 1000 > q['from']:
                raise RuntimeError(f"장 넘김 {q['segment']}({stamp(q['from'])}~{stamp(q['to'])})에 말 {a['id']}({stamp(s / SR * 1000)}~{stamp(cursor / SR * 1000)})이 걸림 — 다시 산 음성이 길면 HOLDS로 그 자리 화면을 멈춰 늘린다")
    if len(used) != len(ov):
        raise RuntimeError('Unmatched voice overrides: ' + json.dumps([o for i, o in enumerate(ov) if i not in used], ensure_ascii=False))
    w.writeframesraw(b'\0\0' * max(0, round(total * SR) - cursor))
mp4 = dest / f'{name}_안치윤_1080p.mp4'
# 굽기는 장토막.py 한 길이다 — 장마다 구운 화면 토막을 보관함에서 다시 쓰거나 새로 굽고, 말은 통째로 aac로 구워 장 이름과 함께 싼다(토막 · 이음새 · 소리 디코드 검사 포함).
# 장 정보는 합성.py가 환경변수 CHAPTERS(json 파일)로 준다 — 이 파일을 합성.py 밖에서 부르지 않는다.
if not os.environ.get('CHAPTERS'):
    raise RuntimeError('장 정보(환경변수 CHAPTERS)가 없다 — encode.py는 합성.py가 부른다(합성.py <편 폴더> <출력>)')
bake(dest / 'frames.concat', dest / 'narration.wav', mp4, json.loads(Path(os.environ['CHAPTERS']).read_text(encoding='utf-8')), ff)
# 끝까지 디코드된다고 길이가 맞는 것은 아니다(v10 · v11 첫 합성이 끝인사를 잘라 먹고도 통과). 영상 · 음성 각각 스트림 길이(표본 길이의 합)를 재서 구간 합계와 비교한다.
# ffmpeg -c copy의 마지막 time=은 마지막 패킷의 시작이라 화면을 실제보다 0.07초쯤 짧게 재어, 맞는 영상이 걸리거나 겨우 지났다(12-03 06-2 0.10초 · 07 0.086초).
probe = Path(ff).with_name('ffprobe' + Path(ff).suffix)
for stream in ('v', 'a'):
    got = float(subprocess.run([str(probe), '-v', 'error', '-select_streams', stream, '-show_entries', 'stream=duration', '-of', 'csv=p=0', str(mp4)],
                               capture_output=True, text=True, check=True).stdout.strip())
    if abs(got - offset / 1000) > 0.1:
        raise RuntimeError(f'{mp4.name}: {stream} stream {got:.2f}s != segments {offset / 1000:.2f}s')
(dest / '자막.srt').write_text('\n\n'.join(f"{i+1}\n00:{stamp(a['g']).replace('.', ',')} --> 00:{stamp(a['g'] + a['duration']).replace('.', ',')}\n{a['text']}" for i, a in enumerate(cues)) + '\n', encoding='utf-8')
if EST:   # 소리 없는 미리보기 — 큐 글을 어림 시각에 자막 칸(mov_text)으로 싼다. 다시 뽑은 자막 글 · 장 수가 넣은 것과 다르면 멈춘다
    tmp = mp4.with_name(mp4.stem + '.자막넣는중.mp4')
    subprocess.run([ff, '-v', 'error', '-y', '-i', str(mp4), '-i', str(dest / '자막.srt'), '-map', '0', '-map', '1', '-c', 'copy', '-c:s', 'mov_text',
                    '-metadata:s:s:0', 'language=kor', '-movie_timescale', '1000', str(tmp)], check=True)
    back = subprocess.run([ff, '-v', 'error', '-i', str(tmp), '-map', '0:s:0', '-f', 'srt', '-'], capture_output=True, check=True).stdout.decode('utf-8')
    got = [b.split('\n', 2)[2].strip() for b in back.replace('\r', '').strip().split('\n\n')]
    nch = [len(json.loads(subprocess.run([str(probe), '-v', 'error', '-show_chapters', '-of', 'json', str(f)], capture_output=True, check=True).stdout)['chapters']) for f in (mp4, tmp)]
    if got != [a['text'] for a in cues] or nch[0] != nch[1]:
        raise RuntimeError(f'{mp4.name}: 자막 칸을 싼 판에서 다시 뽑은 자막 {len(got)}개 · 장 {nch[1]}개가 넣은 자막 {len(cues)}개 · 장 {nch[0]}개와 다르다 ({tmp})')
    os.replace(tmp, mp4)
rows = []
for i, a in enumerate(cues):
    r = {'id': a['id'], 'speech': [stamp(a['g']), stamp(a['g'] + a['duration'])], **({'recached': True} if a.get('recached') else {}), **({'cut_ms': a['cut_ms']} if a['cut_ms'] else {})}
    if a.get('actionStart') is not None:
        m = a['m']
        r['action'] = [stamp(m['actionStart']), stamp(m['actionEnd']) if 'actionEnd' in m else None]
        r['commit'] = stamp(m['commit']) if m.get('commit') else None
        r['commit_before_speech_end_ms'] = round(a['g'] + a['duration'] - m['commit']) if m.get('commit') else None
        nxt = cues[i + 1] if i + 1 < len(cues) else None
        if nxt and 'actionEnd' in m:
            r['next_speech_after_action_ms'] = round(nxt['g'] - m['actionEnd'])
    rows.append(r)
gaps = [m['max_gap_ms'] for m in motions]
report = {'output': mp4.name, 'duration_s': round(total, 3), 'source': '1920x1080 JPEG85 screencast, UI 150%', 'output_fps': 30,
          'segments': segs, 'speech_cues': len(cues), 'cue_timeline': rows, 'clicks': clicks,
          'motion_summary': {'count': len(motions), 'max_gap_ms_max': max(gaps, default=0), 'over_100ms': [m for m in motions if m['max_gap_ms'] >= 100]},
          'motions': motions, 'decode': 'passed', 'voice': '어림 — 소리 없음(말 길이는 글자 수로 어림, 자막 칸에 큐 글)' if EST else '안치윤 (기존 캐시 재사용, 신규 생성 0)',
          'not_verified': ['직접 청취(도구 없음)', '스크롤 조작(이 구간에 없음)', '사용자 재생 확인']}
if turns:
    report['turns'] = [{**q, 'from': stamp(q['from']), 'to': stamp(q['to'])} for q in turns]
(dest / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k: report[k] for k in ['duration_s', 'speech_cues', 'motion_summary', 'segments']}, ensure_ascii=False, indent=1))
print(json.dumps(clicks))
