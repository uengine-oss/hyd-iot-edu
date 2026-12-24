"""이론 영상 한 회차(대본 파일 하나가 영상 하나)를 한 명령으로 만든다 — 있는 도구를 정해진 차례로 부르기만 한다(같은 일을 다시 짜지 않는다).
언제: 덱 · 대본이 검사와 검토를 마친 뒤(영상.md 길 5 ~ 10 · 19). 음성 사기만 유료라 단계를 따로 둔다(언제 사는지는 일하는방식 6).
명령: <py> workspace/강의제작/제작도구/기존제작/tools/video/회차영상.py <덱키> 준비 --voice <ID> --출력 <절대 폴더> [--편 01,02]
      <py> …/회차영상.py <덱키> 사기 --voice <ID> --출력 <폴더> --상한 <음성 기록의 누계 크레딧> [--편 …]   # 유료
      <py> …/회차영상.py <덱키> 굽기 --voice <ID> --출력 <폴더> [--편 …] [--동시 3] [--일꾼 4]
      <py> …/회차영상.py <덱키> 고침 --voice <ID> --출력 <폴더> --편 <하나> --기존 <낸 영상.mp4> [--장 25,30] [--상한 <누계>]
- 고침(낸 영상의 작은 고침 — 사용자 영상 확인 뒤): 대본 · 덱 · 강조 설정을 고친 뒤 돌린다. 바꿀 장은 낭독이 낸 영상과 다른 구획(changed_of — 낸 영상 옆
  기록의 자막이 말한 글과 지금 대본을 견준다. 음성을 산 뒤 다시 돌려도 같은 장이 나온다), 낸 영상의 화면이 지금 덱 그림과 다른 장(`검사/덱그림대조.py`),
  --장으로 준 장이다. 견적 → 쉼 옮기기 → 강조 앵커 다시 붙이기
  (`강조좌표.py --다시붙이기`) → 강조 대조 → (새 음성이 있으면 --상한을 받아) 바뀐 구획 가운데 음성 캐시가 없는 구획만 사기 → `장바꿔끼우기.py`(바뀐 장만
  새 토막 · 강조, 이음새 · 자막 · 장넘김 · 말머리 검사) → 덱 그림 대조(옛 그림이 남은 장이 없는지) → `입고.py --시험`. 사람이 정할 것(새 쉼 자리 · 낱말이 사라진 강조)은 대본 글만 보고 정하므로
  음성을 사기 전에 그 목록을 찍고 멈춘다. 채운 뒤 같은 명령을 다시 돌리면 이미 한 것은 건너뛴다. 낸 영상 옆 기록(`_작업/영상_자막_기록/`의 자막 · 시간표)이
  없거나 읽을 수 없으면 좌표를 대며 멈춘다. 목소리는 낸 영상의 시간표 머리와 같아야 한다.
- 덱키: `통합N`. 대본은 `산출물/통합반/이론/NN회차/대본/*.md`, 강조 설정은 `구성/통합반/NN회차/강조_통합반_NN회차_<대본 이름>.json`.
  파트가 끝날 때 보는 복습 세 편은 덱키 `파트복습`이고, 자리와 이름의 「NN회차」가 「파트복습」이다(편마다 덱이 따로, 회차 번호가 없어 판본검사 · 말 후보는 돌지 않는다).
  --편: 대본 이름 앞 번호(01 · 02 …). 없으면 그 회차 대본 전부.
- 준비(비용 없음): 판본검사 → `강의영상.py --dry`(장 번호 · 첫 문장) → 쉼 자리 조회(사람이 정할 자리 수) → 말 후보(`앞회차.py --검사`) →
  강조 설정 대조(`강조좌표.py --검사`) → 음성 견적. 하나라도 걸리면 끝에 걸린 것을 모아 찍고 종료 1. 말 후보는 멈추지 않고 `<출력>/로그/준비_말 후보.txt`에
  남는다 — 사기 전에 그 줄을 읽어 가른다(공통 C-7). 쉼 자리 목록은 `<출력>/쉼목록.json`(채우는 법은 쉼옮기기.py 머리말).
- 사기(유료): `음성사기.py <출력>/음성기록.json … --동시 3 --상한 <값>`. 상한은 기록의 누계에 대한 값이다(영상.md 함정).
- 굽기: 편마다 굽기(`강의영상.py --breath`, 쉼 값은 그 도구 기본값 = 영상 V-14) → 말머리_잘림 · 장넘김_싱크 · 자막대조 → 강조(`강조표시.py --확인`) → `입고.py --시험`.
  편은 --동시 개까지 함께 돈다(기본 3). --일꾼은 편마다 장 조각을 함께 만드는 수다(굽기 · 강조 모두, 기본: 모든 편을 합쳐 4개 — 코어 수 ÷ 동시 편 수가 그보다 적으면 그 값).
  장 조각 ffmpeg 하나는 스레드 하나로 돌고 장 영상에 약 0.18 GB를 쓴다(2026-12-24 파트 복습 실측). 그 전에는 스레드를 열댓 개씩 띄워 하나가 1 GB 가까이 써서, 15.7 GB PC에서 함께 6~12개를 띄우니 「Cannot allocate memory」로 멈췄다(2026-12-15 통합2).
  다른 세션의 굽기 · 녹화 · 시험이 함께 도는 PC에서는 낮은 순위로 돌리면 CPU를 거의 얻지 못한다 — 겹쳐 돌리지 말고 차례를 정해 하나씩 돌린다.
  출력: `<출력>/<대본 이름>/영상/` · `_작업/영상_자막_기록/` · `강조/<영상 이름>.mp4` · `강조확인/` · `로그/`. 굽기 · 강조는 장 조각 보관함을 써서 바뀐 장만 다시 만든다.
  걸린 초는 단계마다 `<출력>/단계시간.json`에 남는다(다음 회차를 어림이 아니라 실측으로 말하려고). 올리기(`입고.py` 시험 없이)는 출력을 보고 사람이 한다(영상 길 19).
"""
import argparse, json, os, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
EMPH_TOTAL = 4   # 모든 편이 함께 띄우는 장 조각 ffmpeg 수의 기본 상한(머리말 「굽기」 줄)
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]   # tools/video → 저장소 루트
K = ROOT / "workspace/강의제작/제작도구/검사"
PY = sys.executable
lock = threading.Lock()


def stop(msg): sys.exit(f"회차영상: {msg}")


def paths(deck, only):
    m = re.fullmatch(r"통합(\d+)", deck)
    if not m and deck != "파트복습": stop(f"덱키는 「통합N」이나 「파트복습」이다: {deck}")
    spot = f"{int(m[1]):02d}회차" if m else deck
    sdir = ROOT / f"workspace/강의제작/산출물/통합반/이론/{spot}/대본"
    scripts = sorted(sdir.glob("*.md"))
    if only: scripts = [s for s in scripts if s.name[:2] in only]
    if not scripts: stop(f"{sdir}: 대본이 없다(--편 {sorted(only) if only else '전부'})")
    return scripts, ROOT / f"workspace/강의제작/제작도구/구성/통합반/{spot}"


def run(log, *cmd):
    """명령 하나를 돌려 출력을 로그에 남기고 (종료 코드, 출력, 걸린 초)를 돌려준다."""
    t0 = time.time()
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONUTF8="1"))
    out = r.stdout + r.stderr
    if log: Path(log).write_text(" ".join(map(str, cmd)) + "\n\n" + out, encoding="utf-8")
    return r.returncode, out, round(time.time() - t0, 1)


def record(out, key, sec):
    with lock:
        f = out / "단계시간.json"
        d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        d[key] = sec; f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def prepare(a, deck, scripts, cfg, out):
    bad = []
    steps = [("판본검사", [PY, K / "판본검사.py", deck], None),
             ("굽기 점검(--dry)", [PY, HERE / "강의영상.py", out / "dry", *scripts, "--breath", "--dry"], None),
             ("쉼 자리", [PY, HERE / "쉼옮기기.py", *scripts, "--출력", out / "쉼목록.json"], r"사람이 정할 자리 (\d+)"),
             # 쓰지 않을 말 · 다시 정의 · 소리로 헷갈리는 말 후보 — 판정은 사람이 줄을 읽어 한다(공통 C-7), 그래서 멈추지 않고 로그에 남긴다
             ("말 후보", [PY, K / "앞회차.py", "통합반", deck[2:].zfill(2), "--검사", *scripts], None),
             ("음성 견적", [PY, HERE / "음성견적.py", *scripts, "--voice", a.voice], None)]
    for s in scripts:
        steps.insert(3, (f"강조 대조 {s.stem}", [PY, HERE / "강조좌표.py", "--검사", s, cfg / f"강조_통합반_{cfg.name}_{s.stem}.json"], None))
    if deck == "파트복습":
        steps = [x for x in steps if x[0] not in ("판본검사", "말 후보")]
        print("[판본검사 · 말 후보] 파트복습은 회차 번호가 없어 돌지 않는다 — 말 후보는 사기 전에 편마다 앞회차.py 통합반 <그 편의 마지막 회차> --검사 <대본>으로 본다", flush=True)
    for name, cmd, must_zero in steps:
        code, text, sec = run(out / "로그" / f"준비_{name}.txt", *cmd); record(out, f"준비 · {name}", sec)
        tail = "\n    ".join(text.strip().splitlines()[-4:])
        print(f"[{name}] 종료 {code} · {sec}초\n    {tail}", flush=True)
        if code: bad.append(name)
        elif must_zero:
            n = re.search(must_zero, text)
            if not n or int(n[1]): bad.append(f"{name}({n[1] if n else '?'}곳)")
    if bad: stop("준비에서 걸린 것 — " + " · ".join(bad) + f" (로그 {out / '로그'})")
    print("준비 통과: 이어서 「사기」(묻지 않고 산 뒤 쓴 값을 알린다 — 일하는방식 6), 그다음 「굽기」", flush=True)


def buy(a, scripts, out):
    if not a.cap: stop("사기에는 --상한(음성 기록 누계 크레딧)을 준다 — 지금 누계에 준비가 낸 견적을 더한 값")
    cmd = [PY, HERE / "음성키.py", "실행", PY, HERE / "음성사기.py"] if os.environ.get("ELEVENLABS_KEY_FILE") else [PY, HERE / "음성사기.py"]
    t0 = time.time()
    r = subprocess.run([str(c) for c in cmd + [out / "음성기록.json", *scripts, "--voice", a.voice, "--동시", "3", "--상한", str(a.cap)]],
                       env=dict(os.environ, PYTHONUTF8="1"))
    record(out, "사기", round(time.time() - t0, 1))
    if r.returncode: stop(f"음성 사기가 멈췄다(종료 {r.returncode}) — 기록 {out / '음성기록.json'}의 failed와 잔액을 보고, 원인을 모르면 다시 돌리지 않는다(hyd-task 0-6)")


def bake_one(a, s, cfg, out):
    name = f"통합반_{cfg.name}_{s.stem}"; d = out / s.stem; logs = out / "로그"
    video, side = d / "영상" / f"{name}.mp4", d / "_작업" / "영상_자막_기록"
    emph, ledger = cfg / f"강조_{name}.json", out / "음성기록.json"
    if not ledger.exists(): stop(f"{ledger}: 음성 기록이 없다 — 「사기」를 먼저 한다")
    steps = [
        ("굽기", [PY, HERE / "강의영상.py", d / "영상", s, "--breath", "--voice", a.voice, "--audio-ledger", ledger, "--일꾼", a.workers], None),
        ("말머리", [PY, HERE / "검사/말머리_잘림.py", video], r"앞이 말소리인 자리 (\d+)"),
        ("장넘김", [PY, HERE / "검사/장넘김_싱크.py", video, side / f"{name}_시간표.md"], r"못 맞춘 기대 (\d+)"),
        ("자막대조", [PY, K / "자막대조.py", side, s], None),
        ("강조", [PY, HERE / "강조표시.py", video, emph, d / "강조" / f"{name}.mp4", "--일꾼", a.workers, "--확인", d / "강조확인"], None),
        ("입고 시험", [PY, HERE / "입고.py", d, "--시험"], None)]
    for step, cmd, must_zero in steps:
        code, text, sec = run(logs / f"{s.stem}_{step}.txt", *cmd); record(out, f"{s.stem} · {step}", sec)
        n = re.search(must_zero, text) if must_zero and not code else None
        fail = code or (must_zero and (not n or int(n[1])))
        with lock: print(f"[{s.stem}] {step} · {sec}초 · {'걸림' if fail else '통과'}", flush=True)
        if fail: return f"{s.stem} {step}(로그 {logs / f'{s.stem}_{step}.txt'})"
    return None


def video_tools():
    """강의영상.py · 장바꿔끼우기.py를 불러온다 — 구획 · 캐시 이름 · 낸 영상 기록 읽기 · 바뀐 구획 판정을 그 함수로 낸다(사본 없음)."""
    if str(HERE) not in sys.path: sys.path.insert(0, str(HERE))
    import 강의영상 as tool, 장바꿔끼우기 as swap
    return tool, swap


def changed_of(old, s):
    """고침의 판정: 낸 영상 old와 지금 대본 s를 견주어 (낸 영상의 목소리, 바뀐 구획, 살 구획)을 낸다. 구획은 (첫 장, 끝 장, 글, 까닭)이다.
    바뀐 구획은 old 옆 기록의 자막이 말한 낭독과 지금 낭독이 다른 구획이고(장바꿔끼우기.changed_blocks — 음성을 이미 샀는지와 상관없다),
    살 구획은 그 가운데 음성 캐시가 없는 것이다. 기록이 없거나 읽을 수 없으면 좌표를 대며 멈춘다(캐시 유무로 되돌아가 가르지 않는다)."""
    tool, swap = video_tools()
    _, _, parts, cues = swap.old_record(old)
    changed = swap.changed_blocks(tool.slides_text(s), parts, cues)
    return tool.a.voice, changed, [c for c in changed if not swap.cached(c[2])]


def fix(a, scripts, cfg, out):
    """낸 영상 한 편에서 바뀐 장만 다시 만든다 — 낭독이 낸 영상과 다른 구획(changed_of)과 --장으로 준 장(화면 · 강조만 바뀐 장).
    사람이 정할 것(쉼 자리 · 옮기지 못한 강조)은 대본 글만 보고 정하므로 음성을 사기 전에 묻는다(영상_이론 길 7 · 12)."""
    if len(scripts) != 1: stop("고침은 편 하나씩 한다 — --편으로 하나를 준다")
    s = scripts[0]; name = f"통합반_{cfg.name}_{s.stem}"; logs = out / "로그"
    old = Path(a.old).resolve() if a.old else None
    if not old or not old.exists() or old.stem != name: stop(f"--기존에 그 편의 강조까지 입힌 영상({name}.mp4, 옆에 _작업/영상_자막_기록)을 준다")
    voice, changed, new = changed_of(old, s)   # 바뀐 구획은 낸 영상과 같은 목소리로 산다(영상 V-4)
    if voice != a.voice:
        # V-4는 그 목소리의 키가 없으면 다른 계정의 같은 강사 목소리로 사서 섞어도 된다고 한다. 그러나 장바꿔끼우기.py는 한 편의 모든 구획을
        # 시간표 머리의 목소리 하나로 캐시에서 읽고, 시간표 머리도 목소리를 하나만 적는다 — 섞인 편을 만들면 기록이 사실과 달라진다.
        stop(f"--voice {a.voice}가 낸 영상의 목소리 {voice}와 다르다. 이 고침 길은 한 편을 한 목소리로만 바꿔 끼운다 — "
             f"{voice}의 키가 있으면 --voice {voice}로 다시 돌린다. 키가 없으면 두 목소리를 섞어 끼우는 길이 아직 없으니 "
             f"남은일 「낸 이론 영상을 다른 계정의 같은 강사 목소리로 고치는 길」을 보고 멈춘다(V-4는 섞어도 된다고 하므로 편 전체를 다시 사는 길로 돌아가지 않는다)")
    tool, _ = video_tools()
    S = tool.slides_text(s)
    extra = {int(x) for x in a.slides.split(",") if x.strip()}
    sys.path.insert(0, str(HERE / "검사")); import 덱그림대조
    _, moved = 덱그림대조.changed(old, s)   # 덱 글 · 그림만 바뀌고 말은 그대로인 장 — 낭독 견줌으로는 보이지 않는다
    if moved: print(f"[덱이 바뀐 장] {', '.join(str(n) for n, _, _ in moved)} — 낸 영상의 화면이 지금 덱 그림과 다르다. 함께 다시 만든다", flush=True)
    extra |= {n for n, _, _ in moved}
    firsts = sorted({f for f, _, _, _ in changed} | {f for f, l, _ in S if extra & set(range(f, l + 1))})
    if not firsts: stop("바뀐 구획이 없다(말 · 덱 그림 모두 낸 영상과 같다) — 강조만 바꿨으면 --장으로 그 장을 준다")
    chars = sum(len(t) for _, _, t, _ in new)
    print(f"[바뀐 장] {', '.join(map(str, firsts))} · 낭독이 낸 영상과 다른 구획 {len(changed)}개 · 새로 살 구획 {len(new)}개 · "
          f"{chars}자(약 {chars * 0.485:.0f}크레딧 — 글자당 0.485, 통합3 실측)", flush=True)
    same = [f for f, _, _, why in changed if why == "음성없음"]
    if same: print(f"  그 가운데 글자는 낸 영상과 같고 지금 글의 음성만 없는 구획 {same} — 공백 · 줄바꿈이나 읽는 소리가 바뀐 자리다", flush=True)
    t0 = time.time()

    def step(label, cmd, must_zero=None):
        code, text, sec = run(logs / f"고침_{s.stem}_{label}.txt", *cmd); record(out, f"고침 {s.stem} · {label}", sec)
        n = re.search(must_zero, text) if must_zero and not code else None
        fail = code or (must_zero and (not n or int(n[1])))
        print(f"[{label}] {sec}초 · {'걸림' if fail else '통과'}", flush=True)
        if fail:
            hint = {"쉼": f"{out / f'쉼목록_고침_{s.stem}.json'}의 「값」을 채우고 쉼옮기기.py --채움으로 저장한 뒤 다시 돌린다",
                    "강조 다시 붙이기": "목록의 표시만 설정에서 고르고 다시 돌린다"}.get(label, "로그를 본다")
            if new and label in ("쉼", "강조 다시 붙이기", "강조 대조"): hint += f" — 음성은 아직 사지 않았다(새로 살 구획 {len(new)}개는 이 판단 뒤에 산다)"
            tail = "\n    ".join(text.strip().splitlines()[-6:])
            stop(f"고침 {label}에서 멈춤 — {hint}\n    {tail}\n  로그 {logs / f'고침_{s.stem}_{label}.txt'}")

    # 사람이 정할 것부터 — 셋 다 대본 글만 본다. 사기 뒤에 두었을 때는 통합 1회차 01편이 1,544크레딧을 산 뒤 쉼에서 멈췄다
    step("쉼", [PY, HERE / "쉼옮기기.py", s, "--출력", out / f"쉼목록_고침_{s.stem}.json", "--쓰기"], r"사람이 정할 자리 (\d+)")
    step("강조 다시 붙이기", [PY, HERE / "강조좌표.py", "--다시붙이기", s, cfg / f"강조_{name}.json"])
    step("강조 대조", [PY, HERE / "강조좌표.py", "--검사", s, cfg / f"강조_{name}.json"])
    if new:
        if not a.cap: stop("새로 살 구획이 있다 — 지금 누계에 위 견적을 더한 값을 --상한(음성 기록 누계 크레딧)으로 주어 다시 돌린다")
        ledger = out / "음성기록.json"
        cmd = ([PY, HERE / "음성키.py", "실행", PY] if os.environ.get("ELEVENLABS_KEY_FILE") else [PY]) + [HERE / "음성사기.py", ledger, s, "--voice", voice,
               "--장", ",".join(str(f) for f, _, _, _ in new), "--동시", "3", "--상한", a.cap]
        code, text, sec = run(logs / f"고침_{s.stem}_사기.txt", *cmd); record(out, f"고침 {s.stem} · 사기", sec)
        print(f"[사기] {sec}초 · {text.strip().splitlines()[-1] if text.strip() else ''}", flush=True)
        if code: stop(f"음성 사기가 멈췄다 — 로그 {logs / f'고침_{s.stem}_사기.txt'}")
    step("바꿔 끼우기", [PY, HERE / "장바꿔끼우기.py", old, s, *firsts, "--출력", out / s.stem] + (["--audio-ledger", out / "음성기록.json"] if new else []))
    step("덱 그림 대조", [PY, HERE / "검사/덱그림대조.py", out / s.stem / "강조" / f"{name}.mp4", s])
    step("입고 시험", [PY, HERE / "입고.py", out / s.stem, "--시험"])
    record(out, f"고침 {s.stem} · 전체", round(time.time() - t0, 1))
    print(f"고침 통과 · {time.time() - t0:.0f}초 — {out / s.stem / '이음새'}의 그림을 본 뒤 입고.py {out / s.stem}로 올린다(영상 길 12 · 19)", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck"); ap.add_argument("stage", choices=["준비", "사기", "굽기", "고침"])
    ap.add_argument("--기존", dest="old", default="", help="고침: 낸 영상(강조까지 입힌 mp4)")
    ap.add_argument("--장", dest="slides", default="", help="고침: 강조만 바뀐 장(쉼표로 여럿). 덱 글 · 그림이 바뀐 장은 스스로 찾는다")
    ap.add_argument("--voice", required=True); ap.add_argument("--출력", dest="out", required=True)
    ap.add_argument("--편", dest="only", default="")
    ap.add_argument("--상한", dest="cap", type=int, default=0)
    ap.add_argument("--동시", dest="parallel", type=int, default=3)
    ap.add_argument("--일꾼", dest="workers", type=int, default=0)
    a = ap.parse_args()
    out = Path(a.out)
    if not out.is_absolute(): stop("--출력은 절대 경로로 준다(영상 함정 — 상대 경로면 ffmpeg가 조각을 찾지 못한다)")
    (out / "로그").mkdir(parents=True, exist_ok=True)
    scripts, cfg = paths(a.deck, {x.strip() for x in a.only.split(",") if x.strip()})
    if a.stage == "준비": return prepare(a, a.deck, scripts, cfg, out)
    if a.stage == "사기": return buy(a, scripts, out)
    if a.stage == "고침": return fix(a, scripts, cfg, out)
    a.parallel = max(1, min(a.parallel, 3))
    a.workers = a.workers or max(1, min(os.cpu_count() or 3, EMPH_TOTAL) // min(a.parallel, len(scripts)))
    tool, _ = video_tools()
    for deck in {tool.deck_of(s) for s in scripts}: tool.slide_images(deck)   # 장 그림 폴더는 회차에 하나라(파트복습만 편마다 하나) 굽기 전에 여기서 한 번만 다시 그린다 — 편마다 함께 지우고 그리면 서로 지운 그림을 찾다 멈춘다(2026-12-15 통합2)
    t0 = time.time()
    with ThreadPoolExecutor(a.parallel) as ex:
        bad = [x for x in ex.map(lambda s: bake_one(a, s, cfg, out), scripts) if x]
    record(out, "굽기 전체", round(time.time() - t0, 1))
    if bad: stop("걸린 편 — " + " · ".join(bad))
    print(f"굽기 통과 {len(scripts)}편 · {time.time() - t0:.0f}초 — 강조확인 프레임과 이음새를 본 뒤 입고.py로 올린다(영상 길 19)", flush=True)


if __name__ == "__main__":
    main()
