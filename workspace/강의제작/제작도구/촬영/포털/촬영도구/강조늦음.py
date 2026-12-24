"""찍은 구간에서 강조와 누르기가 그 말과 얼마나 어긋났는지 잰다(합성 앞 — 녹화만 끝나면 된다). measure.py는 화살표가 움직이는 동안의 끊김만 재고 이것은 재지 않는다.
사용: python 강조늦음.py <큐.json> <take …>        예: python 강조늦음.py ../통합_04_03_인제스천들여다보기_큐.json p0403-3 p0403-4
까닭: 녹화기(segs/map.mjs)는 구절이 나올 때를 글자 수 비율로 어림해 움직이기 시작하고, 짚을 자리를 잰 뒤에야 강조를 띄운다. PC가 바쁘면 그 사이가 늘어난다 — 4회차 포털 편(2026-12-24)은 다른 세션의 시험으로
  CPU가 찬 때 찍은 구간에서 강조가 말보다 3~9초 늦게 떴는데, 녹화 오류도 measure.py의 이상도 없었다. 한가할 때 다시 찍으니 모두 제때 떴다.
재는 법: 말한 때는 산 음성의 글자 시각(<큐>.json alignment)에서, 뜬 때는 timing.json highlights에서 읽는다. 표시를 다는 것 — 늦음(강조 +1.5초, 누르기 +2.5초 넘게) · 이름(−2.0초보다 일찍) · 짧음(1초도 안 떠 있음).
  짧음은 대개 강조 바로 뒤에 누르기 · 굴리기가 와서 번쩍하고 사라진 것이다 — PC가 아니라 큐 탓이니, 누르는 때를 뒤 구절로 옮기거나 강조를 앞 구절에 건다.
표시가 있으면 종료 코드 1. 「늦음」이 여럿이면 PC가 한가할 때 그 구간을 다시 찍는다."""
import json, sys
from pathlib import Path
from common import AUDIO, WORK
sys.stdout.reconfigure(encoding='utf-8')


def 말한때(q, cue, phrase):
    """큐 안에서 그 구절을 말하기 시작한 초. 음성에 보낸 글은 read_as로 바뀌어 있어 구절도 같게 바꿔 찾고, 그래도 없으면 글자 비율로 어림한다."""
    d = json.loads((AUDIO / f"{cue['id']}.json").read_text(encoding='utf-8')); al = d.get('alignment')
    if not al: return d['duration_ms'] / 1000 * cue['text'].index(phrase) / len(cue['text'])
    s = ''.join(al['characters']); p = phrase
    for a, b in (q.get('read_as') or {}).items(): p = p.replace(a, b)
    i = s.find(p)
    return al['character_start_times_seconds'][i if i >= 0 else min(len(s) - 1, round(len(s) * cue['text'].index(phrase) / len(cue['text'])))]


def main(argv):
    if len(argv) < 2: sys.exit(__doc__)
    q = json.loads(Path(argv[0]).read_text(encoding='utf-8')); Q = {c['id']: c for c in q['cues']}; 표시 = 0
    for take in argv[1:]:
        t = json.loads((WORK / take / 'timing.json').read_text(encoding='utf-8')); H, K = list(t['highlights']), list(t['clicks'])
        for a in t['actions']:
            for o in Q[a['id']]['ops']:
                at = o[-1].get('at') if isinstance(o[-1], dict) else None; 강조 = o[0] == 'point' and o[1].get('hl'); L = H if 강조 else K if o[0] == 'click' else None
                if L is None: continue
                x = next((v for v in L if v['cue'] == a['id']), None)
                if x is None: print(f"{take} {a['id']} 기록 없음 — {o[0]} 「{at}」"); 표시 += 1; continue
                L.remove(x)
                if not at: continue      # 앞 조작에 바로 잇는 것은 말에 걸려 있지 않다
                말 = a['time'] / 1000 + 말한때(q, Q[a['id']], at); 뜸 = x['start' if 강조 else 'time'] / 1000; 늦음 = 뜸 - 말
                m = ' ← 늦음' if 늦음 > (1.5 if 강조 else 2.5) else ' ← 이름' if 늦음 < -2.0 else ''; 떠 = ''
                if 강조:      # 구간 끝에 끝난 강조는 합성이 그 큐의 말이 끝날 때까지 그린다(encode.py)
                    끝 = max(x['end'], a['time'] + a['duration']) if x.get('endBy') == '구간 끝' else x['end']; 떠 = f"떠 있음 {끝 / 1000 - 뜸:5.1f}"; m += ' ← 짧음' if 끝 / 1000 - 뜸 < 1.0 else ''
                표시 += bool(m); print(f"{take} {a['id']} {강조 or '누름':9} 「{at[:14]}」 말 {말:6.1f} 뜸 {뜸:6.1f} 늦음 {늦음:+5.1f} {떠}{m}")
    print('표시한 것', 표시); sys.exit(1 if 표시 else 0)


if __name__ == '__main__': main(sys.argv[1:])
