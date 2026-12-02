"""큐 음성에서 글자마다 실제로 말하는 때를 잰다 — 음성은 읽기만 한다.
언제: 음성을 산 뒤 합칠 때 — 합성.py가 구절의 말 시각을 읽는 큐(맞추기 · 짚기 · 엮기 · 덧그림)마다 스스로 부른다(혼자 돌릴 때는 아래 사용). 녹화는 말 없이 하므로 이 기록을 읽지 않고,
리허설만 쓰면서 말하기의 글이 말 안에 드는지 셀 때 읽는다(없으면 글자 수 어림 — 긴 큐에서 실제 말보다 4초까지 이르다, 2026-11-30 실측 6큐, 773어절).
사용(Git Bash, 이 폴더에서): FFMPEG=<ffmpeg> PYTHONUTF8=1 <py> 말시각.py <큐 id …>
결과(이 꼴의 정본은 여기다): <work>/말시각/<큐>@<음성 mp3 sha256 앞 16자>.json(이름 짓기는 닻셈.py 말시각_파일 — 음성 바이트로 지어 다른 음성 폴더 · 다시 산 음성의 기록을
  덮지 않는다) = {text, duration_ms, from, marks: [[글자 자리(큐 글 기준), ms], …]}.
  text · duration_ms는 만든 때의 음성 기록 값이라, 읽는 쪽(segs/lab-common.mjs speechMarks · 닻셈.py · 얹기.py · 덧그림.py · 데스크톱엮기.py)은 지금 음성 기록과 다르면 멈춘다.
  marks의 글자 자리는 앞에서 뒤로 늘고 ms는 줄지 않으며, 끝은 [글 길이, duration_ms]다. 읽는 쪽은 자리 i의 때를 「그 자리 값, 없으면 앞뒤 자리 사이를 이음」으로 읽는다(msAt).
  from = 'alignment' | 'whisper'(아래 두 길). from이 없는 기록은 2026-12-03 앞에 받아쓰기로 만든 것이다. 음성 기록 꼴은 포털 촬영도구/voice.py 머리말이 정본이다.
두 길은 음성 기록(<음성 캐시>/<큐>.json)에 alignment 칸이 있는지로 갈린다(칸이 있는데 값이 틀렸으면 받아쓰기로 넘어가지 않고 멈춘다):
- from 'alignment' — 글자 시각과 함께 산 음성(포털 촬영도구/voice.py, 2026-12-03부터): 받아쓰기 없이 기록의 alignment(보낸 said 글자마다의 시작 · 끝 초)에서 만든다.
  said 글자를 큐 글 자리로 되돌리는 셈은 공용 읽는소리.said_자리(기록의 text · read_as · comma_pause)다. 큐 글 자리마다 그 자리에서 나온 첫 said 글자의 시작 시각을 하나 둔다
  (바꾼 덩어리 — 붙여 쓴 이름을 띄운 것 등 — 는 덩어리 첫 자리에만, 그 안은 앞뒤 자리 사이를 잇는다 · 첫 자리 값은 첫 글자를 말하기 시작한 때라 0이 아닐 수 있다). 다음은 그 큐 id를 대며 멈춘다: 기록에 said · read_as · comma_pause가 없음,
  said_자리가 낸 글이 기록 said와 다름(큐 글이나 read_as가 산 뒤 바뀜), alignment 꼴이 틀림(세 목록 길이 · 시각 차례 · 음성보다 김 — 문장끼우기.py와 같은 꼴 검사),
  받은 글자를 이은 글이 기록 said와 다름. 셈이 1초 안이라 부를 때마다 다시 만들고, 바뀐 것만 쓴다.
- from 'whisper' — 그 앞에 산 음성(alignment 칸 없음): 이 PC의 받아쓰기 faster-whisper(무료)로 낱말 시각을 받아 큐 글과 글자로 맞대 낱말 처음 · 끝 자리에 둔다.
  받아 적은 글이 큐 글과 많이 다르면(같음 0.85 미만) 그 큐 id를 대며 멈춘다. 글과 길이가 지금 음성과 같은 받아쓰기 기록(from이 없는 옛 기록 포함)은 다시 만들지 않는다.
  받아쓰기는 CPU를 다 쓰므로(음성 1분에 약 40초) 녹화하는 동안 돌리지 않는다.
큐마다 어느 길로 만들었는지(또는 그대로 쓴 것)를 한 줄씩 찍는다."""
import difflib, json, os, sys
from pathlib import Path
from common import WORK, AUDIO, bare, transcribe
from 닻셈 import 말시각_파일
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / '기존제작' / 'tools' / 'video'))   # 이론 · 실습 공용 음성 부품
from 읽는소리 import said_자리
import 문장끼우기

OUT = WORK / '말시각'


def from_alignment(cid, m):
    """글자 시각과 함께 산 음성 기록 m에서 marks를 만든다(머리말 「from 'alignment'」)."""
    for k in ('text', 'said', 'duration_ms', 'read_as', 'comma_pause'):
        if k not in m:
            raise SystemExit(f'{cid}: 음성 기록에 alignment는 있는데 {k} 칸이 없다 — 포털 촬영도구/voice.py가 산 기록이 아니다')
    text, dur = m['text'], m['duration_ms']
    try:
        s, 자리 = said_자리(text, '실습', read_as=m['read_as'], comma_pause=m['comma_pause'])
    except SystemExit as e:   # read_as · comma_pause 꼴이 틀린 기록 — 큐 id를 붙여 다시 멈춘다
        raise SystemExit(f'{cid}: {e}') from None
    if s != m['said']:
        raise SystemExit(f'{cid}: 기록의 text · read_as · comma_pause로 만든 said가 기록 said와 다르다 — 산 뒤에 큐 글이나 read_as가 바뀌었다(voice.py로 다시 산다)')
    try:
        ch, st, _ = 문장끼우기._시각_꼴(m['alignment'], f'{cid} 음성 기록의 alignment', round(dur * 문장끼우기.SR / 1000))
    except SystemExit as e:
        raise SystemExit(f'{cid}: {e}') from None
    if ''.join(ch) != s:
        raise SystemExit(f'{cid}: alignment 글자를 이으면 기록 said와 다르다({len(ch)}자 · said {len(s)}자) — 다른 음성의 글자 시각이다')
    marks = []
    for (a, _), t in zip(자리, st):
        if not marks or a > marks[-1][0]:
            marks.append([a, round(t * 1000)])
    if marks[-1][1] > dur:
        raise SystemExit(f'{cid}: 마지막 글자의 시작 {marks[-1][1]}ms가 음성 길이 {dur}ms보다 늦다 — 다른 음성의 글자 시각이다')
    marks.append([len(text), dur])
    return marks


def from_whisper(cid, text, dur, ws):
    """받아 적은 낱말 ws [(글, 시작초, 끝초)]를 큐 글과 글자로 맞대 marks를 만든다(머리말 「from 'whisper'」). 돌려준다: (marks, 같음 비율)."""
    hyp, owner, first, last = '', [], {}, {}   # 받아 적은 글자마다 낱말 번호 · 낱말의 첫 글자 · 끝 글자
    for k, (w, _, _) in enumerate(ws):
        b = bare(w)
        if b:
            first[k], last[k] = len(hyp), len(hyp) + len(b) - 1
        hyp += b; owner += [k] * len(b)
    pos = [i for i, ch in enumerate(text) if bare(ch)]
    sm = difflib.SequenceMatcher(None, ''.join(text[i] for i in pos), hyp, autojunk=False)
    if sm.ratio() < 0.85:
        raise SystemExit(f'{cid}: 받아 적은 글이 큐 글과 많이 다르다(같음 {sm.ratio():.2f}) — 음성과 글이 같은 판인지 듣고 본다')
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
    return good, sm.ratio()


def write(cid, rec):
    """바뀐 때만 쓴다(임시 파일에 쓴 뒤 바꿔 끼운다 — 같은 음성을 다른 프로세스가 함께 써도 반쯤 쓴 기록이 읽히지 않는다). 돌려준다: 썼는지."""
    f, b = 말시각_파일(AUDIO, OUT, cid), json.dumps(rec, ensure_ascii=False).encode('utf-8')
    if f.exists() and f.read_bytes() == b:
        return False
    OUT.mkdir(exist_ok=True)
    tmp = f.with_name(f'{f.name}.{os.getpid()}.tmp')
    tmp.write_bytes(b); os.replace(tmp, f)
    return True


def worst(text, dur, marks):
    return max(abs(dur * i / len(text) - t) for i, t in marks) / 1000


def main(ids):
    if not ids:
        sys.exit(__doc__)
    todo, kept = [], 0
    for cid in ids:
        m = json.loads((AUDIO / (cid + '.json')).read_text(encoding='utf-8'))
        if 'alignment' in m:
            marks = from_alignment(cid, m)
            new = write(cid, {'text': m['text'], 'duration_ms': m['duration_ms'], 'from': 'alignment', 'marks': marks})
            kept += not new
            print(f"{cid}: 글자 시각 · {m['duration_ms'] / 1000:.1f}초 · 잰 자리 {len(marks)} · {'새로 씀' if new else '같아 그대로'}"
                  f" · 글자 비율 어림과 가장 다른 곳 {worst(m['text'], m['duration_ms'], marks):.1f}초")
            continue
        f = 말시각_파일(AUDIO, OUT, cid)
        old = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
        if (old.get('text'), old.get('duration_ms'), old.get('from', 'whisper')) == (m['text'], m['duration_ms'], 'whisper'):
            kept += 1
            print(f'{cid}: 받아쓰기 기록 그대로(글 · 길이가 지금 음성과 같음)')
            continue
        todo.append((cid, m['text'], m['duration_ms']))
    words = transcribe([AUDIO / (c + '.mp3') for c, _, _ in todo]) if todo else {}
    for cid, text, dur in todo:
        good, ratio = from_whisper(cid, text, dur, words[str(AUDIO / (cid + '.mp3'))])
        write(cid, {'text': text, 'duration_ms': dur, 'from': 'whisper', 'marks': good})
        print(f'{cid}: 받아쓰기 · {dur / 1000:.1f}초 · 잰 자리 {len(good)} · 같음 {ratio:.2f} · 글자 비율 어림과 가장 다른 곳 {worst(text, dur, good):.1f}초')
    print(f'새로 잰 큐 {len(ids) - kept} · 그대로 쓴 큐 {kept}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
