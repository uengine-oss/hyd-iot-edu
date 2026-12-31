"""규칙 문서(지침 · 의뢰 틀 · 스킬 · CLAUDE.md · AGENTS.md · README · 남은일)가 가리키는 것이 살아 있는지 잰다. 오류마다 파일:줄, 하나라도 있으면 종료 1.
재는 것은 넷이다 — 끊긴 링크 · 없는 경로, 지운 옛 문서(공통 · 대본 · 덱 · 실라버스 · 영상_이론 · 영상_실습 · 근거 · 촬영준비)와 옛 규칙 번호(C-6 · 「대본 길 5」 · 「hyd-task 3-5」 꼴),
없는 걸음(「일하는방식 N」 · 「교재기준 N」의 N이 그 문서의 차례 · 물음 수를 넘음), 본보기 표 줄이 적은 장 제목 · 글이 정본의 그 장에 없음.
문장 꼴 · 길이 · 절 짜임은 재지 않는다 — 규칙 문서는 목적과 맥락을 건네는 글이라 꼴로 판정하지 않는다(CLAUDE.md 3절).
언제: 규칙 문서를 고친 뒤. `동기화.py commit`이 커밋에 든 경로를 `--커밋`으로 넘겨 부르고, 재는 문서가 하나도 없으면 그냥 지나간다.
명령: <py> workspace/강의제작/제작도구/검사/가리킴검사.py [--커밋 <경로 목록 파일>] [--자가시험]
- 백틱 안 `작업/…` 경로(이 PC의 git 밖 자료)는 클라우드(`CLAUDE_CODE_REMOTE=true`, 또는 작업/ 폴더가 없는 곳)에서 오류 대신 미검증 목록으로 찍는다.
- `git show <커밋>:<경로>` 꼴로 적은 옛 경로는 이력을 여는 말이라 재지 않는다. `<덱.md>` · `<대본.md>`처럼 꺾쇠 안 이름은 자리표시라 옛 문서로 보지 않는다.
"""
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CLOUD = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
GUIDES = "workspace/강의제작/지침"
ASKS = "workspace/강의제작/제작도구/검사/의뢰"
TODO = "workspace/강의제작/남은일"
WORK_DOCS = ("일하는방식", "교재기준", "이론교재", "현장실습", "강사말", "덱과실라버스", "영상", "영상_길", "촬영_웹VSCode", "촬영_도구실습", "코딩랩", "가이드", "배포", "본보기")
FILES = ("CLAUDE.md", "AGENTS.md", "workspace/README.md", "workspace/강의제작/남은일.md", "workspace/강의제작/산출물/README.md",
         "workspace/강의제작/산출물/통합반/README.md", "workspace/강의제작/산출물/실전반/README.md", "workspace/강의제작/산출물/영상/README.md",
         ".claude/클라우드.md", ".codex/hooks.json")
SCOPE_DIRS = (f"{GUIDES}/", f"{ASKS}/", f"{TODO}/", ".claude/", ".codex/")   # 이 아래가 커밋에 들면 잰다(사실표는 지침 폴더 안이지만 재지 않는다 — 코드 줄 인용이 많은 사실 장부다)
MD_LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
BT_PATH = re.compile(r"`((?:workspace|\.claude|\.codex|작업)/[^`\s]*)`")
PLACEHOLDER = re.compile(r"[<>{}*…|〔〕]|NN|\.\.\.")
HISTORY = re.compile(r"git show [0-9a-f]{7,40}[^:\s`]*:[^\s`)]*")
OLD_DOC = re.compile(r"(?<![<가-힣\w])(?:공통|대본|덱|실라버스|근거)\.md|영상_(?:이론|실습)|촬영준비|(?<![가-힣\w])지침/(?:공통|대본|덱|실라버스)\b")
OLD_RULE = re.compile(r"(?<![A-Za-z0-9_\-:./])[CSDVKPBL]-\d+(?![0-9A-Za-z\-_]|\.\d)"
                      r"|(?:공통|대본|덱|영상|코딩랩|가이드|배포|실라버스) 길 \d+|hyd-task \d")
STEP_REF = re.compile(r"(일하는방식|교재기준)((?:\s*(?:·|,)?\s*\d+)+)")
EXEMPLAR = f"{GUIDES}/본보기.md"
SLIDE_HEAD = re.compile(r"^## (?:\[SLIDE (\d+)\] ?|SLIDE (\d+) — ?)(.*)$")   # 대본 `## [SLIDE NN] 제목` · 덱 원고 `## SLIDE NN — 제목`
EX_TITLE = re.compile(r"`(?:\[SLIDE (\d+)\] |SLIDE (\d+) — )([^`]+)`")
EX_QUOTE = re.compile(r"(?<!\d)(\d{1,3})장(?:의|은|는|이|에서)? 「([^」]+)」")


def docs(root):
    """재는 문서: 지침 맨 위의 .md, 의뢰 틀, 스킬 아래 .md, 남은일/ 의 .md, FILES."""
    out = sorted((root / GUIDES).glob("*.md")) + sorted((root / ASKS).glob("*.md")) + sorted((root / ".claude/skills").rglob("*.md")) + sorted((root / TODO).glob("*.md"))
    return out + [root / n for n in FILES if (root / n).exists()]


def in_scope(name):
    return name in FILES or (name.startswith(SCOPE_DIRS) and not name.startswith(f"{GUIDES}/사실표/"))


def step_counts(root):
    """{"일하는방식": 차례 걸음 수, "교재기준": 물음 수} — 그 절의 `N. ` 줄을 센다."""
    out = {}
    for name, section in (("일하는방식", "차례"), ("교재기준", "물음")):
        f, inside, n = root / GUIDES / f"{name}.md", False, 0
        for line in (f.read_text(encoding="utf-8").splitlines() if f.exists() else []):
            if line.startswith("## "):
                inside = line[3:].strip() == section
            elif inside and re.match(r"\d+\. ", line):
                n += 1
        out[name] = n
    return out


def check_doc(p, root, steps, errs, unchecked):
    rel = p.relative_to(root).as_posix()
    for i, raw in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        l = HISTORY.sub("", raw)
        for t in MD_LINK.findall(re.sub(r"`[^`]*`", "", l)):          # 백틱 안은 보기 글이다
            if not re.match(r"^[a-z]+:", t) and "<" not in t and not (p.parent / t).resolve().exists():
                errs.append(f"{rel}:{i}: 끊긴 링크 {t}")
        for t in BT_PATH.findall(l):
            if PLACEHOLDER.search(t):
                continue
            if t.startswith("작업/") and ((CLOUD and root == ROOT) or not (root / "작업").is_dir()):
                unchecked.append(f"{rel}:{i}: {t}")
            elif not (root / t.rstrip("/")).exists():
                errs.append(f"{rel}:{i}: 없는 경로 {t}")
        for m in OLD_DOC.finditer(l):
            errs.append(f"{rel}:{i}: 지운 옛 문서 「{m[0]}」 — 새 문서 이름(일하는방식 「어디에 무엇이 있나」)으로")
        for m in OLD_RULE.finditer(l):
            errs.append(f"{rel}:{i}: 옛 규칙 번호 「{m[0]}」 — 새 문서는 번호가 없다. 문서 이름이나 그 절 이름으로")
        for name, nums in STEP_REF.findall(l):
            for n in map(int, re.findall(r"\d+", nums)):
                if not 1 <= n <= steps.get(name, 0):
                    errs.append(f"{rel}:{i}: 「{name} {n}」 — {name}에는 {steps.get(name, 0)}까지 있다")


def slide_map(files):
    """정본 파일들의 장: {번호: [(파일, 제목, 그 장 글 전체)]}."""
    out = {}
    for f in files:
        cur = None
        for line in f.read_text(encoding="utf-8").splitlines():
            m = SLIDE_HEAD.match(line)
            if m:
                cur = [f, m[3].strip(), line]
                out.setdefault(int(m[1] or m[2]), []).append(cur)
            elif line.startswith("## "):
                cur = None
            elif cur:
                cur[2] += "\n" + line
    return out


def flat(s):
    return re.sub(r"[\s`*/]", "", s)


def check_exemplar(root, errs):
    """본보기 표 줄이 장 번호와 함께 적은 제목 · 글이 정본 파일의 그 장에 그대로 있는지."""
    p = root / EXEMPLAR
    if not p.exists():
        return
    lines = p.read_text(encoding="utf-8").splitlines()
    places = {k: v for line in lines for k, v in re.findall(r"`(<[^<>`]+>)`[은는] `([^`]+)`", line)}   # `<덱>`은 · `<덱2>`는
    section = ""
    for i, line in enumerate(lines, 1):
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        if not line.startswith("|"):
            continue
        titles, quotes = EX_TITLE.findall(line), EX_QUOTE.findall(line)
        if not titles and not quotes:
            continue
        files = []
        for tok in re.findall(r"`([^`]+)`", line):
            for k, v in places.items():
                tok = tok.replace(k, v)
            q = root / tok.strip()
            if tok.endswith(".md") and q.is_file():
                files.append(q)
            elif q.is_dir():
                files += sorted(q.glob("*.md"))
        if not files and section == "덱" and "<덱>" in places:
            files = [root / places["<덱>"]]
        if not files:
            errs.append(f"{EXEMPLAR}:{i}: 장을 가리키는데 정본 파일을 못 찾음 — 그 줄에 정본 파일 경로를 백틱으로 적는다")
            continue
        slides = slide_map(files)
        names = " · ".join(f.name for f in files)
        for a, b, title in titles:
            n = int(a or b)
            if n not in slides:
                errs.append(f"{EXEMPLAR}:{i}: {n}장이 정본({names})에 없음")
            elif not any(flat(t) == flat(title) for _, t, _ in slides[n]):
                errs.append(f"{EXEMPLAR}:{i}: {n}장 제목이 「{title}」로 적혔는데 정본은 「{slides[n][0][1]}」")
        for a, text in quotes:
            n = int(a)
            if n not in slides:
                errs.append(f"{EXEMPLAR}:{i}: {n}장이 정본({names})에 없음")
            elif not any(flat(text) in flat(body) for _, _, body in slides[n]):
                errs.append(f"{EXEMPLAR}:{i}: {n}장에 「{text[:40]}」이 없음(제목 · 본문 모두) — 장 번호가 밀렸거나 문장이 바뀌었다")


def run(root, unchecked=None):
    errs, unchecked = [], ([] if unchecked is None else unchecked)
    for n in [f"{GUIDES}/{d}.md" for d in WORK_DOCS] + list(FILES[:4]):
        if not (root / n).exists():
            errs.append(f"{n}: 문서 없음")
    steps = step_counts(root)
    for p in docs(root):
        check_doc(p, root, steps, errs, unchecked)
    check_exemplar(root, errs)
    return errs


def selftest():
    """바른 사본이 통과하고, 하나씩 깨뜨린 사본이 그 오류로 잡히며, 범위 밖 커밋은 재지 않는지 본다."""
    fails, tmp = [], Path(tempfile.mkdtemp())
    try:
        g = tmp / GUIDES
        g.mkdir(parents=True)
        (tmp / ASKS).mkdir(parents=True)
        (tmp / ".claude/skills/hyd-x").mkdir(parents=True)
        (tmp / "작업").mkdir()
        (tmp / "workspace/강의제작/산출물/통합반/이론/01회차/대본").mkdir(parents=True)
        (tmp / "workspace/강의제작/산출물/통합반/이론/01회차/대본/01_이론.md").write_text("## [SLIDE 05] 장면 하나\n\n> [핵심]\n사과는 빨간 과일이다.\n", encoding="utf-8")
        base = {d: f"# {d}\n" for d in WORK_DOCS}
        base["일하는방식"] = "# 일하는 방식\n\n## 차례\n\n1. **차례 정하기**\n2. **바탕 짓기**\n3. **윤문**\n\n## 길\n"
        base["교재기준"] = "# 교재 기준\n\n## 물음\n\n1. **한 번에 따라오나?**\n2. **왜가 풀리나?**\n"
        base["강사말"] = ("# 강사 말\n\n차례는 일하는방식 2 · 3이, 기준은 교재기준 2가 갖는다. 명령 `<py> 식별자대조.py <덱.md> <대본.md>`.\n"
                         "옛 판은 `git show 40d8b41:workspace/강의제작/제작도구/촬영/arrows/촬영준비.md`로 연다. 자리 `workspace/강의제작/지침/코딩랩.md`.\n")
        base["본보기"] = ("# 본보기\n\n경로의 `<이론>`은 `workspace/강의제작/산출물/통합반/이론/01회차/`이다.\n\n## 이론 대본\n\n| 무엇 | 정본 | 장 |\n|---|---|---|\n"
                        "| 장면 | `<이론>대본/01_이론.md` | `[SLIDE 05] 장면 하나` · 5장 「사과는 빨간 과일」 |\n")
        top = {"CLAUDE.md": "# 계약\n\n[일하는방식](workspace/강의제작/지침/일하는방식.md)\n", "AGENTS.md": "# 입구\n", "workspace/README.md": "# 색인\n",
               "workspace/강의제작/남은일.md": "# 남은 일\n\n- 작업 자리 `작업/`\n"}
        good_ask = "# 의뢰\n\n기준: `workspace/강의제작/지침/교재기준.md`.\n"

        def write_all():
            for d, t in base.items():
                (g / f"{d}.md").write_text(t, encoding="utf-8")
            for n, t in top.items():
                (tmp / n).parent.mkdir(parents=True, exist_ok=True); (tmp / n).write_text(t, encoding="utf-8")
            (tmp / ASKS / "의뢰_x.md").write_text(good_ask, encoding="utf-8")
            (tmp / ".claude/skills/hyd-x/SKILL.md").write_text("일하는방식 · 교재기준과 그 일 문서를 읽는다.\n", encoding="utf-8")

        write_all()
        errs = run(tmp)
        if errs:
            fails.append(f"바른 사본에서 오류: {errs[:3]}")
        broken = [
            ("끊긴 링크", lambda: (tmp / "CLAUDE.md").write_text("[없는 문서](workspace/없음.md)\n", encoding="utf-8"), "끊긴 링크"),
            ("없는 경로", lambda: (g / "코딩랩.md").write_text("자리 `workspace/강의제작/제작도구/없는도구.py`\n", encoding="utf-8"), "없는 경로"),
            ("지운 옛 문서", lambda: (tmp / ASKS / "의뢰_x.md").write_text("`workspace/강의제작/지침/공통.md`를 읽는다\n", encoding="utf-8"), "지운 옛 문서"),
            ("영상_실습", lambda: (tmp / ".claude/skills/hyd-x/SKILL.md").write_text("영상_실습을 읽는다\n", encoding="utf-8"), "지운 옛 문서"),
            ("규칙 번호", lambda: (tmp / "workspace/강의제작/남은일.md").write_text("- 고친다(공통 C-6)\n", encoding="utf-8"), "옛 규칙 번호"),
            ("길 번호", lambda: (g / "배포.md").write_text("대본 길 5대로\n", encoding="utf-8"), "옛 규칙 번호"),
            ("hyd-task 번호", lambda: (tmp / "AGENTS.md").write_text("hyd-task 3-5를 따른다\n", encoding="utf-8"), "옛 규칙 번호"),
            ("없는 걸음", lambda: (g / "영상.md").write_text("일하는방식 9에서 바꿔 끼운다\n", encoding="utf-8"), "「일하는방식 9」"),
            ("없는 물음", lambda: (g / "덱과실라버스.md").write_text("실패는 교재기준 8\n", encoding="utf-8"), "「교재기준 8」"),
            ("본보기 제목", lambda: (g / "본보기.md").write_text(base["본보기"].replace("장면 하나", "다른 제목"), encoding="utf-8"), "제목이"),
            ("본보기 글", lambda: (g / "본보기.md").write_text(base["본보기"].replace("사과는 빨간 과일", "배는 노란 과일"), encoding="utf-8"), "5장에"),
            ("문서 없음", lambda: (g / "촬영_도구실습.md").unlink(), "문서 없음"),
        ]
        for name, breaker, want in broken:
            write_all()
            breaker()
            errs = run(tmp)
            if not any(want in e for e in errs):
                fails.append(f"{name}: 「{want}」를 잡지 못함 — {errs[:2]}")
        write_all()
        (tmp / "작업").rmdir()
        top["workspace/강의제작/남은일.md"] = "- 자리 `작업/2026-01-01_x/기록.md`\n"
        write_all()
        un = []
        if run(tmp, un) or len(un) != 1:
            fails.append(f"작업/ 폴더가 없는 곳에서 작업/ 경로를 미검증으로 돌리지 못함 — {un}")
        if not in_scope(f"{GUIDES}/강사말.md") or not in_scope(".claude/skills/hyd-task/SKILL.md") or not in_scope("workspace/강의제작/남은일.md") \
                or in_scope(f"{GUIDES}/사실표/통합반_01일차_기술사실표.md") or in_scope("workspace/강의제작/제작도구/실습시작/lab_frame.py"):
            fails.append("커밋 범위 가름이 틀림(규칙 문서는 재고, 사실표 · 도구 코드는 재지 않는다)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n".join(fails) if fails else f"자가시험 통과 — 바른 사본 1 · 깨뜨린 사본 {len(broken)} · 미검증 1 · 범위 가름 5")
    return 1 if fails else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if args == ["--자가시험"]:
        return selftest()
    if args[:1] == ["--커밋"]:
        if len(args) != 2:
            sys.exit("--커밋 뒤에는 경로 목록 파일 하나를 준다")
        names = [l.strip() for l in Path(args[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
        if not any(in_scope(n) for n in names):
            return 0
    elif args:
        sys.exit(__doc__)
    unchecked = []
    errs = run(ROOT, unchecked)
    print("\n".join(errs))
    if unchecked:
        print("미검증(이 자리에 작업/ 자료가 없다 — 이 PC에서 다시 잰다):\n  " + "\n  ".join(unchecked))
    print(f"가리킴검사: 오류 {len(errs)}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
