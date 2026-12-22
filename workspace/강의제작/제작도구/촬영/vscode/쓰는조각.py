"""최종 영상에 이어진 웹 VS Code 녹화 조각을 재고, 영상을 낸 편에서 더 쓰지 않는 조각을 후보로 낸다. 아무것도 지우지 않는다.
언제: 영상을 낸 뒤 녹화 자리를 비울 때. 이름만 보고 지우면 안 되는 까닭 — 묶은 take는 다른 take의 화면을 빌려 쓴다(timing.json의 `../<take>/frames/`).
명령: <py> workspace/강의제작/제작도구/촬영/vscode/쓰는조각.py [--목록 <파일>]   (--목록이면 후보 이름을 한 줄에 하나씩 적는다)
- 이어진 조각: 제작도구의 글 파일과 열린 작업 폴더가 이름을 적은 것, 거기서 `../<이름>/`이나 끝 화면 기록으로 이어지는 것 끝까지.
- 후보: `합성/<편>/takes.txt`가 있는 편(= 낸 편)의 랩 접두를 단 take 가운데 이어지지 않은 것. 아직 안 낸 편의 리허설은 후보에 넣지 않는다.
- 후보도 지우기 전에 목록을 사용자에게 보인다(CLAUDE.md 1절 `작업/촬영`)."""
import collections, re, sys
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


def linked(items):
    seed = set()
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
            if p.is_file() and p.suffix.lower() in TEXT:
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
    keep = linked(items)
    lost = sorted(set(takes) - keep)
    if lost:
        sys.exit(f"낸 편의 take가 이어진 조각에 들지 않았다(이 도구의 잘못): {lost[:5]}")
    old = sorted(n for n in items - keep if (m := re.match(r"[^-]+-([a-z]+)-", n)) and m[1] in labs)
    runs = collections.Counter(n.split("-")[0] for n in old)
    print(f"녹화 항목 {len(items)}개 = 이어진 조각 {len(keep)} · 낸 편({' '.join(sorted(labs))})의 후보 {len(old)} · 그 밖(안 낸 편 · 도구 · 보관) {len(items) - len(keep) - len(old)}")
    print("후보 묶음: " + " · ".join(f"{k} {v}" for k, v in runs.most_common(25)))
    if args:
        Path(args[1]).write_text("\n".join(old) + "\n", encoding="utf-8", newline="\n")
        print(f"목록 {args[1]}")


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
