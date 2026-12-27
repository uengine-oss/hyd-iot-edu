# -*- coding: utf-8 -*-
"""찍은 take 하나를 말의 시각에 맞춰 들여다본다. 다시 찍거나 시간고침.py로 때를 고치기 전에 어디를 얼마나 고칠지 고를 때 쓴다.
  <py> take보기.py 큐 <take> <큐 id …>                       한 큐 안에서 말의 구절 · 누르기 · 강조 · 화면이 선 때를 시각순으로
  <py> take보기.py 장면 <낼 그림> <take> <초,초,…> [--칸 3] [--자름 x,y,w,h] [--강조]   그 시각들의 녹화 장을 늘어놓는다. --강조면 그때 떠 있을 강조와 화살표를 합성기와 같은 함수로 얹는다(녹화한 장에는 없다) — 고친 강조가 제자리에 오는지 합치기 전에 본다
  <py> take보기.py 빈틈 <take 꼴 …> [--초 3]                 말이 끝난 뒤 다음 말까지 말 없이 흐르는 자리와, 그동안 화면이 섰는지
  <py> take보기.py 검사 <take 꼴 …> [--그림 <낼 그림>]       합치기 전에 — 누르는 순간 화살표가 그 자리에 있나 · 끄는 화살표가 물체와 함께 가나 · 강조가 떠 있는 동안 상자 속 화면이 딴것으로 바뀌나.
      앞의 둘은 걸리면 결함이다. 셋째는 토큰이 도착하거나 글을 치는 자리도 걸리니 --그림으로 뜰 때 · 바뀐 뒤 · 꺼질 때를 보고 가른다(시계가 울려 그림이 옆으로 밀렸는데 네모만 남은 것을 이렇게 찾는다)"""
import glob, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
뿌리 = Path(__file__).resolve().parents[6]; W = 뿌리 / '작업/촬영/bpmn'; 음성 = Path(__file__).resolve().parents[1] / '음성'
읽기 = lambda p: json.loads(p.read_text(encoding='utf-8'))      # noqa: E731


def 값(a, 이름, 없으면):
    if 이름 not in a: return 없으면
    i = a.index(이름); v = a[i + 1]; del a[i:i + 2]; return v


def 큐(a):
    t = 읽기(W / a[0] / 'timing.json'); A = t['actions']
    for q in a[1:]:
        x = next(v for v in A if v['id'] == q); i = A.index(x); 다음 = A[i + 1]['time'] if i + 1 < len(A) else t['duration']; al = 읽기(음성 / f'{q}.json')['alignment']; 글 = ''.join(al['characters']); L = []
        for m in re.finditer(r'[^.?!,]+[.?!,]?', 글):
            if m[0].strip(): L.append((x['time'] + 1000 * al['character_start_times_seconds'][m.start()], '말   ' + m[0].strip()))
        L += [(x['time'] + x['duration'], '말 끝'), (x['actionEnd'], '조작 끝')] + [(c['time'], '누르기') for c in t['clicks'] if x['time'] <= c['time'] < 다음]
        L += [(h['start'], f"강조 {h['shape']} {h['rects'][0]} ~{h['end'] / 1000:.1f} {h['endBy']}") for h in t['highlights'] if h['cue'] == q]
        F = [f['time'] for f in t['frames'] if x['time'] <= f['time'] <= 다음]; L += [(p, f'(화면 섬 {(n - p) / 1000:.1f}초)') for p, n in zip(F, F[1:] + [다음]) if n - p > 700]
        print(f"── {q} {x['time'] / 1000:.1f} ~ {다음 / 1000:.1f}")
        for s, v in sorted(L, key=lambda v: v[0]): print(f'  {s / 1000:7.2f}  {v}')


def 얹기(im, j, p, ms):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '포털/촬영도구'))
    from encode import ARROW_CSS, arrow, mark_patch, on_paper, pointer_at
    배 = p.get('scale') or 1.25
    for h in j['highlights']:
        if h['start'] <= ms < h['end']: 판, 자리 = mark_patch(h['shape'], h['rects'], 배); im.paste(판.convert('RGB') if h['shape'] == 'band' else 판, 자리, on_paper(판, im.crop((*자리, 자리[0] + 판.width, 자리[1] + 판.height))) if h['shape'] == 'band' else 판)
    x, y = pointer_at(ms, j['motions'], (p['x'], p['y'])); 화살 = arrow(배, ARROW_CSS); im.paste(화살, (round(x * 배), round(y * 배)), 화살)


def 장면(a):
    from PIL import Image, ImageDraw, ImageFont
    강조 = '--강조' in a and not a.remove('--강조'); 칸 = int(값(a, '--칸', 3)); 자름 = 값(a, '--자름', None); 낼, take, 초 = a[0], a[1], [float(v) for v in a[2].split(',')]; j = 읽기(W / take / 'timing.json'); F = j['frames']; 글 = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17); L = []
    for s in 초:
        x = [v for v in F if v['time'] <= s * 1000][-1]; im = Image.open(W / take / x['file']).convert('RGB')
        if 강조: 얹기(im, j, 읽기(W / take / 'pointer-start.json'), s * 1000)
        if 자름: l, t, w, h = map(int, 자름.split(',')); im = im.crop((l, t, l + w, t + h))
        L.append((s, x['time'], im))
    w = 1920 // 칸; h = round(w * L[0][2].height / L[0][2].width); S = Image.new('RGB', (w * 칸, (h + 24) * ((len(L) + 칸 - 1) // 칸)), 'white'); d = ImageDraw.Draw(S)
    for i, (s, ms, im) in enumerate(L): x, y = (i % 칸) * w, (i // 칸) * (h + 24); S.paste(im.resize((w - 4, h - 2), Image.LANCZOS), (x, y + 22)); d.text((x + 4, y + 1), f'{take} {s:.2f}초 ({ms / 1000:.2f})', font=글, fill=(20, 60, 140))
    S.save(낼, quality=86); print(낼, S.size)


def 빈틈(a):
    초 = float(값(a, '--초', 3)); n = 0
    for d in sorted(Path(p) for g in a for p in glob.glob(str(W / g))):
        if not (d / 'timing.json').is_file(): continue
        n += 1; t = 읽기(d / 'timing.json'); A = t['actions']
        for x, 뒤 in zip(A, A[1:] + [{'time': t['duration']}]):
            s, e = x['time'] + x['duration'], 뒤['time']
            if (e - s) / 1000 < 초: continue
            F = [f['time'] for f in t['frames'] if s <= f['time'] <= e]; 선 = max((q - p, p) for p, q in zip([s] + F, F + [e])); 눌 = [round(c['time'] / 1000, 1) for c in t['clicks'] if s < c['time'] < e]
            print(f"{d.name} {x['id']} 뒤 {(e - s) / 1000:.1f}초 ({s / 1000:.1f} ~ {e / 1000:.1f})  누르기 {눌 or '없음'}  화면이 가장 오래 선 자리 {선[0] / 1000:.1f}초({선[1] / 1000:.1f}부터)")
    assert n, f'그런 take가 없다: {a}'


def 검사(a):
    import bisect
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    그림 = 값(a, '--그림', None); 폴더 = sorted({Path(p) for g in a for p in glob.glob(str(W / g)) if (Path(p) / 'timing.json').is_file()}); assert 폴더, f'그런 take가 없다: {a}'; 결함, 볼것 = 0, []
    for d in 폴더:
        j = 읽기(d / 'timing.json'); M = sorted(j['motions'], key=lambda m: m['start']); F = j['frames']; T = [f['time'] for f in F]; 배 = 읽기(d / 'pointer-start.json').get('scale') or 1.25; 기억 = {}
        for c in j['clicks']:
            m = next((m for m in reversed(M) if m['start'] <= c['time']), None)
            if m and not m.get('path') and (c['time'] < m['end'] - 20 or abs(m['x'] - c['x']) + abs(m['y'] - c['y']) > 12): 결함 += 1; print(f"✗ {d.name} {c['time'] / 1000:.2f}초 누를 때 화살표가 아직 그 자리에 없다")
        for m in M:
            if m.get('path') and abs(m['path'][0][0] - m['start']) > 5: 결함 += 1; print(f"✗ {d.name} {m['start'] / 1000:.2f}초 끄는 화살표가 물체와 {(m['path'][0][0] - m['start']) / 1000:+.1f}초 어긋난다 — 시간고침.py <take> <새 take>")
        def 작게(ms, 틀):
            f = F[max(0, bisect.bisect_right(T, ms) - 1)]['file']
            if f not in 기억: im = Image.open(d / f); im.draft('L', (960, 540)); 기억[f] = np.asarray(im.convert('L').resize((960, 540)), dtype=np.int16); len(기억) > 6 and 기억.pop(next(iter(기억)))
            return f, 기억[f][틀[1]:틀[3], 틀[0]:틀[2]]
        for h in j['highlights']:
            x, y, w, g = h['rects'][0]; 틀 = [int(max(0, x * 배 / 2)), int(max(0, y * 배 / 2)), int(min(960, (x + w) * 배 / 2 + 1)), int(min(540, (y + g) * 배 / 2 + 1))]
            if h['end'] - h['start'] < 900 or 틀[2] - 틀[0] < 6 or 틀[3] - 틀[1] < 5: continue
            처음, 앞 = 작게(h['start'] + 250, 틀); 때 = next((ms for ms in np.arange(h['start'] + 500, h['end'] - 200, 400) for f, 뒤 in [작게(ms, 틀)] if f != 처음 and (abs(뒤 - 앞) > 45).mean() > .1), None)
            if 때 is not None and h['end'] - 때 > 500: 볼것.append((d, h, 때, 배)); print(f"? {d.name} {h['cue']} {h['start'] / 1000:.1f} ~ {h['end'] / 1000:.1f}초 강조 — {때 / 1000:.1f}초에 상자 속이 바뀐다")
    print(f'take {len(폴더)} · 결함 {결함} · 그림으로 볼 것 {len(볼것)}')
    if 그림 and 볼것:
        글 = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17); P = Image.new('RGB', (1920, 362 * len(볼것)), 'white')
        for i, (d, h, 때, 배) in enumerate(볼것):
            x, y, w, g = [v * 배 for v in h['rects'][0]]; l, t0 = int(min(max(0, x + w / 2 - 320), 1280)), int(min(max(0, y + g / 2 - 180), 720)); F = 읽기(d / 'timing.json')['frames']
            for k, ms in enumerate((h['start'] + 250, 때 + 700, h['end'] - 200)):
                im = Image.open(d / [f for f in F if f['time'] <= ms][-1]['file']).convert('RGB').crop((l, t0, l + 640, t0 + 360)); e = ImageDraw.Draw(im); e.rectangle([x - l - 5, y - t0 - 5, x + w - l + 5, y + g - t0 + 5], outline=(230, 30, 30), width=3); e.text((6, 4), f'{d.name} {h["cue"]} {ms / 1000:.1f}초', font=글, fill=(0, 60, 160)); P.paste(im, (k * 640, i * 362))
        P.save(그림, quality=86); print(그림, P.size)
    if 결함: sys.exit(1)


if __name__ == '__main__':
    할일 = {'큐': 큐, '장면': 장면, '빈틈': 빈틈, '검사': 검사}
    if len(sys.argv) < 3 or sys.argv[1] not in 할일: sys.exit(__doc__)
    할일[sys.argv[1]](sys.argv[2:])
