"""검토 판정 틀을 내고, 채운 판정 파일이 닫혔는지(걸린 것이 다 처리됐고 못 본 것이 없고 본 범위가 적혔는지) 잰다. 내용 판정은 검토자 몫이다.
언제: 검토자에게 판정 틀을 줄 때(--틀), 조각을 닫고 완료 보고하기 전(--완료 — 고친 뒤 판정 바꾸기와 조각 판정 모으기는 hyd-task 3-4).
쓰는 법:
  <py> workspace/강의제작/제작도구/검사/인수검사.py --틀 <갈래> [--대상 "통합반 3회차 덱"] > <작업 폴더>/판정/<이름>.json
  <py> workspace/강의제작/제작도구/검사/인수검사.py --완료 <판정.json …> · --자가시험
갈래: 이론 영상 · 실습 영상 · 덱 · 대본 · 코딩랩 · 가이드 · 실라버스 · 배포. 틀의 「규칙」은 그 갈래에 걸리는 규칙만 싣는다
  (영상은 이론이면 영상.md + 영상_이론.md, 실습이면 영상.md + 영상_실습.md의 규칙, 그리고 늘 공통.md 규칙). 검토자는 규칙을 하나씩 대어 보지 않는다 —
  그 일의 목적과 받는 학생을 먼저 보고 실물을 읽은 뒤, 걸린 것만 근거와 함께 적는다.
판정 파일 칸:
  본 범위  {"장": "13~44", "큐": "C001~C120", "프레임": 0, "파일": "", "방법": "…"} — 다 봤다는 것은 본 장 · 큐 · 프레임 · 파일(코딩랩 · 가이드 · 실라버스는
           읽은 파일 · 단계 · 행)로 보인다(넷 중 하나 이상).
  걸린 것  [{"기준": "V-3 | 맨 위 기준 | 사용자 기준: <그 기준>", "무게": "가|나", "자리": "파일:줄", "내용": "…", "처리": "…"}]
           처리는 「고침: 파일:줄 — …」 · 「남김: 까닭」(무게 나만) · 「틀린 지적: 까닭」 가운데 하나. 비었거나 「미처리」면 닫히지 않는다.
  못 본 것 [{"무엇": "…", "까닭": "…"}] — 하나라도 있으면 닫히지 않는다(맡을 사람과 함께 공통 C-7대로 보고한다).
  규칙     틀이 낸 그대로 둔다. 기준판(규칙 글 해시)이 지금 지침과 다르면 실패가 아니라 경고다 — 바뀐 규칙에 비추어 걸린 것을 다시 볼지 정한다.
옛 꼴({"일", "판정": {규칙: {상태, 근거}}})도 그대로 읽는다: 불통과 · 미확인 · 빈 근거만 실패, 기준판 · 빠진 규칙 · 없어진 규칙은 경고.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

from 재편검사 import GUIDES, ROOT, rule_texts

KINDS = {   # 갈래 → (일 문서, 그 일에서 쓰는 파일들 — None이면 그 일 전부)
    "이론 영상": ("영상", ("영상", "영상_이론")),
    "실습 영상": ("영상", ("영상", "영상_실습")),
    "덱": ("덱", None), "대본": ("대본", None), "코딩랩": ("코딩랩", None),
    "가이드": ("가이드", None), "실라버스": ("실라버스", None), "배포": ("배포", None),
}
OLD_WORKS = ("실라버스", "덱", "대본", "영상", "코딩랩", "가이드", "배포")   # 옛 꼴 「일」 값
STATES = ("통과", "불통과", "해당 없음", "미확인")
WEIGHTS = ("가", "나")
DONE = ("고침:", "남김:", "틀린 지적:")
TOP = ("맨 위 기준", "사용자 기준")
SCOPE = ("장", "큐", "프레임", "파일")   # 본 범위: 다 봤다는 것을 보이는 칸


def rules_of(guide_dir, kind):
    """{규칙: (제목, 기준판)} — 그 갈래에 걸리는 규칙만."""
    work, stems = KINDS[kind]
    out = {}
    for i, text in rule_texts(guide_dir, work, stems).items():
        m = re.search(r"\*\*[A-Z]-\d+\. (.+?)\*\*", text)
        out[i] = (m[1] if m else text[:80], hashlib.sha256(text.encode("utf-8")).hexdigest()[:16])
    return out


def template(guide_dir, kind, target=""):
    if kind not in KINDS:
        raise ValueError(f"갈래 「{kind}」 — {' · '.join(KINDS)} 중 하나")
    rules = rules_of(guide_dir, kind)
    if not any(i[0] != "C" for i in rules):
        raise ValueError(f"{guide_dir / (KINDS[kind][0] + '.md')}: `## 반드시`에 번호 규칙이 없음")
    return {"갈래": kind, "대상": target,
            "본 범위": {k: "" for k in SCOPE + ("방법",)},
            "걸린 것": [], "못 본 것": [],
            "규칙": {i: {"제목": title, "기준판": version} for i, (title, version) in rules.items()}}


def filled(v):
    return (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0) or (isinstance(v, str) and v.strip() != "") or (isinstance(v, list) and len(v) > 0)


def check_new(guide_dir, path, data):
    """새 꼴. (문제, 경고)."""
    out, warn = [], []
    kind = data.get("갈래")
    if kind not in KINDS:
        return [f"{path}: 갈래 「{kind}」 — {' · '.join(KINDS)} 중 하나"], []
    now = rules_of(guide_dir, kind)
    scope = data.get("본 범위")
    if not isinstance(scope, dict) or not any(filled(scope.get(k)) for k in SCOPE):
        out.append(f"{path}: 본 범위가 비었음 — {' · '.join(SCOPE)} 가운데 하나 이상을 적는다")
    hits = data.get("걸린 것")
    if not isinstance(hits, list):
        out.append(f"{path}: 「걸린 것」은 목록이다(없으면 [])")
        hits = []
    for k, h in enumerate(hits, 1):
        at = f"{path}: 걸린 것 {k}"
        if not isinstance(h, dict):
            out.append(f"{at} — {{기준, 무게, 자리, 내용, 처리}} 꼴이 아님")
            continue
        basis = str(h.get("기준") or "").strip()
        rid = re.match(r"^[A-Z]-\d+$", basis)
        if not basis:
            out.append(f"{at}: 기준 없음(규칙 번호 · 맨 위 기준 · 사용자 기준)")
        elif rid and basis not in now:
            out.append(f"{at}: {basis}는 「{kind}」에 걸리는 지금 규칙이 아님")
        elif not rid and not basis.startswith(TOP):
            out.append(f"{at}: 기준 「{basis[:30]}」 — 규칙 번호(예: {next(iter(now))}) · 「맨 위 기준」 · 「사용자 기준: …」 가운데 하나")
        weight = h.get("무게")
        if weight not in WEIGHTS:
            out.append(f"{at}: 무게 「{weight}」 — 가 · 나")
        for field in ("자리", "내용"):
            if not filled(h.get(field)):
                out.append(f"{at}: {field} 없음")
        done = str(h.get("처리") or "").strip()
        if not done.startswith(DONE) or not done.split(":", 1)[1].strip():
            out.append(f"{at}: 처리 안 됨 — 「고침: 파일:줄」 · 「남김: 까닭」 · 「틀린 지적: 까닭」")
        elif done.startswith("남김:") and weight == "가":
            out.append(f"{at}: 무게 가는 남기지 않고 고친다(hyd-task 3-4)")
    unseen = data.get("못 본 것")
    if not isinstance(unseen, list):
        out.append(f"{path}: 「못 본 것」은 목록이다(없으면 [])")
    else:
        for k, u in enumerate(unseen, 1):
            what = u.get("무엇") if isinstance(u, dict) else u
            out.append(f"{path}: 못 본 것 {k} 「{str(what)[:40]}」 — 보거나 맡을 사람과 함께 보고한다")
    then = data.get("규칙") if isinstance(data.get("규칙"), dict) else {}
    changed = [i for i, row in then.items() if i in now and (row.get("기준판") if isinstance(row, dict) else None) != now[i][1]]
    if changed:
        warn.append(f"{path}: 틀을 낸 뒤 글이 바뀐 규칙 {' · '.join(changed)} — 걸린 것을 바뀐 글에 비추어 다시 볼지 정한다")
    added = [i for i in now if i not in then]
    if then and added:
        warn.append(f"{path}: 틀을 낸 뒤 생긴 규칙 {' · '.join(added)}")
    return out, warn


def check_old(guide_dir, path, data):
    """옛 꼴 {"일", "판정": {규칙: {기준판, 상태, 근거}}}. 내용 문제만 실패, 지침이 바뀐 데서 오는 차이는 경고."""
    out, warn = [], []
    work, rows = data.get("일"), data.get("판정")
    if work not in OLD_WORKS:
        return [f"{path}: 일 「{work}」 — {' · '.join(OLD_WORKS)} 중 하나"], []
    if not isinstance(rows, dict):
        return [f"{path}: 「판정」은 {{규칙: {{상태, 근거}}}}"], []
    want = {i: hashlib.sha256(t.encode("utf-8")).hexdigest()[:16] for i, t in rule_texts(guide_dir, work).items()}
    warn.append(f"{path}: 옛 꼴 판정 파일 — 읽기는 하지만 새 일은 --틀 <갈래>의 새 꼴로 적는다")
    gone = [i for i in rows if i not in want]
    if gone:
        warn.append(f"{path}: 지금 지침에 없는 규칙 {' · '.join(gone)}")
    missing = [i for i in want if i not in rows]
    if missing:
        warn.append(f"{path}: 판정하지 않은 지금 규칙 {' · '.join(missing)}")
    stale = [i for i, row in rows.items() if i in want and (row.get("기준판") if isinstance(row, dict) else None) != want[i]]
    if stale:
        warn.append(f"{path}: 판정한 뒤 글이 바뀐 규칙 {' · '.join(stale)}")
    for i, row in rows.items():
        state = row.get("상태") if isinstance(row, dict) else None
        if state not in STATES:
            out.append(f"{path}: {i} 상태 「{state}」 — {' · '.join(STATES)}")
        elif state in ("불통과", "미확인"):
            out.append(f"{path}: {i} {state}")
        evidence = row.get("근거") if isinstance(row, dict) else None
        if not isinstance(evidence, str) or not evidence.strip():
            out.append(f"{path}: {i} 근거 없음")
    return out, warn


def problems(guide_dir, path):
    """판정 파일 하나의 (문제, 경고). 문제가 빈 목록이면 닫힘."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        return [f"{path}: 판정 파일을 읽지 못함 — {e}"], []
    if isinstance(data, dict) and "갈래" in data:
        return check_new(guide_dir, path, data)
    if isinstance(data, dict) and "판정" in data and "일" in data:
        return check_old(guide_dir, path, data)
    return [f"{path}: 인수검사 판정 파일 꼴이 아님(「갈래」 또는 옛 꼴 「일」 · 「판정」이 없음) — --틀로 만든 파일을 준다"], []


def selftest():
    tmp = Path(tempfile.mkdtemp())
    g = tmp / "지침"
    g.mkdir()
    (g / "공통.md").write_text("# 공통\n\n## 반드시\n1. **C-1. 공** — 판정: 본다\n2. **C-2. 통** — 판정: 본다\n", encoding="utf-8")
    (g / "덱.md").write_text("# 덱\n\n## 반드시\n1. **D-1. 덱** — 판정: 본다\n   세부\n2. **D-2. 둘** — 판정: 본다\n3. **D-3. (지움 — D-2로 합침)**\n\n## 길\n1. 만든다\n", encoding="utf-8")
    (g / "대본.md").write_text("# 대본\n\n## 반드시\n\n## 길\n1. 쓴다\n", encoding="utf-8")
    (g / "영상.md").write_text("# 영상\n\n## 반드시\n1. **V-1. 공용** — 판정: 본다\n", encoding="utf-8")
    (g / "영상_이론.md").write_text("# 영상 이론\n\n## 반드시\n2. **V-2. 이론만** — 판정: 본다\n", encoding="utf-8")
    (g / "영상_실습.md").write_text("# 영상 실습\n\n## 반드시\n3. **V-3. 실습만** — 판정: 본다\n", encoding="utf-8")
    cases = []
    t = template(g, "덱", "통합반 3회차 덱")
    cases.append(("틀 = 그 일 규칙 + 공통 규칙, 지운 규칙 자리는 빠짐", list(t["규칙"]) == ["D-1", "D-2", "C-1", "C-2"], list(t["규칙"])))
    lab = list(template(g, "실습 영상")["규칙"])
    cases.append(("실습 영상 틀에 이론 영상 규칙이 없음", lab == ["V-1", "V-3", "C-1", "C-2"], lab))
    theory = list(template(g, "이론 영상")["규칙"])
    cases.append(("이론 영상 틀에 실습 영상 규칙이 없음", theory == ["V-1", "V-2", "C-1", "C-2"], theory))
    for name, args in (("없는 갈래", ("코딩 랩",)), ("갈래 없이 영상", ("영상",)), ("규칙이 없는 일 문서", ("대본",))):
        try:
            template(g, *args)
            cases.append((f"틀: {name} → 실패", False, "통과함"))
        except ValueError as e:
            cases.append((f"틀: {name} → 실패", True, e))

    def run(data):
        p = tmp / "판정.json"
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return problems(g, p)

    def judged(change=None, base=None):
        d = json.loads(json.dumps(base or t))
        d["본 범위"].update({"장": "1~12", "방법": "렌더와 원고를 이어 읽음"})
        d["걸린 것"] = [{"기준": "D-2", "무게": "가", "자리": "덱.md:40", "내용": "답이 둘", "처리": "고침: 덱.md:40 — 하나로"},
                      {"기준": "사용자 기준: 노베이스 학생이 한 번에 알아듣나", "무게": "나", "자리": "덱.md:55", "내용": "낱말이 어렵다", "처리": "남김: 녹화 뒤라 남은일로"}]
        if change:
            change(d)
        return run(d)

    ok, warn = judged()
    cases.append(("다 처리한 판정은 닫힘", ok == [] and warn == [], (ok, warn)))
    ok, _ = judged(lambda d: d.update({"걸린 것": []}))
    cases.append(("걸린 것이 없고 본 범위가 있으면 닫힘", ok == [], ok))
    for name, change, expect in (
        ("본 범위가 빔", lambda d: d.update({"본 범위": {"장": "", "큐": "", "프레임": 0, "파일": "", "방법": "다 봄"}}), "본 범위가 비었음"),
        ("처리 안 된 걸린 것", lambda d: d["걸린 것"][0].update({"처리": "미처리"}), "걸린 것 1: 처리 안 됨"),
        ("「고침:」 뒤가 빔", lambda d: d["걸린 것"][0].update({"처리": "고침: "}), "걸린 것 1: 처리 안 됨"),
        ("무게 가를 남김", lambda d: d["걸린 것"][0].update({"처리": "남김: 귀찮음"}), "무게 가는 남기지 않고"),
        ("모르는 무게", lambda d: d["걸린 것"][1].update({"무게": "다"}), "무게 「다」"),
        ("자리 없는 걸린 것", lambda d: d["걸린 것"][0].update({"자리": " "}), "걸린 것 1: 자리 없음"),
        ("그 갈래에 없는 규칙", lambda d: d["걸린 것"][0].update({"기준": "V-3"}), "V-3는 「덱」에 걸리는 지금 규칙이 아님"),
        ("지운 규칙을 기준으로", lambda d: d["걸린 것"][0].update({"기준": "D-3"}), "D-3는 「덱」"),
        ("기준이 아무 말", lambda d: d["걸린 것"][0].update({"기준": "느낌상"}), "기준 「느낌상」"),
        ("못 본 것이 남음", lambda d: d["못 본 것"].append({"무엇": "사용자 청취", "까닭": "사용자 몫"}), "못 본 것 1 「사용자 청취」"),
        ("갈래 오타", lambda d: d.update({"갈래": "덱스"}), "갈래 「덱스」"),
    ):
        got, _ = judged(change)
        cases.append((f"완료: {name} → 실패", any(expect in x for x in got), got[:2]))
    deck = g / "덱.md"
    deck.write_text(deck.read_text(encoding="utf-8").replace("D-2. 둘", "D-2. 바뀐 둘"), encoding="utf-8")
    ok, warn = judged()
    cases.append(("규칙 글이 바뀌면 실패가 아니라 경고", ok == [] and any("D-2" in w and "바뀐 규칙" in w for w in warn), (ok, warn)))
    # 옛 꼴
    old = {"일": "덱", "대상": "옛", "판정": {i: {"기준판": "0" * 16, "상태": "통과", "근거": "a.md:1 — 맞음"} for i in ("D-1", "D-2", "C-1", "D-9")}}
    ok, warn = run(old)
    cases.append(("옛 꼴: 기준판 · 빠진 규칙 · 없어진 규칙은 경고만", ok == [] and any("C-2" in w for w in warn) and any("D-9" in w for w in warn) and any("글이 바뀐" in w for w in warn), (ok, warn)))
    old["판정"]["D-1"].update({"상태": "미확인"})
    ok, _ = run(old)
    cases.append(("옛 꼴: 미확인은 실패", any("D-1 미확인" in x for x in ok), ok))
    old["판정"]["D-1"].update({"상태": "통과", "근거": ""})
    ok, _ = run(old)
    cases.append(("옛 꼴: 빈 근거는 실패", any("D-1 근거 없음" in x for x in ok), ok))
    ok, _ = run({"고칠목록": [], "기록만": []})
    cases.append(("인수검사 꼴이 아닌 파일은 멈추지 않고 문제 하나", len(ok) == 1 and "꼴이 아님" in ok[0], ok))
    (tmp / "깨짐.json").write_text("{", encoding="utf-8")
    ok, _ = problems(g, tmp / "깨짐.json")
    cases.append(("깨진 JSON은 멈추지 않고 문제 하나", len(ok) == 1 and "읽지 못함" in ok[0], ok))
    shutil.rmtree(tmp)
    for name, passed, detail in cases:
        print(f"{'통과' if passed else '실패'}: {name}" + ("" if passed else f" — {detail}"))
    bad = sum(not c[1] for c in cases)
    print(f"자가시험 {len(cases)}건 · 실패 {bad}")
    return bad == 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--틀", dest="kind", metavar="갈래")
    ap.add_argument("--대상", default="")
    ap.add_argument("--완료", dest="done", nargs="+", metavar="판정.json")
    ap.add_argument("--자가시험", dest="selftest", action="store_true")
    a = ap.parse_args()
    guide_dir = ROOT / GUIDES
    if a.selftest:
        return 0 if selftest() else 1
    if a.kind:
        try:
            print(json.dumps(template(guide_dir, a.kind, a.대상), ensure_ascii=False, indent=1))
        except ValueError as e:
            sys.exit(str(e))
        return 0
    if a.done:
        found, warned = [], []
        for p in a.done:
            f, w = problems(guide_dir, p)
            found += f
            warned += w
        if warned:
            print(f"경고 {len(warned)}(실패 아님):\n  " + "\n  ".join(warned))
        print("\n".join(found + [f"인수검사: 판정 파일 {len(a.done)}개 · 문제 {len(found)}"]))
        return 1 if found else 0
    ap.error("--틀 <갈래> · --완료 <판정.json …> · --자가시험 중 하나")


if __name__ == "__main__":
    sys.exit(main())
