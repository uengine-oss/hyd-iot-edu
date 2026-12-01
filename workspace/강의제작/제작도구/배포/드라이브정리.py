"""학생 배포용 드라이브 정리판을 만든다: 반/회차마다 1 이론 교재 · 2 실습 자료(배포 B-4).
언제: 회차의 교재 PPTX와 실습 ZIP을 클래스룸에 처음 올리거나 바꿀 때(배포 B-4). 만든 폴더를 사용자가 드라이브 「피지컬 AI 사관학교」에 통째로 올린다.
명령: <py> workspace/강의제작/제작도구/배포/드라이브정리.py <원본 폴더> <출력 폴더> [--회차 01 02 …]
  원본 폴더 꼴: <원본>/<실전반|통합반>/<NN회차>/<파일> (파일 이름은 아래 분류표를 따른다)
분류: 「이론 교재 · NN회차.pptx」 → 1 이론 교재(두 반 · 온라인 · 현장 수업이 같이 쓰는 한 벌이라 반 이름과 수업 방식을 붙이지 않는다 — 공통 C-4)
      「완성본」이 든 ZIP → 2 실습 자료의 「완성본 · …」
      「실습」으로 시작하는 ZIP(코딩 랩) · HTML(도구 실습의 한 파일 가이드) → 2 실습 자료
      `<랩 폴더>.zip`(영어 소문자 · 숫자 · 줄표, 끝이 `-lab`) → 2 실습 자료에 그 이름 그대로(배포 B-4의 예외 — 영상이 그 이름으로 받아 푼다)
      앞에 붙은 「NN 」 번호는 뗀다(그 번호가 정리판의 차례다). 분류되지 않는 파일이 하나라도 있으면 아무것도 만들지 않고 멈춘다.
"""
import re
import shutil
import sys
from pathlib import Path

GROUPS = ("1 이론 교재", "2 실습 자료")
THEORY = re.compile(r"이론 교재 · \d\d회차\.pptx")
LAB_ZIP = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*-lab\.zip")


def classify(name):
    n = re.sub(r"^\d\d ", "", name)
    if THEORY.fullmatch(n):
        return GROUPS[0], n
    if "완성본" in n and n.endswith(".zip"):
        return GROUPS[1], "완성본 · " + n.replace(" 완성본", "")
    if n.startswith("실습") and n.endswith((".zip", ".html")):
        return GROUPS[1], n
    if LAB_ZIP.fullmatch(n):
        return GROUPS[1], n
    return None


def plan(src, sessions):
    out, bad = [], []
    for d in sorted(src.glob("*/*회차")):
        if sessions and d.name[:2] not in sessions:
            continue
        items = {g: [] for g in GROUPS}
        for p in sorted(x for x in d.iterdir() if x.is_file()):
            c = classify(p.name)
            if c is None:
                bad.append(p)
            else:
                items[c[0]].append((p, c[1]))
        out.append((d.parent.name, d.name, items))
    return out, bad


def build(src, dst, sessions):
    todo, bad = plan(src, sessions)
    if bad:
        sys.exit("분류 못 한 파일(이름을 고치거나 분류표를 늘린다 — 이론 교재는 「NN 이론 교재 · NN회차.pptx」 한 이름이다, 배포 B-4):\n" + "\n".join(f"  {p}" for p in bad))
    if not todo:
        sys.exit(f"{src}에 <반>/<NN회차>/ 폴더가 없다")
    for course, sess, items in todo:
        names = [n for files in items.values() for _, n in files]
        dup = sorted({n for n in names if names.count(n) > 1})
        if dup:
            sys.exit(f"{course} {sess}: 정리판에서 이름이 겹친다(원본 이름을 고친다) — {dup}")
    for course, sess, items in todo:
        base = dst / course / sess
        if base.exists():
            shutil.rmtree(base)
        for g, files in items.items():
            if files:
                (base / g).mkdir(parents=True)
                for p, n in files:
                    shutil.copy2(p, base / g / n)
        print(f"== {course} {sess}  파일 {sum(len(f) for f in items.values())}개")
        for g, files in items.items():
            for p, n in files:
                print(f"   {g} | {n} · {p.stat().st_size / 1e6:.1f}MB")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    sess = a[a.index("--회차") + 1:] if "--회차" in a else []
    build(Path(a[0]), Path(a[1]), sess)
