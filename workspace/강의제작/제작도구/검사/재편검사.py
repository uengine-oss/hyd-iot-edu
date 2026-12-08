"""지침 여덟(공통 + 일 일곱 — 영상 일은 영상.md · 영상_이론.md · 영상_실습.md 세 파일이 규칙 번호를 이어 매긴다)의 꼴과 규칙 문서 전체(DOCS · 스킬)의 끊긴 경로를 잰다. 오류마다 파일:줄, 하나라도 있으면 종료 1.
글자 수 · 규칙 수 · 세부 줄 수 · 한 줄 길이는 오류가 아니라 경고다 — 문서가 부풀었는지 알려 줄 뿐, 그 숫자에 맞추려고 문장을 전보체로 줄이거나 새 기준을 한 줄에 끼워 넣지 않는다.
언제: 지침 · CLAUDE.md · AGENTS.md · workspace/README.md · 스킬을 고친 뒤(`동기화.py commit`이 그런 커밋마다 부른다).
- 백틱 안 `작업/…` 경로(이 PC의 git 밖 작업 자료)도 없으면 오류다. 클라우드(`CLAUDE_CODE_REMOTE=true`, 또는 작업/ 폴더가 없는 곳)에서는 오류 대신 미검증 목록을 찍는다.
  클라우드도 큰 중간 파일을 작업/에 두므로(CLAUDE.md 7절) 폴더가 있는지만으로는 이 PC인지 모른다.
- `## 반드시` 안에는 규칙을 주제로 묶는 `### 묶음 제목`을 둘 수 있다(번호는 묶음을 건너 1부터 이어 매긴다). 묶음 제목 아래에 규칙이 하나도 없으면 오류다.
- 본보기: `지침/본보기.md` 표 줄이 정본 파일의 장을 `` `[SLIDE NN] 제목` ``(또는 `` `SLIDE NN — 제목` ``)으로 적었으면 그 장 제목과 같아야 하고,
  `NN장 「글」`로 적었으면 그 글이 그 장(제목 · 본문)에 있어야 한다. 정본 파일은 그 줄의 백틱 경로(`<이론>` 같은 자리표시는 본보기 머리의 정의로 푼다), 덱 절은 `<덱>`이다.
- 규칙을 지울 때는 번호를 당기지 않고 그 자리에 `N. **X-N. (지움 — <어디로 합침>)**` 한 줄만 남긴다(판정 칸 · 세부 없이). 그 번호를 가리키는 지침 줄은 오류로 잡히고,
  판정 대상(rule_texts — 인수검사.py의 틀)에서는 빠진다.
명령: <py> workspace/강의제작/제작도구/검사/재편검사.py [--자가시험]
"""
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CLOUD = os.environ.get("CLAUDE_CODE_REMOTE") == "true"   # 클라우드에는 이 PC의 작업/ 자료가 없다
GUIDES = "workspace/강의제작/지침"
LETTER = {"공통": "C", "실라버스": "L", "덱": "D", "대본": "S", "영상": "V", "코딩랩": "K", "가이드": "P", "배포": "B"}
WORKS = tuple(d for d in LETTER if d != "공통")
SECTIONS = ["반드시", "길", "자료", "함정"]
FAMILY = {"영상": ("영상", "영상_이론", "영상_실습")}   # 한 일을 여러 파일로 나눈 것: 규칙 번호를 이 차례로 이어 매기고, 판정 대상 · 가리킴도 셋을 함께 본다
LIMIT = {"공통": 9000, "영상_실습": 26000}     # 파일마다 경고 기준. 그 밖의 파일은 20,000자 — 넘으면 줄일 곳(겹친 문장 · 사례 · 경위)을 찾으라는 신호다
MAX_RULES = 15                                # 경고 기준
MAX_DETAILS = 5                               # 경고 기준
MAX_LINE = 700                                # 경고 기준 — 한 줄에 여러 기준이 끼워 넣어졌다는 신호다
OLD_NO = re.compile(r"[A-Z]규-\d+|[A-Z](?:요|목|맥)-\d+")
BT_OLD = re.compile(r"`[A-Z]-\d+`")
NEW_REF = re.compile(r"(?<![A-Za-z0-9_\-:./])([CLDSVKPB])-(\d+)(?![0-9A-Za-z\-_]|\.\d)")
RULE = re.compile(r"^(\d+)\. (.*)$")
MD_LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
BT_PATH = re.compile(r"`((?:workspace|\.claude|\.codex|작업)/[^`\s]*)`")
DOCS = ("CLAUDE.md", "AGENTS.md", "workspace/README.md", "workspace/강의제작/남은일.md",   # 경로를 재는 규칙 · 상태 문서(없으면 오류)
        "workspace/강의제작/산출물/통합반/README.md", "workspace/강의제작/산출물/실전반/README.md", "workspace/강의제작/산출물/영상/README.md",
        ".claude/클라우드.md")   # CLAUDE.md 7절을 옮긴 클라우드 세션 규칙
PLACEHOLDER = re.compile(r"[<>{}*…|]|NN|\.\.\.")
REMOVED = re.compile(r"^\*\*([A-Z])-(\d+)\. \(지움 — [^()]+\)\*\*$")   # 지운 규칙 자리: 번호를 당기지 않고 이 한 줄만 남긴다
QUOTE = re.compile(r"\(사용자 20\d\d-\d\d-\d\d")   # 규칙 문장에 붙인 날짜 달린 원문 괄호 — 날짜 · 경위는 근거.md로, 뜻과 실패의 모양은 규칙 문장에(CLAUDE.md 3절)
TOOLS = "workspace/강의제작/제작도구"
EXEMPLAR = f"{GUIDES}/본보기.md"
SLIDE_HEAD = re.compile(r"^## (?:\[SLIDE (\d+)\] ?|SLIDE (\d+) — ?)(.*)$")   # 대본 `## [SLIDE NN] 제목` · 덱 원고 `## SLIDE NN — 제목`
EX_TITLE = re.compile(r"`(?:\[SLIDE (\d+)\] |SLIDE (\d+) — )([^`]+)`")
EX_QUOTE = re.compile(r"(?<!\d)(\d{1,3})장(?:의|은|는|이|에서)? 「([^」]+)」")
GROUP = "### "                                         # `## 반드시` 안의 묶음 제목


def rules(p):
    """`## 반드시`의 규칙: [(번호, 줄, 글, [세부 줄])]. 절이 없으면 빈 목록."""
    out, inside = [], False
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("## "):
            inside = line[3:].strip() == "반드시"
            continue
        if not inside or not line.strip() or line.startswith(GROUP):   # 묶음 제목은 규칙도 세부도 아니다
            continue
        m = RULE.match(line)
        if m:
            out.append((int(m[1]), i, m[2], []))
        elif out:
            out[-1][3].append((i, line))
        else:
            out.append((None, i, line, []))
    return out


def members(guide_dir, work):
    """그 일의 지침 파일들(영상은 셋, 나머지는 하나) — 규칙 번호를 이 차례로 이어 매긴다."""
    return [guide_dir / f"{stem}.md" for stem in FAMILY.get(work, (work,))]


def rule_texts(guide_dir, work, stems=None):
    """판정 대상 번호와 그 줄·세부 줄의 글. 줄 번호나 줄바꿈만 바뀌면 같은 기준이다. 지운 규칙 자리는 빠진다.
    stems: 그 일의 파일 가운데 이것만(예: 영상 일에서 실습이면 영상 · 영상_실습). 공통 규칙은 늘 든다."""
    names = [work] + ([] if work == "공통" else ["공통"])
    return {
        f"{LETTER[name]}-{number}": " ".join(" ".join([head, *(s for _, s in details)]).split())
        for name in names
        for p in members(guide_dir, name)
        if name == "공통" or stems is None or p.stem in stems
        for number, _, head, details in rules(p)
        if number is not None and not REMOVED.match(head)
    }


def rule_ids(guide_dir, work):
    return list(rule_texts(guide_dir, work))


def check_guide(p, d, errs, warns, first=1):
    """지침 파일 하나의 꼴. first는 이 파일 첫 규칙의 번호(영상 일의 둘째 · 셋째 파일은 앞 파일에 이어 매긴다). 다음 파일의 first를 돌려준다."""
    text = p.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or not lines[0].startswith("# "):
        errs.append(f"{p}:1: 첫 줄이 `# <일 이름>`이 아님")
    heads = [(i, l[3:].strip()) for i, l in enumerate(lines, 1) if l.startswith("## ")]
    names = [h for _, h in heads]
    if d == "공통":
        if names[:1] != ["반드시"] or [s for s in SECTIONS if s in names] != names:
            errs.append(f"{p}: 절이 `## 반드시`로 시작해 {SECTIONS} 순서 안에 있지 않음 — {names}")
    elif names != SECTIONS:
        errs.append(f"{p}: 절이 정확히 {SECTIONS}가 아님 — {names}")
    limit = LIMIT.get(p.stem, 20000)
    if len(text) > limit:
        warns.append(f"{p}: {len(text):,}자 — 기준 {limit:,}자")
    found = rules(p)
    if not found:
        errs.append(f"{p}: `## 반드시`에 번호 규칙이 없음")
    inside, group = False, None
    for i, l in enumerate(lines + ["## 끝"], 1):        # 묶음 제목마다 그 아래 규칙이 하나 이상 있어야 한다
        if l.startswith("## ") or l.startswith(GROUP):
            if group:
                errs.append(f"{p}:{group[0]}: 묶음 「{group[1]}」 아래에 규칙이 없음")
            group = (i, l[len(GROUP):].strip()) if inside and l.startswith(GROUP) else None
            if l.startswith("## "):
                inside = l[3:].strip() == "반드시"
        elif group and RULE.match(l):
            group = None
    live = sum(1 for _, _, body, _ in found if not REMOVED.match(body))
    if live > MAX_RULES:
        warns.append(f"{p}: 규칙 {live}개 — 기준 {MAX_RULES}개")
    for k, (n, i, body, details) in enumerate(found, first):
        if n is None:
            errs.append(f"{p}:{i}: `## 반드시`에 번호 규칙 밖의 줄 — 「{body[:40]}」")
            continue
        if n != k:
            errs.append(f"{p}:{i}: 규칙 번호 {n} — {k}여야 한다(1부터 빈틈 · 겹침 없이, 나눈 일은 앞 파일에 이어)")
        gone = REMOVED.match(body)
        if gone:
            if (gone[1], int(gone[2])) != (LETTER[d], n):
                errs.append(f"{p}:{i}: 지운 규칙 ID {gone[1]}-{gone[2]} — 목록 번호 · 문서 글자로 {LETTER[d]}-{n}이어야 한다")
            if details:
                errs.append(f"{p}:{details[0][0]}: 지운 규칙 {LETTER[d]}-{n} 아래에 세부 줄 — 지운 자리는 한 줄만 남긴다")
            continue
        m = re.match(r"\*\*([A-Z])-(\d+)\. [^*].*?\*\* — 판정: \S", body)
        if not m:
            errs.append(f"{p}:{i}: 규칙 꼴이 `{n}. **{LETTER[d]}-{n}. 규칙** — 판정: …`(지운 자리는 `{n}. **{LETTER[d]}-{n}. (지움 — <어디로 합침>)**`)이 아님")
        elif (m[1], int(m[2])) != (LETTER[d], n):
            errs.append(f"{p}:{i}: 규칙 ID {m[1]}-{m[2]} — 목록 번호 · 문서 글자로 {LETTER[d]}-{n}이어야 한다")
        if len(details) > MAX_DETAILS:
            warns.append(f"{p}:{i}: 세부 {len(details)}줄 — 기준 {MAX_DETAILS}줄")
        for j, l in details:
            if l.startswith("#"):
                errs.append(f"{p}:{j}: `## 반드시` 안 소제목 — 규칙과 묶음 제목(`### `)만 둔다")
            elif not l.startswith(("   ", "\t")):
                errs.append(f"{p}:{j}: 규칙 세부가 들여쓰지 않음")
    for i, l in enumerate(lines, 1):
        if len(l) > MAX_LINE:
            warns.append(f"{p}:{i}: 한 줄 {len(l):,}자 — 기준 {MAX_LINE}자(기준 하나에 한 문장으로 나눈다)")
        for m in OLD_NO.finditer(l):
            errs.append(f"{p}:{i}: 옛 번호 「{m[0]}」")
        for m in BT_OLD.finditer(l):
            errs.append(f"{p}:{i}: 백틱 안 옛 번호 {m[0]}")
    return first + len(found)


def warn_quotes(p, warns):
    """규칙 문서에 붙은 「(사용자 날짜 …」 근거 괄호를 경고한다 — 일할 때 매번 읽는 글이 늘고 뜻은 규칙 문장에 있어야 한다."""
    for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if QUOTE.search(l):
            warns.append(f"{p}:{i}: 날짜 달린 사용자 원문 괄호 — 날짜 · 경위는 지침/근거.md로 옮기되, 그 원문이 기준을 가장 잘 담으면 날짜 없이 규칙 안에 짧게 인용하고 막으려던 실패의 모양 · 크기는 규칙 문장에 남긴다(CLAUDE.md 3절)")


def check_refs(guide_dir, errs):
    """지침 안의 규칙 번호(D-3 · C-2)가 살아 있는 규칙을 가리킨다. 없는 번호 · 지운 번호는 오류."""
    have, gone = {}, {}
    for d in LETTER:
        for p in members(guide_dir, d):
            for n, _, body, _ in (rules(p) if p.exists() else []):
                if n:
                    (gone if REMOVED.match(body) else have).setdefault(LETTER[d], set()).add(n)
    for p in (p for d in LETTER for p in members(guide_dir, d)):
        if not p.exists():
            continue
        for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for m in NEW_REF.finditer(re.sub(r"\*\*[A-Z]-\d+\. ", "", BT_OLD.sub("", l))):   # 규칙 제목 줄의 제 번호는 가리킴이 아니다
                if m[1] not in LETTER.values() or int(m[2]) in have.get(m[1], ()):
                    continue
                what = "지운" if int(m[2]) in gone.get(m[1], ()) else "없는"
                errs.append(f"{p}:{i}: {what} 규칙 {m[0]}을 가리킴")


def check_paths(p, root, errs, unchecked):
    """마크다운 링크(문서 기준)와 백틱 안 저장소 · 작업/ 경로(자리표시 없는 것)가 실제로 있다. 작업/ 폴더가 없으면 그 경로는 unchecked에 적는다."""
    for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        for t in MD_LINK.findall(re.sub(r"`[^`]*`", "", l)):      # 백틱 안은 보기 글이다
            if not re.match(r"^[a-z]+:", t) and "<" not in t and not (p.parent / t).resolve().exists():
                errs.append(f"{p}:{i}: 끊긴 링크 {t}")
        for t in BT_PATH.findall(l):
            if PLACEHOLDER.search(t):
                continue
            if t.startswith("작업/") and ((CLOUD and root == ROOT) or not (root / "작업").is_dir()):
                unchecked.append(f"{p}:{i}: {t}")
            elif not (root / t.rstrip("/")).exists():
                errs.append(f"{p}:{i}: 없는 경로 {t}")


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
        errs.append(f"{p}: 문서 없음")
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
            errs.append(f"{p}:{i}: 장을 가리키는데 정본 파일을 못 찾음 — 그 줄에 정본 파일 경로를 백틱으로 적는다")
            continue
        slides = slide_map(files)
        names = " · ".join(f.name for f in files)
        for a, b, title in titles:
            n = int(a or b)
            if n not in slides:
                errs.append(f"{p}:{i}: {n}장이 정본({names})에 없음")
            elif not any(flat(t) == flat(title) for _, t, _ in slides[n]):
                errs.append(f"{p}:{i}: {n}장 제목이 「{title}」로 적혔는데 정본은 「{slides[n][0][1]}」")
        for a, text in quotes:
            n = int(a)
            if n not in slides:
                errs.append(f"{p}:{i}: {n}장이 정본({names})에 없음")
            elif not any(flat(text) in flat(body) for _, _, body in slides[n]):
                errs.append(f"{p}:{i}: {n}장에 「{text[:40]}」이 없음(제목 · 본문 모두) — 장 번호가 밀렸거나 문장이 바뀌었다")


def check_paths(p, root, errs, unchecked):
    """마크다운 링크(문서 기준)와 백틱 안 저장소 · 작업/ 경로(자리표시 없는 것)가 실제로 있다. 작업/ 폴더가 없으면 그 경로는 unchecked에 적는다."""
    for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        for t in MD_LINK.findall(re.sub(r"`[^`]*`", "", l)):      # 백틱 안은 보기 글이다
            if not re.match(r"^[a-z]+:", t) and "<" not in t and not (p.parent / t).resolve().exists():
                errs.append(f"{p}:{i}: 끊긴 링크 {t}")
        for t in BT_PATH.findall(l):
            if PLACEHOLDER.search(t):
                continue
            if t.startswith("작업/") and ((CLOUD and root == ROOT) or not (root / "작업").is_dir()):
                unchecked.append(f"{p}:{i}: {t}")
            elif not (root / t.rstrip("/")).exists():
                errs.append(f"{p}:{i}: 없는 경로 {t}")


def run(root, unchecked=None, warns=None):
    errs, guide_dir = [], root / GUIDES
    unchecked = [] if unchecked is None else unchecked
    warns = [] if warns is None else warns
    for d in LETTER:
        first = 1
        for p in members(guide_dir, d):
            if not p.exists():
                errs.append(f"{p}: 문서 없음")
                continue
            first = check_guide(p, d, errs, warns, first)
            check_paths(p, root, errs, unchecked)
            warn_quotes(p, warns)
    check_refs(guide_dir, errs)
    check_exemplar(root, errs)
    for n in DOCS:
        if not (root / n).exists():
            errs.append(f"{root / n}: 문서 없음")
    for p in [root / n for n in DOCS if (root / n).exists()] + sorted((root / ".claude/skills").rglob("*.md")):
        check_paths(p, root, errs, unchecked)
    for p in [root / "CLAUDE.md", root / ".claude/클라우드.md"] + sorted((root / ".claude/skills").glob("*/SKILL.md")):
        if p.exists():
            warn_quotes(p, warns)
    return errs


def selftest():
    """바른 사본이 통과하고, 하나씩 깨뜨린 사본이 그 오류로 잡히는지 본다."""
    tmp = Path(tempfile.mkdtemp())
    g = tmp / GUIDES
    g.mkdir(parents=True)
    (tmp / ".claude/skills/hyd-x").mkdir(parents=True)

    def doc(d, n=2, first=1):
        L = LETTER[d]
        body = f"# {d}\n\n## 반드시\n" + "".join(f"{k}. **{LETTER[d]}-{k}. {d} 규칙 {k}** — 판정: 본다 {k}\n" for k in range(first, first + n))
        body += "   세부 숫자 3 · 값은 `P-PMP-SEAL`처럼 · HM-8.1 · 필요 시간 10분\n"
        if d == "공통":
            return body
        return body + f"\n## 길\n1. 만든다 — `workspace/README.md` · {L}-1 · C-2\n\n## 자료\n| 무엇 | 경로 |\n|---|---|\n| 공통 | [공통](공통.md) |\n\n## 함정\n- 한 줄\n"

    def write_all():
        for d in LETTER:
            (g / f"{d}.md").write_text(doc(d), encoding="utf-8")
        (g / "영상_이론.md").write_text(doc("영상", 1, 3), encoding="utf-8")   # 영상 일: 영상.md V-1 · V-2 → 영상_이론.md V-3 → 영상_실습.md V-4
        (g / "영상_실습.md").write_text(doc("영상", 1, 4), encoding="utf-8")
        (tmp / "workspace/README.md").write_text("`workspace/강의제작/지침/덱.md`\n", encoding="utf-8")
        (tmp / "CLAUDE.md").write_text("`workspace/README.md` · `workspace/<날짜>/` · `작업/<날짜>_<제목>/` · `작업/촬영/`\n", encoding="utf-8")
        (tmp / "작업/촬영").mkdir(parents=True, exist_ok=True)
        for n in DOCS[3:]:
            (tmp / n).parent.mkdir(parents=True, exist_ok=True)
            (tmp / n).write_text("`작업/촬영/` · `workspace/README.md`\n", encoding="utf-8")
        (tmp / "AGENTS.md").write_text("[색인](workspace/README.md)\n", encoding="utf-8")
        (tmp / ".claude/skills/hyd-x/SKILL.md").write_text("`.claude/skills/hyd-x/SKILL.md`\n", encoding="utf-8")
        (tmp / "workspace/산출/대본").mkdir(parents=True, exist_ok=True)
        (tmp / "workspace/산출/대본/01.md").write_text("# 대본\n\n## [SLIDE 01] 여는 장\n첫 말이다.\n\n## [SLIDE 02] 두 번째 장\n택배 보관함처럼 맡겨 둔다.\n", encoding="utf-8")
        (tmp / "workspace/산출/덱.md").write_text("# 덱\n\n## SLIDE 01 — 여는 장\n- 메시지\n\n## SLIDE 02 — 둘째 / 장\n- 표\n", encoding="utf-8")
        (tmp / "workspace/산출/덱2.md").write_text("# 덱 2\n\n## SLIDE 01 — 다른 회차 여는 장\n- 메시지\n", encoding="utf-8")
        (g / "본보기.md").write_text("# 본보기\n\n`<대본>`은 `workspace/산출/대본/`, `<덱>`은 `workspace/산출/덱.md`, `<덱2>`는 `workspace/산출/덱2.md`이다.\n\n## 이론 대본\n\n"
                                    "| 무엇 | 정본 | 장 |\n|---|---|---|\n| 쉬운 설명 | `<대본>01.md` | `[SLIDE 02] 두 번째 장` — 2장 「택배 보관함처럼」 |\n"
                                    "| 번호 없는 줄 | `<대본>01.md` | 01~02 |\n\n## 덱\n\n| 무엇 | 장 |\n|---|---|\n| 여는 장 | `SLIDE 02 — 둘째 / 장` |\n| 다른 회차 | 2회차(`<덱2>`) `SLIDE 01 — 다른 회차 여는 장` |\n", encoding="utf-8")

    cases = []

    def check(name, change, expect, warn=None):
        """expect: 그 글이 든 오류가 있어야 한다(None이면 오류 0). warn: 오류는 0이고 그 글이 든 경고가 있어야 한다."""
        write_all()
        change()
        w = []
        e = run(tmp, warns=w)
        if warn:
            cases.append((name, not e and any(warn in x for x in w), (e or w)[:2]))
            return
        hit = [x for x in e if expect in x] if expect else e
        cases.append((name, bool(hit) if expect else not e, (hit or e)[:2]))

    def sub(rel, a, b):
        def f():
            p = tmp / rel
            t = p.read_text(encoding="utf-8")
            if a not in t:
                raise SystemExit(f"자가시험 준비: {rel}에 「{a}」 없음")
            p.write_text(t.replace(a, b, 1), encoding="utf-8")
        return f

    D = f"{GUIDES}/덱.md"
    check("바른 사본 통과", lambda: None, None)
    check("절 이름이 틀림", sub(D, "## 길", "## 작업 요령"), "절이 정확히")
    check("절이 하나 더", sub(D, "## 함정", "## 가치\n\n## 함정"), "절이 정확히")
    check("절 순서가 틀림", lambda: (g / "덱.md").write_text(doc("덱").replace("## 자료", "## 임시").replace("## 함정", "## 자료").replace("## 임시", "## 함정"), encoding="utf-8"), "절이 정확히")
    check("공통이 반드시로 시작하지 않음", sub(f"{GUIDES}/공통.md", "## 반드시", "## 목적\n\n## 반드시"), "`## 반드시`로 시작")
    check("규칙 번호 빈틈", sub(D, "2. **D-2. 덱 규칙 2**", "3. **D-3. 덱 규칙 2**"), "규칙 번호 3")
    check("규칙 번호 겹침", sub(D, "2. **D-2. 덱 규칙 2**", "1. **D-1. 덱 규칙 2**"), "규칙 번호 1")
    check("판정 없는 규칙", sub(D, "** — 판정: 본다 2", "**"), "규칙 꼴이")
    check("굵은 글씨 없는 규칙", sub(D, "**D-2. 덱 규칙 2**", "D-2. 덱 규칙 2"), "규칙 꼴이")
    check("굵게 안 ID가 빠짐", sub(D, "**D-2. 덱", "**덱"), "규칙 꼴이")
    check("굵게 안 ID가 목록 번호와 다름", sub(D, "**D-2. 덱", "**D-3. 덱"), "규칙 ID D-3")
    check("굵게 안 ID 글자가 문서와 다름", sub(D, "**D-2. 덱", "**S-2. 덱"), "규칙 ID S-2")
    check("세부 6줄은 경고", sub(D, "   세부", "   가\n   나\n   다\n   라\n   마\n   세부"), None, warn="세부 6줄")
    check("세부를 들여쓰지 않음", sub(D, "   세부", "세부"), "들여쓰지 않음")
    check("규칙 16개는 경고", lambda: (g / "가이드.md").write_text(doc("가이드", 16), encoding="utf-8"), None, warn="규칙 16개")
    check("일 문서 20,000자 넘음은 경고", sub(D, "## 함정\n- 한 줄", "## 함정\n- 한 줄\n" + "- 가나다라마\n" * 3000), None, warn="기준 20,000자")
    check("공통 9,000자 넘음은 경고", sub(f"{GUIDES}/공통.md", "   세부", ("   " + "가나다라마 " * 110 + "\n") * 14 + "   세부"), None, warn="기준 9,000자")
    check("한 줄 700자 넘음은 경고", sub(D, "- 한 줄", "- " + "가" * 700), None, warn="한 줄 702자")
    for w in ("가능하면", "적절히", "충분히", "필요 시"):
        check(f"판단을 맡기는 말 「{w}」은 막지 않음", sub(D, "- 한 줄", f"- {w} 본다"), None)
    check("옛 규칙 번호 S규-2", sub(D, "- 한 줄", "- S규-2를 본다"), "옛 번호 「S규-2」")
    check("옛 요령 번호 V요-3", sub(D, "- 한 줄", "- V요-3 그대로"), "옛 번호 「V요-3」")
    check("백틱 안 옛 번호", sub(D, "- 한 줄", "- 본다 `S-37`"), "백틱 안 옛 번호")
    check("없는 규칙 번호를 가리킴", sub(D, "- 한 줄", "- D-9를 본다"), "없는 규칙 D-9")
    check("없는 공통 규칙을 가리킴", sub(D, "- 한 줄", "- C-7을 본다"), "없는 규칙 C-7")
    check("끊긴 링크", sub(D, "[공통](공통.md)", "[공통](없음.md)"), "끊긴 링크 없음.md")
    check("백틱 안 링크 꼴은 보기 글", sub(D, "- 한 줄", "- `[열기](blob)` 꼴"), None)
    check("반드시 안 묶음 제목(### )은 통과 · 번호는 묶음을 건너 이어짐", sub(D, "2. **D-2.", "### 화면\n2. **D-2."), None)
    check("반드시 안 다른 소제목(#### )은 오류", sub(D, "2. **D-2.", "#### 이론\n2. **D-2."), "안 소제목")
    check("규칙 없는 묶음 제목은 오류", sub(D, "## 길", "### 빈 묶음\n\n## 길"), "묶음 「빈 묶음」 아래에 규칙이 없음")
    check("묶음 제목이 있어도 판정 대상 규칙은 같음", lambda: (sub(D, "1. **D-1.", "### 처음\n1. **D-1.")(), sub(D, "2. **D-2.", "### 둘째\n2. **D-2.")()), None)
    check("없는 백틱 경로", sub(D, "`workspace/README.md`", "`workspace/없는.md`"), "없는 경로 workspace/없는.md")
    check("CLAUDE.md의 끊긴 경로", sub("CLAUDE.md", "`workspace/README.md`", "`workspace/옛.md`"), "CLAUDE.md:1: 없는 경로")
    check("AGENTS.md의 끊긴 링크", sub("AGENTS.md", "(workspace/README.md)", "(workspace/옛.md)"), "AGENTS.md:1: 끊긴 링크")
    check("스킬의 끊긴 경로", sub(".claude/skills/hyd-x/SKILL.md", "SKILL.md`", "옛.md`"), "SKILL.md:1: 없는 경로")
    check("README의 끊긴 경로", sub("workspace/README.md", "덱.md", "옛덱.md"), "README.md:1: 없는 경로")
    check("남은일의 끊긴 작업/ 경로", sub(DOCS[3], "`작업/촬영/`", "`작업/2026-01-01_지운폴더/기록.md`"), "남은일.md:1: 없는 경로 작업/2026-01-01_지운폴더/기록.md")
    check("CLAUDE.md의 끊긴 작업/ 경로", sub("CLAUDE.md", "`작업/촬영/`", "`작업/_보관/없음/`"), "CLAUDE.md:1: 없는 경로 작업/_보관/없음/")
    for n in DOCS[4:]:
        check(f"{n}의 끊긴 경로", sub(n, "`workspace/README.md`", "`workspace/옛.md`"), f"{Path(n)}:1: 없는 경로 workspace/옛.md")
    check("남은일.md가 없음", lambda: (tmp / DOCS[3]).unlink(), "남은일.md: 문서 없음")
    check("작업/ 자리표시는 재지 않음", sub(DOCS[3], "`작업/촬영/`", "`작업/<날짜>_<제목>/기록.md` · `작업/2026-…/기록.md`"), None)
    write_all()
    shutil.rmtree(tmp / "작업")
    left = []
    e = run(tmp, left)
    cases.append(("작업/ 폴더가 없으면(클라우드) 작업/ 경로는 오류가 아니라 미검증으로 셈", not e and len(left) == len(DOCS) - 2, (e, left)))
    check("지침 하나가 없음", lambda: (g / "코딩랩.md").unlink(), "코딩랩.md: 문서 없음")
    check("나눈 영상 파일 하나가 없음", lambda: (g / "영상_실습.md").unlink(), "영상_실습.md: 문서 없음")
    check("나눈 영상 파일이 번호를 1부터 다시 셈", lambda: (g / "영상_이론.md").write_text(doc("영상", 1, 1), encoding="utf-8"), "규칙 번호 1 — 3")
    check("나눈 영상 파일 사이 번호 빈틈", lambda: (g / "영상_실습.md").write_text(doc("영상", 1, 5), encoding="utf-8"), "규칙 번호 5 — 4")
    check("다른 지침이 둘째 영상 파일의 규칙을 가리켜도 있는 규칙", sub(D, "- 한 줄", "- 영상 V-4를 본다"), None)
    check("영상 일에 없는 규칙을 가리킴", sub(D, "- 한 줄", "- 영상 V-5를 본다"), "없는 규칙 V-5")
    check("지침 규칙 문장의 사용자 원문 괄호는 경고", sub(D, "- 한 줄", "- 한 줄(사용자 2026-12-06 「원문」)"), None, warn="사용자 원문 괄호")
    check("CLAUDE.md의 사용자 원문 괄호도 경고", sub("CLAUDE.md", "`작업/촬영/`", "`작업/촬영/`(사용자 2026-12-06 「원문」)"), None, warn="CLAUDE.md:1: 날짜 달린 사용자 원문 괄호")
    check("나눈 영상 파일도 절이 넷", sub(f"{GUIDES}/영상_이론.md", "## 자료", "## 기타"), "영상_이론.md: 절이 정확히")
    B = f"{GUIDES}/본보기.md"
    check("본보기 장 제목이 다르면 오류", sub(B, "`[SLIDE 02] 두 번째 장`", "`[SLIDE 02] 옛 제목`"), "2장 제목이 「옛 제목」")
    check("본보기가 없는 장을 가리키면 오류", sub(B, "`[SLIDE 02] 두 번째 장`", "`[SLIDE 07] 두 번째 장`"), "7장이 정본")
    check("본보기의 장 번호가 밀려 글이 그 장에 없으면 오류", sub(B, "2장 「택배", "1장 「택배"), "1장에 「택배 보관함처럼」이 없음")
    check("본보기 덱 절은 <덱>의 장 제목과 견줌", sub(B, "`SLIDE 02 — 둘째 / 장`", "`SLIDE 02 — 셋째 장`"), "2장 제목이 「셋째 장」")
    check("본보기 덱 절의 다른 회차 줄은 그 줄의 <덱2>와 견줌(는 자리표시)", sub(B, "`SLIDE 01 — 다른 회차 여는 장`", "`SLIDE 01 — 여는 장`"), "1장 제목이 「여는 장」로 적혔는데 정본은 「다른 회차 여는 장」")
    check("본보기 줄에 정본 파일이 없으면 오류", sub(B, "| 쉬운 설명 | `<대본>01.md` |", "| 쉬운 설명 | 대본 |"), "정본 파일을 못 찾음")
    check("본보기가 없으면 오류", lambda: (g / "본보기.md").unlink(), "본보기.md: 문서 없음")
    write_all()
    ids = rule_ids(g, "덱")
    cases.append(("판정 대상 = 그 일 규칙 + 공통 규칙", ids == ["D-1", "D-2", "C-1", "C-2"], ids))
    (g / "덱.md").write_text(doc("덱").replace("1. **D-1.", "### 처음\n1. **D-1.").replace("2. **D-2.", "### 둘째\n2. **D-2."), encoding="utf-8")
    ids = rule_ids(g, "덱")
    cases.append(("묶음 제목이 있어도 판정 대상 = D-1 · D-2 + 공통", ids == ["D-1", "D-2", "C-1", "C-2"], ids))
    write_all()
    ids = rule_ids(g, "영상")
    cases.append(("영상 판정 대상 = 세 파일의 규칙 + 공통 규칙", ids == ["V-1", "V-2", "V-3", "V-4", "C-1", "C-2"], ids))
    ids = list(rule_texts(g, "영상", ("영상", "영상_실습")))
    cases.append(("파일을 고르면 그 파일 규칙 + 공통 규칙만", ids == ["V-1", "V-2", "V-4", "C-1", "C-2"], ids))
    rule2 = "2. **D-2. 덱 규칙 2** — 판정: 본다 2\n   세부 숫자 3 · 값은 `P-PMP-SEAL`처럼 · HM-8.1 · 필요 시간 10분\n"
    removed = "2. **D-2. (지움 — D-1로 합침)**\n"
    deck_gone = lambda text=removed: (g / "덱.md").write_text(doc("덱").replace(rule2, text), encoding="utf-8")
    check("지운 규칙 한 줄 꼴은 통과", deck_gone, None)
    check("지운 규칙 아래 세부 줄은 오류", lambda: deck_gone(removed + "   남은 세부\n"), "지운 규칙 D-2 아래에 세부 줄")
    check("지운 규칙의 ID가 번호와 다르면 오류", lambda: deck_gone(removed.replace("**D-2.", "**D-3.")), "지운 규칙 ID D-3")
    check("지운 규칙을 다른 지침이 가리키면 오류", lambda: (deck_gone(), sub(f"{GUIDES}/대본.md", "- 한 줄", "- 덱 D-2를 본다")()), "지운 규칙 D-2")
    write_all()
    deck_gone()
    ids = rule_ids(g, "덱")
    cases.append(("지운 규칙은 판정 대상에서 빠짐", ids == ["D-1", "C-1", "C-2"], ids))
    shutil.rmtree(tmp)
    for name, ok, detail in cases:
        print(f"{'통과' if ok else '실패'}: {name}" + ("" if ok else f" — {detail}"))
    bad = sum(not c[1] for c in cases)
    print(f"자가시험 {len(cases)}건 · 실패 {bad}")
    return bad == 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--자가시험"]:
        sys.exit(0 if selftest() else 1)
    if sys.argv[1:]:
        sys.exit(__doc__)
    left, warned = [], []
    found = run(ROOT, left, warned)
    if warned:
        print(f"경고 {len(warned)}(오류 아님 — 줄일 곳을 찾으라는 신호):\n  " + "\n  ".join(warned))
    if left:
        print(f"이 PC의 작업/ 자료가 없어 재지 못한 작업/ 경로 {len(left)}개(이 PC에서 다시 잰다):\n  " + "\n  ".join(left[:20]))
    print("\n".join(found + [f"오류 {len(found)}"]))
    sys.exit(1 if found else 0)
