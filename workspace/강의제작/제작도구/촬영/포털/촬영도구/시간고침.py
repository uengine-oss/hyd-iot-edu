"""찍은 take의 시간과 강조만 고친 사본을 만든다. 합성(encode.py)에는 그 사본의 이름을 준다. 원본 take는 그대로 두고 프레임은 하드 링크로 잇는다(디스크를 더 쓰지 않는다).
사용: <py> 시간고침.py [--도구 <이름>] <take> <새 take> <고침> …      예: <py> 시간고침.py p0503-2 p0503-2n 미룸:131200:pa0204+900 끝:pa0204+2400
      <py> 시간고침.py <take> <새 take>              고침 없이 — 끄는 화살표의 경로만 이동 시각에 맞춘 사본(2026-12-27 앞에 만든 사본은 경로를 두고 시각만 옮겨서, 물체는 끌리는데 화살표가 제자리에 섰다)
      <py> 시간고침.py 보기 <take>                    말 · 기다림 · 화면이 크게 바뀐 때를 찍는다(고침에 넣을 시각을 고를 때)
      <py> 시간고침.py 시험                           지어낸 take로 스스로 확인한다
고침 — <때>는 원본 take의 ms, <큐 id>+<ms>(그 큐의 말이 끝나고 몇 ms 뒤), <큐 id>@<구절>(그 큐에서 그 구절을 말하기 시작하는 때) 가운데 하나다. 적은 차례와 상관없이 원본의 시각으로 읽는다.
  미룸:<때>:<언제로>   그때부터의 화면을 <언제로>까지 미룬다. 그동안 바로 앞 화면이 서 있고 말은 그대로 이어진다.
                       도구 실습은 산 음성을 틀며 찍어서, AI 답이 말보다 먼저 오면 말이 가리키던 화면이 사라진다(5회차 5-2 — 답이 73초 만에 옴). 답이 뜬 화면만 말이 끝난 뒤로 옮긴다.
  덜기:<때>-<때>       그 사이의 화면을 빼고 뒤를 당긴다. 할 말 없이 AI 답만 기다린 자리에 쓴다(「영상」 「기다림」). 말 · 화살표 이동 · 누르기가 그 사이에 걸리면 멈춘다.
  멈춤:<때>-<때>       그 사이에 바뀐 화면을 뒤 시각에 보인다(그때까지 바로 앞 화면이 선다). 뒤는 밀리지 않는다. 카드나 답이 말보다 먼저 떠 버린 자리에 쓴다.
  늦춤:<때>-<때>:<ms>  그 사이의 조작과 화면을 통째로 <ms> 늦춘다(뒤는 밀리지 않고, 늦춘 만큼 바로 뒤의 선 화면이 줄어든다). 「눌러 주세요」보다 먼저 누른 자리에 쓴다.
  당김:<때>-<때>:<ms>  그 사이의 조작과 화면을 통째로 <ms> 당긴다(바로 앞의 선 화면이 그만큼 줄고, 뒤는 밀리지 않는다). 말이 가리키는 화면이 늦게 나온 자리에 쓴다.
  화면늦춤:<때>-<때>:<ms>  늦춤과 같되 화면만 늦춘다. 화살표와 강조는 말에 맞춰 제때 움직인다. 누른 뒤 저절로 흘러가는 것(토큰 같은)이 그것을 설명하는 말보다 먼저 지나가 버린 자리에 쓴다. 그 사이에 누르기가 있으면 멈춘다.
  늘림:<때>:<ms>       그때의 화면을 <ms> 더 세워 두고 뒤를 모두 민다(말도 함께).
  말:<큐 id>           그 큐의 글과 길이를 지금 산 음성으로 바꾼다. 길어졌으면 늘림을, 짧아졌으면 덜기를 함께 준다. 강조를 새 음성의 구절에 맞추는 것은 이렇게 만든 사본에 한 번 더 돌린다.
  끝:<때>              새 take의 끝. 마지막 말 · 조작보다 앞이면 멈춘다.
  강조끝:<큐 id>#<몇째>:<때>          그 큐의 몇째 강조를 그때 지운다. 말이 다음 이야기로 넘어갔는데 앞 강조가 남아 있을 때
  강조늘림:<큐 id>#<몇째>:<때> · 강조늘림:구간끝 · 강조늘림:누를때까지   그 강조를 그때까지 띄워 둔다. 「누를때까지」는 짚은 단추를 바로 누르러 가느라 꺼진 강조를 그 단추를 누르는 때까지 둔다(없으면 한두 프레임만 번쩍인다). 「구간끝」은 구간의 마지막 조작이 끝나며 지워진 강조를 모두 말이 끝날 때까지 늘린다(말은 이어지는데 네모만 0.7초 번쩍이고 사라진 자리). take 끝까지 두면 다음 구간의 첫 화면과 달라 이음새 검사가 멈춘다
  강조뺌:<큐 id>#<몇째>               그 큐의 몇째 강조를 뺀다(엉뚱한 곳이나 너무 넓은 곳에 그어진 것). 몇째는 이 명령을 부르기 전의 차례다
  강조따로:<큐 id>#<몇째> · 강조따로:모두   상자가 여럿인 네모(box)는 합성기가 모두를 큰 네모 하나로 두른다. 떨어진 대상들을 저마다 두르게(boxes) 바꾼다
  강조:<큐 id>:<모양>:<x>,<y>,<폭>,<높이>:<때>:<때>   강조를 하나 더한다(CSS px — 프레임 화소를 그 take의 pointer-start.json scale로 나눈다. 편마다 다르다 — bpmn도 09_04는 1.5, 나머지는 1.25). 움직이지 않는 화면에만 쓴다. 다시 찍을 때를 위해 큐 생성기의 조작 표에도 함께 넣는다
  사진:<때>-<때>:<사진>   그동안 창 사진을 보인다(<work>/사진/ 아래의 1920×1080 그림 — 편 파일의 g.층.사진과 같은 것). 파일 고르는 창처럼 말에는 있는데 화면에 없던 창에 쓴다
  화살표:<때>:<x>,<y>     그때 화살표를 그 자리(CSS px)로 옮긴다. 사진을 끼운 자리에서 짚을 곳으로
  끼움:<다른 take>@<ms>-<ms>:<때>    다른 take의 그 구간(화면 · 화살표 · 강조 · 누르기)을 그때부터 얹는다. 같은 창을 여는 장면이 다른 편에 이미 찍혀 있을 때(9회차 05의 즐겨찾기 — 06에 있었다)
  갈아끼움:<다른 take>#<몇째>         같은 큐를 다시 찍은 take에서 그 몇째 누르기 뒤를 가져온다(앞은 지금 take 그대로). 화면이 통째로 바뀌는 누르기를 고르면 이은 티가 나지 않고, 앞 구간과의 이음새도 그대로다.
                       구간 가운데 한 화면에만 학생 화면에 없는 것이 찍혔을 때 — 앞 구간 끝 화면(질문을 보낸 시각 같은 것)은 다시 만들 수 없다(5회차 5-2의 에이전트 목록). 다른 고침보다 먼저 한다.
무엇이 나왔는지는 바꾸지 않는다. 프레임을 지어내지 않고 녹화가 받은 프레임(과 진짜 창을 찍은 사진)이 떠 있는 시간만 바꾼다."""
import json, os, shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from common import AUDIO, WORK, tool
import 강조늦음
from 강조늦음 import 말한때
if '--도구' in sys.argv:      # 이 녹화기를 함께 쓰는 도구(bpmn 같은)의 take와 음성을 읽는다
    _i = sys.argv.index('--도구'); _T = tool(sys.argv[_i + 1]); WORK, AUDIO = Path(_T.work), Path(_T.audio); 강조늦음.AUDIO = AUDIO; del sys.argv[_i:_i + 2]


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
    새 = {**x, **{k: x[k] + d for k in 칸 if x.get(k) is not None}}
    if x.get('path') and 'start' in 칸: 새['path'] = [[p[0] + d, *p[1:]] for p in x['path']]      # 끄는 이동은 지나간 자리마다의 시각도 함께 간다 — 두고 가면 물체는 끌리는데 화살표만 제자리에 선다
    return 새


def 경로맞춤(t, 이름=''):      # 경로를 두고 시각만 옮기던 때(2026-12-27 앞)에 만든 사본을 다시 고칠 때 — 첫 점을 이동의 시작에 맞춘다
    for m in t['motions']:
        if m.get('path') and abs(d := m['start'] - m['path'][0][0]) > 1:
            m['path'] = [[p[0] + d, *p[1:]] for p in m['path']]; print(f"{이름}: {m['start'] / 1000:.1f}초의 끌기 경로를 {d / 1000:+.1f}초 옮김")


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


def 당김(t, a, b, d):
    c = a - d; 걸림 = [f"이동 {m['start']:.0f}" for m in t['motions'] if (m['start'] < a and m['end'] > c) or m['start'] < b < m['end']] + [f"누르기 {x['time']:.0f}" for x in t['clicks'] if c <= x['time'] < a] + [f"강조 {h['start']:.0f}" for h in t['highlights'] if c <= h['start'] < a]
    if not a < b or d <= 0 or c < 0 or 걸림: raise SystemExit(f'당김 {a:.0f}-{b:.0f}:{d:.0f}: {" · ".join(걸림) or "때가 틀렸다"}')
    안 = lambda x, k: a <= x[k] < b
    t['frames'] = [f for f in t['frames'] if f['time'] < c] + [{**f, 'time': f['time'] - d, 'sourceTimestamp': f['sourceTimestamp'] - d / 1000} for f in t['frames'] if 안(f, 'time')] + [f for f in t['frames'] if f['time'] >= b]
    t['motions'] = [옮긴(m, -d, 'start', 'end', 'glide') if 안(m, 'start') else m for m in t['motions']]; t['clicks'] = [옮긴(x, -d, 'time') if 안(x, 'time') else x for x in t['clicks']]
    t['highlights'] = [{**h, 'start': h['start'] - (d if 안(h, 'start') else 0), 'end': h['end'] - d if 안(h, 'end') else min(h['end'], c) if h['end'] < a else h['end']} for h in t['highlights']]      # 앞 화면을 가리키던 강조는 새 화면이 뜨기 전에 지운다


def 화면늦춤(t, a, b, d):
    걸림 = [f"누르기 {c['time']:.0f}" for c in t['clicks'] if a <= c['time'] < b + d]
    if not a < b or d <= 0 or b + d > t['duration'] or 걸림: raise SystemExit(f'화면늦춤 {a:.0f}-{b:.0f}:{d:.0f}: {" · ".join(걸림) or "때가 틀렸다"}')
    둘 = {k: t[k] for k in ('motions', 'clicks', 'highlights')}; t.update(motions=[], clicks=[], highlights=[]); 늦춤(t, a, b, d); t.update(둘)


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


def 누르러간(t):      # (강조, 누른 때) — 짚은 상자 안을 누르러 화살표가 떠나며 꺼진 강조. 그사이에 다른 강조가 뜨면 넣지 않는다
    for h in t['highlights']:
        c = next((c for c in t['clicks'] if h['end'] - 5 <= c['time'] <= h['end'] + 2500), None)
        if h.get('endBy') == '커서 이동' and c and any(x - 14 <= c['x'] <= x + w + 14 and y - 14 <= c['y'] <= y + v + 14 for x, y, w, v in h['rects']) and not any(h['end'] < o['start'] < c['time'] for o in t['highlights']): yield h, c['time']


def 얹기(t, a, b, 장들):      # [a, b)의 화면을 장들로 바꾸고, b부터는 그때 떠 있을 화면으로 돌아온다
    바탕 = t['frames'][0]['sourceTimestamp'] - t['frames'][0]['time'] / 1000; 장 = lambda f, 때: {**f, 'time': 때, 'sourceTimestamp': 바탕 + 때 / 1000}
    뒤 = [f for f in t['frames'] if f['time'] >= b]; 이음 = [] if 뒤 and 뒤[0]['time'] <= b + 60 or b >= t['duration'] else [장([f for f in t['frames'] if f['time'] < b][-1], b)]
    t['frames'] = [f for f in t['frames'] if f['time'] < a] + [장(f, 때) for f, 때 in 장들] + 이음 + 뒤


def 빈자리(t, a, b, 무엇):
    걸림 = [f"이동 {m['start']:.0f}" for m in t['motions'] if m['start'] < b and m['end'] > a] + [f"누르기 {c['time']:.0f}" for c in t['clicks'] if a <= c['time'] < b] + [f"강조 {h['start']:.0f}" for h in t['highlights'] if a <= h['start'] < b]
    if not 0 <= a < b <= t['duration'] or 걸림: raise SystemExit(f'{무엇} {a:.0f}-{b:.0f}: {" · ".join(걸림) or "때가 틀렸다"}')


def 큐때(t, ms): return max((x for x in t['actions'] if x['time'] <= ms), key=lambda x: x['time'], default=t['actions'][0])['id']


def 이동넣기(t, 새):      # 이동을 끼우고, 바로 뒤 이동이 새 자리에서 떠나게 한다
    앞 = [m for m in t['motions'] if m['start'] < 새[0]['start']]; 뒤 = [m for m in t['motions'] if m['start'] >= 새[0]['start']]
    if not 앞: raise SystemExit(f"이동 {새[0]['start']:.0f}: 앞에 화살표 이동이 없어 떠날 자리를 모른다")
    새[0]['from'] = {'x': 앞[-1]['x'], 'y': 앞[-1]['y']}
    if 뒤: 뒤[0] = {**뒤[0], 'from': {'x': 새[-1]['x'], 'y': 새[-1]['y']}}
    t['motions'] = 앞 + 새 + 뒤


def 사진(t, a, b, 이름):
    if any(a <= c['time'] < b for c in t['clicks']): raise SystemExit(f'사진 {a:.0f}-{b:.0f}: 그사이에 누르기가 있다')
    얹기(t, a, b, [({'file': f"frames/사진_{이름.replace('/', '_').rsplit('.', 1)[0]}.jpg", '사진': 이름}, a)]); t['highlights'] = [{**h, 'end': a} if h['start'] < a < h['end'] else h for h in t['highlights']]


def 화살표(t, a, x, y):
    앞 = [m for m in t['motions'] if m['start'] < a][-1:]; d = ((앞[0]['x'] - x) ** 2 + (앞[0]['y'] - y) ** 2) ** .5 if 앞 else 0; ms = round(max(260, min(620, 200 + d * .4)))
    걸림 = [f"이동 {m['start']:.0f}" for m in t['motions'] if m['start'] < a + ms and m['end'] > a] + [f"누르기 {k['time']:.0f}" for k in t['clicks'] if a <= k['time'] < a + ms]
    if 걸림: raise SystemExit(f'화살표 {a:.0f}: {" · ".join(걸림)}')
    이동넣기(t, [{'start': a, 'end': a + ms, 'x': x, 'y': y, 'from': None, 'planned_ms': ms, 'glide': a, 'cue': 큐때(t, a)}])


def 끼움(t, a, 이름, c, e, 다른=None):
    u = 다른 or json.loads((WORK / 이름 / 'timing.json').read_text(encoding='utf-8')); d = a - c; b = a + e - c; 빈자리(t, a, b, f'끼움 {이름}'); q = 큐때(t, a); 속 = lambda 칸, 첫: [x for x in u[칸] if c <= x[첫] < e]
    if any(m['end'] > e for m in 속('motions', 'start')): raise SystemExit(f'끼움 {이름}: 이동 가운데서 자른다')
    장 = 속('frames', 'time'); 앞장 = [] if 장 and 장[0]['time'] - c <= 150 else [f for f in u['frames'] if f['time'] < c][-1:]      # 곧바로 바뀌는 화면이면 그 앞의 것(다른 편의 화면)은 비치지 않는다
    얹기(t, a, b, [({**f, 'take': 이름}, a if i == 0 else f['time'] + d) for i, f in enumerate(앞장 + 장)])
    새 = [{**옮긴(m, d, 'start', 'end', 'glide'), 'cue': q} for m in 속('motions', 'start')]
    if any(m.get('path') for m in 새): raise SystemExit(f'끼움 {이름}: 끄는 이동은 끼우지 않는다')
    if 새: 이동넣기(t, 새)
    t['clicks'] = sorted(t['clicks'] + [{**옮긴(x, d, 'time'), 'cue': q} for x in 속('clicks', 'time')], key=lambda x: x['time'])
    t['highlights'] = sorted([{**h, 'end': a} if h['start'] < a < h['end'] else h for h in t['highlights']] + [{**옮긴(h, d, 'start', 'end'), 'cue': q, 'end': min(h['end'], e) + d} for h in 속('highlights', 'start')], key=lambda h: h['start'])


def 고치기(t, 고침들):
    for s in [s for s in 고침들 if s.startswith('갈아끼움:')]: 이름, k = s.split(':', 1)[1].rsplit('#', 1); 갈아끼움(t, 이름, int(k))
    고침들 = [s for s in 고침들 if not s.startswith('갈아끼움:')]
    할일, 말들 = [], []; 강조들 = [s for s in 고침들 if s.startswith('강조')]; 고침들 = [s for s in 고침들 if not s.startswith('강조')]
    뺄 = []; 원래 = {}
    for h in t['highlights']: 원래.setdefault(h['cue'], []).append(h)      # 「몇째」는 이 명령을 부르기 전의 차례
    for s in 강조들:      # 시간을 옮기기 전에 고친다 — 그 뒤 미룸 · 덜기가 함께 옮긴다
        이름, 값 = s.split(':', 1)
        if 이름 == '강조뺌':
            q, k = 값.split('#'); H = [h for h in t['highlights'] if h['cue'] == q and h.get('endBy') != '더함']
            if not 1 <= int(k) <= len(H): raise SystemExit(f'{s}: 그 큐의 강조는 {len(H)}개다')
            뺄.append(id(H[int(k) - 1])); continue
        if 이름 == '강조늘림':
            if 값 == '누를때까지':
                for h, c in 누르러간(t): h.update(end=c, endBy='누름')
                continue
            if 값 == '구간끝': H, w = [h for h in t['highlights'] if h.get('endBy') == '구간 끝'], max(a['time'] + a['duration'] for a in t['actions'])
            else: (q, k), w = 값.split(':', 1)[0].split('#'), 때(t, 값.split(':', 1)[1]); H = 원래.get(q, [])[int(k) - 1:int(k)]
            if not H or any(not h['end'] < w <= t['duration'] for h in H): raise SystemExit(f'{s}: 늘릴 강조가 없거나 때가 틀렸다')
            for h in H: h.update(end=w, endBy='강조늘림')
            continue
        if 이름 == '강조따로':
            H = [h for h in t['highlights'] if h['shape'] == 'box' and len(h['rects']) > 1] if 값 == '모두' else 원래.get(값.split('#')[0], [])[int(값.split('#')[1]) - 1:int(값.split('#')[1])]
            if not H or any(h['shape'] != 'box' or len(h['rects']) < 2 for h in H): raise SystemExit(f'{s}: 상자가 여럿인 네모가 아니다')
            for h in H: h['shape'] = 'boxes'
            continue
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
        elif 이름 == '당김': a, b = 값.split('-'); b, d = b.rsplit(':', 1); 할일.append((때(t, a), 0, 당김, (때(t, a), 때(t, b), float(d))))
        elif 이름 == '화면늦춤': a, b = 값.split('-'); b, d = b.rsplit(':', 1); 할일.append((때(t, a), 0, 화면늦춤, (때(t, a), 때(t, b), float(d))))
        elif 이름 == '늘림': a, d = 값.rsplit(':', 1); 할일.append((때(t, a), 0, 늘림, (때(t, a), float(d))))
        elif 이름 == '사진': a, 나 = 값.split('-', 1); b, 그림 = 나.split(':', 1); 할일.append((때(t, a), 0, 사진, (때(t, a), 때(t, b), 그림)))
        elif 이름 == '화살표': a, xy = 값.rsplit(':', 1); 할일.append((때(t, a), 0, 화살표, (때(t, a), *(float(v) for v in xy.split(',')))))
        elif 이름 == '끼움': 다른, 나 = 값.split('@', 1); 사이, a = 나.split(':', 1); 할일.append((때(t, a), 0, 끼움, (때(t, a), 다른, *(float(v) for v in 사이.split('-')))))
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
    t = json.loads((src / 'timing.json').read_text(encoding='utf-8')); 전 = t['duration']; 경로맞춤(t, 이름); 고치기(t, 고침들); t['시간고침'] = {'원본': 이름, '고침': 고침들}
    (dst / 'frames').mkdir(parents=True)
    for f in t['frames']:      # 다른 take에서 온 프레임은 이름이 겹치지 않게 그 take 이름을 앞에 붙인다
        그림 = f.pop('사진', None)
        if 그림:
            from PIL import Image
            im = Image.open(WORK / '사진' / 그림).convert('RGB')
            if im.size != (1920, 1080): raise SystemExit(f'{그림}: 크기가 {im.size} — 1920×1080이어야 한다')
            im.save(dst / f['file'], quality=95); continue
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
    def 새(): return {'duration': 10000, 'frames': [{'file': f'frames/{i}.jpg', 'time': i * 1000, 'sourceTimestamp': 100 + i} for i in range(10)], 'actions': [{'id': 'aa0001', 'time': 1000, 'duration': 6000, 'actionStart': 1000, 'actionEnd': 2000, 'commit': None}], 'motions': [{'start': 1500, 'end': 1800, 'glide': 1500, 'x': 5, 'y': 5, 'planned_ms': 300}], 'clicks': [], 'waits': [{'start': 2000, 'end': 4000, 'cue': 'aa0001', 'label': 'x'}], 'highlights': [{'cue': 'aa0001', 'shape': 'box', 'start': 1800, 'end': 4000, 'rects': []}]}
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
    def 끄는(): t = 새(); s = t['motions'][0]; s['path'] = [[s['start'], 1, 1], [s['end'], 5, 5]]; return t
    for 고 in ('늦춤:1400-3000:1000', '늘림:1200:700', '당김:1400-3000:300', '덜기:200-900', '미룸:1200:2600'):
        m = 고치기(끄는(), [고])['motions'][0]; assert m['path'][0][0] == m['start'] != 새()['motions'][0]['start'] and m['path'][-1][0] == m['end'], (고, m)
    t = 끄는(); t['motions'][0]['path'] = [[p[0] + 3000, *p[1:]] for p in t['motions'][0]['path']]; 경로맞춤(t, '옛 사본'); assert t['motions'][0]['path'][0][0] == t['motions'][0]['start']
    t = 새(); 늘림(t, 7000, 1500); 말(t, 'aa0001', {'text': '새 글', 'duration_ms': 7500}); assert t['actions'][0]['duration'] == 7500 and t['duration'] == 11500
    t = 새(); t['actions'].append({'id': 'aa0002', 'time': 7500, 'duration': 500})
    try: 말(t, 'aa0001', {'text': '새 글', 'duration_ms': 7500}); raise AssertionError('말이 겹치는데 지나갔다')
    except SystemExit: pass
    t = 고치기(새(), ['강조:aa0001:band:1,2,3,4:2000:3000', '강조뺌:aa0001#1']); assert [h['shape'] for h in t['highlights']] == ['band']
    t = 새(); t['motions'].append({'start': 5100, 'end': 5400, 'glide': 5100}); 고치기(t, ['당김:5000-6500:2000']); assert [(f['file'][7], round(f['time'])) for f in t['frames'] if 2000 <= f['time'] <= 7000] == [('2', 2000), ('5', 3000), ('6', 4000), ('7', 7000)] and t['motions'][1]['start'] == 3100 and t['highlights'][0]['end'] == 3000 and t['duration'] == 10000, (t['frames'], t['highlights'])
    t = 새(); 전 = 새(); 고치기(t, ['화면늦춤:3000-4500:2000']); assert [(f['file'][7], round(f['time'])) for f in t['frames'] if 2000 <= f['time'] <= 7000] == [('2', 2000), ('3', 5000), ('4', 6000), ('6', 6500), ('7', 7000)] and all(t[k] == 전[k] for k in ('motions', 'clicks', 'highlights')), t['frames']
    t = 고치기(새(), ['강조늘림:aa0001#1:6000']); assert t['highlights'][0]['end'] == 6000
    t = 새(); t['highlights'][0]['endBy'] = '구간 끝'; assert 고치기(t, ['강조늘림:구간끝'])['highlights'][0]['end'] == 7000
    t = 새(); t['highlights'][0].update(endBy='커서 이동', end=1815, rects=[[10, 10, 30, 30]]); t['clicks'] = [{'time': 2300, 'x': 20, 'y': 20}, {'time': 9000, 'x': 20, 'y': 20}]; assert 고치기(t, ['강조늘림:누를때까지'])['highlights'][0]['end'] == 2300
    t = 새(); t['highlights'][0].update(endBy='커서 이동', end=1815, rects=[[10, 10, 30, 30]]); t['clicks'] = [{'time': 2300, 'x': 200, 'y': 20}]; assert 고치기(t, ['강조늘림:누를때까지'])['highlights'][0]['end'] == 1815
    def 넓은(): t = 새(); t['motions'].append({'start': 8000, 'end': 8300, 'x': 9, 'y': 9, 'from': {'x': 5, 'y': 5}, 'glide': 8000, 'planned_ms': 300}); return t
    t = 고치기(넓은(), ['사진:5100-7200:가/나.png', '화살표:5200:50,60', '강조:aa0001:box:1,2,3,4:5900:7000']); F = [(f['file'][7:10], round(f['time'])) for f in t['frames'] if 5000 <= f['time'] <= 8000]
    assert F == [('5.j', 5000), ('사진_', 5100), ('7.j', 7200), ('8.j', 8000)] and [m['x'] for m in t['motions']] == [5, 50, 9] and t['motions'][2]['from'] == {'x': 50, 'y': 60} and [round(h['start']) for h in t['highlights']] == [1800, 5900], (F, t['motions'], t['highlights'])
    u = 새(); u['frames'] = [{**f, 'file': f"frames/u{i}.jpg"} for i, f in enumerate(u['frames'])]; u['motions'] = [{'start': 2100, 'end': 2400, 'x': 70, 'y': 7, 'from': {'x': 1, 'y': 1}, 'glide': 2100, 'planned_ms': 300}]; u['highlights'][0].update(start=2500, end=9000); t = 넓은(); 끼움(t, 4500, 'u', 1500, 4000, u); F = [(f['file'][7:9], round(f['time']), f.get('take')) for f in t['frames'] if 4000 <= f['time'] <= 8000]
    assert F == [('4.', 4000, None), ('u1', 4500, 'u'), ('u2', 5000, 'u'), ('u3', 6000, 'u'), ('7.', 7000, None), ('8.', 8000, None)] and [(m['start'], m['from']['x'] if m.get('from') else None) for m in t['motions']] == [(1500, None), (5100, 5), (8000, 70)] and [(h['start'], h['end']) for h in t['highlights']] == [(1800, 4000), (5500, 7000)], (F, t['motions'], t['highlights'])
    두네모 = {'cue': 'aa0001', 'shape': 'box', 'rects': [[1, 1, 9, 9], [90, 1, 9, 9]], 'start': 3000, 'end': 3500}
    for g, 답 in (('강조따로:모두', ['box', 'boxes']), ('강조따로:aa0001#2', ['box', 'boxes'])):
        t = 새(); t['highlights'].append(dict(두네모)); t['highlights'][0]['shape'] = 'box'; assert [h['shape'] for h in 고치기(t, [g])['highlights']] == 답
    def 둘(찍은때, 누른때): return {**새(), 'frames': [{'file': f'frames/{i}.jpg', 'time': i * 1000 + 찍은때, 'sourceTimestamp': 100 + i} for i in range(10)], 'clicks': [{'time': 누른때, 'cue': 'aa0001'}], 'actions': [{'id': 'aa0001', 'time': 1000, 'duration': 3000, 'actionEnd': 누른때 + 500}, {'id': 'aa0002', 'time': 누른때 + 2000, 'duration': 900, 'actionEnd': 누른때 + 2100}], 'highlights': [{'cue': 'aa0002', 'shape': 'box', 'rects': [[1, 2, 3, 4]], 'start': 누른때 + 2050, 'end': 누른때 + 3000}]}
    t = 둘(0, 3500); 갈아끼움(t, 'uu', 1, 둘(100, 3400)); assert [(f.get('take'), round(f['time'])) for f in t['frames']] == [(None, 0), (None, 1000), (None, 2000), (None, 3000), *(('uu', i * 1000 + 200) for i in range(4, 10))] and t['duration'] == 10100, t['frames']
    assert [(a['time'], a['actionEnd']) for a in t['actions']] == [(1000, 4000), (5500, 5600)] and [h['start'] for h in t['highlights']] == [5550] and abs(t['frames'][-1]['sourceTimestamp'] - 109.2) < 1e-6, t
    for u in (둘(0, 4500), {**둘(0, 3500), 'clicks': []}):
        try: 갈아끼움(둘(0, 3500), 'uu', 1, u); raise AssertionError('멈춰야 하는데 지나갔다')
        except SystemExit: pass
    누른 = 새(); 누른['clicks'] = [{'time': 4500, 'cue': 'aa0001'}]
    try: 고치기(누른, ['화면늦춤:3000-4000:1000']); raise AssertionError('늦춘 화면이 누르기를 덮는데 지나갔다')
    except SystemExit: pass
    for g in (['사진:1000-1400:가.png', '늘림:1600:500'], ['화살표:1400:1,1'], ['강조늘림:구간끝'], ['강조늘림:aa0001#1:3000'], ['강조늘림:aa0001#1:12000'], ['당김:2000-3000:500'], ['당김:3000-4000:4000'], ['화면늦춤:3000-4000:9000'], ['강조따로:모두'], ['강조따로:aa0001#1'], ['강조따로:aa0001#3'], ['강조뺌:aa0001#2'], ['멈춤:1400-1600'], ['늦춤:1600-3000:500'], ['늘림:1600:500'], ['강조끝:aa0001#2:3000'], ['강조끝:aa0001#1:9000'], ['강조:aa0001:네모:1,2,3,4:1:2'], ['덜기:3000-8000'], ['덜기:200-1600'], ['미룸:4000:3000'], ['미룸:500:9000'], ['끝:5000'], ['미룸:4000:bb0001+1'], ['없음:1']): 멈추나(g)
    print('시험 통과 — 미룸 · 덜기 · 멈춤 · 늦춤 · 당김 · 화면늦춤 · 늘림 · 말 · 끝 · 강조 · 사진 · 화살표 · 끼움 · 갈아끼움, 멈춰야 할 스물아홉 가지')


if __name__ == '__main__':
    A = sys.argv[1:]
    if A == ['시험']: 시험()
    elif len(A) == 2 and A[0] == '보기': 보기(A[1])
    elif len(A) >= 2: 만들기(A[0], A[1], A[2:])
    else: raise SystemExit(__doc__)
