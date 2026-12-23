"""강조 계획의 「찾을 글」을 렌더 PDF에서 찾아 영상 좌표(1920×1080)로 바꾸고, 문장 · 낱말 · 끝문장이 그 장 대본에 그대로 있는지 본다.
언제: 덱마다 강조 계획을 쓸 때 — 글 위치 찾기 · 대본 대조를 다시 만들지 않으려고 쓴다. 뒤이어 강조미리보기.py로 그려 본다.
명령: <py> workspace/강의제작/제작도구/기존제작/tools/video/강조좌표.py <렌더.pdf> <대본 폴더> <계획.json> --출력 <결과.json> [--위 104]
      <py> workspace/강의제작/제작도구/기존제작/tools/video/강조좌표.py --검사 <한 편의 대본.md> <강조_영상이름.json>
      <py> workspace/강의제작/제작도구/기존제작/tools/video/강조좌표.py --다시붙이기 <한 편의 대본.md> <강조_영상이름.json>   # 대본 문장을 고친 뒤

- 계획: {"표시": [{"장": 5, "문장": "…", "낱말": "…", "끝문장": "…"(없어도 됨), "찾을글": "화면 글" | ["글 하나", "글 둘"] | [["글", 1]], "대상": "…", "모양": "띠"(없으면 동그라미)}]}
  찾을글을 여럿 주면 합친 상자, ["글", 1]은 그 장에서 그 글의 둘째 자리. 찾을글 대신 "그림": [x, y, rx, ry]는 장의 큰 그림 안 좌표(그림 폭 1200 기준).
- 결과: 표시마다 모양에 맞는 칸(「상자」 또는 「중심」 · 「반지름」). 좌표는 어림이다 — 최종 확인은 미리보기 · 영상 프레임으로 한다.
  네모는 찾은 글을 품는 칸(PPTX 그림 도형 「…:<이름>.svg」의 원본 SVG에서 테두리 있는 사각형이나 글이 꽉 찬 테두리 없는 색칸, 또는 장에 바로 그린 색 도형 — 실습 설명 장의 가운데 문장 칸)이 있으면 그 칸 테두리 바로 바깥을 두른다.
  색칸은 높이가 글 높이의 세 배 안일 때만 칸으로 친다 — 큰 카드 안의 작은 회색 칸(「나눈다」 · 「뽑는다」)을 짚으려던 네모가 바깥 카드 전체를 두른 일이 있었고(통합4 17장), 그림 뒤의 큰 배경 판까지 칸으로 치면 판 위의 글이 판 전체로 번지기 때문이다.
  같은 무리의 칸은 그림 생성기가 같은 크기로 그리므로 네모도 같은 크기가 된다(글 둘레를 두르면 글 길이마다 크기가 달랐다 — 사용자 2026-12-02 「일관성도없음」).
  칸 밖의 글(제목 아래 문장 · 표의 줄)은 글 둘레를 두른다.
- --다시붙이기: 고친 문장에 달린 표시의 앵커(문장 · 끝문장)를 같은 장의 가장 닮은 새 문장(닮음 0.6 이상, 낱말이 한 번 있음)으로, 닮은 문장이 없으면
  (윤문 모델이 통째로 다시 쓴 판) 앞 표시 뒤에서 낱말이 한 번 든 첫 문장으로 옮겨 설정을 고쳐 쓴다(규칙은 reanchor 머리말). 낱말로 옮긴 표시는 따로 찍는다.
  옮기지 못한 표시는 목록으로 내고 종료 1 — 사람이 그 표시만 고른다. 좌표 · 모양 · 낱말은 건드리지 않는다.
- 문장 나누기는 강의영상.py cuts 그대로라 자막 문장과 같다. --위: 제목 띠로 보고 뺄 PDF 위 여백(점). 못 찾은 것은 전부 좌표와 함께 찍고 결과를 쓰지 않는다.
"""
import argparse, functools, json, re, sys, warnings
from pathlib import Path

warnings.filterwarnings("ignore")

sys.dont_write_bytecode = True
_argv, sys.argv = sys.argv, sys.argv[:1]
import 쉼옮기기 as breath  # noqa: E402
sys.argv = _argv
tool = breath.tool


def blocks(folder):
    out = {}
    for f in sorted(Path(folder).glob("*.md")):
        for first, last, text in tool.slides_text(f):
            for n in range(first, last + 1):
                out[n] = (f.name, breath.sentences(text))
    return out


def lines_of(page, top):
    """장의 글을 줄로 묶는다(글꼴이 섞인 코드 줄도 한 줄). 제목 · 메시지 띠는 뺀다."""
    ws = [w for w in page.get_text("words") if w[1] > top]
    ws.sort(key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    rows = []
    for w in ws:
        cy = (w[1] + w[3]) / 2
        if rows and abs(rows[-1][0] - cy) < 4:
            rows[-1][1].append(w)
        else:
            rows.append([cy, [w]])
    for r in rows:
        r[1].sort(key=lambda w: w[0])
    return [r[1] for r in rows]


def hits(page, q, top):
    want = q.replace(" ", "").replace(" ", "")
    out = []
    for row in lines_of(page, top):
        text, spans = "", []
        for w in row:
            s = w[4].replace(" ", "")
            spans.append((len(text), len(text) + len(s), w))
            text += s
        at = text.find(want)
        while at >= 0:
            end = at + len(want)
            used = [w for a, b, w in spans if a < end and b > at]
            out.append((min(w[0] for w in used), min(w[1] for w in used), max(w[2] for w in used), max(w[3] for w in used)))
            at = text.find(want, end)
    return out


def rect_of(page, q, top, where):
    """찾을글 → PDF 좌표 상자. 찾지 못하면 ValueError."""
    rs = []
    for one in ([q] if isinstance(q, str) else q):
        text, nth = (one, 0) if isinstance(one, str) else one
        hs = hits(page, text, top)
        if len(hs) <= nth:
            raise ValueError(f"{where}: 화면에서 「{text}」을 {nth + 1}번째로 못 찾음(찾은 수 {len(hs)})")
        rs.append(hs[nth])
    return min(r[0] for r in rs), min(r[1] for r in rs), max(r[2] for r in rs), max(r[3] for r in rs), len(rs)


def circle(x0, y0, x1, y1, n, k):
    """글의 네 귀퉁이가 동그라미 안에 들게 잡는다."""
    w, h = (x1 - x0) * k / 2, (y1 - y0) * k / 2
    ry = h + (9 if n == 1 else 12)
    rx = max(min(w / (1 - (h / ry) ** 2) ** 0.5, w + 40), w + 12)
    return [round((x0 + x1) * k / 2), round((y0 + y1) * k / 2)], [round(rx), round(ry)]


CARD_PAD = 3   # 칸 테두리 바깥 여유(px) — 테두리 선 위가 아니라 바로 바깥을 두른다(통합3 작업자가 손으로 맞춘 네모와 같은 값)


NO_FILL = {"", "none", "#fff", "#ffffff", "white", "transparent"}


def _칸(el):
    """그림 조각 하나가 사각형이면 (x, y, 폭, 높이). 4회차부터의 덱은 둥근 칸을 rect가 아니라 path(직선 넷 · 모서리 호 넷 — 새꼴.py)로 그린다."""
    if el.tag.endswith("rect"):
        return tuple(float(el.get(a, "0")) for a in ("x", "y", "width", "height"))
    d = el.get("d", "") if el.tag.endswith("path") else ""
    if re.sub(r"[^A-Za-z]", "", d) != "MLALALALAZ": return None
    xs, ys = zip(*([float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", part)][-2:] for part in re.findall(r"[MLA][^MLAZ]*", d)))
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def svg_cards(svg, place):
    """덱 그림 SVG의 사각형(카드 · 칸)을 (영상 좌표 상자, 테두리 있음) 목록으로 낸다. place = 그 그림이 장에 놓인 자리(영상 좌표 x0, y0, x1, y1).
    테두리 있는 사각형과 테두리 없이 색만 칠한 사각형을 낸다. 돌린 사각형(아이콘 조각)과 작은 사각형은 뺀다. 같은 무리의 칸은 생성기가 같은 크기로 그리므로, 여기에 붙인 네모도 같은 크기가 된다."""
    import xml.etree.ElementTree as ET
    root = ET.parse(svg).getroot()
    vb = [float(v) for v in re.split(r"[ ,]+", root.get("viewBox", "").strip())] if root.get("viewBox") else [0, 0, float(root.get("width")), float(root.get("height"))]
    sx, sy = (place[2] - place[0]) / vb[2], (place[3] - place[1]) / vb[3]
    out = []

    def walk(el, tx, ty, s):
        t = el.get("transform", "")
        if "rotate" in t or "matrix" in t or "skew" in t: return
        m = re.search(r"translate\(\s*([-\d.]+)[ ,]*([-\d.]*)\s*\)", t)
        if m: tx, ty = tx + s * float(m[1]), ty + s * float(m[2] or 0)
        m = re.search(r"scale\(\s*([-\d.]+)", t)
        if m: s *= float(m[1])
        if 칸 := _칸(el):
            stroked = el.get("stroke", "none") != "none" and float(el.get("stroke-width", "1") or 0) > 0
            filled = el.get("fill", "").strip().lower() not in NO_FILL
            x, y, w, h = 칸
            if (stroked or filled) and w * s >= 40 and h * s >= 24:
                x0, y0 = place[0] + (tx + s * (x - vb[0])) * sx, place[1] + (ty + s * (y - vb[1])) * sy
                out.append(((x0, y0, x0 + w * s * sx, y0 + h * s * sy), stroked))
        for c in el: walk(c, tx, ty, s)

    walk(root, 0.0, 0.0, 1.0)
    return out


def deck_cards(scripts):
    """장 번호 → 그 장의 칸 (상자, 테두리 있음) 목록(영상 좌표). 그림 칸은 PPTX의 「…:<이름>.svg」 그림 도형의 원본(그 회차 덱 원고의 figures/)에서,
    장에 바로 그린 칸은 색을 칠한 자동 도형(실습 설명 장의 가운데 문장 칸 · 표의 줄 바탕)에서 낸다."""
    from pptx import Presentation
    from pptx.enum.dml import MSO_FILL
    folder = Path(scripts).resolve()
    nn = re.fullmatch(r"(\d\d)회차", folder.parent.name)
    pptx = tool.deck_of(next(folder.glob("*.md")))
    figs = folder.parents[4] / "제작도구" / "온라인" / "decks" / "integrated" / f"day{nn[1]}" / "figures" if nn else None
    prs = Presentation(pptx); k = 1920 / prs.slide_width; out = {}
    for n, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            name = sh.name.split(":", 1)[-1]
            box = (sh.left * k, sh.top * k, (sh.left + sh.width) * k, (sh.top + sh.height) * k)
            if sh.shape_type == 13 and name.endswith(".svg") and figs and (figs / name).exists():
                out.setdefault(n, []).extend(svg_cards(figs / name, box))
            elif sh.shape_type == 1 and sh.fill.type == MSO_FILL.SOLID and box[2] - box[0] >= 40 and box[3] - box[1] >= 24:
                out.setdefault(n, []).append((box, sh.line.fill.type == MSO_FILL.SOLID))
    return out


FILL_FIT = 3   # 테두리 없는 색칸은 높이가 글 높이의 이 배 안일 때만 칸으로 친다(그림 뒤 배경 판은 뺀다)


def snap_card(cards, box, slack=4):
    """글 상자를 품는 가장 작은 칸(영상 좌표, CARD_PAD만큼 바깥). 없으면 None."""
    hit = [c for c, stroked in cards if c[0] - slack <= box[0] and c[1] - slack <= box[1] and c[2] + slack >= box[2] and c[3] + slack >= box[3]
           and (stroked or c[3] - c[1] <= FILL_FIT * (box[3] - box[1]))]
    if not hit: return None
    c = min(hit, key=lambda c: (c[2] - c[0]) * (c[3] - c[1]))
    return [round(c[0]) - CARD_PAD, round(c[1]) - CARD_PAD, round(c[2]) + CARD_PAD, round(c[3]) + CARD_PAD]


@functools.lru_cache(maxsize=None)
def _큰그림(doc, n):
    """n째 장의 큰 그림 자리(없으면 None) — 표시마다 다시 찾으면 한 편에 몇 분이 걸린다."""
    rect = None
    for im in doc[n].get_images(full=True):
        rs = doc[n].get_image_rects(im[0])
        if rs and rs[0].width > 400:
            rect = rs[0]
    return rect


def figure(page, x, y, rx, ry, k, where):
    rect = _큰그림(page.parent, page.number)
    if rect is None:
        raise ValueError(f"{where}: 장에 폭 400점 넘는 그림이 없다")
    s = rect.width / 1200
    return [round((rect.x0 + x * s) * k), round((rect.y0 + y * s) * k)], [round(rx * s * k), round(ry * s * k)]


def check_config(script, config):
    """영상 없이 확정 설정의 앵커가 이 편의 자막에서 한 곳으로 정해지는지 본다."""
    from 강조표시 import shape_problem

    script = script.resolve()
    if script.parent.name != "대본" or script.parents[2].name != "이론":
        sys.exit(f"{script}: <과정>/이론/<회차>/대본/ 아래의 정본을 준다")
    expected = f"강조_{script.parents[3].name}_{script.parents[1].name}_{script.stem}.json"
    if config.name != expected:
        sys.exit(f"{script.name}: 대응하는 설정 이름은 {expected}이다")
    cfg = json.loads(config.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or not isinstance(cfg.get("표시"), list):
        sys.exit(f"{config}: 표시 목록이 없다")
    blocks = {first: (last, breath.sentences(text)) for first, last, text in tool.slides_text(script)}
    # 묶음 구획(간지 + 설명 장)의 설명 장은 둘째 문장부터 보이므로, 그 장의 강조는 둘째 문장부터 잇는다(영상 V-11)
    for first, (last, sentences) in list(blocks.items()):
        if last != first:
            blocks[last] = (last, sentences[1:])
    errors = []
    for i, mark in enumerate(cfg["표시"], 1):
        if not isinstance(mark, dict):
            errors.append(f"표시 {i}: 설정은 장과 앵커가 있는 객체여야 한다")
            continue
        n = mark.get("장")
        where = f"표시 {i} · {n}장"
        problem = shape_problem(mark)
        if problem:
            errors.append(f"{where}: {problem}")
        if "파일" in mark and mark["파일"] != script.name:
            errors.append(f"{where}: 대본 파일이 다르다")
        if type(n) is not int or n not in blocks:
            errors.append(f"{where}: 이 편의 대본에 그 장이 없다")
            continue
        last, sentences = blocks[n]
        start, word, end = mark.get("문장"), mark.get("낱말"), mark.get("끝문장")
        if not isinstance(start, str) or not start.strip() or sentences.count(start) != 1:
            errors.append(f"{where}: 시작 문장은 이 장에서 한 번 나와야 한다 — {start}")
            continue
        if (not isinstance(word, str) or not word.strip()
                or start.find(word) < 0 or start.find(word) != start.rfind(word)):
            errors.append(f"{where}: 낱말은 시작 문장에서 한 곳을 가리켜야 한다 — {word}")
        if end and (sentences.count(end) != 1 or sentences.index(end) <= sentences.index(start)):
            errors.append(f"{where}: 끝문장은 시작 뒤에 한 번 나와야 한다 — {end}")
        if last != n and (start != sentences[0] or len(sentences) < 2 or end != sentences[1]):
            errors.append(f"{where}: 묶음의 첫 장은 첫 문장에서 보이고 둘째 문장에서 지워야 한다")
    if errors:
        sys.exit("\n".join(errors))
    print(f"{script.name}: 강조 {len(cfg['표시'])}개 · 대본 앵커·모양 문제 0")


def reanchor(script, config):
    """대본 문장을 고친 뒤 깨진 앵커(문장 · 끝문장)를 새 문장으로 옮겨 설정 파일을 고쳐 쓴다. 좌표 · 모양 · 낱말은 건드리지 않는다.
    시작 문장: 같은 장의 가장 닮은 새 문장(닮음 0.6 이상, 그 장에 한 번)에 낱말이 한 번 있으면 그 문장으로 옮긴다. 아니면 — 윤문 모델이 문장을
      통째로 다시 쓴 판처럼 닮은 문장이 없으면 — 같은 장에서 앞 표시의 시작 문장부터 차례로 보아 낱말이 한 번 든 첫 문장으로 옮기고, 이렇게 옮긴
      표시는 「낱말로 옮김」 목록에 따로 찍는다(뜻이 다른 문장에 같은 낱말이 있을 수 있으니 미리보기로 본다).
    끝문장: 시작 뒤의 가장 닮은 새 문장으로 옮기고, 없으면 옛 끝문장이 같은 장 다른 표시의 옛 시작 문장이었던 경우 그 표시의 새 시작 문장으로 옮긴다.
    옮기지 못한 표시는 고치지 않고 목록으로 낸 뒤 종료 1 — 그 표시는 사람이 고른다.
    (통합 4회차 Fable 판에서 닮음만 보던 때는 세 편 표시 290개 가운데 176개를 사람이 골라야 했다 — 그래서 4 · 5회차 세션이 작업 폴더에 따로 만든
    강조옮기기.py의 「낱말로 다시 찾기」를 이 자리로 모았다.)"""
    from difflib import SequenceMatcher
    blocks = {first: (last, breath.sentences(text)) for first, last, text in tool.slides_text(script)}
    for first, (last, sentences) in list(blocks.items()):
        if last != first: blocks[last] = (last, sentences[1:])
    cfg = json.loads(config.read_text(encoding="utf-8"))
    marks = cfg["표시"]
    old_start = [m.get("문장") for m in marks]
    moved, left, by_word = 0, [], []

    def near(old, ss, after=-1):
        if ss.count(old) == 1 and ss.index(old) > after: return old
        best = max(((SequenceMatcher(None, old, s).ratio(), s) for j, s in enumerate(ss) if j > after and ss.count(s) == 1), default=(0, None))
        return best[1] if best[0] >= 0.6 else None

    start, how, last_at = {}, {}, {}
    for i, m in enumerate(marks):
        n = m.get("장"); where = f"표시 {i + 1} · {n}장"
        if n not in blocks: left.append(f"{where}: 대본에 그 장이 없다"); continue
        ss, word = blocks[n][1], m["낱말"]
        s = near(m["문장"], ss)
        if s is not None and s.count(word) == 1:
            start[i], how[i] = s, "닮음"
        else:
            lo = last_at.get(n, 0)
            s = next((x for x in ss[lo:] if x.count(word) == 1 and ss.count(x) == 1), None)
            if s is None:
                left.append(f"{where}: 문장 「{m['문장'][:40]}」의 새 자리를 찾지 못했다 — 닮은 새 문장도, 낱말 「{word}」이 한 번 든 새 문장도 없다"); continue
            start[i], how[i] = s, "낱말"
        last_at[n] = ss.index(start[i])
    for i in sorted(start):
        m = marks[i]; n = m["장"]; ss = blocks[n][1]; where = f"표시 {i + 1} · {n}장"
        s, e = start[i], m.get("끝문장")
        if e:
            si = ss.index(s)
            e2 = near(e, ss, si)
            if e2 is None:
                e2 = next((start[j] for j in sorted(start) if j != i and marks[j]["장"] == n and old_start[j] == e and ss.index(start[j]) > si), None)
            if e2 is None:
                left.append(f"{where}: 끝문장 「{e[:40]}」의 새 자리가 시작 뒤에 없다"); continue
        if s != m["문장"] or (e and e2 != e):
            m["문장"] = s
            if e: m["끝문장"] = e2
            moved += 1
            if how[i] == "낱말":
                by_word.append(f"{where}: 낱말 「{m['낱말']}」 → 「{s[:40]}」")
    if moved:
        config.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"{script.name}: 앵커를 옮긴 표시 {moved}개(그 가운데 낱말로 옮김 {len(by_word)}개) · 사람이 고를 표시 {len(left)}개"
          + "".join(f"\n  낱말로 옮김 {x}" for x in by_word) + "".join(f"\n  {x}" for x in left))
    if left: sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    if sys.argv[1:2] == ["--검사"]:
        ap.add_argument("--검사", nargs=2, type=Path, metavar=("대본", "강조설정"))
        check_config(*ap.parse_args().검사)
        return
    if sys.argv[1:2] == ["--다시붙이기"]:
        ap.add_argument("--다시붙이기", nargs=2, type=Path, metavar=("대본", "강조설정"))
        reanchor(*ap.parse_args().다시붙이기)
        return
    import fitz

    ap.add_argument("pdf"); ap.add_argument("scripts"); ap.add_argument("plan")
    ap.add_argument("--출력", dest="out", required=True)
    ap.add_argument("--위", dest="top", type=float, default=104)
    a = ap.parse_args()
    doc = fitz.open(a.pdf)
    k = 1920 / doc[0].rect.width
    bl = blocks(a.scripts)
    cards = deck_cards(a.scripts)
    errs, out, snapped = [], [], [0, 0]
    for i, m in enumerate(json.loads(Path(a.plan).read_text(encoding="utf-8"))["표시"], 1):
        n = int(m["장"]); where = f"표시 {i} · {n}장"
        if n not in bl:
            errs.append(f"{where}: 대본에 그 장이 없다"); continue
        ss = bl[n][1]
        s, w, e = m["문장"], m["낱말"], m.get("끝문장")
        if s not in ss:
            errs.append(f"{where}: 문장이 대본에 없다 — {s}")
        elif w not in s:
            errs.append(f"{where}: 낱말 「{w}」이 문장에 없다")
        if e and e not in ss:
            errs.append(f"{where}: 끝문장이 대본에 없다 — {e}")
        elif e and s in ss and ss.index(e) <= ss.index(s):
            errs.append(f"{where}: 끝문장이 문장보다 앞이다 — {e}")
        r = {x: m[x] for x in m if x not in ("찾을글", "그림")}
        r["파일"] = bl[n][0]
        r.setdefault("모양", "동그라미")
        try:
            if "그림" in m:
                c, rad = figure(doc[n - 1], *m["그림"], k, where)
                if r["모양"] == "동그라미":
                    r["중심"], r["반지름"] = c, rad
                else:
                    r["상자"] = [c[0] - rad[0], c[1] - rad[1], c[0] + rad[0], c[1] + rad[1]]
            else:
                x0, y0, x1, y1, cnt = rect_of(doc[n - 1], m["찾을글"], a.top, where)
                if r["모양"] == "동그라미":
                    r["중심"], r["반지름"] = circle(x0, y0, x1, y1, cnt, k)
                else:
                    r["상자"] = [round(x0 * k), round(y0 * k), round(x1 * k), round(y1 * k)]
                    if r["모양"] == "네모":   # 칸 안의 글이면 글 둘레가 아니라 그 칸 테두리를 두른다 — 같은 무리 칸끼리 같은 크기(영상 V-11)
                        c = snap_card(cards.get(n, []), r["상자"])
                        snapped[c is None] += 1
                        if c: r["상자"] = c
        except ValueError as ex:
            errs.append(str(ex))
        out.append(r)
    if errs:
        sys.exit("쓰지 않았다 — " + f"{len(errs)}건\n  " + "\n  ".join(errs))
    Path(a.out).write_text(json.dumps({"표시": out}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"표시 {len(out)} · 장 {len({x['장'] for x in out})} · 네모를 칸 테두리에 붙임 {snapped[0]} · 칸 밖 글이라 글 둘레 {snapped[1]} → {a.out}")


if __name__ == "__main__":
    main()
