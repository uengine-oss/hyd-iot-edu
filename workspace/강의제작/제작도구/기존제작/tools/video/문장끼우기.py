"""구획 음성 안의 문장 몇 개를 새로 산 문장 음성으로 바꿔 끼운다 — 바뀐 문장만 사서 원래 음성의 그 자리에 넣고, 구획 전체를 다시 사지 않는다. 이론 · 실습이 함께 쓴다.
언제: 산 음성에서 말 몇 문장만 고칠 때, 부르는 쪽이 그 문장만 글자 시각과 함께 산 뒤 · 굽기 전에. 글자 시각이 없는 옛 실습 음성은 촬영도구/문장바꾸기.py(받아쓰기로 경계를 찾는다)로 한다.
쓰는 법:
    <py> workspace/강의제작/제작도구/기존제작/tools/video/문장끼우기.py <구획.mp3> <구획 글자 시각.json> <짝.json> <새 구획.mp3> <새 글자 시각.json>
      짝.json = [{"옛": "바꿀 문장(구획 글자 그대로)", "mp3": "새 문장 음성", "시각": "새 문장 글자 시각 json"}] — 경로는 짝.json이 있는 폴더 기준
      표준 출력(JSON): 짝마다 {"옛", "새", "원래_초": [시작, 끝](들어낸 자리), "새_초": [시작, 끝](새 음성에서 끼운 자리), "늘어난_ms",
                                "경계_초": {"앞": [시작, 끝], "뒤": [시작, 끝]}(고른 조용한 곳), "표본": {"원래": [..], "새": [..]}(같은 자리의 표본 번호 — 초는 ms로 반올림한 값)}
    파이썬: from 문장끼우기 import 끼우기, 파일로_끼우기, 자리, 읽기, 쓰기 — 끼우기(소리, 시각, [{"옛", "소리", "시각"}])는 메모리에서, 파일로_끼우기는 위 명령과 같은 일을 하고,
      자리(소리, 시각, 문장)는 끼우지 않고 그 문장의 경계(들어낼 표본 · 고른 조용한 곳)만 낸다

- 입력 꼴: 소리는 44.1 kHz 한 채널 16비트 표본(mp3는 ffmpeg가 이 꼴로 풀어 읽는다 — ElevenLabs mp3_44100_128이 이 꼴이다). 글자 시각은 ElevenLabs 꼴
  {"characters", "character_start_times_seconds", "character_end_times_seconds"} 세 칸만 있고, 글자는 하나씩, 세 목록 길이가 같고, 시각은 0 이상 · 시작 <= 끝 ·
  시작이 거꾸로 가지 않으며, 끝 글자의 끝이 음성 길이를 0.25초 넘게 지나지 않는다(이론 음성_저장/*.json 2,292개 실측 0.08초). 이론 캐시가 이 꼴이다(받은 정렬을 대본 글자로 되돌린 것).
- 경계: 옛 문장은 구획 글자(characters를 이은 글)에 꼭 한 번 있어야 한다. 앞 경계는 「앞 말의 끝 말 글자 끝 ~ 옛 문장의 첫 말 글자 시작」, 뒤 경계는 「옛 문장의 끝 말 글자 끝 ~
  다음 말의 첫 말 글자 시작」 창과 겹치는 조용한 곳(10ms 창의 세기가 -40 dBFS 아래로 0.15초 넘게 이어진 곳) 가운데 가장 긴 곳이다. 말 글자는 영숫자 · 한글이다 —
  문장부호 글자의 시각은 문장 사이 쉼까지 덮고 있어 경계를 재는 데 쓰지 않는다. 옛 문장이 구획의 첫 문장이면 앞 경계는 음성 머리의 조용한 곳(없으면 머리),
  끝 문장이면 뒤 경계는 음성 끝의 조용한 곳(없으면 끝)이다. 실측(2026-12-02, 통합반 이론 대본 구획 가운데 캐시가 있는 262개 · 문장 4,248개): 4,232개가 경계를 찾았고
  (문장 사이로 고른 곳 0.24 ~ 1.21초, 가운데 0.74초), 16개는 목소리가 문장 사이를 붙여 읽어(그 자리는 -48 ~ -20 dBFS를 오가 0.15초 넘게 조용한 곳이 없다) 멈췄다 —
  14개가 한 구획이다. 그런 문장은 끼우면 이웃 말이 잘리므로, 부르는 쪽이 그 구획을 통째로 다시 산다.
- 자르기: 앞 조용한 곳은 끝의 0.05초(PAD)만, 뒤 조용한 곳은 앞의 PAD만 떼어 그 사이(옛 문장 소리)를 들어내고, 새 문장 음성의 소리 난 데(-40 dBFS 이상인 창의 처음 ~ 끝)
  앞뒤에 PAD씩(모자라면 무음으로) 붙여 그 자리에 넣는다. 그래서 문장 사이 쉼 길이는 원래와 같고(10ms 창 안에서), 바꾸지 않은 표본은 하나도 바뀌지 않는다.
  새 mp3는 libmp3lame 128k로 다시 굽는다 — 바꾸지 않은 곳도 손실 압축을 한 번 더 거친다(표본이 같은 것은 굽기 전까지다).
- 글자 시각: 바꾼 자리 앞 글자는 그대로, 새 문장 글자는 새 음성 안 시각에 끼운 자리를 더하고, 뒤 글자는 늘어난 만큼 민다. 바꾼 자리 안에 걸친 문장 사이 빈칸 ·
  문장부호의 시각은 그 경계로 당긴다. 구획 글은 옛 문장을 새 문장 글자로 바꾼 글이 된다(부르는 쪽은 그 글로 캐시 이름을 내고, 대본 구획 글과 같은지 본다).
- 멈추는 때(아무 파일도 쓰지 않는다): 옛 문장이 구획에 없거나 둘 이상, 옛 · 새 문장 앞뒤에 빈칸, 말 글자가 없음, 경계 창에 조용한 곳이 없음(그 문장과 창의 초를 댄다),
  두 짝의 자리가 겹침, 글자 시각 꼴이 틀림, 새 음성에 소리 난 데가 없음, 출력 경로가 입력과 같음, ffmpeg가 없음(환경변수 FFMPEG 또는 PATH — CLAUDE.md 6절의 폴더).
- 넣지 않은 것(부르는 쪽 몫): 새 문장 사기 · 캐시 이름 · 쉼 넣기 · 굽기, 새 문장 안 쉼 줄이기, 뒤 말을 원래 시각에 두기(실습 문장바꾸기.py가 영상과 맞추는 일), 받아쓰기 검사.
"""
import json, math, os, shutil, subprocess, sys
from array import array
from pathlib import Path

SR = 44100
WIN = SR // 100                 # 세기를 재는 창(10ms)
QUIET_DB = -40                  # 조용한 창: 표본 제곱 평균의 제곱근이 이 dBFS 아래
MIN_QUIET = int(0.15 * SR)      # 경계로 쓰는 조용한 곳의 최소 길이
PAD = int(0.05 * SR)            # 새 문장 소리 앞뒤에 남기는 조용함(자른 자리의 조용한 곳에서 같은 만큼 뗀다)
OVER = 0.25                     # 끝 글자의 끝이 음성 길이를 넘어도 되는 초
KEYS = ("characters", "character_start_times_seconds", "character_end_times_seconds")
_LIM = (32768 * 10 ** (QUIET_DB / 20)) ** 2


def stop(msg):
    raise SystemExit(f"문장끼우기: {msg}")


# ── 소리 ──

def ffmpeg():
    ff = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not ff:
        stop("ffmpeg 없음 — 환경변수 FFMPEG에 ffmpeg 경로를 주거나 PATH에 더한다(CLAUDE.md 6절 「렌더 · 영상 도구」의 폴더)")
    return ff


def 읽기(path, ff=None):
    """mp3(ffmpeg가 읽는 소리 파일)를 44.1 kHz 한 채널 16비트 표본으로 푼다."""
    b = subprocess.run([ff or ffmpeg(), "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True)
    if b.returncode:
        stop(f"{path}: 소리를 읽지 못했다 — {b.stderr.decode(errors='replace')[-300:]}")
    x = array("h", b.stdout)
    if sys.byteorder != "little":
        x.byteswap()
    return x


def 쓰기(x, path, ff=None):
    """표본을 mp3(libmp3lame 128k)로 굽는다."""
    raw = array("h", x)
    if sys.byteorder != "little":
        raw.byteswap()
    r = subprocess.run([ff or ffmpeg(), "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0",
                        "-c:a", "libmp3lame", "-b:a", "128k", "-f", "mp3", str(path)], input=raw.tobytes(), capture_output=True)
    if r.returncode:
        stop(f"{path}: mp3로 굽지 못했다 — {r.stderr.decode(errors='replace')[-300:]}")


def _조용함(x):
    """10ms 창마다 조용한가. 마지막 창은 남은 표본으로 잰다."""
    out = []
    for k in range(0, len(x), WIN):
        w = x[k:k + WIN]
        out.append(sum(v * v for v in w) < _LIM * len(w))
    return out


def _조용한_곳들(x):
    """조용한 창이 이어진 곳 [(시작 표본, 끝 표본)]."""
    out, a = [], None
    for k, z in enumerate(_조용함(x) + [False]):
        if z and a is None:
            a = k
        elif not z and a is not None:
            out.append((a * WIN, min(k * WIN, len(x)))); a = None
    return out


# ── 글자 시각 ──

def _시각_꼴(al, 이름, 길이=None):
    """글자 시각 꼴(머리말)을 보고 (글자 목록, 시작 목록, 끝 목록)을 돌려준다. 틀리면 그 자리를 대며 멈춘다."""
    if not isinstance(al, dict) or set(al) != set(KEYS):
        stop(f"{이름}: 글자 시각은 {list(KEYS)} 세 칸만 있는 사전이어야 한다(지금 칸: {sorted(al) if isinstance(al, dict) else type(al).__name__})")
    ch, st, en = (al[k] for k in KEYS)
    if not all(isinstance(v, list) for v in (ch, st, en)) or not (len(ch) == len(st) == len(en)) or not ch:
        stop(f"{이름}: 세 목록의 길이가 같지 않거나 비었다({[len(v) if isinstance(v, list) else type(v).__name__ for v in (ch, st, en)]})")
    for i, c in enumerate(ch):
        if not isinstance(c, str) or len(c) != 1:
            stop(f"{이름}: {i}번째 글자가 글자 하나가 아니다({c!r})")
    for i, (s, e) in enumerate(zip(st, en)):
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0 for v in (s, e)) or s > e:
            stop(f"{이름}: {i}번째 글자 「{ch[i]}」의 시각이 틀렸다(시작 {s!r} · 끝 {e!r})")
        if i and s < st[i - 1]:
            stop(f"{이름}: {i}번째 글자 「{ch[i]}」의 시작 {s}초가 앞 글자 시작 {st[i - 1]}초보다 앞이다")
    if 길이 is not None and en[-1] > 길이 / SR + OVER:
        stop(f"{이름}: 끝 글자의 끝 {en[-1]:.2f}초가 음성 길이 {길이 / SR:.2f}초를 {OVER}초 넘게 지난다 — 다른 음성의 글자 시각인지 본다")
    return list(ch), list(st), list(en)


def _말(c):
    return c.isalnum()


# ── 경계와 끼우기 ──

def _자리(x, 조용한_곳, ch, st, en, old):
    """옛 문장의 글자 자리 [i0, i1)와 들어낼 표본 [cut0, cut1), 고른 조용한 곳 둘."""
    if not isinstance(old, str) or not old.strip():
        stop(f"옛 문장이 비었다({old!r})")
    if old != old.strip():
        stop(f"옛 문장 「{old[:40]}」 앞뒤에 빈칸이 있다 — 구획 글자 그대로, 앞뒤 빈칸 없이 준다")
    text = "".join(ch)
    if text.count(old) != 1:
        stop(f"옛 문장 「{old[:40]}」이 구획 글자에 {text.count(old)}번 있다 — 꼭 한 번 있어야 한다")
    i0 = text.index(old); i1 = i0 + len(old)
    say = [k for k in range(i0, i1) if _말(ch[k])]
    if not say:
        stop(f"옛 문장 「{old[:40]}」에 말 글자(영숫자 · 한글)가 없다")
    prev = max((k for k in range(i0) if _말(ch[k])), default=None)
    nxt = min((k for k in range(i1, len(ch)) if _말(ch[k])), default=None)
    n = len(x)

    def pick(lo_s, hi_s, 쪽):
        lo, hi = int(lo_s * SR), int(math.ceil(hi_s * SR))
        c = [(a, b) for a, b in 조용한_곳 if b - a >= MIN_QUIET and b >= lo and a <= hi]
        if not c:
            stop(f"옛 문장 「{old[:40]}」 {쪽} 경계: {lo_s:.2f} ~ {hi_s:.2f}초(말 글자 사이)와 겹치는 조용한 곳(-40 dBFS 아래 {MIN_QUIET / SR:.2f}초 넘게)이 없다 — 문장 사이를 붙여 읽었거나 옛 문장이 문장 경계에서 시작 · 끝나지 않는다")
        return max(c, key=lambda r: r[1] - r[0])

    if prev is None:   # 구획 첫 문장 — 음성 머리의 조용한 곳(없으면 머리)
        q0 = 조용한_곳[0] if 조용한_곳 and 조용한_곳[0][0] == 0 else (0, 0)
    else:
        q0 = pick(en[prev], st[say[0]], "앞")
    if nxt is None:    # 구획 끝 문장 — 음성 끝의 조용한 곳(없으면 끝)
        q1 = 조용한_곳[-1] if 조용한_곳 and 조용한_곳[-1][1] == n else (n, n)
    else:
        q1 = pick(en[say[-1]], st[nxt], "뒤")
    cut0, cut1 = max(q0[0], q0[1] - PAD), min(q1[1], q1[0] + PAD)
    if q1[0] <= q0[1]:
        stop(f"옛 문장 「{old[:40]}」: 앞 경계({q0[0] / SR:.2f} ~ {q0[1] / SR:.2f}초)와 뒤 경계({q1[0] / SR:.2f} ~ {q1[1] / SR:.2f}초) 사이에 소리가 없다 — 글자 시각이 이 음성의 것인지 본다")
    return i0, i1, cut0, cut1, q0, q1


def 자리(소리, 시각, 문장):
    """문장 하나의 경계만 낸다(끼우지 않는다 — 셈은 머리말 「경계」 · 「자르기」와 같다). 부르는 쪽이 문장 뒤 쉼 한가운데에 조용함을 넣거나(실습 쉼 늘리기),
    문장 하나를 잘라 낼 때 쓴다. 돌려준다: {"글자": [i0, i1], "표본": [들어낼 시작, 끝], "앞": [조용한 곳 시작, 끝], "뒤": [조용한 곳 시작, 끝]}(표본 번호)."""
    x = array("h", 소리)
    ch, st, en = _시각_꼴(시각, "구획 글자 시각", len(x))
    i0, i1, c0, c1, q0, q1 = _자리(x, _조용한_곳들(x), ch, st, en, 문장)
    return {"글자": [i0, i1], "표본": [c0, c1], "앞": list(q0), "뒤": list(q1)}


def _새_소리(x, 이름):
    """새 문장 음성에서 소리 난 데 앞뒤로 PAD씩 둔 조각과, 그 조각 첫 표본이 원래 음성에서 몇 번째 표본인지(음수면 앞에 무음을 덧댄 것)."""
    loud = [k for k, z in enumerate(_조용함(x)) if not z]
    if not loud:
        stop(f"{이름}: 새 문장 음성에 소리 난 데(-40 dBFS 이상)가 없다")
    on, off = loud[0] * WIN, min(len(x), (loud[-1] + 1) * WIN)
    a, b = on - PAD, off + PAD
    clip = array("h", [0]) * max(0, -a) + x[max(0, a):min(len(x), b)] + array("h", [0]) * max(0, b - len(x))
    return clip, a


def 끼우기(소리, 시각, 짝들):
    """소리(44.1 kHz 한 채널 표본) · 시각(글자 시각 사전)의 문장들을 바꿔 끼운다. 짝 = {"옛": 문장, "소리": 새 문장 표본, "시각": 새 문장 글자 시각}.
    돌려준다: (새 표본, 새 글자 시각, 짝마다 바꾼 자리 목록 — 짝을 준 차례대로)."""
    x = array("h", 소리)
    ch, st, en = _시각_꼴(시각, "구획 글자 시각", len(x))
    if not isinstance(짝들, list) or not 짝들:
        stop("짝 목록이 비었다 — [{\"옛\", \"소리\", \"시각\"} …]로 준다")
    조용한_곳 = _조용한_곳들(x)
    plan = []
    for k, p in enumerate(짝들):
        if not isinstance(p, dict) or set(p) != {"옛", "소리", "시각"}:
            stop(f"{k}번째 짝: {{\"옛\", \"소리\", \"시각\"}} 세 칸으로 준다(지금 칸: {sorted(p) if isinstance(p, dict) else type(p).__name__})")
        i0, i1, cut0, cut1, q0, q1 = _자리(x, 조용한_곳, ch, st, en, p["옛"])
        n_raw = array("h", p["소리"])
        nch, nst, nen = _시각_꼴(p["시각"], f"새 문장 「{p['옛'][:20]}…」 자리의 글자 시각", len(n_raw))
        new = "".join(nch)
        if new != new.strip() or not any(_말(c) for c in nch):
            stop(f"새 문장 「{new[:40]}」: 앞뒤 빈칸 없이, 말 글자가 있는 문장이어야 한다")
        clip, lead = _새_소리(n_raw, f"새 문장 「{new[:40]}」")
        plan.append(dict(k=k, old=p["옛"], new=new, i0=i0, i1=i1, cut0=cut0, cut1=cut1, q0=q0, q1=q1, clip=clip, lead=lead, nch=nch, nst=nst, nen=nen))
    plan.sort(key=lambda r: r["cut0"])
    for a, b in zip(plan, plan[1:]):
        if b["i0"] < a["i1"] or b["cut0"] < a["cut1"]:
            stop(f"두 짝의 자리가 겹친다: 「{a['old'][:30]}」({a['cut0'] / SR:.2f} ~ {a['cut1'] / SR:.2f}초)와 「{b['old'][:30]}」({b['cut0'] / SR:.2f} ~ {b['cut1'] / SR:.2f}초)")

    out, oc, ost, oen = array("h"), [], [], []
    pos, ci, off = 0, 0, 0          # pos = 원래 표본 자리, ci = 원래 글자 자리, off = 원래 → 새 표본 차이

    def keep(c_to, lo, hi):
        """원래 글자 [ci, c_to)의 시각을 원래 표본 [lo, hi] 안으로 당긴 뒤 off만큼 민다(hi가 None이면 위로는 당기지 않는다). 그대로인 값은 받은 값을 그대로 둔다."""
        def mv(v):
            w = max(v, lo / SR) if hi is None else min(max(v, lo / SR), hi / SR)
            return v if (w == v and not off) else round(w + off / SR, 3)
        for i in range(ci, c_to):
            oc.append(ch[i]); ost.append(mv(st[i])); oen.append(mv(en[i]))

    rows = [None] * len(plan)
    for r in plan:
        keep(r["i0"], pos, r["cut0"])
        out.extend(x[pos:r["cut0"]])
        start = len(out); out.extend(r["clip"]); end = len(out)
        for c, s, e in zip(r["nch"], r["nst"], r["nen"]):
            ts = [min(max((v * SR - r["lead"] + start) / SR, start / SR), end / SR) for v in (s, e)]
            oc.append(c); ost.append(round(ts[0], 3)); oen.append(round(ts[1], 3))
        grow = len(r["clip"]) - (r["cut1"] - r["cut0"])
        rows[r["k"]] = {"옛": r["old"], "새": r["new"], "원래_초": [round(r["cut0"] / SR, 3), round(r["cut1"] / SR, 3)], "새_초": [round(start / SR, 3), round(end / SR, 3)],
                        "늘어난_ms": round(grow / SR * 1000), "경계_초": {"앞": [round(v / SR, 3) for v in r["q0"]], "뒤": [round(v / SR, 3) for v in r["q1"]]},
                        "표본": {"원래": [r["cut0"], r["cut1"]], "새": [start, end]}}
        pos, ci, off = r["cut1"], r["i1"], end - r["cut1"]
    keep(len(ch), pos, None)
    out.extend(x[pos:])
    al = dict(zip(KEYS, (oc, ost, oen)))
    _시각_꼴(al, "이어 붙인 글자 시각(만든 결과)", len(out))   # 만든 결과가 입력과 같은 꼴인지 — 어긋나면 이 도구의 결함이다
    return out, al, rows


def 파일로_끼우기(구획_mp3, 구획_시각, 짝들, 새_mp3, 새_시각, ff=None):
    """짝 = {"옛": 문장, "mp3": 새 문장 음성 경로, "시각": 새 문장 글자 시각 json 경로}. 다 맞은 뒤에만 새 mp3 · json을 쓴다. 돌려준다: 짝마다 바꾼 자리."""
    ff = ff or ffmpeg()
    ins = [Path(구획_mp3), Path(구획_시각)] + [Path(p.get(k, "")) for p in 짝들 if isinstance(p, dict) for k in ("mp3", "시각")]
    outs = [Path(새_mp3), Path(새_시각)]
    if any(o.resolve() == i.resolve() for o in outs for i in ins) or outs[0].resolve() == outs[1].resolve():
        stop(f"출력 경로가 입력이나 서로와 같다({[str(o) for o in outs]}) — 원래 음성을 덮지 않게 다른 경로를 준다")
    def load(p):
        try:
            return json.loads(Path(p).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            stop(f"{p}: 글자 시각 json을 읽지 못했다 — {e}")
    짝 = []
    for k, p in enumerate(짝들):
        if not isinstance(p, dict) or set(p) != {"옛", "mp3", "시각"}:
            stop(f"{k}번째 짝: {{\"옛\", \"mp3\", \"시각\"}} 세 칸으로 준다(지금 칸: {sorted(p) if isinstance(p, dict) else type(p).__name__})")
        짝.append({"옛": p["옛"], "소리": 읽기(p["mp3"], ff), "시각": load(p["시각"])})
    out, al, rows = 끼우기(읽기(구획_mp3, ff), load(구획_시각), 짝)
    tmp = [o.with_name(o.stem + ".끼우는중" + o.suffix) for o in outs]
    try:
        쓰기(out, tmp[0], ff)
        tmp[1].write_bytes(json.dumps(al, ensure_ascii=False).encode("utf-8"))
        for t, o in zip(tmp, outs):
            os.replace(t, o)
    finally:
        for t in tmp:
            t.unlink(missing_ok=True)
    return rows


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 6:
        sys.exit("사용: 문장끼우기.py <구획.mp3> <구획 글자 시각.json> <짝.json> <새 구획.mp3> <새 글자 시각.json> (머리말)")
    pj = Path(sys.argv[3])
    pairs = json.loads(pj.read_text(encoding="utf-8"))
    if not isinstance(pairs, list):
        sys.exit(f"{pj}: 짝 목록(JSON 배열)이 아니다")
    for p in pairs:
        if isinstance(p, dict):
            for k in ("mp3", "시각"):
                if isinstance(p.get(k), str):
                    p[k] = str(pj.parent / p[k])
    print(json.dumps(파일로_끼우기(sys.argv[1], sys.argv[2], pairs, sys.argv[4], sys.argv[5]), ensure_ascii=False, indent=1))
