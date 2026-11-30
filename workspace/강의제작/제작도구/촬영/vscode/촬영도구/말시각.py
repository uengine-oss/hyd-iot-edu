"""큐 음성에서 글자마다 실제로 말하는 때를 잰다(이 PC의 받아쓰기 faster-whisper, 무료 — 음성은 읽기만 한다).
언제: 음성을 산 뒤, 그 큐를 녹화하기 전에. 부탁을 쓰면서 말하는 큐(segs/lab-common.mjs askAlong)는 이 기록이 있어야 녹화한다 — 구절 시각을 글자 비율로 어림하면
긴 큐에서 실제 말보다 4초까지 이르다(2026-11-30 실측 6큐, 773어절). 기록이 있는 큐는 강조의 구절 시각(atPhrase)도 이 시각을 쓴다.
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 말시각.py <큐 id …>
결과: <work>/말시각/<큐>.json = {text, duration_ms, marks: [[글자 자리, ms], …]}. 글과 길이가 지금 음성과 같은 기록은 다시 만들지 않는다.
받아 적은 글이 큐 글과 많이 다르면(같음 0.85 미만) 그 큐 id를 대며 멈춘다. 받아쓰기는 CPU를 다 쓰므로(음성 1분에 약 40초) 녹화하는 동안 돌리지 않는다."""
import difflib, json, sys
sys.stdout.reconfigure(encoding='utf-8')
from common import WORK, AUDIO, bare, transcribe

out = WORK / '말시각'
todo = []
for cid in sys.argv[1:]:
    m = json.loads((AUDIO / (cid + '.json')).read_text(encoding='utf-8'))
    f = out / (cid + '.json')
    old = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    if (old.get('text'), old.get('duration_ms')) != (m['text'], m['duration_ms']):
        todo.append((cid, m['text'], m['duration_ms']))
if not sys.argv[1:]:
    sys.exit(__doc__)
words = transcribe([AUDIO / (c + '.mp3') for c, _, _ in todo]) if todo else {}
out.mkdir(exist_ok=True)
for cid, text, dur in todo:
    hyp, owner, first, last = '', [], {}, {}   # 받아 적은 글자마다 낱말 번호 · 낱말의 첫 글자 · 끝 글자
    ws = words[str(AUDIO / (cid + '.mp3'))]
    for k, (w, _, _) in enumerate(ws):
        b = bare(w)
        if b:
            first[k], last[k] = len(hyp), len(hyp) + len(b) - 1
        hyp += b; owner += [k] * len(b)
    pos = [i for i, ch in enumerate(text) if bare(ch)]
    sm = difflib.SequenceMatcher(None, ''.join(text[i] for i in pos), hyp, autojunk=False)
    if sm.ratio() < 0.85:
        sys.exit(f'{cid}: 받아 적은 글이 큐 글과 많이 다르다(같음 {sm.ratio():.2f}) — 음성과 글이 같은 판인지 듣고 본다')
    marks = [(0, 0)]
    for blk in sm.get_matching_blocks():
        for d in range(blk.size):
            i, j = pos[blk.a + d], blk.b + d
            k = owner[j]
            if first[k] == j:
                marks.append((i, round(ws[k][1] * 1000)))
            if last[k] == j:
                marks.append((i + 1, round(ws[k][2] * 1000)))
    marks.append((len(text), dur))
    good = []
    for i, t in sorted(marks):   # 글자 자리와 시각이 함께 늘어나는 것만 남긴다(받아쓰기가 뒤집은 낱말은 뺀다)
        if not good or (i > good[-1][0] and good[-1][1] <= t <= dur):
            good.append((i, t))
    if good[-1][0] != len(text):
        good.append((len(text), dur))
    (out / (cid + '.json')).write_bytes(json.dumps({'text': text, 'duration_ms': dur, 'marks': good}, ensure_ascii=False).encode('utf-8'))
    worst = max(abs(dur * i / len(text) - t) for i, t in good)
    print(f'{cid}: {dur / 1000:.1f}초 · 잰 자리 {len(good)} · 같음 {sm.ratio():.2f} · 글자 비율 어림과 가장 다른 곳 {worst / 1000:.1f}초')
print(f'새로 잰 큐 {len(todo)} · 그대로 쓴 큐 {len(sys.argv) - 1 - len(todo)}')
