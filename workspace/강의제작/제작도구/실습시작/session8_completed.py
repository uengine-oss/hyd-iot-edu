"""8회차 VS Code 실습의 완성본 — 키 없이 도는 폴더를 편마다 하나씩 짓는다(실습 ZIP 밖). 녹화에서 받은 LLM의 답과, 녹화 구간마다 남은 실습 파일로 짓는다.

    python session8_completed.py <8-2|8-3|8-4|8-6|8-7|8-7-plus|all> --dest <작업 폴더 안 새 폴더>      짓고, 새 폴더에 풀어 키 없이 처음부터 끝까지 다시 돌려 본다
    python session8_completed.py <…> --dest <그 폴더> --publish                                    지은 ZIP을 정본 자리(산출물/<과정>/실습/08회차/완성본/)에 바꿔 끼운다

- 왜 편마다 하나인가: 실습 폴더 하나를 다섯 편이 이어 쓰는데, 편이 넘어갈 때마다 학생의 지시 글이 바뀐다. 답 기록은 보낸 글이 글자까지 같을 때만 꺼내지므로, 마지막 폴더 하나로는 앞 편의 명령이 멈춘다.
- 완성본 하나 = 그 편에서 LLM을 처음 부를 때의 app/features(녹화 구간의 랩사본) + 그 편을 시작할 때의 결과와 실행 기록(output/nights · output/trace — 되물을 때 조사한 기록을 이어 읽는다) + 그 편의 명령이 쓰는 답 기록.
  제공 코드 · 자료는 지금 생성기의 것이다.
- Codex에게 부탁하는 대목은 랩 폴더 옆 codex-1/ · codex-2/가 대신한다 — 영상에서 그 부탁 뒤에 바뀐 파일만 들어 있고, 학생은 명령 한 줄(TAKE)로 가져온다. 그래서 키가 없어도 영상과 같은 차례로 같은 결과를 본다.
- 같은 보고서를 두 번씩 쓰게 해서 재는 명령(measure)은 처음 보내는 글이 똑같아, 답 기록이 차례(m1 · m2)마다 따로 있어야 한다. 녹화 때는 한 자리에 쌓여 뒤의 답이 앞의 답을 덮었으므로, 실행 기록에 남은 받은 글로
  차례마다 다시 적는다(measured). 두 번째로 잴 때의 답은 codex-1/이 함께 나른다 — 검토자의 지시만 바뀌어, 보고서를 쓰게 하는 첫 글은 첫 번째와 같기 때문이다.
- 명령과 고치는 글은 STAGES에 녹화한 그대로 적는다. 회의에서 정한 까닭이 다음 실행의 글에 들어가므로, 가이드도 이 명령을 그대로 싣는다(이름은 바꿔도 된다 — LLM에 보내지 않는다).
- 돈이 들지 않는다. 답 기록에 없는 걸음이 하나라도 나오면 짓기를 멈춘다. 랩 DB(도커) 하나와 정비 요청 서버(8765)를 쓰고, 끝나면 지우고 끈다.
"""
import argparse
import contextlib
import difflib
import json
import re
import shutil
import sys
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_session5_projects as B5  # noqa: E402
import build_session6_projects as B6  # noqa: E402
import build_session8_night as B8  # noqa: E402
from lab_package import PRIVATE, ROOT, sha256, student_files, write_zip  # noqa: E402
from project_layout import write_metadata  # noqa: E402

TAKES = ROOT / '작업/촬영/vscode'      # 녹화 구간(랩사본 — 이 PC에만 있다)
KEPT = TAKES / '녹화상태_8회차'                                                              # 편이 끝날 때마다 뜬 실습 폴더 사본(이것도 이 PC에만 있다)
ANSWERS = '녹화_실전반끝'                                                                  # 답 기록은 이 사본에 모두 쌓여 있다
TAKE = 'Copy-Item ../codex-{}/* . -Recurse -Force'
NIGHT = 'output/nights/2026-12-03'
TRACE = 'output/trace'
REPORT = f'{NIGHT}/report.json'
MEASURED = [f'output/nights/{n}--m{k}/measured.json' for n in ('2026-11-26', '2026-11-30', '2026-12-03') for k in (1, 2)]
LATEST = 'output/nights/2026-12-09'
OLD_WHY = '팬 진동은 06:00 1.548 mm/s로 자동 정지 한계 2.0 mm/s까지 0.452 mm/s 남았고, 선형 예상으로 오늘 08:29경 한계에 닿습니다. 다음 근무일 전에 한계에 닿을 가능성이 있어 오늘 정지·점검을 정해야 합니다.'
NEW_WHY = '팬 진동이 새벽 5시부터 스스로 가라앉아 정상으로 돌아왔으므로 월요일에 점검해도 된다.'
RULES = 'app/features/order_rules.csv'
OTHER_RULE = [('멈춰 있나,예부터', '납기까지 시간', '정비 시간')]      # 3편에서 잠깐 바꿔 보는 기준
# 4편에서 일부러 틀리게 고치는 세 곳 — (이 글 뒤에서, 처음 나오는 이 글을, 이 글로)
WRONG = [('"key": "3-2"', '"정비 시간": 1.0', '"정비 시간": 3.0'), ('"key": "5-1"', '"판단": "미루면 안 된다"', '"판단": "미뤄도 된다"'), ('"key": "5-1"', OLD_WHY, NEW_WHY)]
BOSS = ['--by', '이서준', '--as', '설비보전팀장']
MEETING = [['approve', '5', '--reason', '오늘 제일 먼저 간다', *BOSS], ['approve', '6', *BOSS], ['approve', '4', *BOSS], ['approve', '3', '--reason', '제품부터 보내고 오후에 한다', *BOSS], ['edit', '7', 'due=2026-12-11', *BOSS],
           ['reject', '8', '--reason', '체적 효율을 먼저 재 보고 85퍼센트 미만이면 그때 요청한다', *BOSS]]
LAST = [['request', '3'], ['pending'], ['reject', '2', '--reason', '12월 4일에 이미 마친 일', '--by', '강사'], ['reject', '1', '--reason', '12월 8일 점검에서 이상 없음', '--by', '강사'],
        ['morning'], ('check', 'r8_07-ne-06j', [f'{LATEST}/answers.json', f'{LATEST}/report.json']), *MEETING, ['registered'], ('codex', 1), ['morning'], ['approve', '9', '--by', '강사']]
# start = 그 편에서 LLM을 처음 부를 때의 학생 코드(녹화 구간) · before = 그 편을 시작할 때의 결과(사본) · codex = Codex에게 부탁한 뒤의 학생 코드(녹화 구간) · same = 끝난 뒤 녹화와 같아야 하는 결과(사본, 파일)
# parts = 그 편을 찍은 녹화 구간의 앞 이름(r8_03-na-01의 03) · aside = 답 기록을 따로 두는 명령(session8_night/run.py) — (폴더, 그 명령을 돌린 구간, 고른 것이 없을 때 쓸 답을 받은 구간) · page = 그 편을 시작할 때 show가 다시 여는 화면(앞 편의 결과)
# steps의 ('check', 녹화 구간, 파일) = 거기까지 한 결과가 그 구간의 것과 같아야 한다 · measured = 재는 명령을 마친 녹화 구간(첫 번째, 두 번째)
STAGES = {
    '8-2': dict(parts=['03'], start='r8_03-na-08b', before=None, codex=[], steps=[['detect'], ['each'], ['group']], same=('녹화_1편끝', [f'{NIGHT}/incidents.json'])),
    '8-3': dict(parts=['04'], start='r8_04-nb-02b', before='녹화_1편끝', page='groups.html', codex=['r8_04-nb-06d'], aside=('picked', 'r8_04-nb-03b', 'r8_04-nb-05a'), steps=[['investigate', '3'], ('check', 'r8_04-nb-03b', [f'{NIGHT}/answers.json']), ['alone'], ['investigate'], ('check', 'r8_04-nb-05a', [f'{NIGHT}/alone.json', f'{NIGHT}/answers.json']), ('codex', 1), ['investigate']], same=('녹화_2편끝', [f'{NIGHT}/answers.json'])),
    '8-4': dict(parts=['05'], start='r8_05-nc-05b', before='녹화_2편끝', page='answers.html', codex=['r8_05-nc-07b'], steps=[['order'], ('wrong', RULES, OTHER_RULE), ['order'], ('undo',), ['order'], ('check', 'r8_05-nc-05b', [f'{NIGHT}/order.json']), ['report'], ('check', 'r8_05-nc-06b', [REPORT]), ('codex', 1), ['report']], same=('녹화_3편끝', [REPORT])),
    '8-6': dict(parts=['06'], start='r8_06-nd-03b', before='녹화_3편끝', page='report.html', codex=['r8_06-nd-06c', 'r8_06-nd-07c'], measured=['r8_06-nd-06b', 'r8_06-nd-06d'], aside=('checked', 'r8_06-nd-04b', None),
                steps=[('wrong', REPORT, WRONG), ['review', '--no-fix'], ('check', 'r8_06-nd-04b', [f'{NIGHT}/review.json']), ('undo',), ['review'], ('check', 'r8_06-nd-05b', [f'{NIGHT}/review.json', REPORT]),
                       ['measure'], ('check', 'r8_06-nd-06b', MEASURED), ('codex', 1), ['measure'], ('check', 'r8_06-nd-06d', MEASURED), ('codex', 2), ['investigate']], same=('녹화_4편끝', [f'{NIGHT}/answers.json'])),
    '8-7': dict(parts=['07'], start='r8_07-ne-03', before='녹화_4편끝', page='report.html', codex=['r8_07-ne-08b'], steps=LAST, same=('녹화_5편끝', [f'{LATEST}/answers.json', f'{LATEST}/report.json'])),
    '8-7-plus': dict(parts=['07', '덧'], start='r8_07-ne-03', before='녹화_4편끝', page='report.html', codex=['r8_07-ne-08b', 'r8_덧-nf-01b'], course='실전반',
                     steps=[*LAST, ('codex', 2), ['--night', '2026-12-03', 'request', '2', '5'], ['approve', '12', '--by', '강사', '!'], ['reject', '10', '--reason', '12월 4일에 이미 마친 일', '--by', '강사'],
                            ['reject', '12', '--reason', '어제 벨트를 새것으로 바꿈', *BOSS], ['reject', '11', '--reason', '어제 벨트를 새것으로 바꿈', *BOSS]], same=('녹화_실전반끝', [])),
}
ASKS = {'each', 'group', 'alone', 'investigate', 'report', 'review', 'measure', 'request', 'morning'}      # LLM의 답을 쓰는 명령
B5_RESPONSES = 'output/model_responses'
SLOT = re.compile(r'--(m\d)(?:--|$)')      # 재는 동안의 밤 이름 — 2026-12-03--m1


def features_of(take):
    """녹화 구간이 끝난 때의 학생 코드 {상대 경로: 바이트}."""
    base = TAKES / take / '랩사본/app/features'
    files = {p.relative_to(base).as_posix(): p.read_bytes() for p in base.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    if not files:
        raise SystemExit(f'{base}: 학생 코드가 없습니다 — 녹화 구간 이름을 봅니다.')
    return files


def replies(t, command):
    """실행 기록 하나에서 LLM이 보낸 답을 답 기록의 꼴로 되살린다 → [(요청 열쇠, 답 기록)]."""
    at, out = datetime.fromisoformat(t['started_at']), []
    for s in t['steps']:
        got, tokens, at = s['received'], s['tokens'], at + timedelta(seconds=s['model_seconds'])
        calls = [{'id': c['id'], 'type': 'function', 'function': {'name': c['tool'], 'arguments': c['arguments']}} for c in got['tool_calls']]
        out.append((s['request_key'], {'request_key': s['request_key'], 'command': command, 'model': t['request']['model'], 'response_model': got['response_model'], 'received_at': at.isoformat(timespec='seconds'), 'seconds': s['model_seconds'],
                    'response': {'model': got['response_model'], 'choices': [{'index': 0, 'finish_reason': got['finish_reason'], 'message': {'role': 'assistant', 'content': got['text']} | ({'tool_calls': calls} if calls else {})}],
                                 'usage': {'prompt_tokens': tokens['input'], 'completion_tokens': tokens['output'], 'completion_tokens_details': {'reasoning_tokens': tokens['reasoning']}}}}))
        at += timedelta(seconds=sum(r['seconds'] for r in s.get('tool_runs', [])))
    return out


def said(kept):
    """답 기록 하나에서 LLM이 한 말과 부른 도구 — 두 답이 같은지는 이것으로 본다(토큰 수는 같은 답에도 다르다)."""
    m = kept['response']['choices'][0]['message']
    return m.get('content') or '', [(c['function']['name'], c['function']['arguments']) for c in m.get('tool_calls') or []]


def gather(found, home=''):
    """[(이름, 실행 기록)] → {답 기록 경로: 바이트}. 같은 글에 다른 답을 받은 곳이 있으면 멈춘다 — 답 기록은 글마다 하나라, 그대로 두면 어느 하나가 영상과 달라진다."""
    out = {}
    for name, t in found:
        for key, kept in replies(t, name.removesuffix('.json').split('--')[-1].split('-')[0]):
            rel = f'{B5_RESPONSES}/{home}{key}.json'
            if rel in out and said(json.loads(out[rel])) != said(kept):
                raise SystemExit(f'{name}: 같은 글에 다른 답을 받았습니다(열쇠 {key}). 답 기록을 더 나눠야 합니다.')
            out[rel] = (json.dumps(kept, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    return out


def filmed(no, only=None):
    """그 편을 찍는 동안 돈 실행 {(파일 이름, 시작한 때): 실행 기록} — 구간이 끝날 때마다 뜬 사본에서 모은다(only면 그 구간의 사본만). 앞 편에서 돈 것과, 재느라 차례마다 따로 돈 것은 뺀다."""
    s, found = STAGES[no], {}
    earlier = {(p.name, json.loads(p.read_bytes())['started_at']) for p in (KEPT / s['before'] / B8.NAME / TRACE).glob('*.json')} if s['before'] else set()
    for part in s['parts']:
        for d in sorted(TAKES.glob(f'r8_{part}-*')):
            if re.search('줄임|맞춤', d.name) or only and d.name != only:
                continue
            for p in (d / '랩사본' / TRACE).glob('*.json'):
                if SLOT.search(p.stem):
                    continue
                t = json.loads(p.read_bytes())
                if (p.name, t['started_at']) not in earlier:
                    found[p.name, t['started_at']] = t
    if not found:
        raise SystemExit(f'{no}: 찍는 동안 돈 실행 기록이 없습니다 — parts를 봅니다.')
    return found


def answers_in(take, earlier=None):
    """재는 명령이 받은 답을 녹화 구간의 실행 기록에서 되살린다 → {답 기록 경로: 바이트}. earlier = 앞서 잰 구간 — 그때 것이 그대로 남은 기록은 뺀다."""
    logs = lambda name: {p.name: p.read_bytes() for p in (TAKES / name / '랩사본/output/trace').glob('*--m[0-9]--*.json') if '--incident-' not in p.name}      # incident는 그 밤에 조사한 기록을 옮겨 온 것이다
    old = logs(earlier) if earlier else {}
    new, out = {name: json.loads(data) for name, data in logs(take).items() if old.get(name) != data}, {}
    for turn in sorted({SLOT.search(name)[1] for name in new}):
        out |= gather(((name, t) for name, t in new.items() if SLOT.search(name)[1] == turn), f'{turn}/')
    if not out:
        raise SystemExit(f'{take}: 재는 동안의 실행 기록이 없습니다.')
    return out


def put(folder, files):
    for rel, data in files.items():
        p = Path(folder) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


def start_folder(no, starter, where):
    """학생이 풀게 될 그대로의 완성본 폴더를 where에 짓는다(답 기록은 아직 넣지 않는다) → 랩 폴더."""
    s = STAGES[no]
    folder = Path(where) / B8.NAME
    shutil.copytree(starter, folder, ignore=shutil.ignore_patterns('__pycache__'))
    for name in B8.SIBLINGS:
        shutil.copytree(starter.parent / name, folder.parent / name, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.rmtree(folder / 'app/features')
    now = features_of(s['start'])
    put(folder / 'app/features', now)
    for n, take in enumerate(s['codex'], 1):
        new = features_of(take)
        gone = sorted(set(now) - set(new))
        if gone:
            raise SystemExit(f'{no} codex-{n}: {gone}가 없어졌습니다 — 덮어쓰는 명령으로는 지울 수 없습니다.')
        changed = {k: v for k, v in new.items() if now.get(k) != v}
        if not changed:
            raise SystemExit(f'{no} codex-{n}: 바뀐 파일이 없습니다({take}).')
        put(folder.parent / f'codex-{n}/app/features', changed)
        now = new
    if s['before']:      # 앞 편까지의 결과와 실행 기록 — 재느라 따로 돌린 판(--m1 …)은 두고 온다
        base = KEPT / s['before'] / B8.NAME / 'output'
        for night in (p for p in (base / 'nights').iterdir() if not SLOT.search(p.name)):
            shutil.copytree(night, folder / 'output/nights' / night.name)
        put(folder / TRACE, {p.name: p.read_bytes() for p in (base / 'trace').glob('*.json') if not SLOT.search(p.stem)})
    if s.get('measured'):
        first, second = s['measured']
        put(folder, answers_in(first))
        put(folder.parent / 'codex-1', answers_in(second, first))
    if s.get('aside'):
        home, own, rest = s['aside']
        for take in filter(None, (rest, own)):
            put(folder, gather(((name, t) for (name, _), t in filmed(no, take).items() if take == own or name.split('--')[-1].startswith('incident-')), f'{home}/'))
    write_metadata(folder, B8.TITLE + ' · 완성본', '', extra_rules=B8.RULES, readme_file=False)
    return folder


def edit(path, changes):
    """파일의 글을 잠깐 바꿔 둔다 → 바꾸기 전의 바이트(되돌릴 때 그대로 쓴다)."""
    before = path.read_bytes()
    new = before.decode('utf-8')
    for after, old, put_in in changes:
        at = new.index(old, new.index(after))
        new = new[:at] + put_in + new[at + len(old):]
    path.write_bytes(new.encode('utf-8'))
    return before


def walk(no, folder, say=print):
    """학생이 가이드대로 하는 일을 처음부터 끝까지 한다(키 없이) → 쓴 답 기록의 열쇠들(차례마다 따로 둔 것은 뺀다). 답 기록에 없는 걸음이 나오면 멈춘다."""
    used, kept, back = set(), len(list((folder / B5_RESPONSES).glob('*.json'))), None
    logs = lambda: {p: p.read_bytes() for p in (folder / TRACE).glob('*.json')}
    needs_server = any(isinstance(s, list) and s[0] in ('request', 'approve', 'registered') for s in STAGES[no]['steps'])
    serving = B6.RequestServer(folder.parent / B8.SYSTEM) if needs_server else contextlib.nullcontext()
    try:
        with serving:
            code, text = B5.run_lab(folder, 'load')
            if code:
                raise RuntimeError(f'{no} load 실패\n{text[-1500:]}')
            if page := STAGES[no].get('page'):
                code, text = B5.run_lab(folder, 'show', '--no-open')
                if code or not any(x.startswith('화면: ') and x.endswith(f'/{page}') for x in text.splitlines()):
                    raise RuntimeError(f'{no} show — 앞 편의 화면 {page}이 열리지 않습니다\n{text[-1500:]}')
                say(f'  show · {page}')
            for step in STAGES[no]['steps']:
                if step[0] == 'codex':
                    shutil.copytree(folder.parent / f'codex-{step[1]}', folder, dirs_exist_ok=True)
                    say(f'  codex-{step[1]}')
                    continue
                if step[0] == 'check':
                    say(compared(f'  {step[1]}', [(folder / f, TAKES / step[1] / '랩사본' / f) for f in step[2]]))
                    continue
                if step[0] in ('wrong', 'undo'):
                    if step[0] == 'wrong':
                        back = folder / step[1], edit(folder / step[1], step[2])
                    else:
                        back[0].write_bytes(back[1])
                    say(f'  {step[0]} {back[0].name}')
                    continue
                blocked, args = step[-1] == '!', [a for a in step if a != '!']      # 「!」 = 막혀야 맞는 명령(실전반 — 제 이름만 대고 승인하기)
                before = logs()
                code, text = B5.run_lab(folder, *args, '--no-open')
                name = next(a for a in args if not a.startswith('--') and a != '2026-12-03')
                traces = [t for t in (json.loads(data) for p, data in logs().items() if before.get(p) != data) if t['request']['answers'] == 'kept']      # 이 명령이 새로 남긴 실행 기록
                if '--no-fix' not in args and not (name == 'investigate' and len(args) > 1):      # 답 기록을 따로 두는 명령(aside)
                    used |= {x['request_key'] for t in traces if not SLOT.search(t['run']) for x in t['steps'] if x.get('request_key')}
                bad = [f'{t["run"]}: {t["stopped"]["reason"]}' for t in traces if t['stopped']['reason'] != 'answered']
                if bool(code) != blocked or bad or (name in ASKS and not traces):
                    raise RuntimeError(f'{no} {" ".join(args)} — 끝 코드 {code}, 멈춘 것 {bad}, 실행 기록 {len(traces)}\n{text[-2500:]}')
                say(f'  {" ".join(args)[:70]} · 실행 {len(traces)}개' + (' · 막힘(맞다)' if blocked else '') + ''.join(f'\n      {x.strip()}' for x in text.splitlines() if re.search(r'초(?:\(|$| 걸)|번 맞음|썼고', x)))
            if (n := len(list((folder / B5_RESPONSES).glob('*.json')))) != kept:
                raise RuntimeError(f'{no}: 답 기록 수가 {kept} → {n}로 바뀌었습니다(키 없이 돌렸는데 기록이 늘었다).')
    finally:
        gone = B5.remove_lab_db(folder)
        say(f'  지운 랩 DB {gone}')
    return used


def compared(name, pairs):
    """[(지금 파일, 녹화의 파일)]을 견준 한 줄 — 다르면 다른 줄도 몇 개 보인다."""
    out = []
    for now, then in pairs:
        a, b = settled(now), settled(then)
        if a != b:
            lines = [x for x in difflib.unified_diff(b.splitlines(), a.splitlines(), n=0, lineterm='') if x[:1] in '+-' and x[:3] not in ('+++', '---')]
            out += [f'      {now.name} 다른 줄 {len(lines)}개(- 녹화 · + 지금)'] + [f'        {x[:260]}' for x in lines[:8]]
    return f'{name}과 같은 결과' if not out else '\n'.join([f'{name}과 다른 결과 — 눈으로 견준다', *out])


def settled(path):
    """견줄 글 — 걸린 초와 시각은 돌릴 때마다 다르다."""
    text = path.read_text(encoding='utf-8')
    return re.sub(r'"(?:걸린 초|초|때|written_at|seconds|wall_seconds|started_at|쓰는 데|확인하는 데)": [^,\n}]+', '', text)


def build(no, dest, starter):
    s, course = STAGES[no], STAGES[no].get('course', '통합반')
    where = Path(dest) / course / no
    if where.exists():
        raise SystemExit(f'{where}가 이미 있습니다 — 다른 --dest를 줍니다.')
    print(f'══ {no} — 녹화 때의 답으로 한 바퀴')
    trial = start_folder(no, starter, where / '시험')
    shutil.copytree(KEPT / ANSWERS / B8.NAME / B5_RESPONSES, trial / B5_RESPONSES, dirs_exist_ok=True)      # 8-6은 차례마다 나눈 답(m1 · m2)이 벌써 들어 있다
    then = filmed(no)      # 그 편을 찍을 때 받은 답을 위에 얹는다 — 뒤에 같은 글을 또 보내면(8-6에서 같은 밤의 보고서를 다시 쓴다) 쌓아 둔 답 기록에는 나중 답만 남는다
    apart = filmed(no, s['aside'][1]) if s.get('aside') else {}
    put(trial, gather((name, t) for (name, at), t in then.items() if (name, at) not in apart))
    used = walk(no, trial)
    ends = {(name, t['final_answer']) for (name, _), t in then.items()}
    other = [p.name for p in (trial / TRACE).glob('*.json') if not SLOT.search(p.stem) and (t := json.loads(p.read_bytes()))['request']['answers'] == 'kept' and (p.name, t['final_answer']) not in ends]
    print('  에이전트의 마지막 답이 모두 녹화와 같다' if not other else f'  녹화와 다르게 답한 실행 {other}')
    base, files = s['same']
    print(compared(f'  {base}', [(trial / f, KEPT / base / B8.NAME / f) for f in files]))
    folder = start_folder(no, starter, where / '완성본')
    for key in sorted(used):
        put(folder, {f'{B5_RESPONSES}/{key}.json': (trial / B5_RESPONSES / f'{key}.json').read_bytes()})
    names = [B8.NAME, *B8.SIBLINGS, *(f'codex-{n}' for n in range(1, len(s['codex']) + 1))]
    entries = [(f'{n}/{p.relative_to(folder.parent / n).as_posix()}', p.read_bytes()) for n in names for p in student_files(folder.parent / n, PRIVATE)]
    archive = write_zip(where / f'{B8.NAME}-{no.removesuffix("-plus")}-completed.zip', entries)
    print(f'  {archive.name} · {archive.stat().st_size / 1e6:.1f}MB · 답 기록 {len(used)}개 — 새 폴더에 풀어 다시 돌린다')
    fresh = where / '새폴더'
    with zipfile.ZipFile(archive) as z:
        z.extractall(fresh)
    if any(p.name == '.env' for p in fresh.rglob('.env')):
        raise RuntimeError(f'{archive}: 완성본에 .env가 있습니다.')
    again = walk(no, fresh / B8.NAME, say=lambda x: None)
    if again != used or [f for f in files if settled(fresh / B8.NAME / f) != settled(trial / f)]:
        raise RuntimeError(f'{no}: 새 폴더에서 돌린 결과가 지을 때와 다릅니다.')
    for p in (where / '시험', where / '완성본', fresh):
        shutil.rmtree(p)
    print(f'  새 폴더에서도 같다 · sha256 {sha256(archive)[:12]}')
    return archive


def publish(no, dest):
    course = STAGES[no].get('course', '통합반')
    made = Path(dest) / course / no / f'{B8.NAME}-{no.removesuffix("-plus")}-completed.zip'
    home = ROOT / f'workspace/강의제작/산출물/{course}/실습/08회차/완성본'
    home.mkdir(parents=True, exist_ok=True)
    shutil.copy2(made, home / made.name)
    print((home / made.name).relative_to(ROOT).as_posix(), sha256(home / made.name)[:12])


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('stage', choices=[*STAGES, 'all'])
    p.add_argument('--dest', required=True)
    p.add_argument('--publish', action='store_true')
    a = p.parse_args()
    picked = list(STAGES) if a.stage == 'all' else [a.stage]
    if a.publish:
        for no in picked:
            publish(no, a.dest)
    else:
        first = Path(a.dest) / '받은판' / B8.NAME
        if not first.exists():
            B8.build(first)
        for no in picked:
            build(no, a.dest, first)
