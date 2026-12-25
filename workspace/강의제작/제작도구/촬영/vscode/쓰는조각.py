"""최종 영상에 이어진 웹 VS Code 녹화 조각을 재고, 영상을 낸 편에서 더 쓰지 않는 조각을 후보로 낸다. 아무것도 지우지 않는다.
언제: 영상을 낸 뒤 녹화 자리를 비울 때. 이름만 보고 지우면 안 되는 까닭 — 묶은 take는 다른 take의 화면을 빌려 쓴다(timing.json의 `../<take>/frames/`).
명령: <py> workspace/강의제작/제작도구/촬영/vscode/쓰는조각.py [--목록 <파일>]   (--목록이면 후보 이름을 한 줄에 하나씩 적는다)
- 이어진 조각: 제작도구의 글 파일과 열린 작업 폴더가 이름을 적은 것, 합본이 실제로 이어 붙인 것(합성 출력의 `frames.concat`), 거기서 `../<이름>/`이나
  끝 화면 기록으로 이어지는 것 끝까지. 합본을 빼고 재면 `takes.txt`에는 없는, 합칠 때 만든 조각(`…-맞춤@…`)이 후보로 나온다 — 6회차에서 낸 영상의 조각 94개가 그랬다.
- 같은 편을 뒤에 다시 합친 옛 합본도 있는 동안은 쓰는 것으로 센다. 필요 없으면 그 합본부터 지우고 다시 돌린다. 소리 없는 미리보기(`합성.py --어림`)는 세지 않는다.
- 후보: `합성/<편>/takes.txt`가 있는 편(= 낸 편)의 랩 접두를 단 take 가운데 이어지지 않은 것. 아직 안 낸 편의 리허설은 후보에 넣지 않는다.
- 크기는 둘을 찍는다. 조각끼리 같은 프레임 파일을 함께 써서, 지워도 겉크기만큼 비지 않는다(6회차는 겉으로 5.7GB, 실제로 0.4GB).
- 후보도 지우기 전에 목록을 사용자에게 보인다(CLAUDE.md 1절 `작업/촬영`)."""
import collections, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
SHOOT = ROOT / "작업" / "촬영" / "vscode"
TEXT = {".json", ".jsonl", ".txt", ".md", ".mjs", ".js", ".py", ".sh", ".html"}
SKIP = {"node_modules", "__pycache__", "음성_저장", "쉼_저장", "조각_저장", "frames"}
WORD = re.compile(r"[^\s\"'`,;:()\[\]{}<>|=*/\\#]+")
TAKE = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+")   # 「n1217-wb-01에서」처럼 조사가 붙은 이름
LINK = re.compile(r"\.\./([^/\"\\]+)/|촬영[/\\]+vscode[/\\]+([^/\"\\\s]+)")
STATE = {"끝화면.json", "end-state.json", "recording-start.json"}
CONCAT = "frames.concat"   # 합성 출력이 이어 붙인 프레임의 목록


def text_files(top):
    todo = [top]
    while todo:
        for p in todo.pop().iterdir():
            if p.is_dir():
                if p.name not in SKIP:
                    todo.append(p)
            elif p.suffix.lower() in TEXT and p.stat().st_size < 5_000_000:
                yield p


def read(p):
    return p.read_text(encoding="utf-8", errors="replace")


def named(text, items):
    return {w for rx in (WORD, TAKE) for w in rx.findall(text) if w in items}


def videos():
    """합본(미리보기가 아닌 합성 출력)의 이름과, 그 가운데 같은 편을 뒤에 다시 합쳐 옛 판이 된 것."""
    names, made = [], collections.defaultdict(list)
    for f in SHOOT.glob(f"*/{CONCAT}"):
        log = f.parent / "합성.json"
        info = json.loads(read(log)) if log.is_file() else {}
        if info.get("어림"):
            continue
        names.append(f.parent.name)
        if info.get("편"):
            made[info["편"]].append((f.stat().st_mtime, f.parent.name))
    return names, sorted(n for v in made.values() for _, n in sorted(v)[:-1])


def sizes(names):
    """(겉크기, 지우면 실제로 비는 크기). 같은 프레임 파일을 여러 조각이 함께 쓰므로(하드 링크), 그 파일의 이름이 모두 지워질 때만 자리가 빈다."""
    count, stats = collections.Counter(), {}
    for n in names:
        p = SHOOT / n
        for f in [p] if p.is_file() else p.rglob("*"):
            if f.is_file():
                s = f.stat()
                count[s.st_dev, s.st_ino] += 1
                stats[s.st_dev, s.st_ino] = s
    return sum(s.st_size * count[k] for k, s in stats.items()), sum(s.st_size for k, s in stats.items() if count[k] >= s.st_nlink)


def linked(items, seed):
    seed = set(seed)
    for top in [HERE.parents[1], *(d for d in (ROOT / "작업").glob("20*_*") if d.is_dir())]:
        for p in text_files(top):
            seed |= named(read(p), items)
    keep, todo = set(), list(seed)
    while todo:
        n = todo.pop()
        if n in keep:
            continue
        keep.add(n)
        d = SHOOT / n
        if not d.is_dir():
            continue
        for p in d.iterdir():
            if p.is_file() and (p.suffix.lower() in TEXT or p.name == CONCAT):
                t = read(p)
                todo += [a or b for a, b in LINK.findall(t) if (a or b) in items]
                if p.name in STATE:
                    todo += named(t, items)
    return keep


def main(args):
    if args and (args[0] != "--목록" or len(args) != 2):
        sys.exit(__doc__)
    items = {p.name for p in SHOOT.iterdir()}
    takes = [w for f in (HERE / "합성").glob("*/takes.txt") for w in read(f).split() if w in items]
    if not takes:
        sys.exit("낸 편의 takes.txt에서 녹화 자리에 있는 take를 하나도 찾지 못했다 — 자리를 확인한다")
    labs = {m[1] for m in (re.match(r"[^-]+-([a-z]+)-", t) for t in takes) if m}
    made, past = videos()
    keep = linked(items, made)
    lost = sorted(set(takes) - keep)
    if lost:
        sys.exit(f"낸 편의 take가 이어진 조각에 들지 않았다(이 도구의 잘못): {lost[:5]}")
    old = sorted(n for n in items - keep if (m := re.match(r"[^-]+-([a-z]+)-", n)) and m[1] in labs)
    runs = collections.Counter(n.split("-")[0] for n in old)
    print(f"녹화 항목 {len(items)}개 = 이어진 조각 {len(keep)} · 낸 편({' '.join(sorted(labs))})의 후보 {len(old)} · 그 밖(안 낸 편 · 도구 · 보관) {len(items) - len(keep) - len(old)}")
    print("후보 묶음: " + " · ".join(f"{k} {v}" for k, v in runs.most_common(25)))
    shown, freed = sizes(old)
    print(f"후보 크기: 겉으로 {shown / 1e9:.2f}GB · 지우면 실제로 비는 것 {freed / 1e9:.2f}GB")
    print(f"합본 {len(made)}개의 프레임은 쓰는 것으로 셌다. 같은 편을 뒤에 다시 합친 옛 합본 {len(past)}개: " + " · ".join(past))
    if args:
        Path(args[1]).write_text("\n".join(old) + "\n", encoding="utf-8", newline="\n")
        print(f"목록 {args[1]}")


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
