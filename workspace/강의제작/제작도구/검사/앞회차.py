"""같은 반의 앞 회차들을 이어받을 맥락만 찍고(--검사면 원고에서 이름 후보를 찾고), 읽기만 한다.
언제: 덱 · 대본 · 영상 · 코딩랩 · 가이드 일을 시작할 때(첫 조각 전 이름표) · 조각을 검토하거나 이름을 바꾼 뒤 · 대본의 음성을 사기 전 — 앞 회차 덱을 통째로 읽지 않는다.
명령: <py> workspace/강의제작/제작도구/검사/앞회차.py <통합반|실전반> <NN>
      <py> workspace/강의제작/제작도구/검사/앞회차.py <통합반|실전반> <NN> --검사 <덱.md · 이론 · 실습 대본 · START.md · AGENTS.md · 가이드 원고 · 가이드 HTML …>
      <py> workspace/강의제작/제작도구/검사/앞회차.py --자가시험
찍는 것: ① 사실표 「같은 말 · 같은 값」 장부에서 이 회차보다 앞에 처음 푼 이름과 모든 회차의 이름(쓰는 말 · 처음 푼 자리 · 쓰지 않을 말)
② 1~(NN-1)회차마다 실라버스 행(학생이 실제로 마친 활동)과 덱의 용어 정리 장 요소 ③ 바로 앞 회차의 학습목표 장 · 복습 장 화면 내용.
--검사: 장부의 「쓰지 않을 말」과, 앞 회차가 이미 정의한 이름을 다시 정의하는 꼴(「X은 …이다」 · 「X이란」 · 「X =」 · 굵게 쓴 **X** · 용어 정리 표의 「| X |」)을
파일:줄 후보로 내고, 사실표 「소리로 헷갈리는 말」 표의 말은 귀로 듣는 줄에서만 찾아 큐 · 장과 함께 낸다 — 이론 대본은 `강의영상.py`가 읽는 낭독 줄,
실습 대본은 `# 촬영 본문 끝` 앞 「큐」 · 「발화」 표의 발화 칸이고, 덱 · 가이드 · 랩 글에는 이 표를 쓰지 않는다. 줄 글은 걸린 자리 앞뒤만 보인다.
HTML은 style · script를 빼고 화면 글만 읽는다(<b> · <strong>은 굵게, 문단 · 항목 · 칸 끝은 조각 경계).
판정은 사람이 그 줄을 읽어 한다 — 후보 수와 상관없이 종료 0, 파일이 없거나 장부 · 대본 표를 못 읽으면 종료 2.
두 반은 같은 11회차이고 이론 덱은 두 반 · 온라인 · 현장 수업이 같이 쓰는 한 벌이라, 실전반도 같은 번호의 통합반 덱 원고를 읽고 학생이 마친 활동만 실전반 실라버스 시트에서 읽는다.
"""
import argparse
import html
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parents[2]
LEDGER = ROOT / "workspace/강의제작/지침/사실표/통합반_01일차_기술사실표.md"
COURSES = ("통합반", "실전반")
SLIDE = re.compile(r"^## SLIDE (\d+) — (.*)$")
TERMS = "핵심 개념과 주요 용어 정리"
QUOTED = re.compile(r"「([^」]+)」")
FIRST = re.compile(r"통합 (\d+)회차")
DEFINES = r"(?:은|는|이란|란|이라는 것은|=)\s"
ENDS = re.compile(r"(?:이다|입니다|이에요|예요|뜻한다|뜻합니다|말한다|말합니다|가리킨다|가리킵니다)")
HIDDEN = re.compile(r"<(style|script)\b.*?</\1\s*>", re.S | re.I)
BOLD = re.compile(r"</?(?:b|strong)\s*>", re.I)
BREAK = re.compile(r"<br\s*/?>|</(?:p|li|h\d|td|th|tr|dt|dd|summary|div|pre|section|blockquote)\s*>", re.I)
TAG = re.compile(r"<[^>]*>")
LEDGER_HEAD = ("대상", "쓰는 말", "처음 푼 자리", "쓰지 않을 말")
SOUND_HEAD = ("쓰지 않을 말(소리)", "그렇게 들리는 말", "대신 쓰는 말", "후보에서 빼는 꼴", "처음 찾은 자리")
GROUP = re.compile(r"〔([^〕]*)〕")
JOSA = "은|는|이|가|을|를|의|에|도|만|씩|과|와|로|으로|부터|까지|마다|처럼|보다|이나|나|이랑|랑|하고|엔|인|이에요|예요|이죠|죠|입니다|이고|이라|라"
SCRIPT_SLIDE = re.compile(r"^## \[SLIDE ([0-9~]+)\]")
SCRIPT_END = "# 촬영 본문 끝"


def fail(msg):
    print(msg, file=sys.stderr)
    raise SystemExit(2)


def pieces(path):
    """[(줄 번호, 읽을 글)] — 원고는 줄 그대로, HTML은 화면 글만(줄 번호는 HTML 파일의 줄)."""
    text = Path(path).read_text(encoding="utf-8-sig")
    if Path(path).suffix.lower() not in (".html", ".htm"):
        return list(enumerate(text.splitlines(), 1))
    text = HIDDEN.sub(lambda m: "\n" * m[0].count("\n"), text)
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for part in BREAK.split(BOLD.sub("**", line)):
            part = html.unescape(TAG.sub("", part)).strip()
            if part:
                out.append((i, part))
    return out


def excerpt(line, at, width=120):
    """걸린 자리(at)가 보이도록 앞 30자부터 width자."""
    start = max(0, at - 30)
    return ("…" if start else "") + line[start:start + width].strip()


def slides(p):
    """[(번호, 제목, 화면 내용 줄들)] — `### 화면 구성` 앞까지만."""
    out, cur, keep = [], None, False
    for line in p.read_text(encoding="utf-8").splitlines():
        m = SLIDE.match(line)
        if m:
            cur = [int(m[1]), m[2].strip(), [line]]
            out.append(cur)
            keep = True
        elif cur is not None:
            if line.startswith("### 화면 구성"):
                keep = False
            elif keep:
                cur[2].append(line)
    return out


def table(path, need):
    """「같은 말 · 같은 값」 절에서 머리에 need 칸이 다 있는 표 하나의 행들(머리 칸 → 값). 그 절에는 장부 · 회차를 넘는 비유 · 소리 표가 함께 있어
    표마다 머리로 가른다 — 머리를 보지 않으면 비유 표의 「받는 자리」 칸이 쓰지 않을 말로 읽힌다."""
    m = re.search(r"^## 같은 말.*?$(.*?)^## ", path.read_text(encoding="utf-8"), re.S | re.M)
    if not m:
        fail(f"{path}: 「## 같은 말 · 같은 값」 절을 찾지 못함")
    blocks, cur = [], None
    for line in m[1].splitlines():
        if not line.startswith("|"):
            cur = None
        elif not set(line) <= set("|-: "):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cur is None:
                cur = (cells, [])
                blocks.append(cur)
            else:
                cur[1].append(cells)
    found = [(head, rows) for head, rows in blocks if all(h in head for h in need)]
    if len(found) != 1:
        fail(f"{path}: 「같은 말 · 같은 값」 절에서 머리에 {need} 칸이 다 있는 표가 하나여야 한다 — {len(found)}개")
    head, rows = found[0]
    return [dict(zip(head, cells)) for cells in rows]


def ledger(path=LEDGER):
    """장부 행: [{대상, 쓰는 말, 처음, 회차(None = 모든 회차), 이름들, 금지}] — 「같은 말」 절의 장부 표에서."""
    rows = []
    for row in table(path, LEDGER_HEAD):
        first = FIRST.search(row["처음 푼 자리"])
        names = [re.sub(r"\(.*?\)$", "", q).strip() for q in QUOTED.findall(row["쓰는 말"])]
        rows.append({"대상": row["대상"], "쓰는 말": row["쓰는 말"], "처음": row["처음 푼 자리"],
                     "회차": int(first[1]) if first else None,
                     "이름들": [n for n in names if n], "금지": QUOTED.findall(row["쓰지 않을 말"])})
    return rows


def form(text):
    """소리 표의 꼴 하나 → 정규식. 〔가 · 나〕는 그 가운데 하나이고, 띄어쓰기는 소리에 없으니 낱자 사이 어디든 있어도 없어도 된다.
    앞은 다른 낱말의 끝(「같이 줄」 · 「12번」)이 아니어야 하고, 뒤는 다른 낱말로 이어지지(「이 장비」 · 「부품 표기」 · 「이번 주문」) 않고 끝나거나 조사가 붙어야 한다."""
    bits = []
    for i, part in enumerate(GROUP.split(text)):
        if i % 2:
            alts = [a.replace(" ", "") for a in part.split("·")]
            if not all(alts):
                raise ValueError(f"꼴 「{text}」의 〔 〕 안에 빈 낱말이 있다")
            bits.append("(?:" + "|".join(r"\s*".join(map(re.escape, a)) for a in alts) + ")")
        else:
            bits += [re.escape(c) for c in part if not c.isspace()]
    if not bits:
        raise ValueError("빈 꼴 「」")
    return re.compile(r"(?<![가-힣A-Za-z0-9])" + r"\s*".join(bits) + rf"(?=[^가-힣]|$|{JOSA})")


def sounds(path=LEDGER):
    """소리 표 행: [{꼴: [정규식], 들림, 빼기: [정규식]}] — 「소리로 헷갈리는 말」 표에서."""
    out = []
    for row in table(path, SOUND_HEAD):
        said = QUOTED.findall(row["쓰지 않을 말(소리)"])
        if not said:
            fail(f"{path}: 소리 표 행에 「」로 적은 쓰지 않을 말이 없다 — {row['쓰지 않을 말(소리)']}")
        try:
            out.append({"꼴": [form(s) for s in said], "들림": row["그렇게 들리는 말"],
                        "빼기": [form(s) for s in QUOTED.findall(row["후보에서 빼는 꼴"])]})
        except ValueError as e:
            fail(f"{path}: 소리 표 — {e}")
    return out


def spoken(path):
    """(대본 종류, [(줄 번호, 장 · 큐, 낭독 글)]) — 학생이 귀로 듣는 줄만. 대본이 아니면(덱 · 가이드 · 랩 글) (None, []).
    이론 대본(`## [SLIDE NN]`이 있는 원고)은 `강의영상.py` slides_text가 읽는 줄이다: 그 구획부터 다음 `#` · `##` 제목까지, `>` · `---` · 표 줄을 빼고 `**`를 지운다.
    실습 대본은 `# 촬영 본문 끝` 앞에서 머리에 「큐」 · 「발화」 칸이 있는 표의 발화 칸이다(조작 칸 · 제작 확인용은 듣지 않는다)."""
    if Path(path).suffix.lower() != ".md":
        return None, []
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    out, where = [], None
    if any(SCRIPT_SLIDE.match(line) for line in lines):
        for i, line in enumerate(lines, 1):
            m = SCRIPT_SLIDE.match(line)
            if m or re.match(r"#{1,2} ", line):
                where = f"SLIDE {m[1]}" if m else None
            elif where and line.strip() and not re.match(r">|\||---\s*$", line):
                out.append((i, where, line.replace("**", "")))
        return "이론 대본", out
    head, found = None, False
    for i, line in enumerate(lines, 1):
        if line.startswith(SCRIPT_END):
            break
        if not line.startswith("|"):
            head = None
        elif not set(line.strip()) <= set("|-: "):
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]   # `\|`는 칸 안의 글자다(조작 칸이 짚는 터미널 글)
            if head is None:
                head = cells
                found = found or ("큐" in head and "발화" in head)
            elif "큐" in head and "발화" in head:
                if len(cells) != len(head):
                    fail(f"{path}:{i}: 큐 표 줄의 칸이 {len(cells)}개 — 머리는 {len(head)}칸")
                out.append((i, cells[head.index("큐")], cells[head.index("발화")]))
    return ("실습 대본", out) if found else (None, [])


def listen(files, sound):
    """([(파일, 줄, 「소리」, 무엇, 줄 글)], {대본 종류: 파일 수}, 읽은 낭독 줄 수) — 소리 표의 말을 낭독 줄에서만 찾는다.
    걸린 자리를 같은 줄의 「후보에서 빼는 꼴」이 감싸면(「이번에는」의 「이번」) 숫자로 들릴 말이 아니라 뺀다."""
    out, kinds, read = [], {}, 0
    for f in files:
        kind, said = spoken(f)
        kinds[kind] = kinds.get(kind, 0) + 1
        read += len(said)
        for i, where, text in said:
            for row in sound:
                skip = [m.span() for rx in row["빼기"] for m in rx.finditer(text)]
                for rx in row["꼴"]:
                    for m in rx.finditer(text):
                        if not any(a <= m.start() and m.end() <= b for a, b in skip):
                            out.append((f, i, "소리", f"{where} 「{m[0]}」 → {row['들림']}", excerpt(text, m.start())))
    return out, kinds, read


def check(files, rows, base):
    """[(파일, 줄, 종류, 말, 줄 글)] — 쓰지 않을 말, 그리고 base 회차보다 앞에 정의한 이름의 다시 정의 꼴."""
    banned = [(w, r["대상"]) for r in rows for w in r["금지"]]
    prior = [(n, r) for r in rows if r["회차"] and r["회차"] < base for n in r["이름들"]]
    redefine = [(n, r, re.compile(rf"\*\*{re.escape(n)}\*\*\(|(?<![가-힣]){re.escape(n)}(?:\([^)]*\))?\s*{DEFINES}"),
                 re.compile(rf"^\s*\d+\.\s*(?:\*\*)?{re.escape(n)}(\([A-Za-z][^)]*\))?(?:\*\*)?\s*\|")) for n, r in prior]
    out = []
    for f in files:
        title = ""   # 덱 원고면 지금 장 제목 — 이름으로 시작하는 표 줄은 용어 정리 장이거나 영문 이름을 함께 실은 줄만 다시 정의로 본다
        for i, line in pieces(f):
            m = SLIDE.match(line)
            if m:
                title = m[2].strip()
            for w, what in banned:
                if w in line:
                    out.append((f, i, "쓰지 않을 말", f"「{w}」({what})", excerpt(line, line.index(w))))
            for n, r, rx, row in redefine:
                hit = rx.search(line)
                cell = row.search(line)
                if (hit and (hit[0].startswith("**") or ENDS.search(line[hit.end():]))) or (
                        cell and (title == TERMS or cell[1] or re.search(r"\|\s*[A-Z][A-Za-z ·]+\s*$", line))):
                    out.append((f, i, "다시 정의", f"「{n}」({r['처음']})", excerpt(line, hit.start() if hit else 0)))
    return out


def context(course, n):
    from openpyxl import load_workbook
    from 실라버스행 import XLSX, sessions
    mode = "온라인"
    if not XLSX.is_file():
        sys.exit(f"{XLSX}: 정본 실라버스가 없어 앞 회차의 활동을 확인할 수 없다")
    wb = load_workbook(XLSX, read_only=True, data_only=True)
    try:
        names = [name for name in wb.sheetnames if name.startswith(f"{course} {mode}")]
        if len(names) != 1:
            sys.exit(f"{XLSX.name}: {course} {mode} 시트를 하나로 확인할 수 없다")
        table = sessions(wb[names[0]])
    finally:
        wb.close()
    if not table.get(n):
        sys.exit(f"{course} {mode} {n:02d}회차: 실라버스에 이 회차가 없다")
    base = n
    print(f"# 과정 용어 장부 — 통합 {base}회차보다 앞에 처음 푼 이름과 모든 회차의 이름(사실표 「같은 말 · 같은 값」)")
    for r in ledger():
        if r["회차"] is None or r["회차"] < base:
            ban = " · ".join(f"「{w}」" for w in r["금지"]) or "—"
            print(f"- {r['쓰는 말']} | {r['처음']} | 쓰지 않을 말 {ban}")
    if n == 1:
        print(f"\n{course} {mode} 01회차: 첫 회차로 앞 회차가 없다")
        return
    for prev in range(1, n):
        rows = table.get(prev) or []
        print(f"\n# {course} {mode} {prev:02d}회차 — 학생이 마친 활동")
        if not rows:
            print("실라버스 행 미확인")
            continue
        for kind, title, *_ in rows:
            print(f"- [{kind}] {title}")
        if not any(row[0].startswith("이론") for row in rows):
            print("이론 행이 없는 회차다. 위 활동의 가이드 · 실습 결과에서 학생이 어떤 상태를 넘기는지 확인한다.")
            continue
        day = f"{prev:02d}"
        p = TOOLS / "온라인/decks/integrated" / f"day{day}/통합반_{day}일차.md"
        if not p.is_file():
            print(f"{p.relative_to(ROOT).as_posix()}: 이론 행이 있으나 덱 원고가 없다 — 그 회차의 덱 · 실습 인계를 확인할 때까지 미확인")
            continue
        all_ = slides(p)
        goal = [s for s in all_ if s[1] == "학습목표"]
        terms = [s for s in all_ if s[1] == TERMS]
        if len(goal) != 1 or len(terms) != 1:
            print(f"{p.relative_to(ROOT).as_posix()}: 학습목표 {len(goal)}장 · 용어 정리 {len(terms)}장 — 각 1장이어야 뽑는다(미확인)")
            continue
        print(f"원고 {p.relative_to(ROOT).as_posix()} · 용어 정리 SLIDE {terms[0][0]:02d}")
        print("\n".join(l for l in terms[0][2] if re.match(r"^\s+\d+\. ", l)))
        if prev != n - 1:
            continue
        i = all_.index(terms[0])
        if i == 0 or all_[i - 1][0] <= goal[0][0]:
            print("용어 정리 직전의 복습 자리를 확인할 수 없다(미확인)")
            continue
        print("\n## 바로 앞 회차의 학습목표 장과 복습 장(회차 끝 틀의 용어 정리 직전 장) — 제목과 실제 화면에서 내용을 확인한다")
        for _, _, body in (goal[0], all_[i - 1]):
            print("\n".join(body).rstrip() + "\n")


def selftest():
    """임시 장부 · 원고로 쓰지 않을 말 · 다시 정의 꼴 · 소리로 헷갈리는 말을 잡고, 받아 쓴 줄과 귀로 듣지 않는 줄은 놓아두는지 본다."""
    import contextlib
    import io
    import tempfile
    cases = []
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        led = d / "사실표.md"
        main_table = ("| 대상 | 쓰는 말 | 처음 푼 자리 | 쓰지 않을 말 | 맞추는 법 |\n|---|---|---|---|---|\n"
                      "| 경계 | 「임계치(Threshold)」 | 통합 1회차 37장 | 「임계값」 | — |\n"
                      "| 질문 | 「역량 질문(Competency Question)」 | 통합 2회차 38장 | 「처음 질문」 | — |\n"
                      "| 결정 | 「추천안」 | 모든 회차 | 「조치 카드」 | — |\n\n"
                      "### 회차를 넘는 비유\n\n| 개념 | 장면 | 푼 자리 | 받는 자리 · 막을 오해 |\n|---|---|---|---|\n"
                      "| 운전 모드 | 엘리베이터 점검 모드 | 통합 3회차 14장 | 「스위치」 낱말은 겹쳐 쓰지 않는다 |\n\n")
        sound_table = ("### 소리로 헷갈리는 말 — 낭독에만\n\n설명\n\n"
                       "| 쓰지 않을 말(소리) | 그렇게 들리는 말 | 대신 쓰는 말 | 후보에서 빼는 꼴 | 처음 찾은 자리 |\n|---|---|---|---|---|\n"
                       "| 「이 〔층 · 번 · 단계 · 장〕」 | 「2〔층 · 번 · 단계 · 장〕」 | 다시 말한다 | 「이번〔에 · 시간 · 주〕」 | 통합 2회차 06-1 |\n"
                       "| 「2번」 | 「이번」 | 「두 번째 질문」 | — | 통합 2회차 07 |\n"
                       "| 「부품 표」 | 「품번 표」 | 「예비품 표」 | — | 통합 2회차 06-2 |\n\n")
        led.write_text("# 표\n\n## 같은 말 · 같은 값 — 모든 교재 공통\n\n설명\n\n" + main_table + sound_table + "## 0. 다음\n", encoding="utf-8")
        rows = ledger(led)
        cases.append(("장부는 장부 표 세 행만 읽는다(비유 · 소리 표의 말은 쓰지 않을 말이 아니다)",
                      [r["회차"] for r in rows] == [1, 2, None] and rows[0]["이름들"] == ["임계치"]
                      and not {"스위치", "부품 표", "이 〔층 · 번 · 단계 · 장〕"} & {w for r in rows for w in r["금지"]}, rows))
        deck = d / "덱.md"
        deck.write_text("\n".join([
            "- 메시지: 임계값을 넘으면 경보가 뜬다.",                          # 1 쓰지 않을 말
            "- 노트: · 임계치는 판정을 가르는 경계값이다 / [다음] 비교",          # 2 다시 정의(1회차 이름)
            "- 메시지: **역량 질문**(Competency Question)은 설계의 출발점이다.",  # 3 다시 정의(굵게 + 영문)
            "- 노트: · 임계치를 넘은 값으로 원인을 가린다",                      # 4 받아 씀 — 후보 아님
            "- 메시지: 앞에서 정한 역량 질문에 답하는 쿼리를 쓴다.",              # 5 받아 씀 — 후보 아님
            "- 노트: · 조치 카드가 곧 추천안",                                  # 6 쓰지 않을 말(모든 회차)
            "- 노트: · 임계치(Threshold) = 경계값이에요",                        # 7 다시 정의(= 꼴)
            "  2. 임계치 | 55 ℃ | 본문 표의 한 줄",                              # 8 용어 정리 장 밖의 표 줄 — 후보 아님
            "- 메시지: 값을 **역량 질문**으로 묶는다.",                          # 9 영문 괄호 없는 굵게는 강조 — 후보 아님
            "  3. 임계치 | 판정을 가르는 경계값 | Threshold",                     # 10 영문 이름을 함께 실은 표 줄 — 다시 정의
            "## SLIDE 70 — 핵심 개념과 주요 용어 정리",                # 11
            "  1. 역량 질문 | Competency Question / 온톨로지가 답할 질문",        # 12 용어 정리 장의 표 줄 — 다시 정의
            "- 노트: · 이 층에 설비를 둔다",                                     # 13 덱 글은 소리 표로 보지 않는다 — 후보 아님
        ]) + "\n", encoding="utf-8")
        got = {(i, kind) for _, i, kind, *_ in check([deck], rows, 3)}
        want = {(1, "쓰지 않을 말"), (2, "다시 정의"), (3, "다시 정의"), (6, "쓰지 않을 말"), (7, "다시 정의"), (10, "다시 정의"), (12, "다시 정의")}
        cases.append(("깨뜨린 줄은 모두 잡고 받아 쓴 줄은 놓아둔다", got == want, sorted(got ^ want)))
        early = {(i, kind) for _, i, kind, *_ in check([deck], rows, 2)}
        cases.append(("2회차 기준이면 2회차 이름(역량 질문)의 정의는 후보가 아니다", (3, "다시 정의") not in early and (2, "다시 정의") in early, sorted(early)))
        lab = d / "START.md"   # 실습 쪽 원고: BOM 붙은 START.md와 실습 대본 표 줄
        lab.write_text("﻿# 목표\n"
                       "앞에서 만든 조치 카드를 받아 엽니다.\n"                            # 2 쓰지 않을 말
                       "| 임계치는 판정을 가르는 경계값입니다. | 표를 짚는다 |\n"             # 3 다시 정의(대본 표의 발화 칸)
                       "| 임계치를 넘은 행을 고릅니다. | 클릭 |\n", encoding="utf-8")       # 4 받아 씀 — 후보 아님
        got = {(i, kind) for _, i, kind, *_ in check([lab], rows, 3)}
        want = {(2, "쓰지 않을 말"), (3, "다시 정의")}
        cases.append(("START.md · 실습 대본 표 줄을 읽는다", got == want, sorted(got ^ want)))
        page = d / "guide.html"   # 한 줄에 여러 문단이 붙은 가이드 HTML
        page.write_text('<!doctype html><style>.x::after{content:"임계값"}</style><main><p>머리 '
                        + "가" * 300 + '</p><p><b>역량 질문</b>(Competency Question)은 출발점입니다.</p>'
                        '<p>앞에서 정한 역량 질문으로 엽니다. 임계치는 이 절에서 쓰지 않습니다.</p></main>\n'
                        '<li>값이 &lt;55&gt;이면 임계&#xAC12;입니다</li>\n'
                        '<script>const s = "조치 카드";</script>\n', encoding="utf-8")
        found = check([page], rows, 3)
        got = {(i, kind) for _, i, kind, *_ in found}
        want = {(1, "다시 정의"), (2, "쓰지 않을 말")}
        shown = all(w in line for *_, what, line in found for w in re.findall(r"「([^」]+)」", what)[:1])
        cases.append(("HTML은 화면 글만 읽고 style · script는 놓아둔다", got == want, sorted(got ^ want)))
        cases.append(("긴 줄도 걸린 낱말이 보이게 잘라 보인다", shown, found))

        sound = sounds(led)
        talk = d / "01_이론_층.md"   # 이론 대본: 낭독 줄만 듣는다
        talk.write_text("\n".join([
            "# 대본 제목",                                                       # 1
            "## 촬영 전 안내 — 낭독하지 않음",                                  # 2
            "이 층에 설비가 있다는 안내.",                                        # 3 첫 SLIDE 앞 — 아님
            "# [이론] 쌓기 · 10분",                                               # 4
            "## [SLIDE 03] 층 쌓기",                                              # 5
            "> [핵심]",                                                           # 6
            "설비와 센서가 이 층에 들어가요.",                                     # 7 소리 「이 층」
            "> 이 층 상자를 짚는다",                                              # 8 제작 표시 — 아님
            "| 이 층 | 표 줄 |",                                                   # 9 표 줄 — 아님
            "이번에는 2번은 HYD-02예요.",                                         # 10 소리 「2번」만(「이번에는」은 빼는 꼴이 감싼다)
            "이번 질문은 셋이고, 같이 장을 넘기면 이 장비가 12번에 있어요.",      # 11 소리 「이번」만(같이 · 장비 · 12번은 다른 낱말)
            "**부품표**를 열어 품번 표기와 견줘요.",                                # 12 소리 「부품표」(붙여 써도 같은 소리)
            "---",                                                                # 13
            "## [SLIDE 04~05] 실습",                                              # 14
            "이번 시간에는 이 단계에서 끝내요. 이번 주문은 셋이에요.",             # 15 소리 「이 단계」 · 「이번」(「이번 주문」은 빼는 꼴 「이번 주」가 아니다)
            "# 촬영 본문 끝",                                                      # 16
            "## 제작 확인용 — 낭독하지 않음",                                     # 17
            "이 층에 대한 메모",                                                   # 18 아님
        ]) + "\n", encoding="utf-8")
        cue = d / "06_실습_층.md"   # 실습 대본: 발화 칸만 듣는다
        cue.write_text("\n".join([
            "# [실습] 제목",                                                       # 1
            "## 1. 여는 말",                                                       # 2
            "| 큐 | 발화 | 조작·결과 확인 — 비낭독 |",                            # 3
            "|---|---|---|",                                                       # 4
            "| wv0101 | 맨 아래에 먼저 깔아요. 2번은 HYD-02예요. | 「이 층」 상자에 띠 |",   # 5 소리 「2번」 — 조작 칸의 「이 층」은 아님
            "| wv0102 | " + "가" * 200 + " 이 층에 들어가요. | 터미널 「HYD-04 \\| 65 \\| 상한」 띠 |",   # 6 소리 「이 층」 — 긴 칸도 걸린 자리를 보이고, 조작 칸의 `\|`에 멈추지 않는다
            "",                                                                     # 7
            "| 이 층 | 큐 · 발화 머리가 아닌 표 |",                                 # 8 아님
            "# 촬영 본문 끝",                                                       # 9
            "| 큐 | 발화 | 조작 |",                                                 # 10
            "|---|---|---|",                                                       # 11
            "| wv9901 | 이 층에 | 끝 아래는 듣지 않는다 |",                        # 12 아님
        ]) + "\n", encoding="utf-8")
        heard, kinds, _ = listen([talk, cue, deck, lab, page], sound)
        got = {(Path(f).name, i, where.split(" 「")[0], re.search(r"「([^」]+)」", where)[1]) for f, i, _, where, _ in heard}
        want = {(talk.name, 7, "SLIDE 03", "이 층"), (talk.name, 10, "SLIDE 03", "2번"), (talk.name, 11, "SLIDE 03", "이번"),
                (talk.name, 12, "SLIDE 03", "부품표"), (talk.name, 15, "SLIDE 04~05", "이 단계"), (talk.name, 15, "SLIDE 04~05", "이번"),
                (cue.name, 5, "wv0101", "2번"), (cue.name, 6, "wv0102", "이 층")}
        cases.append(("소리: 낭독 줄 · 발화 칸에서만 잡고 빼는 꼴 · 다른 낱말 · 덱 · 가이드 · 랩 글은 놓아둔다", got == want, sorted(got ^ want)))
        cases.append(("소리: 대본 종류를 가려 센다", kinds == {"이론 대본": 1, "실습 대본": 1, None: 3}, kinds))
        cases.append(("소리: 긴 칸도 걸린 말이 보이게 잘라 보인다", all("이 층" in line for f, i, *_, line in heard if i == 6), heard))
        broken = d / "07_실습_칸.md"
        broken.write_text("| 큐 | 발화 | 조작 |\n|---|---|---|\n| wv0101 | 이 층에 |\n# 촬영 본문 끝\n", encoding="utf-8")
        bare = d / "소리표없음.md"
        bare.write_text("# 표\n\n## 같은 말 · 같은 값\n\n" + main_table + "## 0. 다음\n", encoding="utf-8")
        for name, run in (("칸이 모자란 큐 표 줄", lambda: listen([broken], sound)), ("소리 표가 없는 장부", lambda: sounds(bare))):
            code = None
            with contextlib.redirect_stderr(io.StringIO()):
                try:
                    run()
                except SystemExit as e:
                    code = e.code
            cases.append((f"소리: {name} — 종료 2로 멈춘다", code == 2, code))
    for name, ok, detail in cases:
        print(f"{'통과' if ok else '실패'}: {name}" + ("" if ok else f" — {detail}"))
    bad = sum(not c[1] for c in cases)
    print(f"자가시험 {len(cases)}건 · 실패 {bad}")
    return bad == 0


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if argv[1:] == ["--자가시험"]:
        return 0 if selftest() else 1
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("과정", choices=COURSES)
    ap.add_argument("회차", type=int)
    ap.add_argument("--검사", nargs="+", metavar="파일")
    args = ap.parse_args(argv[1:])
    if args.검사:
        missing = [f for f in args.검사 if not Path(f).is_file()]
        if missing:
            print(f"파일 없음: {' · '.join(missing)}", file=sys.stderr)
            return 2
        base = args.회차
        heard, kinds, read = listen(args.검사, sounds())
        found = sorted(check(args.검사, ledger(), base) + heard, key=lambda r: (args.검사.index(r[0]), r[1]))
        for f, i, kind, what, line in found:
            print(f"{f}:{i}: {kind} {what} — {line}")
        print(f"앞회차 --검사: 통합 {base}회차 기준 · 파일 {len(args.검사)}개 · 후보 {len(found)}(줄을 읽어 가른다)")
        print(f"소리(낭독에만): 이론 대본 {kinds.get('이론 대본', 0)}개 · 실습 대본 {kinds.get('실습 대본', 0)}개의 낭독 {read}줄에서 후보 {len(heard)}"
              f" · 낭독이 없는 파일 {kinds.get(None, 0)}개는 소리 표로 보지 않음")
        return 0
    context(args.과정, args.회차)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
