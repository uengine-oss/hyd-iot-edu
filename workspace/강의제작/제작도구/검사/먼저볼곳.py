"""규칙이 막으려는 말이 숨었을 법한 줄을 「먼저 읽을 곳」으로 찍는다. 판정하지 않는다 — 걸린 줄도 읽어 보면 괜찮을 수 있고, 안 걸린 줄에도 문제가 있을 수 있다.
언제: 결과물(대본 · 자막 · 덱 화면 글 · 가이드)을 처음부터 읽기 전에, 어디를 더 눈여겨볼지 고를 때. 걸린 줄 수를 0으로 만드는 것이 목표가 아니다.
명령: <py> workspace/강의제작/제작도구/검사/먼저볼곳.py <종류> <파일 …> · --자가시험
종류마다 막으려는 것(낱말 목록은 바탕 판 3394a6b78 지침의 grep 목록을 그대로 옮겼다):
- 흔적(교재기준 5): 학생이 보는 글에 제작 흔적 · 꼬리표 · 운영하는 말이 남는 것.
- 영상말(「강사말」): 강사가 학생 앞에서 하는 말 대신 「영상」 · 장 번호 · 식별자 · 날짜를 읽어 주는 말.
- 도구실습(「영상」 · 「강사말」 「도구 실습」): 도구 실습 영상이 코딩 랩 화면으로 넘어가거나 다음 실습을 예고하는 것.
- 실습대본(「강사말」 「실습 대본」): 과정에 없는 수업을 전제하거나, 앞 시간을 문장으로 되짚거나, 가이드를 가리키는 말.
- 원리(교재기준 8): 이론이 현업의 원리 대신 우리 실습 시스템의 구성 · 구현을 정답이나 예로 드는 것.
출력: 첫 줄은 「후보일 뿐, 고칠지는 읽고 정한다」, 그 아래 `파일:줄 · 걸린 낱말 · 줄 앞부분`. 종료 코드는 늘 0이다(파일이 없거나 종류가 틀리면 2).
"""
import re
import sys
import tempfile
from pathlib import Path

KINDS = {
    "흔적": r"교육용|강의용|수업용|예시|줄인 값|가정\)|실제와 다르|표준과는 다르|시뮬레이션으로|앞 실습|앞 이론|방금 실습|랩 그래프|산출물|기록 번호"
            r"|가른다|시작본|캐시|재생|저장된 응답|추출 결과|잠금|해제|강사 코드|랩 모델에서|앞 단계의|교대 실습에서|준비된 시나리오|대조만|눈으로만"
            r"|로컬 실습은|예고한다|이전 단계 완성|제작 참고용|낭독하지 않음|선택 실습|선행|사전 수업|사전 교육|를 통해|에 있어서|을 가지",
    "영상말": r"영상|[A-Z]{2,}-|[0-9]+(장|쪽)|[0-9]+월 [0-9]+일",
    "도구실습": r"VS Code|README|output|START|다음 실습|결과 폴더",
    "실습대본": r"선행|사전 (수업|교육)|SCADA 교육|실습 시스템|자, 그럼|지난 시간|앞 시간|가이드|정답 보기",
    "원리": r"HYD는|HYD의|우리 시스템|이 시스템은|이 설비에서는|connect-ingest|cmd-gateway|detector",
}
HEAD = "후보일 뿐, 고칠지는 읽고 정한다"


def spots(kind, path):
    """[(줄 번호, 걸린 낱말들, 줄)]."""
    pat = re.compile(KINDS[kind])
    out = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        words = list(dict.fromkeys(m.group(0) for m in pat.finditer(line)))
        if words:
            out.append((n, words, line.strip()))
    return out


def selftest():
    sample = {"흔적": "이 값은 교육용으로 줄였어요.", "영상말": "다음 12장에서 이어집니다.", "도구실습": "이제 VS Code를 열어 봅니다.",
              "실습대본": "지난 시간에 본 것처럼 갑니다.", "원리": "우리 시스템은 이렇게 짰습니다."}
    plain = "센서 값이 문턱을 넘으면 사람이 판단합니다."
    tmp = Path(tempfile.mkdtemp())
    cases = []
    for kind, line in sample.items():
        f = tmp / f"{kind}.md"
        f.write_text(f"{plain}\n{line}\n", encoding="utf-8")
        got = spots(kind, f)
        cases.append((f"{kind}: 낱말 든 줄만 잡음", [n for n, _, _ in got] == [2], got))
    f = tmp / "평범.md"
    f.write_text(plain + "\n", encoding="utf-8")
    quiet = {k: spots(k, f) for k in KINDS}
    cases.append(("평범한 줄은 어느 종류에서도 안 잡힘", not any(quiet.values()), quiet))
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    for name, ok, detail in cases:
        print(f"{'통과' if ok else '실패'}: {name}" + ("" if ok else f" — {detail}"))
    bad = sum(not c[1] for c in cases)
    print(f"자가시험 {len(cases)}건 · 실패 {bad}")
    return bad == 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if args == ["--자가시험"]:
        return 0 if selftest() else 1
    if len(args) < 2 or args[0] not in KINDS:
        print(f"종류는 {' · '.join(KINDS)} 중 하나, 그 뒤에 파일을 하나 이상 준다.\n{__doc__}", file=sys.stderr)
        return 2
    missing = [a for a in args[1:] if not Path(a).is_file()]
    if missing:
        print("파일이 없다: " + " · ".join(missing), file=sys.stderr)
        return 2
    print(HEAD)
    total = 0
    for path in args[1:]:
        for n, words, line in spots(args[0], path):
            total += 1
            print(f"{path}:{n} · {' · '.join(words)} · {line[:100]}")
    print(f"먼저 읽을 곳 {total}줄({args[0]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
