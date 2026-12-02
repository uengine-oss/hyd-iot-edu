"""긴 큐 안의 한 문장만 새 음성으로 바꿔 끼운다(말만 고침 — 바꾼 문장만 사서 원래 음성의 그 자리에).
언제: 산 음성의 말 몇 문장을 고칠 때 · 큐 전체를 다시 사지 않고 바뀐 문장만 산 뒤 · 합성 전에(06-2 · 07 화면 대조 고침, 통합 2회차 말 고침에서 썼다).
사용: python 문장바꾸기.py <음성 폴더> <새 음성 폴더> <큐 파일> <보관 폴더> <ffmpeg> <일감.json>
일감.json = [{"cue", "old"(음성 기록 said 꼴의 옛 문장), "new"(새 음성 id), "to_end": false, "early": 0}] — early · allow_s는 받아쓰기 길에만.
       쉼 늘리기(새로 사지 않음) 일감 ={"cue", "after"(said 꼴의 앞 문장), "pause_ms", "why"} — 그 문장 뒤 쉼 한가운데에 조용함을 넣는다. 그 뒤 말이 pause_ms만큼 늦어진다.
- 일감은 메모리에서 차례로 끼운다 — 같은 큐의 뒤 일감은 앞 일감을 끼운 음성 위에서 고르고, 검사를 모두 통과한 뒤에만 큐마다 한 번 음성 캐시를 바꾼다
  (원래 mp3 · json은 보관 폴더에). dry: true면(모든 일감에 같게 준다) 파일을 바꾸지 않고 보고만 낸다. 멈추면 아무 파일도 바꾸지 않는다. 옛 문장 · 앞 문장이 said에
  한 번이 아니거나, to_end인데 옛 문장 뒤에 말이 남거나 큐 끝 문장인데 to_end가 아니거나, 쉼 늘리기의 앞 문장이 큐 끝 문장이면 두 길 모두 큐 id를 대며 멈춘다.
- 두 길은 큐마다 그 큐의 음성 기록(<음성 폴더>/<큐>.json)에 alignment 칸이 있는지로 갈린다(칸이 있는데 값이 틀렸으면 받아쓰기 길로 넘어가지 않고 멈춘다).
  한 일감 파일에 두 길의 큐가 섞여도 되고, 보고는 일감 차례로 찍는다(글자 시각 길의 보고에는 path: 「글자 시각」).

[글자 시각 길] alignment가 있는 음성(포털 촬영도구/voice.py가 글자 시각과 함께 산 것, 2026-12-03부터 — 말 없이 녹화하고 맞추기로 화면을 말에 맞추는 새 길의 음성):
- 문장 경계 고르기 · 끼우기 · 글자 시각 이어 붙이기는 공용 기존제작/tools/video/문장끼우기.py의 끼우기()가 한다(경계 셈과 멈추는 때는 그 파일 머리말). 새 문장 음성도
  글자 시각과 함께 산 것이어야 하고 read_as · comma_pause가 원래 큐와 같아야 한다. 이 파일은 실습만의 일만 한다: 일감을 큐 · 음성 기록에 대어 보기, 쉼 늘리기,
  음성 기록(text · said · alignment · duration_ms · credits · spliced) 고쳐 쓰기, 보관 폴더에 원래 음성 남기기.
- 뒤 말을 원래 시각에 두지 않는다 — 문장 사이 쉼은 원래 길이 그대로고, 뒤 말은 늘거나 준 만큼 옮긴다(보고 늘어난_ms). 이 음성의 화면은 맞추기가 말에 맞춰 다시 세므로
  HOLDS로 화면을 멈출 일이 없다. 그래서 early · allow_s(화면에 맞추는 칸)를 주면 멈추고, 새 문장 안 쉼도 줄이지 않는다(통째로 산 큐와 같은 말투).
- 쉼 늘리기의 자리는 문장 after 뒤 조용한 곳(문장끼우기.자리의 「뒤」)이고, 넣은 뒤의 글자 시각은 그만큼 민다.
- 쓰기 전에 고친 said가 큐 파일 글을 읽는소리.said(…, "실습", 기록의 read_as · comma_pause)로 바꾼 글과 같은지 본다(다르면 일감과 큐 파일이 어긋난 것 — 큐 id를 대며 멈춘다).
  받아쓰기 검사는 하지 않는다(경계가 글자 시각에서 나온다 — 이론 음성 4,248문장 경계 전수 · 끼운 자리 받아쓰기 대조로 2026-12-02에 맞음을 봤다). 덜기 기록(cuts)이 있는 큐는
  멈춘다(줄이기.py는 받아쓰기 길 도구라 글자 시각을 맞추지 않는다).

[받아쓰기 길] alignment가 없는 옛 음성(그 앞에 산 것 — 말을 기다리며 찍은 take에 말이 구워진, 이미 낸 편을 고치는 길이라 남긴다):
바꿀 문장이 시작하던 시각에 새 문장을 두고, 뒤에 남기는 말은 원래 시각에 그대로 둔다(이미 찍은 강조 · 조작과 어긋나지 않게).
새 문장이 원래보다 길어 다음 말과 겹치면 encode.py의 HOLDS로 그 자리 화면을 멈춰 늘린다(촬영준비 길 7). 문장을 덜기만 할 때는 줄이기.py를 쓴다.
- 경계 고르기: 일감에 든 큐의 원래 음성을 이 PC의 받아쓰기(common.py transcribe — faster-whisper, 낱말마다 시각)로 큐마다 한 번 받아 적고, 음성 기록 said와
  글자로 맞댄다(빈칸 · 문장부호를 빼고 견주므로 받아쓰기가 영문 · 숫자를 달리 적어도 맞은 글자로 맞춘다 — 글자 절반 이상 맞은 낱말만 쓴다). 받아쓰기는 낱말
  앞뒤 쉼과 이웃 낱말 꼬리를 그 낱말에 붙여 적을 때가 있어, 낱말 시각을 그 안의 쉼으로 나눈 조각 가운데 소리 나는 데(-40 dBFS 이상)가 가장 많은 조각으로
  좁혀 쓴다. 앞 경계는 앞 말의 끝 낱말과 옛 문장의 첫 낱말 사이, 뒤 경계는
  옛 문장의 끝 낱말과 다음 말의 첫 낱말 사이(± 0.25초)에 있는 쉼(-40 dBFS 아래 0.15초 넘게) 가운데 가장 긴 쉼이다. 큐 첫 문장이면 말머리부터 바꾼다. 옛 문장이
  큐 끝까지면 to_end: true로 주고, 끝까지 바꾼다(음성 끝 — 끝 문장을 덜어 낸 자리 포함). 고른 뒤 옛 문장에 맞은 낱말은 모두 바꿀 자리 안에, 앞 · 뒤 말에 맞은 낱말은
  모두 그 밖에 있는지 낱말 시각으로 본다.
- 끼운 뒤 검사: 일감마다 바꾼 글의 앞 · 뒤로 바뀌지 않는 낱말을 셋씩 글로 골라 두고(경계와 상관없이), 그 일감을 끼운 직후 음성에서 그 낱말이 있어야 할 둘레
  (앞 낱말은 제자리, 뒤 낱말은 밀린 자리, 바깥으로 1초씩 더)만 잘라 모든 일감 것을 한 번에 다시 받아 적고, 그 낱말이 차례대로 들리는지 본다. 받아 적은 글끼리
  소리 글자(한글은 자모로 풀어 첫소리 ㅇ을 빼고 받침은 첫소리 꼴 — 같은 소리를 「쿼리요 · 퀄이요」처럼 달리 적어도 같게)로 맞대어, 낱말 소리 글자의 절반
  이상(둘 이상)이 한 덩어리로 이어 맞으면 들린 것이다(보고 kept_words · heard_ok). dry에서도 같다.
- 쉼 늘리기: 그 문장 뒤 쉼(위 뒤 경계와 같이 고른다) 한가운데에 조용함을 넣어, 조작이 말보다 늦게 끝나는 자리에서 화면이 따라올 틈을 준다.
  그 뒤 말이 pause_ms만큼 늦어지므로, 그 큐 안의 뒤 조작은 encode.py HOLDS(같은 ms, 그 조작 직전의 멈춘 화면)로 다시 맞춘다.
- 덜기 기록이 있는 큐(줄이기.py가 문장을 덜어 낸 큐 — 음성 기록의 cuts · before_cuts, encode.py가 빼기 · 멈춤과 맞대 본다)는 두 갈래 모두 그 기록을 함께 맞춘다.
  고친 자리 뒤의 자른 자리(cuts의 from_ms · to_ms — 자르기 전 음성의 ms)는 뒤 말이 밀린 만큼 옮기고(보고 cuts_shift_ms), 자르기 전 길이(before_cuts.duration_ms)는
  이 큐 음성 길이가 바뀐 만큼 바꾸고, 문장을 바꾸면 자르기 전 글 · said의 옛 문장을 새 문장으로 바꾼다. 그래서 밀림을 멈춰 맞추는 HOLDS의 at은 큐 머리 +
  shift_at_before_cuts_s(자르기 전 음성에서 밀림이 시작하는 시각 — 앞에 자른 자리가 있으면 kept_from_s와 다르다. 큐 안 앞쪽 멈춤은 그 ms를 뺀다)다. 덜어 낸 자리가
  바꿀 자리 안에 들거나, 옛 문장이 자르기 전 글 · said에 한 번이 아니거나, 맞춘 글에서 덜어 낸 문장을 빼면 큐 파일 글과 다르면 그 큐 id를 대며 멈춘다.
  before_cuts.file(덜기 전 원래 음성)에는 고친 말이 없으므로, 고친 뒤 그 큐를 다시 덜려면 줄이기.py가 멈추는 대로 원래 음성에 다시 끼운 뒤 던다.
- 같은 큐의 뒤 일감이 앞 일감의 새 문장 안에서 경계를 고르면, 그 새 문장도 처음에 함께 받아 적어 낱말 시각을 둔다.
- 이 길에서 더 멈추는 때: 받아 적은 낱말에서 옛 문장이나 그 앞 · 뒤 말을 찾지 못하거나, 두 낱말 사이에 쉼이 없거나, 고른 자리가 받아 적은 낱말과 어긋나거나,
  끼운 뒤 받아쓰기에 바뀌지 않는 이웃 낱말이 없거나, 두 갈래 모두 길어진 음성이 다음 말 자리를 넘으면(allow_s로 HOLDS가 만든 자리를 준다) — 큐 id와 문장 · 낱말 · 초를 댄다.
- 받아쓰기는 CPU를 다 쓴다(이 PC 실측: 큐 13개 · 일감 29개 — 큐 음성 9.8분 — 를 dry로 끼우는 데 22분 27초) — 녹화하는 동안 돌리지 않고, 일감이 많으면 시작 전에
  걸릴 시간을 알린다. 받아쓰기 환경이 없으면 common.py가 멈춘다."""
import difflib, json, os, subprocess, sys, shutil, tempfile, unicodedata, wave
from array import array
from pathlib import Path
import numpy as np
from common import bare, transcribe
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / '기존제작' / 'tools' / 'video'))   # 이론 · 실습 공용 음성 부품
import 문장끼우기
from 읽는소리 import said as said_of

SR = 44100
WIN = SR // 100            # 소리 크기를 재는 창(10ms)
SLACK = int(0.25 * SR)     # 경계 쉼을 찾는 창: 두 낱말 사이 ± 이만큼(받아쓰기 낱말 시각의 어긋남)
NEAR = 3                   # 끼운 뒤 검사에서 바꾼 자리 앞 · 뒤로 볼 바뀌지 않는 낱말 수
EDGE = SR                  # 끼운 뒤 받아 적을 둘레: 볼 낱말 바깥으로 이만큼 더
SIDE = {'before': '앞 말', 'old': '옛 문장', 'after': '뒤 말', 'mixed': '경계에 걸친 낱말'}
FF = None                  # ffmpeg — main이 인자로 정한다
norm = lambda s: ' '.join(s.split())


def pcm(p):
    b = subprocess.check_output([str(FF), '-v', 'error', '-i', str(p), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'])
    return np.frombuffer(b, dtype=np.int16).astype(np.int32)


def write_wav(path, x):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.clip(x, -32768, 32767).astype(np.int16).tobytes())


def db_windows(x):
    n = len(x) // WIN
    rms = np.sqrt((x[:n * WIN].astype(np.float64).reshape(n, WIN) ** 2).mean(axis=1)) / 32768
    return 20 * np.log10(np.maximum(rms, 1e-9)), WIN


def silences(x, thr_db=-40, min_s=0.15):
    db, win = db_windows(x)
    quiet = db < thr_db
    out, i, n = [], 0, len(db)
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) * win >= min_s * SR:
                out.append((i * win, j * win))
            i = j
        else:
            i += 1
    return out


def trim(x, thr_db=-40):
    db, win = db_windows(x)
    loud = np.where(db >= thr_db)[0]
    a, b = max(0, loud[0] * win - win * 3), min(len(x), (loud[-1] + 1) * win + win * 3)
    return x[a:b]


def cap_pauses(x, cap=0.45):
    out, last = [], 0
    for a, b in silences(x, min_s=cap):
        keep = int(cap * SR)
        out += [x[last:a + keep // 2], x[b - keep // 2:b]]
        last = b
    out.append(x[last:])
    return np.concatenate(out)


# ── 받아 적은 낱말: [글, 시작 샘플, 끝 샘플, 번호] — 번호는 처음 받아 적은 차례(끼운 새 문장은 None) ──

def letters(ch):
    """견줄 글자 하나 — 작은 글자(said와 받아 적은 글을 맞댈 때)."""
    low = ch.lower()
    return [low if len(low) == 1 else ch]


JONG = {chr(j): chr(c) for j, c in zip((0x11A8, 0x11A9, 0x11AB, 0x11AE, 0x11AF, 0x11B7, 0x11B8, 0x11BA, 0x11BB, 0x11BD, 0x11BE, 0x11BF, 0x11C0, 0x11C1, 0x11C2),
                                       (0x1100, 0x1101, 0x1102, 0x1103, 0x1105, 0x1106, 0x1107, 0x1109, 0x110A, 0x110C, 0x110E, 0x110F, 0x1110, 0x1111, 0x1112))}


def sounds(ch):
    """견줄 소리 글자 — 한글은 자모로 풀어 소리 없는 첫소리 ㅇ을 빼고 받침은 첫소리 꼴로 둔다(받아쓰기끼리 견줄 때: 같은 소리를 「쿼리요 · 퀄이요」처럼 달리 이어 적어도 같게)."""
    return [JONG.get(c, c) for c in unicodedata.normalize('NFD', ch.lower()) if c != 'ᄋ']


def flat(parts, unit):
    """[(글, 주인)] → 견줄 글자(빈칸 · 문장부호를 빼고 unit으로 푼 것)와 글자마다 주인."""
    s, own = [], []
    for text, o in parts:
        for ch in bare(text):
            for u in unit(ch):
                s.append(u); own.append(o)
    return ''.join(s), own


def pairs(ref, hyp):
    """said와 받아 적은 글을 글자로 맞대어(difflib — 차례를 지킨다) 맞은 글자마다 (ref 주인, hyp 주인)을 낸다."""
    r, ro = flat(ref, letters); h, ho = flat(hyp, letters)
    sm = difflib.SequenceMatcher(None, r, h, autojunk=False)
    return [(ro[b.a + d], ho[b.b + d]) for b in sm.get_matching_blocks() for d in range(b.size)]


def heard_words(ref, hyp):
    """받아 적은 글끼리 소리 글자로 맞대어, ref 낱말마다 들렸는지 — 그 낱말 소리 글자의 절반 이상(둘 이상)이 한 덩어리로 이어 맞으면 들린 것
    (흩어진 글자 몇이 우연히 맞은 것은 들린 것으로 치지 않는다). ref = [(글, 주인)] — 주인마다 참 · 거짓."""
    r, ro = flat(ref, sounds); h, _ = flat(hyp, sounds)
    run = {}
    for b in difflib.SequenceMatcher(None, r, h, autojunk=False).get_matching_blocks():
        last, n = None, 0
        for d in range(b.size):
            o = ro[b.a + d]
            n = n + 1 if o == last else 1
            last = o
            run[o] = max(run.get(o, 0), n)
    size = {}
    for o in ro:
        size[o] = size.get(o, 0) + 1
    return {o: run.get(o, 0) >= max(min(2, k), (k + 1) // 2) for o, k in size.items()}


def align(said, ws):
    """낱말마다 맞은 said 글자 자리(차례대로). 글자 절반이 안 맞은 낱말(받아쓰기가 영문 · 숫자 · 낱말을 달리 적은 것)은 빈 목록 — 경계와 검사에 쓰지 않는다."""
    hits = [[] for _ in ws]
    for i, k in pairs([(ch, i) for i, ch in enumerate(said)], [(w[0], k) for k, w in enumerate(ws)]):
        hits[k].append(i)
    return [h if 2 * len(h) >= max(1, len(bare(w[0]))) else [] for h, w in zip(hits, ws)]


def side(h, i0, i1):
    """맞은 said 자리로 본 낱말의 쪽: 옛 글 [i0, i1)의 앞 · 안 · 뒤, 또는 경계에 걸침."""
    return 'before' if h[-1] < i0 else 'after' if h[0] >= i1 else 'old' if h[0] >= i0 and h[-1] < i1 else 'mixed'


def heard_span(w, loud, sil):
    """낱말이 실제로 소리 나는 (시작, 끝, 가운데) 샘플 — 받아쓰기는 낱말 앞뒤의 쉼과 이웃 낱말 꼬리를 그 낱말에 붙여 적을 때가 있어, 낱말 시각을 그 안의 쉼(sil)으로
    나눈 조각 가운데 소리 나는 창(-40 dBFS 이상인 10ms)이 가장 많은 조각을 쓴다. 소리 나는 창이 없으면 받아 적은 시각 그대로."""
    s, e = w[1], w[2]
    pieces, at = [], s
    for a, b in sil:
        if b > s and a < e:
            if a > at:
                pieces.append((at, a))
            at = max(at, b)
    if e > at:
        pieces.append((at, e))
    best = None
    for a, b in pieces:
        i0 = a // WIN
        idx = np.nonzero(loud[i0:max(i0 + 1, -(-b // WIN))])[0]
        if len(idx) and (best is None or len(idx) > len(best[1])):
            best = (i0, idx)
    if best is None:
        return s, e, (s + e) // 2
    i0, idx = best
    return (i0 + idx[0]) * WIN, (i0 + idx[-1] + 1) * WIN, int((i0 + idx.mean() + 0.5) * WIN)


def cut_at(cid, sil, loud, ws, hits, p, what):
    """said 글자 자리 p(앞 말과 뒤 말 사이)의 경계 쉼 — p 앞에 맞은 끝 낱말과 p 뒤에 맞은 첫 낱말 사이(± SLACK)에서 가장 긴 쉼. 찾지 못하면 멈춘다."""
    a = [k for k, h in enumerate(hits) if h and h[-1] < p]
    b = [k for k, h in enumerate(hits) if h and h[0] >= p]
    if not a or not b:
        raise SystemExit(f'{cid}: {what} — 받아 적은 낱말에서 그 {"앞" if not a else "뒤"} 말을 찾지 못함'
                         f'(받아 적은 글: 「{" ".join(w[0] for w in ws)[:160]}」)')
    k0, k1 = a[-1], b[0]
    e0, s1 = heard_span(ws[k0], loud, sil)[1], heard_span(ws[k1], loud, sil)[0]
    lo, hi = min(e0, s1) - SLACK, max(e0, s1) + SLACK
    c = [s for s in sil if s[1] > lo and s[0] < hi]
    if not c:
        raise SystemExit(f'{cid}: {what} — 받아 적은 낱말 「{ws[k0][0]}」({e0 / SR:.2f}초)와 「{ws[k1][0]}」({s1 / SR:.2f}초) 사이에'
                         ' 쉼(-40 dBFS 아래 0.15초 넘게)이 없다')
    return max(c, key=lambda s: s[1] - s[0])


def guard(cid, ws, cen, hits, i0, i1, a, b, what):
    """고른 자리가 낱말과 맞는지: 옛 글 [i0, i1)에 맞은 낱말은 [a, b) 샘플 안에, 그 앞 · 뒤 글에 맞은 낱말은 그 밖(앞 · 뒤)에 있어야 한다(cen — 낱말마다 소리 난 데의 가운데)."""
    bad = []
    for w, m, h in zip(ws, cen, hits):
        if not h:
            continue
        where = side(h, i0, i1)
        if not {'before': m < a, 'after': m >= b, 'old': a <= m < b}.get(where, False):
            bad.append(f'「{w[0]}」({m / SR:.2f}초 · {SIDE[where]})')
    if bad:
        raise SystemExit(f'{cid}: {what} — 고른 자리 {a / SR:.2f} ~ {b / SR:.2f}초가 받아 적은 낱말과 어긋난다: ' + ' · '.join(bad))


def look(ws, hits, i0, i1, mid, b, d, n):
    """끼운 뒤 검사거리: 바꾼 글 [i0, i1)의 앞 · 뒤로 바뀌지 않는 낱말 NEAR개씩(원래 음성의 낱말 가운데 글과 맞은 것 — 경계와 상관없이 글로 고른다)과,
    고친 음성 n샘플에서 그 낱말이 있어야 할 둘레 — 앞 낱말은 제자리, 뒤 낱말은 지금 음성의 b(뒤 경계) 뒤에서 d샘플 밀린 자리, 바깥으로 EDGE씩 더."""
    real = [(w, h) for w, h in zip(ws, hits) if h and w[3] is not None]
    pre, post = [w for w, h in real if h[-1] < i0][-NEAR:], [w for w, h in real if h[0] >= i1][:NEAR]
    lo = max(0, pre[0][1] - EDGE) if pre else 0
    hi = min(n, max(b + d, post[-1][2] + d) + EDGE) if post else n
    return {'pre': [w[0] for w in pre], 'mid': mid, 'post': [w[0] for w in post], 'clip': (lo, max(lo + SR, hi))}


def move(ws, cen, a, b, d, new=()):
    """음성을 고친 뒤의 낱말: [0, a)는 제자리, [a, b)에 있던 낱말은 빠지고 그 자리에 새 문장 낱말(new), [b, 끝)은 d샘플 뒤로(guard와 같이 소리 난 데의 가운데로 가른다)."""
    return [w for w, m in zip(ws, cen) if m < a] + list(new) + [[w[0], w[1] + d, w[2] + d, w[3]] for w, m in zip(ws, cen) if m >= b]


# ── 두 갈래 ──

def widen(j, meta, A, ws):
    """쉼 늘리기: 문장 after 뒤의 쉼 한가운데에 pause_ms만큼 조용함을 넣는다(새로 사지 않는다). 그 뒤의 말은 pause_ms만큼 늦어진다."""
    cid, after, said_old = j['cue'], j['after'], meta['said']
    if said_old.count(after) != 1:
        raise SystemExit(f'{cid}: 앞 문장 「{after}」이 음성 기록 said에 한 번이 아니다')
    i1 = said_old.index(after) + len(after)
    if i1 >= len(said_old.rstrip()):
        raise SystemExit(f'{cid}: 「{after}」가 큐의 끝 문장이다 — 큐 사이 쉼은 녹화 제어 gap이나 HOLDS로 늘린다')
    what = f'앞 문장 「{after[:30]}」 뒤 쉼'
    hits, sil, loud = align(said_old, ws), silences(A), db_windows(A)[0] >= -40
    cen = [heard_span(w, loud, sil)[2] for w in ws]
    s = cut_at(cid, sil, loud, ws, hits, i1, what)
    pos, pad = (s[0] + s[1]) // 2, round(j['pause_ms'] * SR / 1000)
    guard(cid, ws, cen, hits, i1, i1, pos, pos, what)
    out = np.concatenate([A[:pos], np.zeros(pad, dtype=np.int32), A[pos:]])
    r = {'cue': cid, 'old_s': round(len(A) / SR, 3), 'new_s': round(len(out) / SR, 3), 'pause_at_s': round(pos / SR, 3),
         'boundary': [round(s[0] / SR, 2), round(s[1] / SR, 2)], 'pause_ms': j['pause_ms']}
    return (out, r, said_old, 0, {'from_s': round(pos / SR, 3), 'pause_ms': j['pause_ms'], 'note': j.get('why') or '쉼 늘리기(문장바꾸기.py)'}, (pos, pos, pad), None,
            look(ws, hits, i1, i1, '', pos, pad, len(out)), move(ws, cen, pos, pos, pad), what)


def replace(j, meta, A, ws, N, nmeta, nws):
    """문장 바꾸기: 옛 문장 old 자리에 새 음성 N(new를 다듬은 것)을 끼운다(뒤에 남기는 말은 원래 시각 그대로).
    nws = N을 받아 적은 낱말(같은 큐에 뒤 일감이 있을 때만 — 그 일감이 새 문장 안의 경계를 고른다) 또는 None(새 문장은 said 글 그대로 낱말 하나)."""
    cid, old, nid, to_end, early = j['cue'], j['old'], j['new'], j.get('to_end', False), j.get('early', 0)
    said_old = meta['said']
    if said_old.count(old) != 1:
        raise SystemExit(f'{cid}: 옛 문장 「{old}」이 음성 기록 said에 한 번이 아니다')
    i0 = said_old.index(old)
    i1 = i0 + len(old)
    rest = said_old[i1:].strip()
    if to_end and rest:
        raise SystemExit(f'{cid}: to_end인데 옛 문장 「{old[:30]}」 뒤에 말 「{rest[:30]}」이 남는다 — 그 말까지 old에 넣거나 to_end를 뺀다')
    if not to_end and not rest:
        raise SystemExit(f'{cid}: 옛 문장 「{old[:30]}」이 큐 끝 문장이다 — to_end: true로 준다')
    what = f'옛 문장 「{old[:30]}」'
    hits, sil, loud = align(said_old, ws), silences(A), db_windows(A)[0] >= -40
    cen = [heard_span(w, loud, sil)[2] for w in ws]
    got = sum(len(h) for h in hits if h and side(h, i0, i1) == 'old')
    if 3 * got < len(bare(old)):
        raise SystemExit(f'{cid}: 받아 적은 낱말에서 {what}을 찾지 못함(맞은 글자 {got}/{len(bare(old))} — 받아 적은 글: 「{" ".join(w[0] for w in ws)[:160]}」)')
    first = not said_old[:i0].strip()
    if first:   # 큐 첫 문장 — 말머리(첫 소리)부터 바꾼다
        start = int(np.nonzero(loud)[0][0] * WIN)
        s0 = (0, start)
    else:
        s0 = cut_at(cid, sil, loud, ws, hits, i0, what + ' 앞 경계')
        start = s0[1]
    old_start = start
    if not first:
        start = max(s0[0] + int(0.45 * SR), start - int(early * SR))
    if to_end:
        tail_sil = len(A) - (old_start + len(trim(A[old_start:])))
        out = np.concatenate([A[:start], N, np.zeros(max(0, tail_sil), dtype=np.int32)])
        s1, kept, shift, edit = None, None, 0, (start, len(A) + 1, 0)   # 끝까지 바꾼다 — 음성 끝(끝 문장을 덜어 낸 자리)까지 바뀐 자리다
    else:
        s1 = cut_at(cid, sil, loud, ws, hits, i1, what + ' 뒤 경계')
        if s1[0] < old_start:
            raise SystemExit(f'{cid}: {what}의 뒤 경계 쉼({s1[0] / SR:.2f}초)이 앞 경계({old_start / SR:.2f}초)보다 앞이다')
        nxt = s1[1]
        gap = nxt - start - len(N)
        minimum = int(0.30 * SR)
        shift = max(0, minimum - gap)
        out = np.concatenate([A[:start], N, np.zeros(max(gap, minimum), dtype=np.int32), A[nxt:]])
        kept, edit = round(nxt / SR, 3), (start, nxt, shift)
    guard(cid, ws, cen, hits, i0, i1, old_start, min(edit[1], len(A)), what)   # [start, old_start)는 앞 경계 쉼 안이다
    tail_cut = 0
    if len(out) > len(A) and not j.get('allow_s'):   # 길어진 만큼 끝의 조용한 꼬리를 줄인다(0.05초는 남긴다) — 말 자체는 자르지 않는다
        db, win = db_windows(out)
        last_loud = (int(np.where(db >= -40)[0][-1]) + 1) * win
        tail_cut = max(0, min(len(out) - len(A), len(out) - last_loud - int(0.05 * SR)))
        out = out[:len(out) - tail_cut]
    ow = [heard_span(w, loud, sil) for w, h in zip(ws, hits) if h and side(h, i0, i1) == 'old']
    r = {'cue': cid, 'old_s': round(len(A) / SR, 3), 'new_s': round(len(out) / SR, 3), 'tail_cut_ms': round(tail_cut / SR * 1000), 'start_s': round(start / SR, 3),
         'boundary0': [round(s0[0] / SR, 2), round(s0[1] / SR, 2)], 'boundary1': None if to_end else [round(s1[0] / SR, 2), round(s1[1] / SR, 2)],
         'old_words_s': [round(ow[0][0] / SR, 2), round(ow[-1][1] / SR, 2)], 'old_sentence_s': None if to_end else round((s1[0] - old_start) / SR, 3),
         'new_sentence_s': round(len(N) / SR, 3), 'kept_from_s': kept, 'kept_shift_ms': round(shift / SR * 1000)}
    return (out, r, said_old.replace(old, nmeta['said']), nmeta['credits'], {'from_s': round(start / SR, 3), 'new': nid, 'note': '말만 고침 — 바꾼 문장만 새로 사 원래 음성의 그 자리에 끼움(문장바꾸기.py)'},
            edit, (old, nmeta['said'], nmeta['text']), look(ws, hits, i0, i1, nmeta['said'], min(edit[1], len(A)), shift, len(out)),
            move(ws, cen, start, edit[1], shift, [[t, start + a, start + b, f'{nid}:{k}'] for k, (t, a, b, _) in enumerate(nws)] if nws else [[nmeta['said'], start, start + len(N), None]]), what)


def recut(cid, meta, A, out, edit, swap, r, cue_text):
    """덜기 기록 맞추기(머리말) — 덜기 기록이 없는 큐면 None. edit = (a, b, d): 지금 음성 A의 [0, a)는 제자리, [b, 끝)은 d샘플 뒤로 가고(새 음성 끝을 넘지 않는다),
    그 사이는 바뀐 자리다. swap = (said 꼴 옛 문장, 새 said, 새 글) 또는 None. 돌려주는 before_cuts의 자르기 전 길이는 음성을 쓸 때 맞춘다."""
    if not meta.get('cuts'):
        return None
    if not meta.get('before_cuts'):
        raise SystemExit(f'{cid}: 음성 기록에 cuts는 있는데 before_cuts가 없다 — 줄이기.py가 남긴 덜기 기록이 아니다')
    a, b, d = edit
    cuts, shifts, gone, gone_a = [], [], 0, 0
    for c in sorted(meta['cuts'], key=lambda c: c['from_ms']):
        at = round(c['from_ms'] * SR / 1000) - gone   # 이 자른 자리가 지금 음성에서 이어 붙은 곳
        gone += round((c['to_ms'] - c['from_ms']) * SR / 1000)
        if a < at < b:
            raise SystemExit(f"{cid}: 덜어 낸 「{c['drop'][:40]}」의 자른 자리(지금 음성 {at / SR:.2f}초)가 바꿀 자리 {a / SR:.2f} ~ {min(b, len(A)) / SR:.2f}초 안에 든다"
                             ' — 덜기 기록을 맞출 수 없다. 덜기 전 원래 음성에 바꿔 끼운 뒤 줄이기.py로 다시 던다')
        if at <= a:
            gone_a = gone
        ms = 0 if at <= a else round((min(at + d, len(out)) - at) / SR * 1000)   # 밀린 ms — HOLDS의 ms(보고 kept_shift_ms · pause_ms)와 같은 반올림
        shifts.append(ms)
        cuts.append(dict(c, from_ms=c['from_ms'] + ms, to_ms=c['to_ms'] + ms))
    before = dict(meta['before_cuts'])
    if swap:
        old, said, text = swap
        for k, v in (('text', text), ('said', said)):
            if before[k].count(old) != 1:
                raise SystemExit(f'{cid}: 옛 문장 「{old}」(said 꼴)이 자르기 전 기록 before_cuts.{k}에 한 번이 아니다 — 덜기 기록을 맞출 수 없다')
            before[k] = before[k].replace(old, v)
    left = before['text']
    for c in cuts:   # encode.py가 보는 것: 자르기 전 글에서 덜어 낸 문장을 빼면 큐 파일 글이다
        if left.count(c['drop']) != 1:
            raise SystemExit(f"{cid}: 덜어 낸 문장 「{c['drop'][:40]}」이 맞춘 자르기 전 글에 한 번이 아니다")
        left = left.replace(c['drop'], '', 1)
    if norm(left) != norm(cue_text):
        raise SystemExit(f'{cid}: 맞춘 자르기 전 글에서 덜어 낸 문장을 빼면 큐 파일 글과 다르다 — 큐 파일 · 일감의 old · 새 음성 글을 맞춘다')
    r['cuts_shift_ms'] = shifts
    if d:
        r['shift_at_before_cuts_s'] = round((b + gone_a) / SR, 3)
    return {'cuts': cuts, 'before_cuts': before}


def heard_check(clips, report):
    """끼운 뒤 검사(머리말): 일감마다 고친 음성에서 잘라 둔 둘레(look의 clip)를 한 번에 받아 적고, 앞 · 뒤 바뀌지 않는 낱말이 차례대로 들리는지 본다.
    clips = [(일감 차례, 큐, 일감 이름, 잘라 둔 wav, look)]. 걸린 것 목록을 돌려준다."""
    heard = transcribe([c[3] for c in clips]) if clips else {}
    fails = []
    for n, cid, what, f, lk in clips:
        hyp = heard[str(f)]
        ref = [(t, ('pre', i)) for i, t in enumerate(lk['pre'])] + [(lk['mid'], ('mid', 0))] + [(t, ('post', i)) for i, t in enumerate(lk['post'])]
        ok = heard_words(ref, [(t, k) for k, (t, _, _) in enumerate(hyp)])
        miss = [t for t, o in ref if o[0] != 'mid' and not ok.get(o, False)]
        text = ' '.join(t.strip() for t, _, _ in hyp)
        report[n].update(kept_words=[' '.join(lk['pre']), ' '.join(lk['post'])], heard_ok=not miss)
        if miss:
            fails.append(f'{cid}: {what} — 끼운 뒤 다시 받아 적은 둘레({lk["clip"][0] / SR:.2f} ~ {lk["clip"][1] / SR:.2f}초)에 바뀌지 않는 이웃 낱말 「{" ".join(miss)}」이 없다'
                         f'(볼 낱말: 앞 「{" ".join(lk["pre"])}」 · 뒤 「{" ".join(lk["post"])}」, 들린 말: 「{text[:200]}」)')
    return fails


def spliced_list(meta, entry):
    """음성 기록의 spliced(끼운 기록)에 한 칸 더한 목록 — 옛 기록은 한 칸짜리 사전일 수 있다."""
    old = meta.get('spliced')
    return (old if isinstance(old, list) else ([old] if old else [])) + [entry]


def whisper_jobs(AUD, NEW, cue, jobs, mine, report):
    """[받아쓰기 길] 일감 차례 mine의 일감을 끼운다(머리말). report[n]에 보고를 채운다. 돌려준다: (큐마다 상태, 끼운 뒤 검사에 걸린 것)."""
    order = list(dict.fromkeys(jobs[n]['cue'] for n in mine))
    st = {cid: {'meta': json.loads((AUD / (cid + '.json')).read_text(encoding='utf-8')), 'A': pcm(AUD / (cid + '.mp3')), 'recut': False} for cid in order}
    news = {n: (cap_pauses(trim(pcm(NEW / (jobs[n]['new'] + '.mp3')))), json.loads((NEW / (jobs[n]['new'] + '.json')).read_text(encoding='utf-8')))
            for n in mine if 'pause_ms' not in jobs[n]}
    with tempfile.TemporaryDirectory(prefix='sentswap_') as tmp:
        tmp = Path(tmp)
        later = [n for n in news if any(k['cue'] == jobs[n]['cue'] for k in jobs[n + 1:])]   # 같은 큐에 뒤 일감이 있는 새 문장 — 그 안의 낱말 시각도 받아 둔다
        for n in later:
            write_wav(tmp / f'new_{n:03d}.wav', news[n][0])
        heard = transcribe([AUD / (cid + '.mp3') for cid in order] + [tmp / f'new_{n:03d}.wav' for n in later])   # 큐마다 원래 음성을 한 번
        for cid in order:
            st[cid]['ws'] = [[t.strip(), round(a * SR), round(b * SR), k] for k, (t, a, b) in enumerate(heard[str(AUD / (cid + '.mp3'))])]
            st[cid]['orig_ms'] = st[cid]['meta']['duration_ms']
        clips = []
        for n in mine:
            j = jobs[n]
            cid = j['cue']
            s = st[cid]
            meta, A = s['meta'], s['A']
            if 'pause_ms' in j:
                out, r, said_new, add_credits, entry, edit, swap, lk, ws2, what = widen(j, meta, A, s['ws'])
            else:
                nws = [[t.strip(), round(a * SR), round(b * SR), None] for t, a, b in heard[str(tmp / f'new_{n:03d}.wav')]] if n in later else None
                out, r, said_new, add_credits, entry, edit, swap, lk, ws2, what = replace(j, meta, A, s['ws'], *news[n], nws)
            rec = recut(cid, meta, A, out, edit, swap, r, cue[cid])
            report[n] = r
            if len(out) > len(A) + max(SR // 10, int(j.get('allow_s', 0) * SR)):   # allow_s = 다음 말 0.3초 전까지 남은 자리(합성 도구 encode.py와 같은 기준) — 모자라면 HOLDS로 화면을 멈춰 자리를 만든다
                raise SystemExit(f'{cid}: 새 음성이 원래보다 0.1초 넘게 김 — {len(out) / SR:.2f}s > {len(A) / SR:.2f}s ({json.dumps(r, ensure_ascii=False)})')
            meta.update(text=cue[cid], said=said_new, credits=meta.get('credits', 0) + add_credits, spliced=spliced_list(meta, entry))
            if rec:
                meta.update(rec)
                s['recut'] = True
            s['A'], s['ws'] = out, ws2
            f = tmp / f'{n:03d}_{cid}.wav'   # 이 일감 직후 음성에서 볼 낱말 둘레 — 같은 큐의 뒤 일감이 바꾸기 전의 것
            write_wav(f, out[lk['clip'][0]:lk['clip'][1]])
            clips.append((n, cid, what, f, lk))
        return st, heard_check(clips, report)


def whisper_write(AUD, KEEP, cue, st):
    for cid, s in st.items():
        meta = s['meta']
        for ext in ('.mp3', '.json'):
            if not (KEEP / (cid + ext)).exists():
                shutil.copy2(AUD / (cid + ext), KEEP / (cid + ext))
        wav = KEEP / (cid + '_new.wav')
        write_wav(wav, s['A'])
        subprocess.run([str(FF), '-v', 'error', '-y', '-i', str(wav), '-c:a', 'libmp3lame', '-b:a', '128k', '-ar', str(SR), str(AUD / (cid + '.mp3'))], check=True)
        meta['duration_ms'] = round(len(pcm(AUD / (cid + '.mp3'))) / SR * 1000)
        if s['recut']:   # 자르기 전 길이도 이 큐 음성 길이가 바뀐 만큼 — encode.py가 「자르기 전 길이 − 자른 길이」를 이 음성 길이와 견준다
            meta['before_cuts']['duration_ms'] += meta['duration_ms'] - s['orig_ms']
        assert meta['text'] == cue[cid], (cid, '큐 파일 글과 다름')
        (AUD / (cid + '.json')).write_bytes(json.dumps(meta, ensure_ascii=False, indent=1).encode('utf-8'))   # 줄 끝을 바꾸지 않게 바이트로 쓴다(CLAUDE.md 6절)


# ── [글자 시각 길] ──

AL_KEYS = {'replace': {'cue', 'old', 'new', 'to_end', 'dry'}, 'widen': {'cue', 'after', 'pause_ms', 'why', 'dry'}}


def al_record(cid, m, what):
    """글자 시각 음성 기록의 꼴을 보고 (said, 글자 시각)을 돌려준다 — said · read_as · comma_pause 칸, alignment 꼴(문장끼우기와 같은 검사), 받은 글자 = said."""
    for k in ('said', 'read_as', 'comma_pause', 'alignment'):
        if k not in m:
            raise SystemExit(f'{cid}: {what} 음성 기록에 {k} 칸이 없다 — 포털 촬영도구/voice.py가 글자 시각과 함께 산 기록이 아니다')
    try:
        ch = 문장끼우기._시각_꼴(m['alignment'], f'{cid} {what} 음성 기록의 alignment')[0]
    except SystemExit as e:
        raise SystemExit(f'{cid}: {e}') from None
    if ''.join(ch) != m['said']:
        raise SystemExit(f'{cid}: {what} 음성 기록의 alignment 글자를 이으면 said와 다르다 — 다른 음성의 글자 시각이다')
    return m['said'], m['alignment']


def put_silence(x, al, pos, n):
    """표본 자리 pos에 조용함 n표본을 넣고, pos 뒤(같은 때 포함)의 글자 시각을 n표본만큼 민다. 돌려준다: (새 표본, 새 글자 시각)."""
    t, d = pos / SR, n / SR
    mv = lambda v: round(v + d, 3) if v >= t else v
    al2 = {'characters': list(al['characters']), 'character_start_times_seconds': [mv(v) for v in al['character_start_times_seconds']],
           'character_end_times_seconds': [mv(v) for v in al['character_end_times_seconds']]}
    return x[:pos] + array('h', [0]) * n + x[pos:], al2


def al_replace(j, meta, A, al, NEW):
    """문장 바꾸기(글자 시각 길): 새 문장(글자 시각과 함께 산 음성)을 문장끼우기.끼우기로 옛 문장 자리에 끼운다."""
    cid, old, nid = j['cue'], j['old'], j['new']
    said_old = meta['said']
    if said_old.count(old) != 1:
        raise SystemExit(f'{cid}: 옛 문장 「{old}」이 음성 기록 said에 한 번이 아니다')
    rest = said_old[said_old.index(old) + len(old):].strip()
    if j.get('to_end', False) and rest:
        raise SystemExit(f'{cid}: to_end인데 옛 문장 「{old[:30]}」 뒤에 말 「{rest[:30]}」이 남는다 — 그 말까지 old에 넣거나 to_end를 뺀다')
    if not j.get('to_end', False) and not rest:
        raise SystemExit(f'{cid}: 옛 문장 「{old[:30]}」이 큐 끝 문장이다 — to_end: true로 준다')
    nmeta = json.loads((NEW / (nid + '.json')).read_text(encoding='utf-8'))
    if 'alignment' not in nmeta:
        raise SystemExit(f'{cid}: 글자 시각이 있는 큐에 글자 시각 없이 산 새 문장 {nid}을 끼울 수 없다 — 그 문장을 포털 촬영도구/voice.py로 다시 산다')
    nsaid, nal = al_record(cid, nmeta, f'새 문장 {nid}')
    if not isinstance(nmeta.get('credits'), int):
        raise SystemExit(f'{cid}: 새 문장 {nid}의 음성 기록에 깎인 크레딧(credits)이 없다 — voice.py가 산 뒤 멈춘 기록이다(계정에서 지출을 확인한 뒤 기록에 적는다)')
    if (nmeta['read_as'], nmeta['comma_pause']) != (meta['read_as'], meta['comma_pause']):
        raise SystemExit(f'{cid}: 새 문장 {nid}을 산 read_as · comma_pause({nmeta["read_as"]}, {nmeta["comma_pause"]})가 큐 음성({meta["read_as"]}, {meta["comma_pause"]})과 다르다')
    out, al2, rows = 문장끼우기.끼우기(A, al, [{'옛': old, '소리': 문장끼우기.읽기(NEW / (nid + '.mp3'), FF), '시각': nal}])
    said_new = said_old.replace(old, nsaid)
    if ''.join(al2['characters']) != said_new:   # 문장끼우기의 약속(옛 문장 자리를 새 문장 글자로) — 어긋나면 그 도구의 결함이다
        raise SystemExit(f'{cid}: 끼운 글자 시각의 글이 옛 said에서 옛 문장을 새 문장으로 바꾼 글과 다르다(문장끼우기.py 결함)')
    row = rows[0]
    r = {'cue': cid, 'path': '글자 시각', 'old_s': round(len(A) / SR, 3), 'new_s': round(len(out) / SR, 3), 'old_said': old, 'new_said': nsaid,
         '원래_초': row['원래_초'], '새_초': row['새_초'], '늘어난_ms': row['늘어난_ms'], '경계_초': row['경계_초']}
    entry = {'from_s': row['원래_초'][0], 'new': nid, '원래_초': row['원래_초'], '새_초': row['새_초'], '늘어난_ms': row['늘어난_ms'],
             'previous_text': nmeta.get('previous_text'), 'next_text': nmeta.get('next_text'),
             'note': '말만 고침 — 바꾼 문장만 글자 시각과 함께 새로 사 그 자리에 끼움(문장바꾸기.py → 문장끼우기.py)'}
    return out, al2, said_new, nmeta['credits'], entry, r


def al_widen(j, meta, A, al):
    """쉼 늘리기(글자 시각 길): 문장 after 뒤 조용한 곳 한가운데에 pause_ms만큼 조용함을 넣는다."""
    cid, after, said_old = j['cue'], j['after'], meta['said']
    if said_old.count(after) != 1:
        raise SystemExit(f'{cid}: 앞 문장 「{after}」이 음성 기록 said에 한 번이 아니다')
    if said_old.index(after) + len(after) >= len(said_old.rstrip()):
        raise SystemExit(f'{cid}: 「{after}」가 큐의 끝 문장이다 — 큐 사이 쉼은 녹화 제어 gap이나 맞추기로 늘린다')
    q = 문장끼우기.자리(A, al, after)['뒤']
    pos, pad = (q[0] + q[1]) // 2, round(j['pause_ms'] * SR / 1000)
    out, al2 = put_silence(A, al, pos, pad)
    r = {'cue': cid, 'path': '글자 시각', 'old_s': round(len(A) / SR, 3), 'new_s': round(len(out) / SR, 3), 'pause_at_s': round(pos / SR, 3),
         'boundary': [round(q[0] / SR, 3), round(q[1] / SR, 3)], 'pause_ms': j['pause_ms']}
    return out, al2, said_old, 0, {'from_s': round(pos / SR, 3), 'pause_ms': j['pause_ms'], 'note': j.get('why') or '쉼 늘리기(문장바꾸기.py)'}, r


def align_jobs(AUD, NEW, cue, jobs, mine, report):
    """[글자 시각 길] 일감 차례 mine의 일감을 끼운다(머리말). report[n]에 보고를 채운다. 돌려준다: 큐마다 {meta, A}(고친 기록 · 표본)."""
    st = {}
    for n in mine:
        j = jobs[n]
        cid, kind = j['cue'], 'widen' if 'pause_ms' in j else 'replace'
        if set(j) - AL_KEYS[kind]:
            raise SystemExit(f'{cid}: 글자 시각 길의 {"쉼 늘리기" if kind == "widen" else "문장 바꾸기"} 일감에 받지 않는 칸 {sorted(set(j) - AL_KEYS[kind])} — '
                             'early · allow_s는 받아쓰기 길(화면이 구워진 take)에서만 쓴다')
        if cid not in st:
            meta = json.loads((AUD / (cid + '.json')).read_text(encoding='utf-8'))
            if meta.get('cuts'):
                raise SystemExit(f'{cid}: 덜기 기록(cuts)이 있는 글자 시각 음성 — 줄이기.py는 글자 시각을 맞추지 않으므로 이 길에서 끼우지 않는다(대본에서 덜고 그 큐를 다시 산다)')
            al_record(cid, meta, '큐')
            st[cid] = {'meta': meta, 'A': 문장끼우기.읽기(AUD / (cid + '.mp3'), FF), 'al': meta['alignment']}
        s = st[cid]
        if kind == 'widen':
            out, al2, said_new, add, entry, r = al_widen(j, s['meta'], s['A'], s['al'])
        else:
            out, al2, said_new, add, entry, r = al_replace(j, s['meta'], s['A'], s['al'], NEW)
        report[n] = r
        s['meta'].update(text=cue[cid], said=said_new, credits=(s['meta'].get('credits') or 0) + add, spliced=spliced_list(s['meta'], entry))
        s['A'], s['al'] = out, al2
    for cid, s in st.items():   # 끼운 뒤: 큐 파일 글로 voice.py가 보낼 said와 같아야 한다
        m = s['meta']
        want = said_of(cue[cid], '실습', read_as=m['read_as'], comma_pause=m['comma_pause'])
        if want != m['said']:
            raise SystemExit(f'{cid}: 끼운 뒤 said가 큐 파일 글의 said와 다르다 — 일감(old · new)과 큐 파일 글이 어긋났다'
                             f'(처음 다른 자리 {next((i for i, (a, b) in enumerate(zip(want, m["said"])) if a != b), min(len(want), len(m["said"])))})')
        m['alignment'] = s['al']
    return st


def align_write(AUD, KEEP, st):
    """큐마다 새 mp3를 먼저 옆 파일로 굽고 다시 풀어 길이를 본 뒤(글자 시각은 굽기 전 표본 기준이다), 다 맞으면 원래 판을 보관하고 바꿔 넣는다."""
    tmp = {cid: AUD / (cid + '.끼우는중.mp3') for cid in st}
    try:
        for cid, s in st.items():
            문장끼우기.쓰기(s['A'], tmp[cid], FF)
            n = len(문장끼우기.읽기(tmp[cid], FF))
            if n != len(s['A']):
                raise SystemExit(f'{cid}: 구운 mp3를 다시 푼 길이 {n}표본이 굽기 전 {len(s["A"])}표본과 달라 글자 시각이 어긋난다 — 아무 파일도 바꾸지 않았다')
            s['meta']['duration_ms'] = round(n / SR * 1000)
        for cid, s in st.items():
            for ext in ('.mp3', '.json'):
                if not (KEEP / (cid + ext)).exists():
                    shutil.copy2(AUD / (cid + ext), KEEP / (cid + ext))
            os.replace(tmp[cid], AUD / (cid + '.mp3'))
            (AUD / (cid + '.json')).write_bytes(json.dumps(s['meta'], ensure_ascii=False).encode('utf-8'))   # voice.py가 쓰는 꼴(한 줄)
    finally:
        for t in tmp.values():
            t.unlink(missing_ok=True)


def main(argv):
    global FF
    AUD, NEW, CUES, KEEP, FF, JOBS = map(Path, argv[1:7])
    os.environ['FFMPEG'] = str(FF)   # 받아쓰기(common.transcribe)도 같은 ffmpeg로 읽는다
    cue = {c['id']: c['text'] for c in json.loads(CUES.read_text(encoding='utf-8'))['cues']}
    jobs = json.loads(JOBS.read_text(encoding='utf-8'))
    flags = {bool(j.get('dry')) for j in jobs}
    if len(flags) > 1:
        raise SystemExit('일감에 dry: true인 것과 아닌 것이 섞였다 — 모든 일감에 같게 준다')
    dry = flags == {True}
    order = list(dict.fromkeys(j['cue'] for j in jobs))
    for cid in order:
        if cid not in cue:
            raise SystemExit(f'{cid}: 큐 파일 {CUES.name}에 없는 큐')
    aligned = {cid for cid in order if 'alignment' in json.loads((AUD / (cid + '.json')).read_text(encoding='utf-8'))}   # 두 길이 갈리는 곳(머리말)
    report = [None] * len(jobs)
    al_st = align_jobs(AUD, NEW, cue, jobs, [n for n, j in enumerate(jobs) if j['cue'] in aligned], report)
    wh = [n for n, j in enumerate(jobs) if j['cue'] not in aligned]
    wh_st, fails = whisper_jobs(AUD, NEW, cue, jobs, wh, report) if wh else ({}, [])
    print(json.dumps(report, ensure_ascii=False, indent=1))
    if fails:
        raise SystemExit('끼운 뒤 받아쓰기 검사에 걸림 — 아무 파일도 바꾸지 않았다\n' + '\n'.join(fails))
    if dry:
        return
    KEEP.mkdir(parents=True, exist_ok=True)
    align_write(AUD, KEEP, al_st)
    whisper_write(AUD, KEEP, cue, wh_st)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv)
