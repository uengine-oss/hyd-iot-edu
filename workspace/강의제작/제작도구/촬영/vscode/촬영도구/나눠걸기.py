"""나눠걸기 — 말 없이 찍은(또는 묶은) take에서, 한 구절에 몰려 찍힌 조작을 여러 구절에 나눠 걸고, 다음 말까지 남는 강조를 앞 말 끝에서 걷은 새 take를 만든다. 다시 찍지 않는다.
언제: 조작은 다 찍혀 있는데 단계표 한 줄이 여러 순간을 한 구절에 몰아 담아, 단계표의 구절만 바꿔 다시 묶는 것(`단계실행.mjs 묶기`)으로는 말과 맞지 않을 때. 2회차 06-1의
  `편집기 찾기`가 그랬다 — 찾기 칸이 뜨고 글이 써지고 닫히기까지 1.5초인데, 「찾기 칸에 HYD-04를 적고」라는 말은 5초 뒤에 나와 그때 화면에 칸이 없었다.
사용: PYTHONUTF8=1 <py> 나눠걸기.py <편 폴더> [<새 take> …]      편 폴더의 나눔.json에 적힌 새 take를 만든다(이름을 주면 그것만). 이미 있으면 멈춘다.
      PYTHONUTF8=1 <py> 나눠걸기.py --칸 <take> <시작 ms> <끝 ms> <그림.png> [x0,y0,x1,y1]      그 사이 화면 조각(기본은 찾기 칸 자리)이 바뀐 때를 녹화 시각과 함께 늘어놓는다(「때」를 정하는 그림)
나눔.json: {"<새 take>": {"원래": "<묶은 take — 묶지 않아도 되면 찍은 take>",
    "나눔": [[큐, 녹화 ms, 구절], …]     그 녹화 때부터를 그 구절에서 시작한다. 때는 화면이 바뀌기 바로 앞이다. 답을 치고 곧바로 누른 엔터에는 쓰지 않는다 — 바로 뒤가
                                       기다림이라 맞추기가 멈춤을 엔터 뒤로 넘겨, 답을 다 읽기 전에 채점이 나온다(7회차 qz-05a). 그때는 「붙들기」로 엔터 앞 화면을 붙든다.
    "걷기": [[큐, 그 큐의 몇 번째 강조(1부터), 구절], …]     그 강조를 그 구절에서 걷는다(원래 끝나던 때보다 앞이어야 한다).
    "당기기": [녹화 ms, …]     그 때 바로 앞 0.1초 안에 바뀐 프레임을 조금 앞으로 당긴다. 맞추기가 「멈출 자리가 서 있지 않다」로 멈춘 닻(구간 끝, 명령이 도는 동안의 구절)의 때를 적는다 —
                                       터미널 출력이나 탭 이름이 마침 그 앞에서 바뀌었을 뿐이면 다시 찍지 않는다. 「나눔」의 때는 저절로 당긴다.
    "칸": [[큐, 그 큐의 몇 번째 강조(1부터), [x, y, 폭, 높이]], …]     그 강조의 자리를 바꾼다(take timing.json highlights의 rects와 같은 화면 px, 자리가 여럿인 강조에는 쓰지 않는다). 녹화 때
                                       짚은 글이 낱말 중간에서 끊겼을 때 쓴다 — 5회차는 「"average": 65.」로 찍어 노란 표시가 65.6의 6을 빠뜨렸다.
    "빠르게": [[녹화 ms, 녹화 ms, 배], …]     그 사이(터미널 · 편집기를 굴리는 동안)를 그 배로 빨리 지나가게 한다. 굴리기가 말보다 길어 「여기 HYD-01」이라고 할 때 화면이 아직
                                       올라가는 중인 자리에 쓴다(2회차 07 wn-06b — 줄 예순을 올리는 데 7초). 도구가 굴린 시간만 줄인다 — Codex 답 · 실행을 기다린 시간에는 쓰지 않는다(「영상」 「기다림」 — 말 없이 오래 멈춘 로딩은 합성에서 자른다).
    "건너뛰기": [[녹화 ms, 녹화 ms], …]      앞 때의 화면에서 뒤 때로 바로 잇는다. 두 때의 화면이 같아야 한다(커서 말고) — 도구의 「터미널 맨 아래로 → 터미널 굴리기」가 볼 자리를 지나 맨 아래까지
                                       내려갔다가 다시 올라온 자리에 쓴다(2회차 07 · 07덧 — 말이 나올 때 엉뚱한 질문의 결과가 보였다). 그 사이에 있던 구절 · 실행 · 화면 섬 닻은 없애고, 그 사이에 시작하던 큐는 이은 자리에서 시작한다.
    "기다림": [[녹화 ms, 녹화 ms], …]      말 없이 Codex 답이나 명령을 기다리는 동안의 가운데를 덜어 낸다(「영상」 「기다림」). 두 때의 화면은 달라도 된다 — 진행 줄이 앞으로 건너뛴 것처럼 보인다.
                                       보냄 · 엔터 · 기다림 시작 뒤, 답 끝 · 화면 섬 앞이어야 하고 그 사이에 다른 닻 · 화살표 이동 · 강조가 없어야 한다. 때는 기다림줄이기.py가 정한다.
    "글 지도": [[녹화 ms, 칸(codex · terminal …), "글", [x, y, 폭, 높이]], …]      녹화기가 글 지도를 남기지 않은 때 — 답을 기다리는 동안 지나간 줄 — 의 글을 손으로 잰 자리(프레임 px)로 더한다. 짚기.json이 그 글을 짚을 수 있게 된다
                                       (7회차 my-08a — 노션을 찾아 읽은 줄과 스킬을 읽은 줄이 1.5초 뒤에 접혔다. 붙들기로 그 화면을 멈춰 두고 짚었다). 같은 칸의 앞 글은 낡았으니 그때부터는 걷는다.
    "붙들기": [[녹화 ms, 더 멈출 ms], …]      그 때의 화면을 그만큼 더 멈춰 둔다. 명령이 도는 동안 읽을 줄이 말보다 먼저 위로 밀려 올라가는 자리에 쓴다(6회차 sv-04b — 「제일 먼저 부른 도구가」라고 할 때
                                       그 줄이 이미 없었다. 맞추기는 답이 끝나기 전 기다림에 구절을 걸지 못한다). 화살표가 움직이는 때는 안 된다. 뒤에 남는 말 없는 기다림은 기다림줄이기.py가 덜어 낸다.
                                       위 칸들의 때는 모두 줄이거나 붙들기 전 녹화 시각으로 적는다.
  }}
하는 일: 구절마다 phrase 닻(ctrl.mjs 머리말 「말 없는 take의 꼴」)을 그 녹화 때에 더한다. 맞추기가 멈춰 늘리려면 그 앞 화면이 서 있어야 하므로, 그 앞 STILL 안의 프레임은 시각을 조금(0.1초 안) 당긴다.
  프레임 그림은 원래 take를 가리킨다. 한 일은 timing.json 「나눠걸기」에 남는다. 다시 묶을 때는 원래 take를 묶은 뒤 이 도구를 다시 돌린다.
멈추는 때: 건너뛸 두 때의 화면이 다르거나 그 사이에 화살표 이동 · 강조가 있음, 빠르게 · 건너뛸 사이에 기다림(wait_start · answer_done · submit) 닻이 있음, 구절이 그 큐 글에 한 번이 아님, 같은 큐의 닻이 말 차례와 어긋남, 그 때가 녹화 밖 · 다른 큐 안임, 걷을 강조가 없거나 걷을 때가 강조 밖임."""
import json, os, shutil, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
from common import WORK

STILL = 105      # 맞춤.py STILL_MS(100)보다 조금 길게
BOX = (784, 88, 1216, 120)      # 편집기 찾기 칸(프레임 px)


def fail(m): sys.exit('나눠걸기 멈춤: ' + m)


def 글자(text, cue, phrase):
    if text.count(phrase) != 1: fail(f'{cue} 구절 「{phrase}」이 큐 글에 {text.count(phrase)}번')
    i = text.index(phrase); return {'point_char': max(0, i - 1), 'commit_char': i + len(phrase)}


def 그린때(t, f, 새=None):      # 프레임이 화면에 그려진 녹화 시각(맞춤.py Take.xs와 같은 셈 — time은 녹화기가 받은 때라 0.1초쯤 늦다)
    if 새 is None: return f['sourceTimestamp'] * 1000 - t['start']
    f['time'], f['sourceTimestamp'] = round(새, 3), (새 + t['start']) / 1000


시각칸 = {'actions': ['time', 'actionStart', 'commit', 'actionEnd', 'plannedPoint', 'plannedCommit'], 'motions': ['start', 'end'], 'highlights': ['start', 'end'],
       'drawings': ['time'], 'anchors': ['rec', 'rec_end', 'since', 'seen'], 'textmap': ['rec']}


def 줄이기(t, spans, new, 붙들=()):      # [처음, 끝, 배] — 배가 무한대면 건너뛴다. 붙들 = [때, 더 멈출 ms]
    spans = sorted(spans)
    for at, n in 붙들:
        w = [m for m in t['motions'] if m['start'] < at < m['end']]
        if w or not (0 < at < t['duration'] and n > 0): fail(f'{new}: 붙들기 [{at}, {n}] — 녹화 밖이거나 화살표가 움직이는 때({w[0]["start"] if w else ""})다')
    for (a, b, k), n in zip(spans, spans[1:] + [(1e12, 0, 0)]):
        if not (0 < a < b <= n[0] and k > 1): fail(f'{new}: 빠르게 [{a}, {b}, {k}]이 겹치거나 꼴이 틀림')
        w = [x for x in t['anchors'] if a < x['rec'] < b and x['kind'] in ('wait_start', 'answer_done', 'submit')]
        if w: fail(f'{new}: 빠르게 {a} ~ {b} 안에 {w[0]["kind"]}({w[0]["rec"]})가 있음 — 기다림은 줄이지 않는다')
    for a, b, k in spans:
        if k == 2e12:
            앞 = [x for x in t['anchors'] if x['rec'] <= a and x['kind'] not in ('settled', 'cue_start')]; 뒤 = [x for x in t['anchors'] if x['rec'] >= b]
            w = [x for x in t['anchors'] if a < x['rec'] < b] + [m for m in t['motions'] if a < m['end'] and m['start'] < b] + [h for h in t['highlights'] if a < h['start'] < b]
            if w or not 앞 or 앞[-1]['kind'] not in ('submit', 'commit', 'wait_start') or not 뒤 or 뒤[0]['kind'] not in ('answer_done', 'settled'): fail(f'{new}: 기다림 {a} ~ {b}가 말 없는 기다림 안이 아니다({앞[-1]["kind"] if 앞 else None} · {w[:1]} · {뒤[0]["kind"] if 뒤 else None})')
            t['frames'] = [f for f in t['frames'] if not a + .5 < 그린때(t, f) < b - .5]; t['textmap'] = [m for m in t['textmap'] if not a < m['rec'] < b]
        if k != 1e12: continue
        fr = sorted(t['frames'], key=lambda f: f['sourceTimestamp']); 앞, 뒤 = ([f for f in fr if 그린때(t, f) <= x + .5][-1] for x in (a, b))
        if not 같은화면(앞, 뒤): fail(f'{new}: 건너뛰기 {a} ~ {b}의 두 화면이 다르다({앞["file"]} · {뒤["file"]})')
        w = [m for m in t['motions'] if a < m['end'] and m['start'] < b] + [h for h in t['highlights'] if a < h['start'] < b]
        if w: fail(f'{new}: 건너뛰기 {a} ~ {b} 안에 화살표 이동이나 강조가 있다({w[0]["start"]})')
        안 = lambda x, *kinds: a < x['rec'] < b and x['kind'] in kinds
        for c in [x for x in t['anchors'] if 안(x, 'cue_start')]:      # 그 사이에 시작하는 큐는 이은 자리에서 말을 시작한다. 첫 조작이 사이에서 없어지면 그 큐의 다음 구절이 첫 조작이다
            c['rec'] = b
            if any(안(x, 'first_op') and x['cue'] == c['cue'] for x in t['anchors']):
                x = next((x for x in t['anchors'] if x.get('cue') == c['cue'] and x['rec'] >= b and x['kind'] == 'phrase'), None)
                if x: x.update(kind='first_op', at=x.pop('phrase'), pointDelay=250, commitLead=250)
        t['anchors'] = sorted((x for x in t['anchors'] if not 안(x, 'phrase', 'first_op', 'commit', 'settled', 'op_end')), key=lambda x: x['rec'])
        t['frames'] = [f for f in t['frames'] if not a + .5 < 그린때(t, f) < b - .5]; t['textmap'] = [m for m in t['textmap'] if not a < m['rec'] < b]
        w = [x for x in t['anchors'] if a < x['rec'] < b]
        if w: fail(f'{new}: 건너뛰기 {a} ~ {b} 안에 {w[0]["kind"]}({w[0].get("cue")}, {w[0]["rec"]})가 있다')
    def 새때(ms): return round(ms - sum((min(ms, b) - a) * (1 - 1 / k) for a, b, k in spans if ms > a) + sum(n for at, n in 붙들 if ms >= at), 3)
    for f in t['frames']: 그린때(t, f, 새때(그린때(t, f)))
    for key, cols in 시각칸.items():
        for x in t.get(key) or []:
            for c in cols:
                if isinstance(x.get(c), (int, float)): x[c] = 새때(x[c])
    t['duration'] = 새때(t['duration'])
    for c in ('cut', 'since'):
        if isinstance(t['result'].get(c), (int, float)): t['result'][c] = 새때(t['result'][c])


def 같은화면(f, g):
    import numpy as np
    from PIL import Image
    a, b = (np.asarray(Image.open(os.path.normpath(WORK / 'x' / x['file'])).convert('RGB')).astype(int) for x in (f, g))
    return (np.abs(a - b).max(2) > 60)[100:1050].sum() < 200      # 커서 · 굴림 막대 끝 몇 점은 봐준다


def 당김(t, fr, rec, 바닥):      # rec 앞 STILL 안에서 바뀐 프레임을 그 앞으로 — 멈춰 늘릴 화면이 서 있게. 바닥 = 바로 앞 나눔 · 구절의 때(그 뒤에 그려진 프레임이 그 앞으로 넘어가지 않게)
    lim = rec - STILL
    if lim <= 바닥: 바닥 = -1e12      # 두 때가 STILL보다 가까우면 바닥을 둘 수 없다(맞추기가 그 앞 닻에서 멈추면 둘 가운데 하나를 옮긴다)
    n = sum(바닥 < 그린때(t, f) < rec for f in fr); step = min(12, (lim - 바닥) / (n + 1)); k = max(i for i, f in enumerate(fr) if 그린때(t, f) < rec)
    while k >= 0 and 그린때(t, fr[k]) > max(lim, 바닥): 그린때(t, fr[k], lim); lim -= step; k -= 1


def 만들기(new, job, 글):
    src, dst = WORK / job['원래'], WORK / new
    if dst.exists(): fail(f'{dst} 이미 있음')
    t = json.loads((src / 'timing.json').read_text(encoding='utf-8')); A, fr = t['anchors'], sorted(t['frames'], key=lambda f: f['sourceTimestamp'])
    t['frames'] = fr
    손글 = []      # (파일 이름, 글 지도) — 나눔.json 「글 지도」
    for rec in sorted({x[0] for x in job.get('글 지도', [])}):
        앞 = [m for m in t['textmap'] if m['rec'] <= rec]; 새 = [{'text': 글자들, 'box': box, 'where': where} for r, where, 글자들, box in job['글 지도'] if r == rec]
        if not 앞 or not 0 < rec < t['duration'] or any(len(x['box']) != 4 for x in 새): fail(f'{new}: 글 지도 {rec} — 녹화 밖이거나 앞 글 지도가 없거나 자리 꼴이 틀림')
        옛 = json.loads((src / max(앞, key=lambda m: m['rec'])['file']).resolve().read_text(encoding='utf-8'))['items']
        손글.append((f'글지도/손{round(rec)}.json', {'rec': rec, 'items': [x for x in 옛 if x.get('where') not in {y['where'] for y in 새}] + 새})); t['textmap'].append({'rec': rec, 'file': 손글[-1][0]})
    t['textmap'] = sorted(t['textmap'], key=lambda m: m['rec'])
    def 큐범위(cue):
        k = [i for i, a in enumerate(A) if a.get('cue') == cue and a['kind'] in ('cue_start', 'first_op')]
        if not k: fail(f'{new}: {cue}가 이 take에 없음')
        return A[k[0]]['rec'], next((a['rec'] for a in A[k[0] + 1:] if (a['kind'] in ('cue_start', 'first_op') and a.get('cue') != cue) or a['kind'] == 'seg_end'), t['duration'])
    add = []
    for cue, rec, phrase in job.get('나눔', []):
        lo, hi = 큐범위(cue)
        if not lo < rec < hi: fail(f'{new}: {cue} {rec}ms가 그 큐({lo} ~ {hi}) 밖')
        add.append({'kind': 'phrase', 'cue': cue, 'rec': rec, 'phrase': phrase, **글자(글[cue], cue, phrase)})
        당김(t, fr, rec, max((a['rec'] for a in A + add[:-1] if a['kind'] in ('phrase', 'first_op') and a['rec'] < rec), default=-1e12))
    for rec in job.get('당기기', []): 당김(t, fr, rec, max((a['rec'] for a in A + add if a['kind'] in ('phrase', 'first_op') and a['rec'] < rec), default=-1e12))
    for cue, n, rect in job.get('칸', []):
        H = sorted((h for h in t['highlights'] if h.get('cue') == cue), key=lambda h: h['start'])
        if not 1 <= n <= len(H) or len(H[n - 1].get('rects') or []) != 1 or len(rect) != 4 or not H[n - 1].get('hidden'): fail(f'{new}: 칸 [{cue}, {n}] — 그 큐의 숨긴 강조 {len(H)}개 가운데 자리가 하나인 {n}번째가 없음')
        H[n - 1]['rects'] = [rect]
    for cue, n, phrase in job.get('걷기', []):
        H = sorted((h for h in t['highlights'] if h.get('cue') == cue), key=lambda h: h['start'])
        if not 0 < n <= len(H): fail(f'{new}: {cue} 강조가 {len(H)}개 — {n}번째가 없음')
        h = H[n - 1]; nxt = min(a['rec'] for a in A + add if a['rec'] > h['start'] + 1 and a['kind'] in ('phrase', 'first_op', 'speech_end', 'commit', 'seg_end')); rec = nxt - 60
        if not h['start'] + 100 < rec < (h['end'] or 1e12): fail(f'{new}: {cue} {n}번째 강조({h["start"]} ~ {h["end"]})를 걷을 자리({rec})가 없음')
        add.append({'kind': 'phrase', 'cue': cue, 'rec': rec, 'phrase': phrase, **글자(글[cue], cue, phrase)})
        for x in H:
            if x['end'] == h['end']: x['end'], x['endBy'] = rec, f'나눠걸기 — {phrase}'
    t['anchors'] = sorted(A + add, key=lambda a: a['rec'])
    for f in fr:
        if not f['file'].startswith('..'): f['file'] = f'../{src.name}/{f["file"]}'
    spans = [tuple(x) for x in job.get('빠르게', [])] + [(a, b, 1e12) for a, b in job.get('건너뛰기', [])] + [(a, b, 2e12) for a, b in job.get('기다림', [])]
    if spans or job.get('붙들기'): 줄이기(t, spans, new, job.get('붙들기', []))
    last = {}
    for a in t['anchors']:
        if a['kind'] == 'phrase' and a.get('phrase'):
            if a['point_char'] < last.get(a['cue'], (-1,))[0] - 1: fail(f'{new}: {a["cue"]} 「{a["phrase"]}」이 앞 닻 「{last[a["cue"]][1]}」보다 먼저 하는 말이거나 겹친다(맞추기가 멈춘다)')
            last[a['cue']] = (a['commit_char'], a['phrase'])
    dst.mkdir()
    for q in src.iterdir():
        if q.name in ('timing.json', 'frames'): continue
        shutil.copytree(q, dst / q.name) if q.is_dir() else shutil.copy2(q, dst / q.name)
    for 이름, 지도 in 손글: (dst / 이름).parent.mkdir(exist_ok=True); (dst / 이름).write_text(json.dumps(지도, ensure_ascii=False), encoding='utf-8', newline='\n')
    t['나눠걸기'] = job
    (dst / 'timing.json').write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    print(f'만듦 {new} ← {src.name} — 닻 {len(A)} → {len(t["anchors"])}')


def 칸보기(take, a, b, out, box):
    import numpy as np
    from PIL import Image, ImageDraw
    t = json.loads((WORK / take / 'timing.json').read_text(encoding='utf-8')); prev, rows = None, []
    for f in (f for f in t['frames'] if a <= 그린때(t, f) <= b):
        im = Image.open(os.path.normpath(WORK / take / f['file'])).convert('RGB').crop(box); x = np.asarray(im).astype(int)
        if prev is None or (np.abs(x - prev).max(2) > 40).sum() > 15: rows.append((그린때(t, f), im))
        prev = x
    w, h = box[2] - box[0], box[3] - box[1] + 2; s = Image.new('RGB', (w + 70, h * len(rows)), (60, 0, 0)); d = ImageDraw.Draw(s)
    for i, (ms, im) in enumerate(rows): d.text((4, i * h + 8), str(round(ms)), fill=(255, 255, 0)); s.paste(im, (70, i * h))
    s.save(out); print(out, len(rows), '장')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--칸': 칸보기(a[1], float(a[2]), float(a[3]), a[4], tuple(map(int, a[5].split(','))) if len(a) > 5 else BOX); sys.exit()
    if not a: sys.exit(__doc__)
    ep = Path(a[0]); jobs = json.loads((ep / '나눔.json').read_text(encoding='utf-8')); q = json.loads((ep / '편.json').read_text(encoding='utf-8'))['큐']
    from common import ROOT
    글 = {c['id']: c['text'] for f in ([q] if isinstance(q, str) else q) for c in json.loads((Path(ROOT) / f).read_text(encoding='utf-8'))['cues']}
    for n in (a[1:] or list(jobs)):
        if n not in jobs: fail(f'나눔.json에 {n}이 없음')
        만들기(n, jobs[n], 글)
