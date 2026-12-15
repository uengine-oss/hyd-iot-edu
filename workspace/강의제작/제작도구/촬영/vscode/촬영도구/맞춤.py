"""맞춤 — 말 없이 찍은 웹 VS Code take(닻 꼴은 닻셈.py 머리말 「읽는 것」)를 지금 음성(또는 글자 수 어림)에 맞춘 take로 만든다. 다시 찍지 않는다.
닻셈.py가 녹화기의 차례 셈을 다시 해 닻마다 나갈 시각을 정하면, 이 도구가 화면이 선 자리에서 멈춰 늘리고(멈춤) 녹화 도구가 만든 자리만 뺀다(빼기 — 쉼 줄임 ·
답 굴리기. Codex 답 · 터미널 실행을 기다린 시간은 빼지 않는다 — 닻셈 머리말).
맞춘 take는 보통 녹화 take와 같은 꼴이라(프레임은 원래 파일 ../<take>/frames/…을 가리킨다) encode.py가 그대로 굽는다.

부르는 법
  명령(Git Bash, 이 폴더에서): PYTHONUTF8=1 <py> 맞춤.py <말 없는 take> <출력 take> --큐 <큐 json>[;<큐 json>…] [--어림] [--단위 100]
    take · 출력 take = config.json work(작업/촬영/vscode) 아래 폴더 이름. 출력 폴더가 이미 있으면 멈춘다(덮어쓰지 않는다).
    --큐 = 지금 대본의 큐 파일(편 폴더 편.json의 「큐」, 저장소 루트 기준 또는 절대 경로) — take의 구간(result.segment + '.mjs')인 큐들을 차례대로 쓴다.
    음성은 common.py의 AUDIO(HYD_AUDIO로 바꿈), 말시각은 <work>/말시각/. --어림 = 음성 없이 글자 수 × 133ms로 어림(음성 사기 전 화면 대조판용 — 결과에 어림이라고 남는다).
    --단위 = 멈춤 길이를 올리고 뺄 길이를 내리는 배수(ms, 0이면 셈 그대로 — 장 토막이 고친 장만 다시 굽게 100).
  함수(합성.py): from 맞춤 import 맞추기 — 맞추기(take, 출력, 큐_파일들, 어림=False, 단위=100) → 맞춤 기록(dict, 맞춤.json과 같은 것). 멈출 일은 맞춤오류.
    쉼줄임=False는 말 없는 녹화가 쉰 선 화면을 빼지 않는다(닻셈 「쉼 줄임」 — 옛 녹화기와 그대로 견주는 맞춤_자가시험의 항등 시험만 쓴다).
나오는 것(이 파일이 정본 — 얹기 · 합성 · encode.py가 읽는다) <work>/<출력 take>/:
  timing.json — 보통 녹화 take와 같은 꼴(silent · anchors 없음). frames는 원래 파일 ../<말 없는 take>/frames/…을 가리키고(멈춘 동안 끼운 깜빡임 프레임은 「맞춤」: 「깜빡임」),
    actions[]는 말한 큐마다 {id, text, time, duration(음성 길이), 조작이 있으면 actionStart · commit · actionEnd · plannedPoint · plannedCommit · estimate}, 답이 늦어 넣은
    기다림 말은 as: 'wait', 글자 수 어림이면 어림: true. 말 시작 · 조작 · 화살표 이동(motions) · 보이는 강조 · 그림 · 글 지도(textmap[].rec, file은 새 take 폴더 기준) ·
    result.since는 화면 시각, 숨긴 그림(hidden: true 그대로 — 얹기가 그린다)은 녹화기가 그 줄에 닿았을 시각(말 끝에 걷는 강조는 말 끝에 걷힌다), 그림 한 장(image)의 file은
    새 take 폴더 기준. result.cut = 구간 끝 닻 뒤 tail을 더 보인 때, result.waitLines = 넣은 기다림 말, duration = 맞춘 길이.
    retimed: {from, 어림, 단위, tail, holds: [{rec, ms, out: [from, to], kind, cue}], cuts: [{from, to, ms, why: 쉼 줄임 | 답 굴리기}](말 없는 take의 녹화 시각 — 답 굴리기 동안의 글 지도는 textmap에서 뺀다),
    기다림말: {wait_start rec: [큐…]}, anchors: [닻 + out · hold · k]}. 멈춤 · 빼기 길이는 단위(0.1초)의 배수다(장 토막이 고친 장만 다시 굽게).
  end-state.json(원래 그대로), 맞춤.json(닻마다 셈과 까닭 · 멈춘 자리 · 깜빡임 · 값).

멈춤(그 닻 바로 앞에 떠 있던 프레임을 늘리고 그 뒤 모든 것을 늦춘다) — 그 자리는 화면이 서 있어야 한다: 화살표가 움직이는 중이 아니고, 멈출 자리 앞 STILL_MS(0.1초)
  동안 떠 있던 프레임이 멈출 화면과 글자 커서 크기 상자 말고는 같다(그래서 말 없는 녹화는 굳은 닻 앞에서 화면이 0.1초 서 있게 한다).
  아니면 take · 닻 · 시각 · 프레임 · 바뀐 상자를 대며 멈춘다.
  닻부터 다음 닻까지 화면이 전혀 바뀌지 않으면 닻셈이 멈춤을 다음 굳은 닻으로 넘긴다(같은 그림).
빼기 — 그 자리 [from, to)의 프레임을 버리고 to에 떠 있던 프레임을 to에 둔다(encode.py CUTS와 같은 셈). 화살표 이동 · 닻 · 그림이 그 안에 있으면 멈춘다.
커서 깜빡임 — 멈춘 화면에서 거슬러 「글자 커서 크기 상자만 다른」 프레임을 찾아 멈춘 동안 번갈아 놓는다. 간격은 커서마다: 오른쪽 Codex 칸(x ≥ CODEX_X) 약 530ms,
  편집기 · 터미널 500ms(시험0_맞춤.md — r1201d-wo03b 516 ~ 534ms, r1201-wv03 500ms). 짝을 못 찾으면 그대로 멈추고 까닭을 맞춤.json에 남긴다.
시각 옮기기 — 화면에 보이는 것(프레임 · 화살표 이동 · 조작 시각 · 보이는 강조 · 그림 · 글 지도 · result.since)은 화면 시각, 숨긴 그림(hidden)은 녹화기가 그 줄에 닿았을
  시각(닻셈의 out에서 녹화 사이만큼 — 말 끝에 걷는 강조가 말 끝에 걷힌다). result.cut(꼴 1: seg_end의 rec)은 seg_end 뒤 tail을 더 보인 때다."""
import argparse, json, math, os, shutil, sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import WORK, AUDIO, ROOT
import 닻셈
from 닻셈 import 셈오류

DIFF = 40           # 한 점이 「바뀌었다」고 보는 RGB 차 — 16이면 JPEG 둘레 흔들림, 64면 옅게 칠한 강조를 놓친다(시험0_맞춤.md)
CUR_W, CUR_H = 3, 30   # 글자 커서 크기 상자(프레임 px — 편집기 2 × 20, Codex 입력칸 1 × 18)
CUR_MIN_H = 12      # 깜빡임 짝으로 받는 상자의 가장 낮은 높이(1 ~ 10px의 한 번 바뀐 점을 짝으로 쓰면 없던 깜빡임이 생겼다)
BLINK_EDITOR, BLINK_CODEX = 500, 530   # 커서 깜빡임 간격(ms) — 편집기 · 터미널 / Codex 입력칸
CODEX_X = 1340      # 이 x(프레임 px)부터 오른쪽 Codex 칸(encode.py 기다림 빼기와 같은 경계)
STILL_MS = 100      # 멈출 자리 앞에서 화면이 서 있어야 하는 때 — 이 안에서 바뀌면(애니메이션 · 출력이 흐르는 중) 멈춘 그림이 어중간하다
TICK_W, TICK_H = 10, 12   # 멈출 자리를 막지 않는 작은 바뀜(프레임 px — 작은 숫자 하나). 화면 한 귀퉁이의 숫자가 바뀐 것(Codex 작업 목록의 「26m → 27m」 6 × 9, 06-2덧 g1216b-xd-01)은
                          # 바뀌는 중인 화면이 아니라 멈춘 그림이 어중간해지지 않는다. 입력칸에 쳐지는 한글 한 자(약 17 × 19)보다 작게 둔다 — 치는 중에 멈추는 것은 그대로 잡는다.
                          # 멈춤 검사(still)에만 쓰고 깜빡임 짝 · 닻셈의 바뀜 판정은 그대로 둔다
SEND_MS = 600       # 보냄 멈춤에서 입력칸이 마지막 글자를 그리기를 기다리는 한도 — 입력칸은 키보다 늦게 그려진다(06-2 g1216d-wd-03b 약 220ms, 07 g1216-wn-03a 약 80ms)
LAST_MS = 34        # 출력 한 프레임 — 멈춤이 끝나기 이 안에 드는 깜빡임은 놓지 않는다
BLINK_BACK = 3000   # 깜빡임 짝을 찾는 거리 — 커서는 0.5초마다 깜빡이므로 3초 안에 짝이 없으면 깜빡이는 커서가 없다
EPS = 0.01


class 맞춤오류(Exception):
    pass


def num(v):
    v = round(v, 3)
    return int(v) if v == int(v) else v


class Take:
    """take 하나 — 프레임은 (기록, 녹화 시계 ms, 파일 절대 경로)로 시각 차례. 그림은 몇 장만 기억해 둔다."""
    def __init__(self, name):
        self.name, self.dir = name, WORK / name
        p = self.dir / 'timing.json'
        if not p.is_file():
            raise 맞춤오류(f'take {name}의 timing.json이 없다: {p}')
        self.t = json.loads(p.read_text(encoding='utf-8'))
        if not (self.dir / 'end-state.json').is_file():
            raise 맞춤오류(f'take {name}에 end-state.json이 없다(encode.py가 읽는다)')
        fr = sorted(self.t['frames'], key=lambda f: f['sourceTimestamp'])
        self.frames = [(f, f['sourceTimestamp'] * 1000 - self.t['start'], (self.dir / f['file']).resolve()) for f in fr]
        for f, x, path in self.frames:
            if not path.is_file():
                raise 맞춤오류(f'take {name}: {x:.0f}ms 프레임 파일이 없다 — {path}')
        self.xs = [x for _, x, _ in self.frames]
        self.cache = {}

    def img(self, i):
        path = self.frames[i][2]
        if path in self.cache:
            self.cache[path] = self.cache.pop(path)
        else:
            if len(self.cache) >= 32:
                self.cache.pop(next(iter(self.cache)))
            self.cache[path] = np.asarray(Image.open(path).convert('RGB'))
        return self.cache[path]

    def before(self, ms):   # ms 바로 앞에 떠 있던 프레임 번호(ms와 같은 때의 프레임은 ms에 온 것) — 없으면 -1
        lo, hi = 0, len(self.xs)
        while lo < hi:
            m = (lo + hi) // 2
            if self.xs[m] < ms - EPS:
                lo = m + 1
            else:
                hi = m
        return lo - 1

    def change(self, i, j):
        """두 프레임의 차 → ('같음', None) | ('커서', 상자) | ('바뀜', 상자). 상자 = 차가 DIFF 넘는 점의 둘레(x0, y0, x1, y1)."""
        a, b = self.frames[i][2], self.frames[j][2]
        if a == b or (a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes()):
            return '같음', None
        a8, b8 = self.img(i), self.img(j)
        d = (np.maximum(a8, b8) - np.minimum(a8, b8)).max(axis=2) > DIFF
        if not d.any():
            return '같음', None
        ys, xs = np.flatnonzero(d.any(axis=1)), np.flatnonzero(d.any(axis=0))
        box = (int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1)
        return ('커서' if box[2] - box[0] <= CUR_W and box[3] - box[1] <= CUR_H else '바뀜'), box

    def moving(self, a, b):   # [a, b) 사이에 화살표 이동이 있나
        return any(m['start'] < b - EPS and m['end'] > a + EPS for m in self.t.get('motions') or [])

    def changed(self, a, b):
        """[a, b) 사이에 화면이 바뀌었나(글자 커서 말고) — 닻셈이 멈춤을 다음 굳은 닻으로 넘길지 본다."""
        if self.moving(a, b):
            return True
        i = self.before(a + 2 * EPS)
        i = max(i, 0)
        for k in range(i + 1, len(self.frames)):
            if self.xs[k] >= b - EPS:
                break
            if self.change(i, k)[0] == '바뀜':
                return True
        return False

    def quiet_since(self, x):
        """x(녹화 시계) 앞에서 화면이 지금 그림으로 선 때 — 그 앞 프레임이 글자 커서 말고 다른 때, 화살표 이동 끝보다 앞서지 않는다(닻셈의 쉼 줄임이 뺄 수 있는 처음)."""
        i = self.before(x)
        if i < 0:
            return x
        k = i
        while k > 0 and self.change(k - 1, i)[0] != '바뀜':
            k -= 1
        ends = [m['end'] for m in self.t.get('motions') or [] if m['end'] <= x + EPS]
        return max([self.xs[k]] + ends)


def still(T, p):
    """p(녹화 시계) 바로 앞이 화면이 선 때인지 — 아니면 까닭 글."""
    for m in T.t.get('motions') or []:
        if m['start'] + EPS < p < m['end'] - EPS:
            return f"화살표가 움직이는 중({m['start']:.0f} ~ {m['end']:.0f}ms 이동)"
    i = T.before(p)
    if i < 0:
        return '멈출 자리 앞에 프레임이 없다'
    for k in range(max(0, T.before(p - STILL_MS + 2 * EPS)), i):   # w0부터 p까지 떠 있던 프레임 — 이웃끼리가 아니라 멈출 화면과 견준다(서서히 바뀜을 잡는다)
        kind, box = T.change(k, i)
        if kind == '바뀜' and not (box[2] - box[0] <= TICK_W and box[3] - box[1] <= TICK_H):
            return f"화면이 바뀌는 중 — {T.xs[k]:.0f}ms 프레임({T.frames[k][0]['file']})과 멈출 화면({T.xs[i]:.0f}ms)이 커서 크기보다 넓게 다르다(상자 {box})"
    return None


def send_point(T, p, rows):
    """쓰면서 말하기의 보냄(submit · commit) 멈춤 자리 p가 아직 입력칸 글이 그려지는 중일 때, 멈출 자리를 그 글이 다 그려진 프레임 뒤로 옮긴다 → 새 자리 또는 None.
    입력칸은 키보다 늦게 그려져, 녹화기가 보낸 때에는 끝 글자 몇이 아직 없다 — 그 자리에서 멈추면 덜 쓴 부탁 글(06-2 g1216d-wd-03b 「…짧게 알」)이 말이 끝날 때까지 선다.
    p 뒤 SEND_MS 안에서 입력칸 아래 줄(글 지도의 「Default permissions」 줄 — 보냄 단추가 돌기 시작하는 줄)이 처음 바뀌는 프레임을 찾아 그 바로 앞으로 옮긴다:
    그 앞의 바뀜은 모두 그 줄 위(입력칸 글)이고, 그 줄이 바뀌면 보냄이 화면에 닿은 것이다(보낸 뒤 화살표가 먼저 떠나면 그 앞). 옮기는 사이에 화살표 이동이나
    보냄 말고 다른 닻이 있으면 옮기지 않는다."""
    maps = [m for m in T.t.get('textmap') or [] if m['rec'] <= p + EPS]
    if not maps:
        return None
    items = json.loads((T.dir / maps[-1]['file']).read_text(encoding='utf-8')).get('items') or []
    bar = next((it['box'][1] for it in items if it.get('where') == 'codex' and 'Default permissions' in (it.get('text') or '')), None)
    if bar is None:
        return None
    i = T.before(p)
    for j in range(max(i, 0) + 1, len(T.frames)):
        if T.xs[j] > p + SEND_MS:
            return None
        kind, box = T.change(j - 1, j)
        if kind == '같음' or box[3] <= bar - 2:   # 입력칸 글 줄이 그려지는 중
            continue
        nxt = min([m['start'] for m in T.t.get('motions') or [] if m['start'] > p + EPS] + [math.inf])   # 보낸 뒤 화살표가 떠나기 시작하면 그 앞에서 멈춘다
        q = min(T.xs[j], nxt) - 1
        if q <= p + EPS or T.moving(p, q) or any(p + EPS < r['rec'] < q - EPS and r['kind'] not in ('submit', 'commit', 'wait_start') for r in rows):
            return None
        return q
    return None


def blink_pair(T, i):
    """멈출 화면 i와 글자 커서 자리만 다른 앞 프레임 → (짝 번호, 같은 그림이 시작된 프레임 번호, 상자) 또는 (None, 까닭, None)."""
    first = i
    for k in range(i - 1, -1, -1):
        if T.xs[k] < T.xs[i] - BLINK_BACK:
            return None, f'{BLINK_BACK}ms 안의 앞 프레임에 글자 커서만 다른 것이 없다(깜빡이는 커서가 없다)', None
        kind, box = T.change(k, i)
        if kind == '같음':
            first = k
            continue
        if kind == '커서' and box[3] - box[1] >= CUR_MIN_H:
            return k, first, box
        return None, f'{T.xs[k]:.0f}ms 프레임이 멈출 화면과 글자 커서 아닌 자리에서 달라(상자 {box}) 그 앞은 찾지 않음', None
    return None, '앞 프레임이 take 첫 프레임까지 모두 같은 그림이다(커서가 깜빡인 프레임이 없다)', None


def segment_cues(files, seg):
    """큐 파일들에서 구간 seg(모듈 파일 이름)의 큐 [{id, text}] 차례대로."""
    out = []
    for f in files:
        p = Path(f) if Path(f).is_absolute() else ROOT / f
        if not p.is_file():
            raise 맞춤오류(f'큐 파일이 없다: {p}')
        out += [{'id': c['id'], 'text': c['text']} for c in json.loads(p.read_text(encoding='utf-8'))['cues'] if c.get('segment') == seg]
    if not out:
        raise 맞춤오류(f'큐 파일 {files}에 구간 {seg}의 큐가 없다')
    return out


def 맞추기(src, out, 큐_파일들, 어림=False, 단위=100, 쉼줄임=True):
    T = Take(src)
    t0 = T.t
    dest = WORK / out
    if dest.exists():
        raise 맞춤오류(f'출력 폴더가 이미 있다: {dest} — 새 이름으로 짓는다(덮어쓰지 않는다)')
    seg = (t0.get('result') or {}).get('segment')
    if not seg:
        raise 맞춤오류(f'take {src}: result.segment(구간 이름)가 없다')
    cues = segment_cues(큐_파일들, seg + '.mjs')
    timing = dict(t0, _name=src)
    try:
        voices = 닻셈.음성_읽기(AUDIO, WORK / '말시각', [c['id'] for c in cues], {c['id']: c['text'] for c in cues}, 어림)
        cb = dict(바뀜=T.changed, 서있음=lambda x: still(T, x) is None, 움직임=T.moving, 고요=T.quiet_since if 쉼줄임 else None, 남김=STILL_MS, 단위=단위)
        r = 닻셈.셈(timing, cues, voices, **cb)
    except 셈오류 as e:
        raise 맞춤오류(str(e))
    for c0, c1, ms in r['굴림']:   # 답 굴리기를 빼는 자리에 화살표 이동이 있으면 빼고 난 화살표가 뛴다
        if T.moving(c0, c1):
            raise 맞춤오류(f'take {src}: 답 굴리기 자리 {c0:.0f} ~ {c1:.0f}ms에 화살표 이동이 있다 — 굴리기는 화살표를 옮기지 않는다(segs/lab-common.mjs answerPass)')
    cuts = [(a, b, ms, '쉼 줄임') for a, b, ms in r['줄임']] + [(a, b, ms, '답 굴리기') for a, b, ms in r['굴림']]
    rows = r['닻']
    holds = [dict(h) for h in r['멈춤']]
    for h in holds:
        why = still(T, h['rec'])
        row = next(x for x in rows if abs(x['rec'] - h['rec']) < EPS and x['hold'])
        h['닻'] = row['k']; h['kind'] = row['kind']; h['cue'] = row.get('cue')
        if why and row['kind'] in ('submit', 'commit'):
            q = send_point(T, h['rec'], rows)
            if q is not None:
                h['옮김'] = {'from': num(h['rec']), 'to': num(q), 'why': '입력칸 글이 다 그려진 뒤로 — ' + why}
                h['rec'], why = q, None
        if why:
            raise 맞춤오류(f"take {src} 닻 {row['k']}({row['kind']} {row.get('cue') or ''}, rec {h['rec']:.0f}ms → {row['out']:.0f}ms, {h['ms']:.0f}ms 멈춤): 멈출 자리가 서 있지 않다 — {why}")
        h['i'] = T.before(h['rec'])
        g, first, box = blink_pair(T, h['i'])
        h['pair'] = (g, first, box) if g is not None else None
        h['why'] = None if g is not None else first

    cut_before = lambda x: sum(min(max(x - c0, 0), c1 - c0) for c0, c1, *_ in cuts)
    shift = lambda x: sum(h['ms'] for h in holds if h['rec'] <= x + EPS) - cut_before(x)
    Fm = lambda x: x + shift(x)                                   # 화면 시각
    anchor_rows = sorted(rows, key=lambda x: x['rec'])

    cue_out = {q['cue']: q['out'] for q in rows if q['kind'] == 'cue_start' and q.get('cue')}

    def Lm(x, cue=None, 지움=False):   # 녹화기가 그 줄에 닿았을 시각(숨긴 그림) — cue는 그 기록을 남길 때 말하던 큐
        # 같은 녹화 시각에 닻이 여럿이면(묶기가 끼운 말만 하는 큐는 녹화에 자리가 없어 그 닻이 앞뒤 닻과 같은 rec이다) 가장 늦게 나가는 닻을 — 녹화기가 그 줄에 닿은 것은
        # 그 말들이 끝난 뒤다(06-2 wd-01 글상자 첫 줄이 앞 말 wd0101 머리에 떠 45초 먼저 보였다). 펜 그림 · 글상자를 걷는 것도 같다 — 뒤에 끼운 말이 그 그림을 두고
        # 하는 말일 수 있다(06-1 wb0103 「이 표와 메모가」). 다만 강조를 그 큐 말 끝에 지운 것(endBy 지움)은 그 큐가 시작한 뒤의 가장 이른 닻에 — 뒤에 끼운 말들
        # 앞에 — 둔다. 강조는 말이 다음으로 넘어가면 지우는 것이라(영상 「강조 · 커서 · 글상자」), 07 wn0802 띠가 뒤 두 큐(맺는말)와 편 끝 닻 뒤까지 78초 남았다
        before = [q for q in anchor_rows if q['rec'] <= x + EPS]
        if not before:
            return Fm(x)
        a = max(before, key=lambda q: (q['rec'], q['out']))
        if 지움 and cue_out.get(cue) is not None:
            same = sorted((q for q in before if q['rec'] == a['rec']), key=lambda q: q['out'])
            a = next((q for q in same if q['out'] >= cue_out[cue] - EPS), a)
        return max(Fm(x), a['out'] + (x - a['rec']) - (cut_before(x) - cut_before(a['rec'])))
    start = t0['start']
    rel = lambda path: Path(os.path.relpath(path, dest)).as_posix()
    frames = []
    for k, (f, x, path) in enumerate(T.frames):
        if x < 0:
            frames.append(dict(f, file=rel(path))); continue
        c = next(((c0, c1) for c0, c1, *_ in cuts if c0 - EPS <= x < c1 - EPS), None)
        if c:
            nxt = T.xs[k + 1] if k + 1 < len(T.frames) else math.inf
            if nxt < c[1] - EPS:
                continue                                          # 빼는 자리 안 — 마지막 것만 to에 둔다
            x = c[1]
        y = Fm(x)
        frames.append(dict(f, file=rel(path), time=num(f['time'] + (y - (f['sourceTimestamp'] * 1000 - start))), sourceTimestamp=(start + y) / 1000))
    for h in holds:   # 깜빡임: 멈춘 동안 같은 그림이 시작된 때부터 커서 간격마다 짝 · 멈출 화면을 번갈아
        hs = h['rec'] + shift(h['rec'] - 2 * EPS)               # 멈춤이 시작하는 화면 시각(이 멈춤 앞까지의 이동)
        he = hs + h['ms']
        h['out_from'], h['out_to'], h['toggles'] = num(hs), num(he), 0
        if not h['pair']:
            continue
        g, first, box = h['pair']
        gap = BLINK_CODEX if box[0] >= CODEX_X else BLINK_EDITOR
        h['blink_ms'] = gap
        o = T.xs[first] + shift(T.xs[first])
        n = max(1, math.ceil((hs - o) / gap))
        while o + n * gap < he - LAST_MS:
            x = o + n * gap
            frames.append({'file': rel(T.frames[g if n % 2 else h['i']][2]), 'time': num(x), 'sourceTimestamp': (start + x) / 1000, '맞춤': '깜빡임'})
            h['toggles'] += 1; n += 1
    frames.sort(key=lambda f: f['sourceTimestamp'])

    # 말 · 조작(actions): 닻셈의 말 차례 + 말 없는 take의 조작 시각을 화면 시각으로
    old_act = {a['id']: a for a in t0.get('actions') or []}
    first_of = {}
    for row in rows:
        if row['kind'] in ('first_op', 'commit') and row.get('cue'):
            first_of.setdefault((row['cue'], row['kind']), row)
    op_end = {row['cue']: row for row in rows if row['kind'] == 'op_end'}
    actions = []
    for s in r['말']:
        a = {'id': s['id'], 'text': s['text'], 'time': num(s['start']), 'duration': s['dur']}
        if s['kind'] != 'say':
            a['as'] = s['kind']
        if s.get('est'):
            a['어림'] = True
        fo, cm = first_of.get((s['id'], 'first_op')), first_of.get((s['id'], 'commit'))
        if fo:
            src_a = old_act.get(s['id'])
            # 조작 시작 = 첫 조작 닻이 나간 때(말 구절에 맞춘 때 — 옛 녹화기가 조작을 시작한 때). 그 자리 화면이 다음 닻까지 같아 멈춤이 뒤로 넘어간 큐도 그때다
            # (화면 시각 Fm(rec)으로 두면 말보다 몇 초 앞서 — r1201d-wo08e 2초 — 그 시각에 걷는 짚기가 일찍 걷힌다). 실행(commit) = 녹화기가 남긴 첫 실행의 화면 시각
            # (ctrl.mjs — 큐 나눔 · 합침으로 녹화 큐가 없으면 그 큐의 첫 실행 닻).
            a['plannedPoint'] = num(fo['target'])
            a['actionStart'] = num(fo['out'])
            a['commit'] = num(Fm(src_a['commit'])) if src_a and src_a.get('commit') is not None else (num(cm['out']) if cm else None)
            if cm and cm['target']:
                a['plannedCommit'] = num(cm['target'])
            a['actionEnd'] = num(op_end[s['id']]['out']) if s['id'] in op_end else None
            src_a = old_act.get(s['id'])
            if src_a and src_a.get('actionSentence'):
                a['actionSentence'] = src_a['actionSentence']
            a['estimate'] = '말시각' if voices[s['id']].marks else ('글자 수 어림' if s.get('est') else '글자 비율')
        actions.append(a)
    t = json.loads(json.dumps(t0))
    t.pop('anchors', None); t.pop('silent', None)
    t['frames'] = frames
    t['actions'] = actions
    t['motions'] = [dict(m, start=num(Fm(m['start'])), end=num(Fm(m['end']))) for m in t0.get('motions') or []]
    t['highlights'] = [dict(h, start=num(Lm(h['start'], h.get('cue')) if h.get('hidden') else Fm(h['start'])) if h.get('start') is not None else None,
                            end=num(Lm(h['end'], h.get('cue'), h.get('endBy') == '지움') if h.get('hidden') else Fm(h['end'])) if h.get('end') is not None else None)
                       for h in t0.get('highlights') or []]
    t['drawings'] = [dict(d, time=num(Lm(d['time'], d.get('cue')) if d.get('hidden') else Fm(d['time']))) if isinstance(d.get('time'), (int, float)) and 0 <= d['time'] < 1e11 else dict(d)
                     for d in t0.get('drawings') or []]
    for d in t['drawings']:   # 그림 한 장(image)의 파일은 take 폴더 기준 — 새 take 폴더에서 원래 파일을 가리키게
        if d.get('image') and d.get('file'):
            d['file'] = rel(T.dir / d['file'])
    if t0.get('textmap'):   # 답 굴리기 동안의 글 지도는 화면에 보이지 않는 때라 맞춘 take에서 뺀다(대본을 쓸 때는 말 없는 take의 글 지도로 읽는다)
        rolled = lambda x: any(c0 - EPS <= x < c1 - EPS for c0, c1, _ in r['굴림'])
        # 다만 굴리기의 마지막 멈춤 글 지도는 굴린 뒤 화면의 글 지도로 남긴다(때 = 빼는 자리 끝). 다 선 답은 맨 아래에서 굴리기 시작해 맨 아래에서 끝나
        # (lab-common answerPass — 처음 자리로 돌아오지 않는다) 그 화면이 굴린 뒤에도 그대로 선다. 빼기만 하면 답이 선 뒤 다음 멈춤까지 글 지도가 없어,
        # 그 사이 답 글을 짚는 짚기(07 wn0316)가 답이 오기 전 글 지도를 읽고 멈췄다. 처음 자리로 돌아왔으면 얹기가 짚는 칸의 화면을 견줘 멈춘다.
        last = {}
        for m in t0['textmap']:
            c = next(((c0, c1) for c0, c1, _ in r['굴림'] if c0 - EPS <= m['rec'] < c1 - EPS), None)
            if c and m.get('pass') is not None and (c not in last or m['pass'] > last[c]['pass']):
                last[c] = m
        after = [dict(m, rec=num(Fm(c[1])), file=rel(T.dir / m['file']), 굴린뒤=True) for c, m in last.items()]
        t['textmap'] = sorted([dict(m, rec=num(Fm(m['rec'])), file=rel(T.dir / m['file'])) for m in t0['textmap'] if not rolled(m['rec'])] + after, key=lambda m: m['rec'])
    res = t.get('result') or {}
    if res.get('cut') is not None:   # 꼴 1: result.cut = seg_end의 rec — 맞춘 끝은 seg_end 뒤 tail을 더 보인 때
        res['cut'] = num(r['끝']['end'])
    last = max(s['start'] + s['dur'] for s in r['말'])
    if r['끝']['end'] < last:
        raise 맞춤오류(f"take {src}: 맞춘 구간 끝 {r['끝']['end']:.0f}ms가 마지막 말 끝 {last:.0f}ms보다 앞이다")
    sub = [x for x in rows if x['kind'] == 'submit']
    if res.get('since') is not None:
        if not sub:
            raise 맞춤오류(f'take {src}: result.since(부탁 보냄)가 있는데 submit 닻이 없다')
        res['since'] = num(start + sub[-1]['out'])
    if r['결정']:
        res['waitLines'] = [i for v in r['결정'].values() for i in v]
    t['result'] = res
    t['duration'] = num(r['끝']['duration'])
    t['retimed'] = {'from': src, '어림': 어림, '단위': 단위, 'tail': r['끝']['tail'],
                    'holds': [{'rec': num(h['rec']), 'ms': num(h['ms']), 'out': [h['out_from'], h['out_to']], 'kind': h['kind'], 'cue': h['cue']} for h in holds],
                    'cuts': [{'from': num(c0), 'to': num(c1), 'ms': num(ms), 'why': w} for c0, c1, ms, w in sorted(cuts)], '기다림말': r['결정'],
                    'anchors': [{k: (num(v) if isinstance(v, float) else v) for k, v in row.items() if k not in ('why', 'target', 'hard')} for row in rows]}
    dest.mkdir(parents=True)
    (dest / 'timing.json').write_bytes(json.dumps(t, ensure_ascii=False, indent=1).encode('utf-8'))
    shutil.copy2(T.dir / 'end-state.json', dest / 'end-state.json')
    rec = {'take': src, 'out': out, '어림': 어림, '단위': 단위, '쉼줄임': 쉼줄임, '큐': [c['id'] for c in cues],
           '말': [{k: (num(v) if isinstance(v, float) else v) for k, v in s.items() if k != 'text'} for s in r['말']],
           '멈춤': len(holds), '멈춘_합_ms': num(sum(h['ms'] for h in holds)), '빼기': [{'from': num(a), 'to': num(b), 'ms': num(c), 'why': w} for a, b, c, w in sorted(cuts)],
           'duration': [t0['duration'], t['duration']], '깜빡임_되살림': sum(1 for h in holds if h['pair']), '그대로_멈춤': sum(1 for h in holds if not h['pair']),
           '끼운_프레임': sum(h['toggles'] for h in holds), '기다림말': r['결정'],
           '값': {'DIFF': DIFF, 'CUR_W': CUR_W, 'CUR_H': CUR_H, 'CUR_MIN_H': CUR_MIN_H, 'BLINK': [BLINK_EDITOR, BLINK_CODEX], 'BLINK_BACK': BLINK_BACK, 'CODEX_X': CODEX_X, 'STILL_MS': STILL_MS, **닻셈.REC},
           '닻': [{k: (num(v) if isinstance(v, float) else v) for k, v in row.items()} for row in rows],
           '멈춘_자리': [{'닻': h['닻'], 'kind': h['kind'], 'cue': h['cue'], 'rec': num(h['rec']), 'ms': num(h['ms']), '출력': [h['out_from'], h['out_to']],
                       '멈춘_프레임': T.frames[h['i']][0]['file'], '깜빡임': ({'짝': T.frames[h['pair'][0]][0]['file'], '상자': h['pair'][2], '간격': h['blink_ms'], '바꿈': h['toggles']} if h['pair'] else None),
                       **({} if h['pair'] else {'그대로_멈춤': h['why']})} for h in holds]}
    (dest / '맞춤.json').write_bytes(json.dumps(rec, ensure_ascii=False, indent=1).encode('utf-8'))
    return rec


def main(argv):
    ap = argparse.ArgumentParser(description='말 없이 찍은 take를 음성에 맞춘다(머리말).')
    ap.add_argument('take'); ap.add_argument('out')
    ap.add_argument('--큐', dest='cues', required=True, help='큐 json(여럿이면 ;로 잇는다)')
    ap.add_argument('--어림', action='store_true')
    ap.add_argument('--단위', type=float, default=100)
    A = ap.parse_args(argv)
    try:
        rec = 맞추기(A.take, A.out, [x for x in A.cues.split(';') if x], A.어림, A.단위)
    except 맞춤오류 as e:
        sys.exit(f'맞춤 멈춤: {e}')
    print(json.dumps({k: rec[k] for k in ('take', 'out', '어림', '멈춤', '멈춘_합_ms', '빼기', 'duration', '기다림말', '깜빡임_되살림', '그대로_멈춤', '끼운_프레임')}, ensure_ascii=False))
    if A.어림:
        print('어림: 말 길이를 글자 수 × 133ms로 셈한 맞춤이다 — 음성을 산 뒤 다시 맞춘다(화면 대조판용)')


if __name__ == '__main__':
    main(sys.argv[1:])
