"""고치기 전 규칙 문서의 문장마다 고친 뒤 문서에서 그 뜻이 있는 자리를 찾아 대조표를 만든다. 빠진 문장이 하나라도 있으면 종료 1.
언제: 규칙 문서(지침 · 스킬 · 촬영준비 · CLAUDE.md 등)를 줄이거나 나누거나 합친 뒤 넣기 · 커밋 전에(`CLAUDE.md` 3절).
명령: <py> workspace/강의제작/제작도구/검사/대조.py <바탕 커밋> [<고친 판 폴더>] [--표 <출력.md>] [--자가시험]
- 전: 바탕 커밋(workspace 브랜치)에 있는 규칙 문서 전부(RULE_DOC 꼴). 후: 고친 판 폴더(저장소와 같은 경로로 둔 판)에 있으면 그 판,
  없으면 저장소 디스크 판 — 폴더를 주지 않으면 디스크 판과 견준다. 새로 생긴 규칙 문서도 후에 넣는다.
- 단위: 문장(「다.」 · 「다)」 · 줄 끝으로 자른 글, 8자 미만 · 제목 줄 · 표 구분선 제외). 비교는 괄호 속(근거 괄호 포함)과 기호를 뺀 글자 3-그램으로 한다.
- 판정: 전 문장의 3-그램이 후의 한 문장(또는 이어진 두 문장)에 들어 있는 몫(포함률). 0.80 이상 「있음」, 근거.md에서만 0.80 이상이면 「근거로 감」,
  0.55~0.80 「바뀜 — 읽어 본다」, 그 아래 「빠짐」. 바뀜 · 빠짐은 사람이 읽어 뜻이 새 자리에 있는지 적는다(이 도구는 후보만 낸다 —
  문장을 쪼개거나 합치면 뜻이 남아도 빠짐으로 나온다).
"""
import os, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = "workspace/강의제작/지침/근거.md"
RULE_DOC = re.compile(r"^(CLAUDE\.md|AGENTS\.md|workspace/README\.md|\.claude/클라우드\.md|\.claude/skills/[^/]+/SKILL\.md"
                      r"|workspace/강의제작/지침/[^/]+\.md|workspace/강의제작/제작도구/촬영/README\.md|workspace/강의제작/제작도구/촬영/[^/]+/촬영준비[^/]*\.md)$")
GIT_ENV = {**os.environ, "MSYS_NO_PATHCONV": "1"}


def base_docs(commit):
    r = subprocess.run(["git", "ls-tree", "-r", "--name-only", "-z", commit], cwd=ROOT, capture_output=True, env=GIT_ENV)
    if r.returncode:
        sys.exit(f"git ls-tree {commit} 실패 — {r.stderr.decode('utf-8', 'replace').strip()}")
    return sorted(n for n in r.stdout.decode("utf-8").split("\0") if RULE_DOC.match(n))


def disk_docs(root):
    """root 아래에서 RULE_DOC 꼴인 파일의 저장소 상대 경로들."""
    return {f.relative_to(root).as_posix() for f in root.rglob("*.md") if RULE_DOC.match(f.relative_to(root).as_posix())}


def units(text):
    """(줄 번호, 문장) 목록."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#") or re.fullmatch(r"[|\-\s:]+", s) or s.startswith("---") or s.startswith("name:"):
            continue
        for part in re.split(r"(?<=다)[.)]\s+|(?<=다\.)\s*(?=\S)", s):
            part = part.strip()
            if len(norm(part)) >= 8:
                out.append((n, part))
    return out


def norm(s):
    s = re.sub(r"\([^()]*\)", "", re.sub(r"\([^()]*\)", "", s))          # 괄호 속(두 겹까지) 뺌
    return re.sub(r"[\s`*|「」『』\"'·.,:;!?()\[\]{}<>…—–\-→=+/\\]", "", s)


def grams(s):
    t = norm(s)
    return {t[i:i + 3] for i in range(max(1, len(t) - 2))}


def git_show(commit, rel):
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=ROOT, capture_output=True, env=GIT_ENV)
    if r.returncode:
        sys.exit(f"git show {commit}:{rel} 실패 — {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8")


def after_text(new, rel):
    p = new / rel if new else None
    if p and p.exists():
        return p.read_text(encoding="utf-8")
    q = ROOT / rel
    return q.read_text(encoding="utf-8") if q.exists() else None


def compare(before_docs, after_docs):
    """before_docs · after_docs: {파일: 글}. [(판정, 포함률, 전 자리, 후 자리, 전 문장)]."""
    after_units = []
    for rel, text in after_docs.items():
        us = units(text)
        for k, (n, s) in enumerate(us):
            after_units.append((rel, n, grams(s)))
            if k + 1 < len(us) and us[k + 1][0] - n <= 1:                    # 합친 문장을 잡으려고 이어진 두 문장도 단위로
                after_units.append((rel, n, grams(s) | grams(us[k + 1][1])))
    index = defaultdict(set)
    for i, (_, _, g) in enumerate(after_units):
        for x in g:
            index[x].add(i)
    rows = []
    for rel, text in before_docs.items():
        for n, s in units(text):
            g = grams(s)
            hits = defaultdict(int)
            for x in g:
                for i in index.get(x, ()):
                    hits[i] += 1
            best = {"main": (0, None), "ev": (0, None)}
            for i, h in hits.items():
                score = h / len(g)
                key = "ev" if after_units[i][0] == EVIDENCE else "main"
                if score > best[key][0]:
                    best[key] = (score, i)
            sm, im = best["main"]; se, ie = best["ev"]
            if sm >= 0.80:
                kind, sc, at = "있음", sm, im
            elif se >= 0.80:
                kind, sc, at = "근거로 감", se, ie
            elif max(sm, se) >= 0.55:
                kind, sc, at = "바뀜", max(sm, se), im if sm >= se else ie
            else:
                kind, sc, at = "빠짐", max(sm, se), im if sm >= se else ie
            where = f"{after_units[at][0]}:{after_units[at][1]}" if at is not None else "-"
            rows.append((kind, sc, f"{rel}:{n}", where, s))
    return rows


def selftest():
    before = {"a.md": "작업자는 먼저 원본을 읽는다. 검토자는 결함을 찾으려고 읽는다(사용자 2026-12-06 「원문」).\n"
                      "- 영상은 바뀐 장만 다시 굽고 이음새를 이어 읽는다.\n"}
    good = {"a.md": "작업자는 먼저 원본을 읽는다. 검토자는 결함을 찾으려고 읽는다.\n", "b.md": "- 영상은 바뀐 장만 다시 굽고 이음새를 이어 읽는다.\n",
            EVIDENCE: "- 검토: 사용자 2026-12-06 「원문」\n"}
    bad = {"a.md": "작업자는 먼저 원본을 읽는다.\n", EVIDENCE: "- 검토: 사용자 2026-12-06 「원문」\n"}   # 문장 둘을 지움
    ok = [r[0] for r in compare(before, good)]
    gone = [r for r in compare(before, bad) if r[0] == "빠짐"]
    cases = [("옮기고 나눈 판은 모두 있음", ok == ["있음", "있음", "있음"], ok),
             ("일부러 지운 두 문장을 빠짐으로 잡음", len(gone) == 2, [g[4] for g in gone])]
    for name, passed, detail in cases:
        print(f"{'통과' if passed else '실패'}: {name}" + ("" if passed else f" — {detail}"))
    return all(c[1] for c in cases)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--자가시험" in sys.argv:
        sys.exit(0 if selftest() else 1)
    out = Path(sys.argv[sys.argv.index("--표") + 1]) if "--표" in sys.argv else None
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--표"]
    if not args:
        sys.exit(__doc__)
    commit, new = args[0], (Path(args[1]).resolve() if len(args) > 1 else None)
    if new and not new.is_dir():
        sys.exit(f"고친 판 폴더가 없다: {new}")
    base = base_docs(commit)
    before = {rel: git_show(commit, rel) for rel in base}
    names = set(base) | disk_docs(ROOT) | (disk_docs(new) if new else set())
    after = {rel: t for rel in sorted(names) if (t := after_text(new, rel)) is not None}
    rows = compare(before, after)
    count = defaultdict(int)
    for r in rows:
        count[r[0]] += 1
    print(f"전 문장 {len(rows)} · " + " · ".join(f"{k} {count[k]}" for k in ("있음", "근거로 감", "바뀜", "빠짐")))
    print(f"글자: 전 {sum(len(t) for t in before.values()):,} → 후(근거.md 빼고) {sum(len(t) for r, t in after.items() if r != EVIDENCE):,} · 근거.md {len(after.get(EVIDENCE, '')):,}")
    if out:
        lines = ["| 판정 | 포함률 | 전 자리 | 후 자리 | 전 문장 |", "|---|---|---|---|---|"]
        for kind, sc, a, b, s in sorted(rows, key=lambda r: ("빠짐 바뀜 근거로 감 있음".split().index(r[0]) if r[0] != "근거로 감" else 2, r[2])):
            lines.append(f"| {kind} | {sc:.2f} | {a} | {b} | {s[:160].replace('|', '/')} |")
        out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="")
        print(f"대조표 {out}")
    for kind, sc, a, b, s in rows:
        if kind == "빠짐":
            print(f"빠짐 {a} ({sc:.2f}, 가까운 곳 {b}): {s[:120]}")
    sys.exit(1 if count["빠짐"] else 0)


if __name__ == "__main__":
    main()
