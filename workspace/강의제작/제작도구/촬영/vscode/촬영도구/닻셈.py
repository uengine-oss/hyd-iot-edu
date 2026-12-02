"""닻셈 — 말 없이 찍은 웹 VS Code take의 닻과 지금 대본의 큐 · 음성 길이 · 말시각으로, 녹화기가 실제 시간으로 하던 차례 셈을 그대로 다시 해
닻마다 나갈 시각(out)과 큐마다 말 시작을 정한다. 프레임은 만지지 않는다 — 맞춤.py가 이 셈을 불러 멈춤 · 빼기를 넣은 take를 만든다.
부르는 법: from 닻셈 import 셈, 음성_읽기, 셈오류 — 맞춤.py가 부른다(혼자 부르는 명령은 없다).

읽는 것(이 파일이 정본 — 녹화기 ctrl.mjs · segs/lab-common.mjs가 쓴다):
  말 없는 take의 timing.json: silent: true, actions[]({id, text, time, actionStart?, commit?, actionEnd?} — 말 길이 없음, 조작이 있는 큐는 actionEnd 필수),
  anchors[](녹화 시각 rec ms 차례) — kind와 읽는 칸:
    cue_start {cue, gap, lead?, overlap?, after_speech?}  first_op {cue, at?, pointFrac?, commitFrac?, pointDelay?, commitLead?}(point_char · commit_char는
    녹화 때 글 기준이라 쓰지 않고 지금 글에서 at · 행동 문장을 다시 찾는다)  commit {cue}  phrase {cue, phrase | null + point_char}  piece {cue, phrase, n,
    text, rec_end}(같은 구절의 phrase 닻 뒤)  submit {cue}  settled {rest?, pass?}  speech_end  wait_start {lines}  answer_done  answer_pass {rec_end}
    seg_end {tail, always}.
  음성: <audio>/<큐>.json {text, duration_ms}, 말시각: 말시각_파일(<audio>, <work>/말시각, 큐) {text, duration_ms, marks: [[큐 글 자리, ms], …]} — 둘 다 지금 큐 글과 같아야
  하고, 말시각이 없으면 멈춘다(글자 비율 어림은 어림=True — 음성 전 미리보기 — 에서만, 결과 말에 est: true).

다시 세는 규칙(원본 = workspace 커밋 90344063의 ctrl.mjs · ui.mjs · segs/lab-common.mjs · segs/wo-common.mjs — 값은 아래 REC 한 곳):
  큐 시작  t0 = max(앞 말 끝 + gap, 앞 조작 끝 + gap(overlap이면 안 봄)) — ctrl.mjs cue() 89행(옛 늘 말은 gap 0 · after_speech 1.3초 — wo-common waitSay 491 ·
           496행, 닻에 after_speech가 있으면 그 셈). lead(구간 첫 큐 앞 쉼 1.9초 — lab-common 668행)는 그 큐 시작 앞에 더한다.
           조작 없는 큐는 조작 끝을 그 큐 시작으로 올린다(ctrl.mjs 92행).
  첫 조작  at 구절과 말시각이 있으면 가리킴 t0 + msAt(구절 머리) + 250, 실행 t0 + msAt(구절 끝) − 250(lab-common 674행 → ctrl.mjs 94 · 95행). 말시각이 없으면
           글자 비율 (머리 − 1)/길이 · 끝/길이(ctrl.mjs 94행), at이 없으면 plan()의 행동 문장(ctrl.mjs 20행). 큐 머리 시각 q.t0 = 가리킴 − 비율 셈 − 250(lab-common 677행).
  구절     atPhrase: q.t0 + msAt(구절 머리 − 1) + 250부터, 실행 q.t0 + msAt(구절 끝) − 250(lab-common 696 · 698행).
  글 조각  askAlong: 조각마다 구절과 같은 셈의 때부터 쓰고(실행 시각 없음), 마지막 조각을 다 쓴 때가 말 끝(q.t0 + 말 길이)보다 늦으면 멈춘다. 보냄은
           말 끝 − 250(lab-common 428행). 첫 조각 앞의 입력칸 누름은 실행 시각을 기다리지 않는다(413행이 commitAt을 0으로).
  실행     gate: 그때 정해진 실행 시각까지(ui.mjs 30행).
  쉼       settled의 rest(afterResult 2초 — lab-common 60행 · F5 앞뒤 · 07 pause): 다음 닻을 그만큼 뒤로. phrase의 phrase가 null(06-1 between)이면 point_char로
           셈한다(녹화 때 글과 지금 글이 같을 때만).
  기다림 말 wait_start의 lines: 앞 말 끝 + 1.3초에 답이 아직이면 쉼 없이 말하고, 왔으면 남은 말을 건너뛴다(lab-common 542행 · wo-common 488행). 답 시각은 녹화된
           그대로(뺄 자리를 정하기 전)다. end_wait이면 마지막 기다림 말이 끝난 뒤로 넘어간다(lab-common 550행).
  말 끝    speech_end: 지금까지 한 말의 끝(wo-common speechEnd 90행). seg_end는 말 끝이고 그 뒤 tail(0.4초)을 더 보인 때가 끝(result.cut) — always면 늘
           (옛 wo-common seamOut 597행 — 지금 단계조작.mjs 끝맺기), 아니면 말이 모듈보다 늦게 끝났을 때만(ctrl.mjs 128행).
  답 끝    answer_done: 녹화대로 온 답의 때 — 그 앞 말이 기다림보다 길었으면 그만큼 늦게 넘어간다(잠든 동안에도 답은 흘렀다).
셈의 몸:
  닻을 녹화 차례로 하나씩 — out = max(그 닻의 규칙 시각, 앞 닻 out + 녹화 사이). 「굳은 닻」(HARD)에서 out이 화면 시각보다 늦으면 그 차를 멈춤으로 그 닻 바로 앞에
  넣는다(맞춤.py가 화면이 섰는지 본다). 그 닻부터 다음 닻 앞까지 화면이 하나도 바뀌지 않으면(바뀜 콜백 — 맞춤.py) 멈춤을 다음 굳은 닻으로 넘긴다(같은 그림이라
  어디서 멈춰도 같다). 무른 닻(SOFT)은 화면을 멈추지 않는다 — 녹화기가 잠든 동안에도 화면(Codex 답의 진행)은 살아 있었다. 밀린 시간은 다음 굳은 닻이 갚는다.
  기다리던 닻(WAITS)은 그 자리 화면이 서 있으면(서있음 콜백) 굳은 닻처럼 멈추고, 살아 있으면 멈추지 않는다 — 밀린 동안 화살표가 움직이면(움직임 콜백) 말보다 먼저
  조작한 것이라 멈춘다. 답을 기다리는 동안(submit · wait_start부터 answer_done 앞까지)은 화면이 잠깐 서 있어도 멈추지 않는다 — 옛 녹화기가 말하는 동안에도 답은
  흘렀으므로 밀린 시간을 answer_done이 삼킨다(그 사이 굳은 닻은 그대로 멈춘다).
  답 굴리기(answer_pass {rec_end}): 녹화가 답의 글 지도를 남기려고 대화 칸을 굴렸다 되돌린 때라 늘 뺀다(돌려주는 「굴림」, 길이는 단위의 배수로 내림 — 남는 꼬리는
  되돌린 뒤 선 화면). 그 안의 굴리기 멈춤(settled pass)은 셈하지 않고, 다른 닻이 그 안에 있으면 멈춘다. 답을 굴려 보이는 장면은 모듈의 조작(codexScrollInto)으로 찍는다.
  멈춤 길이는 단위(기본 100ms)의 배수로 올리고, 말 없는 Codex 기다림은 기다림(기본 10초 — 그 가운데 뒤 4초는 답이 서는 모습)만 남기고 빼며 뺄 길이는 단위의 배수로 내린다.
  쉼 줄임: 말 없는 녹화는 화면이 선 뒤 0.8초 쉬고 조작한다. 굳은 닻의 말 시각이 이미 지났으면(옛 녹화기라면 바로 했을 자리) 그 앞 선 화면(고요 콜백 — 맞춤.py)을
  남김(0.1초)만 두고 빼(돌려주는 「줄임」) 조작이 구절보다 늦지 않게 한다. 앞 닻 · 앞 빼기를 넘지 않고, 뺄 길이는 단위의 배수로 내린다. 고요가 None이면 하지 않는다.
큐가 나뉘거나 합쳐진 대본: 조작 덩이의 구절이 지금 큐들의 글에 차례대로 있으면 그 큐로 옮겨 셈하고(큐의 첫 조작은 첫 조작 셈, 나머지는 구절 셈), 없으면
  「이 구간은 다시 찍어야 함」으로 멈춘다. gap · 늘 말처럼 다른 셈을 쓰는 큐와 기다림 말은 같은 id로 남아야 한다.
멈추는 때는 모두 take · 닻 차례 · 큐를 대며 셈오류를 낸다(조용히 넘어가지 않는다)."""
import hashlib, json, math, re
from pathlib import Path

REC = {'cue': 1300, 'segment': 2300, 'tail': 400, 'point_delay': 250, 'commit_lead': 250, 'say_ms': 133}   # 녹화기 값 — 원본 자리는 머리말
ACT = re.compile(r'(누르|눌러|누를|클릭|선택|입력|적을|적어|적겠|닫는|닫을|열겠|엔터|가져가)')   # ctrl.mjs 18행 — 행동 문장
WAIT_TAIL = 4000     # 말 없는 기다림에서 뒤에 남기는 때(답이 다 서는 모습 — 줄이기.py 「끝」과 같다)
MIN_CUT = 1000       # 이보다 짧게 뺄 것은 빼지 않는다
HARD = {'first_op', 'commit', 'phrase', 'piece', 'submit', 'seg_end'}          # 늘 멈춤 자리(화면이 서 있어야 한다 — 맞춤.py가 본다)
WAITS = {'cue_start', 'speech_end', 'answer_done', 'wait_start', 'settled'}      # 녹화기가 잠들던 자리 — 화면이 서 있으면 멈추고, 살아 있으면(답이 흐름) 밀린 시간을 넘긴다
SOFT = {'op_end', 'answer_pass'} | WAITS
EPS = 0.01


class 셈오류(Exception):
    pass


def jsround(x):   # JS Math.round(.5는 위로)
    return math.floor(x + 0.5)


def ceil_to(x, unit):
    return x if not unit else math.ceil(x / unit - 1e-9) * unit


def floor_to(x, unit):
    return x if not unit else math.floor(x / unit + 1e-9) * unit


def cue_key(cid):   # lab-common cueKey — (접두, 구간 두 자리)
    m = re.match(r'^([a-z]+\d*)-(\d{2})', cid) or re.match(r'^([a-z]+)(\d{2})\d{2}$', cid)
    if not m:
        raise 셈오류(f'큐 id 꼴이 아님: {cid} (lab-common cueKey와 같은 꼴이어야 한다)')
    return m[1], m[2]


class 말:
    """큐 하나의 말 — 글, 길이(ms), 말시각 marks([[글자 자리, ms], …] 또는 None), 어림(글자 수로 셈한 길이인가)."""
    def __init__(self, cid, text, dur, marks=None, est=False):
        self.id, self.text, self.dur, self.marks, self.est = cid, text, dur, marks, est

    def ms_at(self, i):   # lab-common msAt — 글자 자리 i를 말하는 때(큐 머리부터)
        if not self.marks:
            return self.dur * i / len(self.text)
        k = next((n for n, m in enumerate(self.marks) if m[0] >= i), None)
        if k is None:
            raise 셈오류(f'{self.id}: 말시각이 글자 자리 {i}까지 없다(마지막 {self.marks[-1]}) — 말시각.py를 다시 돌린다')
        i1, t1 = self.marks[k]
        i0, t0 = self.marks[max(0, k - 1)]
        return t1 if i1 == i0 else t0 + (t1 - t0) * (i - i0) / (i1 - i0)

    def plan(self):   # ctrl.mjs plan() — 행동 문장(조작 동사가 있는 마지막 문장)의 머리 · 끝 비율
        total, at, spans = len(self.text), 0, []
        for x in re.split(r'(?<=[.?!])\s+', self.text):
            a = at; at += len(x) + 1
            spans.append((a, min(total, at - 1), x))
        k = next((sp for sp in reversed(spans) if ACT.search(sp[2])), spans[-1])
        return k[0] / total, k[1] / total


def 말시각_파일(audio_dir, marks_dir, cid):
    """큐 음성의 말시각 기록 자리(이 이름 짓기의 정본 — 말시각.py가 쓰고 맞추기 · 짚기 · 엮기 · 덧그림이 읽는다, .mjs 쪽은 segs/lab-common.mjs 말시각읽기가 같은 이름을 짓는다):
    <marks_dir>/<큐>@<그 음성 <audio>/<큐>.mp3 바이트의 sha256 앞 16자>.json. 음성 바이트로 이름을 지어, 다른 음성 폴더(HYD_AUDIO)나 다시 산 음성으로 합쳐도
    남의 기록을 덮거나 읽지 않고, 같은 음성은 어느 폴더에서 불러도 같은 기록을 쓴다. 음성 파일이 없으면 큐와 자리를 대며 멈춘다."""
    mp3 = Path(audio_dir) / f'{cid}.mp3'
    if not mp3.is_file():
        raise 셈오류(f'{cid}: 음성 파일이 없다 — {mp3}')
    return Path(marks_dir) / f"{cid}@{hashlib.sha256(mp3.read_bytes()).hexdigest()[:16]}.json"


def 음성_읽기(audio_dir, marks_dir, ids, 큐글=None, 어림=False):
    """큐 id들 → {id: 말}. 음성 기록(<audio>/<id>.json의 text · duration_ms)과 말시각(말시각_파일 — 글 · 길이가 같아야 한다, 다르면 멈춤).
    큐글({id: 지금 대본 글})이 있으면 음성 글과 같아야 한다(다르면 그 큐 음성을 다시 산다 — 멈춤). 어림=True면 음성 없이 대본 글자 수 × 133ms로 길이를 어림한다
    (lab-common SAY_MS — 음성을 사기 전 화면 대조용, 결과에 어림이라고 남는다)."""
    out = {}
    for cid in ids:
        if 어림:
            if not 큐글 or cid not in 큐글:
                raise 셈오류(f'{cid}: 어림에 쓸 지금 대본 글이 큐 파일에 없다')
            out[cid] = 말(cid, 큐글[cid], len(큐글[cid]) * REC['say_ms'], None, est=True)
            continue
        f = Path(audio_dir) / (cid + '.json')
        if not f.is_file():
            raise 셈오류(f'{cid}: 음성 기록이 없다 — {f} (음성을 산 뒤 맞춘다. 사기 전 화면 대조는 --어림)')
        a = json.loads(f.read_text(encoding='utf-8'))
        if not isinstance(a.get('duration_ms'), (int, float)) or a['duration_ms'] <= 0 or not a.get('text'):
            raise 셈오류(f'{cid}: 음성 기록에 text · duration_ms가 없다 — {f}')
        if 큐글 is not None and cid in 큐글 and 큐글[cid] != a['text']:
            raise 셈오류(f'{cid}: 음성 글이 지금 대본(큐 파일) 글과 다르다 — 그 큐 음성을 다시 산 뒤 맞춘다 ({f})')
        mf = 말시각_파일(audio_dir, marks_dir, cid)
        if not mf.is_file():   # 글자 비율로 구절 시각을 어림하면 긴 큐에서 4초까지 틀린다 — 어림은 --어림(음성 전 미리보기)에서만
            raise 셈오류(f'{cid}: 말시각이 없다 — {mf} (말시각.py로 만든 뒤 맞춘다. 음성 전 미리보기는 --어림)')
        m = json.loads(mf.read_text(encoding='utf-8'))
        if m.get('text') != a['text'] or m.get('duration_ms') != a['duration_ms'] or not m.get('marks'):
            raise 셈오류(f'{cid}: 말시각이 지금 음성과 다른 판이다 — 말시각.py를 다시 돌린다 ({mf})')
        out[cid] = 말(cid, a['text'], a['duration_ms'], m['marks'])
    return out


# ── 큐가 나뉘거나 합쳐진 대본 ──
def _groups(anchors):
    """조작 덩이: 머리(first_op · phrase · piece) 하나와 그 뒤의 commit · submit(다음 머리 앞까지) — 닻 번호 목록."""
    gs = []
    for k, a in enumerate(anchors):
        if a['kind'] in ('first_op', 'phrase', 'piece'):
            gs.append([k])
        elif a['kind'] in ('commit', 'submit') and gs:
            gs[-1].append(k)
    return gs


def 큐_옮기기(anchors, ops_end, 새큐, 글, take):
    """(새 닻들, op_end 닻들). 큐 차례가 같으면 그대로, 다르면 조작 구절로 지금 큐를 찾아 옮긴다(못 찾으면 「다시 찍어야 함」)."""
    if [a['cue'] for a in anchors if a['kind'] == 'cue_start'] == list(새큐):
        return anchors, [{'kind': 'op_end', 'cue': c, 'rec': r} for c, r in ops_end.items()]
    for a in anchors:
        if a['kind'] == 'cue_start' and (a.get('gap', REC['cue']) != REC['cue'] or a.get('after_speech') is not None or a.get('overlap') or a.get('as', 'say') != 'say') and a['cue'] not in 새큐:
            raise 셈오류(f"{take}: 큐 {a['cue']}(gap · 늘 말처럼 다른 셈을 쓰는 큐)가 지금 대본에 없다 — 이 구간은 다시 찍어야 함")
    gs = _groups(anchors)
    head_of = {g[0]: n for n, g in enumerate(gs)}
    member = {k: n for n, g in enumerate(gs) for k in g}
    ci, pos, assign = 0, 0, []
    for g in gs:
        a = anchors[g[0]]
        ph = a.get('at') if a['kind'] == 'first_op' else a.get('phrase')
        if not ph:
            raise 셈오류(f"{take}: 큐 {a['cue']}의 첫 조작에 at 구절이 없어(행동 문장 셈) 다른 큐로 옮길 수 없다 — 이 구간은 다시 찍어야 함")
        while ci < len(새큐) and 글[새큐[ci]].find(ph, pos) < 0:
            ci, pos = ci + 1, 0
        if ci == len(새큐):
            raise 셈오류(f"{take}: 조작 구절 「{ph}」(옛 큐 {a['cue']})을 지금 대본의 이 구간 큐에서 차례대로 찾지 못했다 — 조작이 바뀌었으니 이 구간은 다시 찍어야 함")
        i = 글[새큐[ci]].find(ph, pos)
        assign.append(ci); pos = i + len(ph)
    for n, g in enumerate(gs):   # 쓰면서 말하기(글 조각)는 한 큐 안에
        if anchors[g[0]]['kind'] == 'piece':
            first = next(m for m, h in enumerate(gs) if anchors[h[0]]['kind'] == 'piece' and anchors[h[0]]['cue'] == anchors[g[0]]['cue'])
            if assign[first] != assign[n]:
                raise 셈오류(f"{take}: 부탁 글 조각(옛 큐 {anchors[g[0]]['cue']})이 지금 대본에서 큐 둘로 갈렸다 — 쓰면서 말하기는 한 큐 안이어야 한다. 이 구간은 다시 찍어야 함")
    old_start = {a['cue']: a for a in anchors if a['kind'] == 'cue_start'}
    last_of_old = {}
    for n, g in enumerate(gs):
        last_of_old[anchors[g[0]]['cue']] = n
    out, op_ends, nci, prev_rec, seen_in = [], [], 0, 0.0, set()

    first_start = next((a for a in anchors if a['kind'] == 'cue_start'), None)
    first_lead = first_start and first_start.get('lead')

    def start_to(upto, rec):
        nonlocal nci
        while nci <= upto:
            c = 새큐[nci]
            src = old_start.get(c)
            row = dict(src) if src else {'kind': 'cue_start', 'cue': c, 'gap': REC['cue'], 'moved': True}
            at = src['rec'] if src else (first_start['rec'] if nci == 0 and first_start else None)   # 이름이 바뀐 첫 큐는 녹화의 첫 큐 시작 자리에서
            row['rec'] = max(prev_rec, at if at is not None and at <= rec else rec)
            row.pop('lead', None)            # 구간 첫 큐 앞 쉼은 그 구간의 첫 큐 하나에만 — 첫 큐가 바뀌거나 이름이 달라져도 옮겨 준다
            if nci == 0 and first_lead:
                row['lead'] = first_lead
            out.append(row); nci += 1
    for k, a in enumerate(anchors):
        if a['kind'] == 'cue_start':
            continue
        if k in head_of:
            n = head_of[k]; ci = assign[n]
            if nci <= ci:
                start_to(ci, a['rec'])
        if k in member:
            n = member[k]; ci = assign[n]; c = 새큐[ci]
            row = dict(a, cue=c)
            if k == gs[n][0] and a['kind'] in ('first_op', 'phrase'):
                ph = a.get('at') if a['kind'] == 'first_op' else a.get('phrase')
                row.pop('at', None); row.pop('phrase', None)
                row.update(kind='first_op', at=ph) if c not in seen_in else row.update(kind='phrase', phrase=ph)
                seen_in.add(c)
            elif k == gs[n][0]:
                seen_in.add(c)
            out.append(row); prev_rec = a['rec']
            if k == gs[n][-1] and (n + 1 == len(gs) or assign[n + 1] != ci):   # 이 큐의 마지막 덩이 — 조작 끝
                oc = anchors[gs[n][0]]['cue']
                op_ends.append({'kind': 'op_end', 'cue': c, 'rec': ops_end[oc] if last_of_old.get(oc) == n else anchors[gs[n + 1][0]]['rec']})
            continue
        if a['kind'] == 'seg_end' and nci < len(새큐):   # 조작 없는 큐가 끝에 남음 — 구간 끝 앞에서 말한다
            start_to(len(새큐) - 1, a['rec'])
        out.append(dict(a)); prev_rec = a['rec']
    if nci < len(새큐):
        raise 셈오류(f'{take}: 지금 대본의 큐 {새큐[nci:]}를 닻 사이에 놓지 못했다 — 이 구간은 다시 찍어야 함')
    return out, op_ends


def 셈(timing, 큐들, 음성들, 바뀜=None, 서있음=None, 움직임=None, 고요=None, 남김=100, 단위=100, 기다림=10000, 빼기=None, 결정=None):
    """timing = 말 없이 찍은 take의 timing.json(silent · anchors · actions · duration — _name에 take 이름), 큐들 = 이 구간의 지금 큐 [{id, text}](차례대로),
    음성들 = {id: 말}, 바뀜(rec_a, rec_b) → 그 사이 화면이 바뀌었나(None이면 늘 바뀐 것으로 본다), 서있음(rec) → 그 자리 앞 화면이 섰나(None이면 기다리던 닻은
    늘 무르다), 움직임(rec_a, rec_b) → 그 사이 화살표가 움직였나, 빼기 = 두 번째 셈의 뺄 자리 [(rec_from, rec_to, ms)],
    결정 = 두 번째 셈이 그대로 쓸 기다림 말 결정. 돌려주는 것: {닻, 말, 멈춤, 빼기, 결정, 끝}."""
    anchors = timing.get('anchors')
    take = timing.get('_name', '(take)')
    if not timing.get('silent'):
        raise 셈오류(f'{take}: timing.json에 silent: true가 없다 — 말을 기다리며 찍은 take는 맞추지 않는다(머리말 「읽는 것」)')
    if not isinstance(anchors, list) or not anchors:
        raise 셈오류(f'{take}: timing.json에 anchors가 없다(머리말 「읽는 것」)')
    for k, a in enumerate(anchors):
        if not isinstance(a, dict) or a.get('kind') not in HARD | SOFT or not isinstance(a.get('rec'), (int, float)) or (a['kind'] in ('cue_start', 'first_op', 'commit', 'phrase', 'piece') and not a.get('cue')):
            raise 셈오류(f'{take} 닻 {k}: 꼴이 아니다 — kind(꼴 1의 이름) · rec(ms) · cue가 있어야 한다: {a}')
        if k and a['rec'] < anchors[k - 1]['rec'] - EPS:
            raise 셈오류(f"{take} 닻 {k}({a['kind']} {a.get('cue')}): rec {a['rec']}가 앞 닻({anchors[k - 1]['rec']})보다 앞이다 — 닻은 녹화 차례대로다")
    ids = [q['id'] for q in 큐들]
    if not ids:
        raise 셈오류(f'{take}: 지금 대본에 이 구간의 큐가 없다')
    lines_all = [i for a in anchors if a['kind'] == 'wait_start' for i in a.get('lines') or []]
    for i in lines_all:
        if i not in ids:
            raise 셈오류(f'{take}: 기다림 말 {i}가 지금 대본의 이 구간 큐에 없다 — 기다림 말을 바꾸면 이 구간은 다시 찍어야 함')
    say_ids = [i for i in ids if i not in lines_all]
    for i in ids:
        if i not in 음성들:
            raise 셈오류(f'{take}: 큐 {i}의 말이 없다(음성 · 어림)')
    ops_end, rec_text = {}, {}
    for a in timing.get('actions') or []:
        rec_text[a['id']] = a.get('text')
        if a.get('actionEnd') is not None:
            ops_end[a['id']] = a['actionEnd']
    for a in anchors:
        if a['kind'] == 'first_op' and a['cue'] not in ops_end:
            raise 셈오류(f"{take}: 큐 {a['cue']}에 조작이 있는데 actions에 그 큐의 actionEnd(조작 끝)가 없다")
    anchors, op_ends = 큐_옮기기(anchors, ops_end, say_ids, {i: 음성들[i].text for i in ids}, take)
    has_ops = {e['cue'] for e in op_ends}
    pass_cuts = []   # 답 굴리기(answer_pass — 녹화가 글 지도를 남기려고 답을 위에서 아래로 굴리고 되돌린 때): 화면에 보일 일이 아니라 늘 뺀다
    for k, a in enumerate(anchors):
        if a['kind'] != 'answer_pass':
            continue
        if not isinstance(a.get('rec_end'), (int, float)) or a['rec_end'] < a['rec']:
            raise 셈오류(f'{take} 닻 {k}(answer_pass rec {a["rec"]:.0f}): rec_end(굴리기 끝)가 없거나 시작보다 앞이다(머리말 「읽는 것」)')
        L = floor_to(a['rec_end'] - a['rec'], 단위)
        if L > EPS:
            pass_cuts.append((a['rec'], a['rec'] + L, L))
    inside = lambda b: any(c0 + EPS < b['rec'] < c1 - EPS for c0, c1, _ in pass_cuts)
    for k, a in enumerate(anchors):
        if inside(a) and not (a['kind'] == 'settled' and a.get('pass')):
            raise 셈오류(f"{take} 닻 {k}({a['kind']} {a.get('cue') or ''} rec {a['rec']:.0f}): 답 굴리기 안에 굴리기의 멈춤(settled pass) 말고 다른 닻이 있다")
    anchors = [a for a in anchors if not inside(a)]   # 굴리기의 멈춤은 빼는 자리라 셈하지 않는다
    seq = sorted([dict(a, _k=k) for k, a in enumerate(anchors)] + [dict(e, _k=None) for e in op_ends], key=lambda a: (a['rec'], 0 if a['_k'] is not None else 1))
    pieces_of = {}
    for a in anchors:
        if a['kind'] == 'piece':
            pieces_of.setdefault(a['cue'], []).append(a)

    wait_cuts, shrinks = sorted(빼기 or []), []   # 말 없는 기다림 빼기(첫 셈이 고름) · 쉼 줄임(이 셈이 굳은 닻마다 고름) · 답 굴리기(위 pass_cuts)
    cut_before = lambda x: sum(min(max(x - c0, 0), c1 - c0) for c0, c1, _ in wait_cuts + shrinks + pass_cuts)
    end_wait, seg_wait, busy = False, False, False   # busy = 부탁을 보냈거나(submit) 기다림을 세기 시작해(wait_start) 답 끝(answer_done)을 기다리는 동안
    holds = []
    F = lambda x: x + sum(ms for p, ms in holds if p <= x + EPS) - cut_before(x)   # 화면 시각(녹화 rec → 나가는 시각)
    speech, sf, of, first_said = [], 0.0, 0.0, False
    seg01 = cue_key((say_ids or lines_all)[0])[1] == '01'   # 기다림 말이 take의 첫 말일 때만 쓴다
    cur, floor, prev_out, prev_rec, rows, dec = None, None, 0.0, 0.0, [], dict(결정 or {})

    def speak(cid, start, kind):
        nonlocal sf
        v = 음성들[cid]
        speech.append({'id': cid, 'text': v.text, 'start': start, 'dur': v.dur, 'kind': kind, 'est': v.est})
        sf = start + v.dur
        return v

    for n, a in enumerate(seq):
        kind, rec, cid = a['kind'], a['rec'], a.get('cue')
        base = prev_out + (rec - prev_rec) - (cut_before(rec) - cut_before(prev_rec))
        where = f"{take} 닻 {a['_k'] if a['_k'] is not None else '(조작 끝)'}({kind} {cid or ''} rec {rec:.0f})"
        target, why, frac = None, '', None
        if kind == 'cue_start':
            if not isinstance(a.get('gap'), (int, float)):
                raise 셈오류(f'{where}: cue_start에 gap(큐 사이 쉼)이 없다(머리말 「읽는 것」)')
            gap = a['gap']
            t = [sf + gap] + ([] if a.get('overlap') else [of + gap]) + ([sf + a['after_speech']] if a.get('after_speech') is not None else [])
            if a.get('lead'):   # 구간 첫 큐 앞 쉼은 화면이 선 때(앞 settled)부터 — 말 없는 녹화가 그 뒤 쉰 0.8초 위에 더하지 않는다(옛 녹화기는 모듈이 말을 부른 때부터 잤다)
                ref = rows[-1]['out'] if rows and rows[-1]['kind'] == 'settled' else base
                t.append(ref + a['lead']); why = f"구간 첫 큐 앞 {a['lead']}ms · "
            first_said = True
            target = max(t)
            why += f'앞 말 끝 {sf:.0f} · 앞 조작 끝 {of:.0f} · gap {gap}'
        elif kind in ('first_op', 'phrase', 'piece'):
            if cur is None or cur['id'] != cid:
                raise 셈오류(f"{where}: 이 조작의 큐 {cid}가 지금 말하는 큐({cur and cur['id']})가 아니다 — 큐 시작 닻이 빠졌거나 차례가 어긋났다")
            v = cur['v']
            if kind == 'first_op':
                at = a.get('at')
                if at is not None:
                    i = v.text.find(at)
                    if i < 0:
                        raise 셈오류(f'{where}: 첫 조작의 구절 「{at}」이 지금 큐 글에 없다 — 이 구간은 다시 찍어야 함')
                    pf, cf = (v.ms_at(i) / v.dur, v.ms_at(i + len(at)) / v.dur) if v.marks else (max(0, (i - 1) / len(v.text)), (i + len(at)) / len(v.text))
                    frac, cur['from'] = pf, i
                else:
                    pf, cf = v.plan()
                if a.get('pointFrac') is not None:
                    pf = frac = a['pointFrac']
                cf = a.get('commitFrac', cf)
                pd = a.get('pointDelay', REC['point_delay'])
                target = cur['t0'] + jsround(v.dur * pf) + pd
                cur['commit'] = cur['t0'] + jsround(v.dur * cf) - a.get('commitLead', REC['commit_lead'])
                why = f"첫 조작 {'「' + at + '」' if at else '행동 문장(plan)'} — 가리킴 {target:.0f} · 실행 {cur['commit']:.0f}"
            elif kind == 'piece' and n and seq[n - 1]['kind'] == 'phrase' and seq[n - 1].get('cue') == cid and seq[n - 1].get('phrase') == a.get('phrase'):
                cur['commit'] = 0          # 같은 구절의 phrase 닻이 바로 앞에서 기다렸다 — 조각은 그 뒤 바로 쓴다(askAlong이 실행 시각을 0으로)
                why = f"글 조각 {a.get('n')} — 「{a.get('phrase')}」 닻 바로 뒤"
            elif kind == 'phrase' and a.get('phrase') is None:   # 06-1 between: 구절 없이 글자 자리
                if rec_text.get(cid) != v.text:
                    raise 셈오류(f'{where}: 구절 없는 자리(point_char)인데 큐 글이 녹화 때와 다르다 — 이 구간은 다시 찍어야 함')
                if cur['qt0'] is None or not isinstance(a.get('point_char'), int):
                    raise 셈오류(f'{where}: 구절 없는 자리에 point_char가 없거나 첫 조작에 at이 없다')
                target = cur['qt0'] + jsround(v.ms_at(a['point_char'])) + REC['point_delay']
                why = f"글자 자리 {a['point_char']} — {target:.0f}"
            else:
                ph = a.get('phrase')
                if not ph:
                    raise 셈오류(f'{where}: 구절(phrase)이 없다')
                i = v.text.find(ph, cur['from'])
                if i < 0:
                    raise 셈오류(f"{where}: 구절 「{ph}」이 지금 큐 글에 {'앞 구절보다 앞에 있다' if ph in v.text else '없다'} — 이 구간은 다시 찍어야 함")
                if cur['qt0'] is None:
                    raise 셈오류(f'{where}: 이 큐의 첫 조작에 at이 없어 구절 시점을 셀 수 없다(lab-common atPhrase와 같다)')
                cur['from'] = i + len(ph)
                target = cur['qt0'] + jsround(v.ms_at(max(0, i - 1))) + REC['point_delay']
                cur['commit'] = 0 if kind == 'piece' else cur['qt0'] + jsround(v.ms_at(i + len(ph))) - REC['commit_lead']
                why = f'구절 「{ph}」 — {target:.0f}'
        elif kind in ('commit', 'submit'):
            if cur is None or cur['id'] != cid:
                raise 셈오류(f"{where}: 실행의 큐 {cid}가 지금 큐({cur and cur['id']})가 아니다")
            nxt = next((b for b in seq[n + 1:] if b['_k'] is not None), None)
            if kind == 'commit' and nxt is not None and nxt['kind'] == 'piece' and nxt['cue'] == cid and cur['done'] == 0:
                cur['commit'] = 0      # askAlong이 입력칸을 누르기 전에 실행 시각을 0으로 둔다(lab-common 413행)
            if cur['pieces'] and (kind == 'submit' or cur['done'] == len(cur['pieces'])) and not cur.get('along_end'):
                cur['along_end'] = True
                if cur['done'] != len(cur['pieces']):
                    raise 셈오류(f"{where}: 글 조각 {len(cur['pieces'])}개 가운데 {cur['done']}개만 쓰고 보냈다")
                end, limit = cur['piece_end'], cur['qt0'] + cur['v'].dur
                if end > limit + EPS:
                    raise 셈오류(f'{where}: 부탁 글이 말 안에 다 들어가지 못한다 — 글을 다 쓴 때 {end:.0f}ms가 말 끝 {limit:.0f}ms보다 {end - limit:.0f}ms 늦다'
                                 ' (lab-common askAlong 428행과 같은 멈춤 — 말을 늘리거나 조각 구절을 앞으로 옮긴다)')
                cur['commit'] = limit - REC['commit_lead']
            target = cur['commit'] or None
            why = f'실행 시각 {target:.0f}' if target else '실행 시각 없음'
        elif kind == 'speech_end':
            target, why = sf, '말 끝 기다림'
        elif kind == 'seg_end':
            if not isinstance(a.get('tail'), (int, float)) or not isinstance(a.get('always'), bool):
                raise 셈오류(f'{where}: seg_end에 tail · always가 없다(머리말 「읽는 것」)')
            target, why = sf, f'구간 끝 — 말 끝 {sf:.0f}'
        else:
            why = {'op_end': '조작 끝', 'wait_start': '기다림 시작', 'answer_done': '답 끝', 'settled': '화면 섬', 'answer_pass': '답 굴리기'}[kind]
        if floor is not None:
            if target is None or floor > target:
                target, why = floor, why + f' · 쉼 끝 {floor:.0f}'
            floor = None
        if kind in HARD and 고요 is not None and target is not None and base - target > EPS:
            # 쉼 줄임: 말 없는 녹화는 화면이 선 뒤 0.8초를 쉬고 조작했다. 그 조작의 말 시각이 이미 지났으면(옛 녹화기라면 바로 했을 자리) 그 선 화면을
            # 조작 앞 남김(0.1초)만 두고 뺀다 — 같은 그림이 짧아질 뿐이라 보이지 않고, 조작이 구절에 늦지 않는다. 앞 굳은 닻 · 앞 빼기 · 화면이 바뀐 때를 넘지 않는다.
            c1 = rec - 남김
            c0 = max(고요(rec), prev_rec + EPS, max([b for _, b, _ in wait_cuts + shrinks + pass_cuts if b <= rec] + [-1e9]))   # 앞 닻을 넘지 않는다(이미 센 닻을 뒤늦게 옮기지 않게)
            amt = floor_to(min(base - target, c1 - c0), 단위)
            if amt > EPS:
                shrinks.append((c1 - amt, c1, amt)); base -= amt
                why += f' · 말 시각이 지나 앞 선 화면 {amt:.0f}ms를 뺌'
        if kind == 'speech_end':      # 구간 끝 꼬리(ctrl.mjs 128행): 모듈이 말 끝을 기다렸을 때만 — 그 기다림은 speech_end 또는 seg_end에서 일어난다
            end_wait = target is not None and target > base + EPS
        elif kind == 'seg_end':
            end_wait = seg_wait = end_wait or (target is not None and target > base + EPS)
        elif kind != 'settled':
            end_wait = False
        out = base if target is None else max(target, base)
        if kind == 'answer_done':
            out = max(prev_out, F(rec))      # 잠든 동안에도 답은 녹화대로 흘렀다 — 밀린 시간을 기다림이 삼킨다
        if kind == 'cue_start':
            v = speak(cid, out, a.get('as', 'say'))
            cur = {'id': cid, 't0': out, 'qt0': None, 'from': 0, 'commit': None, 'v': v, 'pieces': pieces_of.get(cid, []), 'done': 0, 'piece_end': None}
            if cid not in has_ops:
                of = max(of, out)
        if kind == 'wait_start':
            ad = next((b for b in seq[n + 1:] if b['kind'] == 'answer_done'), None)
            if ad is None:
                raise 셈오류(f'{where}: 기다림 시작 뒤에 answer_done 닻이 없다')
            if any(b['kind'] in HARD for b in seq[n + 1:] if b['rec'] < ad['rec']):
                raise 셈오류(f'{where}: 기다림 말을 고르는 동안(답 끝 전) 조작 닻이 있다 — 답 시각에 따라 빠질 수 있는 말에 조작을 붙이면 맞출 수 없다')
            key = str(a['rec'])
            if key not in dec:      # 첫 셈: 빼기 전 답 시각으로 고른다
                ans, pick, L, s_end, first = out + (ad['rec'] - rec), [], out, sf, first_said
                for lid in a.get('lines') or []:
                    chk = max(s_end + REC['cue'], L) if first or seg01 else L + REC['segment'] - REC['tail']
                    first = True
                    if ans <= chk + EPS:
                        break
                    pick.append(lid)
                    L = max(chk, s_end, of); s_end = L + 음성들[lid].dur
                dec[key] = pick
            L = out
            for lid in dec[key]:
                chk = max(sf + REC['cue'], L) if first_said or seg01 else L + REC['segment'] - REC['tail']
                first_said = True
                L = max(chk, sf, of)
                speak(lid, L, 'wait'); of = max(of, L)
            if dec[key] and a.get('end_wait'):
                L = sf
            out = max(out, L)
            why = f"기다림 말 {dec[key] or '없음'}(답이 늦을 때만)"
        hold = 0.0
        if kind in ('submit', 'wait_start'):
            busy = True
        elif kind == 'answer_done':
            busy = False
        # 답을 기다리는 동안 기다리던 닻은 화면이 잠깐 서 있어도 멈추지 않는다 — 옛 녹화기가 말하는 동안에도 답은 흘렀고, 밀린 시간은 answer_done이 삼킨다
        # (여기서 멈추면 답이 그만큼 늦게 서고 편이 길어진다 — r1201d-wo03b 「Thinking」 화면 9.8초)
        hard = kind in HARD or (kind in WAITS and not busy and 서있음 is not None and 서있음(rec))
        if kind in WAITS and not hard and out > F(rec) + EPS:
            why += ' · 답을 기다리는 중이라' if busy else ' · 화면이 살아 있어(답이 흐름)'
            why += ' 멈추지 않고 밀린 시간을 넘김'
        뒤닻 = next((b for b in seq[n + 1:] if b['kind'] != 'op_end'), None)   # op_end는 셈이 만든 표시라 멈춤을 받지 않는다 — 큐를 나누면 다음 큐 첫 조작과 같은 때에 선다
        if hard and 바뀜 is not None and 뒤닻 is not None and not 바뀜(rec, 뒤닻['rec']):
            hard, why = False, why + ' · 다음 닻까지 화면이 같아 멈춤을 다음 굳은 닻으로 넘김'
        if n and prev_out > F(prev_rec) + EPS and 움직임 is not None and 움직임(prev_rec, rec):
            raise 셈오류(f'{where}: 앞 닻에서 밀린 {prev_out - F(prev_rec):.0f}ms(말을 기다리던 때)가 갚아지기 전에 화살표가 움직였다({prev_rec:.0f} ~ {rec:.0f}ms) — '
                         '말보다 먼저 조작한 것이 되어 맞출 수 없다(그 조작 앞에 닻이 있어야 한다)')
        if hard and out > F(rec) + EPS:
            hold = ceil_to(out - F(rec), 단위)
            holds.append((rec, hold))
            out = F(rec)
        if kind == 'first_op':
            cur['qt0'] = None if frac is None else out - jsround(cur['v'].dur * frac) - a.get('pointDelay', REC['point_delay'])
        if kind == 'piece':
            if not isinstance(a.get('rec_end'), (int, float)) or a['rec_end'] < rec:
                raise 셈오류(f'{where}: 글 조각에 rec_end(쓰기 끝)가 없거나 시작보다 앞이다')
            cur['done'] += 1
            cur['piece_end'] = out + (a['rec_end'] - rec)
        if kind == 'op_end':
            of = out
        if kind == 'settled' and a.get('rest'):
            floor = out + a['rest']
        rows.append({**{k: v for k, v in a.items() if not k.startswith('_')}, 'k': a['_k'], 'out': out, 'hold': hold, 'target': target, 'why': why, 'hard': hard})
        prev_out, prev_rec = out, rec
    se = next((r for r in reversed(rows) if r['kind'] == 'seg_end'), None)
    if se is None:
        raise 셈오류(f'{take}: seg_end 닻이 없다 — 구간 끝을 셀 수 없다')
    tail = se['tail'] if se['always'] or seg_wait else 0   # ctrl(always false)는 말이 모듈보다 늦게 끝났을 때만 꼬리
    if sf > se['out'] + EPS:
        raise 셈오류(f"{take}: 마지막 말이 구간 끝 닻({se['out']:.0f}ms)보다 늦게 끝난다({sf:.0f}ms)")
    want = []
    if 빼기 is None and 기다림:   # 첫 셈: 말 없는 Codex 기다림 → 뺄 자리
        for n, r in enumerate(rows):
            if r['kind'] != 'answer_done' or r['out'] - F(r['rec']) > EPS:
                continue
            prev = rows[n - 1]
            s_last = max([s['start'] + s['dur'] for s in speech if s['start'] < r['out']] + [prev['out']])
            if r['out'] - s_last <= 기다림 + MIN_CUT:
                continue
            o0 = s_last + 기다림 - WAIT_TAIL
            ms = floor_to(r['out'] - WAIT_TAIL - o0, 단위)
            r0 = r['rec'] - (r['out'] - o0)
            if r0 >= prev['rec'] - EPS:
                want.append((r0, r0 + ms, ms))
    return {'닻': rows, '말': speech, '멈춤': [{'rec': p, 'ms': ms} for p, ms in holds], '빼기': want if 빼기 is None else wait_cuts, '줄임': shrinks, '굴림': pass_cuts, '결정': dec,
            '끝': {'end': se['out'] + tail, 'tail': tail, 'duration': max(F(timing['duration']) + max(0.0, prev_out - F(prev_rec)), se['out'] + tail), 'speech_end': sf},
            '단위': 단위, '기다림': 기다림}
