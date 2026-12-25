"""녹화 한 take에서 끄는 동안 화면이 끊긴 곳을 찾는다. 쓰는 법: <py> 끊김.py <take>   (0.4초 넘게 비면 그 큐를 적고 종료 1)
화살표는 합성할 때 그리므로, 화살표만 움직이는 동안에는 페이지가 가만히 있고 프레임이 없는 것이 맞다 — 포털 measure.py의 「이동 중 공백」은 여기서 쓸 수 없다(첫 녹화가 1.5초 이동 하나로 멈췄다).
기호나 종이를 끄는 동안에는 잡은 것이 화면에서 따라 움직이니 프레임이 이어져야 한다. 토큰이 가는 동안도 같다 — 11회차 02의 7절 첫 녹화는
PC가 몇 초씩 바빠 토큰이 1초에 여섯 장만 찍혔는데, 끄는 동안만 재던 때라 그대로 통과했다."""
import json, sys
from pathlib import Path
여기 = Path(__file__).resolve().parent; sys.path.insert(0, str(여기.parents[1] / '포털/촬영도구'))
import measure
from common import tool
sys.stdout.reconfigure(encoding='utf-8'); 한도 = 400
def 재기(t):
    """(끌기 수, 가장 긴 공백 ms, [(큐, 공백)…])"""
    T = measure.frame_times(t); L = [(m['cue'], measure.motion_gaps(m, T)[1]) for m in t['motions'] if m.get('path')]
    return len(L), max((g for _, g in L), default=0), [x for x in L if x[1] > 한도]
def 토큰(t):
    """[(큐, 때 ms, 벌어진 곳 수)…] — 토큰이 가기를 기다린 동안(진행기가 waits에 「토큰」으로 남긴다) 프레임이 0.2초 넘게 벌어진 곳이 셋 이상인 자리"""
    나쁨 = []
    for w in t.get('waits') or []:
        L = [f['time'] for f in t['frames'] if w['start'] <= f['time'] <= w['end'] - 300]; 수 = sum(b - a > 200 for a, b in zip(L, L[1:]))
        if w.get('label') == '토큰' and 수 >= 3: 나쁨.append((w['cue'], round(w['start']), 수))
    return 나쁨
if __name__ == '__main__':
    d = Path(tool('bpmn').work) / sys.argv[1]; t = json.loads((d / 'timing.json').read_text(encoding='utf-8')); 수, 큰, 나쁨 = 재기(t); 띄엄 = 토큰(t)
    print(f"{t['duration'] / 60000:.1f}분 · 큐 {len(t['actions'])} · 누름 {len(t['clicks'])} · 강조 {len(t.get('highlights') or [])} · 끌기 {수}(가장 긴 공백 {큰}ms)" + ''.join(f' · 끊김 {q} {g}ms' for q, g in 나쁨) + ''.join(f' · 토큰이 띄엄띄엄 {q} {c}ms부터 {k}곳' for q, c, k in 띄엄))
    sys.exit(1 if 나쁨 or 띄엄 or t.get('error') or not t['frames'] else 0)
