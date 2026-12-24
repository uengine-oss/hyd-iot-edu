"""이론 대본 파일 하나를 영상 하나로 만든다(덱의 장 그림 + 장별 음성 + 자막). 대본 파일 하나가 촬영 구간 하나다.

    python3 workspace/강의제작/제작도구/기존제작/tools/video/강의영상.py <출력 폴더> <대본 파일 …> [--breath] (--dry | --voice ID) [--model ID]

- 대본: workspace/강의제작/산출물/<과정>/이론/NN회차/대본/*.md. `## [SLIDE NN]` 또는 `## [SLIDE NN~MM]` 구획만 읽고, 다른 `#`·`##` 제목에서 그 구획을 끝낸다.
  `>`로 시작하는 줄(제작 표시), `---`, 표 줄, `**`는 낭독하지 않는다
- 슬라이드: 대본 폴더 위의 <과정>_NN일차.pptx(파트복습은 편마다 덱이 따로라 `NN_이론_온톨로지.md` → `온톨로지_파트복습.pptx`)를 LibreOffice로 PDF, pdftoppm으로 그림으로 바꾼다. 장 번호가 PPTX 장 수를 넘으면 멈춘다
- 음성: `음성_저장/`에 산 것만 쓴다(사는 길은 `음성사기.py` 하나 — 글자별 시간 포함, 기록에 크레딧을 남긴다). 없는 구획이 있으면 목록을 찍고 멈춘다.
  `tts`는 `음성사기.py`가 불러 쓰는 사기 함수다. --voice는 기본값이 없어 --dry 밖에서는 꼭 준다(영상.md V-4)
- 읽는 소리(said): 음성에는 대본 글을 그대로 보내지 않고 READ_AS의 낱말(앞뒤가 영문자가 아닌 자리)을 그 소리로, 밑줄로 이은 이름은 낱말마다 띄어 보낸다 —
  eleven_v4가 「DB」를 영어 철자처럼 끊어 읽고(사용자 2026-11-26 「DB 발음이 … 저번에 어색하던데」, 실습 촬영도구/voice.py의 read_as와 같은 바꿈) 밑줄을 「underscore」로 소리 내기 때문이다
  (HAS_COMPONENT → Has Component, 같은 voice.py 머리말). 바꾼 글은 글자 수가 같아야 하고(다르면 멈춘다), 받은 글자 정렬을 원래 글자로 되돌려 저장하므로
  대본 · 자막 · 강조 · 쉼_저장은 화면 글자(DB)를 그대로 쓴다. 캐시 이름은 보낸 글로 낸다 — 그래서 이 바꿈이 든 구획은 2026-11-26 앞에 산 음성을 쓰지 않고 새로 산다
  (그 앞에 낸 다른 편을 다시 구우면 「DB」 · 밑줄 이름이 든 구획이 새로 살 몫으로 잡힌다, 음성견적.py가 보인다)
- 장 조각: 장마다 만든 영상 조각을 `조각_저장/합성/`에 보관하고(이름 = 쉼을 넣은 소리 · 장 그림 · 넘김 시각 · 인코딩 설정의 해시), 다시 돌리면 바뀐 장만 인코딩해 잇는다. 화면은 조각을 그대로 잇고, 소리는 장마다의 wav를 제자리에 놓아 한 번에 압축한다(whole_sound).
  장 조각은 `--일꾼` 수만큼 함께 만든다(기본 4). ffmpeg 하나는 스레드 하나만 쓴다 — 그냥 두면 저마다 열댓 개를 띄워 CPU를 두 배 쓰고, 다른 일이 도는 PC에서는 한 장에 몇 분씩 밀렸다(2026-12-24)
- 시간: 장의 음성 길이만큼 그 장의 그림을 보여 준다. `SLIDE NN~MM`(실습 간지와 설명 장 두 장)은 첫 문장과 그 뒤 쉼까지 간지를, 둘째 문장부터 설명 장을 보여 준다.
  목표 초(--target)를 주지 않으면 쉼의 길이를 늘이거나 줄이지 않는다(영상.md 길 8)
- 호흡(--breath): 어디서 얼마나 쉴지는 쉼_저장/ 에 장마다 적어 둔 단계를 읽는다. 적히지 않은 장이 있으면 빈 자리를 만들어 두고 멈춘다. 이 도구는 OpenAI를 부르지 않는다
- --dry: 파일마다 장 범위·글자 수와 첫 문장 점검(영상.md V-9)만 찍는다. 음성을 부르지 않으니 돈이 들지 않는다
- 키: ELEVENLABS_API_KEY 환경변수, 없으면 --env 파일에서 읽는다. 키는 출력하지 않는다
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from 음성주문 import 주문   # ElevenLabs 주문은 실습 voice.py와 같은 한 곳(보내기 전 끊김만 다시 보냄 · 깎인 크레딧이 없으면 멈춤)

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("scripts", nargs="+")
ap.add_argument("--target", type=float, default=0.0)
ap.add_argument("--voice", default=None); ap.add_argument("--model", default="eleven_v4")
ap.add_argument("--speed", type=float, default=0.80); ap.add_argument("--env", default="")
ap.add_argument("--audio-ledger", help="이 제작에서 음성을 먼저 생성한 경우 실제 구획별 음성 지출 기록")
ap.add_argument("--gap", type=float, default=2.0); ap.add_argument("--dry", action="store_true")
ap.add_argument("--일꾼", dest="workers", type=int, default=4, help="장 조각을 함께 만드는 수")
ap.add_argument("--breath", action="store_true", help="쉴 자리를 쉼_저장/ 에서 읽는다")
ap.add_argument("--natural", action="store_true", help="장 안에는 쉼을 넣지 않고 음성 모델이 읽은 그대로 둔다(장 넘김에만 쉼)")
# 쉼 · 장 넘김 기본값은 영상.md V-14의 이론 굽기 값이다(그 값이 바뀌면 여기를 함께 고친다). 옛 값으로 구운 영상은 시간표 머리에 그 값이 적혀 있다
ap.add_argument("--pause-short", dest="pause_short", type=float, default=0.45); ap.add_argument("--pause-mid", dest="pause_mid", type=float, default=1.0); ap.add_argument("--pause-long", dest="pause_long", type=float, default=2.0)
ap.add_argument("--pause-sentence", dest="pause_sentence", type=float, default=0.35); ap.add_argument("--pause-question", dest="pause_question", type=float, default=None); ap.add_argument("--pause-para", dest="pause_para", type=float, default=None)
a = ap.parse_args() if __name__ == "__main__" else ap.parse_args(["_", "_"])   # 음성견적.py가 이 파일의 함수 · 기본값을 불러 쓴다
# --breath(이론 굽기)는 자리마다 사람이 내용을 읽고 정한 단계(0~3)대로만 쉰다 — 물음표 · 문단 뒤라고 도구가 최소값으로 덮지 않는다(영상 V-14,
# 사용자 2026-12-06 「도구는 그냥.. 도구일뿐 아닌가」). 옛 판 영상은 시간표 머리의 「물음 뒤 최소 · 문단 사이 최소」를 장바꿔끼우기.py가 읽어 그대로 쓴다
if a.pause_question is None: a.pause_question = 0.0 if a.breath else 1.0
if a.pause_para is None: a.pause_para = 0.0 if a.breath else 1.2
V4 = bool(re.match(r"eleven_v[34]", a.model))   # 빠르기 설정이 없는 모델. 읽은 그대로 두는 것이 기본이다
if V4 and not a.breath: a.natural = True
CACHE = HERE / "음성_저장"
PIECES = HERE / "조각_저장" / "합성"   # 장 조각 보관함 — 저장소에 올리지 않는다(동기화.py SKIP_DIRS). 지워도 다시 만들어진다
PIECE_VER = "장조각-2"   # 조각을 만드는 방법이 바뀌면 올린다
BAD_START = ("그럼", "그러면", "그래서", "자 ", "자,", "이제", "이어서")   # 영상.md V-9: 영상은 따로 재생되므로 앞 영상을 받는 말로 시작하지 않는다


def run(*c): return subprocess.run(c, check=True, capture_output=True, text=True).stdout


def key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k and a.env:
        k = re.search(r"ELEVENLABS_API_KEY=(\S+)", Path(a.env).read_text()).group(1).strip("\"'")
    return k


def deck_of(script):
    """대본 폴더 위의 덱 PPTX(회차는 하나, 파트복습은 대본 이름 끝말과 짝). 없거나 둘 이상이면 멈춘다."""
    s = Path(script).resolve(); up = s.parent.parent
    d = list(up.glob("*_*일차.pptx" if up.name != "파트복습" else f"{s.stem.split('_')[-1]}_파트복습.pptx"))
    if len(d) != 1: sys.exit(f"{script}: 덱 PPTX를 하나로 정하지 못했다({[x.name for x in d]})")
    return d[0]


def deck_count(pptx):
    with zipfile.ZipFile(pptx) as z: return sum(bool(re.fullmatch(r"ppt/slides/slide\d+\.xml", n)) for n in z.namelist())


def slides_text(script, study_waits=None):
    """대본의 장 구획을 (첫 장, 끝 장, 낭독할 글) 목록으로 돌려준다."""
    def spoken(block):
        t = re.sub(r"^---\s*$|^>.*$|^\|.*$", "", block, flags=re.M).replace("**", "")
        t = re.sub(r"[A-Za-z][A-Za-z0-9 _\-/\.]*\(([가-힣 ]+)\)", r"\1", t)
        t = re.sub(r"\n{3,}", "\n\n", t).strip()
        return t
    parts = re.split(r"^## \[SLIDE ([0-9~]+)\].*$", Path(script).read_text(encoding="utf-8"), flags=re.M)
    out = []
    for i in range(1, len(parts), 2):
        first = int(parts[i].split("~")[0]); last = int(parts[i].split("~")[-1])
        t = re.split(r"^#{1,2} ", parts[i + 1], flags=re.M)[0]
        if study_waits is not None:
            for marker in re.finditer(r"^> \[대기 (\d+)초\]", t, flags=re.M):
                prefix = spoken(t[:marker.start()])
                if not prefix.endswith((".", "?", "!")):
                    sys.exit(f"{script} SLIDE {first}: 학습 대기는 완결된 문장 뒤에 지정한다")
                study_waits.setdefault(first, []).append((len("".join(prefix.split())), int(marker[1])))
        t = spoken(t)
        if t: out.append((first, last, t))
    if not out: sys.exit(f"{script}: `## [SLIDE NN]` 구획이 없다")
    return out


READ_AS = {"DB": "디비"}   # 음성에 보낼 때만 바꾸는 소리(머리말 「읽는 소리」). 글자 수가 같은 짝만 둔다
if any(len(k) != len(v) for k, v in READ_AS.items()):
    sys.exit(f"READ_AS의 짝은 글자 수가 같아야 한다(글자 정렬을 원래 글자로 되돌린다): {READ_AS}")


def said(text):
    """음성에 보내는 글(머리말 「읽는 소리」). 바꾼 뒤 글자 수가 다르면 멈춘다 — 받은 글자 시각을 원래 글자에 하나씩 되돌려 붙이기 때문이다."""
    s = text
    for k, v in READ_AS.items():
        s = re.sub(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])", v, s)
    s = re.sub(r"[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+", lambda m: " ".join(x.capitalize() for x in m.group(0).split("_")), s)
    if len(s) != len(text):
        sys.exit(f"음성에 보낼 글의 글자 수가 대본과 다르다({len(text)} → {len(s)}): {text[:60]}")
    return s


def cache_key(text, voice, model, speed):
    """음성 캐시의 파일 이름. 음성에 보내는 글(said) · 목소리 · 모델 · 빠르기가 같으면 같은 음성이다."""
    return hashlib.sha1(json.dumps([said(text), voice, model, speed], ensure_ascii=False).encode()).hexdigest()[:16]


def tts(text, prev, nxt):
    h = cache_key(text, a.voice, a.model, a.speed)
    mp3, js = CACHE / f"{h}.mp3", CACHE / f"{h}.json"
    if mp3.exists() and js.exists(): return mp3, json.loads(js.read_text()), 0
    odd = CACHE / f"{h}.받은정렬.json"   # 전에 산 음성의 글자 정렬이 보낸 글과 달라 멈춘 자리. 확인하기 전에는 다시 사지 않는다
    if odd.exists(): sys.exit(f"{odd.name}: 이 구획은 산 음성의 글자 정렬이 보낸 글과 달라 멈췄던 자리다. 그 파일과 {mp3.name}을 보고 정렬을 맞춘 뒤 {js.name}으로 옮긴다(다시 사지 않는다)")
    send = said(text)
    body = {"text": send, "model_id": a.model, "previous_text": said(prev[-400:]), "next_text": said(nxt[:400]),
            "voice_settings": {"speed": a.speed, "stability": 0.5, "similarity_boost": 0.75}}
    if re.match(r"eleven_v[34]", a.model):   # 이 모델들은 빠르기 설정과 앞뒤 글 참고를 받지 않는다
        body = {"text": send, "model_id": a.model, "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}
    audio, al, cost = 주문(a.voice, body, key(), 600, f"구획 {h}")
    al = al or {}
    mp3.write_bytes(audio)
    if send != text:   # 바꾼 소리로 샀다. 글자 정렬을 대본 글자로 되돌려야 자막 · 강조 · 쉼이 화면 글자(DB)를 찾는다
        if "".join(al.get("characters") or []) != send:
            odd.write_text(json.dumps(al, ensure_ascii=False))
            sys.exit(f"{mp3.name}: 받은 글자 정렬이 보낸 글과 달라 대본 글자로 되돌리지 못했다 — 산 음성과 정렬을 {mp3.name} · {odd.name}에 두고 멈춘다(다시 사지 않는다)")
        al = dict(al, characters=list(text))
    js.write_text(json.dumps(al, ensure_ascii=False))
    if cost is None:   # 음성과 정렬은 남겼다(다시 사지 않는다) — 깎인 크레딧을 모르면 기록의 지출 합과 상한이 틀리므로 0으로 치지 않고 멈춘다
        sys.exit(f"{mp3.name}: 응답에 character-cost가 없어 지출을 잴 수 없다 — 음성은 캐시에 두고 멈춘다. 계정 잔액으로 이 구획의 지출을 확인해 음성 기록에 적은 뒤 다시 돌린다(V-4)")
    return mp3, al, cost


def dur(p): return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)).strip())


def check(script, study_waits=None):
    """파일 하나의 장 구획, 덱, 영상 이름을 정하고 장 번호와 첫 문장을 점검한다. 문제를 글로 돌려준다."""
    S = slides_text(script, study_waits); pptx = deck_of(script); n = deck_count(pptx); probs = []
    nums = [x for f, l, _ in S for x in range(f, l + 1)]
    if max(nums) > n: probs.append(f"SLIDE {max(nums)}가 덱 {pptx.name}의 {n}장을 넘는다")
    if nums != sorted(nums) or len(set(nums)) != len(nums): probs.append("SLIDE 번호가 겹치거나 거꾸로 간다")
    if S[0][2].startswith(BAD_START): probs.append(f"첫 문장이 이어 받는 말로 시작한다: {S[0][2][:30]}")
    sp = Path(script).resolve()
    name = f"{sp.parents[3].name}_{sp.parents[1].name}_{sp.stem}"   # 예: 통합반_01회차_01_이론_지식자산화
    return S, pptx, name, probs


def decimal(ch, i):
    """1.1 · SKILL.md처럼 영숫자 사이에 붙은 점은 문장 끝이 아니다. 여기서 끊으면 숫자 · 파일 이름 가운데에 쉼과 자막 줄바꿈이 들어간다."""
    return ch[i] == "." and 0 < i < len(ch) - 1 and all(c.isascii() and c.isalnum() for c in (ch[i - 1], ch[i + 1]))


def sentence_mark(ch, i):
    """인용 뒤 조사·인용 서술이 이어지면 한 문장, 독립 문장은 닫는 따옴표까지다."""
    mark = i - 1 if ch[i] in "’”』」" and i else i
    if ch[mark] not in ".?!" or decimal(ch, mark):
        return ""
    if mark == i:
        return "" if i+1 < len(ch) and ch[i+1] in "’”』」" else ch[mark]
    tail = "".join(ch[i+1:i+12])
    # 「…맞나요?」 하고요.」처럼 인용 서술 뒤에 「요」 · 문장부호가 바로 붙어도 한 문장이다(쪼개면 물음 뒤 쉼이 문장 가운데 들어간다)
    if tail and (not tail[0].isspace() or re.match(r"\s+(?:하고|라고|하며|라며|라는|라는지)요?(?:\s|[.,!?]|$)",tail)):
        return ""
    return ch[mark]


def cuts(r):
    """((앞 문장 끝 글자의 끝, 다음 글자의 시작), 종류, 그 자리 앞의 문장) 목록과 마지막 문장. 넣을 자리는 build가 소리를 보고 정한다."""
    ch, st, en = r["al"].get("characters") or [], r["al"].get("character_start_times_seconds") or [], r["al"].get("character_end_times_seconds") or []
    out, i, b = [], 0, 0
    while i < len(ch):
        mark = sentence_mark(ch, i)
        if mark:
            j = i + 1; para = False
            while j < len(ch) and ch[j] in " \n\"'」)":
                para = para or ch[j] == "\n"; j += 1
            if j < len(ch):
                out.append(((en[i], st[j]), "para" if para else ("q" if mark == "?" else "s"), "".join(ch[b:j]).strip())); b = j
            i = j
        else: i += 1
    return out, "".join(ch[b:]).strip()


def breath_key(sents):
    """쉼_저장/ 파일 이름. 문장 목록이 같으면 같은 쉼이다."""
    return hashlib.sha1(json.dumps(sents, ensure_ascii=False).encode()).hexdigest()[:16]


QUIET_MAX = 300   # 문장 사이로 고른 곳의 최대 세기(16비트). 01편 실측 108곳 4~59, 말소리는 수천


def quiet_point(data, fr, win):
    """문장 사이에서 소리가 가장 작은 곳의 (초, 그 구간의 최대 세기). 받은 글자 시각은 실제 말머리보다 늦을 수 있어, 한가운데에 넣으면 다음 말의 첫소리가 잘린다.
    앞 글자 끝 0.1초 전부터 다음 글자 시작까지 10ms마다 세기를 재고, 가장 조용한 구간들 가운데 가장 긴 구간의 가운데를 고른다.
    거기에 조용한 곳이 없으면 앞 글자 끝 0.4초 전부터 다시 잰다 — 글자 시각이 0.1초보다 더 늦게 찍혀 문장 사이 침묵이 창 앞에 있는 일이 있다
    (실측: 실전반 5회차 04편 32장 「…이거였죠.」 끝 글자 시각 72.08초, 실제 침묵 71.60~71.95초). 앞 창에서 찾은 곳은 그대로라 이미 만든 영상은 바뀌지 않는다."""
    h = int(fr * 0.01)
    for back in (0.1, 0.4):
        a0, b0 = max(0.0, win[0] - back), max(win[0], win[1])
        fs = [(a0 + x * 0.01, max(abs(v) for v in data[int((a0 + x * 0.01) * fr):int((a0 + x * 0.01) * fr) + h] or [0])) for x in range(max(1, int((b0 - a0) / 0.01)))]
        lim = max(min(e for _, e in fs) * 2, 60); best, run = [], []
        for t0, e in fs:
            run = run + [t0] if e <= lim else []
            if len(run) > len(best): best = run
        peak = max(e for t0, e in fs if best[0] <= t0 <= best[-1])
        if peak <= QUIET_MAX:
            break
    return (best[0] + best[-1]) / 2 + 0.005, peak


def slide_images(pptx):
    """덱의 장 그림 목록(슬라이드/<덱>/s-NN.png). PPTX 내용이 stamp와 다르면 다시 그린다."""
    img_dir = HERE / "슬라이드" / pptx.stem; img_dir.mkdir(parents=True, exist_ok=True)
    stamp = img_dir / "stamp"
    pptx_sha = hashlib.sha256(pptx.read_bytes()).hexdigest()   # 내용이 같으면 파일 시각이 달라져도 다시 그리지 않는다
    if not stamp.exists() or stamp.read_text() != pptx_sha:
        for tool in ("soffice", "pdftoppm"):
            if not shutil.which(tool):
                sys.exit(f"{pptx.name}: 장 그림을 다시 그려야 하는데(stamp가 없거나 PPTX 내용이 바뀜) {tool}이 PATH에 없다 — CLAUDE.md 6절 「렌더 · 영상 도구」의 폴더를 PATH에 더한다")
        for f in img_dir.glob("s-*.png"): f.unlink()
        run("soffice", "--headless", "--convert-to", "pdf", "--outdir", str(img_dir), str(pptx))
        run("pdftoppm", "-r", "150", "-png", str(img_dir / pptx.with_suffix(".pdf").name), str(img_dir / "s"))
        stamp.write_text(pptx_sha)
    return sorted(img_dir.glob("s-*.png"), key=lambda p: int(p.stem.split("-")[1]))


# 쉼 넣기: 문장 끝, 물음 뒤, 문단 사이, 장이 넘어가는 자리에 말 없는 시간을 넣는다.
# 말의 빠르기는 건드리지 않고, 쉼의 길이만 늘이거나 줄여 목표 시간에 맞춘다.
# 쉼의 단계(문장 사이 자리마다 하나)
# 0 = 잇는다. 쉬지 않고 바로 다음 문장으로 넘어간다(앞 문장을 받아 바로 풀어 주는 말, 나열의 중간).
# 1 = 짧게 쉰다. 같은 이야기 안이지만 한 박자 끊어 주는 곳.
# 2 = 한 호흡 쉰다. 한 가지 이야기가 끝난 곳, 중요한 말을 한 뒤, 물음을 던진 뒤.
# 3 = 크게 쉰다. 화제가 바뀌는 곳. 한 장에 많아야 한두 곳.
# 이 도구는 단계를 스스로 정하지도, 바깥 모델에 묻지도 않는다. 쉼_저장/ 에 적힌 것을 읽기만 한다.
BDIR = HERE / "쉼_저장"


def breath(sents):
    """문장 목록을 받아 쉼_저장/ 에 적힌 단계(사이 자리마다 0~3)를 돌려준다. 아직 적히지 않았으면 빈 자리를 만들어 두고 None."""
    if len(sents) < 2: return []
    f = BDIR / f"{breath_key(sents)}.json"
    if f.exists():
        v = json.loads(f.read_text()).get("쉼")
        if isinstance(v, list) and len(v) == len(sents) - 1 and all(x in (0, 1, 2, 3) for x in v): return v
        return None
    BDIR.mkdir(exist_ok=True); f.write_text(json.dumps({"문장": sents, "쉼": None}, ensure_ascii=False, indent=1), encoding="utf-8")
    return None


def plen(k):
    """쉼의 길이. 호흡 방식에서는 적어 둔 단계를 쓴다 — 물음 뒤 · 문단 사이 최소는 새로 구울 때 0이고, 옛 판을 장바꿔끼우기.py로 고칠 때만 그 판 시간표 머리의 값이 걸린다."""
    LEN = {"s": a.pause_sentence, "q": a.pause_question, "para": a.pause_para, 0: 0.0, 1: a.pause_short, 2: a.pause_mid, 3: a.pause_long}
    return max(LEN[k[0]], {"s": 0.0, "q": a.pause_question, "para": a.pause_para}[k[1]]) if isinstance(k, tuple) else LEN[k]


def lv(k): return k[0] if isinstance(k, tuple) else None


def prepare(S, name, study_waits=None):
    """장별 음성(음성_저장에서만 읽는다)과 문장 사이 쉼 자리를 정한다. 돌려준다: 구획 목록, 장부의 크레딧 합, 말한 시간 합, 쉼 배율, 학습 대기 합(초).
    음성은 `음성사기.py` 한 길로만 산다 — 굽다가 사면 음성 기록(장부)에 남지 않는다(통합2 01편 11장 세 번째 구매가 그렇게 기록 밖에 남았다).
    캐시에 없는 구획이 있으면 그 목록을 찍고 멈춘다."""
    rows, spent, missing = [], 0, []
    for i, (f, l, t) in enumerate(S):
        h = cache_key(t, a.voice, a.model, a.speed)
        mp3, js = CACHE / f"{h}.mp3", CACHE / f"{h}.json"
        if not (mp3.exists() and js.exists()): missing.append(f"SLIDE {f if f == l else f'{f}~{l}'}({len(t)}자, 캐시 {h})"); continue
        rows.append({"first": f, "last": l, "text": t, "mp3": mp3, "al": json.loads(js.read_text()), "d": dur(mp3)})
    if missing:
        sys.exit(f"{name}: 음성_저장에 없는 구획 {len(missing)}개 — 음성견적.py로 재고 음성사기.py로 산 뒤 다시 굽는다: " + " · ".join(missing))
    if a.audio_ledger:
        ledger = json.loads(Path(a.audio_ledger).read_text(encoding="utf-8"))
        if spent or ledger["voice"] != a.voice:
            sys.exit("캐시 전용 합성 또는 음성 생성 기록의 목소리가 일치하지 않는다")
        for r in rows:
            item = ledger["completed"][r["mp3"].stem]
            if item["sha"] != hashlib.sha256(r["mp3"].read_bytes()).hexdigest():
                sys.exit("음성 생성 기록과 현재 MP3 해시가 서로 다르다")
            r["credit"] = int(item["credits"])
            spent += r["credit"]
    speech = sum(r["d"] for r in rows)
    for r in rows:
        c, tail = cuts(r); r["cuts"] = [(t, k) for t, k, _ in c]; r["sents"] = [x for _, _, x in c] + [tail]
    for r in rows:
        waits = dict((study_waits or {}).get(r["first"], []))
        if waits:
            if "".join(r["al"]["characters"]) != r["text"]:
                sys.exit(f"{name} SLIDE {r['first']}: 대기 위치와 음성 글자 불일치")
            offset = 0
            r["study_at"] = {}
            for i, sentence in enumerate(r["sents"]):
                offset += len("".join(sentence.split()))
                if offset in waits:
                    if i == len(r["cuts"]):
                        r["study_tail"] = waits.pop(offset)
                    else:
                        r["study_at"][r["cuts"][i][0]] = waits.pop(offset)
            if waits:
                sys.exit(f"{name} SLIDE {r['first']}: 음성에서 학습 대기 문장 경계를 찾지 못했다")
        if a.natural:
            r["cuts"] = [(t, 0) for t, _ in r["cuts"] if t in r.get("study_at", {})]
    if a.breath and not a.natural:
        got = [breath(r["sents"]) for r in rows]
        miss = [r["first"] for r, v in zip(rows, got) if v is None]
        if miss:
            sys.exit(f"쉼이 적히지 않은 장이 {len(miss)}곳 있다(SLIDE {', '.join(map(str, miss))}). {BDIR.name}/ 에서 \"쉼\"이 null인 파일을 채운 뒤 다시 돌린다. 음성은 저장돼 있어 다시 만들지 않는다.")
        for r, v in zip(rows, got): r["cuts"] = [(t, (lv, k0)) for (t, k0), lv in zip(r["cuts"], v)]
    base = sum(plen(k) for r in rows for _, k in r["cuts"]) + a.gap * len(rows)
    fixed_wait = sum(sum(r.get("study_at", {}).values()) + r.get("study_tail", 0) for r in rows)
    scale = 1.0 if a.target <= 0 else min(2.2, max(0.3, (a.target - speech - fixed_wait) / base))
    return rows, spent, speech, scale, fixed_wait


def build(r, path, scale, name):
    """구획 하나의 소리에 쉼을 넣어 path(wav)에 쓴다. 돌려준다: 길이(초), 넣은 자리 [(원래 초, 그때까지 민 초)]."""
    import wave, array
    wav = path.with_name(f"말_{path.name}")   # 구획마다 따로 — 여러 구획을 함께 만든다
    run("ffmpeg", "-v", "error", "-y", "-i", str(r["mp3"]), "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(wav))
    with wave.open(str(wav)) as w: fr = w.getframerate(); data = array.array("h", w.readframes(w.getnframes()))
    def quiet(win):
        at, peak = quiet_point(data, fr, win)
        if peak > QUIET_MAX:   # 문장 사이에 조용한 곳이 없다. 쉼을 넣으면 말이 잘린다
            sys.exit(f"{name} SLIDE {r['first']}: {win[0]:.2f}~{win[1]:.2f}초 문장 사이에 조용한 곳이 없다(가장 작은 세기 {peak}). 쉼을 넣으면 말이 잘린다. 이 장의 음성이나 쉼 자리를 확인한다")
        return at
    # 0초 쉼은 소리를 끊지 않으므로 조용한 곳을 찾지 않는다(쉼 자리 0이 말이 붙은 문장 사이를 잇는 방법이다)
    extra = [r.get("study_at", {}).get(t, 0) for t, _ in r["cuts"]]
    r["cuts"] = [((quiet(t) if plen(k) * scale > 0 or wait else t[0]), k) for (t, k), wait in zip(r["cuts"], extra)]
    out, pos, shift, marks = array.array("h"), 0, 0.0, []
    r["study_intervals"] = []
    for (t, k), wait in zip(r["cuts"], extra):
        cut = min(len(data), int(t * fr)); out.extend(data[pos:cut]); pos = cut
        if wait:
            r["study_intervals"].append((len(out) / fr, wait))
        add = plen(k) * scale + wait; out.extend(array.array("h", [0]) * int(add * fr)); shift += add; marks.append((t, shift))
    out.extend(data[pos:])
    if r.get("study_tail"):
        r["study_intervals"].append((len(out) / fr, r["study_tail"]))
        out.extend(array.array("h", [0]) * (r["study_tail"] * fr))
    out.extend(array.array("h", [0]) * int(a.gap * scale * fr))
    # 영상은 10 fps라 조각이 0.1초 단위로 끝난다. 소리도 그 격자에서 끝나게 무음을 덧대야 이어 붙인 뒤 영상과 소리 길이가 같다(영상.md V-12 ④)
    step = round(fr / 10); out.extend(array.array("h", [0]) * (-len(out) % step))
    with wave.open(str(path), "w") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(fr); w.writeframes(out.tobytes())
    wav.unlink(); return len(out) / fr, marks


def ts(x): return f"{int(x//3600):02d}:{int(x%3600//60):02d}:{int(x%60):02d},{int(x*1000%1000):03d}"


def make_piece(r, imgs, scale, name):
    """구획 하나를 장 조각으로 만들어(보관함에 같은 조각이 있으면 그대로 쓴다) 그 자리 · 길이 · 쉼 자리를 구획에 적는다. 구획끼리 기대지 않아 여럿을 함께 부를 수 있다.
    돌려준다: 새로 만들었으면 1."""
    wavp = OUT / f"seg_{r['first']:03d}.wav"
    d, marks = build(r, wavp, scale, name); r["d2"], r["marks"] = d, marks
    shown = imgs[r["first"] - 1:r["last"]]
    if len(shown) == 1: spans = [d]
    else:   # SLIDE NN~MM은 실습 간지 + 설명 장. 간지는 첫 문장과 그 뒤 쉼까지, 설명 장은 둘째 문장부터
        if len(shown) != 2 or not marks:
            sys.exit(f"{name} SLIDE {r['first']}~{r['last']}: 묶음 구획은 간지와 설명 두 장이고 문장이 둘 이상이어야 한다")
        sw = marks[0][0] + marks[0][1]; spans = [sw, d - sw]; r["turn"] = sw
    fit = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p"
    def graph(turn): return ";".join(f"[{n}:v]{fit},{turn(t)}fps=10[v{n}]" for n, t in enumerate(spans)) + ";" + "".join(f"[v{n}]" for n in range(len(shown))) + f"concat=n={len(shown)}:v=1:a=0[v]"
    # 장 그림은 한 번 풀고 줄인 것을 되풀이한다. 그림을 `-loop 1 -t`로 넣던 판은 같은 그림을 1초에 25번 다시 풀고 줄여, 84초 장 하나에 이 PC 전체를 23초 썼다.
    # 25와 trim은 그 판이 프레임을 세던 셈 그대로다 — 길이 60가지에서 프레임의 시각 · 내용 · 수가 같고 조각 파일도 바이트까지 같다(2026-12-24). 그래서 조각 이름에는 그 판의 글(vf)을 그대로 써, 전에 만든 조각을 버리지 않는다
    vf, loop = graph(lambda t: ""), graph(lambda t: f"loop=loop=-1:size=1:start=0,setpts=N/25/TB,trim=duration={t:.3f},")
    enc = ["-r", "10", "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-c:a", "aac", "-b:a", "160k"]
    # 장 조각 보관함: 쉼을 넣은 소리 · 보이는 장 그림 · 넘김 시각 · 인코딩 설정이 같으면 전에 만든 조각을 그대로 쓴다(바뀐 장만 인코딩)
    key = hashlib.sha1(json.dumps([PIECE_VER, hashlib.sha256(wavp.read_bytes()).hexdigest(), [hashlib.sha256(x.read_bytes()).hexdigest() for x in shown],
                                   [round(t, 3) for t in spans], round(d, 3), vf, enc]).encode()).hexdigest()[:20]
    seg, made = PIECES / f"{key}.mp4", 0
    if not seg.exists():
        PIECES.mkdir(parents=True, exist_ok=True)
        tmpseg = OUT / f"seg_{r['first']:03d}.mp4"
        run("ffmpeg", "-v", "error", "-y", *(x for img in shown for x in ("-i", str(img))), "-i", str(wavp), "-filter_complex", loop, "-map", "[v]", "-map", f"{len(shown)}:a", "-t", f"{d:.3f}",
            *enc, "-threads", "1", str(tmpseg))   # 스레드 수는 조각 이름에 넣지 않는다 — 프레임 수 · 크기 · 화질이 같다
        shutil.move(str(tmpseg), seg); made = 1
    r["wav"], r["seg"] = wavp, seg; return made


def encode_row(r, imgs, clock, scale, name):
    """구획 하나의 장 조각(아직 없으면 만든다)과 그 자막. clock은 그 조각이 영상에서 시작하는 초. 돌려준다: 조각 경로, 새로 만들었으면 1, 자막 [(시작 초, 끝 초, 글)]."""
    made = 0 if "seg" in r else make_piece(r, imgs, scale, name)
    marks = r["marks"]
    if "turn" in r: r["sw"] = clock + r["turn"]
    def sh(t): return t + max([m[1] for m in marks if m[0] <= t] or [0.0])
    ch, st, en = r["al"].get("characters") or [], r["al"].get("character_start_times_seconds") or [], r["al"].get("character_end_times_seconds") or []
    subs, buf, b0 = [], "", None
    for j, (c, s0, e0) in enumerate(zip(ch, st, en)):
        if b0 is None and c.strip(): b0 = s0
        buf += c
        if (c == "\n" or sentence_mark(ch, j)) and buf.strip():
            start = sh(b0); end = start + (e0 - b0)
            for wait_start, seconds in r["study_intervals"]:
                if start < wait_start < end:
                    end = wait_start
            subs.append((clock + start, clock + end, buf.strip())); buf, b0 = "", None
    return r["seg"], made, subs


def whole_sound(rows, total, path):
    """장마다의 소리를 그 장이 영상에서 시작하는 자리에 놓아 한 줄(wav)로 잇고, 장마다의 wav는 지운다. 영상의 소리는 이것을 한 번만 압축한다.
    장 조각의 압축한 소리를 그대로 이으면 조각마다 여분(약 0.04초)이 남아, 소리를 적힌 시각이 아니라 이어서 트는 재생기(Edge · Chrome)에서 뒤로 갈수록 말이 화면보다 늦는다 —
    1초짜리 조각 60개를 이은 시험 영상을 Edge로 틀어 재니 끝이 2.7초, 45장 편이면 1.7초다(2026-12-25). 여분을 잘라 내면 말의 첫소리(이른 것은 0.005초부터 난다)가 깎인다."""
    import wave
    with wave.open(str(path), "w") as out:
        at = 0
        for r in rows:
            with wave.open(str(r["wav"])) as w:
                fr = w.getframerate()
                if not at: out.setnchannels(1); out.setsampwidth(2); out.setframerate(fr)
                gap = round(r["start"] * fr) - at
                if gap < 0: sys.exit(f"SLIDE {r['first']}: 앞 장의 소리가 이 장이 시작하는 때를 {-gap / fr:.3f}초 넘는다")
                out.writeframes(bytes(2 * gap) + w.readframes(w.getnframes())); at += gap + w.getnframes()
            r["wav"].unlink()
        out.writeframes(bytes(2 * max(0, round(total * fr) - at)))


def report_head(name, S, rows, spent, speech, scale, length):
    """시간표의 머리 여섯 줄(제목 · 음성 · 글자 · 쉼 · 영상 길이)."""
    gap = a.gap * scale
    return [f"# {name}", "", f"- 음성 {a.voice} · 모델 {a.model} · " + ("빠르기 설정 없음" if V4 else f"속도 {a.speed}"), f"- 글자 {sum(len(t) for _, _, t in S)}자 · 이번에 쓴 크레딧 {spent}",
            (f"- 말한 시간 합 {speech:.1f}초 · 장 안에는 쉼을 넣지 않음(모델이 읽은 그대로) · 장 넘김 {gap:.2f}초" if a.natural else
             f"- 말한 시간 합 {speech:.1f}초 · 넣은 쉼(자리는 쉼_저장에서 읽음): 잇는 곳 {sum(lv(k) == 0 for r in rows for _, k in r['cuts'])}곳 · 짧게 {sum(lv(k) == 1 for r in rows for _, k in r['cuts'])}곳 {a.pause_short*scale:.2f}초 · 한 호흡 {sum(lv(k) == 2 for r in rows for _, k in r['cuts'])}곳 {a.pause_mid*scale:.2f}초 · 크게 {sum(lv(k) == 3 for r in rows for _, k in r['cuts'])}곳 {a.pause_long*scale:.2f}초 · 물음 뒤 최소 {a.pause_question*scale:.2f}초 · 문단 사이 최소 {a.pause_para*scale:.2f}초 · 장 넘김 {gap:.2f}초 (기본값의 {scale:.2f}배)" if a.breath else
             f"- 말한 시간 합 {speech:.1f}초 · 넣은 쉼: 문장 {a.pause_sentence*scale:.2f}초 · 물음 {a.pause_question*scale:.2f}초 · 문단 {a.pause_para*scale:.2f}초 · 장 넘김 {gap:.2f}초 (기본값의 {scale:.2f}배)"),
            f"- 영상 길이 {length:.1f}초 · 목표 {a.target:.0f}초"]


def make(S, pptx, name, study_waits=None):
    imgs = slide_images(pptx)
    rows, spent, speech, scale, fixed_wait = prepare(S, name, study_waits)
    ex = ThreadPoolExecutor(a.workers)   # 일은 ffmpeg가 하고 여기서는 기다리기만 하니 스레드로 넉넉하다
    try: made = sum(ex.map(lambda r: make_piece(r, imgs, scale, name), rows))
    finally: ex.shutdown(cancel_futures=True)   # 한 장이 멈추면 남은 장을 만들지 않고 끝낸다
    segs, srt, clock = [], [], 0.0
    for r in rows:
        seg, _, subs = encode_row(r, imgs, clock, scale, name)
        segs.append(seg); srt += subs
        r["start"] = clock; clock += dur(seg)   # 인코딩된 구획은 계산한 길이 d보다 조금 길다. 그 차이가 쌓여 자막과 시간표가 영상보다 앞서지 않게 실제 길이로 센다
    (OUT / "list.txt").write_text("".join(f"file '{s.as_posix()}'\n" for s in segs))
    sound = OUT / "소리.wav"; whole_sound(rows, clock, sound)
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(OUT / "list.txt"), "-i", str(sound), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", str(OUT / f"{name}.mp4"))
    sound.unlink()
    print(f"장 조각 {len(segs)}개(새로 만든 것 {made}, 보관함 재사용 {len(segs) - made})")
    (OUT / "list.txt").unlink()
    SIDE = OUT.parent / "_작업" / "영상_자막_기록"; SIDE.mkdir(parents=True, exist_ok=True)   # 영상 폴더에는 영상만 둔다. 자막과 길이 기록은 옆의 _작업 폴더로
    (SIDE / f"{name}.srt").write_text("\n".join(f"{k}\n{ts(s)} --> {ts(e)}\n{t}\n" for k, (s, e, t) in enumerate(srt, 1)), encoding="utf-8")
    rep = report_head(name, S, rows, spent, speech, scale, dur(OUT / (name + '.mp4'))) + ["", "| 장 | 시작 | 음성(초) |", "|---|---|---|"]
    rep += [f"| {r['first']}{'~'+str(r['last']) if r['last']!=r['first'] else ''} | {int(r['start']//60)}:{int(r['start']%60):02d}" + (f" (SLIDE {r['last']}부터 {int(r['sw']//60)}:{r['sw']%60:04.1f})" if 'sw' in r else '') + f" | {r['d2']:.1f} |" for r in rows]
    if a.audio_ledger:
        rep += ["", "| 음성 구획 | 생성 크레딧 |", "|---|---:|"]
        rep += [f"| {r['first']}{'~'+str(r['last']) if r['last']!=r['first'] else ''} | {r['credit']} |" for r in rows]
    if fixed_wait:
        rep += ["", f"학습 대기 합계 {fixed_wait}초", "", "| 장 | 대기 시작 | 대기 끝 | 길이 |", "|---|---|---|---|"]
        for r in rows:
            for start, seconds in r["study_intervals"]:
                rep.append(f"| {r['first']} | {ts(r['start'] + start)} | {ts(r['start'] + start + seconds)} | {seconds}초 |")
    (SIDE / f"{name}_시간표.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep[2:6]))


if __name__ == "__main__":
    OUT = Path(a.out)
    jobs, total, bad = [], 0, 0
    for sc in a.scripts:
        study_waits = {}
        S, pptx, name, probs = check(sc, study_waits)
        chars = sum(len(t) for _, _, t in S); total += chars; bad += bool(probs)
        print(f"{name} · SLIDE {S[0][0]}~{S[-1][1]} · 구획 {len(S)}개 · {chars}자" + "".join(f"\n  ! {p}" for p in probs))
        jobs.append((S, pptx, name, study_waits))
    print(f"합계 {len(jobs)}편 · {total}자")
    if bad: sys.exit(f"점검에 걸린 파일이 {bad}개 있다. 고친 뒤 다시 돌린다")
    if a.dry: sys.exit()
    if not a.voice: sys.exit("--voice가 없어 합성 전에 멈춘다. 음성 캐시 이름에 음성 ID가 들어가 ID가 다르면 캐시를 못 쓰고 전부 새로 사므로, 계정에서 확인한 강사 복제 음성 ID를 준다(영상.md V-4)")
    OUT.mkdir(parents=True, exist_ok=True); CACHE.mkdir(exist_ok=True)
    for job in jobs: make(*job)
