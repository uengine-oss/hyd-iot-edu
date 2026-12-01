"""합본의 몇 자리에서 소리를 받아 적고(이 PC의 무료 받아쓰기) 그 자리의 프레임을 한 장에 모은다 — 말을 덜어 낸 자리가 끊기거나 겹치지 않고 이어지는지,
고친 말이 그 시각 화면과 맞는지 볼 때(영상 길 17, 촬영준비 길 7).
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 자리확인.py <합본 폴더 이름> (--덜기 | <자리.json>) [--출력 <폴더>]
  --덜기: 합성 기록(verification.json segments.cut) 가운데 why에 「덜기」가 든 빼기마다 — 소리는 앞 말 끝 7초 전(적어도 뺀 자리 4초 전)부터 뒤 말 머리 6초 뒤까지이고
          뺀 자리에 ‖를 찍는다. 그림은 뺀 자리 앞 0.5 · 0.1초와 뒤 0.1 · 0.5 · 1.5초다.
  자리.json = [{"이름": 그림 이름, "소리": [처음, 끝], "그림": [시각, …]}] — 시각은 합본 초(수)이거나 「<큐 id>[.끝|.앞][±초]」(그 큐의 말 시작 · 말 끝 ·
          바로 앞 큐의 말 끝에서 몇 초)다. 예: {"이름": "wo1052_첫문장", "소리": ["wo1052-2", "wo1052+9"], "그림": ["wo1052+0.2", "wo1052+2"]}.
남기는 것: <출력>(기본 <work>/<합본>/덜기이음 또는 자리확인)/<자리>.jpg(그림마다 왼쪽 위에 합본 시각). 받아쓰기는 화면에 찍는다 — 자리마다 낱말을 잇고,
  첫 낱말과 0.9초 넘게 쉰 뒤의 낱말 앞에 합본 시각을 붙인다.
멈추는 때: 합본 · 합성 기록이 없음, 자리.json의 큐가 합성 기록에 없음, 시각 꼴을 모름, 받아쓰기 환경이 없음(common.py)."""
import json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding='utf-8')
from common import WORK, ffmpeg, transcribe


def fail(msg):
    sys.exit(f'자리 확인 멈춤: {msg}')


mmss = lambda x: f'{int(x // 60)}:{x % 60:05.2f}'


def main(argv):
    out = None
    if '--출력' in argv:
        k = argv.index('--출력'); out = Path(argv[k + 1]); argv = argv[:k] + argv[k + 2:]
    if len(argv) != 2:
        sys.exit(__doc__)
    D = WORK / argv[0]
    if not (D / 'verification.json').is_file():
        fail(f'합성 기록이 없다: {D / "verification.json"}')
    V = json.loads((D / 'verification.json').read_text(encoding='utf-8'))
    mp4 = D / V['output']
    s2 = lambda t: (lambda m, s: int(m) * 60 + float(s))(*t.split(':'))
    sp = {r['id']: (s2(r['speech'][0]), s2(r['speech'][1])) for r in V['cue_timeline']}
    speech = sorted((s, e, i) for i, (s, e) in sp.items())

    def when(x):
        if isinstance(x, (int, float)):
            return float(x)
        m = re.fullmatch(r'([^.+\-\s]+)(?:\.(끝|앞))?([+-]\d+(?:\.\d+)?)?', str(x).strip())
        if not m:
            fail(f'시각 꼴을 모른다: {x} — 합본 초나 「<큐 id>[.끝|.앞][±초]」')
        cid, which, off = m.groups()
        if cid not in sp:
            fail(f'합성 기록에 큐 {cid}가 없다')
        s, e = sp[cid]
        base = e if which == '끝' else (max(ee for ss, ee, _ in speech if ee <= s + 0.01) if which == '앞' else s)
        return base + float(off or 0)

    sites = []                                          # (이름, 소리 처음, 소리 끝, [그림 시각], 표시 시각 | None, 머리 글)
    if argv[1] == '--덜기':
        out = out or D / '덜기이음'
        for seg in V['segments']:
            for c in seg.get('cut', []):
                if '덜기' not in (c.get('why') or ''):
                    continue
                at = s2(c['at'])
                prev = [x for x in speech if x[0] < at - 0.05]
                nxt = [x for x in speech if x[0] >= at - 0.05]
                a0 = min(max(0.0, (prev[-1][1] if prev else at) - 7), at - 4)
                a1 = (nxt[0][0] + 6) if nxt else at + 6
                head = (f"{seg['segment']} {c['at']} ({(c.get('why') or '')[:40]}) 앞 말 {prev[-1][2] if prev else '-'} 끝 {prev[-1][1] if prev else 0:.1f}"
                        f" · 뒤 말 {nxt[0][2] if nxt else '-'} 머리 {nxt[0][0] if nxt else 0:.1f} · 뺀 자리 {at:.1f}")
                sites.append((f"{seg['segment']}_{c['from']:.0f}", a0, a1, [at + dt for dt in (-0.5, -0.1, 0.1, 0.5, 1.5)], at, head))
        if not sites:
            fail('합성 기록에 「덜기」 빼기가 없다')
    else:
        out = out or D / '자리확인'
        for s in json.loads(Path(argv[1]).read_text(encoding='utf-8')):
            a0, a1 = when(s['소리'][0]), when(s['소리'][1])
            sites.append((s['이름'], a0, a1, [when(x) for x in s['그림']], None, f"{s['이름']} (소리 {mmss(a0)} ~ {mmss(a1)})"))
    out.mkdir(parents=True, exist_ok=True)
    FF = ffmpeg()
    for name, a0, a1, shots, _, _ in sites:
        subprocess.run([FF, '-v', 'error', '-y', '-ss', f'{a0:.3f}', '-to', f'{a1:.3f}', '-i', str(mp4), '-vn', '-ac', '1', '-ar', '16000', str(out / f'{name}.wav')], check=True)
        tiles = []
        for x in shots:
            f = out / '_t.jpg'
            subprocess.run([FF, '-v', 'error', '-y', '-ss', f'{x:.3f}', '-i', str(mp4), '-frames:v', '1', str(f)], check=True)
            im = Image.open(f).convert('RGB').resize((960, 540)); f.unlink()
            dr = ImageDraw.Draw(im); dr.rectangle((0, 0, 150, 26), fill='black'); dr.text((6, 6), mmss(x), fill='yellow')
            tiles.append(im)
        cols = 3 if len(tiles) > 4 else 2
        sheet = Image.new('RGB', (960 * cols, 540 * ((len(tiles) + cols - 1) // cols)), 'white')
        for k, im in enumerate(tiles):
            sheet.paste(im, ((k % cols) * 960, (k // cols) * 540))
        sheet.save(out / f'{name}.jpg', quality=85)
    words = transcribe([out / f'{name}.wav' for name, *_ in sites])
    for name, a0, a1, shots, mark, head in sites:
        line, last, marked = '', None, mark is None
        for w, s, e in words[str(out / f'{name}.wav')]:
            if not marked and a0 + s >= mark:
                line += ' ‖'; marked = True
            if last is None or s - last > 0.9:
                line += (f' [쉼 {s - last:.1f}초]' if last is not None else '') + f' ({mmss(a0 + s)})'
            line += f' {w.strip()}'
            last = e
        print(f'== {head}\n  {(line + ("" if marked else " ‖")).strip()}')
    print(f'그림 · 소리: {out}')


if __name__ == '__main__':
    main(sys.argv[1:])
