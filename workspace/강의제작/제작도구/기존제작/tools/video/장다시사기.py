"""이론 음성에서 한 낱말이 잘못 난 장을, 글은 그대로 두고 여러 벌 사서 그 낱말이 모두 바로 들리는 벌로 바꾼다. 유료(벌마다 그 장 값 + 받아쓰기 몇 크레딧).
언제: 굽기 전 `큐듣기.py --낱말`이 두 모델 모두 다르게 들은 자리(✗✗)를 낸 장. 같은 글을 다시 사도 소리는 벌마다 달라서, 파트 복습 에이전트 편 38장은 「경보」 여섯 자리가 다 바른 벌이 세 번째에 나왔다.
      앞말 받침 때문에 늘 틀리는 자리(「본 메모」 → 「네모」)는 몇 벌을 사도 같으니 말을 바꾼다(실습 큐의 한 문장은 촬영/vscode/촬영도구/문장사기.py).
명령: ELEVENLABS_KEY_FILE=<파일> <py> 음성키.py 실행 <py> 장다시사기.py <대본.md> <장> --voice <ID> --자리 <작업 폴더 안 새 폴더> --낱말 경보[,…] [--벌 3] [--문장 "그 문장에만 있는 구절"]
      <py> 장다시사기.py <대본.md> <장> --voice <ID> --자리 <같은 폴더> --끼우기 <몇째 벌> --기록 <음성기록.json>      # 돈 안 듦
- --문장: 잘못 난 곳이 한 문장뿐이면 그 문장만 사서 지금 음성의 사본에 끼운 것을 한 벌로 친다(문장끼우기.py — 나머지 말은 표본 하나도 안 바뀐다). 장을 통째로 세 벌 사면 천 크레딧 안팎, 문장은 몇십이다.
  들어 볼 낱말도 그 문장 안에서만 본다. 목소리가 앞뒤 문장을 붙여 읽은 자리는 끼울 틈이 없어 멈추니, 그때만 장을 통째로 산다. 통째 받아쓰기는 하지 않는다(나머지 말이 그대로라서).
- 벌은 <자리>/<대본 번호><장>_<n>.mp3 · .json에 둔다(있으면 다시 사지 않는다 — 벌 수를 늘려 다시 부르면 모자란 것만 산다). 벌마다 낱말 자리의 둘레 3초를 두 모델로, 장 전체를 한 번 받아써 글과 다른 곳을 찍는다.
- 끼우기: 그 벌을 음성_저장의 제 이름(글의 해시)에 놓고 앞 음성은 <자리>/앞판/에 둔다. 음성 기록의 그 구획은 새 sha와, 이 장에 산 모든 벌의 크레딧 합으로 고친다 — 굽기가 기록과 파일의 해시를 맞춰 본다.
  글이 그대로라 쉼 · 강조 설정은 바꿀 것이 없다(때는 새 음성의 글자 시각에서 다시 잡힌다). 이미 구운 편이면 `회차영상.py … 고침 --장`으로 그 장만 다시 굽는다."""
import argparse, hashlib, json, os, re, shutil, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "촬영/포털/촬영도구")]
_argv, sys.argv = sys.argv, sys.argv[:1]
import 강의영상 as tool, 큐듣기  # noqa: E402
from 문장끼우기 import 파일로_끼우기  # noqa: E402
from 음성주문 import 주문  # noqa: E402
sys.argv = _argv


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", type=Path); ap.add_argument("slide", type=int)
    ap.add_argument("--voice", required=True); ap.add_argument("--자리", dest="spot", type=Path, required=True)
    ap.add_argument("--낱말", dest="words", default=""); ap.add_argument("--벌", dest="takes", type=int, default=3)
    ap.add_argument("--문장", dest="part", default=""); ap.add_argument("--끼우기", dest="use", type=int, default=0); ap.add_argument("--기록", dest="ledger", type=Path)
    a = ap.parse_args(); (a.spot / "앞판").mkdir(parents=True, exist_ok=True)
    글 = next((t for f, _, t in tool.slides_text(a.script) if f == a.slide), None)
    if not 글: sys.exit(f"{a.script.name}: {a.slide}장에서 시작하는 구획이 없다")
    이름, 해시, 보낼 = f"{a.script.stem[:2]}{a.slide:02d}", tool.cache_key(글, a.voice, tool.a.model, tool.a.speed), tool.said(글)
    if a.use:
        src = a.spot / f"{이름}_{a.use}.mp3"
        if not src.exists() or not a.ledger: sys.exit(f"{src}: 그 벌이 없거나 --기록(음성기록.json)을 주지 않았다")
        led = json.loads(a.ledger.read_text(encoding="utf-8")); 앞 = led["completed"].get(해시, {})
        for e in ("mp3", "json"):
            dst = tool.CACHE / f"{해시}.{e}"
            if dst.exists(): shutil.copy2(dst, a.spot / "앞판" / dst.name)
            shutil.copy2(src.with_suffix("." + e), dst)
        쓴 = sum(json.loads(f.read_text(encoding="utf-8")) for f in a.spot.glob(f"{이름}_*.크레딧"))
        led["completed"][해시] = dict(앞, sha=hashlib.sha256((tool.CACHE / f"{해시}.mp3").read_bytes()).hexdigest(), credits=int(앞.get("credits", 0)) + 쓴, 장=str(a.slide), 글자=len(글))
        a.ledger.write_text(json.dumps(led, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(f"{a.slide}장: {a.use}째 벌을 끼움 · {해시} · 이 장에 든 크레딧 {앞.get('credits', 0)} + {쓴}"); return
    문장 = None
    if a.part:
        든 = [s.strip() for s in re.split(r"(?<=[.?!])[”’\"]?\s+", 글) if a.part in s]      # 닫는 따옴표는 앞 문장에 남지 않아도 된다 — 말 글자가 같으면 자리는 같다
        if len(든) != 1: sys.exit(f"{a.slide}장: 「{a.part}」이 든 문장이 {len(든)}개다 — 그 문장에만 있는 구절을 준다")
        문장 = 든[0].strip("“”‘’\" \n")
    def 사기(f, 글, 보낼, 이름):
        audio, al, cost = 주문(a.voice, {"text": 보낼, "model_id": tool.a.model, "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}, os.environ.get("ELEVENLABS_API_KEY"), 600, 이름)
        f.write_bytes(audio)
        if cost is None: sys.exit(f"{f.name}: 응답에 character-cost가 없어 지출을 잴 수 없다 — 음성은 두고 멈춘다. 계정 잔액으로 확인해 {f.stem}.크레딧에 적는다")
        f.with_suffix(".크레딧").write_text(json.dumps(cost))
        if "".join((al or {}).get("characters") or []) != 보낼: sys.exit(f"{f.name}: 받은 글자 정렬이 보낸 글과 다르다 — 음성은 두고 멈춘다")
        f.with_suffix(".json").write_text(json.dumps(dict(al, characters=list(글)), ensure_ascii=False), encoding="utf-8"); print(f"{이름} 삼 · {cost}크레딧", flush=True)
    for n in range(1, a.takes + 1):
        f = a.spot / f"{이름}_{n}.mp3"
        if not f.exists():
            if 문장:
                새 = a.spot / f"{이름}_문장_{n}.mp3"
                if not 새.exists(): 사기(새, 문장, tool.said(문장), f"{a.slide}장 문장 {n}째 벌")
                파일로_끼우기(tool.CACHE / f"{해시}.mp3", tool.CACHE / f"{해시}.json", [{"옛": 문장, "mp3": 새, "시각": 새.with_suffix(".json")}], f, f.with_suffix(".json"))
            else: 사기(f, 글, 보낼, f"{a.slide}장 {n}째 벌")
        al = json.loads(f.with_suffix(".json").read_text(encoding="utf-8")); 전 = "".join(al["characters"]); 나쁨 = []; 처음, 끝 = (전.index(문장), 전.index(문장) + len(문장)) if 문장 else (0, len(전))
        for w in filter(None, a.words.split(",")):
            i, k = 전.find(w, 처음), 0
            while 0 <= i < 끝:
                k += 1; _, 들 = 큐듣기.둘레(a.spot, w, (f.stem, k, 전, i, al["character_start_times_seconds"][i])); 맞 = [큐듣기.고르기(w) in 큐듣기.고르기(x) for x in 들]
                if not all(맞): 나쁨.append(("  ✗  " if any(맞) else "  ✗✗ ") + f"{w} {k}째 「{전[max(0, i - 8):i + 12].replace(chr(10), ' ')}」 → " + " / ".join(들))
                i = 전.find(w, i + 1)
        if 문장: print(f"== {a.slide}장 {n}째 벌 · 「{문장[:30]}」 · 낱말 걸림 {len(나쁨)}", *나쁨, sep="\n", flush=True); continue
        큐듣기.KEEP.mkdir(parents=True, exist_ok=True); _, 다름 = 큐듣기.통째(a.spot, f.stem)
        print(f"== {a.slide}장 {n}째 벌 · {al['character_end_times_seconds'][-1]:.0f}초 · 낱말 걸림 {len(나쁨)}", *나쁨, "  통째: " + (" · ".join(f"{x}[{y}]{z} → {v or '(없음)'}" for x, y, z, v in 다름) or "같음"), sep="\n", flush=True)


if __name__ == "__main__":
    main()
