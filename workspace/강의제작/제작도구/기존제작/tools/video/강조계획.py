"""이론 영상의 강조를 처음부터 정할 때 쓴다 — 화면의 그림 조각과 글 줄에 번호를 붙인 자리표를 그려 주고, 번호나 화면 글로 적은 계획을 좌표가 든 강조 설정으로 바꾼다. 좌표를 눈으로 재지 않아도 된다.
(글만 짚는 계획이면 강조좌표.py로도 된다. 대본을 고친 뒤 표시를 다시 붙이는 일과 대본 대조는 강조좌표.py --다시붙이기 · --검사)
명령(저장소 루트에서, soffice · pdftoppm이 PATH에 있어야 한다):
  <py> workspace/강의제작/제작도구/기존제작/tools/video/강조계획.py 자리 <대본.md> <작업 폴더> <장,장-장,…> [--그림 <SVG 폴더>]
      → <작업 폴더>/번호그림/n-NN.png(분홍 S = 그림 조각, 그룹 S5 속 조각은 S5.1 · 초록 T = 글 줄)와 번호목록.txt(「== 5장」 아래 번호마다 좌표 · 무엇인지)
  <py> …/강조계획.py 넣기 <대본.md> <부분_….json …>      → 정본 자리 구성/통합반/<회차>/강조_통합반_<회차>_<대본 이름>.json
--그림: 덱 그림 SVG가 있는 폴더(기본은 그 회차 덱 원고의 figures/). 파트 복습은 교재.py가 낸 폴더의 figures/를 준다.

계획은 <작업 폴더>/계획_<몫>.py에 적고 돌린다. 한 편을 여럿이 나눠 맡으면 몫마다 파일 하나다.
    import sys; sys.path.insert(0, r"D:/…/tools/video"); from 강조계획 import 시작
    P, m, 끝 = 시작("workspace/강의제작/산출물/통합반/이론/08회차/대본/01_이론_….md", __file__)      # 파트 복습이면 그림="<SVG 폴더>"도
    네, 띠, 동, 밑, 화 = "네모", "띠", "동그라미", "밑줄", "화살표"
    P(5)                                          # 이제부터 5장
    m("왼쪽에 있는", "왼쪽에", "가운데는", 네, "S1", "왼쪽 칸(데이터)")
    끝()                                          # 맨 끝에 한 번 — 걸림이 없으면 옆에 부분_<몫>.json을 쓴다
m(시작 문장의 앞머리, 그리기 시작할 낱말, 지울 때 시작되는 문장의 앞머리(None이면 그 장 말이 끝날 때까지), 모양, 자리, 무엇인지, …)
- 앞머리는 그 장에서 한 문장으로 정해질 만큼만 적는다. 낱말은 그 문장에 한 번 나와야 한다. 하나로 정해지지 않으면 걸림으로 알려 준다.
- 자리: "S3" · "S9.2" · "T5" · "S6..S8"(차례로 여럿) · 화면 글 그대로("에이전트 루프", 둘째 자리는 ("에이전트 루프", 1)) · 직접 잰 상자 (x0,y0,x1,y1). 목록으로 주면 모두 감싼다. 화살표는 [(시작 x,y), (끝 x,y)]이고 끝이 촉이다.
- 여백은 모양마다 정해 두었다(칸은 테두리 바로 바깥, 글은 넉넉하게). 다르게 할 때만 pad=숫자 또는 (가로,세로). 같은 무리를 같은 크기로 맞출 때는 x= · y=에 자리를 주거나 size=(폭,높이). 마지막 문장에서 늦게 뜨는 짧은 표시는 장끝=True면 장이 넘어가기 직전까지 남는다.
정한 뒤에는 강조차례.py로 말하는 차례대로 늘어놓은 그림을 맡은 장 모두 본다 — 엉뚱한 곳을 두르거나, 말이 넘어갔는데 앞 표시가 남은 곳이 거기서 보인다.
"""
import argparse, collections, functools, json, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
_argv, sys.argv = sys.argv, sys.argv[:1]
import 쉼옮기기 as breath  # noqa: E402  (문장 나누기는 굽는 도구와 같은 것을 쓴다)
sys.argv = _argv
import fitz, numpy as np  # noqa: E401,E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from pptx import Presentation  # noqa: E402

도구 = HERE.parents[2]                      # workspace/강의제작/제작도구
모양들 = ("네모", "띠", "동그라미", "밑줄", "화살표")
NUM = r"-?\d*\.?\d+(?:e-?\d+)?"


def pathbox(d):
    toks = re.findall(r"[A-Za-z]|" + NUM, d); pts = []; x = y = sx = sy = 0.0; i = 0; c = None

    def n():
        nonlocal i
        v = float(toks[i]); i += 1; return v
    while i < len(toks):
        if re.match(r"[A-Za-z]$", toks[i]): c = toks[i]; i += 1
        if c in "Zz": x, y = sx, sy; continue
        r = c.islower(); C = c.upper()
        if C in "ML":
            a, b = n(), n(); x, y = (x + a, y + b) if r else (a, b)
            if C == "M": sx, sy = x, y; c = "l" if r else "L"
        elif C == "H": a = n(); x = x + a if r else a
        elif C == "V": a = n(); y = y + a if r else a
        elif C in "CSQT":
            q = (x, y)
            for _ in range({"C": 3, "S": 2, "Q": 2, "T": 1}[C]):
                a, b = n(), n(); q = (x + a, y + b) if r else (a, b); pts.append(q)
            x, y = q
        elif C == "A":
            for _ in range(5): n()
            a, b = n(), n(); x, y = (x + a, y + b) if r else (a, b)
        pts.append((x, y))
    return pts


def 변환(el, T):
    t = el.get("transform", ""); tx, ty, k = T
    m = re.search(r"translate\(\s*(%s)[ ,]*(%s)?\s*\)" % (NUM, NUM), t); s = re.search(r"scale\(\s*(%s)" % NUM, t)
    if m: tx, ty = tx + k * float(m[1]), ty + k * float(m[2] or 0)
    if s: k *= float(s[1])
    return tx, ty, k


def box(el, T):
    tx, ty, k = 변환(el, T); tag = el.tag.split("}")[-1]; g = lambda a: float(el.get(a, "0")); pts = []
    if tag == "rect": pts = [(g("x"), g("y")), (g("x") + g("width"), g("y") + g("height"))]
    elif tag == "circle": pts = [(g("cx") - g("r"), g("cy") - g("r")), (g("cx") + g("r"), g("cy") + g("r"))]
    elif tag == "ellipse": pts = [(g("cx") - g("rx"), g("cy") - g("ry")), (g("cx") + g("rx"), g("cy") + g("ry"))]
    elif tag == "line": pts = [(g("x1"), g("y1")), (g("x2"), g("y2"))]
    elif tag in ("polygon", "polyline"):
        v = [float(z) for z in re.findall(NUM, el.get("points"))]; pts = list(zip(v[::2], v[1::2]))
    elif tag == "path": pts = pathbox(el.get("d"))
    out = [(tx + k * a, ty + k * b) for a, b in pts]
    for c in el:
        b = box(c, (tx, ty, k))
        if b: out += [(b[0], b[1]), (b[2], b[3])]
    if not out: return None
    return min(a for a, _ in out), min(b for _, b in out), max(a for a, _ in out), max(b for _, b in out)


class 덱자리:
    """한 덱의 화면(1920×1080). 그림(장) → {이름: (상자, 종류, 칠, 선)}, 글(장) → [(상자, 글)]"""

    def __init__(s, 대본, 그림=None):
        덱 = breath.tool.deck_of(대본); s.장그림 = breath.tool.slide_images(덱)
        s.pdf = fitz.open(HERE / "슬라이드" / 덱.stem / f"{덱.stem}.pdf"); s.K = 1920 / s.pdf[0].rect.width
        prs = Presentation(덱); s.KP = 1920 / prs.slide_width; s.slides = list(prs.slides)
        회차 = 덱.parent.name
        s.figs = Path(그림) if 그림 else 도구 / f"온라인/decks/integrated/day{회차[:2]}/figures"
        if not s.figs.is_dir(): sys.exit(f"{s.figs}: 덱 그림 SVG 폴더가 없다 — --그림(계획에서는 그림=)으로 준다")

    def 화면(s, n): return Image.open(s.장그림[n - 1]).convert("RGB").resize((1920, 1080), Image.LANCZOS)

    @functools.lru_cache(None)
    def 그림(s, n):
        out, i = {}, 0
        for sh in s.slides[n - 1].shapes:
            b = [v * s.KP for v in (sh.left, sh.top, sh.left + sh.width, sh.top + sh.height)]
            nm = sh.name.split(":", 1)[-1]
            if sh.shape_type == 13 and nm.endswith(".svg"):
                if not (s.figs / nm).exists(): sys.exit(f"{n}장 그림 {nm}이 {s.figs}에 없다")
                root = ET.parse(s.figs / nm).getroot(); vb = [float(v) for v in root.get("viewBox").split()]
                sx, sy = (b[2] - b[0]) / vb[2], (b[3] - b[1]) / vb[3]
                자 = lambda q: [b[0] + (q[0] - vb[0]) * sx, b[1] + (q[1] - vb[1]) * sy, b[0] + (q[2] - vb[0]) * sx, b[1] + (q[3] - vb[1]) * sy]

                def 걷기(el, 이름, T, 깊이):
                    q = box(el, T)
                    if not q: return
                    out[이름] = (자(q), el.tag.split("}")[-1], el.get("fill"), el.get("stroke"))
                    if el.tag.endswith("g") and 깊이 < 2 and len(el) > 1:
                        T2 = 변환(el, T)
                        for j, c in enumerate(el, 1): 걷기(c, f"{이름}.{j}", T2, 깊이 + 1)
                for el in root:
                    if box(el, (0, 0, 1)): 걷기(el, f"S{i}", (0, 0, 1), 0); i += 1
            elif sh.shape_type in (1, 13):
                out[f"S{i}"] = (b, "도형", sh.name, None); i += 1
        return out

    @functools.lru_cache(None)
    def 글(s, n):
        im = np.asarray(s.화면(n)).astype(int); out = []
        for b in s.pdf[n - 1].get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(x["text"] for x in l["spans"]).strip()
                if not t: continue
                x0, y0, x1, y1 = [int(round(v * s.K)) for v in l["bbox"]]
                x0, y0, x1, y1 = max(0, x0 - 2), max(0, y0), min(1920, x1 + 2), min(1080, y1)
                f = im[y0:y1, x0:x1].reshape(-1, 3); u, ct = np.unique(f, axis=0, return_counts=True); bg = u[ct.argmax()]
                m = np.abs(im[y0:y1, x0:x1] - bg).sum(2) > 90; ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
                r = [x0 + xs[0], y0 + ys[0], x0 + xs[-1] + 1, y0 + ys[-1] + 1] if len(ys) else [x0, y0, x1, y1]
                out.append(([int(v) for v in r], t))
        return out

    def 번호그림(s, n, 큰=26):
        im = s.화면(n); d = ImageDraw.Draw(im); f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16); used = []

        def tag(x, y, t, c):
            while any(abs(x - a) < 38 and abs(y - b) < 16 for a, b in used): x += 38
            used.append((x, y)); w = d.textlength(t, font=f); d.rectangle([x, y, x + w + 3, y + 17], fill=(255, 255, 255)); d.text((x + 1, y), t, fill=c, font=f)
        for 이름, (b, *_) in s.그림(n).items():
            if max(b[2] - b[0], b[3] - b[1]) < 큰 or (b[2] - b[0] > 1500 and b[3] - b[1] > 600): continue
            속 = "." in 이름
            if 속 and max(b[2] - b[0], b[3] - b[1]) < 70: continue
            d.rectangle([round(v) for v in b], outline=(255, 150, 215) if 속 else (230, 0, 150)); tag(b[0], b[1], 이름, (200, 0, 120))
        for i, (b, _) in enumerate(s.글(n)):
            if b[1] < 60 or b[1] > 1030: continue
            d.rectangle([b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2], outline=(0, 150, 60)); tag(b[2] - 20, b[3] + 1, f"T{i}", (0, 120, 40))
        return im


def 시작(대본, 이파일, 그림=None):
    J = 덱자리(대본, 그림); 나갈 = Path(이파일).with_name("부분_" + Path(이파일).stem.removeprefix("계획_") + ".json")
    글 = {a: breath.sentences(t) for a, b, t in breath.tool.slides_text(대본)}
    표시, 걸림, 지금 = [], [], [0]

    def 문장(n, 앞, 뒤로=-1, 어디=""):
        h = [i for i, s in enumerate(글[n]) if s.startswith(앞) and i > 뒤로]
        if len(h) != 1: 걸림.append(f"{어디}{n}장 문장 앞머리 「{앞}」가 {len(h)}개"); return None
        if 글[n].count(글[n][h[0]]) != 1: 걸림.append(f"{어디}{n}장 똑같은 문장이 둘 「{앞}」"); return None
        return h[0]

    def 화면글(n, q, 째=0):
        want, K = q.replace(" ", ""), J.K
        for b in J.pdf[n - 1].get_text("rawdict")["blocks"]:
            for l in b.get("lines", []):
                v = [c for s in l["spans"] for c in s["chars"] if c["c"].strip()]; t = "".join(c["c"] for c in v); i = t.find(want)
                while i >= 0:
                    if 째 == 0:
                        bs = [c["bbox"] for c in v[i:i + len(want)]]; y0, y1 = min(x[1] for x in bs) * K, max(x[3] for x in bs) * K
                        줄 = next((x for x, _ in J.글(n) if x[1] >= y0 - 3 and x[3] <= y1 + 3 and x[0] - 4 <= bs[0][0] * K and x[2] + 6 >= bs[-1][2] * K), [0, y0, 0, y1])
                        return [bs[0][0] * K, 줄[1], bs[-1][2] * K, 줄[3]]
                    째 -= 1; i = t.find(want, i + 1)
        raise ValueError(f"{n}장 화면에 「{q}」가 없다")

    def 하나(n, r):
        if isinstance(r, (tuple, list)) and len(r) == 4 and not isinstance(r[0], str): return list(r), "좌표"
        if isinstance(r, (tuple, list)): return 화면글(n, *r), "글"
        if r[0] == "S" and r[1:].replace(".", "").isdigit():
            if r not in J.그림(n): raise ValueError(f"{n}장에 그림 조각 {r}가 없다")
            b = J.그림(n)[r]; return b[0], ("선" if b[3] not in (None, "none") else "면")
        if r[0] == "T" and r[1:].isdigit(): return J.글(n)[int(r[1:])][0], "글"
        return 화면글(n, r), "글"

    def 합(n, rs):
        if isinstance(rs, str) or (isinstance(rs, tuple) and (len(rs) == 2 or not isinstance(rs[0], str))): rs = [rs]
        풀 = []
        for r in rs:
            if isinstance(r, str) and ".." in r:
                a, b = r.split(".."); 풀 += [f"{a[0]}{i}" for i in range(int(a[1:]), int(b[1:]) + 1)]
            else: 풀.append(r)
        bs = [하나(n, r) for r in 풀]; b = [x[0] for x in bs]
        return [min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)], [x[1] for x in bs]

    def P(n): 지금[0] = n

    def m(앞, 낱말, 끝앞, 모양, 자리값, 무엇, pad=None, x=None, y=None, size=None, 장끝=False):
        n = 지금[0]; 어디 = f"[{무엇}] "
        try:
            if 모양 not in 모양들: raise ValueError(f"{n}장 모르는 모양 {모양}")
            i = 문장(n, 앞, 어디=어디); j = 문장(n, 끝앞, i if i is not None else -1, 어디) if 끝앞 else None
            if i is None or (끝앞 and j is None): return
            S = 글[n][i]
            if S.count(낱말) != 1: raise ValueError(f"{n}장 낱말 「{낱말}」이 그 문장에 {S.count(낱말)}번 — {S}")
            d = {"장": n, "문장": S, "낱말": 낱말}
            if 끝앞: d["끝문장"] = 글[n][j]
            if 장끝: d["장끝까지"] = True
            d["대상"], d["모양"] = 무엇, 모양
            if 모양 == "화살표": d["시작"], d["끝"] = [[round(v) for v in p] for p in 자리값]
            else:
                b, k = 합(n, 자리값)
                if x: bx, _ = 합(n, x); b[0], b[2] = bx[0], bx[2]
                if y: by, _ = 합(n, y); b[1], b[3] = by[1], by[3]
                if pad is None:
                    pad = (10, 8) if 모양 == "띠" else (3, 3) if set(k) == {"면"} and 모양 == "네모" else (8, 8) if k == ["선"] or 모양 == "동그라미" else (14, 12)
                elif isinstance(pad, (int, float)): pad = (pad, pad)
                if size: cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; b = [cx - size[0] / 2, cy - size[1] / 2, cx + size[0] / 2, cy + size[1] / 2]; pad = (0, 0)
                b = [max(8, b[0] - pad[0]), max(8, b[1] - pad[1]), min(1912, b[2] + pad[0]), min(1072, b[3] + pad[1])]
                if 모양 == "동그라미": d["중심"], d["반지름"] = [round((b[0] + b[2]) / 2), round((b[1] + b[3]) / 2)], [round((b[2] - b[0]) / 2), round((b[3] - b[1]) / 2)]
                else: d["상자"] = [round(v) for v in b]
            표시.append(((n, i, S.index(낱말), len(표시)), d))
        except ValueError as e: 걸림.append(f"{어디}{e}")

    def 끝():
        sys.argv[1:] = []
        from 강조표시 import shape_problem   # 영상에 얹는 도구가 쓰는 그 모양 검사
        for _, d in 표시:
            if p := shape_problem(d): 걸림.append(f"[{d['대상']}] {d['장']}장: {p}")
        if 걸림: print(f"걸림 {len(걸림)}개 — 설정을 쓰지 않았다"); print("\n".join(걸림)); sys.exit(1)
        out = [d for _, d in sorted(표시, key=lambda t: t[0])]
        나갈.write_text(json.dumps({"표시": out}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        c = collections.Counter(d["장"] for d in out)
        print(f"{나갈.name}: 표시 {len(out)}개", dict(collections.Counter(d["모양"] for d in out)))
        print("장마다", dict(sorted(c.items()))); print("표시가 없는 장", [n for n in 글 if n not in c])
    return P, m, 끝


def 장들(글):
    out = []
    for x in 글.split(","):
        a, _, b = x.partition("-"); out += range(int(a), int(b or a) + 1)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="일", required=True)
    a = sub.add_parser("자리"); a.add_argument("대본"); a.add_argument("폴더", type=Path); a.add_argument("장"); a.add_argument("--그림")
    b = sub.add_parser("넣기"); b.add_argument("대본", type=Path); b.add_argument("부분", nargs="+", type=Path)
    o = ap.parse_args()
    if o.일 == "자리":
        J = 덱자리(o.대본, o.그림); (o.폴더 / "번호그림").mkdir(parents=True, exist_ok=True); 줄 = []
        for n in 장들(o.장):
            J.번호그림(n).save(o.폴더 / "번호그림" / f"n-{n:02d}.png"); 줄.append(f"== {n}장")
            줄 += [f"{이름} {[round(v) for v in b]} {k} {칠} {선}" for 이름, (b, k, 칠, 선) in J.그림(n).items() if max(b[2] - b[0], b[3] - b[1]) >= 26]
            줄 += [f"T{i} {b} {t}" for i, (b, t) in enumerate(J.글(n))]
        (o.폴더 / "번호목록.txt").write_text("\n".join(줄) + "\n", encoding="utf-8", newline="\n"); print(o.폴더 / "번호그림", len(장들(o.장)), "장")
        return
    회차 = o.대본.resolve().parent.parent.name; f = 도구 / f"구성/통합반/{회차}/강조_통합반_{회차}_{o.대본.stem}.json"
    모두 = [d for p in o.부분 for d in json.loads(p.read_text(encoding="utf-8"))["표시"]]
    겹 = [n for n in {d["장"] for d in 모두} if sum(any(d["장"] == n for d in json.loads(p.read_text(encoding="utf-8"))["표시"]) for p in o.부분) > 1]
    if 겹: sys.exit(f"같은 장을 두 몫이 정했다: {sorted(겹)}")
    모두.sort(key=lambda d: d["장"])
    f.write_text(json.dumps({"표시": 모두}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"); print(f.name, len(모두))


if __name__ == "__main__":
    main()
