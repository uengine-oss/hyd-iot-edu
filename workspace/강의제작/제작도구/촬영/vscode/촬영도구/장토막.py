"""장토막 — 실습 영상 한 편의 화면을 장마다 구운 토막으로 굽고, 다시 구울 때는 바뀐 장만 새로 구워 다시 인코딩 없이 잇는다(본보기: 이론 도구 강의영상.py의 조각_저장/).
encode.py가 화면 목록(frames.concat)과 말(narration.wav)을 만든 뒤 bake()를 부른다 — 편을 한 번에 굽는 길은 따로 없다. 장 정보는 합성.py가 chapters()로 만들어 환경변수 CHAPTERS(json 파일)로 준다.
  장: take마다 timing.json result.segment(구간 모듈 이름 `<머리>-<NN>[a-z]`)의 NN이 그 take의 장이다. takes.txt에 「# N장」 머리 주석이 있으면 그 아래 take의 장과 같아야 한다.
      장 번호는 take 차례대로 줄지 않아야 하고(한 장은 한 덩어리), 장마다 대본에 이름(「## N. 이름」, 「# 촬영 본문 끝」 앞)이 있어야 한다 — mp4의 장(chapters) 이름이 된다.
  장 자리: 장 k의 첫 take에 속한 첫 화면(장 넘김이 있으면 encode.py가 그린 넘김 첫 그림 `넘김/<take>_000.jpg`, 없으면 그 take의 첫 프레임)이 시작하는 때를 0.1초 격자로 내린 때에서 자른다.
      0.1초 = 30fps 3프레임이고 화면 목록의 ms 시계와도 맞아, 토막 안 화면 시각이 한 번에 구운 것과 정수 ms만큼만 다르고 토막 길이가 프레임 수로 딱 떨어진다(이음새에서 소리와 화면이 밀리지 않음).
      넘김 그림은 앞 take 끝 화면을 흐리게 쓰지만 이미 그려 둔 그림이라, 넘김 전체가 뒤 장 토막에 든다.
  지문 = 토막의 굽기 입력 그 자체: [이 도구 판, ffmpeg 판, 굽는 값, 프레임 수, 그 장 화면 목록의 (그림 내용 sha256, 길이 µs) 차례]. 토막 시작에서 잰 시각이라 앞 장이 길어지거나 줄어도
      그 차이가 0.1초의 배수면 뒤 장 지문은 그대로다(그래서 맞추기는 멈춤 · 빼기를 0.1초 단위로 내고, 말이 구워진 편의 HOLDS · CUTS — 줄이기.py가 내는 빼기 포함 — 도 0.1초 배수다).
      말은 화면에 들지 않으므로 말만 바꾸면 다시 구울 장이 없다.
      그림 sha256은 <보관>/_그림지문/<편 폴더 이름>.json에 (경로, 크기, 고친 시각 ns, 파일 번호)로 캐시한다(take 프레임은 다시 쓰지 않는 녹화 원본이다). 출력 폴더의 넘김 그림은 매번 새로 잰다.
  보관함: STORE(<work>/장토막보관/<지문>/토막.mp4 · 토막.json) 한 곳을 모든 편이 같이 쓴다(지문이 내용이라 섞이지 않는다). 굽는 동안은 <지문>.굽는중<pid>에 쓰고 다 되면 옮긴다.
  말: 장마다 자르지 않고 narration.wav 하나를 aac로 굽는다(장 굽기와 함께 돈다) — 장마다 aac로 구워 이으면 이음새마다 인코더 앞 채움(1024표본 = 23ms)이 끼어 밀린다.
  싸기: 토막들과 말을 -c copy로 장 이름과 함께 한 mp4로 싼다(-movie_timescale 1000 — 기본값이면 380초 넘는 장의 길이가 32비트를 넘쳐 장 이름이 깨진다. -shortest를 두지 않는다 — 소리 끝 2패킷이 잘린다).
  검사: 토막은 만들 때 끝까지 디코드해 sha256 · 프레임 수와 함께 보관하고, 이은 파일은 이음새마다 앞뒤 2초 디코드 · 소리 끝까지 디코드 · 화면 패킷 수 = 토막 프레임 합을 본다.
      영상 · 소리 길이가 구간 합과 0.1초 안에서 같은지는 encode.py가 ffprobe 줄기 길이로 본다.
멈추는 때(자리를 댄다): 장을 모름 · 장 머리와 모듈 장이 다름 · 장이 거꾸로 감 · 대본에 장 이름 없음, 화면 목록 꼴이 다르거나 take 밖 그림이 있음, 장 자리가 앞 장 자리보다 앞섬,
  보관함 토막이 깨짐(토막.json은 있는데 토막.mp4가 없거나 sha256 · 프레임 수가 다름, 또는 그 반대 — 그 폴더를 지운 뒤 다시 돈다), 구운 토막의 프레임 수가 모자람,
  토막끼리 굽는 꼴(코덱 · 크기 · extradata)이 다름, 이음새 · 소리 디코드에서 오류 글이 나옴, 말 굽기가 멈춤.
남기는 것: <출력>/장토막.json(장마다 지문 · 다시 씀 여부 · 시각 · 프레임, 단계별 초), <출력>/_장토막/(장 화면 목록 · 이음 목록 · 장 이름 · 말.m4a)."""
import concurrent.futures as cf, hashlib, json, os, re, shutil, subprocess, threading, time
from decimal import Decimal
from pathlib import Path

from common import WORK

VER = '장토막 1'
STORE = WORK / '장토막보관'
GRID_US = 100_000                     # 장 자리 격자 0.1초 = 30fps 3프레임
FPS = 30
VIDEO = ['-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p']
AUDIO_ENC = ['-c:a', 'aac', '-b:a', '160k']


def fail(msg):
    raise SystemExit(f'장토막 멈춤: {msg}')


def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def dump(p, obj):
    Path(p).write_bytes(json.dumps(obj, ensure_ascii=False, indent=1).encode('utf-8'))


def chapters(takes_txt, rows, script):
    """장 정보 — rows = [(takes.txt 줄 번호, encode.py에 넘기는 take 이름)](합성.py가 엮기 · 맞추기 · 얹기를 거친 이름으로 준다), script = 실습 대본.
    돌려주는 것: {chap: {take: 장}, names: {장: 이름}, order: [take]}. 어긋나면 takes.txt 줄을 대며 멈춘다."""
    lines = Path(takes_txt).read_text(encoding='utf-8').splitlines()
    heads = {n: int(m.group(1)) for n, line in enumerate(lines, 1) if (m := re.match(r'#\s*(\d+)장', line.strip()))}
    head, chap, order = None, {}, []
    by_line = dict(rows)
    for n in range(1, len(lines) + 1):
        if n in heads:
            head = heads[n]; continue
        if n not in by_line:
            continue
        take = by_line[n]
        seg = (load(WORK / take / 'timing.json').get('result') or {}).get('segment')
        mod = None
        if seg is not None:
            m = re.fullmatch(r'[a-z]+-(\d{2})[a-z]?', seg)
            if not m:
                fail(f'{takes_txt}:{n}: {take}의 모듈 이름 {seg!r}에서 장 번호(<머리>-<NN>[a-z])를 읽지 못한다 — 위에 「# N장」 머리를 둔다')
            mod = int(m.group(1))
        if mod is not None and head is not None and mod != head:
            fail(f'{takes_txt}:{n}: {take}의 장(모듈 {seg} → {mod}장)이 그 위 장 머리({head}장)와 다르다 — 장 경계가 take 목록과 어긋난다')
        c = mod if mod is not None else head
        if c is None:
            fail(f'{takes_txt}:{n}: {take}의 장을 모른다 — timing.json result.segment가 없고 위에 「# N장」 머리도 없다')
        if order and c < chap[order[-1]]:
            fail(f'{takes_txt}:{n}: {take}의 장({c}장)이 앞 take {order[-1]}의 장({chap[order[-1]]}장)보다 앞선다 — 한 장은 한 덩어리로, 장 차례대로 둔다')
        if take in chap:
            fail(f'{takes_txt}:{n}: 같은 take {take}가 두 번 있다')
        chap[take] = c; order.append(take)
    if not Path(script).is_file():
        fail(f'대본이 없다: {script}')
    body = Path(script).read_text(encoding='utf-8').split('\n# 촬영 본문 끝')[0]
    names = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r'^## (\d+)\. (.+)$', body, re.M)}
    missing = sorted(set(chap.values()) - set(names))
    if missing:
        fail(f'대본 {Path(script).name}에 장 이름(「## N. 이름」)이 없는 장: {missing}')
    return {'chap': chap, 'names': {str(k): names[k] for k in sorted(set(chap.values()))}, 'order': order}


def ffprobe(ff):
    p = Path(ff).with_name('ffprobe.exe' if str(ff).lower().endswith('.exe') else 'ffprobe')
    if not p.is_file():
        fail(f'ffprobe가 ffmpeg 옆에 없다: {p}')
    return str(p)


def digests(files, dest, cache_p):
    """그림 파일 → 내용 sha256. take 프레임은 (크기, 고친 시각, 파일 번호)로 캐시하고, 출력 폴더(dest)의 그림은 매번 잰다."""
    cache_p.parent.mkdir(parents=True, exist_ok=True)
    cache = load(cache_p) if cache_p.is_file() else {}
    out, hashed, nbytes = {}, 0, 0
    for f in dict.fromkeys(files):
        p = Path(f)
        st = p.stat()
        key = [st.st_size, st.st_mtime_ns, st.st_ino]
        in_dest = p.is_relative_to(dest)
        c = None if in_dest else cache.get(f)
        if c and c[:3] == key:
            out[f] = c[3]; continue
        h = hashlib.sha256(p.read_bytes()).hexdigest(); hashed += 1; nbytes += st.st_size
        out[f] = h
        if not in_dest:
            cache[f] = key + [h]
    tmp = cache_p.with_suffix(f'.tmp{os.getpid()}')
    tmp.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, cache_p)
    return out, hashed, nbytes


def read_concat(concat):
    """encode.py의 화면 목록 → [(그림, 길이 µs)] — 끝의 덧붙인 같은 그림 줄(마지막 길이를 지키려고 넣는 줄)은 뺀다."""
    lines = Path(concat).read_text(encoding='utf-8').splitlines()
    ents, i = [], 0
    while i < len(lines):
        m = re.fullmatch(r"file '(.+)'", lines[i])
        if not m or i + 1 >= len(lines) or lines[i + 1] != 'option framerate 1000':
            fail(f'{concat}:{i + 1}: 화면 목록 꼴이 다르다(file · option framerate 1000 · duration 차례가 아님): {lines[i:i + 3]}')
        if i + 2 == len(lines):
            if not ents or m.group(1) != ents[-1][0]:
                fail(f'{concat}:{i + 1}: 끝 줄이 앞 그림과 같은 그림이 아니다')
            return ents
        d = re.fullmatch(r'duration (\d+\.\d{6})', lines[i + 2])
        if not d:
            fail(f'{concat}:{i + 3}: duration 꼴이 다르다: {lines[i + 2]!r}')
        ents.append((m.group(1), int(Decimal(d.group(1)) * 1_000_000)))
        i += 3
    fail(f'{concat}: 끝의 덧붙인 줄이 없다')


def bake(concat, wav, mp4, info, ff, par=1):
    """화면 목록(concat) · 말(wav) → mp4. info = chapters()의 결과. 돌려주는 것: 장토막 기록(출력 폴더의 장토막.json에도 쓴다)."""
    T = {'시작': time.perf_counter()}
    concat, wav, mp4 = Path(concat), Path(wav), Path(mp4)
    dest, chap, order, names = mp4.parent, info['chap'], info['order'], {int(k): v for k, v in info['names'].items()}
    ents = read_concat(concat)
    starts, s = [], 0
    for _, du in ents:
        starts.append(s); s += du
    total = s
    # ---- 그림 → take → 장 ----
    wp, tp = WORK.as_posix() + '/', (dest / '넘김').as_posix() + '/'
    seg_of = []
    for k, (f, _) in enumerate(ents):
        if f.startswith(tp):                                # 출력 폴더도 work 아래라 넘김 그림을 먼저 본다
            seg = f[len(tp):].rsplit('_', 1)[0]
        elif f.startswith(wp):
            seg = f[len(wp):].split('/')[0]
        else:
            fail(f'{concat}: {k + 1}번째 화면이 take 폴더 · 넘김 그림 밖이다: {f}')
        if seg not in chap:
            fail(f'{concat}: {k + 1}번째 화면의 take {seg}가 장 정보(take 목록)에 없다: {f}')
        seg_of.append(seg)
    for k in range(1, len(ents)):
        if chap[seg_of[k]] < chap[seg_of[k - 1]]:
            fail(f'{concat}: {k + 1}번째 화면({seg_of[k]}, {chap[seg_of[k]]}장)이 앞 화면({seg_of[k - 1]}, {chap[seg_of[k - 1]]}장)보다 앞 장이다 — 장 경계가 화면 목록과 어긋난다')
    nums = sorted(set(chap.values()))
    first = {}                                              # 장 → 그 장 첫 take의 첫 화면 시작 µs
    for c in nums[1:]:
        b = next(t for t in order if chap[t] == c)
        at = next((starts[k] for k, sg in enumerate(seg_of) if sg == b), None)
        if at is None:
            fail(f'{c}장 첫 take {b}의 화면이 화면 목록에 없다')
        first[c] = at
    cuts = [0] + [first[c] // GRID_US * GRID_US for c in nums[1:]] + [total]
    for j in range(1, len(cuts) - 1):
        if not cuts[j - 1] < cuts[j] < total:
            fail(f'{nums[j]}장 자리 {cuts[j] / 1e6:.3f}초가 앞 장 자리 {cuts[j - 1] / 1e6:.3f}초보다 앞서거나 같다(장이 0.1초보다 짧음)')
    frames_total = total * FPS // 1_000_000
    chunks = []
    for j, c in enumerate(nums):
        a0, a1 = cuts[j], cuts[j + 1]
        part = [(f, min(starts[k] + du, a1) - max(starts[k], a0)) for k, (f, du) in enumerate(ents) if min(starts[k] + du, a1) > max(starts[k], a0)]
        n0 = a0 * FPS // 1_000_000
        n = (a1 - a0) * FPS // 1_000_000 if j + 1 < len(nums) else frames_total - n0
        chunks.append({'장': c, '이름': names[c], 'from_us': a0, 'to_us': a1, 'first_us': first.get(c, 0), 'n0': n0, 'frames': n, 'ents': part})
    # ---- 지문 · 보관함 ----
    dig, hashed, nbytes = digests([f for ch in chunks for f, _ in ch['ents']], dest, STORE / '_그림지문' / f"{info.get('편', '편')}.json")
    T['그림 지문 끝'] = time.perf_counter()
    ffv = subprocess.run([ff, '-version'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.splitlines()[0]
    for ch in chunks:
        key = json.dumps([VER, ffv, VIDEO, ch['frames'], [[dig[f], du] for f, du in ch['ents']]], ensure_ascii=False)
        ch['지문'] = hashlib.sha256(key.encode('utf-8')).hexdigest()[:24]
    STORE.mkdir(parents=True, exist_ok=True)
    stale = sorted(p.name for p in STORE.glob('*.굽는중*'))
    if stale:
        print('알림: 보관함에 끝나지 않은 굽기 폴더가 남아 있다(쓰지 않음 — 그 굽기가 끝났으면 지운다): ' + ', '.join(stale), flush=True)
    for ch in chunks:
        d = STORE / ch['지문']
        mp, mj = d / '토막.mp4', d / '토막.json'
        if mj.is_file() != mp.is_file():
            fail(f"보관함 토막이 깨졌다({ch['장']}장 지문 {ch['지문']}): 토막.json {'있음' if mj.is_file() else '없음'} · 토막.mp4 {'있음' if mp.is_file() else '없음'} — 그 폴더 {d}를 지운 뒤 다시 돈다")
        if mj.is_file():
            meta = load(mj)
            if meta['지문'] != ch['지문'] or meta['프레임'] != ch['frames'] or hashlib.sha256(mp.read_bytes()).hexdigest() != meta['sha256']:
                fail(f"보관함 토막이 깨졌다({ch['장']}장 지문 {ch['지문']}): 토막.mp4의 sha256 · 프레임 수가 토막.json과 다르다 — {d}를 지운 뒤 다시 돈다")
        ch['다시 씀'] = mj.is_file()
    side = dest / '_장토막'; side.mkdir(exist_ok=True)
    for ch in chunks:
        body = [x for f, du in ch['ents'] for x in (f"file '{f}'", 'option framerate 1000', f'duration {Decimal(du) / 1_000_000:.6f}')]
        body += [f"file '{ch['ents'][-1][0]}'", 'option framerate 1000']
        ch['concat'] = side / f"{ch['장']:02}장.concat"
        ch['concat'].write_text('\n'.join(body) + '\n', encoding='utf-8')
    print('장토막 · ' + ' · '.join(f"{ch['장']}장 {ch['frames'] / FPS:.1f}초 {'다시 씀' if ch['다시 씀'] else '새로 구움'}" for ch in chunks)
          + f" · 그림 {len(dig)}장(새로 잰 것 {hashed}장 {nbytes / 1e9:.2f} GB)", flush=True)
    # ---- 말(통째로 aac — 장 굽기와 함께 돈다) ----
    m4a, aud = side / '말.m4a', {}

    def audio():
        t0 = time.perf_counter()
        aud['r'] = subprocess.run([ff, '-y', '-v', 'warning', '-i', str(wav), '-map', '0:a', *AUDIO_ENC, str(m4a)], capture_output=True, text=True, encoding='utf-8', errors='replace')
        aud['초'] = round(time.perf_counter() - t0, 1)
    th = threading.Thread(target=audio, daemon=True); th.start()
    # ---- 바뀐 장만 굽기 ----
    probe = ffprobe(ff)

    def one(ch):
        t0 = time.perf_counter()
        d, tmp = STORE / ch['지문'], STORE / f"{ch['지문']}.굽는중{os.getpid()}"
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir()
        mp = tmp / '토막.mp4'
        subprocess.run([ff, '-y', '-v', 'warning', '-f', 'concat', '-safe', '0', '-i', str(ch['concat']), '-an', *VIDEO, '-frames:v', str(ch['frames']), str(mp)], check=True)
        got = int(subprocess.run([probe, '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', str(mp)],
                                 capture_output=True, text=True, encoding='utf-8', check=True).stdout.strip())
        if got != ch['frames']:
            fail(f"{ch['장']}장 토막의 프레임이 {got}개다(있어야 할 수 {ch['frames']}) — 화면 목록 {ch['concat']}")
        r = subprocess.run([ff, '-v', 'error', '-i', str(mp), '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode or r.stderr.strip():
            fail(f"{ch['장']}장 토막을 끝까지 디코드하지 못했다: {r.stderr.strip()[:500]}")
        sec = time.perf_counter() - t0
        dump(tmp / '토막.json', {'지문': ch['지문'], '장': ch['장'], '이름': ch['이름'], '프레임': ch['frames'], '초': ch['frames'] / FPS,
                               'sha256': hashlib.sha256(mp.read_bytes()).hexdigest(), '굽기 초': round(sec, 1), '그림 수': len(ch['ents']),
                               '첫 그림': ch['ents'][0][0], '끝 그림': ch['ents'][-1][0], '만든 출력': dest.name})
        if d.exists():
            fail(f'보관함에 같은 지문이 그사이 생겼다(다른 작업자가 같은 장을 굽는 중?): {d}')
        os.replace(tmp, d)
        print(f"  {ch['장']}장 구움 {sec:.1f}초({ch['frames']}프레임)", flush=True)
        return sec
    todo = [ch for ch in chunks if not ch['다시 씀']]
    with cf.ThreadPoolExecutor(par) as ex:
        for ch, sec in zip(todo, ex.map(one, todo)):
            ch['굽기 초'] = round(sec, 1)
    T['장 굽기 끝'] = time.perf_counter()
    looks = {}                                              # 토막끼리 굽는 꼴이 같아야 이을 수 있다
    for ch in chunks:
        r = subprocess.run([probe, '-v', 'error', '-show_data_hash', 'sha256', '-select_streams', 'v:0', '-show_entries',
                            'stream=codec_name,profile,level,width,height,pix_fmt,time_base,r_frame_rate,extradata_hash', '-of', 'json', str(STORE / ch['지문'] / '토막.mp4')],
                           capture_output=True, text=True, encoding='utf-8', check=True)
        looks.setdefault(json.dumps(json.loads(r.stdout)['streams'], sort_keys=True), []).append(ch['장'])
    if len(looks) != 1:
        fail('토막끼리 굽는 꼴이 다르다(이으면 깨진다): ' + ' / '.join(f'{v}장: {k}' for k, v in looks.items()))
    # ---- 잇기 · 말 · 장 이름 ----
    (side / '이음.txt').write_text(''.join(f"file '{(STORE / ch['지문'] / '토막.mp4').as_posix()}'\n" for ch in chunks), encoding='utf-8')
    meta = [';FFMETADATA1']
    for j, ch in enumerate(chunks):
        s0 = 0 if j == 0 else round(ch['first_us'] / 1000)
        s1 = round(chunks[j + 1]['first_us'] / 1000) if j + 1 < len(chunks) else round(total / 1000)
        meta += ['[CHAPTER]', 'TIMEBASE=1/1000', f'START={s0}', f'END={s1}', f"title={ch['장']}. {ch['이름']}"]
    (side / '장이름.txt').write_text('\n'.join(meta) + '\n', encoding='utf-8')
    th.join()
    T['말 끝'] = time.perf_counter()
    if 'r' not in aud or aud['r'].returncode:
        fail(f"말 굽기(narration.wav → {m4a.name})가 멈췄다: {(aud['r'].stderr if 'r' in aud else '')[-500:]}")
    subprocess.run([ff, '-y', '-v', 'warning', '-f', 'concat', '-safe', '0', '-i', str(side / '이음.txt'), '-i', str(m4a), '-f', 'ffmetadata', '-i', str(side / '장이름.txt'),
                    '-map', '0:v', '-map', '1:a', '-map_chapters', '2', '-c', 'copy', '-movie_timescale', '1000', str(mp4)], check=True)
    T['잇기 끝'] = time.perf_counter()
    # ---- 이은 파일 검사 ----
    probs = []
    for ch in chunks[1:]:
        at = ch['n0'] / FPS
        r = subprocess.run([ff, '-v', 'error', '-ss', f'{max(0.0, at - 2):.3f}', '-i', str(mp4), '-t', '4', '-map', '0:v', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode or r.stderr.strip():
            probs.append(f"{ch['장']}장 이음새({at:.3f}초) 디코드 오류: {r.stderr.strip()[:300]}")
    r = subprocess.run([ff, '-v', 'error', '-i', str(mp4), '-map', '0:a', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode or r.stderr.strip():
        probs.append(f'소리 디코드 오류: {r.stderr.strip()[:300]}')
    got = int(subprocess.run([probe, '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', str(mp4)],
                             capture_output=True, text=True, encoding='utf-8', check=True).stdout.strip())
    if got != sum(ch['frames'] for ch in chunks):
        probs.append(f"이은 화면 패킷 {got}개 ≠ 토막 프레임 합 {sum(ch['frames'] for ch in chunks)}")
    if probs:
        fail('이은 파일 검사: ' + ' / '.join(probs))
    T['이음 검사 끝'] = time.perf_counter()
    span = lambda a, b: round(T[b] - T[a], 1)
    rec = {'보관': str(STORE), '단계 초': {'그림 지문': span('시작', '그림 지문 끝'), '장 굽기(말 굽기와 함께)': span('그림 지문 끝', '장 굽기 끝'),
                                         '말 굽기 남은 기다림': span('장 굽기 끝', '말 끝'), '말 굽기(따로 잰 길이)': aud.get('초'), '잇기 · 장 이름': span('말 끝', '잇기 끝'),
                                         '이음 검사': span('잇기 끝', '이음 검사 끝'), '합': span('시작', '이음 검사 끝')},
           '그림': {'수': len(dig), '새로 잰 수': hashed, '새로 잰 GB': round(nbytes / 1e9, 3)},
           '장': [{'장': ch['장'], '이름': ch['이름'], '지문': ch['지문'], '다시 씀': ch['다시 씀'], '굽기 초': ch.get('굽기 초'), '토막 시작 초': ch['from_us'] / 1e6,
                  '토막 끝 초': ch['to_us'] / 1e6, '장 첫 화면 초': ch['first_us'] / 1e6, '시작 프레임': ch['n0'], '프레임': ch['frames'], '그림 수': len(ch['ents'])} for ch in chunks],
           '다시 구운 장': [ch['장'] for ch in chunks if not ch['다시 씀']]}
    dump(dest / '장토막.json', rec)
    return rec
