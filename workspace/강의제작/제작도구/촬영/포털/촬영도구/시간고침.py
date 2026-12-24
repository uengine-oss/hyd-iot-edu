"""찍은 take의 시간과 강조만 고친 사본을 만든다. 합성(encode.py)에는 그 사본의 이름을 준다. 원본 take는 그대로 두고 프레임은 하드 링크로 잇는다(디스크를 더 쓰지 않는다).
사용: <py> 시간고침.py <take> <새 take> <고침> …      예: <py> 시간고침.py p0503-2 p0503-2n 미룸:131200:pa0204+900 끝:pa0204+2400
      <py> 시간고침.py 보기 <take>                    말 · 기다림 · 화면이 크게 바뀐 때를 찍는다(고침에 넣을 시각을 고를 때)
      <py> 시간고침.py 시험                           지어낸 take로 스스로 확인한다
고침 — <때>는 원본 take의 ms, <큐 id>+<ms>(그 큐의 말이 끝나고 몇 ms 뒤), <큐 id>@<구절>(그 큐에서 그 구절을 말하기 시작하는 때) 가운데 하나다. 적은 차례와 상관없이 원본의 시각으로 읽는다.
  미룸:<때>:<언제로>   그때부터의 화면을 <언제로>까지 미룬다. 그동안 바로 앞 화면이 서 있고 말은 그대로 이어진다.
                       도구 실습은 산 음성을 틀며 찍어서, AI 답이 말보다 먼저 오면 말이 가리키던 화면이 사라진다(5회차 5-2 — 답이 73초 만에 옴). 답이 뜬 화면만 말이 끝난 뒤로 옮긴다.
  덜기:<때>-<때>       그 사이의 화면을 빼고 뒤를 당긴다. 할 말 없이 AI 답만 기다린 자리에 쓴다(「영상」 「기다림」). 말 · 화살표 이동 · 누르기가 그 사이에 걸리면 멈춘다.
  멈춤:<때>-<때>       그 사이에 바뀐 화면을 뒤 시각에 보인다(그때까지 바로 앞 화면이 선다). 뒤는 밀리지 않는다. 카드나 답이 말보다 먼저 떠 버린 자리에 쓴다.
  늦춤:<때>-<때>:<ms>  그 사이의 조작과 화면을 통째로 <ms> 늦춘다(뒤는 밀리지 않고, 늦춘 만큼 바로 뒤의 선 화면이 줄어든다). 「눌러 주세요」보다 먼저 누른 자리에 쓴다.
  늘림:<때>:<ms>       그때의 화면을 <ms> 더 세워 두고 뒤를 모두 민다(말도 함께).
  말:<큐 id>           그 큐의 글과 길이를 지금 산 음성으로 바꾼다. 길어졌으면 늘림을, 짧아졌으면 덜기를 함께 준다. 강조를 새 음성의 구절에 맞추는 것은 이렇게 만든 사본에 한 번 더 돌린다.
  끝:<때>              새 take의 끝. 마지막 말 · 조작보다 앞이면 멈춘다.
  강조끝:<큐 id>#<몇째>:<때>          그 큐의 몇째 강조를 그때 지운다. 말이 다음 이야기로 넘어갔는데 앞 강조가 남아 있을 때
  강조뺌:<큐 id>#<몇째>               그 큐의 몇째 강조를 뺀다(엉뚱한 곳이나 너무 넓은 곳에 그어진 것). 몇째는 이 명령을 부르기 전의 차례다
  강조:<큐 id>:<모양>:<x>,<y>,<폭>,<높이>:<때>:<때>   강조를 하나 더한다(CSS px — 프레임 1920 폭이면 화소를 1.5로 나눈다). 움직이지 않는 화면에만 쓴다. 다시 찍을 때를 위해 큐 생성기의 조작 표에도 함께 넣는다
  갈아끼움:<다른 take>#<몇째>         같은 큐를 다시 찍은 take에서 그 몇째 누르기 뒤를 가져온다(앞은 지금 take 그대로). 화면이 통째로 바뀌는 누르기를 고르면 이은 티가 나지 않고, 앞 구간과의 이음새도 그대로다.
                       구간 가운데 한 화면에만 학생 화면에 없는 것이 찍혔을 때 — 앞 구간 끝 화면(질문을 보낸 시각 같은 것)은 다시 만들 수 없다(5회차 5-2의 에이전트 목록). 다른 고침보다 먼저 한다.
무엇이 나왔는지는 바꾸지 않는다. 프레임을 지어내지 않고 녹화가 받은 프레임이 떠 있는 시간만 바꾼다."""
import json, os, shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from common import AUDIO, WORK
from 강조늦음 import 말한때


def 때(t, s):
    if '@' in s:      # 산 음성의 글자 시각에서 읽는다(강조늦음.py와 같은 셈)
        q, 구절 = s.split('@', 1); a = [x for x in t['actions'] if x['id'] == q]
        if len(a) != 1 or a[0]['text'].count(구절) != 1: raise SystemExit(f'큐 {q}이 {len(a)}번, 그 말 속 「{구절}」이 {a[0]["text"].count(구절) if a else 0}번 — 한 번이어야 한다')
        return a[0]['time'] + 1000 * 말한때({'read_as': t.get('read_as')}, a[0], 구절)
    if '+' in s:
        q, d = s.split('+'); a = [x for x in t['actions'] if x['id'] == q]
        if len(a) != 1: raise SystemExit(f'큐 {q}이 이 take에 {len(a)}번 있다')
        return a[0]['time'] + a[0]['duration'] + float(d)
    return float(s)


def 옮긴(x, d, *칸):
    return {**x, **{k: x[k] + d for k in 칸 if x.get(k) is not None}}


def 조작끝(t, f):      # 말은 앞에서 시작하고 조작(답 기다리기)은 고친 때 뒤에 끝난 큐 — 조작이 끝난 때만 따로 옮긴다
    t['actions'] = [{**x, **{k: f(x[k]) for k in ('actionStart', 'actionEnd', 'commit') if x.get(k) is not None}} for x in t['actions']]


def 미룸(t, at, to):
    d = to - at
    if d <= 0: raise SystemExit(f'미룸 {at:.0f} → {to:.0f}: 뒤로만 미룬다')
    late = [a['id'] for a in t['actions'] if a['time'] >= at]
    if late: raise SystemExit(f'미룸 {at:.0f}: 그 뒤에 시작하는 말이 있다 — {" ".join(late)}')
    if not any(f['time'] < at for f in t['frames']): raise SystemExit(f'미룸 {at:.0f}: 앞에 서 있을 화면이 없다')
    조작끝(t, lambda v: v + d if v >= at - 300 else v)      # 답이 뜬 것을 녹화기가 안 때는 화면이 바뀌기 조금 앞이다
    t['frames'] = [f if f['time'] < at else {**f, 'time': f['time'] + d, 'sourceTimestamp': f['sourceTimestamp'] + d / 1000} for f in t['frames']]
    t['motions'] = [m if m['start'] < at else 옮긴(m, d, 'start', 'end', 'glide') for m in t['motions']]
    t['clicks'] = [c if c['time'] < at else 옮긴(c, d, 'time') for c in t['clicks']]
    t['waits'] = [w if w['start'] < at else 옮긴(w, d, 'start', 'end') for w in t.get('waits', [])]
    # 앞 화면을 가리키던 강조는 그 화면이 서 있는 동안 함께 남고, 화면이 바뀌는 때에 지운다
    t['highlights'] = [옮긴(h, d, 'start', 'end') if h['start'] >= at else ({**h, 'end': to} if h['end'] >= at - 300 else h) for h in t['highlights']]
    t['duration'] += d


def 덜기(t, a, b):
    d = b - a
    if d <= 0: raise SystemExit(f'덜기 {a:.0f}-{b:.0f}: 앞뒤가 바뀌었다')
    걸림 = [x['id'] for x in t['actions'] if x['time'] < b and x['time'] + x['duration'] > a] + [f"이동 {m['start']:.0f}" for m in t['motions'] if m['start'] < b and m['end'] > a] + [f"누르기 {c['time']:.0f}" for c in t['clicks'] if a < c['time'] < b] + [f"강조 {h['start']:.0f}" for h in t['highlights'] if a < h['start'] < b]
    if 걸림: raise SystemExit(f'덜기 {a:.0f}-{b:.0f}: 그 사이에 걸린 것이 있다 — {" · ".join(걸림)}')
    앞 = [f for f in t['frames'] if f['time'] < a]; 뒤 = [f for f in t['frames'] if f['time'] >= b]; 속 = [f for f in t['frames'] if a <= f['time'] < b]
    이음 = [{**속[-1], 'time': a, 'sourceTimestamp': 속[-1]['sourceTimestamp'] - (속[-1]['time'] - a) / 1000}] if 속 and not (뒤 and 뒤[0]['time'] == b) else []      # 뺀 구간 끝에 떠 있던 화면에서 이어진다
    t['frames'] = 앞 + 이음 + [{**f, 'time': f['time'] - d, 'sourceTimestamp': f['sourceTimestamp'] - d / 1000} for f in 뒤]
    조작끝(t, lambda v: v - d if v >= b else min(v, a))
    for 칸, 키 in (('actions', ('time',)), ('motions', ('start', 'end', 'glide')), ('clicks', ('time',)), ('waits', ('start', 'end'))):
        t[칸] = [옮긴(x, -d, *키) if x.get('start', x.get('time')) >= b else x for x in t.get(칸, [])]
    t['waits'] = [w if w['end'] <= a or w['start'] >= a else {**w, 'end': max(a, w['end'] - d)} for w in t['waits']]
    t['highlights'] = [옮긴(h, -d, 'start', 'end') if h['start'] >= b else h if h['end'] <= a else {**h, 'end': max(a, h['end'] - d)} for h in t['highlights']]
    t['duration'] -= d


def 멈춤(t, a, b):
    걸림 = [f"이동 {m['start']:.0f}" for m in t['motions'] if m['start'] < b and m['end'] > a] + [f"누르기 {c['time']:.0f}" for c in t['clicks'] if a < c['time'] < b]
    if a >= b or 걸림: raise SystemExit(f'멈춤 {a:.0f}-{b:.0f}: {" · ".join(걸림) or "앞뒤가 바뀌었다"}')
    속 = [f for f in t['frames'] if a <= f['time'] < b]
    if 속: t['frames'] = [f for f in t['frames'] if f['time'] < a] + [{**속[-1], 'time': b - 1, 'sourceTimestamp': 속[-1]['sourceTimestamp'] + (b - 1 - 속[-1]['time']) / 1000}] + [f for f in t['frames'] if f['time'] >= b]
    t['highlights'] = [{**h, 'end': b - 1} if h['start'] < a <= h['end'] + 300 else h for h in t['highlights']]      # 앞 화면을 가리키던 강조는 그 화면이 사라지는 때에 함께 지운다


def 늦춤(t, a, b, d):
    걸림 = [f"이동 {m['start']:.0f}" for m in t['motions'] if (m['start'] < b + d and m['end'] > b) or m['start'] < a < m['end']] + [f"누르기 {c['time']:.0f}" for c in t['clicks'] if b <= c['time'] < b + d] + [f"강조 {h['start']:.0f}" for h in t['highlights'] if b <= h['start'] < b + d]
    if not a < b or d <= 0 or 걸림: raise SystemExit(f'늦춤 {a:.0f}-{b:.0f}:{d:.0f}: {" · ".join(걸림) or "때가 틀렸다"}')
    뒤 = [f for f in t['frames'] if f['time'] < b + d][-1]; 안 = lambda x, k: a <= x[k] < b
    t['frames'] = [f for f in t['frames'] if f['time'] < a] + [{**f, 'time': f['time'] + d, 'sourceTimestamp': f['sourceTimestamp'] + d / 1000} for f in t['frames'] if 안(f, 'time')] + ([{**뒤, 'time': b + d - 0.5, 'sourceTimestamp': 뒤['sourceTimestamp'] + (b + d - 0.5 - 뒤['time']) / 1000}] if 뒤['time'] >= b else []) + [f for f in t['frames'] if f['time'] >= b + d]
    t['motions'] = [옮긴(m, d, 'start', 'end', 'glide') if 안(m, 'start') else m for m in t['motions']]; t['clicks'] = [옮긴(c, d, 'time') if 안(c, 'time') else c for c in t['clicks']]
    t['highlights'] = [{**h, 'start': h['start'] + (d if 안(h, 'start') else 0), 'end': h['end'] + (d if a <= h['end'] < b else 0)} for h in t['highlights']]


def 늘림(t, at, d):
    if d <= 0: raise SystemExit(f'늘림 {at:.0f}: 늘일 길이가 0보다 커야 한다')
    자름 = [f"이동 {m['start']:.0f}" for m in t['motions'] if m['start'] < at < m['end']]
    if 자름: raise SystemExit(f'늘림 {at:.0f}: 조작 가운데다 — {" · ".join(자름)}')
    t['frames'] = [f if f['time'] < at else {**f, 'time': f['time'] + d, 'sourceTimestamp': f['sourceTimestamp'] + d / 1000} for f in t['frames']]
    조작끝(t, lambda v: v + d if v >= at else v)
    for 칸, 첫, 키 in (('actions', 'time', ('time',)), ('motions', 'start', ('start', 'end', 'glide')), ('clicks', 'time', ('time',)), ('waits', 'start', ('start', 'end'))):
        t[칸] = [옮긴(x, d, *키) if x[첫] >= at else x for x in t.get(칸, [])]
    t['highlights'] = [옮긴(h, d, 'start', 'end') if h['start'] >= at else ({**h, 'end': h['end'] + d} if h['end'] > at else h) for h in t['highlights']]
    t['duration'] += d


def 말(t, q, 음성=None):
    v = 음성 or json.loads((AUDIO / f'{q}.json').read_text(encoding='utf-8')); A = sorted(t['actions'], key=lambda a: a['time']); i = [a['id'] for a in A].index(q)
    A[i].update(text=v['text'], duration=v['duration_ms']); e = A[i]['time'] + v['duration_ms']
    if e > (A[i + 1]['time'] if i + 1 < len(A) else t['duration']): raise SystemExit(f'말 {q}: 새 음성이 다음 말(또는 끝)을 {e - (A[i + 1]["time"] if i + 1 < len(A) else t["duration"]):.0f}ms 넘는다 — 늘림을 함께 준다')


def 끝(t, e):
    조작끝(t, lambda v: min(v, e))
    늦은 = [a['id'] for a in t['actions'] if a['time'] + a['duration'] > e] + [f"이동 {m['start']:.0f}" for m in t['motions'] if m['end'] > e]
    if 늦은: raise SystemExit(f'끝 {e:.0f}: 그 뒤까지 이어지는 것이 있다 — {" · ".join(늦은)}')
    t['frames'] = [f for f in t['frames'] if f['time'] < e]; t['highlights'] = [{**h, 'end': min(h['end'], e)} for h in t['highlights'] if h['start'] < e]; t['waits'] = [w for w in t['waits'] if w['start'] < e]
    t['duration'] = e


def 갈아끼움(t, 이름, k, 다른=None):
    u = 다른 or json.loads((WORK / 이름 / 'timing.json').read_text(encoding='utf-8'))
    if [x['id'] for x in t['actions']] != [x['id'] for x in u['actions']] or not 1 <= k <= min(len(t['clicks']), len(u['clicks'])): raise SystemExit(f'갈아끼움 {이름}#{k}: 큐가 다르거나 그 몇째 누르기가 없다')
    a, b = t['clicks'][k - 1]['time'], u['clicks'][k - 1]['time']; d = a - b; 바탕 = t['frames'][0]['sourceTimestamp'] - t['frames'][0]['time'] / 1000
    말부터 = lambda x, 때: 때 - max(y['time'] for y in x['actions'] if y['time'] <= 때); 차 = 말부터(t, a) - 말부터(u, b)      # 앞 구간을 이어 찍은 take는 처음에 앞 화면이 선 만큼 늦게 시작하니, 그 말이 시작한 때부터 잰다
    if abs(차) > 400: raise SystemExit(f'갈아끼움 {이름}#{k}: 말에서 누르기까지가 {차:.0f}ms 달라 뒤의 말과 어긋난다')
    t['frames'] = [f for f in t['frames'] if f['time'] <= a] + [{**f, 'time': f['time'] + d, 'sourceTimestamp': 바탕 + (f['time'] + d) / 1000, 'take': 이름} for f in u['frames'] if f['time'] > b]
    뒤 = {x['id']: x for x in u['actions']}
    t['actions'] = [옮긴(뒤[x['id']], d, 'time', 'actionStart', 'commit', 'actionEnd') if 뒤[x['id']]['time'] > b else {**x, **({'actionEnd': 뒤[x['id']]['actionEnd'] + d} if (뒤[x['id']].get('actionEnd') or 0) > b else {})} for x in t['actions']]
    for 칸, 첫, 키 in (('motions', 'start', ('start', 'end', 'glide')), ('clicks', 'time', ('time',)), ('waits', 'start', ('start', 'end')), ('highlights', 'start', ('start', 'end'))):
        t[칸] = [x for x in t.get(칸, []) if x[첫] <= a] + [옮긴(x, d, *키) for x in u.get(칸, []) if x[첫] > b]
    t['highlights'] = [{**h, 'end': min(h['end'], a)} if h['start'] <= a else h for h in t['highlights']]; t['duration'] = u['duration'] + d


def 고치기(t, 고침들):
    for s in [s for s in 고침들 if s.startswith('갈아끼움:')]: 이름, k = s.split(':', 1)[1].rsplit('#', 1); 갈아끼움(t, 이름, int(k))
    고침들 = [s for s in 고침들 if not s.startswith('갈아끼움:')]
    할일, 말들 = [], []; 강조들 = [s for s in 고침들 if s.startswith('강조')]; 고침들 = [s for s in 고침들 if not s.startswith('강조')]
    뺄 = []
    for s in 강조들:      # 시간을 옮기기 전에 고친다 — 그 뒤 미룸 · 덜기가 함께 옮긴다
        이름, 값 = s.split(':', 1)
        if 이름 == '강조뺌':
            q, k = 값.split('#'); H = [h for h in t['highlights'] if h['cue'] == q and h.get('endBy') != '더함']
            if not 1 <= int(k) <= len(H): raise SystemExit(f'{s}: 그 큐의 강조는 {len(H)}개다')
            뺄.append(id(H[int(k) - 1])); continue
        if 이름 == '강조끝':
            (q, k), w = 값.split(':', 1)[0].split('#'), 때(t, 값.split(':', 1)[1]); H = [h for h in t['highlights'] if h['cue'] == q]
            if not 1 <= int(k) <= len(H) or not H[int(k) - 1]['start'] < w < H[int(k) - 1]['end']: raise SystemExit(f'{s}: 그 큐의 강조는 {len(H)}개이고, 지울 때는 그 강조가 떠 있는 동안이어야 한다')
            H[int(k) - 1].update(end=w, endBy='강조끝')
        elif 이름 == '강조':
            q, 모양, 상자, a, b = 값.split(':'); a, b = 때(t, a), 때(t, b)
            if 모양 not in ('underline', 'band', 'box', 'circle') or not a < b: raise SystemExit(f'{s}: 모양이나 때가 틀렸다')
            t['highlights'].append({'cue': q, 'shape': 모양, 'rects': [[float(v) for v in 상자.split(',')]], 'start': a, 'end': b, 'endBy': '더함'})
        else: raise SystemExit(f'모르는 고침: {s}')
    t['highlights'] = sorted((h for h in t['highlights'] if id(h) not in 뺄), key=lambda h: h['start'])
    for s in 고침들:      # 원본의 시각으로 읽은 뒤, 뒤에서부터 고친다 — 앞의 고침이 뒤의 시각을 밀지 않는다
        이름, 값 = s.split(':', 1)
        if 이름 == '미룸': a, b = 값.split(':'); 할일.append((때(t, a), 0, 미룸, (때(t, a), 때(t, b))))
        elif 이름 == '덜기': a, b = 값.split('-'); 할일.append((때(t, a), 0, 덜기, (때(t, a), 때(t, b))))
        elif 이름 == '멈춤': a, b = 값.split('-'); 할일.append((때(t, a), 0, 멈춤, (때(t, a), 때(t, b))))
        elif 이름 == '늦춤': a, b = 값.split('-'); b, d = b.rsplit(':', 1); 할일.append((때(t, a), 0, 늦춤, (때(t, a), 때(t, b), float(d))))
        elif 이름 == '늘림': a, d = 값.rsplit(':', 1); 할일.append((때(t, a), 0, 늘림, (때(t, a), float(d))))
        elif 이름 == '말': 말들.append(값)
        elif 이름 == '끝': 끝때 = 때(t, 값); 할일.append((끝때, 1, 끝, (끝때,)))
        else: raise SystemExit(f'모르는 고침: {s}')
    끝들 = [x for x in 할일 if x[1]]; 나머지 = sorted((x for x in 할일 if not x[1]), key=lambda x: -x[0])
    if len(끝들) > 1: raise SystemExit('끝은 하나만 준다')
    if 끝들:      # 끝은 미룬 뒤의 시각으로 적는다(미룸은 말의 자리를 바꾸지 않는다). 덜기가 있으면 그만큼 당긴다
        e = 끝들[0][3][0]; 뺌 = sum(b - a for _, _, f, (a, b) in 나머지 if f is 덜기 and b <= e)
    for _, _, f, 값 in 나머지: f(t, *값)
    for q in 말들: 말(t, q)
    if 끝들: 끝(t, e - 뺌)
    return t


def 만들기(이름, 새이름, 고침들):
    src, dst = WORK / 이름, WORK / 새이름
    if dst.exists(): raise SystemExit(f'{새이름}이 이미 있다 — 새 이름으로')
    t = json.loads((src / 'timing.json').read_text(encoding='utf-8')); 전 = t['duration']; 고치기(t, 고침들); t['시간고침'] = {'원본': 이름, '고침': 고침들}
    (dst / 'frames').mkdir(parents=True)
    for f in t['frames']:      # 다른 take에서 온 프레임은 이름이 겹치지 않게 그 take 이름을 앞에 붙인다
        어디 = f.pop('take', None); 파일 = f['file']
        if 어디: f['file'] = f'frames/{어디}_{Path(파일).name}'
        if not (dst / f['file']).exists(): os.link((WORK / 어디 if 어디 else src) / 파일, dst / f['file'])
    for f in src.iterdir():
        if f.name not in ('frames', 'timing.json', 'frames.jsonl', 'partial.json', '이음새.jpg', '이음새.json', '이음새.txt'): (shutil.copytree if f.is_dir() else shutil.copy2)(f, dst / f.name)
    (dst / 'timing.json').write_text(json.dumps(t, ensure_ascii=False), encoding='utf-8')
    run = WORK / f'run-{이름}-record.mjs'
    if run.exists(): shutil.copy2(run, WORK / f'run-{새이름}-record.mjs')      # 합성기가 여기서 구간의 큐 파일을 찾는다
    print(f'{새이름}: {전 / 1000:.1f} → {t["duration"] / 1000:.1f}초 · 프레임 {len(t["frames"])}')


def 보기(이름):
    from PIL import Image, ImageChops
    d = WORK / 이름; t = json.loads((d / 'timing.json').read_text(encoding='utf-8'))
    for a in t['actions']: print(f"말 {a['id']} {a['time']:.0f} ~ {a['time'] + a['duration']:.0f}")
    for w in t.get('waits', []):
        if w['end'] - w['start'] > 1500: print(f"기다림 {w['start']:.0f} ~ {w['end']:.0f} ({(w['end'] - w['start']) / 1000:.1f}초) {w['cue']} {w['label'][:70]}")
    for h in t['highlights']: print(f"강조 {h['cue']} {h['shape']} {h['start']:.0f} ~ {h['end']:.0f} {h.get('endBy', '')}")
    def 작게(f):      # JPEG를 1/8로 풀어 읽는다 — 모든 프레임을 다 풀면 2분짜리 take 하나에 2분이 걸린다
        with Image.open(d / f['file']) as g: g.draft('L', (240, 135)); return g.convert('L').resize((240, 135))
    def 다름(x, y): return sum(ImageChops.difference(x, y).histogram()[16:]) / (240 * 135)
    F = t['frames']; 고른 = [0]
    for i, f in enumerate(F):
        if f['time'] - F[고른[-1]]['time'] >= 250: 고른.append(i)
    앞, 묶 = 작게(F[0]), []
    for i, j in zip(고른, 고른[1:]):
        g = 작게(F[j]); n = 다름(앞, g)
        if n > 0.03:      # 0.25초마다 보고, 바뀐 자리만 그 사이 프레임을 다 봐 처음 바뀐 때를 찾는다
            때1 = next((F[k]['time'] for k in range(i + 1, j + 1) if 다름(앞, 작게(F[k])) > 0.03), F[j]['time'])
            if 묶 and 때1 - 묶[-1][1] < 500: 묶[-1][1] = F[j]['time']; 묶[-1][2] = max(묶[-1][2], n)
            else: 묶.append([때1, F[j]['time'], n])
        앞 = g
    print('화면이 크게 바뀐 때(처음 ms · 바뀐 넓이): ' + ' · '.join(f'{a:.0f} {n:.0%}' for a, _, n in 묶))
    print(f"끝 {t['duration']:.0f}")


def 시험():
    def 새(): return {'duration': 10000, 'frames': [{'file': f'frames/{i}.jpg', 'time': i * 1000, 'sourceTimestamp': 100 + i} for i in range(10)], 'actions': [{'id': 'aa0001', 'time': 1000, 'duration': 6000, 'actionStart': 1000, 'actionEnd': 2000, 'commit': None}], 'motions': [{'start': 1500, 'end': 1800, 'glide': 1500}], 'clicks': [], 'waits': [{'start': 2000, 'end': 4000, 'cue': 'aa0001', 'label': 'x'}], 'highlights': [{'cue': 'aa0001', 'shape': 'box', 'start': 1800, 'end': 4000, 'rects': []}]}
    def 멈추나(고침):
        try: 고치기(새(), 고침)
        except SystemExit as e: return str(e)
        raise AssertionError(f'{고침}: 멈춰야 하는데 지나갔다')
    t = 고치기(새(), ['미룸:4000:aa0001+500', '끝:aa0001+1500'])
    assert [round(f['time']) for f in t['frames']] == [0, 1000, 2000, 3000, 7500] and t['duration'] == 8500, (t['frames'], t['duration'])      # 5초 화면부터는 끝 뒤라 빠진다
    assert t['highlights'][0]['end'] == 7500 and t['actions'][0]['time'] == 1000 and t['motions'][0]['start'] == 1500
    u = 새(); u['actions'][0]['actionEnd'] = 9500; assert 고치기(u, ['덜기:7200-9000'])['actions'][0]['actionEnd'] == 7700      # 답을 기다린 조작이 끝난 때도 함께 당긴다
    u = 새(); u['actions'][0]['actionEnd'] = 4000; assert 고치기(u, ['미룸:4000:aa0001+500'])['actions'][0]['actionEnd'] == 7500
    t = 고치기(새(), ['덜기:7200-9000']); assert [round(f['time']) for f in t['frames']] == [0, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 7200] and t['duration'] == 8200, t['frames']
    t = 고치기(새(), ['덜기:7200-8500']); assert t['frames'][-2]['file'] == 'frames/8.jpg' and round(t['frames'][-2]['time']) == 7200 and round(t['frames'][-1]['time']) == 7700, t['frames']      # 뺀 구간 끝에 떠 있던 화면에서 잇는다
    t = 고치기(새(), ['강조끝:aa0001#1:3000', '강조:aa0001:box:1,2,3,4:3000:3500', '미룸:4000:aa0001+500']); assert [(h['start'], h['end']) for h in t['highlights']] == [(1800, 3000), (3000, 3500)], t['highlights']
    t = 고치기(새(), ['멈춤:3000-5000']); assert [(f['file'][7], round(f['time'])) for f in t['frames']][:5] == [('0', 0), ('1', 1000), ('2', 2000), ('4', 4999), ('5', 5000)] and t['duration'] == 10000 and t['highlights'][0]['end'] == 4999, t['frames']
    t = 고치기(새(), ['늦춤:1400-3000:1000']); assert [(f['file'][7], round(f['time'])) for f in t['frames']][:5] == [('0', 0), ('1', 1000), ('2', 3000), ('3', 4000), ('4', 4000)] and t['motions'][0]['start'] == 2500 and t['highlights'][0]['start'] == 2800, (t['frames'][:6], t['motions'])
    t = 고치기(새(), ['늘림:7500:2000']); assert t['duration'] == 12000 and round(t['frames'][-1]['time']) == 11000 and t['actions'][0]['duration'] == 6000
    t = 새(); 늘림(t, 7000, 1500); 말(t, 'aa0001', {'text': '새 글', 'duration_ms': 7500}); assert t['actions'][0]['duration'] == 7500 and t['duration'] == 11500
    t = 새(); t['actions'].append({'id': 'aa0002', 'time': 7500, 'duration': 500})
    try: 말(t, 'aa0001', {'text': '새 글', 'duration_ms': 7500}); raise AssertionError('말이 겹치는데 지나갔다')
    except SystemExit: pass
    t = 고치기(새(), ['강조:aa0001:band:1,2,3,4:2000:3000', '강조뺌:aa0001#1']); assert [h['shape'] for h in t['highlights']] == ['band']
    def 둘(찍은때, 누른때): return {**새(), 'frames': [{'file': f'frames/{i}.jpg', 'time': i * 1000 + 찍은때, 'sourceTimestamp': 100 + i} for i in range(10)], 'clicks': [{'time': 누른때, 'cue': 'aa0001'}], 'actions': [{'id': 'aa0001', 'time': 1000, 'duration': 3000, 'actionEnd': 누른때 + 500}, {'id': 'aa0002', 'time': 누른때 + 2000, 'duration': 900, 'actionEnd': 누른때 + 2100}], 'highlights': [{'cue': 'aa0002', 'shape': 'box', 'rects': [[1, 2, 3, 4]], 'start': 누른때 + 2050, 'end': 누른때 + 3000}]}
    t = 둘(0, 3500); 갈아끼움(t, 'uu', 1, 둘(100, 3400)); assert [(f.get('take'), round(f['time'])) for f in t['frames']] == [(None, 0), (None, 1000), (None, 2000), (None, 3000), *(('uu', i * 1000 + 200) for i in range(4, 10))] and t['duration'] == 10100, t['frames']
    assert [(a['time'], a['actionEnd']) for a in t['actions']] == [(1000, 4000), (5500, 5600)] and [h['start'] for h in t['highlights']] == [5550] and abs(t['frames'][-1]['sourceTimestamp'] - 109.2) < 1e-6, t
    for u in (둘(0, 4500), {**둘(0, 3500), 'clicks': []}):
        try: 갈아끼움(둘(0, 3500), 'uu', 1, u); raise AssertionError('멈춰야 하는데 지나갔다')
        except SystemExit: pass
    for g in (['강조뺌:aa0001#2'], ['멈춤:1400-1600'], ['늦춤:1600-3000:500'], ['늘림:1600:500'], ['강조끝:aa0001#2:3000'], ['강조끝:aa0001#1:9000'], ['강조:aa0001:네모:1,2,3,4:1:2'], ['덜기:3000-8000'], ['덜기:200-1600'], ['미룸:4000:3000'], ['미룸:500:9000'], ['끝:5000'], ['미룸:4000:bb0001+1'], ['없음:1']): 멈추나(g)
    print('시험 통과 — 미룸 · 덜기 · 멈춤 · 늦춤 · 늘림 · 말 · 끝 · 강조 · 갈아끼움, 멈춰야 할 열일곱 가지')


if __name__ == '__main__':
    A = sys.argv[1:]
    if A == ['시험']: 시험()
    elif len(A) == 2 and A[0] == '보기': 보기(A[1])
    elif len(A) >= 3: 만들기(A[0], A[1], A[2:])
    else: raise SystemExit(__doc__)
