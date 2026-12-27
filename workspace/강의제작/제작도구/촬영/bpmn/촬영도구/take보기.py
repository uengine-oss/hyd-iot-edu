# -*- coding: utf-8 -*-
"""찍은 take 하나를 말의 시각에 맞춰 들여다본다. 다시 찍거나 시간고침.py로 때를 고치기 전에 어디를 얼마나 고칠지 고를 때 쓴다.
  <py> take보기.py 큐 <take> <큐 id …>                       한 큐 안에서 말의 구절 · 누르기 · 강조 · 화면이 선 때를 시각순으로
  <py> take보기.py 장면 <낼 그림> <take> <초,초,…> [--칸 3] [--자름 x,y,w,h]   그 시각들의 녹화 장을 늘어놓는다(강조와 화살표는 합칠 때 얹으므로 없다)
  <py> take보기.py 빈틈 <take 꼴 …> [--초 3]                 말이 끝난 뒤 다음 말까지 말 없이 흐르는 자리와, 그동안 화면이 섰는지"""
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


def 장면(a):
    from PIL import Image, ImageDraw, ImageFont
    칸 = int(값(a, '--칸', 3)); 자름 = 값(a, '--자름', None); 낼, take, 초 = a[0], a[1], [float(v) for v in a[2].split(',')]; F = 읽기(W / take / 'timing.json')['frames']; 글 = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17); L = []
    for s in 초:
        x = [v for v in F if v['time'] <= s * 1000][-1]; im = Image.open(W / take / x['file']).convert('RGB')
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


if __name__ == '__main__':
    할일 = {'큐': 큐, '장면': 장면, '빈틈': 빈틈}
    if len(sys.argv) < 3 or sys.argv[1] not in 할일: sys.exit(__doc__)
    할일[sys.argv[1]](sys.argv[2:])
