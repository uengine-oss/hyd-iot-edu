"""고치기 전 규칙 문서의 문장마다 고친 뒤 문서에서 그 뜻이 있는 자리를 찾아 대조표를 만든다. 지움 목록 밖에서 빠진 문장이 하나라도 있으면 종료 1.
언제: 규칙 문서(지침 · 스킬 · 촬영준비 · 의뢰 틀 · CLAUDE.md 등)를 줄이거나 나누거나 합친 뒤 넣기 · 커밋 전에(`CLAUDE.md` 3절).
명령: <py> workspace/강의제작/제작도구/검사/대조.py <바탕 커밋> [<고친 판 폴더>] [--표 <출력.md>] [--지움 <목록.md> …] [--자가시험]
- 지움 목록: 일부러 지우거나 다른 자리로 합친 바탕 판 문장을 한 줄씩 적는다. 꼴은
  `- <파일 경로> | 「<바탕 판 문장의 앞부분 그대로 20자 이상>」 | <까닭> | <지움 또는 합침 → 새 자리>`.
  그 파일의 바탕 판 문장 가운데 그 글로 시작하거나 그 글을 품은 문장(이어진 세 문장까지)은 표에 「지움(까닭)」으로 남고 종료 코드에서 빠진다.
  목록 줄이 꼴에 맞지 않거나 바탕 판 어느 문장에도 맞지 않으면 그 줄을 대며 종료 2로 멈춘다 — 틀린 목록이 통과를 만들지 않게.
- 「근거로 감」(근거.md에만 남은 문장)은 첫 줄에 따로 센다 — 지운 규칙이 일할 때 읽지 않는 근거.md로 숨지 않았는지 그 줄을 읽는다.
- 괄호 속(15자 이상 — 사용자 원문 · 실패 사례 · 예문)은 문장 비교에서 빠지므로 따로 잰다. 그 글이 후의 어느 규칙 문서에도 없으면 「괄호 빠짐」(실패, 지움 목록에
  그 괄호 글의 앞부분 20자 이상을 적으면 「지움」), 근거.md에만 있으면 「괄호 근거로 감」이다. 괄호 근거로 감은 실패가 아니지만 줄마다 읽어,
  그 괄호가 담던 실패의 모양 · 크기가 규칙 문장에 남았는지 본다(`CLAUDE.md` 3절) — 이 도구는 그 뜻까지는 재지 못한다.
- 전: 바탕 커밋(workspace 브랜치)에 있는 규칙 문서 전부(RULE_DOC 꼴). 후: 고친 판 폴더(저장소와 같은 경로로 둔 판)에 있으면 그 판,
  없으면 저장소 디스크 판 — 폴더를 주지 않으면 디스크 판과 견준다. 새로 생긴 규칙 문서도 후에 넣는다.
- 단위: 문장(「다.」 · 「다)」 · 줄 끝으로 자른 글, 8자 미만 · 제목 줄 · 표 구분선 제외). 비교는 괄호 속(근거 괄호 포함)과 기호를 뺀 글자 3-그램으로 한다.
- 판정: 전 문장의 3-그램이 후의 한 문장(또는 이어진 두 문장)에 들어 있는 몫(포함률). 0.80 이상 「있음」, 근거.md에서만 0.80 이상이면 「근거로 감」,
  0.55~0.80 「바뀜 — 읽어 본다」, 그 아래 「빠짐」. 바뀜 · 빠짐은 사람이 읽어 뜻이 새 자리에 있는지 적는다(이 도구는 후보만 낸다 —
  문장을 쪼개거나 합치면 뜻이 남아도 빠짐으로 나온다).
"""
import os, re, shutil, subprocess, sys, tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = "workspace/강의제작/지침/근거.md"
RULE_DOC = re.compile(r"^(CLAUDE\.md|AGENTS\.md|workspace/README\.md|workspace/강의제작/남은일\.md|\.claude/클라우드\.md"
                      r"|\.claude/skills/[^/]+/SKILL\.md|\.claude/skills/[^/]+/references/[^/]+\.md"
                      r"|workspace/강의제작/지침/[^/]+\.md|workspace/강의제작/제작도구/검사/의뢰/[^/]+\.md"
                      r"|workspace/강의제작/제작도구/촬영/README\.md|workspace/강의제작/제작도구/촬영/[^/]+/(?:촬영준비[^/]*|도구색인)\.md)$")
REMOVAL = re.compile(r"^- +`?([^`|]+?)`? +\| +「(.+)」 +\| +(.+?) +\| +(.+?)\s*$")
ORDER = {"빠짐": 0, "괄호 빠짐": 0.5, "바뀜": 1, "근거로 감": 2, "괄호 근거로 감": 2.5, "지움": 3, "있음": 4}
PAREN = re.compile(r"\(((?:[^()]|\([^()]*\))*)\)")   # 괄호 속(한 겹 안 괄호까지)
PAREN_MIN = 15                                        # 이보다 짧은 괄호(「공통 C-9」 같은 가리킴)는 재지 않는다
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


def flat(s):
    """괄호 속까지 남기고 기호만 지운 꼴 — 괄호 글이 후에 (괄호 안이든 밖이든) 남았는지 잴 때 쓴다."""
    return re.sub(r"[\s`*|「」『』\"'·.,:;!?()\[\]{}<>…—–\-→=+/\\]", "", s)


def flat_grams(s):
    t = flat(s)
    return {t[i:i + 3] for i in range(max(1, len(t) - 2))}


def parens(s):
    """문장 안의 괄호 글 가운데 PAREN_MIN자 이상인 것."""
    return [m[1] for m in PAREN.finditer(s) if len(flat(m[1])) >= PAREN_MIN]


def loose(s):
    """지움 목록의 앞부분과 문장을 견줄 때 쓰는 꼴 — 띄어쓰기 · 백틱 · 굵게 표시만 지운다(괄호 속 글은 남긴다)."""
    return re.sub(r"[\s`*]", "", s)


def read_removals(paths):
    """지움 목록 파일들 → [(목록 자리, 파일, 앞부분, 까닭, 갈 곳)]. 꼴이 틀린 `- ` 줄은 그 자리를 대며 멈춘다."""
    out, bad = [], []
    for path in paths:
        p = Path(path)
        if not p.is_file():
            bad.append(f"{p}: 지움 목록 파일이 없다")
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.startswith("- "):
                continue
            m = REMOVAL.match(line)
            if not m:
                bad.append(f"{p}:{n}: 지움 목록 꼴이 아니다 — `- <파일 경로> | 「<앞부분>」 | <까닭> | <지움 또는 합침 → 새 자리>`")
                continue
            out.append((f"{p}:{n}", m[1].strip(), m[2], m[3].strip(), m[4].strip()))
    return out, bad


def apply_removals(rows, before_docs, removals):
    """목록 줄마다 바탕 판 그 파일의 문장을 찾아 rows의 판정을 「지움」으로 바꾼다. 돌려주는 것: 문제 목록(맞지 않는 줄 · 짧은 앞부분 · 없는 파일)."""
    by_place = {r[2]: k for k, r in enumerate(rows)}
    bad = []
    for where, rel, prefix, why, dest in removals:
        if rel not in before_docs:
            bad.append(f"{where}: 바탕 판 규칙 문서에 「{rel}」이 없다")
            continue
        want = loose(prefix)
        us = units(before_docs[rel])
        hit = []
        for size in (1, 2, 3):                                  # 문장 하나, 아니면 같은 줄에 이어진 둘 · 셋
            for k in range(len(us) - size + 1):
                window = us[k:k + size]
                if size > 1 and window[-1][0] != window[0][0]:
                    continue
                if want in loose(" ".join(s for _, s in window)):
                    hit += [f"{rel}:{n}|{s}" for n, s in window]
            if hit:
                break
        if not hit:
            bad.append(f"{where}: 「{prefix[:40]}」 — 바탕 판 {rel}의 어느 문장에도 맞지 않는다")
            continue
        if len(prefix.strip()) < 20 and not any(loose(h.split("|", 1)[1]) == want for h in hit):
            bad.append(f"{where}: 앞부분 「{prefix}」이 20자보다 짧다 — 바탕 판 문장의 앞부분을 20자 이상 그대로 옮긴다")
            continue
        for h in hit:
            place, s = h.split("|", 1)
            for k, r in enumerate(rows):
                if r[2] != place:
                    continue
                if r[0].startswith("괄호") and (want in loose(r[4]) or loose(r[4]) in want):
                    rows[k] = ("지움", r[1], r[2], f"{why} · {dest}", r[4])
                elif r[4] == s and r[0] != "있음" and not r[0].startswith("괄호"):   # 문장이 살아 있으면(있음) 괄호만 지운 것이다
                    rows[k] = ("지움", r[1], r[2], f"{why} · {dest}", r[4])
    return bad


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
    flat_units = [(rel, n, flat_grams(s)) for rel, text in after_docs.items() for n, s in units(text)]
    flat_index = defaultdict(set)
    for i, (_, _, g) in enumerate(flat_units):
        for x in g:
            flat_index[x].add(i)
    rows = []
    for rel, text in before_docs.items():
        if rel == EVIDENCE:                                                   # 근거.md 자기 문장은 대조 대상이 아니다(근거로 감을 부풀린다)
            continue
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
            for seg in parens(s):                                             # 괄호 속은 위 비교에서 빠지므로 따로 잰다
                pg = flat_grams(seg)
                ph = defaultdict(int)
                for x in pg:
                    for i in flat_index.get(x, ()):
                        ph[i] += 1
                pb = {"main": (0, None), "ev": (0, None)}
                for i, h in ph.items():
                    key = "ev" if flat_units[i][0] == EVIDENCE else "main"
                    if h / len(pg) > pb[key][0]:
                        pb[key] = (h / len(pg), i)
                if pb["main"][0] >= 0.70:
                    continue
                pk, (psc, pat) = ("괄호 근거로 감", pb["ev"]) if pb["ev"][0] >= 0.70 else ("괄호 빠짐", max(pb["main"], pb["ev"], key=lambda x: x[0]))
                pwhere = f"{flat_units[pat][0]}:{flat_units[pat][1]}" if pat is not None else "-"
                rows.append((pk, psc, f"{rel}:{n}", pwhere, seg))
    return rows


def selftest():
    before = {"a.md": "작업자는 먼저 원본을 읽는다. 검토자는 결함을 찾으려고 읽는다(사용자 2026-12-06 「원문」).\n"
                      "- 영상은 바뀐 장만 다시 굽고 이음새를 이어 읽는다.\n"}
    good = {"a.md": "작업자는 먼저 원본을 읽는다. 검토자는 결함을 찾으려고 읽는다.\n", "b.md": "- 영상은 바뀐 장만 다시 굽고 이음새를 이어 읽는다.\n",
            EVIDENCE: "- 검토: 사용자 2026-12-06 「원문」\n"}
    bad = {"a.md": "작업자는 먼저 원본을 읽는다.\n", EVIDENCE: "- 검토: 사용자 2026-12-06 「원문」\n"}   # 문장 둘을 지움
    ok = [r[0] for r in compare(before, good) if not r[0].startswith("괄호")]
    gone = [r for r in compare(before, bad) if r[0] == "빠짐"]
    cases = [("옮기고 나눈 판은 모두 있음", ok == ["있음", "있음", "있음"], ok),
             ("일부러 지운 두 문장을 빠짐으로 잡음", len(gone) == 2, [g[4] for g in gone])]
    # 지움 목록: 둘 중 하나만 목록에 적으면 남은 하나만 빠짐 · 둘 다 적으면 빠짐 0
    one = [("목록:1", "a.md", "검토자는 결함을 찾으려고 읽는다(사용자", "땜방", "지움")]
    both = one + [("목록:2", "a.md", "영상은 바뀐 장만 다시 굽고 이음새를", "옛 길", "합침 → b.md")]
    rows = compare(before, bad); e1 = apply_removals(rows, before, one)
    left1 = [r[4] for r in rows if r[0] == "빠짐"]
    cases.append(("목록에 든 지움은 통과 · 목록 밖 지움은 빠짐으로 남음", not e1 and left1 == ["- 영상은 바뀐 장만 다시 굽고 이음새를 이어 읽는다."], (e1, left1)))
    rows = compare(before, bad); e2 = apply_removals(rows, before, both)
    cases.append(("목록에 둘 다 들면 빠짐 0 · 표에 「지움」 둘", not e2 and [r[0] for r in rows].count("지움") == 2 and not any(r[0] == "빠짐" for r in rows), (e2, rows)))
    rows = compare(before, bad)
    e3 = apply_removals(rows, before, [("목록:3", "a.md", "어디에도 없는 문장의 앞부분을 이렇게 적었다", "x", "지움")])
    cases.append(("바탕 판에 맞지 않는 목록 줄은 그 줄을 대며 멈춤", any("목록:3" in x and "맞지 않는다" in x for x in e3), e3))
    e4 = apply_removals(compare(before, bad), before, [("목록:4", "a.md", "검토자는", "x", "지움")])
    cases.append(("20자보다 짧은 앞부분은 멈춤", any("20자보다 짧다" in x for x in e4), e4))
    e5 = apply_removals(compare(before, bad), before, [("목록:5", "없는.md", "작업자는 먼저 원본을 읽는다 그리고", "x", "지움")])
    cases.append(("바탕 판에 없는 파일은 멈춤", any("없는.md" in x for x in e5), e5))
    hid = {"a.md": "작업자는 먼저 원본을 읽는다.\n", EVIDENCE: "- 검토자는 결함을 찾으려고 읽는다.\n- 영상은 바뀐 장만 다시 굽고 이음새를 이어 읽는다.\n"}
    ev = [r[0] for r in compare(before, hid)].count("근거로 감")
    cases.append(("근거.md로만 옮긴 규칙은 「근거로 감」으로 셈", ev == 2, ev))
    own = [r[0] for r in compare({**before, EVIDENCE: "- 원래 근거.md에 있던 사용자 원문 한 줄이다.\n"}, {**good, EVIDENCE: "- 원래 근거.md에 있던 사용자 원문 한 줄이다.\n"}) if not r[0].startswith("괄호")]
    cases.append(("근거.md 자기 문장은 세지 않음", own == ["있음", "있음", "있음"], own))
    # 괄호 속: 문장은 남기고 실패 사례 괄호만 지운 판을 잡는다(앞 재편이 이렇게 빠졌다)
    pb = {"a.md": "작업자는 앞 회차를 몇 자리에서만 꺼낸다(장면을 실어 보낸 2회차 01편은 지난 수업을 열네 번 꺼냈다). 짧은 가리킴은 둔다(공통 C-9).\n"}
    drop = {"a.md": "작업자는 앞 회차를 몇 자리에서만 꺼낸다. 짧은 가리킴은 둔다(공통 C-9).\n"}
    moved = {**drop, EVIDENCE: "- 대본: 장면을 실어 보낸 2회차 01편은 지난 수업을 열네 번 꺼냈다\n"}
    kept = {"a.md": "작업자는 앞 회차를 몇 자리에서만 꺼낸다. 장면을 실어 보낸 2회차 01편은 지난 수업을 열네 번 꺼냈다. 짧은 가리킴은 둔다(공통 C-9).\n"}
    k1 = [(r[0], r[4][:10]) for r in compare(pb, drop) if r[0] != "있음"]
    cases.append(("문장은 두고 괄호 속 실패 사례만 지운 판은 「괄호 빠짐」 하나(짧은 가리킴 괄호는 재지 않음)", k1 == [("괄호 빠짐", "장면을 실어 보낸 ")], k1))
    k2 = [r[0] for r in compare(pb, moved) if r[0] != "있음"]
    cases.append(("괄호 글을 근거.md로만 옮기면 「괄호 근거로 감」", k2 == ["괄호 근거로 감"], k2))
    k3 = [r[0] for r in compare(pb, kept) if r[0].startswith("괄호")]
    cases.append(("괄호를 풀어 규칙 문장으로 옮긴 판은 걸리지 않음", k3 == [], k3))
    rows = compare(pb, drop)
    e6 = apply_removals(rows, pb, [("목록:6", "a.md", "장면을 실어 보낸 2회차 01편은 지난 수업을", "날짜 원문 — 뜻은 S-4에", "지움")])
    k4 = sorted(r[0] for r in rows)
    cases.append(("괄호 글을 지움 목록에 적으면 그 괄호 줄만 「지움」, 살아 있는 문장은 그대로 「있음」", not e6 and k4 == ["있음", "지움"], (e6, k4)))
    tmp = Path(tempfile.mkdtemp())
    f = tmp / "목록.md"
    f.write_text("# 지움\n- a.md | 「검토자는 결함을 찾으려고 읽는다(사용자」 | 땜방 | 지움\n- a.md 앞부분만 적고 칸을 빠뜨림\n", encoding="utf-8")
    got, bad_lines = read_removals([f])
    shutil.rmtree(tmp)
    cases.append(("목록 파일: 바른 줄은 읽고 꼴이 틀린 `- ` 줄은 자리를 대며 멈춤", len(got) == 1 and len(bad_lines) == 1 and "목록.md:3" in bad_lines[0], (got, bad_lines)))
    for name, passed, detail in cases:
        print(f"{'통과' if passed else '실패'}: {name}" + ("" if passed else f" — {detail}"))
    return all(c[1] for c in cases)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--자가시험" in sys.argv:
        sys.exit(0 if selftest() else 1)
    argv, out, lists, args, mode = sys.argv[1:], None, [], [], None
    for a in argv:
        if a in ("--표", "--지움"):
            mode = a
        elif a.startswith("--"):
            sys.exit(f"모르는 선택 {a}\n{__doc__}")
        elif mode == "--표":
            out, mode = Path(a), None
        elif mode == "--지움":
            lists.append(a)
        else:
            args.append(a)
    if not args or len(args) > 2:
        sys.exit(__doc__)
    removals, bad = read_removals(lists)
    commit, new = args[0], (Path(args[1]).resolve() if len(args) > 1 else None)
    if new and not new.is_dir():
        sys.exit(f"고친 판 폴더가 없다: {new}")
    base = base_docs(commit)
    before = {rel: git_show(commit, rel) for rel in base}
    names = set(base) | disk_docs(ROOT) | (disk_docs(new) if new else set())
    after = {rel: t for rel in sorted(names) if (t := after_text(new, rel)) is not None}
    rows = compare(before, after)
    bad += apply_removals(rows, before, removals)
    if bad:
        print("지움 목록이 틀려 멈춘다(고친 뒤 다시 돌린다):\n  " + "\n  ".join(bad), file=sys.stderr)
        sys.exit(2)
    count = defaultdict(int)
    for r in rows:
        count[r[0]] += 1
    print(f"근거로 감 {count['근거로 감']} — 근거.md에만 남은 문장(규칙이 근거로 숨지 않았는지 아래 줄을 읽는다)")
    print(f"괄호 빠짐 {count['괄호 빠짐']} · 괄호 근거로 감 {count['괄호 근거로 감']} — 괄호 속 사용자 원문 · 실패 사례 · 예문(빠짐은 실패, 근거로 감은 그 뜻이 규칙 문장에 남았는지 줄마다 읽는다)")
    print(f"전 문장 {len(rows)} · " + " · ".join(f"{k} {count[k]}" for k in ("있음", "지움", "바뀜", "빠짐")) + f" · 지움 목록 {len(removals)}줄")
    print(f"글자(근거.md 빼고): 전 {sum(len(t) for r, t in before.items() if r != EVIDENCE):,} → 후 {sum(len(t) for r, t in after.items() if r != EVIDENCE):,} · 근거.md {len(after.get(EVIDENCE, '')):,}")
    if out:
        lines = ["| 판정 | 포함률 | 전 자리 | 후 자리 | 전 문장 |", "|---|---|---|---|---|"]
        for kind, sc, a, b, s in sorted(rows, key=lambda r: (ORDER[r[0]], r[2])):
            shown = f"지움({b})" if kind == "지움" else kind
            lines.append(f"| {shown} | {sc:.2f} | {a} | {'-' if kind == '지움' else b} | {s[:160].replace('|', '/')} |")
        out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="")
        print(f"대조표 {out}")
    for kind, sc, a, b, s in rows:
        if kind in ("근거로 감", "빠짐", "괄호 빠짐", "괄호 근거로 감"):
            print(f"{kind} {a} ({sc:.2f}, 가까운 곳 {b}): {s[:120]}")
    sys.exit(1 if count["빠짐"] or count["괄호 빠짐"] else 0)


if __name__ == "__main__":
    main()
