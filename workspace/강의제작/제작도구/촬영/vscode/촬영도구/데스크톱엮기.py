"""데스크톱 장면(웹 VS Code로 찍을 수 없는 실제 PC 화면 — 클래스룸에서 받기 · 압축 풀기 · 데스크톱 VS Code로 폴더 열기 · 신뢰)의 녹화(mkv — 사진엮기.py가 사진으로
만든 것, 또는 ffmpeg gdigrab 녹화)를 그 큐들의 음성에 맞춰 엮어, encode.py가 그대로 읽는 take 폴더(1920×1080 프레임 · timing.json · end-state.json)를 만든다
(영상 V-13 · V-14, 촬영준비 「데스크톱 장면」). 합성.py가 take 목록의 `=<엮기 json>` 줄마다 부른다.
사용(Git Bash, 이 폴더에서 — 경로는 저장소 루트 기준):
  FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 데스크톱엮기.py <엮기.json> --어림                 — 음성을 사기 전 미리보기(합성.py --어림이 부른다). 닻 큐의 음성이 하나라도 없으면
    말 길이를 글자 수 × 133ms로 어림해 엮고 take 이름에 「-어림」을 붙인다(말 기록에 어림: true — 소리 없는 미리보기로만 굽힌다). 음성이 다 있으면 어림하지 않는다
  FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 데스크톱엮기.py <엮기.json>                       — take를 만든다. 입력(이 도구 · 엮기.json · 녹화 · 닻 큐의 음성 기록과 말시각 ·
    큐 파일의 큐 차례 · ffmpeg 판 · numpy/Pillow 판 — 얹기.py 손질지문)이 같고 엮기.json에 적은 쓴 파일이 그대로면 다시 엮지 않고, 아니면 같은 이름 폴더를 지우고
    같은 입력에서 같은 바이트로 다시 만든다(합성.py가 합칠 때마다 부른다)
  FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 데스크톱엮기.py --훑기 <녹화> [x,y,w,h] <그림 폴더>  — 닻을 고르려고: 화면이 바뀐 때와 자리를 찍고 그때마다 그림을 남긴다
엮기.json = {"rec": 녹화, "take": 만들 take 이름, "cues": 그 편의 큐 파일, "crop": [x, y, w, h](16:9 — 작업 표시줄 · 가장자리를 뺀 자리, 1920×1080으로 맞춘다),
             "anchors": [{"cue": 큐 id, "at": "발화 속 구절", "ms": 그 구절을 말할 때 보일 녹화 시각(조작이 일어나는 때)}, …], "lead_ms"?, "tail_ms"?, "gap_ms"?, "keep_ms"?}
  사진엮기.py가 장면 json에서 이 파일을 쓴다(녹화를 직접 엮을 때만 손으로 쓴다).
- 닻은 큐마다 하나 이상, 녹화 시각과 큐 차례가 모두 앞에서 뒤로다. 큐는 큐 파일의 차례 그대로 이어져야 한다. 구절의 말 시각은 말시각(닻셈.py 말시각_파일 — <work>/말시각/<큐>@<음성 sha256 앞 16자>.json)에서 읽는다.
- 이웃한 두 닻 사이에 들어야 할 말 길이(같은 큐면 두 구절 사이, 다른 큐면 앞 큐 남은 말 + 큐 사이 쉼 gap_ms(기본 1300 — 영상 V-14) + 뒤 구절까지)보다
  녹화가 길면, 화면이 그대로인 동안(바뀐 점 STILL 이하가 이어진 때)만 앞뒤 keep_ms(기본 400)를 남기고 가운데를 덜어 낸다 — 화면이 바뀌는 동안은 자르지 않는다.
  녹화가 짧으면 그 사이에서 화면이 그대로인 때(뒤 닻에 가장 가까운 곳)를 멈춰 늘린다. 첫 닻 앞은 lead_ms(기본 1900 — 다른 take의 머리) + 첫 구절,
  끝 닻 뒤는 남은 말 + tail_ms(기본 600)다.
- 멈추는 때: 큐 파일 · 음성 · 말 시각이 없음, 구절이 발화에 없음, 닻 차례가 어긋남, 같은 큐 안의 두 닻 사이를 화면이 바뀌는 동안이라 다 덜어 내지 못함(말이 조작과 어긋난다),
  늘릴 자리에 화면이 그대로인 때가 없음, crop이 16:9가 아님.
- 남기는 것: <work>/<take>/(frames · timing.json · end-state.json · 엮기.json(입력 지문 · 쓴 파일 sha256 · 쓴 값 · 덜어 낸 자리 · 늘린 자리 · 큐마다 말 시작과 큐 사이) · 엮기확인.jpg(닻마다 그 시각 앞뒤,
  덜어 낸 자리마다 앞뒤)) · <work>/사용자녹화/첫프레임_<take>.png(이 장면의 첫 화면 — 앞 장의 펜 그림을 이 화면 위에 그릴 때 segs의 그림 경로로 준다)."""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
from common import ROOT, WORK, AUDIO, ffmpeg as find_ffmpeg
from 닻셈 import 말시각_파일, REC
from 얹기 import 손질지문, 손질그대로                   # 입력이 같으면 다시 엮지 않는다 — 지문 셈은 얹기.py 한 곳(굽기전 손질과 같다)
FPS, W, H, SW, SH = 30, 1920, 1080, 480, 270            # 프레임 · 바뀜을 재는 작은 크기(1/4)
DT = 1000 / FPS
STILL = 12                                              # 작은 크기에서 바뀐 점이 이 수 이하면 화면이 그대로다(입력 커서 깜박임 6점 · 작은 표시 9점 — 시험2 실측)
NOISE = 6                                               # 「그대로」는 그 동안의 첫 프레임과 점마다 이 값 이하로 견준다 — 한 동안 안의 어느 두 프레임도 12를 넘게 다르지 않다(덜어 낸 자리 앞뒤 검사의 문턱)
SEEN = 3                                                # 프레임을 새로 쓸지는 색(RGB)마다 이 값 넘게 다른 점으로 본다. 회색 12로 보던 동안 옅은 띠와 겹쳐 녹임의 끝이 「그대로」로 빠져, 앞 그림의 옅은 자국이 말하는 내내 남았다(7회차)
                                                        # — 사진으로 만든 녹화의 멈춘 화면은 어느 색도 3을 넘게 다르지 않다(실측)

FONT = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 15)              # 확인 그림의 글씨(이 PC 전용 도구)

def fail(msg):
    sys.exit(f'데스크톱 엮기 멈춤: {msg}')


def ffmpeg():
    return find_ffmpeg()                                # 환경변수 FFMPEG(common.py)


def frames(rec, crop, w, h, pix):   # 녹화를 30fps로 고르게 · crop · 크기를 맞춰 한 장씩
    x, y, cw, ch = crop
    p = subprocess.Popen([ffmpeg(), '-v', 'error', '-i', str(rec), '-vf', f'fps={FPS},crop={cw}:{ch}:{x}:{y},scale={w}:{h}:flags=lanczos',
                          '-f', 'rawvideo', '-pix_fmt', pix, '-'], stdout=subprocess.PIPE)
    n = w * h * (3 if pix == 'rgb24' else 1)
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape((h, w, 3) if pix == 'rgb24' else (h, w))
        if p.wait():
            fail(f'ffmpeg가 녹화를 끝까지 읽지 못했다(끝 코드 {p.returncode}): {rec}')
    finally:                                            # 읽는 쪽이 일찍 멈추면(끝 말 뒤) ffmpeg를 먼저 끈다
        if p.poll() is None:
            p.kill(); p.wait()
        p.stdout.close()


def changes(rec, crop):   # 프레임마다 (앞 프레임과 바뀐 점 수, 화면이 그대로인가) — 그대로는 그 동안의 첫 프레임과 견준다(조금씩 쌓이는 느린 변화도 바뀜으로 센다)
    out, prev, ref = [], None, None
    for g in frames(rec, crop, SW, SH, 'gray'):
        g = g.astype(np.int16)
        n = 0 if prev is None else int((np.abs(g - prev) > 12).sum())
        same = ref is not None and int((np.abs(g - ref) > NOISE).sum()) <= STILL
        if not same:
            ref = g
        out.append((n, same))
        prev = g
    return out


def skim(rec, crop, folder):   # --훑기: 바뀐 묶음(0.5초 넘게 쉬면 나눔)마다 시각 · 점 수 · 그림
    ch = changes(rec, crop)
    folder.mkdir(parents=True, exist_ok=True)
    groups, cur = [], None
    for k, (n, _) in enumerate(ch):
        if n <= STILL:
            continue
        if cur and (k - cur[1]) * DT <= 500:
            cur[1], cur[2] = k, max(cur[2], n)
        else:
            cur = [k, k, n]; groups.append(cur)
    want = {g[0] - 1 for g in groups} | {g[1] + 1 for g in groups}
    for k, im in enumerate(frames(rec, crop, 640, 360, 'rgb24')):
        if k in want:
            Image.fromarray(im).save(folder / f'{round(k * DT):06d}ms.jpg', quality=80)
    print(f'프레임 {len(ch)}개 · {len(ch) * DT / 1000:.1f}초. 바뀐 묶음(시작 ~ 끝 ms, 가장 많이 바뀐 점) — 그림은 {folder} 의 <ms>.jpg(묶음 바로 앞 · 바로 뒤):')
    for a, b, n in groups:
        print(f'  {round(a * DT):7d} ~ {round(b * DT):7d}  {n:6d}점')


def 어림할까(spec, 어림):   # 어림으로 엮을 것인가 — 음성 전 미리보기이고 닻 큐의 음성이 하나라도 없을 때. 합성.py도 이 셈으로 take 이름을 안다
    return 어림 and not all((AUDIO / f"{a['cue']}.json").is_file() for a in spec['anchors'])


def 엮은이름(spec, 어림=False):
    return spec['take'] + ('-어림' if 어림할까(spec, 어림) else '')


def phrase_ms(cue, at, 어림글=None):   # 큐 머리부터 그 구절을 말하는 때(ms) — 말시각.py 기록의 글자 자리 사이를 잇는다(segs/lab-common.mjs msAt과 같은 셈). 어림글이 있으면 글자 비율로
    if 어림글 is not None:
        if 어림글.count(at) != 1:
            fail(f'{cue}: 구절 「{at}」이 발화에 한 번 있지 않다')
        return 어림글.find(at) * REC['say_ms']
    a = json.loads((AUDIO / f'{cue}.json').read_text(encoding='utf-8'))
    f = 말시각_파일(AUDIO, WORK / '말시각', cue)
    if not f.exists():
        fail(f'{cue}: 말 시각이 없다 — 촬영도구에서 FFMPEG=<ffmpeg> <py> 말시각.py {cue}')
    m = json.loads(f.read_text(encoding='utf-8'))
    if (m['text'], m['duration_ms']) != (a['text'], a['duration_ms']):
        fail(f'{cue}: 말 시각이 지금 음성과 다른 판이다 — 말시각.py를 다시 돌린다')
    i = a['text'].find(at)
    if i < 0 or a['text'].count(at) != 1:
        fail(f'{cue}: 구절 「{at}」이 발화에 한 번 있지 않다')
    k = next(j for j, mk in enumerate(m['marks']) if mk[0] >= i)
    (i1, t1), (i0, t0) = m['marks'][k], m['marks'][max(0, k - 1)]
    return t1 if i1 == i0 else t0 + (t1 - t0) * (i - i0) / (i1 - i0)


def build(spec_path, 어림=False):
    spec = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    rec, take, crop, est = ROOT / spec['rec'], 엮은이름(spec, 어림), spec['crop'], 어림할까(spec, 어림)
    lead, tail, gap, keep = spec.get('lead_ms', 1900), spec.get('tail_ms', 600), spec.get('gap_ms', 1300), spec.get('keep_ms', 400)
    if abs(crop[2] / crop[3] - 16 / 9) > 0.002:
        fail(f'crop {crop}이 16:9가 아니다 — 1920×1080으로 늘리면 화면이 찌그러진다')
    if not rec.exists():
        fail(f'녹화가 없다: {rec}')
    cues_file = ROOT / spec.get('cues', '')
    if not spec.get('cues') or not cues_file.is_file():
        fail(f'{spec_path}: 「cues」(그 편의 큐 파일, 저장소 루트 기준)가 없거나 그 파일이 없다: {spec.get("cues")}')
    큐글 = {c['id']: c['text'] for c in json.loads(cues_file.read_text(encoding='utf-8'))['cues']}
    order = list(큐글)
    A = spec['anchors']
    cues = list(dict.fromkeys(a['cue'] for a in A))
    if [a['cue'] for a in A] != sorted([a['cue'] for a in A], key=order.index) or cues != order[order.index(cues[0]):order.index(cues[0]) + len(cues)]:
        fail(f'닻의 큐가 큐 파일 차례대로 이어지지 않는다: {cues}')
    if any(b['ms'] <= a['ms'] for a, b in zip(A, A[1:])):
        fail('닻의 녹화 시각이 앞에서 뒤로가 아니다')
    meta = {c: {'text': 큐글[c], 'duration_ms': len(큐글[c]) * REC['say_ms']} if est else json.loads((AUDIO / f'{c}.json').read_text(encoding='utf-8')) for c in cues}
    for a in A:
        a['q'] = phrase_ms(a['cue'], a['at'], 큐글[a['cue']] if est else None)
    for a, b in zip(A, A[1:]):
        if a['cue'] == b['cue'] and b['q'] <= a['q']:
            fail(f"{a['cue']}: 같은 큐의 두 구절 차례가 발화와 다르다 — 「{a['at']}」 · 「{b['at']}」")
    # 입력(이 도구 · 엮기 json · 녹화 · 닻 큐의 음성 기록과 말시각 · 큐 파일의 큐 차례 · ffmpeg 판)이 같고 엮기.json에 적은 쓴 파일이 그대로면 다시 엮지 않는다
    ffv = subprocess.run([ffmpeg(), '-version'], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    소리 = [] if est else [*[AUDIO / f'{c}.json' for c in cues], *[(f'{c}.json', 말시각_파일(AUDIO, WORK / '말시각', c)) for c in cues]]
    fp = 손질지문(__file__, files=[spec_path, rec, *소리], extra=[' '.join(order), ffv, *(['어림', *[큐글[c] for c in cues]] if est else [])])
    if 손질그대로(take, '엮기.json', fp):
        print(f'데스크톱 엮기 그대로: {take} — 입력(엮기 json · 녹화 · 닻 큐의 음성 기록과 말시각 · 큐 차례 · ffmpeg 판)이 같고 쓴 파일이 그대로다(지문 {fp[:12]})')
        return
    ch = changes(rec, crop)
    n_rec = len(ch)
    still = [same for _, same in ch]
    runs, k = [], 1                                     # 화면이 그대로인 동안 — 프레임 [a, b](a 프레임의 화면이 b까지 그대로)
    while k < n_rec:
        if still[k]:
            j = k
            while j + 1 < n_rec and still[j + 1]:
                j += 1
            runs.append((k - 1, j)); k = j + 1
        else:
            k += 1
    cuts, holds = [], []                                # 덜어 냄 [t0, t1) ms · 늘림 (at ms, 길이 ms) — 녹화 시계

    def fit(ra, rb, need, exact, why):                  # 녹화 [ra, rb)의 화면을 need ms로 맞춘다
        avail = rb - ra
        if avail >= need:
            left = avail - need
            taken = []                                  # 이번 사이에서 이미 덜어 낸 자리(두 번째 훑기가 겹쳐 덜지 않게)
            for kp in (keep, min(keep, 120)) if exact else (keep,):   # 같은 큐 안은 말과 조작을 맞춰야 하니, 남으면 앞뒤 여유를 줄여 한 번 더 덜어 낸다
                room = sorted([(min(rb, (b + 1) * DT) - kp - max(ra, a * DT) - kp, a, b) for a, b in runs
                               if max(ra, a * DT) + kp < min(rb, (b + 1) * DT) - kp], reverse=True)
                for r, a, b in room:
                    if left < DT:
                        break
                    lo, hi = max(ra, a * DT) + kp, min(rb, (b + 1) * DT) - kp
                    for c0, c1 in taken:                # 이미 덜어 낸 자리를 뺀 남은 틈 가운데 가장 긴 것
                        if c0 < hi and c1 > lo:
                            lo, hi = (c1, hi) if hi - c1 >= c0 - lo else (lo, c0)
                    nf = int(min(hi - lo, left) // DT)
                    if nf < 1:
                        continue
                    f0 = int(round(((lo + hi) / 2) / DT - nf / 2))
                    f0 = max(int(np.ceil(lo / DT)), min(f0, int((hi // DT)) - nf))
                    if f0 * DT < lo - 1e-6 or (f0 + nf) * DT > hi + 1e-6:
                        continue
                    cuts.append((f0 * DT, (f0 + nf) * DT)); taken.append(cuts[-1]); left -= nf * DT
            if exact and left > 2 * DT:
                fail(f'{why}: 녹화가 말보다 {left / 1000:.1f}초 긴데 화면이 바뀌는 동안이라 덜어 낼 수 없다 — 같은 큐 안이라 말이 조작과 어긋난다. 닻을 고르거나 그 사이를 다시 찍는다')
            return left
        d = need - avail                                # 모자라면 화면이 그대로인 때를 멈춰 늘린다(뒤 닻에 가장 가까운 곳)
        cand = [(min(rb, (b + 1) * DT), max(ra, a * DT)) for a, b in runs if max(ra, a * DT) < min(rb, (b + 1) * DT)]
        if ra == 0:
            cand.append((0.0, 0.0))                     # 머리는 첫 프레임을 늘려도 된다(아직 아무것도 움직이지 않았다)
        if not cand:
            fail(f'{why}: 녹화가 말보다 {d / 1000:.1f}초 짧은데 그 사이에 화면이 그대로인 때가 없어 멈춰 늘릴 수 없다')
        e, s = max(cand)
        holds.append((max(s, e - DT / 2), d))           # 그대로인 동안의 맨 끝 프레임을 붙든다 — 앞쪽에는 겹쳐 녹임이나 띠의 끝자락이 남아 있다
        return 0.0

    rest = []                                           # 큐 사이에 덜어 내지 못하고 남은 말 없는 시간
    rest.append(('머리', fit(0, A[0]['ms'], lead + A[0]['q'], False, '첫 닻 앞')))
    carry = 0.0                                         # 같은 큐 안에서 앞 닻 사이에 덜어 내지 못하고 남은 몫(한 프레임 밑) — 다음 닻 사이의 목표에서 빼서 쌓이지 않게 한다
    for a, b in zip(A, A[1:]):
        same = a['cue'] == b['cue']
        need = (b['q'] - a['q'] - carry) if same else (meta[a['cue']]['duration_ms'] - a['q']) + gap + b['q']
        left = fit(a['ms'], b['ms'], max(need, 0.0), same, f"{a['cue']} 「{a['at']}」 → {b['cue']} 「{b['at']}」")
        carry = (left - min(need, 0.0)) if same else 0.0
        if not same:
            rest.append((f"{a['cue']} → {b['cue']}", left))
    cuts.sort(); holds.sort()
    for (a0, a1), (b0, b1) in zip(cuts, cuts[1:]):
        if b0 < a1:
            fail('덜어 낼 두 자리가 겹친다')

    def T(r):   # 녹화 시각 → take 시각
        x = r + sum(d for at, d in holds if at < r)
        return x - sum(min(max(r - c0, 0), c1 - c0) for c0, c1 in cuts)
    last = A[-1]
    end_T = T(last['ms']) + (meta[last['cue']]['duration_ms'] - last['q']) + tail
    over = end_T - T((n_rec - 1) * DT) - DT
    if over > 0:
        holds.append(((n_rec - 1) * DT + DT / 2, over))   # 녹화가 끝 말보다 먼저 끝나면 끝 화면을 멈춰 늘린다
    starts = {}
    for a in A:
        s = T(a['ms']) - a['q']
        if a['cue'] in starts and abs(starts[a['cue']] - s) > 40:
            fail(f"{a['cue']}: 닻마다 잰 말 시작이 {abs(starts[a['cue']] - s):.0f}ms 어긋난다")
        starts.setdefault(a['cue'], s)
    acts = []
    for c in cues:
        s, d = starts[c], meta[c]['duration_ms']
        if acts and s < acts[-1]['time'] + acts[-1]['duration'] + 300:
            fail(f'{c}: 앞 큐 말과 0.3초 안으로 붙거나 겹친다')
        first = next(a for a in A if a['cue'] == c)
        acts.append({'id': c, 'text': meta[c]['text'], 'time': round(s), 'duration': d, 'actionStart': round(T(first['ms'])), 'actionEnd': round(T(first['ms'])), 'commit': None, **({'어림': True} if est else {})})
    # 프레임 쓰기 — 덜어 낸 자리 안은 버리고, 화면이 바뀐 때만 남긴다
    out = WORK / take
    if out.exists():
        shutil.rmtree(out)
    (out / 'frames').mkdir(parents=True)
    fl, last_small, first_png = [], None, None
    pairs = [(round(c0 / DT) - 1, round(c1 / DT)) for c0, c1 in cuts]   # 덜어 낸 자리 바로 앞 · 바로 뒤 프레임 번호
    need, seen = {k for pr in pairs for k in pr}, {}
    for k, im in enumerate(frames(rec, crop, W, H, 'rgb24')):
        r = k * DT
        if k in need:
            seen[k] = np.asarray(Image.fromarray(im).convert('L').resize((SW, SH), Image.BILINEAR)).astype(np.int16)
        if any(c0 <= r < c1 for c0, c1 in cuts):
            continue
        t = T(r)
        if t >= end_T:
            break
        small = np.asarray(Image.fromarray(im).resize((SW, SH), Image.BILINEAR)).astype(np.int16)
        if last_small is not None and (np.abs(small - last_small).max(axis=2) > SEEN).sum() <= STILL:
            continue
        name = f'frames/{k:06d}.jpg'
        Image.fromarray(im).save(out / name, quality=90)
        fl.append({'file': name, 'sourceTimestamp': round(t) / 1000, 'rec_ms': round(r)})
        if first_png is None:
            first_png = im
        last_small = small
    seam = []                                           # 덜어 낸 자리마다 바로 앞 · 바로 뒤 프레임의 바뀐 점(작은 크기) — 화면이 그대로인 동안만 덜어 냈는지
    for (c0, c1), (ka, kb) in zip(cuts, pairs):
        if ka not in seen or kb not in seen:
            fail(f'덜어 낸 자리 {c0:.0f}~{c1:.0f}ms의 앞뒤 프레임을 읽지 못했다')
        n = int((np.abs(seen[ka] - seen[kb]) > 12).sum())
        seam.append(n)
        if n > 3 * STILL:
            fail(f'덜어 낸 자리 {c0 / 1000:.1f}~{c1 / 1000:.1f}초의 앞뒤 화면이 {n}점 다르다 — 화면이 바뀌는 동안을 덜어 냈다')
    timing = {'start': 0, 'frames': fl, 'actions': acts, 'motions': [], 'highlights': [], 'drawings': [], 'duration': round(end_T), 'error': None,
              'result': {'desktop': True}}
    (out / 'timing.json').write_bytes(json.dumps(timing, ensure_ascii=False, indent=1).encode('utf-8'))
    (out / 'end-state.json').write_bytes(json.dumps({'url': 'desktop:' + rec.name, 'clicks': []}, ensure_ascii=False).encode('utf-8'))
    pics = WORK / '사용자녹화'; pics.mkdir(exist_ok=True)
    Image.fromarray(first_png).save(pics / f'첫프레임_{take}.png')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    written = {f: sha(out / f) for f in ['timing.json', 'end-state.json', *[x['file'] for x in fl]]} | {f'../사용자녹화/첫프레임_{take}.png': sha(pics / f'첫프레임_{take}.png')}
    gaps = [round(b['time'] - (a['time'] + a['duration'])) for a, b in zip(acts, acts[1:])]
    (out / '엮기.json').write_bytes(json.dumps({   # 기록은 쓴 파일을 다 쓴 뒤 맨 끝에 — 중간에 멈추면 기록이 없어 다음에 다시 엮는다
        'fingerprint': fp, 'written': written, **({'어림': True} if est else {}),
        'rec': spec['rec'], 'rec_sha256': hashlib.sha256(rec.read_bytes()).hexdigest(), 'cues': spec['cues'], 'crop': crop, 'lead_ms': lead, 'tail_ms': tail, 'gap_ms': gap, 'keep_ms': keep,
        'anchors': [{k: a[k] for k in ('cue', 'at', 'ms')} | {'phrase_ms': round(a['q']), 'take_ms': round(T(a['ms']))} for a in A],
        'cuts': [[round(c0), round(c1)] for c0, c1 in cuts], 'holds': [[round(at), round(d)] for at, d in holds],
        'speech': [{'id': a['id'], 'from': a['time'], 'to': a['time'] + a['duration']} for a in acts], 'gaps_ms': gaps,
        'left_unremoved_ms': [[w, round(v)] for w, v in rest], 'seam_points': seam, 'rec_ms': round(n_rec * DT), 'take_ms': round(end_T), 'frames': len(fl),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, ensure_ascii=False, indent=1).encode('utf-8'))
    # 확인 그림: 닻마다 take 시각 앞 · 뒤 0.3초, 덜어 낸 자리마다 앞 · 뒤
    shown = lambda t: [f for f in fl if f['sourceTimestamp'] * 1000 <= t][-1]['file'] if fl[0]['sourceTimestamp'] * 1000 <= t else fl[0]['file']
    pairs = [(f"{a['cue']} 「{a['at']}」", T(a['ms']) - 300, T(a['ms']) + 300) for a in A] + [(f'덜어 냄 {c0 / 1000:.1f}~{c1 / 1000:.1f}s', T(c0) - 40, T(c0) + 1) for c0, c1 in cuts]
    sheet = Image.new('RGB', (2 * 400 + 30, len(pairs) * 250), 'white')
    for i, (label, t0, t1) in enumerate(pairs):
        ImageDraw.Draw(sheet).text((4, i * 250 + 2), label, fill='black', font=FONT)
        for j, t in enumerate((max(0, t0), t1)):
            sheet.paste(Image.open(out / shown(t)).resize((400, 225)), (j * 420, i * 250 + 20))
    sheet.save(out / '엮기확인.jpg', quality=80)
    print(f"데스크톱 엮기 끝: {take} — 녹화 {n_rec * DT / 1000:.1f}초 → take {end_T / 1000:.1f}초(덜어 냄 {len(cuts)}곳 {sum(c1 - c0 for c0, c1 in cuts) / 1000:.1f}초 · 늘림 {len(holds)}곳 "
          f"{sum(d for _, d in holds) / 1000:.1f}초), 프레임 {len(fl)}장, 큐 사이 {gaps}ms, 못 덜어 낸 말 없는 시간 {[(w, round(v)) for w, v in rest if v > DT]}ms")


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--훑기':
        if len(a) not in (3, 4):
            sys.exit(__doc__)
        skim(Path(a[1]), [int(v) for v in a[2].split(',')] if len(a) == 4 else [0, 0, W, H], Path(a[-1]))
    elif len([x for x in a if x != '--어림']) == 1:
        build(next(x for x in a if x != '--어림'), '--어림' in a)
    else:
        sys.exit(__doc__)
