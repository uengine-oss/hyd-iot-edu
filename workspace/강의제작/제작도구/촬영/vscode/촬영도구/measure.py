"""구간 하나 실측(합성 없이): 이동별 최대 프레임 공백, 클릭 오차 — 그리고 그 take에서 바로 볼 곳(「볼 곳」 줄들).
언제: run.sh rec가 구간 하나를 찍을 때마다 끝에 돈다(합친 뒤 몰아서 보지 않는다). 맞춤.py로 맞춘 take를 만든 뒤에도 그 take로 다시 돌린다. 다시 볼 때는 ./run.sh measure <take 이름>.
사용: python measure.py <take 이름>   (config.json의 work 아래 폴더)
take는 두 가지다 — 녹화한 말 없는 take(timing.json silent: true, 꼴은 ctrl.mjs 머리말)와 말이 있는 take(맞춤.py가 만든 맞춘 take, 또는 말을 기다리며 찍은 옛 take).
볼 곳(판정이 아니라 먼저 볼 자리 — 영상 V-14):
- 둘 다: 오류로 멈춘 take · 끊김 후보 이동(어디를 볼지 고르는 문턱 — 다시 찍을지는 실제 속도로 틀어 보고 정한다, 아래 주석) · 구간 끝에 남은 그림을 걷은 시각(cut) · Codex 답(걸린 시간 · 한도 · 답 머리 — 이 답으로 다음 단계를 할 수 있는지 영상 V-13대로 본다. 말은 찍힌 화면과 이 답을 보고 쓴다).
- 말이 있는 take: 말이 끝난 뒤에 실행된 조작(말이 화면보다 앞섬) · 말 사이가 2.6초 넘게 빈 자리(말 없는 기다림인지 본다) · 0.8초도 못 떠 있던 강조 · 그 큐의 말이 끝난 뒤에야 그려진 강조.
  넷 다 말 시각과 조작 · 강조 시각을 견주는 것이라, 말 없는 take에서는 잴 것이 없다(말이 없고, 쉼 · 멈춤은 맞추기가 정한다) — 맞춘 take에서 잰다.
- 말 없는 take: 화면이 서지 않은 자리(settled · seg_end의 still: false — 맞추기는 그 앞에서 멈춰 늘릴 수 없으면 멈춘다)와 말 없는 take의 꼴(ctrl.mjs 머리말)이 온전한가(닻 차례 · 큐마다 큐 시작 · 숨긴 그림이 다시 그릴 값을 다 가졌는가 ·
  펜 그림 정의 · 글 지도 파일 · cut이 구간 끝 닻인가 — 맞추기 · 얹기가 읽는 칸). 그 꼴이 아니면 그 칸을 대며 종료 코드 1.
오류가 있거나 그 꼴이 아니면 종료 코드 1."""
import json, sys
from common import WORK

KINDS = {'settled', 'cue_start', 'first_op', 'commit', 'phrase', 'piece', 'submit', 'wait_start', 'answer_done', 'answer_pass', 'speech_end', 'seg_end'}   # 말 없는 take의 닻 종류(ctrl.mjs 머리말)
name = sys.argv[1]
d = WORK / name
t = json.loads((d / 'timing.json').read_text(encoding='utf-8')); st = t['start'] or 0
silent = t.get('silent') is True
fr = sorted(({'src': f['sourceTimestamp'] * 1000 - st, 'file': f['file']} for f in t['frames']), key=lambda f: f['src'])
# 이동 시작(m.start)부터 첫 프레임까지는 화살표 애니메이션이 출발하기 전이라 화면 변화가 없다(출발 지연). 끊김 판정은
# 첫 프레임 이후 이동 중 공백으로 하고, 출발 지연은 따로 기록한다(2026-10-23 take-27: 100ms 넘는 공백 7개가 모두 출발 직전).
# 공백은 화살표 애니메이션이 도는 동안(이동 시작 ~ 시작 + planned_ms)만 잰다. 그 뒤 실제 입력이 늦게 끝나 이동 기록이 길어져도 화살표는 서 있어 화면이 바뀌지 않으니
# 프레임이 오지 않는 것이 맞다(자가시험 draw_check.mjs ③과 같은 셈).
# 공백마다 그 앞뒤 프레임 파일을 남긴다 — 그 두 장을 열어 화살표가 튀었는지 본다(공백 동안 화살표 애니메이션은 계속 가므로, 뒤 프레임에서 화살표가 멀리 가 있으면 튐).
# 아래 문턱(한 번에 400ms 넘는 멈춤, 한 이동에 100ms 넘는 멈춤 세 번 이상)은 어디를 볼지 고르는 후보 문턱이지 합격 · 불합격이 아니다. 다시 찍을지는 그 자리를 실제 재생 속도로
# 틀어 보고 학생이 이상하다고 느낄지로 정한다 — 같은 멈춤이라도 화살표가 대상에 닿거나 누르는 순간이면 보고, 아무 일 없이 지나가는 자리면 그대로 쓴다.
# 문턱 아래의 짧은 끊김은 그 수와 가장 긴 것만 한 줄로 알린다(holes에는 이동마다 멈춘 수를 둔다).
CHOPPY_MS, STOP_MS, STOPS = 400, 100, 3
gaps, starts, holes, short = [], [], [], []
for i, m in enumerate(t['motions']):
    end = min(m['end'], m['start'] + m['planned_ms']) if m.get('planned_ms') else m['end']
    v = [f for f in fr if m['start'] <= f['src'] <= end]
    if not v:
        gaps.append(round(end - m['start'])); starts.append(None); continue
    starts.append(round(v[0]['src'] - m['start']))
    nxt = next((f['file'] for f in fr if f['src'] > v[-1]['src']), '이동 끝')
    g = [(b['src'] - a['src'], a['file'], b['file']) for a, b in zip(v, v[1:])] + [(end - v[-1]['src'], v[-1]['file'], nxt)]
    worst = max(g)
    gaps.append(round(worst[0]))
    stops = [x for x in g if x[0] >= STOP_MS]
    if worst[0] > CHOPPY_MS or len(stops) >= STOPS:
        holes.append({'move': i, 'ms': round(worst[0]), 'stops': len(stops), 'at_ms': round(m['start']), 'before': worst[1], 'after': worst[2]})
    else:
        short.extend(round(x[0]) for x in stops)
es = json.loads((d / 'end-state.json').read_text(encoding='utf-8')); clicks = es['clicks']
# pointer.applied: 녹화 중 실제 입력이 화살표를 옮긴 횟수(이동은 모두 애니메이션이므로 0이어야 함). heldAfterFinish: 막아 낸 늦은 입력 수.
off = [round(max(abs(c['px'] - c['x']), abs(c['py'] - c['y'])), 1) for c in clicks]
acts, see, bad = t['actions'], [], []
late = [] if silent else [a['id'] for a in acts if a.get('commit') and a['commit'] > a['time'] + a['duration'] + 50]
anchors = t.get('anchors') or []
out = {'segment': name, 'silent': silent, 'error': (t['error'] or '')[:300], 'duration_s': round(t['duration'] / 1000, 1), 'cues': len(acts),
       'moves': len(gaps), 'start_delay_max_ms': max([x for x in starts if x is not None], default=None), 'max_gap_ms': max(gaps) if gaps else None, 'gaps_over_100': [g for g in gaps if g >= 100],
       'click_offset_max_px': max(off) if off else None, 'pointer': es.get('pointer'),
       'last_motion': {'x': round(t['motions'][-1]['x'], 1), 'y': round(t['motions'][-1]['y'], 1)} if t['motions'] else None,
       'last_frame': t['frames'][-1]['file'] if t['frames'] else None}
if silent:
    kinds = {}
    for a in anchors:
        kinds[a['kind']] = kinds.get(a['kind'], 0) + 1
    out.update({'anchors': kinds, 'textmap': len(t.get('textmap') or []), 'highlights': len(t.get('highlights') or []), 'drawings': len(t.get('drawings') or []), 'figures': list((t.get('figures') or {}))})
else:
    out['late_commits'] = late
print(json.dumps(out, ensure_ascii=False))

# ── 볼 곳: 구간을 찍자마자 그 자리에서 본다 ──
if t.get('error'):
    see.append('오류로 멈춘 take — ' + str(t['error']).split(chr(10))[0][:200])
if holes:
    see.append(f"끊김 후보 이동 {len(holes)}번 — 그 자리를 실제 재생 속도로 틀어 보고, 화살표가 설명할 대상에 닿거나 누르는 순간에 멈춰 학생이 이상하다고 느낄 만하면 "
               "그 구간을 다시 찍고, 아무 일 없이 지나가는 자리면 그대로 쓴다: " +
               ' · '.join(f"이동 {h['move']}({h['at_ms']}ms) 멈춤 {h['stops']}번, 가장 긴 {h['ms']}ms {h['before'].split('/')[-1]} → {h['after'].split('/')[-1]}" for h in holes[:8]))
if short:
    print(f"짧은 끊김 {len(short)}번(최대 {max(short)}ms) — 후보 문턱 아래라 따로 보지 않는다")
if silent:
    # 말 없는 take의 꼴(ctrl.mjs 머리말): 맞추기(닻셈.py · 맞춤.py)와 얹기가 읽는 칸이 다 있는가
    if not anchors:
        bad.append('anchors가 없다')
    for i, a in enumerate(anchors):
        if a.get('kind') not in KINDS:
            bad.append(f"닻 {i}의 종류 {a.get('kind')!r}를 모른다")
        if not isinstance(a.get('rec'), (int, float)):
            bad.append(f"닻 {i}({a.get('kind')})에 rec가 없다")
        elif i and isinstance(anchors[i - 1].get('rec'), (int, float)) and a['rec'] < anchors[i - 1]['rec']:
            bad.append(f"닻 {i}({a['kind']} {a['rec']}ms)가 앞 닻({anchors[i - 1]['rec']}ms)보다 앞이다 — 닻은 녹화 시각 차례")
    started = {a['cue'] for a in anchors if a.get('kind') == 'cue_start'}
    bad += [f"큐 {a['id']}에 큐 시작 닻(cue_start)이 없다" for a in acts if a['id'] not in started]
    bad += [f"큐 {a['id']}에 말 길이(duration)가 있다 — 말 없는 take의 큐 기록이 아니다" for a in acts if 'duration' in a]
    for i, h in enumerate(t.get('highlights') or []):
        if not h.get('hidden') or not h.get('rects') or h.get('start') is None or h.get('end') is None or not h.get('shape'):
            bad.append(f"강조 {i}({h.get('cue')} {h.get('shape')})에 hidden · rects · start · end · shape 가운데 빠진 것이 있다")
    figs = t.get('figures') or {}
    for i, g in enumerate(t.get('drawings') or []):
        if not g.get('hidden'):
            bad.append(f"그림 기록 {i}({g.get('cue')})에 hidden이 없다")
        if g.get('pen') is not None and g['pen'] not in figs:
            bad.append(f"그림 기록 {i}의 펜 그림 「{g['pen']}」 정의가 figures에 없다")
        if g.get('note') and not g.get('lines'):
            bad.append(f"그림 기록 {i}(글상자 {g['note']}줄)에 줄 글(lines)이 없다")
        if g.get('image') is not None and g.get('op') == 'show' and not (d / str(g.get('file'))).is_file():
            bad.append(f"그림 기록 {i}의 그림 파일이 없다: {g.get('file')}")
    for m in t.get('textmap') or []:
        if not (d / m['file']).is_file():
            bad.append(f"글 지도 파일이 없다: {m['file']}")
    ends = [a['rec'] for a in anchors if a.get('kind') == 'seg_end']
    cut = (t.get('result') or {}).get('cut')
    if not t.get('error') and len(ends) != 1:
        bad.append(f'구간 끝 닻(seg_end)이 {len(ends)}개 — 끝까지 돈 take는 하나')
    if cut is not None and cut not in [round(x) for x in ends]:
        bad.append(f'result.cut {cut}ms가 구간 끝 닻(seg_end {ends})이 아니다')
    loose = [a for a in anchors if a.get('kind') == 'settled' and a.get('still') is False]
    if loose:
        see.append(f"화면이 1초 안에 서지 않은 자리 {len(loose)}곳: " + ' '.join(f"{a.get('cue')}@{round(a['rec'])}" for a in loose[:12]) +
                   " — 맞추기가 그 앞에서 멈춰 늘려야 하면 서 있지 않아 멈춘다. 그 자리의 프레임을 본다")
    loose_end = [a for a in anchors if a.get('kind') == 'seg_end' and a.get('still') is False]
    if loose_end:   # 구간 끝은 늘 멈춤 자리 — 녹화가 기다린 한도(ctrl.mjs SEG_STAND) 동안 화면이 한 번도 서지 않았다
        see.append(f"구간 끝 화면이 녹화가 기다린 한도(ctrl.mjs SEG_STAND) 안에 서지 않음(seg_end@{round(loose_end[0]['rec'])}) — 구간 끝에 남은 말이 있으면 맞추기가 여기서 멈춘다. "
                   "그 프레임들에서 무엇이 움직이는지 보고(Codex 진행 · 터미널 출력), 움직임이 멎는 자리에서 구간을 끝내게 모듈을 고쳐 다시 찍는다")
    print('말 점검(말 뒤 조작 · 말 사이 빔 · 강조 길이 · 말 뒤 강조)은 말 없는 take에서 잴 것이 없다 — 맞춤.py로 맞춘 뒤 ./run.sh measure <맞춘 take>로 잰다')
else:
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
for line in bad:
    print('말 없는 take의 꼴이 아님 · ' + line)
if r.get('cut') is not None:
    print(f"구간 끝 cut {r['cut']}ms(녹화 {round(t['duration'])}ms) — " + ('합칠 때 그 자리에 꼬리를 더 보인 뒤가 끝(맞춤.py)' if silent else 'encode.py가 여기까지만 쓴다'))
if r.get('answer'):
    print(f"Codex 답({round((r.get('codexMs') or 0) / 1000)}초 · 한도 {r.get('used')}% · 기다림 말 {r.get('waitLines')}): " + ' '.join(str(r['answer']).split())[:300])
    print('  → 다음 구간을 찍기 전에 이 답으로 다음 단계를 할 수 있는지 본다(영상 V-13 — 쓸 수 없으면 뒤 부탁을 더 보내지 않고 멈춘다). 구간 모듈이 이 답 안을 짚으면 찾는 글 표(FIND · PICK)를 이 답에 맞춘다')
print(f"볼 곳 {len(see)}곳" + (' — 없음' if not see else '') + (f' · 꼴이 아닌 곳 {len(bad)}' if bad else ''))
sys.exit(1 if t.get('error') or bad else 0)
