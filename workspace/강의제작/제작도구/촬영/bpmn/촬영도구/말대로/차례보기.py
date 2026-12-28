"""포털이 그림을 읽어 「다음」으로 단계를 묻는 차례를 찍는다. 포털은 갈림에서 먼저 그은 화살표 쪽부터 묻는다 — 그리는 차례를 바꾸면 포털 편의 말도 바뀐다.
쓰는 법(저장소 루트): <py> 차례보기.py <그림.bpmn …>   학생이 받는 완성본은 산출물/통합반/실습/<회차>/완성본/, 포털의 bpmn_import가 읽는 그대로다."""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "compose.yaml").is_file())
sys.path[:0] = [str(ROOT / "it/process"), str(ROOT / "common")]
from procsvc import bpmn_import as B  # noqa: E402


def name(p, i):
    for k in ("starts", "tasks", "gateways", "boundaries", "nodes", "activities", "events"):
        for x in p.get(k) or []:
            if isinstance(x, dict) and x.get("id") == i:
                return (x.get("name") or "(이름 없음)").replace("\n", " ")
    return i


if __name__ == "__main__":
    if not sys.argv[1:]:
        sys.exit(__doc__)
    for f in sys.argv[1:]:
        p = B.parse_bpmn(Path(f).read_text(encoding="utf-8"))
        print(Path(f).name, "|", " → ".join(name(p, i) for i in p["order"]))
