"""웹 VS Code 편 하나를 녹화 뒤에 고쳤을 때(대본 · 큐 파일 · 단계표 · 부탁 글), 무엇을 다시 해야 하는지를 돈 · 녹화 없이 숫자로 셈한다 — 다시 찍을 범위를 「편 통째로」처럼
크게 잡지 않고 꼭 필요한 구간만 다시 찍게 한다(영상 길 13 · 17, 영상 V-13, 촬영준비 길 5 · 6).
언제: 녹화 뒤에 대본 · 큐 파일 · 단계표 · 부탁 글을 고친 뒤, 다시 찍거나 음성을 사기 전에. 한 구간을 다시 찍은 뒤에는 --새take로 한 번 더 잰다(파일 사슬).
사용(Git Bash, 이 폴더에서): PYTHONUTF8=1 <py> 고침범위.py <편 폴더> [--새take <구간>=<take> …] [--json <출력>]
  편 폴더 = 합성/<편>/(편.json의 「큐」 · 「대본」은 저장소 루트 기준, takes.txt, 단계표.md). take 이름은 config.json work 기준(합성.py · 묶기와 같다).
  --새take <구간>=<take>: 그 구간을 다시 찍은 새 take. 점검은 옛 take 대신 이 take로 하고, 새 take와 옛 take(takes.txt의 것)의 랩사본/을 견주어 다른 파일이 있으면
    바로 다음 구간을 ②(파일 사슬)로 올린다 — 다음 구간은 앞 구간이 남긴 랩 파일에서 시작하기 때문이다(촬영준비 길 6 「되살리기」).
  음성 캐시는 common.py의 AUDIO(config.json audio, 환경변수 HYD_AUDIO로 바꾼다)다.
셈(큐마다 셋으로 가른다):
  take마다 구간을 찾는다 — timing.json result.단계(단계표로 찍은 take)면 그 구간이고, `node 단계실행.mjs 점검`(묶기와 같은 셈, take를 만들지 않고 걸린 것을 모두 낸다)을 한 번에 부른다.
    result.단계가 없는 take(이미 낸 편을 구간 모듈로 찍은 take — 말이 구워졌다)는 묶기 점검을 못 하므로 그 take들을 대며 알림에 적고, 녹화 때 큐 글(timing.json actions[].text)과
    지금 큐 파일의 글만 견준다 — 글이 바뀌었는데 지금 글의 음성이 없는 큐는 ①에 문장바꾸기 길(촬영준비 길 7 끝)로 적고, 지금 글의 음성이 이미 있으면 할 일이 없다.
    `=<엮기 json>` 줄(데스크톱 장면)은 점검하지 않는다(그 큐 음성은 아래 ①의 견적에 든다).
  대본과 큐 파일: 대본 표 줄(`| <큐 id> | 발화 | 조작 |` — 큐만들기.py가 읽는 꼴)의 큐 id · 발화가 큐 파일과 다르면 「그 밖」이다 — 큐 파일을 큐만들기.py로 다시 만들기 전이라
    음성 견적이 지금 대본을 말하지 않는다.
  ① 말만 바뀜 — 다시 찍지 않는다. 다시 살 음성은 포털 voice.py --견적(--음성 <음성 캐시> --큐 <큐 파일의 큐 전부>)이 낸 큐와 글자 수를 그대로 쓴다(이미 산 음성의 글 · said와 같으면 0 —
    셈은 voice.py 한 곳에 있다). 크레딧은 글자 × 0.49로 어림한다(영상 V-4). 점검의 「말」 걸림(표의 큐 · 구절을 채우거나 고쳐 다시 묶기, 묶지 않은 take)도 여기에 적는다.
    묶은 take를 다시 묶을 때는 점검이 처음 찍은 take(result.묶음.from)를 묶어 보고, 그 take 이름을 까닭에 적는다.
  ② 그 구간만 다시 찍는다 — 점검의 「조작」 걸림(조작 · 쳐 넣는 글 · 줄 묶음이 바뀜), 표에 있는데 takes.txt에 take가 없는 구간(새 구간), takes.txt의 take 구간이 표에 없음
    (구간 나눔이 바뀜), 파일 사슬(--새take).
  ③ Codex에 보내는 부탁 글이 바뀜 — 영상 V-13: 그 대화에서 첫 부탁을 보낸 구간부터, 그 대화가 이어지는 마지막 구간이 든 장의 끝까지 다시 찍는다.
    대화의 경계는 단계표의 `새 대화` 줄이다 — 표 차례로 구간을 훑으며 새 대화 줄이 대화를 가르고(편의 첫 대화는 되돌리기가 연 새 대화 화면에서 시작한다), 대화가 이어지는 마지막
    구간은 다음 새 대화 줄이 든 구간(그 줄 앞까지 옛 대화가 Codex 칸에 보인다), 없으면 표의 마지막 구간이다. 장은 takes.txt의 take마다 장토막.chapters와 같은 셈
    (모듈 이름 <머리>-<NN>의 NN, 없으면 「# N장」 머리)이고, take가 없는 새 구간은 그 이름의 NN이다.
    다시 찍는 구간이 부탁을 보내면 그 부탁을 다시 보내 답이 바뀌므로, 그 부탁의 대화 범위도 다시 찍는다 — 더할 구간이 없을 때까지(앞 대화가 바뀌면 뒤 대화로 번진다).
  ②로만 다시 찍는 구간이 어떤 대화의 첫 부탁 뒤에 있고 부탁을 보내지 않으면 알림을 단다 — 되살리기(STEPS_RESTORE)는 Codex 대화를 되살리지 않으므로, 녹화 브라우저의 대화 칸이
    앞 take 끝과 같을 때만 그 구간만 찍는다.
  어림 시간: 다시 찍을 구간의 옛 take 녹화 길이(timing.json duration)의 합(새 구간은 어림 없음). Codex 부탁 수는 다시 찍을 구간이 보내는 부탁 줄의 수(계정 한도를 보고 찍는다).
낸다: 편마다 ① ② ③ 목록(구간 · 큐 · 까닭), 그 밖(가르지 못한 것), 알림, 다시 살 큐 수 · 글자 · 크레딧 어림, 다시 찍을 구간과 어림 시간, 다시 찍기 전에 작업 기록에 남길 한 줄,
  걸린 시간. --json이면 같은 것을 그 파일에 쓴다.
종료 코드: 다시 찍을 것이 없으면 0, 있으면 3, 입력 오류(편 폴더 · 편.json · takes.txt · 단계표 · take · 큐 파일이 없거나 꼴이 틀림, 다시 찍을 것 없이 가르지 못한 걸림이 남음)면 2.
"""
import json, re, subprocess, sys, tempfile, time
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')

T0 = time.perf_counter()
HERE = Path(__file__).resolve().parent
VOICE = HERE.parents[1] / '포털' / '촬영도구' / 'voice.py'
CREDIT_PER_CHAR = 0.49   # 영상 V-4(여러 회차 실측 0.485)


def fail(msg):
    print(f'고침범위 멈춤: {msg}', file=sys.stderr)
    sys.exit(2)


try:
    from common import AUDIO, ROOT, WORK, read_takes
    import 장토막
except SystemExit as e:
    fail(str(e))


def load(p, what):
    try:
        return json.loads(Path(p).read_text(encoding='utf-8'))
    except FileNotFoundError:
        fail(f'{what}이 없다: {p}')
    except json.JSONDecodeError as e:
        fail(f'{what}의 JSON 꼴이 틀림: {p} — {e}')


def nn(seg):
    m = re.match(r'[a-z]+\d*-(\d{2})', seg or '')
    return int(m.group(1)) if m else None


def args_of(argv):
    a = list(argv)
    out = None
    if '--json' in a:
        i = a.index('--json')
        if i + 1 >= len(a):
            fail('--json 뒤에 출력 파일이 없다')
        out = Path(a[i + 1]); del a[i:i + 2]
    new = {}
    while '--새take' in a:
        i = a.index('--새take')
        if i + 1 >= len(a) or '=' not in a[i + 1]:
            fail('--새take 뒤에 <구간>=<take>가 없다')
        seg, take = a[i + 1].split('=', 1)
        if seg in new:
            fail(f'--새take에 구간 {seg}가 둘')
        new[seg] = take; del a[i:i + 2]
    if len(a) != 1 or a[0].startswith('--'):
        fail('사용: 고침범위.py <편 폴더> [--새take <구간>=<take> …] [--json <출력>]')
    return Path(a[0]).resolve(), new, out


def lab_copy(take):
    """그 take가 끝난 때의 랩 파일 사본 폴더 — 묶은 take는 랩사본을 두지 않으므로 result.묶음.from을 따라 처음 찍은 take의 것을 쓴다. 없으면 None."""
    for _ in range(10):
        d = WORK / take / '랩사본'
        if d.is_dir():
            return d
        t = load(WORK / take / 'timing.json', f'take {take}의 timing.json')
        take = ((t.get('result') or {}).get('묶음') or {}).get('from')
        if not take:
            return None
    return None


def files_of(d):
    return {p.relative_to(d).as_posix(): p for p in sorted(d.rglob('*')) if p.is_file()}


def main(argv):
    ep, newtakes, json_out = args_of(argv)
    if not ep.is_dir():
        fail(f'편 폴더가 없다: {ep}')
    cfg = load(ep / '편.json', '편.json')
    for k in ('큐', '대본'):
        if not cfg.get(k):
            fail(f'{ep / "편.json"}: 「{k}」 칸이 없다')
    cue_file, script = ROOT / cfg['큐'], ROOT / cfg['대본']
    cues = load(cue_file, '큐 파일').get('cues')
    if not isinstance(cues, list):
        fail(f'{cue_file}: cues 목록이 없다')
    seg_of_cue = {c['id']: c['segment'].removesuffix('.mjs') for c in cues}
    text_of_cue = {c['id']: c['text'] for c in cues}
    # 대본과 큐 파일이 맞는지(큐 id와 발화 칸) — 맞지 않으면 음성 견적이 지금 대본을 말하지 않으므로 「그 밖」으로 멈추게 한다(큐 파일은 큐만들기.py가 대본에서 만든다)
    if not script.is_file():
        fail(f'대본이 없다: {script}')
    body = script.read_text(encoding='utf-8').split('\n# 촬영 본문 끝')[0]
    said = {m.group(1): m.group(2) for m in re.finditer(r'^\|\s*([a-z]+\d{4})\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$', body, re.M)}   # 큐 id → 발화 칸(큐만들기.py의 표 줄 꼴)
    only_s, only_c = sorted(set(said) - set(text_of_cue)), sorted(set(text_of_cue) - set(said))
    differ = [i for i in text_of_cue if i in said and said[i] != text_of_cue[i]]
    stale = ([f'대본에만 있는 큐 {len(only_s)}개({" ".join(only_s[:8])}{" …" if len(only_s) > 8 else ""})'] if only_s else []) \
        + ([f'큐 파일에만 있는 큐 {len(only_c)}개({" ".join(only_c[:8])}{" …" if len(only_c) > 8 else ""})'] if only_c else []) \
        + ([f'발화가 다른 큐 {len(differ)}개({" ".join(differ[:8])}{" …" if len(differ) > 8 else ""})'] if differ else [])
    if not (ep / 'takes.txt').is_file():
        fail(f'takes.txt가 없다: {ep / "takes.txt"}')
    table = ep / '단계표.md'

    # take 목록 — 단계표 take · 구간 모듈 take · 엮기 · 빈자리
    takes, notes, other = [], [], []     # takes = [{n, take, seg, kind: '단계표' | '모듈', timing}]
    for n, kind, v in read_takes(ep / 'takes.txt'):
        if kind == '빈자리':
            notes.append(f'takes.txt:{n} {v} — 아직 찍지 않은 자리'); continue
        if kind == '엮기':
            notes.append(f'takes.txt:{n} 엮기 장면 {Path(v).name} — 묶기 점검 대상이 아님(그 큐 음성은 ①의 견적에 든다)'); continue
        name = v.partition(':')[0]
        tj = WORK / name / 'timing.json'
        t = load(tj, f'takes.txt:{n} take {name}의 timing.json')
        r = t.get('result') or {}
        step = r.get('단계')
        seg = (step or {}).get('구간') or r.get('segment')
        if not seg:
            fail(f'takes.txt:{n}: take {name}의 구간을 모른다(timing.json result.단계 · result.segment가 없다)')
        takes.append({'n': n, 'take': name, 'seg': seg, 'kind': '단계표' if step else '모듈', 'timing': t})
    if not takes:
        fail(f'{ep / "takes.txt"}: take가 하나도 없다')
    seen = {}
    for x in takes:
        if x['seg'] in seen:
            fail(f'takes.txt:{x["n"]}: 구간 {x["seg"]}의 take가 둘({seen[x["seg"]]} · {x["take"]})')
        seen[x['seg']] = x['take']
    by_seg = {x['seg']: x for x in takes}

    # 장 — 장토막.chapters와 같은 셈(대본의 장 이름까지 본다)
    try:
        chap = 장토막.chapters(ep / 'takes.txt', [(x['n'], x['take']) for x in takes], script)['chap']
    except SystemExit as e:
        fail(str(e))
    chapter = {x['seg']: chap[x['take']] for x in takes}

    for seg, take in newtakes.items():
        if seg not in by_seg:
            fail(f'--새take {seg}={take}: takes.txt에 구간 {seg}의 옛 take가 없다')
        if not (WORK / take / 'timing.json').is_file():
            fail(f'--새take {seg}={take}: take 기록이 없다 — {WORK / take / "timing.json"}')

    # 점검(단계표 take 전부를 한 번에)
    steps = [x for x in takes if x['kind'] == '단계표']
    checks, summary = {}, []
    if steps:
        if not table.is_file():
            fail(f'단계표로 찍은 take가 있는데 편 폴더에 단계표.md가 없다: {table}')
        argv_n = []
        for x in steps:
            argv_n += [newtakes.get(x['seg'], x['take']), f'{table.as_posix()}#{x["seg"]}']
        with tempfile.TemporaryDirectory() as td:
            jf = Path(td) / '점검.json'
            r = subprocess.run(['node', str(HERE / '단계실행.mjs'), '점검', *argv_n, '--json', str(jf)], cwd=HERE, capture_output=True, text=True, encoding='utf-8')
            if r.returncode == 2:
                fail('단계실행.mjs 점검: ' + r.stderr.strip())
            if r.returncode:
                fail(f'단계실행.mjs 점검이 종료 {r.returncode}로 멈춤:\n{r.stderr.strip()[-3000:]}')
            got = json.loads(jf.read_text(encoding='utf-8'))
        checks = {c['구간']: c for c in got['점검']}
        summary = next(iter(got['표요약'].values()))
    elif table.is_file():
        notes.append('단계표가 있지만 takes.txt에 단계표로 찍은 take가 없다 — 대화 경계(③)는 셈하지 않는다')

    one, two, three, others = [], [], [], []      # ① ② ③ 목록 · 그 밖
    if stale:
        others.append({'구간': '(편)', '큐': None, '줄': None, '까닭': f'대본({script.name})과 큐 파일({cue_file.name})이 맞지 않음 — ' + ' · '.join(stale)
                       + ' — 큐만들기.py로 큐 파일을 다시 만든 뒤 잰다(아래 음성 견적은 지금 큐 파일 기준이다)'})
    redo = {}                                      # 구간 → 까닭 목록(②) — ③은 아래에서 더한다
    table_segs = [s['구간'] for s in summary]
    for s in table_segs:
        chapter.setdefault(s, nn(s))

    def add2(seg, why):
        redo.setdefault(seg, []).append(why)

    modules, baked = [], {}                        # 구간 모듈 take · 녹화 뒤 글이 바뀐 큐 → 그 take

    for x in takes:
        seg, label = x['seg'], newtakes.get(x['seg'], x['take'])
        if x['kind'] == '모듈':
            modules.append(f'{seg}({x["take"]})')
            for a in x['timing'].get('actions') or []:
                cid = a.get('id')
                if cid in text_of_cue and a.get('text') != text_of_cue[cid]:
                    baked[cid] = x['take']      # 녹화 뒤 글이 바뀐 큐 — 지금 글의 음성이 없으면 아래 ①에서 문장바꾸기 길로 적는다
            continue
        c = checks[seg]
        for g in c['걸림']:
            where = (f' 표 {g["줄"]}행' if g['줄'] else '') + (f' 찍을 때 #{g["찍을때줄"]}' if g['찍을때줄'] else '')
            item = {'구간': seg, '큐': g['큐'], '줄': g['줄'], '까닭': g['까닭'] + f' ({label}{where})'}
            if g['종류'] == '말':
                one.append(item)
            elif g['종류'] == '조작':
                two.append(item); add2(seg, '조작')
            elif g['종류'] == '부탁':
                three.append({**item, '번호': next((p['번호'] for p in c['부탁'] if p['줄'] == g['줄']), None)})
            else:
                others.append(item)
    if summary:
        for s in table_segs:
            if s not in by_seg:
                two.append({'구간': s, '큐': None, '줄': None, '까닭': '표에 있는데 takes.txt에 take가 없는 구간(새 구간 · 구간 나눔이 바뀜) — 찍는다'}); add2(s, '새 구간')
        for x in steps:
            if x['seg'] not in table_segs:
                add2(x['seg'], '구간 나눔')    # 점검이 「조작」 걸림으로 이미 목록에 냈다

    # 파일 사슬(--새take)
    order = table_segs or [x['seg'] for x in takes]
    for seg, take in newtakes.items():
        old_d, new_d = lab_copy(by_seg[seg]['take']), lab_copy(take)
        if old_d is None or new_d is None:
            others.append({'구간': seg, '큐': None, '줄': None, '까닭': f'랩사본이 없어 파일 사슬을 잴 수 없다({by_seg[seg]["take"] if old_d is None else take} — 묶은 take면 처음 찍은 take까지 따라가 찾는다)'}); continue
        a, b = files_of(old_d), files_of(new_d)
        diff = sorted(k for k in a.keys() | b.keys() if k not in a or k not in b or a[k].read_bytes() != b[k].read_bytes())
        i = order.index(seg) if seg in order else -1
        if diff and 0 <= i < len(order) - 1:
            nxt = order[i + 1]
            two.append({'구간': nxt, '큐': None, '줄': None, '까닭': f'파일 사슬 — 앞 구간 {seg}의 새 take {take}가 남긴 랩 파일이 옛 take와 다름: {", ".join(diff)}'}); add2(nxt, '파일 사슬')
        elif diff:
            notes.append(f'{seg}의 새 take {take}가 남긴 랩 파일이 다르지만({", ".join(diff)}) 뒤 구간이 없다')
        else:
            notes.append(f'{seg}의 새 take {take}가 남긴 랩 파일이 옛 take와 같다 — 파일 사슬 없음')

    # ③ 대화 범위(표 차례 · 새 대화 줄)와 번짐
    convs, seg_convs, sends = [], {}, {}          # convs = [{첫부탁, 끝, 부탁들}] · seg_convs[구간] = [대화 번호] · sends[구간] = [(부탁 번호, 대화 번호)]
    if summary:
        cur = {'첫부탁': None, '끝': None, '구간들': []}; convs.append(cur)
        for s in summary:
            evs = sorted([(no, 'new', None) for no in s['새대화']] + [(p['줄'], 'ask', p['번호']) for p in s['부탁']])
            touched = {len(convs) - 1}
            for no, kind, ask in evs:
                if kind == 'new':
                    cur['끝'] = s['구간']
                    cur = {'첫부탁': None, '끝': None, '구간들': []}; convs.append(cur); touched.add(len(convs) - 1)
                else:
                    if cur['첫부탁'] is None:
                        cur['첫부탁'] = s['구간']
                    sends.setdefault(s['구간'], [])
                    if (ask, len(convs) - 1) not in sends[s['구간']]:
                        sends[s['구간']].append((ask, len(convs) - 1))
            for k in touched:
                convs[k]['구간들'].append(s['구간'])
            seg_convs[s['구간']] = sorted(touched)
        cur['끝'] = cur['끝'] or table_segs[-1]

    def conv_range(k):
        c = convs[k]
        if c['첫부탁'] is None:
            return []
        last_ch = chapter.get(c['끝'])
        i = table_segs.index(c['첫부탁'])
        return [s for s in table_segs[i:] if chapter.get(s) is not None and last_ch is not None and chapter[s] <= last_ch]

    reason3 = {}                                   # 구간 → ③ 까닭
    def conv_label(k):
        c = convs[k]
        return f'대화 {k + 1}(첫 부탁 {c["첫부탁"]} ~ {c["끝"]}이 든 {chapter.get(c["끝"])}장 끝)'
    todo = []
    for it in three:
        ks = [k for a, k in sends.get(it['구간'], []) if a == it.get('번호')] or [k for a, k in sends.get(it['구간'], [])]
        if not ks:
            others.append({**it, '까닭': it['까닭'] + ' — 이 구간에서 보내는 부탁 줄을 표에서 찾지 못해 대화 범위를 셈하지 못함'}); continue
        for k in ks:
            it.setdefault('대화', []).append(conv_label(k))
            todo.append((k, f'③ 부탁 {it.get("번호")} 글이 바뀜 → {conv_label(k)}'))
    done = set()
    while True:
        for s in list(redo):                       # 다시 찍는 구간이 부탁을 보내면 그 대화 범위도
            for a, k in sends.get(s, []):
                todo.append((k, f'③ 다시 찍는 {s}가 부탁 {a}를 다시 보냄 → {conv_label(k)}'))
        todo = [t for t in todo if t[0] not in done]
        if not todo:
            break
        k, why = todo.pop(0)
        done.add(k)
        for s in conv_range(k):
            reason3.setdefault(s, why)
            redo.setdefault(s, [])
    for s, why in reason3.items():
        if why not in redo[s]:
            redo[s].append(why)

    # ①의 음성 견적 — voice.py --견적 한 곳
    ids = [c['id'] for c in cues]
    r = subprocess.run([sys.executable, str(VOICE), str(cue_file), '--음성', str(AUDIO), '--큐', ','.join(ids), '--견적'],
                       cwd=VOICE.parent, capture_output=True, text=True, encoding='utf-8', env={**__import__('os').environ, 'PYTHONUTF8': '1'})
    if r.returncode:
        fail(f'voice.py --견적이 멈춤: {(r.stderr or r.stdout).strip()[-1500:]}')
    lines = r.stdout.splitlines()
    k = next((i for i, l in enumerate(lines) if l.startswith('새로 살 큐')), None)
    m = re.match(r'새로 살 큐 (\d+) 보낼 글자 (\d+)', lines[k]) if k is not None else None
    if not m:
        fail(f'voice.py --견적 출력에서 「새로 살 큐 N 보낼 글자 M」 줄을 찾지 못함:\n{r.stdout[-800:]}')
    buy_n, buy_chars = int(m.group(1)), int(m.group(2))
    buy_ids = lines[k + 1].split() if k + 1 < len(lines) else []
    if len(buy_ids) != buy_n:
        fail(f'voice.py --견적의 큐 목록 수({len(buy_ids)})가 「새로 살 큐 {buy_n}」과 다름')
    for cid in buy_ids:
        seg = seg_of_cue.get(cid)
        one.append({'구간': seg, '큐': cid, '줄': None, '까닭': ('음성이 없음' if not (AUDIO / f'{cid}.json').is_file() else '산 음성의 글과 지금 큐 글이 다름') + ' — 이 큐 음성을 다시 산다'
                    + (f' — 말이 구워진 take({baked[cid]})라 바뀐 문장만 사서 문장바꾸기로 끼운다(촬영준비 길 7 끝)' if cid in baked else '')
                    + (' (다시 찍는 구간이라 찍은 뒤 사도 된다)' if seg in redo else '')})
    if modules:
        notes.append(f'단계표로 찍은 take가 아닌 take {len(modules)}개(이미 낸 편의 구간 모듈 take — 말이 구워졌다)는 묶기 점검을 못 하고 큐 글만 견줬다: {" ".join(modules)}'
                     + (f' — 녹화 뒤 글이 바뀐 큐 {len(baked)}개 가운데 지금 글의 음성이 이미 있는 것 {len(set(baked) - set(buy_ids))}개는 할 일 없음' if baked else ''))

    # 알림: ②로만 다시 찍는데 대화 안이고 부탁을 보내지 않는 구간
    for s in redo:
        if s in reason3 or s in sends:
            continue
        for k in seg_convs.get(s, []):
            c = convs[k]
            if c['첫부탁'] and table_segs.index(s) > table_segs.index(c['첫부탁']):
                notes.append(f'{s}: 대화 {k + 1}의 첫 부탁({c["첫부탁"]}) 뒤 구간이다 — 되살리기는 Codex 대화를 되살리지 않으므로, 녹화 브라우저의 대화 칸이 앞 take 끝과 같을 때만 이 구간만 찍는다(아니면 {conv_label(k)}를 다시 찍는다)')

    seq = [s for s in order if s in redo] + [s for s in redo if s not in order]
    rec_ms = sum((by_seg[s]['timing'].get('duration') or 0) for s in seq if s in by_seg)
    no_est = [s for s in seq if s not in by_seg]
    asks = sum(len(sends.get(s, [])) for s in seq)
    credit = round(buy_chars * CREDIT_PER_CHAR)
    def mmss(ms):
        return f'{ms // 60000}분 {ms % 60000 // 1000}초'
    if seq:
        why = {}
        for s in seq:
            for w in dict.fromkeys(redo[s]):
                why.setdefault(w, []).append(s)
        log = (f'다시 찍기({ep.name}, 고침범위): {" ".join(seq)} — 까닭 ' + ' / '.join(f'{w}: {" ".join(ss)}' for w, ss in why.items())
               + f' · 녹화 어림 {mmss(rec_ms)}' + (f'(새 구간 {" ".join(no_est)} 어림 없음)' if no_est else '')
               + f' · Codex 부탁 {asks}번(계정 한도를 보고 찍는다) · 음성 다시 사기 {buy_n}큐 {buy_chars}자 ≈ {credit}크레딧')
    else:
        log = f'다시 찍을 구간 없음({ep.name}, 고침범위) — 음성 다시 사기 {buy_n}큐 {buy_chars}자 ≈ {credit}크레딧, 다시 묶기 · 합성만'
    if others:
        log += f' · 가르지 못한 것 {len(others)}개(그 밖 — 입력을 고친 뒤 다시 잰다)'
    sec = round(time.perf_counter() - T0, 1)
    res = {'편': str(ep), 'takes': len(takes), '단계표구간': len(table_segs), '①': one, '②': two, '③': three, '그밖': others, '알림': notes,
           '음성': {'큐': buy_n, '글자': buy_chars, '크레딧어림': credit, '목록': buy_ids},
           '다시찍기': [{'구간': s, '까닭': list(dict.fromkeys(redo[s])), '옛take': by_seg[s]['take'] if s in by_seg else None,
                      '녹화ms': by_seg[s]['timing'].get('duration') if s in by_seg else None} for s in seq],
           '녹화어림ms': rec_ms, 'Codex부탁': asks, '기록한줄': log, '새take': newtakes, '걸린초': sec}

    def show(title, items):
        print(f'{title} — {len(items)}')
        for it in items:
            print(f'  - {it["구간"]}' + (f' {it["큐"]}' if it.get('큐') else '') + f': {it["까닭"]}' + (f' → {", ".join(it["대화"])}' if it.get('대화') else ''))
    print(f'고침범위 — {ep.name} (take {len(takes)} · 단계표 구간 {len(table_segs)})')
    show('① 말만 바뀜 — 다시 찍지 않음(음성 · 다시 묶기)', one)
    print(f'  다시 살 음성: {buy_n}큐 · {buy_chars}자 · 크레딧 어림 {credit}(글자 × {CREDIT_PER_CHAR}, 영상 V-4)' + (f' — {" ".join(buy_ids)}' if buy_ids else ''))
    show('② 그 구간만 다시 찍기(조작 · 구간 나눔 · 파일 사슬)', two)
    show('③ 부탁 글이 바뀜 — 영상 V-13 범위를 다시 찍기', three)
    if others:
        show('그 밖 — 가르지 못함(입력을 고친 뒤 다시 잰다)', others)
    for n_ in notes:
        print(f'  알림: {n_}')
    if seq:
        print(f'다시 찍을 구간 {len(seq)}: {" ".join(seq)}')
        for s in seq:
            print(f'  - {s}: {", ".join(dict.fromkeys(redo[s]))}' + (f' (옛 take {by_seg[s]["take"]} {mmss(by_seg[s]["timing"].get("duration") or 0)})' if s in by_seg else ' (새 구간)'))
        print(f'  녹화 어림 {mmss(rec_ms)}(옛 take 녹화 길이 합' + (f', 새 구간 {" ".join(no_est)}은 어림 없음' if no_est else '') + f') · Codex 부탁 {asks}번')
        if not newtakes:
            print('  다시 찍은 뒤 --새take <구간>=<새 take>로 한 번 더 잰다(새 take가 남긴 랩 파일이 다르면 다음 구간도 다시 찍어야 한다 — 파일 사슬)')
    else:
        print('다시 찍을 구간 없음')
    print(f'작업 기록에 남길 한 줄: {log}')
    print(f'걸린 시간 {sec}초')
    if json_out:
        json_out.write_bytes(json.dumps(res, ensure_ascii=False, indent=1).encode('utf-8'))
    return 3 if seq else (2 if others else 0)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
