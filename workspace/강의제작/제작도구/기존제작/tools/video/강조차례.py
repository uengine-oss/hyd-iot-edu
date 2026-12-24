"""강조가 말에 맞춰 뜨고 지는 차례를 영상 없이 본다 — 새 표시가 뜨는 순간과 앞 표시만 남는 순간마다 화면에 떠 있는 표시를 그려, 그 말과 함께 장마다 그림 한 장으로 모은다.
언제: 강조 설정을 정하거나 고친 뒤, 영상을 굽기 전(비용 0). 강조미리보기.py는 한 장의 표시를 한꺼번에 그려 자리만 보인다 — 때가 맞는지, 앞 표시가 남아 있는지, 표시 없이 지나가는 말이 있는지는 여기서 본다.
명령: <py> workspace/강의제작/제작도구/기존제작/tools/video/강조차례.py <대본.md> <강조.json> <장그림 폴더(s-NN.png)> <출력 폴더> --voice <음성 ID> [--장 5,8-12]

- 출력 c-NN.png(아홉 칸이 넘으면 c-NN_1.png, c-NN_2.png …): 칸은 말하는 차례다. 파란 낱말을 말하는 순간 새 표시가 그려지고, 회색 「(표시 없음)」은 그다음 표시까지 표시 없이 지나가는 말이다.
  「남은 표시」 칸은 몇 개가 지워지고 앞의 것만 1초 넘게 남은 때다 — 남은 것이 그때 하는 말과 다른 것을 가리키지 않는지 본다(복습 온톨로지 편 7장은 「거꾸로 따라갔죠」를 말하는 3초 동안 바로 가는 화살표만 남아 있었다).
- 때는 산 음성의 글자 시각에 쉼_저장의 쉼을 더해 낸다. 음성이 없는 장은 글자 수로 어림하고(1초에 5.3자), 쉼이 적히지 않은 장은 문장 사이를 짧게(1)로 두며, 어느 장이 그런지 찍는다.
- 글로도 찍는다: 떠 있는 때가 1초가 안 되는 표시, 다섯 이상 함께 떠 있는 때. 고칠지는 그림을 보고 정한다.
"""
import argparse, json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
_argv, sys.argv = sys.argv, sys.argv[:1]
import 쉼옮기기 as breath, 강조표시 as E  # noqa: E402
sys.argv = _argv
tool, E.SS = breath.tool, 0.5   # 작은 칸으로 볼 그림이라 960×540에 그린다(영상처럼 두 배로 그리면 한 편에 십 분이 넘는다)
W, H, 글높이, 열, 쪽 = 640, 360, 132, 3, 9   # 칸 크기 · 말 자리 · 한 줄의 칸 수 · 그림 한 장의 칸 수


def 글꼴(n, b=False): return ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf" if b else "C:/Windows/Fonts/malgun.ttf", n)


def 때(대본, voice):
    """장 → (문장들, 문장 시작 초, 장 길이, 낱말의 시각을 내는 함수)"""
    쉼초, out, 어림, 쉼없음 = {0: 0.0, 1: tool.a.pause_short, 2: tool.a.pause_mid, 3: tool.a.pause_long}, {}, [], []
    for f, last, x in tool.slides_text(대본):
        js = tool.CACHE / f"{tool.cache_key(x, voice, tool.a.model, tool.a.speed)}.json"
        if js.exists():
            al = json.loads(js.read_text(encoding="utf-8")); full, st, 끝 = "".join(al["characters"]), al["character_start_times_seconds"], al["character_end_times_seconds"][-1]
        else:
            full, st, 끝 = x, [i / 5.3 for i in range(len(x))], len(x) / 5.3; 어림.append(f)
        ss = breath.sentences(x); p = tool.BDIR / f"{tool.breath_key(ss)}.json"; v = json.loads(p.read_text(encoding="utf-8")).get("쉼") if len(ss) > 1 and p.exists() else None
        if v is None: v = [1] * (len(ss) - 1); 쉼없음 += [f] if len(ss) > 1 else []
        at, 밀림, 자리, 시작 = 0, 0.0, [], []
        for i, s in enumerate(ss):
            k = full.find(s, at)
            if k < 0: sys.exit(f"{대본.name} {f}장: 음성의 글에서 문장을 찾지 못함 — {s[:40]}")
            자리.append((k, 밀림)); 시작.append(st[k] + 밀림); at = k + len(s)
            if i < len(v): 밀림 += 쉼초[v[i]]
        for n in {f, last}:   # 간지와 설명 장이 한 구획이면 두 장이 같은 때를 쓴다
            out[n] = (ss, 시작, 끝 + 밀림, lambda i, w, 자리=자리, ss=ss, st=st: st[자리[i][0] + ss[i].index(w)] + 자리[i][1])
    if 어림: print("음성이 없어 글자 수로 어림한 장:", 어림)
    if 쉼없음: print("쉼이 적히지 않아 짧게(1)로 둔 장:", 쉼없음)
    return out


def 줄들(d, 조각, w, f):
    out, 폭 = [[]], 0
    for t, c in 조각:
        q = d.textlength(t, font=f)
        if 폭 + q > w and out[-1]: out.append([]); 폭 = 0
        out[-1].append((t, c)); 폭 += q
    return out


def 칸그림(base, ms, 묶음, g, ss, 시작):
    """묶음(같은 순간에 뜨는 표시들, 또는 앞 표시만 남은 때의 {"남음": 시각}) 하나의 칸."""
    f1, f2 = 글꼴(19, True), 글꼴(16); b = 묶음[g]; 남음 = b[0].get("남음"); t = 남음 or b[-1]["t0"] + E.DRAW + 0.01; 보임 = [m for m in ms if m["t0"] < t < m["t1"]]
    im = base.copy()
    for m in 보임: E.draw_mark(im, m, 1.0, 255)
    칸 = Image.new("RGB", (W, H + 글높이), "white"); 칸.paste(im.convert("RGB").resize((W, H), Image.LANCZOS), (0, 0)); d = ImageDraw.Draw(칸)
    d.rectangle([0, 0, W - 1, H - 1], outline=(190, 198, 208)); s, 조각, at, y = ss[b[0]["i"]], [("(남은 표시) ", 0)] if 남음 else [], 0, H + 4
    for k, w in sorted((s.index(m["낱말"]), m["낱말"]) for m in b if not 남음 and m["문장"] == s):
        if k >= at: 조각 += [(c, 0) for c in s[at:k]] + [(c, 1) for c in w]; at = k + len(w)
    d.text((4, y), f"{t:.0f}초", font=f2, fill=(120, 130, 145))
    for 줄 in 줄들(d, 조각 + [(c, 0) for c in s[at:]], W - 60, f1)[:3]:
        x = 52
        for c, k in 줄: d.text((x, y), c, font=f1, fill=(20, 95, 200) if k else (30, 40, 55)); x += d.textlength(c, font=f1)
        y += 25
    다음 = next((x[0]["i"] for x in 묶음[g + 1:] if "남음" not in x[0]), len(ss))
    빈말 = [ss[j] for j in range(b[0]["i"] + 1, 다음) if not any(m["t0"] <= 시작[j] + 0.2 < m["t1"] for m in ms)]
    for j, 줄 in enumerate(줄들(d, [(c, 0) for c in "(표시 없음) " + " ".join(빈말)], W - 8, f2)[:2] if 빈말 else []):
        d.text((4, max(y, H + 82) + 21 * j), "".join(c for c, _ in 줄), font=f2, fill=(150, 158, 170))
    return 칸, 보임, t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("script", "config", "slides", "out"): ap.add_argument(x, type=Path)
    ap.add_argument("--voice", required=True); ap.add_argument("--장", dest="only", default="")
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    장들 = {n for x in a.only.split(",") if x for n in range(int(x.split("-")[0]), int(x.split("-")[-1]) + 1)}
    표, by = 때(a.script, a.voice), {}
    for i, m in enumerate(json.loads(a.config.read_text(encoding="utf-8"))["표시"], 1): by.setdefault(m["장"], []).append(dict(m, seed=i))
    for n, ms in sorted(by.items()):
        if 장들 and n not in 장들: continue
        ss, 시작, 끝, 시각 = 표[n]
        for m in ms:
            if m["문장"] not in ss: sys.exit(f"{n}장: 표시의 문장이 대본에 없다(강조좌표.py --검사로 본다) — {m['문장'][:50]}")
            m["i"] = ss.index(m["문장"]); m["t0"] = 시각(m["i"], m["낱말"]); m["_path"] = E.path(m)
            m["t1"] = 시작[ss.index(m["끝문장"])] if m.get("끝문장") else 끝 + (1.5 if m.get("장끝까지") else 0)
            if m["t1"] - m["t0"] < 1: print(f"{n}장: {m['t1'] - m['t0']:.1f}초만 떠 있음 — {m.get('대상', m['낱말'])}")
        ms.sort(key=lambda m: m["t0"]); 묶음 = []
        for m in ms:
            if 묶음 and m["t0"] - 묶음[-1][0]["t0"] < 0.35: 묶음[-1].append(m)
            else: 묶음.append([m])
        뜸 = [b[0]["t0"] for b in 묶음]
        for t in sorted({m["t1"] for m in ms}):   # 몇 개가 지워지고 앞의 것만 남아, 1초 안에 새 표시도 없는 때
            if any(m["t0"] < t and m["t1"] > t + 1 for m in ms) and not any(t - 0.35 < x < t + 1 for x in 뜸):
                묶음.append([{"남음": t + 0.5, "t0": t, "i": max(i for i, s in enumerate(시작) if s <= t + 0.05)}])
        묶음.sort(key=lambda b: b[0]["t0"])
        base = Image.open(a.slides / f"s-{n:02d}.png").convert("RGBA").resize((E.W // 2, E.H // 2), Image.LANCZOS); E.on_paper(ms, E.paper(base)); 칸들 = []
        for g in range(len(묶음)):
            칸, 보임, t = 칸그림(base, ms, 묶음, g, ss, 시작); 칸들.append(칸)
            if len(보임) > 4: print(f"{n}장 {t:.0f}초: {len(보임)}개가 함께 떠 있음 — " + " · ".join(m.get("대상", m["낱말"]) for m in 보임))
        앞말 = " ".join(ss[:ms[0]["i"]]); 쪽수 = -(-len(칸들) // 쪽)
        for old in a.out.glob(f"c-{n:02d}*.png"): old.unlink()   # 칸 수가 바뀌면 앞에 만든 쪽이 남는다
        for p in range(쪽수):
            한 = 칸들[p * 쪽:(p + 1) * 쪽]; 판 = Image.new("RGB", (W * 열 + 8 * (열 - 1), (H + 글높이) * -(-len(한) // 열) + 34), "white")
            머리 = f"{n}장" + (f" ({p + 1}/{쪽수})" if 쪽수 > 1 else "") + (f" · 첫 표시 앞의 말: {앞말}"[:110] if 앞말 and not p else "")
            ImageDraw.Draw(판).text((4, 5), 머리, font=글꼴(19, True), fill=(30, 40, 55))
            for j, 칸 in enumerate(한): 판.paste(칸, ((j % 열) * (W + 8), 34 + (j // 열) * (H + 글높이)))
            판.save(a.out / (f"c-{n:02d}.png" if 쪽수 == 1 else f"c-{n:02d}_{p + 1}.png"))
    print(f"차례 그림 {len([n for n in by if not 장들 or n in 장들])}장 → {a.out}")


if __name__ == "__main__":
    main()
