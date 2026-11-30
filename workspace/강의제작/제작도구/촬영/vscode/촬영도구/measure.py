"""구간 하나 실측(합성 없이): 이동별 최대 프레임 공백, 클릭 오차, 문장보다 늦은 조작 — 그리고 그 take에서 바로 볼 곳(「볼 곳」 줄들).
언제: run.sh rec가 구간 하나를 찍을 때마다 끝에 돈다(합친 뒤 몰아서 보지 않는다). 다시 볼 때는 ./run.sh measure <구간 이름>.
사용: python measure.py <구간 이름>   (config.json의 work 아래 폴더)
볼 곳(판정이 아니라 먼저 볼 자리 — 영상 V-14): 오류로 멈춘 take · 말이 끝난 뒤에 실행된 조작 · 말 사이가 2.6초 넘게 빈 자리(말 없는 기다림인지 본다) · 0.8초도 못 떠 있던 강조 · 그 큐의 말이 끝난 뒤에야 그려진 강조 ·
구간 끝에 남은 그림을 걷은 시각(cut) · Codex 답(걸린 시간 · 한도 · 답 머리 — 대본 「Codex 답에 맞출 큐」와 견준다). 오류가 있으면 종료 코드 1."""
import json, sys
from PIL import Image
from common import WORK

d = WORK / sys.argv[1]
t = json.loads((d / 'timing.json').read_text(encoding='utf-8')); st = t['start'] or 0
src = sorted(f['sourceTimestamp'] * 1000 - st for f in t['frames'])
# 이동 시작(m.start)부터 첫 프레임까지는 화살표 애니메이션이 출발하기 전이라 화면 변화가 없다(출발 지연). 끊김 판정은
# 첫 프레임 이후 이동 중 공백으로 하고, 출발 지연은 따로 기록한다(2026-10-23 take-27: 100ms 넘는 공백 7개가 모두 출발 직전).
gaps, starts = [], []
for m in t['motions']:
    v = [x for x in src if m['start'] <= x <= m['end']]
    if not v:
        gaps.append(round(m['end'] - m['start'])); starts.append(None); continue
    starts.append(round(v[0] - m['start']))
    g = [b - a for a, b in zip(v, v[1:] + [m['end']])]
    gaps.append(round(max(g)))
es = json.loads((d / 'end-state.json').read_text(encoding='utf-8')); clicks = es['clicks']
# pointer.applied: 녹화 중 실제 입력이 화살표를 옮긴 횟수(이동은 모두 애니메이션이므로 0이어야 함). heldAfterFinish: 막아 낸 늦은 입력 수.
off = [round(max(abs(c['px'] - c['x']), abs(c['py'] - c['y'])), 1) for c in clicks]
late = [a['id'] for a in t['actions'] if a.get('commit') and a['commit'] > a['time'] + a['duration'] + 50]
banner = update = 0  # VS Code에는 Notion 오류 막대 검사가 없다
print(json.dumps({'segment': sys.argv[1], 'error': (t['error'] or '')[:300], 'duration_s': round(t['duration'] / 1000, 1), 'cues': len(t['actions']),
                  'moves': len(gaps), 'start_delay_max_ms': max([x for x in starts if x is not None], default=None), 'max_gap_ms': max(gaps) if gaps else None, 'gaps_over_100': [g for g in gaps if g >= 100],
                  'click_offset_max_px': max(off) if off else None, 'pointer': es.get('pointer'), 'late_commits': late, 'banner_frames': banner + update, 'update_banner_frames': update,
                  'last_motion': {'x': round(t['motions'][-1]['x'], 1), 'y': round(t['motions'][-1]['y'], 1)} if t['motions'] else None,
                  'last_frame': t['frames'][-1]['file'] if t['frames'] else None}, ensure_ascii=False))
# ── 볼 곳: 구간을 찍자마자 그 자리에서 본다 ──
acts, see = t['actions'], []
if t.get('error'):
    see.append('오류로 멈춘 take — ' + str(t['error']).split(chr(10))[0][:200])
if late:
    see.append('말이 끝난 뒤에 실행된 조작(말이 화면보다 앞섬): ' + ' '.join(late))
for a, b in zip(acts, acts[1:]):
    gap = b['time'] - (a['time'] + a['duration'])
    if gap > 2600:
        see.append(f"말 사이 {gap / 1000:.1f}초 빔: {a['id']} → {b['id']} (말 없는 기다림 · 긴 조작이면 그대로, 아니면 그 자리 화면을 본다)")
end = {a['id']: a['time'] + a['duration'] for a in acts}
for h in t.get('highlights', []):
    if h.get('start') is None:
        continue
    if h.get('end') is not None and h['end'] - h['start'] < 800:
        see.append(f"강조가 {(h['end'] - h['start']) / 1000:.1f}초만 뜸: {h['cue']} {h['shape']} ({h.get('endBy')})")
    if h['cue'] in end and h['start'] > end[h['cue']] + 300:
        see.append(f"강조가 그 말이 끝난 뒤에 그려짐: {h['cue']} {h['shape']} (말 끝 뒤 {(h['start'] - end[h['cue']]) / 1000:.1f}초)")
r = t.get('result') or {}
for line in see:
    print('볼 곳 · ' + line)
if r.get('cut') is not None:
    print(f"구간 끝 cut {r['cut']}ms(녹화 {round(t['duration'])}ms) — encode.py가 여기까지만 쓴다")
if r.get('answer'):
    print(f"Codex 답({round((r.get('codexMs') or 0) / 1000)}초 · 한도 {r.get('used')}% · 기다림 말 {r.get('waitLines')}): " + ' '.join(str(r['answer']).split())[:300])
    print('  → 다음 구간을 찍기 전에 이 답을 대본 「Codex 답에 맞출 큐」와 견주고, 다르면 그 큐의 말과 찾는 글 표(FIND · PICK)를 맞춘다')
print(f"볼 곳 {len(see)}곳" + (' — 없음' if not see else ''))
sys.exit(1 if t.get('error') else 0)
