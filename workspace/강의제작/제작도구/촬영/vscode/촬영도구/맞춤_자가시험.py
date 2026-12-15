"""맞춤 자가시험 — 닻셈.py · 맞춤.py를 녹화 없이 시험한다. 이미 말을 기다리며 찍은 take에서 녹화기가 말을 기다리던 때를 빼 「말 없이 찍은 것 같은 take」와
꼴 1 닻을 만들고(말없음), 그 녹화 때 음성으로 맞춰 원래 take와 견준다(항등). 바뀐 음성 · Codex 기다림을 빼지 않음 · 어림 · 큐 나눔과 합침 · 깨뜨린 입력도 본다.
사용(Git Bash, 이 폴더에서): PYTHONUTF8=1 <py> 맞춤_자가시험.py <결과 폴더> [take …] [--깨뜨림]     (기본 take: r1201-wv03 r1201d-wo03b r1201d-wo08e)
  실제 말 없는 녹화: PYTHONUTF8=1 <py> 맞춤_자가시험.py <결과 폴더> --실물 <말 없는 take>:<같은 구간을 말을 기다리며 찍은 take>
  시험 재료(이 PC에만 — 작업/촬영/vscode/, 06-1의 옛 큐 파일은 git 커밋 CUE_REV에서, 옛 06-2 대본의 부탁 글은 SCRIPT_REV에서): take r1201-wv03 · r1201d-wo03b · r1201d-wo08e(통합 2회차 06-1 · 06-2), 녹화 때 말시각 s1203-맞춤-말시각-녹화때/.
나오는 것: <work>/s1203-맞춤-말없음-<take>(말 없는 take) · s1203-맞춤-<단위>-<take>(맞춘 take) 등, <결과 폴더>/<take>.json(견준 숫자) · 깨뜨림.json · 요약.json.
이미 있는 출력 폴더는 지우고 다시 만든다(이 시험이 만든 s1203-맞춤-* 이름만). 말없음 만들기는 시험 전용이다 — 실제 말 없는 녹화의 닻은 녹화기(ctrl.mjs)가 남긴다.
말없음이 원래 take에서 닻을 찾는 법(녹화기가 말을 기다리던 자리 — 닻 꼴은 닻셈.py 머리말 「읽는 것」):
  큐 시작 = actions.time, 첫 조작 = actionStart(구절 at은 구간 모듈의 ctx.say · ALONG 표), 실행 = 그 take의 누름(end-state clicks — 페이지 시계를 첫 조작 실행에 맞춰 옮김),
  구절 = 모듈의 atPhrase 구절을 녹화기 셈(q.t0 + msAt(머리 − 1) + 250)으로 놓은 때, 쉼 = afterResult 뒤 화면이 마지막으로 바뀐 때, 글 조각 = 그 구절 셈 뒤 처음 이어지는
  화면 바뀜(글자 치기)의 처음 · 끝, 보냄 = result.since, 답 끝 = since + codexMs, 구간 끝 = 그림을 걷기 직전(옛 wo-common seamOut — 지금 단계조작.mjs 끝맺기) ·
  마지막 말 끝(ctrl). 구간 모듈의 글(큐 · at · 구절 · 쓰면서 말하기 표 · 늘 말)은 그 take를 찍은 판에 가장 가까운 커밋 REC_REV에서 읽는다(지금 모듈은 말 없는 녹화로 바뀌었다).
  뺄 자리: 닻 바로 앞의 「화면이 선 때」(말 기다림) — 굳은 닻 앞은 0.1초(실행은 이동 끝 뒤 0.15초)만, 큐 시작 앞은 0.8초만 남기고(녹화기의 「화면이 선 뒤 0.8초」), take 첫 말 앞은 1.9초를, 구간 끝 뒤 꼬리는 모두.
  늘 말 · 기다림 시작 같은 무른 닻은 녹화기가 기다리지 않으므로 앞 닻 바로 뒤에 둔다(화면은 그대로)."""
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys, glob
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import WORK, AUDIO, ROOT
import 닻셈, 맞춤
from 닻셈 import 말, jsround, 셈오류
from 맞춤 import Take, 맞춤오류

SEGS = 'workspace/강의제작/제작도구/촬영/vscode/촬영도구/segs/'
REC_REV = '90344063a'   # 옛 take(r1201 · r1201d — 말을 기다리며 찍음)를 찍은 구간 모듈에 가장 가까운 workspace 커밋(그 뒤 모듈은 말 없는 녹화 · 단계조작으로 바뀜)


def seg_src(name):   # 옛 take를 찍은 판의 구간 모듈 글
    r = subprocess.run(['git', '-C', str(ROOT), 'show', f'{REC_REV}:{SEGS}{name}'], capture_output=True)
    if r.returncode:
        raise SystemExit(f'{REC_REV}:{SEGS}{name}을 읽지 못했다 — {r.stderr.decode("utf-8", "replace")[:300]}')
    return r.stdout.decode('utf-8').replace(chr(13), '')
CUEFILES = {'wv': 'workspace/강의제작/제작도구/촬영/vscode/통합_02_06-1_VSCode랩시작하기_큐.json', 'wo': 'workspace/강의제작/제작도구/촬영/vscode/통합_02_06-2_온톨로지설계_큐.json'}
# 06-1은 새 단계표로 다시 찍어 큐 파일이 새 대본의 큐로 바뀐다 — 옛 take(r1201-wv03)의 큐는 그 take를 찍은 판의 큐 파일이 마지막으로 바뀐 커밋에서 꺼내 결과 폴더에 둔다
CUE_REV = {'wv': '72af8be06'}


def freeze_cues(out):
    for pre, rev in CUE_REV.items():
        r = subprocess.run(['git', '-C', str(ROOT), 'show', f'{rev}:{CUEFILES[pre]}'], capture_output=True)
        if r.returncode:
            raise SystemExit(f'{rev}:{CUEFILES[pre]}을 읽지 못했다 — {r.stderr.decode("utf-8", "replace")[:300]}')
        p = out / f'옛큐_{pre}.json'
        p.write_bytes(r.stdout)
        CUEFILES[pre] = str(p.resolve())


# 옛 take(r1201d-wo*)를 찍은 06-2 대본 — 2026-12-16 새 대본(06_2_실습_스키마짓기)으로 바꿔 끼워 산출물에서 빠졌으니 마지막 판이 있는 커밋에서 읽는다
SCRIPT_WO, SCRIPT_REV = 'workspace/강의제작/산출물/통합반/실습/02회차/대본/06_2_실습_온톨로지설계.md', '72af8be06'
MARKS_AT_REC = WORK / 's1203-맞춤-말시각-녹화때'   # 녹화 때 말시각을 떠 둔 곳(2026-12-03, 이 PC에만 — 그 뒤 wv0352 음성을 덜어 지금 말시각은 다른 판)
KEEP_CUE = 800       # 녹화기: 화면이 선 뒤 0.8초 쉬고 큐 시작
CHAIN = 120          # 글자 치기 프레임 사이(ms) — 이보다 벌어지면 치기가 끝난 것
PY = sys.executable


def W(name):
    return WORK / name


def fresh(name):
    p = W(name)
    if not name.startswith('s1203-맞춤-'):
        raise SystemExit(f'이 시험이 지우지 않는 이름: {name}')
    if p.exists():
        shutil.rmtree(p)
    return name


# ── 구간 모듈에서 녹화기가 부른 것(큐 · at · 구절 · 쉼 · 부탁 조각 · 늘 말 · 기다림 말) ──
def asks_in(rev, path):
    r = subprocess.run(['git', '-C', str(ROOT), 'show', f'{rev}:{path}'], capture_output=True)
    if r.returncode:
        raise SystemExit(f'{rev}:{path}을 읽지 못했다 — {r.stderr.decode("utf-8", "replace")[:300]}')
    t = r.stdout.decode('utf-8').replace('\r', '')
    i = t.index('\n### 부탁 글')
    out = {}
    for l in t[i + 5:].split('\n### ')[0].split('\n'):
        m = re.match(r'^([①-⑳]) (.+)$', l)
        if m:
            out[m[1]] = m[2].strip()
    return out


def cut_pairs(ask, cuts):   # lab-common cutPairs와 같은 셈
    frm, out = 0, []
    for k, x in enumerate(cuts):
        if k == len(cuts) - 1:
            out.append((x[0], ask[frm:])); break
        i = ask.index(x[1], frm); to = i + len(x[1])
        while to < len(ask) and ask[to] == ' ':
            to += 1
        out.append((x[0], ask[frm:to])); frm = to
    return out


def structure(take_t):
    seg = take_t['result']['segment']
    src = seg_src(seg + '.mjs')
    st = {'seg': seg, 'cues': {}, 'always': [], 'lines': [], 'by': 'ctrl'}
    if seg.startswith('wv'):
        for m in re.finditer(r"ctx\.say\('(\w+)', async \(\) => \{(.*?)\n \}, \{at: '([^']*)'\}\);", src, re.S):
            cid, body, at = m.groups()
            toks = sorted([(x.start(), 'phrase', x.group(1)) for x in re.finditer(r"atPhrase\(ctx, '([^']*)'\)", body)] + [(x.start(), 'pause', 2000) for x in re.finditer(r'afterResult\(ctx\)', body)])
            st['cues'][cid] = {'at': at, 'ops': [(k, v) for _, k, v in toks]}
    else:
        st['by'] = 'wo-common'   # 옛 wo-common seamOut으로 끝난 구간
        common = seg_src('wo-common.mjs')
        asks = asks_in(SCRIPT_REV, SCRIPT_WO)
        for cid in re.findall(r"W\.along\(c, ctx, '(\w+)'\)", src):
            line = re.search(rf"^ {cid}: \['([①-⑳])', \[(.*)\]\],?\s*$", common, re.M)
            no, inner = line.groups()
            cuts = [[a] + ([b] if b else []) for a, b in re.findall(r"\['([^']*)'(?:, '([^']*)')?\]", inner)]
            st['cues'][cid] = {'at': cuts[0][0], 'ops': [], 'pieces': cut_pairs(asks[no], cuts)}
        i = src.find('W.waitFor(c, ctx, since')
        if i >= 0:   # 인자 목록 둘을 괄호 깊이로 가른다: [[늘 말], …] · [기다림 말, …]
            args, k = [], i + len('W.waitFor(c, ctx, since')
            while src[k:k + 2] == ', ' and src[k + 2] == '[':
                d, j = 0, k + 2
                while True:
                    d += {'[': 1, ']': -1}.get(src[j], 0)
                    if d == 0:
                        break
                    j += 1
                args.append(src[k + 2:j + 1]); k = j + 1
            st['always'] = re.findall(r"\['(\w+)'", args[0]) if args else []
            st['lines'] = re.findall(r"'(\w+)'", args[1]) if len(args) > 1 else []
    return st


# ── 말 없는 take 만들기(시험 전용) ──
def chains(T, a, b):
    """[a, b) 안에서 화면이 바뀌는 프레임이 CHAIN 안쪽으로 이어지는 묶음들 [(처음, 끝)] — 글자 치기."""
    xs = [x for x in T.xs if a <= x < b]
    out, s = [], None
    for k, x in enumerate(xs):
        if s is None:
            s = x
        if k + 1 == len(xs) or xs[k + 1] - x > CHAIN:
            if x - s > 2 * CHAIN:
                out.append((s, x))
            s = None
    return out


def blinks(T, i, box, pad=2, back=1200):
    """i번 프레임에서 바뀐 커서 크기 상자가 되돌아가는가(깜빡임) — 앞뒤 back ms 안에 그 상자가 i와 같은 앞 프레임이나 i − 1과 같은 뒤 프레임이 있다."""
    x0, y0, x1, y1 = max(0, box[0] - pad), max(0, box[1] - pad), box[2] + pad, box[3] + pad
    same = lambda a, b: np.abs(T.img(a)[y0:y1, x0:x1].astype(np.int16) - T.img(b)[y0:y1, x0:x1]).max() <= 맞춤.DIFF
    for k in range(i - 2, -1, -1):
        if T.xs[k] < T.xs[i] - back:
            break
        if same(i, k):
            return True
    for k in range(i + 1, len(T.frames)):
        if T.xs[k] > T.xs[i] + back:
            break
        if same(k, i - 1):
            return True
    return False


def voices_at_rec(t):
    """녹화 때 음성(actions의 글 · 길이)과 그때의 말시각."""
    out = {}
    for a in t['actions']:
        mf = MARKS_AT_REC / (a['id'] + '.json')   # 녹화 때 말시각(그 뒤 음성을 고친 큐는 지금 말시각이 다르다 — 떠 둔 것)
        m = json.loads(mf.read_text(encoding='utf-8')) if mf.is_file() else None
        marks = m['marks'] if m and m['text'] == a['text'] and m['duration_ms'] == a['duration'] else None
        out[a['id']] = 말(a['id'], a['text'], a['duration'], marks)
    return out


def silent_like(take, out_name, form='R'):
    T = Take(take)
    t = T.t
    st = structure(t)
    V = voices_at_rec(t)
    acts = {a['id']: a for a in t['actions']}
    S0 = t['start']
    anchors = []   # (rec 원래 시계, dict)
    add = lambda rec, **kw: anchors.append((rec, kw))
    # 누름: 페이지 시계 → take 시계(첫 조작 실행에 맞춤)
    clicks = json.loads((T.dir / 'end-state.json').read_text(encoding='utf-8'))['clicks']
    first_cm = next(a['commit'] for a in t['actions'] if a.get('commit') is not None)
    best = None   # 첫 조작 실행이 어느 누름인지 — 그 누름에 맞춘 시계에서 take 안의 누름이 모두 화살표 이동 끝 뒤에 오는 것
    for c in clicks:
        o = c['time'] - first_cm
        inside = [d['time'] - o for d in clicks if -5 <= d['time'] - o <= t['duration']]
        ok = sum(1 for x in inside if any(m['end'] - 5 <= x <= m['end'] + 6000 for m in t['motions']))
        if best is None or (ok, -len(inside)) > best[1]:
            best = (o, (ok, -len(inside)))
    off = best[0]
    click_ms = sorted(d['time'] - off for d in clicks if 0 <= d['time'] - off <= t['duration'])
    seg01 = 닻셈.cue_key(t['actions'][0]['id'])[1] == '01'
    first = True
    for a in t['actions']:
        cid = a['id']
        if cid in st['lines']:
            continue
        if cid in st['always']:
            if form == '옛':      # 옛 녹화기: 앞 말 끝 + 1.3초, 그 뒤 쉼 없이(gap 0)
                add(a['time'], kind='cue_start', cue=cid, gap=0, after_speech=1300, _soft=True)
            else:                 # 꼴 1(R): speechEnd → 닻 speech_end → ctx.say(gap 1300)
                add(a['time'] - 0.5, kind='speech_end', _soft=True)
                add(a['time'], kind='cue_start', cue=cid, gap=1300, _soft=True)
            continue
        kw = {'kind': 'cue_start', 'cue': cid, 'gap': 1300}
        if first and not seg01:
            kw['lead'] = 1900
        first = False
        add(a['time'], **kw)
        if a.get('actionStart') is None:
            continue
        spec = st['cues'][cid]
        v = V[cid]
        add(a['actionStart'], kind='first_op', cue=cid, at=spec['at'])
        i0 = v.text.find(spec['at'])
        frac = v.ms_at(i0) / v.dur if v.marks else max(0, (i0 - 1) / len(v.text))
        qt0 = a['actionStart'] - jsround(v.dur * frac) - 250
        frm = i0
        cfrac = v.ms_at(i0 + len(spec['at'])) / v.dur if v.marks else (i0 + len(spec['at'])) / len(v.text)
        ctargets = [(a['actionStart'], a['time'] + jsround(v.dur * cfrac) - 250)]   # (그 조작이 시작한 때, 실행 시각) — 누름이 실행 시각에 맞아 기다렸는지 가른다
        for kind, val in spec['ops']:
            if kind == 'phrase':
                i = v.text.find(val, frm); frm = i + len(val)
                rec = qt0 + jsround(v.ms_at(max(0, i - 1))) + 250
                m = next((m for m in t['motions'] if m['start'] < rec < m['end']), None)
                waited = m is None
                if m:   # 앞 조작이 구절 시각을 넘겨 끝났다 — atPhrase는 그 조작이 끝난 때 바로 돌아온다(기다림이 아니다 — 빼지 않는다)
                    rec = m['end'] + 1
                    h = next((h for h in t['highlights'] if m['end'] <= h['start'] <= m['end'] + 60), None)
                    rec = h['start'] + 1 if h else rec
                add(rec, kind='phrase', cue=cid, phrase=val, **({} if waited else {'_nocut': True}))
                ctargets.append((rec, qt0 + jsround(v.ms_at(i + len(val))) - 250))
            else:
                add(None, kind='settled', rest=val, _after=anchors[-1][0], _cue_end=a['actionEnd'])
        if spec.get('pieces'):
            prev_end = a['commit'] + 250
            for n, (ph, piece) in enumerate(spec['pieces']):
                i = v.text.find(ph, frm); frm = i + len(ph)
                tgt = qt0 + jsround(v.ms_at(max(0, i - 1))) + 250
                ch = next(iter(chains(T, max(tgt, prev_end) - 30, a['actionEnd'])), None)
                if ch is None:
                    raise SystemExit(f'{take} {cid}: 글 조각 {n + 1}의 치기를 화면에서 찾지 못함')
                add(ch[0] - 1, kind='phrase', cue=cid, phrase=ph, **({'_nocut': True} if ch[0] - tgt > 60 else {}))
                add(ch[0], kind='piece', cue=cid, phrase=ph, n=n + 1, text=piece, rec_end=ch[1])
                prev_end = ch[1]
            sent = t['result']['since'] - S0
            add(sent - 1, kind='commit', cue=cid, commit_char=len(v.text), lead=250)
            add(sent, kind='submit', cue=cid)
        else:
            used = set()
            for cm in click_ms:
                if a['actionStart'] <= cm <= a['actionEnd']:
                    st0, tgt = max((x for x in ctargets if x[0] <= cm), key=lambda x: x[0])
                    gated = abs(cm - tgt) <= 60 and st0 not in used
                    used.add(st0)
                    add(cm - 1, kind='commit', cue=cid, **({} if gated else {'_nocut': True}))
    fixed = []
    for n, (rec, kw) in enumerate(anchors):   # 쉼(afterResult): 앞 조작 뒤 다음 닻 앞의 마지막 화면 바뀜
        if rec is None:
            prev = kw.pop('_after'); end = kw.pop('_cue_end')
            nxt = min([r for r, k in anchors if r is not None and r > prev + 0.5 and k['kind'] == 'phrase' and k.get('cue') == anchors[n - 1][1].get('cue')] + [end])
            ch = [x for k2, x in enumerate(T.xs) if prev < x < nxt and k2 and T.change(k2 - 1, k2)[0] == '바뀜']
            rec = ch[-1] + 1 if ch else prev + 1
        fixed.append((rec, kw))
    anchors = sorted(fixed, key=lambda x: x[0])
    res = t['result']
    if res.get('since') is not None:
        ans = res['since'] - S0 + res['codexMs']
        anchors.append((ans - 1, {'kind': 'wait_start', 'lines': st['lines'], 'since': res['since'] - S0, '_soft': True}))
        anchors.append((ans, {'kind': 'answer_done', 'since': res['since'] - S0, 'ms': res['codexMs']}))
    changes, base = [], 0   # 화면 바뀜 — 앞 프레임과, 그리고 서 있던 동안의 첫 프레임과 견준다(한 걸음이 문턱 아래인 서서히 바뀜 — 강조가 옅게 칠해짐). 커서 크기라도 되돌지 않으면 바뀜
    for k in range(1, len(T.frames)):
        kind, box = T.change(k - 1, k)
        hit = kind == '바뀜' or (kind == '커서' and not blinks(T, k, box))
        if not hit and kind in ('같음', '커서'):
            kb, bb = T.change(base, k)
            hit = kb == '바뀜'
        if hit:
            changes.append(T.xs[k]); base = k
    def settled_after(x, quiet=150):   # 녹화기의 settle: x 뒤 화면이 quiet ms 동안 바뀌지 않은 첫 때
        cur = x
        for c in changes:
            if c <= cur:
                continue
            if c - cur > quiet:
                break
            cur = c
        return cur + quiet
    end_cut = None
    if st['by'] == 'wo-common':   # 옛 wo-common seamOut: speechEnd → (말 끝까지 · 꼬리 0.4초) → 걷기(result.cut + 40). 말 없는 녹화는 자지 않고 걷는다 — result.cut = seg_end의 rec
        clear = res['cut'] + 40
        sfv = max(a['time'] + a['duration'] for a in t['actions'])
        if clear - 400 > sfv + 5:   # 말이 먼저 끝났으면 옛 seamOut을 부른 때 = 걷기 − 꼬리(옛 녹화기가 답 끝을 1초마다 보느라 늦게 부른 때까지 그대로)
            call = clear - 401
        else:
            call = min(settled_after(max([ans if res.get('since') is not None else 0] + [a['actionEnd'] for a in t['actions'] if a.get('actionEnd')])), clear - 401)
        anchors.append((call, {'kind': 'speech_end'}))
        anchors.append((call + 1, {'kind': 'seg_end', 'tail': 400, 'always': True}))
        end_cut = (call + 2, clear - 1)
    else:                       # ctrl.mjs: 모듈 끝 → (말 끝까지) → 강조 지움 → (꼬리 0.4초). 말 없는 녹화: 화면이 서면 speech_end → 걷기 → seg_end
        ends = [h['end'] for h in t['highlights'] if h.get('endBy') == '구간 끝']
        clear = min(ends) if ends else max(a['time'] + a['duration'] for a in t['actions'])
        m_end = max(a['actionEnd'] for a in t['actions'] if a.get('actionEnd'))
        call = min(settled_after(m_end, 맞춤.STILL_MS + 1), clear - 3)
        anchors.append((call, {'kind': 'speech_end'}))
        anchors.append((clear + 1, {'kind': 'seg_end', 'tail': 400, 'always': False}))
        end_cut = (call + 1, clear - 1)
    anchors.sort(key=lambda x: x[0])
    # 무른 닻(늘 말 · 기다림 시작)은 녹화기가 기다리지 않으므로 앞 닻(과 앞 조작 끝) 바로 뒤에 — 화면은 그대로
    soft_after = []
    for rec, kw in anchors:
        if kw.get('_soft'):
            prev = soft_after[-1][0] if soft_after else 0
            done = [a['actionEnd'] for a in t['actions'] if a.get('actionEnd') is not None and a['time'] <= prev]
            rec = max([prev] + done) + 3
        soft_after.append((rec, kw))
    anchors = soft_after
    soft_moved = {id(kw) for rec, kw in anchors if kw.pop('_soft', False)}
    # 뺄 자리: 화면이 선 때가 닻에서 끝나면
    ev = sorted(set(changes + [m['start'] for m in t['motions']] + [m['end'] for m in t['motions']]
                    + [h['start'] for h in t['highlights'] if h.get('start') is not None] + [h['end'] for h in t['highlights'] if h.get('end') is not None]
                    + [d['time'] for d in t['drawings'] if 0 <= d['time'] < 1e11] + [r for r, _ in anchors] + [a['actionEnd'] for a in t['actions'] if a.get('actionEnd')]))
    cuts = []
    gate = {}
    for n, (rec, kw) in enumerate(anchors):
        if kw.pop('_nocut', False) or id(kw) in soft_moved or kw['kind'] in ('answer_done', 'seg_end', 'speech_end'):
            continue
        keep = KEEP_CUE if kw['kind'] == 'cue_start' or (n and anchors[n - 1][1]['kind'] == 'settled') else 맞춤.STILL_MS   # 굳은 닻 앞은 0.1초 서 있게
        if kw.get('lead'):
            keep = None
        if kw['kind'] == 'commit':
            keep = 150             # gate: 이동 끝 + 150ms(꼴 1은 0.4초 — 그대로 둔다)
        gate[rec] = keep
    for rec, keep in gate.items():
        prev = max([e for e in ev if e < rec - 0.5], default=0.0)
        span = rec - prev
        if keep is None:
            keep = max(0.0, span - 1900)
        if span > keep + 1:
            cuts.append((prev + keep, rec))
    if end_cut and end_cut[1] - end_cut[0] > 1:
        cuts.append(end_cut)
    if st['by'] == 'ctrl':   # 꼬리: 구간 끝 그림 걷기 뒤 0.4초(녹화기가 자던 것)
        end_draw = max([h['end'] for h in t['highlights'] if h.get('end') is not None] + [0])
        if t['duration'] - end_draw > 1:
            cuts.append((end_draw + 2, t['duration']))
    cuts.sort()
    merged = []
    for c in cuts:
        if merged and c[0] <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], c[1]))
        else:
            merged.append(c)
    cuts = merged
    gone = lambda x: sum(min(max(x - a, 0), b - a) for a, b in cuts)
    mp = lambda x: x - gone(x)
    dest = W(out_name)
    dest.mkdir(parents=True)
    rel = lambda p: Path(os.path.relpath(p, dest)).as_posix()
    frames = []
    for k, (f, x, path) in enumerate(T.frames):
        c = next(((a, b) for a, b in cuts if a <= x < b), None)
        if c:
            nxt = T.xs[k + 1] if k + 1 < len(T.frames) else math.inf
            if nxt < c[1]:
                continue
            x = c[1]
        y = mp(x) if x >= 0 else x
        frames.append(dict(f, file=rel(path), sourceTimestamp=(S0 + y) / 1000))
    nt = json.loads(json.dumps(t))
    nt['frames'] = frames
    nt['silent'] = True
    nt['anchors'] = [dict(kw, rec=round(mp(rec), 3), **({'rec_end': round(mp(kw['rec_end']), 3)} if 'rec_end' in kw else {})) for rec, kw in anchors]
    nt['actions'] = []
    for a in t['actions']:
        if a['id'] in st['lines']:
            continue
        b = {'id': a['id'], 'text': a['text'], 'time': round(mp(a['time']), 3), 'duration': 0}
        for k in ('actionStart', 'commit', 'actionEnd'):
            if a.get(k) is not None:
                b[k] = round(mp(a[k]), 3)
        nt['actions'].append(b)
    nt['motions'] = [dict(m, start=round(mp(m['start']), 3), end=round(mp(m['end']), 3)) for m in t['motions']]
    nt['highlights'] = [dict(h, start=round(mp(h['start']), 3), end=round(mp(h['end']), 3) if h.get('end') is not None else None) for h in t['highlights']]
    nt['drawings'] = [dict(d, time=round(mp(d['time']), 3)) if 0 <= d['time'] < 1e11 else d for d in t['drawings']]
    r = nt['result']
    if r.get('cut') is not None:   # 꼴 1: result.cut = seg_end의 rec
        r['cut'] = next(round(mp(rec), 3) for rec, kw in anchors if kw['kind'] == 'seg_end')
    if r.get('since') is not None:
        r['since'] = S0 + round(mp(r['since'] - S0), 3)
    nt['duration'] = round(mp(t['duration']), 3)
    (dest / 'timing.json').write_bytes(json.dumps(nt, ensure_ascii=False, indent=1).encode('utf-8'))
    shutil.copy2(T.dir / 'end-state.json', dest / 'end-state.json')
    truth = [(round(mp(rec), 3), rec, kw) for rec, kw in anchors]   # (말없음 rec, 원래 시각, 닻)
    return {'take': take, 'out': out_name, 'cuts': len(cuts), 'cut_ms': round(sum(b - a for a, b in cuts)), 'duration': [t['duration'], nt['duration']],
            'anchors': len(anchors), 'truth': truth, 'voices': V, 'structure': {k: v for k, v in st.items() if k != 'cues'}, 'click_offset': off}


# ── 견주기 ──
def shown(T, ms):
    k = max(T.before(ms + 0.01), 0)
    return k


def compare(orig, fit, truth=None, step=1000 / 30, frames=True):
    O, F = Take(orig), Take(fit)
    to, tf = O.t, F.t
    d = {}
    def diffs(name, a, b):
        x = [abs(p - q) for p, q in zip(a, b) if p is not None and q is not None]
        miss = sum(1 for p, q in zip(a, b) if (p is None) != (q is None)) + abs(len(a) - len(b))
        d[name] = {'n': len(a), 'max_ms': round(max(x), 3) if x else 0, 'over_1ms': sum(1 for v in x if v > 1), 'missing': miss}
    ao = {a['id']: a for a in to['actions']}
    af = {a['id']: a for a in tf['actions']}
    d['cues'] = {'orig': [a['id'] for a in to['actions']], 'fit': [a['id'] for a in tf['actions']]}
    for k in ('time', 'duration', 'actionStart', 'commit', 'actionEnd'):
        diffs('actions.' + k, [ao[i].get(k) for i in ao], [af.get(i, {}).get(k) for i in ao])
    diffs('motions.start', [m['start'] for m in to['motions']], [m['start'] for m in tf['motions']])
    diffs('motions.end', [m['end'] for m in to['motions']], [m['end'] for m in tf['motions']])
    diffs('highlights.start', [h['start'] for h in to['highlights']], [h['start'] for h in tf['highlights']])
    diffs('highlights.end', [h['end'] for h in to['highlights']], [h['end'] for h in tf['highlights']])
    diffs('drawings', [x['time'] for x in to['drawings'] if 0 <= x['time'] < 1e11], [x['time'] for x in tf['drawings'] if 0 <= x['time'] < 1e11])
    ro, rf = to['result'], tf['result']
    diffs('result', [ro.get('cut'), ro.get('since')], [rf.get('cut'), rf.get('since')])
    diffs('duration', [to['duration']], [tf['duration']])
    worst = sorted([(abs((af[i].get(k) or 0) - (ao[i].get(k) or 0)), i, k) for i in ao if i in af for k in ('time', 'actionStart', 'commit', 'actionEnd') if ao[i].get(k) is not None and af[i].get(k) is not None], reverse=True)[:5]
    d['큰_차'] = [{'큐': i, '칸': k, 'ms': round(v, 1)} for v, i, k in worst]
    if truth is not None:
        rows = tf['retimed']['anchors']
        outs = []
        for (srec, orec, kw), row in zip(sorted(truth, key=lambda x: x[0]), [r for r in rows if r['kind'] != 'op_end']):
            outs.append((row['kind'], row.get('cue'), orec, row['out']))
        x = [o - r for _, _, r, o in outs]
        d['닻'] = {'n': len(outs), 'max_ms': round(max(map(abs, x)), 3) if x else 0, 'over_1ms': sum(1 for v in x if abs(v) > 1),
                  '큰_차': [{'kind': k, 'cue': c, '원래': round(r, 1), '맞춤': round(o, 1), '차': round(o - r, 1)} for k, c, r, o in sorted(outs, key=lambda z: -abs(z[3] - z[2]))[:6]]}
    if not frames:
        return d
    end = min(to['duration'], tf['duration'])
    cnt = {'같은_파일': 0, '같은_바이트': 0, '커서만': 0, '다름': 0}
    first_diff = []
    n = int(end // step)
    for k in range(n):
        ms = k * step
        i, j = shown(O, ms), shown(F, ms)
        a, b = O.frames[i][2], F.frames[j][2]
        if a == b:
            cnt['같은_파일'] += 1; continue
        if a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes():
            cnt['같은_바이트'] += 1; continue
        dd = np.abs(O.img(i).astype(np.int16) - F.img(j)).max(axis=2) > 맞춤.DIFF
        if not dd.any():
            cnt['같은_바이트'] += 1; continue
        ys, xs = np.flatnonzero(dd.any(axis=1)), np.flatnonzero(dd.any(axis=0))
        box = (int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1)
        if box[2] - box[0] <= 맞춤.CUR_W and box[3] - box[1] <= 맞춤.CUR_H:
            cnt['커서만'] += 1
        else:
            cnt['다름'] += 1
            if len(first_diff) < 8:
                first_diff.append({'ms': round(ms), '원래': O.frames[i][0]['file'], '맞춤': F.frames[j][2].name, '상자': box})
    d['프레임_1/30초'] = cnt
    d['다른_프레임_보기'] = first_diff
    return d


def fit_take(silent, out, cuefile, voices=None, 단위=100, 어림=False, cues=None, 줄임=True):
    """맞춤.맞추기와 같되 음성 · 큐를 직접 줄 수 있다(녹화 때 음성으로 항등 시험)."""
    if voices is None and cues is None:
        return 맞춤.맞추기(silent, out, [cuefile], 어림, 단위, 줄임)
    orig_read, orig_seg = 닻셈.음성_읽기, 맞춤.segment_cues
    try:
        if voices is not None:
            맞춤.닻셈.음성_읽기 = lambda *a, **k: voices
        if cues is not None:
            맞춤.segment_cues = lambda files, seg: cues
        return 맞춤.맞추기(silent, out, [cuefile], 어림, 단위, 줄임)
    finally:
        맞춤.닻셈.음성_읽기, 맞춤.segment_cues = orig_read, orig_seg


def cues_of(take_t, cuefile):
    seg = take_t['result']['segment'] + '.mjs'
    return [{'id': c['id'], 'text': c['text']} for c in json.loads((ROOT / cuefile).read_text(encoding='utf-8'))['cues'] if c['segment'] == seg]


KEEP_WHYS = {'쉼 줄임', '답 굴리기'}   # 맞춤이 빼도 되는 것 — 녹화 도구가 만든 자리뿐이다(영상_실습 V-14: AI · 도구의 답을 기다린 시간은 빼지 않는다)


def 기다림_판정(whys, gap_ms, codex_ms):
    """맞춘 take가 Codex 기다림을 빼지 않았나 — 빼기 까닭이 녹화 도구 흔적뿐이고, 보냄 → 답 끝이 녹화의 답 시간보다 짧지 않아야 한다(단위 0.1초 내림만 봐준다).
    어긋나면 SystemExit — 기본 시험(main)과 깨뜨린 입력(broken)이 같이 쓴다."""
    bad = []
    other = sorted(set(whys) - KEEP_WHYS)
    if other:
        bad.append(f'녹화 도구 흔적이 아닌 빼기 {other}')
    if gap_ms < codex_ms - 100:
        bad.append(f'보냄 → 답 끝 {gap_ms:.0f}ms가 녹화의 답 시간 {codex_ms:.0f}ms보다 짧다 — 기다림을 뺐다')
    if bad:
        raise SystemExit('기다림 판정: ' + ' · '.join(bad))


def expect_fail(name, fn, want):
    try:
        fn()
    except (셈오류, 맞춤오류, SystemExit) as e:
        msg = str(e)
        return {'입력': name, '멈춤': True, '글': msg[:400], '바라는_말': want, '맞음': want in msg}
    return {'입력': name, '멈춤': False, '글': '', '바라는_말': want, '맞음': False}


def real_take(silent, orig, OUT):
    """실제 말 없는 녹화(녹화기 ctrl.mjs가 남긴 닻)를 지금 음성으로 맞춰, 같은 구간을 말을 기다리며 찍은 원래 take와 견준다.
    원래 take의 시각은 낸 편의 빼기(합성/<편>/CUTS.json의 그 take 줄 — 덜어 낸 문장)로 옮겨 지금 음성과 같은 시계로 본다."""
    pre = 'wv' if '-wv' in orig else 'wo'
    name = fresh(f's1203-맞춤-실물-{silent}')
    rec = 맞춤.맞추기(silent, name, [CUEFILES[pre]], False, 100, 10000)
    O, Fi = Take(orig).t, Take(name).t
    cuts = [c for f in sorted((HERE.parent / '합성').glob('*/CUTS.json')) for c in json.loads(f.read_text(encoding='utf-8')) if c['segment'] == orig]
    mp = lambda x: None if x is None else x - sum(min(max(x - c['from'], 0), c['to'] - c['from']) for c in cuts)
    rows, d = [], {}
    fa = {a['id']: a for a in Fi['actions']}
    for a in O['actions']:
        b = fa.get(a['id'])
        if b is None:
            rows.append({'큐': a['id'], '맞춤에_없음': True}); continue
        for k, x, y in (('말 시작', a['time'], b['time']), ('말 끝', a['time'] + a['duration'], b['time'] + b['duration']),
                        ('첫 조작', a.get('actionStart'), b.get('actionStart')), ('조작 끝', a.get('actionEnd'), b.get('actionEnd'))):
            if x is None or y is None:
                continue
            x = mp(x)
            rows.append({'큐': a['id'], '칸': k, '원래(낸 시계)': round(x), '맞춤': round(y), '차': round(y - x)})
    def pairs(name, xs, ys):
        n = min(len(xs), len(ys))
        v = [round(ys[i] - mp(xs[i])) for i in range(n) if xs[i] is not None and ys[i] is not None]
        d[name] = {'원래_수': len(xs), '맞춤_수': len(ys), '차_가장큼': max(v, key=abs) if v else None, '차_가운데': sorted(v)[len(v) // 2] if v else None, '1초_넘음': sum(1 for x in v if abs(x) > 1000), '차_목록': v}
    pairs('화살표 이동 시작', [m['start'] for m in O['motions']], [m['start'] for m in Fi['motions']])
    pairs('강조 시작', [h['start'] for h in O['highlights']], [h['start'] for h in Fi['highlights']])
    pairs('강조 끝', [h['end'] for h in O['highlights']], [h['end'] for h in Fi['highlights']])
    pairs('그림 · 글상자', [x['time'] for x in O['drawings'] if 0 <= x['time'] < 1e11], [x['time'] for x in Fi['drawings'] if 0 <= x['time'] < 1e11])
    res = {'말 없는 take': silent, '원래 take': orig, '원래에 준 빼기': [{k: c[k] for k in ('from', 'to', 'why')} for c in cuts], '맞춘 take': name,
           '맞춤': {k: rec[k] for k in ('멈춤', '멈춘_합_ms', 'duration', '깜빡임_되살림', '그대로_멈춤', '끼운_프레임')}, '원래_길이(낸 시계)': mp(O['duration']),
           '큐': rows, '기록': d}
    (OUT / f'실물_{silent}.json').write_bytes(json.dumps(res, ensure_ascii=False, indent=1).encode('utf-8'))
    print(json.dumps({k: v for k, v in res.items() if k not in ('기록',)}, ensure_ascii=False)[:3000])
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != '차_목록'} for k, v in d.items()}, ensure_ascii=False))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('takes', nargs='*')
    ap.add_argument('--깨뜨림', action='store_true', help='r1201-wv03을 take에 주지 않아도 깨뜨린 입력 · 어림 · 나눔 · 합침 · 답 굴리기를 본다(앞 판의 말없음 take를 쓴다)')
    ap.add_argument('--굴림', action='store_true', help='답 굴리기 시험만(앞 판의 말없음 r1201d-wo03b를 쓴다)')
    ap.add_argument('--실물', help='<말 없는 take>:<원래 take> — 실제 말 없는 녹화를 지금 음성으로 맞춰 원래 take와 견준다(이것만 한다)')
    A = ap.parse_args(argv)
    OUT = Path(A.out); OUT.mkdir(parents=True, exist_ok=True)
    freeze_cues(OUT)
    if A.실물:
        real_take(*A.실물.split(':'), OUT)
        return
    if A.굴림:
        pass_test(OUT)
        return
    takes = A.takes or ['r1201-wv03', 'r1201d-wo03b', 'r1201d-wo08e']
    summary = {}
    for take in takes:
        pre = 'wv' if '-wv' in take else 'wo'
        sl = silent_like(take, fresh(f's1203-맞춤-말없음-{take}'))
        V, truth = sl.pop('voices'), sl.pop('truth')
        t_src = Take(take).t
        cues = cues_of(t_src, CUEFILES[pre])
        rec_cues = [c for c in cues]
        for c in rec_cues:   # 녹화 때 글(그 뒤 바뀐 음성은 바뀐 음성 시험에서)
            if c['id'] in V:
                c['text'] = V[c['id']].text
        res = {'말없음': sl}
        keys = ('멈춤', '멈춘_합_ms', 'duration', '기다림말', '깜빡임_되살림', '그대로_멈춤', '끼운_프레임')
        for unit in (0, 100):   # 항등: 단위 0(셈 그대로)은 프레임까지, 단위 100은 시각만(0.1초 올림 때문에 생기는 차)
            name = fresh(f's1203-맞춤-{unit}-{take}')
            rec = fit_take(sl['out'], name, CUEFILES[pre], voices=V, 단위=unit, cues=rec_cues, 줄임=False)
            res[f'단위{unit}'] = {'맞춤': {k: rec[k] for k in keys}, '견줌': compare(take, name, truth, frames=unit == 0)}
        if structure(t_src)['always']:   # 늘 말: 옛 녹화기 셈(gap 0 · 앞 말 끝 + 1.3초)으로도 — 녹화기(꼴: gap 1300)와의 차가 녹화기 규칙이 바뀐 몫
            so = silent_like(take, fresh(f's1203-맞춤-말없음옛-{take}'), form='옛')
            so.pop('voices'); tr2 = so.pop('truth')
            name = fresh(f's1203-맞춤-옛-{take}')
            rec = fit_take(so['out'], name, CUEFILES[pre], voices=V, 단위=0, cues=rec_cues, 줄임=False)
            res['옛늘말_단위0'] = {'맞춤': {k: rec[k] for k in keys}, '견줌': compare(take, name, tr2, frames=False)}
        if take == 'r1201-wv03':   # 바뀐 음성: wv0351을 3초 길게(말시각도 같은 비율로) — 그 큐 뒤가 3초 밀리고 멈춤이 는다
            V2 = dict(V); v = V['wv0351']
            V2['wv0351'] = 말(v.id, v.text, v.dur + 3000, [[i, round(ms * (v.dur + 3000) / v.dur)] for i, ms in v.marks], False)
            name = fresh(f's1203-맞춤-긴음성-{take}')
            rec = fit_take(sl['out'], name, CUEFILES[pre], voices=V2, 단위=100, cues=rec_cues, 줄임=False)
            base = json.loads((W(f's1203-맞춤-100-{take}') / '맞춤.json').read_text(encoding='utf-8'))
            end0 = next(s['start'] + s['dur'] for s in base['말'] if s['id'] == 'wv0351')
            sh = [round(b['out'] - a['out']) for a, b in zip(base['닻'], rec['닻']) if a['out'] >= end0]
            res['긴음성'] = {'wv0351_길이': [v.dur, v.dur + 3000], '멈춘_합_ms': [base['멈춘_합_ms'], rec['멈춘_합_ms']], 'duration': [base['duration'][1], rec['duration'][1]],
                           '말_시작(전 → 뒤)': [(a['id'], round(a['start']), round(b['start'])) for a, b in zip(base['말'], rec['말'])],
                           '그 큐 말 끝 뒤 닻의 밀림(ms: 개수)': {str(x): sh.count(x) for x in sorted(set(sh))}}
        if t_src['result'].get('since') is not None:   # Codex 기다림은 빼지 않는다(영상_실습 V-14) — 쉼 줄임을 켠 기본 맞춤에서도 빼기는 녹화 도구가 만든 둘뿐이고, 답은 보낸 뒤 녹화대로 선다
            name = fresh(f's1203-맞춤-기다림-{take}')
            rec = fit_take(sl['out'], name, CUEFILES[pre], voices=V, 단위=100, cues=rec_cues)
            ft = Take(name).t
            whys = sorted({c['why'] for c in ft['retimed']['cuts']})
            sub = next(a for a in rec['닻'] if a['kind'] == 'submit'); ad = next(a for a in rec['닻'] if a['kind'] == 'answer_done')
            res['기다림그대로'] = {'빼기 까닭': whys, '보냄 → 답 끝(맞춤 ms, 녹화 codexMs)': [round(ad['out'] - sub['out']), t_src['result']['codexMs']], 'duration': rec['duration']}
            기다림_판정(whys, ad['out'] - sub['out'], t_src['result']['codexMs'])   # 어긋나면 여기서 멈춘다
        (OUT / f'{take}.json').write_bytes(json.dumps(res, ensure_ascii=False, indent=1).encode('utf-8'))
        summary[take] = {k: (v['견줌'] if k.startswith('단위') else v) for k, v in res.items() if k != '말없음'}
        print(take, json.dumps({k: (v['견줌'].get('닻'), v['견줌'].get('프레임_1/30초')) if isinstance(v, dict) and '견줌' in v else v for k, v in res.items() if k != '말없음'}, ensure_ascii=False)[:1500], flush=True)
    (OUT / '요약.json').write_bytes(json.dumps(summary, ensure_ascii=False, indent=1).encode('utf-8'))
    if 'r1201-wv03' in takes or A.깨뜨림:
        broken(OUT)


def broken(OUT):
    """깨뜨린 입력 · 어림 · 큐 나눔과 합침 — 말없음 take s1203-맞춤-말없음-r1201-wv03 위에서."""
    take, src = 'r1201-wv03', 's1203-맞춤-말없음-r1201-wv03'
    if not W(src).exists():
        raise SystemExit(f'깨뜨림 시험의 바탕 {W(src)}이 없다 — r1201-wv03을 take로 주어 먼저 만든다')
    t = Take(src).t
    V = voices_at_rec(Take(take).t)
    cues = [{'id': a['id'], 'text': V[a['id']].text} for a in Take(take).t['actions']]
    cf = CUEFILES['wv']
    rows = []
    # 기다림 판정이 기다림을 뺀 맞춤을 잡는가 — 옛 맞춤처럼 「기다림」 빼기가 있거나, 답이 녹화보다 일찍 서면(50초 답을 14초로 줄임) 멈춰야 한다
    rows.append(expect_fail('기다림빼기_까닭', lambda: 기다림_판정(['기다림', '쉼 줄임'], 50000, 50000), '녹화 도구 흔적이 아닌 빼기'))
    rows.append(expect_fail('기다림빼기_길이', lambda: 기다림_판정(['쉼 줄임', '답 굴리기'], 14000, 50000), '기다림을 뺐다'))
    print(rows[-2], rows[-1], flush=True)

    def variant(tag, edit):   # timing을 고친 말없음 take 사본(프레임은 원래 파일)
        name = fresh(f's1203-맞춤-깨짐-{tag}')
        d = W(name); d.mkdir()
        tt = json.loads(json.dumps(t))
        edit(tt)
        for f in tt['frames']:
            f['file'] = Path(os.path.relpath((W(src) / f['file']).resolve(), d)).as_posix()
        (d / 'timing.json').write_bytes(json.dumps(tt, ensure_ascii=False).encode('utf-8'))
        shutil.copy2(W(src) / 'end-state.json', d / 'end-state.json')
        return name

    def run(tag, name, want, **kw):
        out = fresh(f's1203-맞춤-깨짐결과-{tag}')
        args = {'voices': V, 'cues': cues}
        args.update(kw)
        r = expect_fail(tag, lambda: fit_take(name, out, cf, **args), want)
        r['출력_폴더_만듦'] = W(out).exists()
        rows.append(r); print(json.dumps(r, ensure_ascii=False)[:400], flush=True)

    def rev(tt):
        a = tt['anchors']; a[5], a[6] = a[6], a[5]
    run('닻차례', variant('닻차례', rev), '녹화 차례대로')
    run('큐없음', src, '큐', cues=[c for c in cues if c['id'] != 'wv0352'])
    run('조작바뀜', src, '다시 찍어야 함', cues=[dict(c, text=c['text'].replace('그 가운데 ui와 utils는', '그 안의 화면 코드는')) for c in cues],
        voices={k: (말(v.id, v.text.replace('그 가운데 ui와 utils는', '그 안의 화면 코드는'), v.dur, None) if k == 'wv0352' else v) for k, v in V.items()})
    now = cues_of(Take(take).t, cf)   # 지금 큐 파일 글(지금 음성과 같은 판)
    run('음성없음', src, '음성 기록이 없다', voices=None, cues=[dict(c, id='wv0399') if c['id'] == 'wv0353' else c for c in now])
    rows.append(marks_missing(now)); print(rows[-1], flush=True)
    run('말없는take아님', take, 'silent: true')
    def no_gap(tt):
        next(a for a in tt['anchors'] if a['kind'] == 'cue_start').pop('gap')
    run('gap없음', variant('gap없음', no_gap), 'gap')
    run('구간끝없음', variant('구간끝없음', lambda tt: tt.__setitem__('anchors', [a for a in tt['anchors'] if a['kind'] != 'seg_end'])), 'seg_end')
    def into_motion(tt):
        m = tt['motions'][4]; ph = next(a for a in tt['anchors'] if a['kind'] == 'phrase' and a['rec'] > m['end'])
        ph['rec'] = (m['start'] + m['end']) / 2
        tt['anchors'].sort(key=lambda a: a['rec'])
    run('이동중멈춤', variant('이동중멈춤', into_motion), '화살표가 움직이는 중')
    exist = fresh('s1203-맞춤-깨짐결과-출력있음'); W(exist).mkdir()
    rows.append(expect_fail('출력있음', lambda: fit_take(src, exist, cf, voices=V, cues=cues), '이미 있다')); print(rows[-1], flush=True)
    so = 's1203-맞춤-말없음-r1201d-wo08e'   # 쓰면서 말하기의 글이 말보다 길다: wo0859 음성을 15%로
    if W(so).exists():
        Vo = voices_at_rec(Take('r1201d-wo08e').t); v = Vo['wo0859']
        Vo['wo0859'] = 말(v.id, v.text, round(v.dur * 0.15), [[i, round(ms * 0.15)] for i, ms in v.marks])
        co = [{'id': k, 'text': x.text} for k, x in Vo.items()]
        out = fresh('s1203-맞춤-깨짐결과-글이말보다김')
        rows.append(expect_fail('글이말보다김', lambda: fit_take(so, out, CUEFILES['wo'], voices=Vo, cues=co), '부탁 글이 말 안에 다 들어가지 못한다')); print(rows[-1], flush=True)
    ok = {}   # 어림(음성 없이 글자 수) · 큐 나눔 · 큐 합침
    cut = cues[1]['text'].index('AGENTS.md는 AI가 늘')
    for tag, cs in (('어림', cues),
                    ('어림_나눔', [cues[0], dict(cues[1], text=cues[1]['text'][:cut].rstrip()), {'id': 'wv0359', 'text': cues[1]['text'][cut:]}, cues[2]]),
                    ('어림_합침', [dict(cues[0], text=cues[0]['text'] + ' ' + cues[1]['text']), cues[2]]),
                    ('어림_첫큐이름', [dict(cues[0], id='wv0350'), cues[1], cues[2]])):   # 큐 차례가 녹화와 달라도 구간 첫 큐 앞 쉼(1.9초)이 남는가
        out = fresh(f's1203-맞춤-{tag}')
        try:
            r = fit_take(src, out, cf, voices=None, cues=cs, 어림=True)
            ft = Take(out).t
            ok[tag] = {'멈춤': r['멈춤'], 'duration': r['duration'], '말': [(s['id'], round(s['start']), s['dur'], s.get('est')) for s in r['말']],
                       '첫 조작': {a['id']: a.get('actionStart') for a in ft['actions']}, '어림 표시': all(a.get('어림') for a in ft['actions']),
                       '조작 닻(종류 · 큐 · 구절)': [(x['kind'], x.get('cue'), x.get('at') or x.get('phrase')) for x in r['닻'] if x['kind'] in ('first_op', 'phrase')]}
        except (셈오류, 맞춤오류) as e:
            ok[tag] = {'멈춤': str(e)[:400]}
        print(tag, json.dumps(ok[tag], ensure_ascii=False)[:600], flush=True)
    (OUT / '깨뜨림.json').write_bytes(json.dumps({'깨뜨린 입력': rows, '어림 · 나눔 · 합침': ok}, ensure_ascii=False, indent=1).encode('utf-8'))
    pass_test(OUT)


def marks_missing(cues):
    """말시각 파일이 없으면 글자 비율로 넘어가지 않고 큐와 파일을 대며 멈추는가(빈 말시각 폴더를 준다)."""
    empty = W('s1203-맞춤-깨짐-말시각없음')
    fresh(empty.name); empty.mkdir()
    return expect_fail('말시각없음', lambda: 닻셈.음성_읽기(AUDIO, empty, [c['id'] for c in cues], {c['id']: c['text'] for c in cues}), '말시각이 없다')


def pass_test(OUT):
    """답 굴리기(answer_pass): 말없음 r1201d-wo03b의 답 끝 뒤에 굴리기 자리(1.5초 — 그 안에 굴리기 멈춤 settled pass와 글 지도 하나)를 심어 맞추고,
    그 자리가 「답 굴리기」로 빠지는지 · 그 멈춤이 셈에 들지 않는지 · 그 글 지도가 맞춘 take에서 빠지는지 본다. 깨뜨린 입력 둘(rec_end 없음 · 굴리기 안의 다른 닻)."""
    take, src = 'r1201d-wo03b', 's1203-맞춤-말없음-r1201d-wo03b'
    if not W(src).exists():
        raise SystemExit(f'굴리기 시험의 바탕 {W(src)}이 없다 — r1201d-wo03b를 take로 주어 먼저 만든다')
    t = Take(src).t
    V = voices_at_rec(Take(take).t)
    cues = [{'id': a['id'], 'text': V[a['id']].text} for a in Take(take).t['actions']]
    ad = next(a for a in t['anchors'] if a['kind'] == 'answer_done')
    r0 = ad['rec'] + 200

    def variant(tag, extra):   # 답 끝 뒤에 굴리기 닻 · 글 지도를 심은 사본(프레임은 원래 파일)
        name = fresh(f's1203-맞춤-굴림-{tag}')
        d = W(name); d.mkdir()
        tt = json.loads(json.dumps(t))
        tt['anchors'] += extra
        tt['anchors'].sort(key=lambda a: a['rec'])
        (d / '글지도').mkdir()   # 글 지도 둘: 굴리기 앞(남아야 함) · 굴리기 안(빠져야 함) — 말없음 take에는 글 지도가 없어 여기서 짓는다
        tt['textmap'] = []
        for n, (rec, extra_kw) in enumerate(((r0 - 500, {}), (r0 + 800, {'pass': 1})), 1):
            f = f'글지도/{n:04d}.json'
            (d / f).write_bytes(json.dumps({'rec': rec, 'items': [], **extra_kw}).encode('utf-8'))
            tt['textmap'].append({'rec': rec, 'file': f, **extra_kw})
        for f in tt['frames']:
            f['file'] = Path(os.path.relpath((W(src) / f['file']).resolve(), d)).as_posix()
        (d / 'timing.json').write_bytes(json.dumps(tt, ensure_ascii=False).encode('utf-8'))
        shutil.copy2(W(src) / 'end-state.json', d / 'end-state.json')
        return name
    good = [{'kind': 'answer_pass', 'rec': r0, 'rec_end': r0 + 1550, 'steps': 1}, {'kind': 'settled', 'rec': r0 + 800, 'pass': 1, 'map': 'x'}]
    res = {}
    name = variant('바름', good)
    out = fresh('s1203-맞춤-굴림결과-바름')
    try:
        r = fit_take(name, out, CUEFILES['wo'], voices=V, cues=cues, 줄임=False)
        ft = Take(out).t
        pc = [c for c in ft['retimed']['cuts'] if c['why'] == '답 굴리기']
        S = Take(src)
        inner = [path.resolve() for _, x, path in S.frames if r0 <= x < r0 + 1500]
        used = {(W(out) / f['file']).resolve() for f in ft['frames']}
        res['바름'] = {'답 굴리기 빼기': pc, '빼기 길이 맞음(1550을 0.1초로 내린 1500)': [c['ms'] for c in pc] == [1500],
                     '굴리기 멈춤이 셈에 없음': not any(a['kind'] == 'settled' and a.get('pass') for a in r['닻']),
                     '굴리기 글 지도: 앞 것은 그대로 · 마지막 멈춤 것은 굴린 뒤 화면으로(맞춤.py)': [(m.get('pass'), bool(m.get('굴린뒤'))) for m in ft['textmap']] == [(None, False), (1, True)],
                     '그 자리 프레임(마지막 하나 말고) 안 씀': f'{sum(1 for q in inner[:-1] if q in used)} / {max(0, len(inner) - 1)}',
                     'duration': r['duration']}
    except (셈오류, 맞춤오류) as e:
        res['바름'] = {'멈춤': str(e)[:400]}
    rows = []
    for tag, extra, want in (('rec_end없음', [dict(good[0], rec_end=None), good[1]], 'rec_end'),
                             ('굴리기안의닻', good + [{'kind': 'speech_end', 'rec': r0 + 900}], '굴리기의 멈춤(settled pass) 말고 다른 닻')):
        nm = variant(tag, extra)
        o2 = fresh(f's1203-맞춤-굴림결과-{tag}')
        rows.append(expect_fail(tag, lambda: fit_take(nm, o2, CUEFILES['wo'], voices=V, cues=cues, 줄임=False), want))
    res['깨뜨린 입력'] = rows
    (OUT / '굴림.json').write_bytes(json.dumps(res, ensure_ascii=False, indent=1).encode('utf-8'))
    print('굴림', json.dumps(res, ensure_ascii=False)[:1500], flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
