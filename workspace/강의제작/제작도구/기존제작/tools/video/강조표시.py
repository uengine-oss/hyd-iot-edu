"""완성된 이론 영상에 강조 표시(손으로 그린 동그라미 · 띠 · 밑줄 · 네모 · 화살표)를 얹는다. 음성은 그대로 복사하므로 음성 비용이 들지 않는다.

    python 강조표시.py <영상.mp4> <강조.json> <출력.mp4> [--구간 시작초 끝초] [--확인 폴더]

- 자막 · 시간표: `산출물/영상/_작업/영상_자막_기록/<영상 이름>.srt` · `_시간표.md`. 시각: 자막의 문장 시작 + 음성_저장 글자 정렬의 문장 첫 글자부터 낱말까지.
- 강조.json: {"표시": [표시, …]}. 표시 하나:
    {"장": 18, "문장": "자막 문장 그대로", "낱말": "문장 안에서 그리기 시작할 말", "끝문장": "지울 때 시작되는 문장(생략하면 그 장의 말이 끝날 때)",
     "모양": "동그라미", "중심": [x, y], "반지름": [rx, ry]}
    {"장": …, …, "모양": "띠" | "밑줄" | "네모", "상자": [x1, y1, x2, y2]}   # 띠 = 노란 형광펜(바탕만 물들고 글자는 제 색으로 남는다), 밑줄 = 상자 아래 변 바로 밑, 네모 = 상자 둘레
    {"장": …, …, "모양": "화살표", "시작": [x, y], "끝": [x, y]}            # 끝이 가리키는 곳(촉)
  끝문장이 없는 표시에 "장끝까지": true를 주면 그 장의 말이 끝난 뒤에도 다음 장으로 넘어가기 직전까지 남는다(마지막 문장에서 뜨는 짧은 표시에 쓴다).
  어느 모양을 쓰는지: 둘레가 비어 있는 대상 하나 → 동그라미, 줄 간격이 촘촘한 글 한 줄 · 표의 한 행 → 띠나 밑줄,
  칸 · 상자 하나 → 네모, 어두운 바탕(표지 · 진한 칸)의 글 → 네모(띠는 거기서 글자까지 덮어 탁하다), 대상 둘레를 감쌀 자리가 없고 옆이 비어 있으면 → 화살표. 화면에 없는 말을 글씨로 써 넣지 않는다(영상 V-10 · V-11).
  좌표는 1920x1080 영상 프레임 기준이다. 본보기: 강조표시_본보기/.
- 찾지 못한 문장 · 낱말, 화면 밖 좌표, 뜻이 둘인 문장은 표시 위치를 적고 멈춘다.
- 장 조각: 강조 전 영상을 장 구획(시간표의 행)마다 키프레임에서 무손실로 잘라, 장 조각마다 표시를 얹어 `조각_저장/강조/`에 보관한다.
  조각 이름은 원본 조각 · 그 장의 표시 · 인코딩 설정의 해시라, 다시 돌리면 바뀐 장만 인코딩하고 나머지는 보관본을 이어 붙인다(표시 하나를 고치면 그 장만).
  장 조각은 `--일꾼` 수만큼 함께 만든다. 표시 그림은 표시마다 그 둘레 칸만 2배로 그려 줄여 붙인다(`layer_at` — 화면 전체를 그리던 때보다 상태당 약 8배 빠름).
- --구간: 그 시각을 덮는 장 조각만 이어 시험본을 만든다. --확인: 표시가 다 그려진 시점의 프레임을 표시마다 저장한다(가림 · 위치를 눈으로 본다).
"""
import argparse, hashlib, json, math, multiprocessing, os, random, re, shutil, subprocess, sys, tempfile, threading
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
CACHE = HERE / "음성_저장"
FPS, DRAW, FADE, SS, RED = 30, 0.45, 0.25, 2, (229, 57, 53)
W, H = 1920, 1080
PIECES = HERE / "조각_저장" / "강조"   # 장 조각 보관함 — 저장소에 올리지 않는다(동기화.py SKIP_DIRS). 지워도 다시 만들어진다
VERSION = "장조각-4"   # 조각을 만드는 방법이 바뀌면 올린다(옛 조각을 쓰지 않게) — 3: 표시 둘레 칸만 그림(layer_at), 4: 띠가 글자를 덮지 않음(paper)


def stop(msg): sys.exit(f"강조표시: {msg}")


def seconds(s):
    m = re.match(r"(\d+):(\d+):(\d+),(\d+)", s)
    return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000


def read_srt(p):
    out = []
    for b in re.split(r"\n\n+", p.read_text(encoding="utf-8").strip()):
        l = b.split("\n")
        if len(l) >= 3: out.append((seconds(l[1][:12]), seconds(l[1].split("-->")[1].strip()), " ".join(l[2:])))
    return out


BUNDLE = {}   # 묶음 구획의 간지 장 → 설명 장(read_slides가 채운다)
TURN_GAP = 0.0   # 시간표 머리의 장 넘김 쉼(초, read_slides가 채운다) — 「장끝까지」 표시가 쓴다


def read_slides(p):
    """시간표에서 장 번호 → 시작 초(시간표는 초 단위로 반올림해 적는다)."""
    text = p.read_text(encoding="utf-8")
    global TURN_GAP
    g = re.search(r"장 넘김 ([\d.]+)초", text); TURN_GAP = float(g[1]) if g else 0.0
    rows = re.findall(r"^\| (\d+)(?:~\d+)? \| (\d+):(\d+)(?::(\d+))?(?: \(SLIDE[^)]*\))? \|", text, flags=re.M)
    table = {}
    for n, a, b, c in rows:
        table[int(n)] = int(a) * 3600 + int(b) * 60 + int(c) if c else int(a) * 60 + int(b)
    # 묶음 구획(간지 + 설명 장)은 「(SLIDE M부터 m:ss.s)」에 설명 장 M의 시작이 적혀 있다 — 설명 장에도 강조를 단다(영상 V-11)
    for m, a, b in re.findall(r"\(SLIDE (\d+)부터 (\d+):(\d+(?:\.\d+)?)\)", text):
        table[int(m)] = int(a) * 60 + float(b)
    for n, m in re.findall(r"^\| (\d+)~(\d+) \|", text, flags=re.M):
        BUNDLE[int(n)] = int(m)
    if not table: stop(f"{p}: 장 시작 표를 읽지 못함")
    return table


def alignments():
    for j in CACHE.glob("*.json"):
        try: d = json.loads(j.read_text(encoding="utf-8"))
        except ValueError: continue
        if isinstance(d, dict) and d.get("characters"): yield j, "".join(d["characters"]), d


def word_offset(where, sentence, duration, word):
    """문장 첫 글자에서 낱말까지의 초. 같은 문장이 든 캐시가 여럿이면 자막의 문장 길이가 가장 가까운 것을 쓴다.
    학습 대기 바로 앞 문장은 자막 끝이 대기 시작에서 잘린다. 대기 자리는 말 끝 0.1초 전부터 고르므로 자막이 그만큼 짧을 수 있다."""
    k0 = sentence.find(word)
    if k0 < 0: stop(f"{where}: 낱말 「{word}」이 문장 「{sentence}」에 없음")
    best = None
    for j, full, d in ALIGN:
        i = full.find(sentence)
        if i < 0: continue
        st, en = d["character_start_times_seconds"], d["character_end_times_seconds"]
        gap = abs((en[i + len(sentence) - 1] - st[i]) - duration)
        if gap < 0.12 and (best is None or gap < best[0]): best = (gap, st[i + k0] - st[i])
    if best: return best[1]
    stop(f"{where}: 문장 「{sentence}」의 글자 정렬을 음성_저장에서 찾지 못함")


def find_sentence(where, subs, slides, n, sentence):
    if n not in slides: stop(f"{where}: {n}장이 시간표에 없음")
    later = [s for k, s in slides.items() if k > n]
    lo, hi = slides[n] - 1, (min(later) - 0.5 if later else 1e9)
    hits = [x for x in subs if x[2] == sentence and lo <= x[0] < hi]
    if len(hits) != 1: stop(f"{where}: {n}장에서 문장 「{sentence}」을 {len(hits)}개 찾음(1개여야 함)")
    return hits[0], hi


def shape_problem(mark):
    """정지 검토와 영상 제작에서 같은 좌표·모양 조건을 적용한다."""
    shape = mark.get("모양")
    if not isinstance(shape, str) or shape not in SHAPES:
        return f"모르는 모양 「{shape}」(쓸 수 있는 것: {' · '.join(SHAPES)})"
    for field in SHAPES[shape]:
        value = mark.get(field)
        size = 4 if field == "상자" else 2
        if (not isinstance(value, (list, tuple)) or len(value) != size
                or not all(type(x) in (int, float) and math.isfinite(x) for x in value)):
            return f"{shape}의 「{field}」에는 좌표 값 {size}개가 필요함"
    if shape == "동그라미":
        x, y = mark["중심"]
        rx, ry = mark["반지름"]
        if rx <= 0 or ry <= 0:
            return "동그라미 반지름은 양수여야 함"
        points = [(x - rx, y - ry), (x + rx, y + ry)]
    elif "상자" in SHAPES[shape]:
        x1, y1, x2, y2 = mark["상자"]
        if x1 >= x2 or y1 >= y2:
            return f"상자 {mark['상자']}는 [왼, 위, 오른, 아래]여야 함"
        points = [(x1, y1), (x2, y2 + (14 if shape == "밑줄" else 0))]
    else:
        points = [mark[f] for f in ("중심", "시작", "끝") if f in SHAPES[shape]]
    for x, y in points:
        if not (0 <= x <= W and 0 <= y <= H):
            return f"{shape}의 점 ({x}, {y})이 화면 밖"
    return None


def plan(cfg, subs, slides):
    marks = []
    for i, m in enumerate(cfg["표시"], 1):
        where = f"표시 {i}"
        for f in ("장", "문장", "낱말", "모양"):
            if f not in m: stop(f"{where}: 「{f}」 없음")
        problem = shape_problem(m)
        if problem:
            stop(f"{where}: {problem}")
        hit, hi = find_sentence(where, subs, slides, m["장"], m["문장"])
        start = hit[0] + word_offset(where, m["문장"], hit[1] - hit[0], m["낱말"])
        if m.get("끝문장"):
            # 묶음 구획의 간지 표시는 설명 장의 첫 문장(둘째 문장)에서 지운다 — 그 문장은 설명 장의 시각 안에 있다(영상 V-11)
            n_end = BUNDLE.get(m["장"], m["장"])
            end = find_sentence(where, subs, slides, n_end, m["끝문장"])[0][0]
            if n_end != m["장"]: end = min(end, slides[n_end] - FADE)   # 사라지는 FADE초까지 간지 그림이 설명 장으로 바뀌기 전에 끝낸다(안 빼면 간지 강조가 설명 장 위에 번진다)
        else:
            end = max(s[1] for s in subs if s[0] < hi)
            # 마지막 문장에서 뜨는 짧은 표시는 말이 끝난 뒤 장 넘김 쉼 동안에도 남긴다. 장 조각은 말 끝 + 장 넘김 쉼보다 짧지 않으므로, 다 지워진 때가 넘김 0.2초 앞이다
            if m.get("장끝까지"):
                if TURN_GAP <= 0: stop(f"{m['장']}장 「장끝까지」 표시: 시간표 머리에 「장 넘김 N초」가 없다")
                end += max(0.0, TURN_GAP - FADE - 0.2)
        if end <= start: stop(f"{where}: 지우는 시각이 그리는 시각보다 앞섬")
        marks.append(dict(m, start=start, end=end, seed=i))
    return marks


SHAPES = {"동그라미": ("중심", "반지름"), "띠": ("상자",), "밑줄": ("상자",), "네모": ("상자",), "화살표": ("시작", "끝")}
YELLOW = (255, 214, 0)


def line_pts(a, b, rnd, n=40, wob=2.5):
    """a에서 b로 조금 휘며 가는 손 선."""
    (x1, y1), (x2, y2) = a, b; L = math.hypot(x2 - x1, y2 - y1) or 1
    nx, ny = -(y2 - y1) / L, (x2 - x1) / L; k = rnd.uniform(-1, 1) * min(wob, L * 0.02); p = rnd.uniform(0, 6.28)
    return [((x1 + (x2 - x1) * u + nx * (k * math.sin(math.pi * u) + 0.8 * math.sin(7 * u + p))) * SS,
             (y1 + (y2 - y1) * u + ny * (k * math.sin(math.pi * u) + 0.8 * math.sin(7 * u + p))) * SS) for u in (i / n for i in range(n + 1))]


def path(m):
    """그려 나갈 선(띠는 선이 아니라 면이라 없음)."""
    rnd = random.Random(m["seed"])
    if m["모양"] == "동그라미": return stroke(m)
    if m["모양"] == "밑줄":
        x1, _, x2, y2 = m["상자"]; y = y2 + 7
        return line_pts((x1 - 4, y + rnd.uniform(-1.5, 1.5)), (x2 + 6, y + rnd.uniform(-2, 2)), rnd)
    if m["모양"] == "네모":   # 왼쪽 위에서 시작해 시계 방향으로 돌고 시작 모서리를 조금 지나친다
        x1, y1, x2, y2 = m["상자"]; c = [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]
        out = []
        for i, (a, b) in enumerate(zip(c, c[1:])):   # 첫 변만 시작 모서리를 넣는다 — 빼면 긴 네모는 첫 점이 모서리에서 변 길이의 1/30만큼 떨어져 지나친 끝과 만나지 못한다
            seg = line_pts(a, b, rnd, n=30, wob=2)
            out += seg if i == 0 else seg[1:]
        return out + line_pts((x1, y1), (x1 + min(30, (x2 - x1) * 0.15), y1 + rnd.uniform(-2, 2)), rnd, n=6)[1:]
    if m["모양"] == "화살표":
        return line_pts(m["시작"], m["끝"], rnd, wob=10)
    return None


def stroke(m, n=120):
    """조금 삐뚤게, 시작점을 지나쳐 닫히는 타원."""
    rnd = random.Random(m["seed"]); a0 = rnd.uniform(-2.4, -1.8)
    p1, p2 = rnd.uniform(0, 6.28), rnd.uniform(0, 6.28)
    cx, cy = m["중심"]; rx, ry = m["반지름"]; pts = []
    for i in range(n + 1):
        u = i / n; a = a0 + u * 2 * math.pi * 1.07
        w = 1 + 0.035 * math.sin(2 * a + p1) + 0.02 * math.sin(3 * a + p2) + 0.025 * u
        pts.append(((cx + rx * w * math.cos(a)) * SS, (cy + ry * w * math.sin(a)) * SS))
    return pts


def paper(base):
    """장 그림 → 띠가 물들일 몫(L, 밝은 바탕 255 · 진한 글자 0). 형광펜은 종이만 물들인다 — 글자까지 고르게 덮던 판은 가는 회색 글씨(새 디자인의 설명 줄)의
    밝기 대비를 5.6에서 2.6으로 떨어뜨려, 강사가 읽으라고 그은 줄이 그 장에서 가장 읽기 어려웠다(통합6 23 · 28장)."""
    r, g, b = base.convert("RGB").split()
    return ImageChops.darker(ImageChops.darker(r, g), b).point([round(v * v / 255) for v in range(256)])


def on_paper(marks, low):
    """띠마다 그 몫을 단다(low는 그릴 그림과 같은 크기). 흰 글씨가 든 어두운 칸 위의 띠는 물들일 바탕이 없어 전처럼 고르게 덮는다."""
    k = low.size[0] / W
    for m in marks:
        if m["모양"] != "띠": continue
        h = low.crop([round(v * k) for v in m["상자"]]).histogram(); m["_종이"] = low if sum(h[100:]) * 2 > sum(h) else None


def draw_mark(img, m, e, alpha):
    if m["모양"] == "띠":   # 형광펜: 왼쪽에서 오른쪽으로 긋는 노란 띠. 바탕만 물들고 글자는 제 색으로 남는다(paper)
        x1, y1, x2, y2 = m["상자"]; xe = x1 + (x2 - x1) * e
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([x1 * SS, y1 * SS, xe * SS, y2 * SS], radius=4 * SS, fill=YELLOW + (int(alpha * 0.42),))
        if m.get("_종이"): layer.putalpha(ImageChops.multiply(layer.getchannel("A"), m["_종이"]))
        img.alpha_composite(layer)
    elif m["모양"] in ("동그라미", "밑줄", "네모", "화살표"):
        p = m["_path"]; d = ImageDraw.Draw(img)
        d.line(p[:max(2, int(e * len(p)))], fill=RED + (alpha,), width=round(5 * SS), joint="curve")
        if m["모양"] == "화살표" and e > 0.8:   # 촉: 선이 다 닿을 무렵 나타난다
            (sx, sy), (ex, ey) = m["시작"], m["끝"]; a = math.atan2(ey - sy, ex - sx); L = 26 * min(1, (e - 0.8) / 0.2)
            for da in (2.6, -2.6):
                d.line([(ex * SS, ey * SS), ((ex + L * math.cos(a + da)) * SS, (ey + L * math.sin(a + da)) * SS)], fill=RED + (alpha,), width=round(5 * SS))


PAD = 40   # 표시 둘레 여유(1배 px) — 선 굵기 · 손 떨림 · 화살촉 · 동그라미가 지나쳐 닫히는 끝이 칸 밖으로 나가지 않게


def mark_box(m):
    """표시 하나를 그릴 칸(1배 px, 짝수 자리에서 시작)."""
    pts = []
    if "상자" in m: x1, y1, x2, y2 = m["상자"]; pts += [(x1, y1), (x2, y2 + 14)]
    if m["모양"] == "동그라미": (cx, cy), (rx, ry) = m["중심"], m["반지름"]; pts += [(cx - rx * 1.15, cy - ry * 1.15), (cx + rx * 1.15, cy + ry * 1.15)]
    if m.get("_path"): pts += [(x / SS, y / SS) for x, y in m["_path"]]
    for f in ("시작", "끝"):
        if f in m: pts.append(tuple(m[f]))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (max(0, int(min(xs)) - PAD) // 2 * 2, max(0, int(min(ys)) - PAD) // 2 * 2,
            min(W, math.ceil(max(xs)) + PAD), min(H, math.ceil(max(ys)) + PAD))


def moved(m, dx, dy):
    """칸 안에 그리도록 좌표를 옮긴 사본(1배 좌표 · 2배 선 모두)."""
    s = dict(m)
    if "상자" in m: x1, y1, x2, y2 = m["상자"]; s["상자"] = [x1 - dx, y1 - dy, x2 - dx, y2 - dy]
    for f in ("중심", "시작", "끝"):
        if f in m: s[f] = [m[f][0] - dx, m[f][1] - dy]
    if m.get("_path"): s["_path"] = [(x - dx * SS, y - dy * SS) for x, y in m["_path"]]
    return s


def layer_at(marks, st):
    """그 상태의 표시 층(1배, 화면 전체 RGBA). 화면 전체를 2배로 그려 줄이면 상태마다 약 0.36초가 들어(통합3 48장 실측),
    표시마다 그 둘레 칸만 2배로 그려 줄여 붙인다(약 0.04초). 칸이 겹치는 표시는 한 칸에 설정 순서대로 그린다 —
    한 바탕에 그리던 때처럼 뒤 표시의 선이 앞 표시를 덮게(ImageDraw는 투명도를 섞지 않고 덮어 쓴다)."""
    groups = []   # [칸, [(표시 번호, 그린 정도, 투명도) …]] — 겹치는 칸은 하나로 묶는다(묶어 커진 칸이 또 겹치면 다시 묶는다)
    for item in st:
        box, items = mark_box(marks[item[0]]), [item]
        while True:
            hit = [g for g in groups if box[0] < g[0][2] and g[0][0] < box[2] and box[1] < g[0][3] and g[0][1] < box[3]]
            if not hit: break
            for g in hit:
                groups.remove(g); items += g[1]
                box = (min(box[0], g[0][0]), min(box[1], g[0][1]), max(box[2], g[0][2]), max(box[3], g[0][3]))
        groups.append([box, sorted(items)])
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (x0, y0, x1, y1), items in groups:
        tile = Image.new("RGBA", ((x1 - x0) * SS, (y1 - y0) * SS), (0, 0, 0, 0))
        for i, e, al in items:
            s = moved(marks[i], x0, y0)
            if s.get("_종이"): s["_종이"] = s["_종이"].crop((x0, y0, x1, y1)).resize(tile.size, Image.BICUBIC)
            draw_mark(tile, s, e, al)
        layer.alpha_composite(tile.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    return layer


def state_at(marks, t):
    """그 시각의 표시 상태. 같은 상태가 이어지는 동안은 그림 한 장으로 잇는다."""
    out = []
    for i, m in enumerate(marks):
        if t < m["start"] or t > m["end"] + FADE: continue
        e = 1 - (1 - min(1, (t - m["start"]) / DRAW)) ** 2
        alpha = 255 if t <= m["end"] else int(255 * (1 - (t - m["end"]) / FADE))
        out.append((i, round(e, 3), alpha))
    return tuple(out)


def duration(ffmpeg, video):
    out = subprocess.run([ffmpeg, "-i", str(video)], capture_output=True).stderr.decode("utf-8", "replace")
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out)
    if not d: stop(f"{video}: 길이를 읽지 못함")
    return int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3])


def read_rows(p):
    """시간표의 장 구획 순서대로 (첫 장, 시작 초(초 아래 버림), 음성 초)."""
    rows = re.findall(r"^\| (\d+)(?:~\d+)? \| (\d+):(\d+)(?: \(SLIDE[^)]*\))? \| ([\d.]+) \|", p.read_text(encoding="utf-8"), flags=re.M)
    if not rows: stop(f"{p}: 장 구획 표를 읽지 못함")
    return [(int(n), int(a) * 60 + int(b), float(d)) for n, a, b, d in rows]


def probe_of(ffmpeg):
    q = shutil.which(ffmpeg) or ffmpeg
    return str(Path(q).with_name("ffprobe" + Path(q).suffix)) if os.sep in q or "/" in q else "ffprobe"


def pieces(probe, video, rows, total):
    """장 구획마다 [시작, 끝) 초. 강조 전 영상은 강의영상.py가 장 조각을 이어 붙인 것이라 장마다 키프레임에서 시작한다 —
    시간표의 시작(초 아래 버림)부터 1초 안의 마지막 키프레임이 그 장의 시작이다(장 안의 키프레임은 25초 뒤 · 간지 넘김뿐).
    장바꿔끼우기.py가 넘기는 강조 후 영상은 다음 장 그림이 장 경계 약 0.1초 앞에서 뜨므로, 경계가 정수 초 바로 뒤면 그 키프레임이
    버림한 시작보다 앞에 온다(통합2 02편 45장: 시작 2116초 · 키프레임 2115.93초) — 그래서 창의 앞쪽을 0.15초 둔다.
    창 안에서 가장 늦은 키프레임을 고르므로, 앞쪽을 넓혀도 예전 창에서 찾던 장의 결과는 그대로다."""
    out = subprocess.run([probe, "-v", "error", "-select_streams", "v:0", "-skip_frame", "nokey", "-show_entries", "frame=pts_time",
                          "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout
    keys = sorted(float(x) for x in re.findall(r"\d+\.\d+", out))
    starts = []
    for first, s, _ in rows:
        hit = [k for k in keys if s - 0.15 <= k < s + 1.05]
        if not hit: stop(f"{first}장: 시간표 시작 {s}초에서 1초 안에 키프레임이 없다 — 강의영상.py가 만든 강조 전 영상인지 본다")
        starts.append(max(hit))
    starts[0] = 0.0
    ends = starts[1:] + [total]
    for (first, _, d2), b0, b1 in zip(rows, starts, ends):
        if abs((b1 - b0) - d2) > 0.35: stop(f"{first}장: 조각 길이 {b1 - b0:.2f}초가 시간표 음성 {d2}초와 다르다")
    return [(r[0], b0, b1) for r, b0, b1 in zip(rows, starts, ends)]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


# 키프레임 간격은 강조 전 영상과 같은 25초다(10fps × x264 기본 250) — 30fps 기본 간격(8초)이면 영상 부분이 두 배가 넘어 54분 편이 100 MiB를 넘었다
# preset은 veryfast다 — 2장 128.7초 조각 실측 medium 43.5초 → 24.0초, 두 판의 SSIM 0.99944 · PSNR 53.1 dB(눈으로 같음), 크기 0.95 → 0.81 MB(2026-12-07).
# ENC가 조각 이름(해시)에 들어가므로 바꾸면 옛 조각과 섞이지 않고 모두 새로 만들어진다
# ffmpeg 하나는 스레드 하나로 돈다. 그냥 두면 코어 12개 PC에서 저마다 열댓 개를 띄워 서로 기다리는 데 CPU를 쓴다 — 같은 8초 조각에 CPU 9.0초 → 4.4초, 크기는 같다(2026-12-24).
# 빠르기는 조각을 여럿 함께 만드는 것(--일꾼)으로 낸다
ONE = ["-threads", "1"]
ENC = ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-tune", "stillimage", "-g", str(25 * FPS), *ONE]


def lay_paper(ffmpeg, src, marks, at):
    """띠마다 그 띠가 뜨는 때의 장 그림에서 물들일 몫을 단다. at: 표시 번호 → 조각 안의 초. 묶음 구획(간지 → 설명 장)만 장 그림이 바뀌므로 첫 띠와 끝 띠의 그림이 같으면 한 장을 함께 쓴다."""
    def shot(t):
        raw = subprocess.run([ffmpeg, "-v", "error", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        if len(raw) != W * H * 3: stop(f"{src}: {t:.2f}초의 장 그림을 읽지 못함")
        return Image.frombytes("RGB", (W, H), raw)
    order = sorted(at, key=at.get)
    first, last = shot(at[order[0]]), shot(at[order[-1]])
    same = ImageChops.difference(first, last).convert("L").resize((W // 8, H // 8), Image.BOX).getextrema()[1] < 8   # 압축이 만든 잔 차이는 같은 그림으로 본다
    low = paper(first)
    for i in order: on_paper([marks[i]], low if same else paper(shot(at[i])))


def overlay(ffmpeg, src, f0, f1, marks, font, tmp, k, lead=0):
    """강조 전 장 조각 하나(src, 소리 없음)에 표시를 얹은 조각을 보관함에서 찾거나 만든다. f0 · f1은 영상 전체의 30fps 프레임 번호(f0부터 f1 앞까지)다.
    lead: 조각 앞에 첫 프레임을 그만큼 되풀이한다(장바꿔끼우기.py가 앞 장 끝의 넘김 프레임을 새 장으로 덮을 때). 돌려준다: (조각, 새로 만들었으면 1)."""
    n = f1 - f0
    runs, last = [], None
    for f in range(f0, f1):
        st = state_at(marks, f / FPS)
        if runs and st == last: runs[-1][1] += 1
        else: runs.append([st, 1]); last = st
    sig = [[c, [[marks[i]["모양"], marks[i].get("중심"), marks[i].get("상자"), marks[i].get("시작"), marks[i].get("끝"), marks[i].get("반지름"), marks[i].get("글"), marks[i].get("크기"), marks[i]["seed"], e, al]
                for i, e, al in st]] for st, c in runs]
    key = hashlib.sha1(json.dumps([VERSION, sha(src), n, ENC, FPS, font, sig] + ([lead] if lead else []), ensure_ascii=False).encode()).hexdigest()[:20]
    piece = PIECES / f"{key}.mp4"
    if piece.exists(): return piece, 0
    blank = tmp / "blank.png"
    if not blank.exists(): Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
    base = f"fps={FPS}," + (f"tpad=start={lead}:start_mode=clone:" if lead else "tpad=") + "stop=-1:stop_mode=clone"
    if any(st for st, _ in runs):
        bands = {i for st, _ in runs for i, _, _ in st if marks[i]["모양"] == "띠"}
        if bands: lay_paper(ffmpeg, src, marks, {i: min(max(0.0, marks[i]["start"] - (f0 + lead) / FPS), max(0.0, (n - lead) / FPS - 0.2)) for i in bands})
        body = ""
        for j, (st, c) in enumerate(runs):
            png = blank
            if st:
                png = tmp / f"o{k:03d}_{j:05d}.png"; layer_at(marks, st).save(png, compress_level=1)   # 무손실 — 빠른 압축만 고른다
            body += f"file '{png.as_posix()}'\nduration {c / FPS:.5f}\n"
            lastpng = png
        lst = tmp / f"list{k:03d}.txt"; lst.write_text(body + f"file '{lastpng.as_posix()}'\n", encoding="utf-8")
        # 색 형식은 fps보다 먼저 바꾼다 — 뒤에 두면 한 그림을 되풀이한 프레임마다 따로 바꿔, 오래 머무는 표시에서 메모리를 12GB까지 잡는다(앞에 두면 354MB, 나온 프레임은 같다)
        cmd = [ffmpeg, "-v", "error", "-y", *ONE, "-i", str(src), "-f", "concat", "-safe", "0", *ONE, "-i", str(lst), "-filter_complex_threads", "1", "-filter_complex",
               f"[0:v]{base}[b];[1:v]format=yuva420p,fps={FPS}[o];[b][o]overlay=eof_action=pass,format=yuv420p[v]", "-map", "[v]"]
    else:
        cmd = [ffmpeg, "-v", "error", "-y", *ONE, "-i", str(src), "-filter_threads", "1", "-vf", f"{base},format=yuv420p"]
    part = tmp / f"p{k:03d}.mp4"
    PIECES.mkdir(parents=True, exist_ok=True)
    subprocess.run([*cmd, "-frames:v", str(n), *ENC, str(part)], check=True)
    shutil.move(str(part), piece)
    return piece, 1


def end_with_parent():
    """일꾼을 띄운 프로그램이 끝나면 일꾼도 끝낸다. 굽기를 도중에 끄면 일꾼은 그것을 모르고 만들던 조각을 마저 만든 뒤 계속 떠 있었다(2026-12-24 — 다른 세션이 찾아 알려 줌)."""
    threading.Thread(target=lambda: (multiprocessing.parent_process().join(), os._exit(1)), daemon=True).start()


def make_part(job):
    """장 조각 하나: 강조 전 영상에서 그 장을 무손실로 잘라 표시를 얹는다(일꾼 프로세스가 돈다). 돌려준다: (조각, 새로 만들었으면 1)."""
    ffmpeg, video, b0, b1, k, marks, font, tmp = job
    src = Path(tmp) / f"src{k:03d}.mp4"   # 그 장의 강조 전 영상(키프레임에서 무손실로 자름)
    subprocess.run([ffmpeg, "-v", "error", "-y", "-ss", f"{b0 + 0.001:.5f}", "-i", str(video), "-t", f"{b1 - b0 - 0.002:.5f}",
                    "-an", "-c", "copy", str(src)], check=True)
    return overlay(ffmpeg, src, round(b0 * FPS), round(b1 * FPS), marks, font, Path(tmp), k)


def shot_of(piece, f):
    """장 조각의 프레임 f를 뽑아 두는 자리(조각 옆)."""
    return piece.with_name(f"{piece.stem}_f{f:06d}.png")


def take_shots(ffmpeg, piece, frames):
    """장 조각에서 프레임 여럿을 조각을 한 번 풀면서 함께 뽑는다(이미 뽑아 둔 것은 건너뛴다). 표시마다 따로 뽑으면 그때마다 조각을 처음부터 다시 풀어,
    표시 173개인 편에서 한 장에 3.8초씩 11분이 들었다(2026-12-24 통합5). 돌려준다: 새로 뽑은 수."""
    new = sorted(f for f in frames if not shot_of(piece, f).exists())
    if not new: return 0
    with tempfile.TemporaryDirectory(dir=piece.parent) as d:
        # setpts: 고른 프레임의 시각을 1/FPS 간격으로 다시 매긴다 — 그대로 두면 ffmpeg가 사이를 같은 그림으로 채워 번호가 밀린다
        pick = "+".join(f"eq(n\\,{f})" for f in new)
        subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(piece), "-vf", f"select={pick},setpts=N/{FPS}/TB", str(Path(d) / "%05d.png")], check=True)
        got = sorted(Path(d).glob("*.png"))
        if len(got) != len(new): stop(f"{piece.name}: 확인 그림 {len(new)}장을 뽑으려 했는데 {len(got)}장이 나왔다(프레임 {new[0]}~{new[-1]})")
        for f, p in zip(new, got): shutil.move(str(p), shot_of(piece, f))
    return len(new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("config"); ap.add_argument("out")
    ap.add_argument("--구간", nargs=2, type=float, dest="span"); ap.add_argument("--확인", dest="check")
    ap.add_argument("--ffmpeg", default="ffmpeg")
    ap.add_argument("--일꾼", dest="workers", type=int, default=max(1, (os.cpu_count() or 3) // 3),
                    help="장 조각을 함께 만드는 프로세스 수(기본: 코어 수의 1/3 — 세 편을 함께 돌려도 코어를 넘지 않게)")
    a = ap.parse_args()
    video = Path(a.video); rec = video.parent.parent / "_작업" / "영상_자막_기록"
    srt, table = rec / f"{video.stem}.srt", rec / f"{video.stem}_시간표.md"
    for p in (video, srt, table, Path(a.config)):
        if not p.exists(): stop(f"{p}: 파일 없음")
    subs, slides = read_srt(srt), read_slides(table)
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    global ALIGN
    spoken = {m["문장"] for m in cfg["표시"] if m.get("문장")}
    ALIGN = [x for x in alignments() if any(s in x[1] for s in spoken)]   # 이 편의 문장이 든 글자 정렬만 든다 — 과정 전체(3,362개)를 들면 굽는 내내 300MB다
    marks = plan(cfg, subs, slides)
    for m in marks:
        m["_path"] = path(m)
        print(f"표시 {m['seed']}: {m['장']}장 {m['start']:.2f}~{m['end']:.2f}초 {m['모양']} {m.get('글', '')}")
    probe = probe_of(a.ffmpeg)
    total = duration(a.ffmpeg, video)
    parts = pieces(probe, video, read_rows(table), total)
    if a.span:   # 시험: 그 시각을 덮는 장 조각만
        parts = [x for x in parts if x[2] > a.span[0] and x[1] < a.span[1]]
        if not parts: stop("--구간이 영상 밖이다")
    t0, t1 = parts[0][1], parts[-1][2]
    font = ""   # 조각 이름의 글꼴 칸 — 글씨 모양을 뺀 뒤에도 비워 두어, 글씨가 없던 편의 장 조각 이름이 그대로 맞는다
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)   # 조각을 다 인코딩한 뒤 출력 폴더가 없어 멈추지 않게 미리 만든다
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        jobs = [(a.ffmpeg, str(video), b0, b1, k, marks, font, str(tmp)) for k, (first, b0, b1) in enumerate(parts)]
        with ProcessPoolExecutor(a.workers, initializer=end_with_parent) as ex:   # 장 조각은 서로 기대지 않는다 — 차례는 이어 붙일 때만 지킨다
            done = list(ex.map(make_part, jobs))
        files, made = [p for p, _ in done], sum(n for _, n in done)
        joined = tmp / "joined.mp4"; lst = tmp / "parts.txt"
        lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in files), encoding="utf-8")
        subprocess.run([a.ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)], check=True)
        subprocess.run([a.ffmpeg, "-v", "error", "-y", "-i", str(joined), "-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", str(video),
                        "-map", "0:v", "-map", "1:a", "-c", "copy", a.out], check=True)
    got = duration(a.ffmpeg, Path(a.out))
    if abs(got - (t1 - t0)) > 0.2: stop(f"{a.out}: 길이 {got:.2f}초가 기대 {t1 - t0:.2f}초와 다름")
    shots = 0
    if a.check:   # 확인 그림은 그 장 조각에서 뽑아 조각 옆에 보관한다 — 조각이 같으면 그림도 같으므로 다시 뽑지 않는다
        c = Path(a.check); c.mkdir(parents=True, exist_ok=True)
        want = {}   # 장 조각 번호 → [(그 조각 안의 프레임 번호, 표시 번호) …]
        for m in marks:
            t = min(m["start"] + DRAW + 0.1, m["end"])
            if not t0 <= t < t1: continue
            k = next(i for i, (_, b0, b1) in enumerate(parts) if b0 <= t < b1)
            want.setdefault(k, []).append((round(t * FPS) - round(parts[k][1] * FPS), m["seed"]))   # 조각은 영상 전체 프레임 round(b0·FPS)부터
        for k, items in want.items():
            shots += take_shots(a.ffmpeg, files[k], {f for f, _ in items})
            for f, seed in items: shutil.copyfile(shot_of(files[k], f), c / f"표시{seed:02d}.png")
    print(f"출력 {a.out} · 표시 {len(marks)}개 · 장 조각 {len(files)}개(새로 만든 것 {made}, 보관함 재사용 {len(files) - made})"
          + (f" · 확인 그림 새로 뽑음 {shots}" if a.check else ""))


if __name__ == "__main__":
    main()
