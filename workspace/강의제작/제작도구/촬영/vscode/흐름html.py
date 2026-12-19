"""웹 VS Code 편의 흐름 HTML — 녹화 전에 사용자에게 화면 흐름을 확인받는 한 장, 대본을 쓴 뒤에는 음성 전에 찍힌 화면과 완성 대본을 묶은 한 장(영상_실습 길 13).
언제: 단계표 · 리허설 · 랩 시험(가이드 부탁 그대로)을 마친 편을 찍기 전에, 그리고 대본을 윤문까지 마친 뒤 음성을 사기 전에. 이미 찍은 구간이 있으면 그 화면과 실제 답도 함께 넣는다.
사용(저장소 루트에서, PYTHONUTF8=1):
  <py> workspace/강의제작/제작도구/촬영/vscode/흐름html.py <출력.html> <편 폴더>[=<시험 기록 폴더>] … [--take <구간>=<take 폴더> …]
       [--대본 <편 폴더 이름>=<대본.md> …] [--codex <CODEX_HOME>] [--제목 "<글>"] [--사진편 <사진 폴더>=<대본.md> …] [--그림밖]
  <py> workspace/강의제작/제작도구/촬영/vscode/흐름html.py --자가시험
- --그림밖: 그림을 HTML 안에 넣지 않고 <출력 이름>_그림/ 폴더의 JPEG로 두고 상대 주소로 가리킨다(데스크톱 앱 브라우저가 600KB쯤 넘는 HTML을 열지 못한다 — 그림밖으로).
- --사진편: 웹 VS Code 밖이라 녹화하지 않고 실제 화면 사진으로 보이는 편(포털 구간처럼)을 명령줄에서 편 폴더 인자들과 섞어 준 차례 그대로 그 자리에
  싣는다(06 편 폴더들 뒤 · 07 편 폴더 앞에 주면 그 사이에 실린다 — 수업에서 보는 차례). 장마다 그 장의 조작 칸에 적힌 사진
  (그 폴더 안 이름)을 위에, 대본을 아래에 놓는다. 대본 「# 촬영 본문 끝」 아래에 「### 큐마다 화면」 표(| 큐 | 그림 이름, … |)가 있으면
  그 표를 따라 같은 화면이 이어지는 큐를 한 장면으로 묶어 장면마다 그 그림을 위에 놓는다(포털 대본 꼴). 사진이 폴더에 없거나 장이 없거나 표와
  대본의 큐가 다르면 멈춘다. 편 폴더 없이 이것만 주어도 된다.
- 편 폴더의 단계표.md 한 장에서 장 · 구간 · 줄을 읽고(표 · 부탁 글 · Browser 글은 녹화 실행기 촬영도구/단계실행.mjs의 표읽기 · 부탁글 · 브라우저글을
  그대로 부른다 — 녹화가 읽는 글과 같은 글), 구간마다 하는 일(줄을 쉬운 말로), 까닭 · 강사가 말할 요지(단계표의 「> 까닭:」 · 「> 요지:」 줄, 맨 위
  「> 편 요지:」 — 작업자가 쓴다, 실행기는 읽지 않는다), 보낼 부탁 글을 놓는다. 「> 물음:」 줄(사용자가 골라야 할 흐름)은 편 맨 위 「판단해 주실 곳」에 모은다.
- 시험 기록 폴더(실습시작/reference/session2_guide_requests_trial.py · session2_graph_guide_requests_trial.py가 쓴 record.json과
  turnNN.prompt.txt · turnNN.answer.txt)를 주면, 가이드 절마다 n째 부탁 · 명령과 Browser 쿼리 · 질문 쿼리에 그 시험의 답 · 출력 · 결과를 붙인다.
  부탁 · 명령 뒤에 시험이 잰 것(랩 DB 개수 · 맞는 답 표 견줌 — 기록의 칸 이름은 옛 「기대 답」 · ask 뒤 맞는 답 표와 랩 DB 줄 견줌)은 그 부탁 · 명령에 붙이고, 시험이 건너뛴 부탁(「보내지 않음」)은 세지 않는다. 시험 때 보낸 글이 지금 부탁 글과 다르면 둘 다 보인다.
  명령 기록에 「결과 화면」(그 명령 뒤에 남긴 output/result.html 사본의 파일 이름 — session3_guide_requests_trial.py가 쓴다)이 있으면, 그 칸이 없는
  2회차 시험 기록이면 돌린 명령마다 남긴 사본 run<NN>_result.html(NN = 돌린 명령의 차례, session2_guide_requests_trial.py)이 있으면, 그 뒤 결과 화면을
  여는 구간(둘째 페이지 「- 페이지: 1」 · 머리 「- 결과 화면:」)에 바로 앞 명령의 그 화면을 그대로 넣는다(영상_실습 길 13 — 단계마다 위에 화면, 아래에 대본).
  부탁 기록에 「바뀐 파일 사본」({랩 안 경로: 시험 폴더의 사본 이름})이 있으면 그 답 아래에 바뀐 파일의 글을 접어 싣는다(편집기에서 여는 그 글).
  즉석 부탁(표의 「### 즉석 부탁」 — 녹화에서 답을 보고 보내는 보강)은 시험에서 같은 글을 보냈으면 그 답을 싣고, 글이 다르면 같은 절에서 부탁 글 번호가
  가리키지 않는 시험 턴(시험이 강사 몫으로 보낸 판정 말 · 보강)과 즉석 부탁의 차례로 짝지어 시험 때 글 · 「지금 글과 다름」 · 답을 싣는다. 짝도 없으면
  「시험 때는 보내지 않았다」고 밝히며, 그 단계에서 그 뒤에 치는 명령도 「돌리지 않았다」로 싣는다(그 단계 밖에서 시험 기록에 없는 명령은 그대로 멈춘다).
- --take: 이미 찍은 구간이면 그 녹화의 첫 화면 · 부탁을 보내기 직전 · 답이 선 화면 · 끝 화면을 넣고, --codex가 있으면 그 녹화가 보낸 부탁의 실제 답
  (<CODEX_HOME>/sessions · archived_sessions의 rollout 가운데 보낸 글 머리를 품은 것의 task_complete)을 붙인다. take가 있는 구간에는 시험 기록을 붙이지 않는다
  (찍힌 화면과 실제 답이 시험을 대신한다).
- --대본: 그 편 폴더(이름으로 가리킨다)의 구간마다 대본의 말과 조작 칸(큐만들기.py의 큐목록 — 큐 파일과 같은 구간 나눔)을 싣고, 장 제목은 대본의 「## N. …」를 쓴다.
  대본을 준 편은 화면과 대본만 싣는다 — 하는 일 · 까닭 · 요지 · 판단해 주실 곳 · 시험 기록 줄 · 시험 때 글과 같음/다름 · 바뀐 파일 접기 · 시험이 잰 것은 싣지 않고
  (사용자 2026-12-09 「html 은 그냥 장, 대본만 있으면됨」), 구간마다 화면 쪽(찍힌 화면 · 부탁 글과 답 · 터미널 · Browser · 결과 화면)을
  위에, 대본을 아래에 놓는다. 대본에만 있는 구간(단계표 밖 장면 — 웹 VS Code 밖의 데스크톱 사진 장면, 실행기에 낱말이 없는 조작 장면)은
  표의 「> 표 밖 <구간>: <까닭>」 줄이 있어야 싣되 말만 싣고(까닭은 제작 사정이라 싣지 않는다), 그 줄이 없거나 단계표의 구간이 대본에 없으면 멈춘다.
- 멈추는 때: 대본을 주지 않은 편의 구간에 「> 까닭:」 · 「> 요지:」가 없음, 부탁 줄의 번호가 부탁 글에 없음, 시험 기록의 부탁 수와 turn 파일 수가 다름,
  시험 기록에서 그 절의 그 부탁 · 명령 · 쿼리를 찾지 못함, take에 프레임이나 timing.json이 없음, 단계표의 구간이 대본에 없음, 대본에만 있는 구간에
  「> 표 밖」 줄이 없음, 대본을 읽지 못함 — 모두 그 자리를 대며.
- 자가시험: 까닭 줄을 뺀 표 · turn 파일 하나를 지운 시험 기록 · 다른 글로 보낸 시험이 각각 멈추거나 「다름」으로 잡히고, 깨뜨리지 않은 입력은 지나가는지,
  한 대화의 둘째 부탁이 둘째 답을 받는지, 구간마다 대본의 말이 실리고 구간 하나가 빠진 대본은 멈추는지, 대본에만 있는 구간은 「> 표 밖」 줄이 없으면
  멈추고 있으면 그 까닭과 말이 실리는지, 글이 다른 즉석 부탁이 같은 절의 강사 몫 시험 턴에 짝지어 「다름」으로 실리는지 본다.
"""
import base64
import html
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict, namedtuple
from datetime import datetime
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
TOOL = HERE / '촬영도구'
ROOT = HERE.parents[4]
sys.path.insert(0, str(HERE))
from 큐만들기 import 큐목록  # noqa: E402 — 대본의 구간 나눔을 큐 파일과 같은 셈으로 읽는다
sys.path.insert(0, str(HERE.parents[1] / '검사'))
from 확인꼴 import 머리, 바탕  # noqa: E402 — 두 확인 HTML 도구가 함께 쓰는 글꼴과 바탕 모양
from 초안html import CSS as 초안CSS, VOTE, SCRIPT  # noqa: E402 — 확인 페이지의 「좋음 · 다시」 단추 · 메모 칸 · 의견 모아 복사(공통 C-5)
NODE = r"""
import {pathToFileURL} from 'node:url';
const [tool, table] = process.argv.slice(1);
const m = await import(pathToFileURL(tool + '/단계실행.mjs').href);
const t = m.표읽기(table);
const v = o => Object.fromEntries(Object.entries(o).map(([k, x]) => [k, x.v]));
const segs = [...t.segs.values()].map(s => ({name: s.name, meta: v(s.meta),
  rows: s.rows.map(r => ({n: r.n, guide: r.guide, kind: r.kind, target: r.target, shape: r.shape}))}));
const needBrowser = segs.some(s => s.rows.some(r => r.kind === 'Browser 넣기' && !r.target.startsWith('파일 ')));
process.stdout.write(JSON.stringify({meta: v(t.meta), segs, asks: m.부탁글(t) ?? {}, browser: needBrowser ? m.브라우저글(t) : {}}));
"""
SKIP = ('Codex 입력칸 누르기', '엔터', '실행 기다림', '짚기 지움', '구간 끝', '쉼', '터미널 기다림', '대화 기다림')
SCREEN = {'0': '웹 VS Code', '1': '결과 화면'}


class 멈춤(Exception):
    pass


norm = lambda s: re.sub(r'\s+', ' ', s or '').strip()


def 표(table):
    r = subprocess.run(['node', '--input-type=module', '-e', NODE, str(TOOL), str(table)], capture_output=True, encoding='utf-8')
    if r.returncode:
        raise 멈춤(f'{table}: 단계표를 읽지 못함 — {r.stderr.strip()[-600:]}')
    return json.loads(r.stdout)


def 번호맞춤(d, table):
    """부탁 글을 대본 「### 부탁 글」(① ② …)에서 읽은 단계표 → 부탁 번호를 가이드 꼴 「<절>-<그 절 몇째>」로 바꾼 같은 표. 절은 그 부탁 줄의 가이드 칸(흐름 단계 —
    시험 기록의 「단계」와 같은 이름), 몇째는 표 차례로 그 절에 처음 나온 차례다. 가이드(.html) 번호 · 즉석 부탁(즉N)은 그대로 둔다. 가이드 칸이 빈 부탁 줄은 멈춘다."""
    seen, rename = Counter(), {}
    for s in d['segs']:
        for r in s['rows']:
            if r['kind'] != '부탁':
                continue
            key = r['target'].split()[0]
            if '-' in key or key.startswith('즉') or key in rename:
                continue
            sec = (r['guide'] or '').split('-')[0].split()[0] if (r['guide'] or '').strip() else ''
            if not sec:
                raise 멈춤(f'{table}: 구간 {s["name"]} 줄 {r["n"]}의 부탁 {key}에 가이드 칸(흐름 단계)이 없음 — 대본 번호를 시험 기록에 짝지을 절을 모른다')
            seen[sec] += 1
            rename[key] = f'{sec}-{seen[sec]}'
    if not rename:
        return d
    for s in d['segs']:
        for r in s['rows']:
            if r['kind'] == '부탁':
                head, _, tail = r['target'].partition(' ')
                r['target'] = rename.get(head, head) + (' ' + tail if tail else '')
    d['asks'] = {rename.get(k, k): v for k, v in d['asks'].items()}
    return d


def 표글(table):
    """단계표 md에서 실행기가 읽지 않는 것: 제목 · 장 · 「> 편 요지:」 · 구간마다 「> 까닭:」 「> 요지:」, 어디서든 「> 물음:」(사용자가 고를 것)과
    「> 표 밖 <구간>: <까닭>」(대본에만 있는 구간을 왜 단계표 밖에 두었는지 — 데스크톱 사진 장면 · 실행기 낱말이 없는 장면처럼 까닭이 구간마다 다르다)."""
    title, ep, ch, cur, notes, asks, outside = '', '', '', None, {}, [], {}
    for no, line in enumerate(Path(table).read_text(encoding='utf-8').splitlines(), 1):
        if line.startswith('# '):
            title = re.sub(r'\s*단계표\s*$', '', line[2:].strip())
        elif m := re.match(r'^> 편 요지:\s*(.+)', line):
            ep = m[1]
        elif m := re.match(r'^> 물음:\s*(.+)', line):
            asks.append((cur, m[1]))
        elif m := re.match(r'^> 표 밖 (\S+):\s*(.+)', line):
            outside[m[1]] = m[2]
        elif m := re.match(r'^## (?!#)(.+)', line):
            ch, cur = m[1].strip(), None
        elif m := re.match(r'^### 구간 (\S+)', line):
            cur = m[1]
            notes[cur] = {'장': ch, 'line': no}
        elif line.startswith('### '):
            cur = None
        elif cur and (m := re.match(r'^> (까닭|요지):\s*(.+)', line)):
            notes[cur][m[1]] = m[2]
    return title, ep, notes, asks, outside


def 까닭요지(table, notes):
    """대본이 없는 편은 구간마다 작업자가 쓴 까닭 · 요지를 싣는다 — 빠지면 멈춘다."""
    for name, n in notes.items():
        for k in ('까닭', '요지'):
            if not n.get(k):
                raise 멈춤(f'{table}:{n["line"]}: 구간 {name}에 「> {k}: …」 줄이 없음 — 대본 없이 만드는 흐름 HTML은 작업자가 쓴 까닭 · 요지를 싣는다')


ENV_COPY = re.compile(r'(?:Copy-Item|cp|copy)\s+\.env\.example\s+\.env')   # 키 넣는 장면에서 터미널로 .env를 만드는 명령


def 시험(folder):
    """시험 기록 → {('부탁', 절, n): …, ('명령', 절, 글): [출력 …], ('Browser', 절): [쿼리 …], ('질문', 절, 번호): 항목}."""
    folder = Path(folder)
    rec = json.loads((folder / 'record.json').read_text(encoding='utf-8'))
    turns = sorted(folder.glob('turn*.prompt.txt'))
    asks = [x for x in rec if '부탁' in x and '보내지 않음' not in x]   # 「보내지 않음」 — 시험이 조건을 보고 건너뛴 부탁(graph 시험의 CAUSE), turn 파일이 없다
    if len(asks) != len(turns):
        raise 멈춤(f'{folder}: 시험 기록의 부탁 {len(asks)}개와 turn 파일 {len(turns)}개가 다름')
    # 명령 뒤 결과 화면: 기록의 「결과 화면」 칸(3회차 시험)이 있으면 그것을, 없으면 2회차 시험이 실행한 명령마다 남긴 사본 run<NN>_result.html(NN = 돌린 명령의
    # 차례 — 「돌리지 않음」은 세지 않는다)을 쓴다. 돌린 명령보다 번호가 큰 사본은 기록과 어긋난 것이라 멈춘다
    keyed = any('결과 화면' in x for x in rec if '명령' in x)
    runs = {} if keyed else {int(m.group(1)): p.name for p in folder.glob('run*_result.html') if (m := re.fullmatch(r'run(\d+)_result\.html', p.name))}
    ran = sum('명령' in x and '돌리지 않음' not in x for x in rec)
    if runs and max(runs) > ran:
        raise 멈춤(f'{folder}: 결과 화면 사본 run{max(runs):02d}_result.html이 있는데 기록에서 돌린 명령은 {ran}개')
    idx, n_ask, k, n_run, last = defaultdict(list), Counter(), 0, 0, None
    for x in rec:
        sec = x.get('단계', '').replace(' ', '')   # 「실전반 덧붙임」 같은 이름 단계 — 단계표 가이드 칸은 빈칸 없이 적는다(가이드 칸은 빈칸 앞까지 읽힌다)
        if '부탁' in x and '보내지 않음' in x:
            continue
        if '부탁' in x:
            n_ask[sec] += 1
            k += 1
            t = folder / f'turn{k:02d}'
            files = {}
            for path, name in (x.get('바뀐 파일 사본') or {}).items():   # 그 부탁 뒤 Codex가 바꾼 파일의 내용(session3_guide_requests_trial.py가 남긴다)
                if not (folder / name).is_file():
                    raise 멈춤(f'{folder}: 기록이 가리킨 바뀐 파일 사본 {name}이 없음({sec}절 {x["부탁"]})')
                files[path] = (folder / name).read_text(encoding='utf-8')
            last = {'이름': x['부탁'], 'prompt': Path(f'{t}.prompt.txt').read_text(encoding='utf-8'),
                    'answer': Path(f'{t}.answer.txt').read_text(encoding='utf-8'), 'turn': t.name, '뒤': [], '파일': files}
            idx[('부탁', sec, n_ask[sec])] = last
        elif '명령' in x:
            n_run += '돌리지 않음' not in x
            shot = x.get('결과 화면') if keyed else runs.get(n_run) if '돌리지 않음' not in x else None
            if shot and not (folder / shot).is_file():
                raise 멈춤(f'{folder}: 기록이 가리킨 결과 화면 {shot}이 없음({sec}절 「{x["명령"]}」)')
            last = {'출력': x.get('출력', []), '끝 코드': x.get('끝 코드'), '뒤': [],
                    '화면': (folder / shot).read_text(encoding='utf-8') if shot else None}
            idx[('명령', sec, x['명령'].replace('"', ''))].append(last)   # 시험 도구는 명령을 따옴표 없이 적는다(낱말을 이어 붙임) — 단계표는 학생이 치는 그대로 따옴표를 붙인다
        elif '키' in x:   # 키 한 줄 넣기(시험은 fill_lab_env.sh로 .env를 만들어 채운다 — 단계표의 .env 복사 명령이 이 걸음에 짝지어진다)
            idx[('키', sec)].append({'글': x['키']})
        elif 'Browser' in x:
            idx[('Browser', sec)] += x['Browser']
        elif '질문 쿼리' in x and '질문' in x['질문 쿼리']:
            idx[('질문', sec, x['질문 쿼리']['질문'])] = x['질문 쿼리']
        elif '질문 쿼리' in x and last is not None:   # graph 시험: ask 명령 뒤 질문 · 물을 값마다 맞는 답과 랩 DB 줄을 견준 것 — 그 명령에 붙인다
            last['뒤'].append(x)
        elif ('개수' in x or '기대 답' in x) and last is not None:
            last['뒤'].append(x)
    return idx


def 답찾기(codex, take):
    """take가 보낸 부탁(보냄.json)의 실제 답 — 보낸 글 머리로 시작하는 사용자 차례(보낸 때보다 2분 넘게 앞서지 않은 것)를 찾아
    그 차례 바로 뒤의 task_complete를 돌려준다. 한 대화에 부탁이 여럿이면 차례마다 답이 다르다(첫 task_complete를 집으면 다른 차례의 답이 섞인다).
    보낸 때보다 6시간 넘게 앞선 파일은 보지 않는다."""
    sent = json.loads((Path(take) / '보냄.json').read_text(encoding='utf-8'))
    head, since = sent['head'][:24], sent['since'] - 120 * 1000
    files = sorted([*Path(codex, 'sessions').rglob('rollout-*.jsonl'), *Path(codex, 'archived_sessions').rglob('rollout-*.jsonl')],
                   key=lambda p: p.stat().st_mtime, reverse=True)
    for f in files:
        if f.stat().st_mtime * 1000 < sent['since'] - 6 * 3600 * 1000:
            break
        txt = f.read_text(encoding='utf-8', errors='replace')
        if head not in txt:
            continue
        found = False
        for line in txt.splitlines():
            o = json.loads(line)
            p = o.get('payload') or {}
            if o.get('type') == 'response_item' and p.get('role') == 'user':
                said = ''.join(c.get('text', '') for c in p.get('content') or [] if isinstance(c, dict))
                ms = datetime.fromisoformat(o['timestamp'].replace('Z', '+00:00')).timestamp() * 1000 if o.get('timestamp') else 0
                if head in said[:300] and ms >= since:
                    found = True
            elif found and o.get('type') == 'event_msg' and p.get('type') == 'task_complete':
                return p.get('last_agent_message') or ''
    raise 멈춤(f'{take}: 보낸 부탁 「{head}…」의 답을 {codex}에서 찾지 못함')


def 프레임(take):
    take = Path(take)
    if not (take / 'timing.json').exists() or not (take / 'frames.jsonl').exists():
        raise 멈춤(f'{take}: timing.json이나 frames.jsonl이 없음 — 녹화(rec)한 take를 준다')
    timing = json.loads((take / 'timing.json').read_text(encoding='utf-8'))
    fr = [json.loads(l) for l in (take / 'frames.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    if not fr:
        raise 멈춤(f'{take}: 프레임이 없음')
    at = lambda ms: max((f for f in fr if f['time'] <= ms), key=lambda f: f['time'], default=fr[0])
    picks = [('처음 화면', fr[0])]
    for a in timing['anchors']:
        if a['kind'] == 'submit':
            picks.append(('부탁을 보내기 직전', at(int(a['rec']) - 120)))
        elif a['kind'] == 'answer_done':   # 답이 다 선 때 — 녹화가 글 지도를 남기려고 답을 굴리기(맞출 때 빠짐) 바로 앞
            picks.append(('답이 선 화면', at(int(a.get('seen', a['rec'])))))
    picks.append(('끝 화면', fr[-1]))
    out = []
    for label, f in picks:
        im = Image.open(take / f['file']).convert('RGB')
        im.thumbnail((800, 450))
        b = io.BytesIO()
        im.save(b, 'JPEG', quality=78)
        out.append((label, base64.b64encode(b.getvalue()).decode()))
    return out, timing


def 하는일(seg, asks):
    """표 줄 → 쉬운 말 목록. 부탁은 번호마다 한 줄, 기다림 · 지움 · 끝은 뺀다."""
    out, sent = [], set()
    if seg['meta'].get('Browser 화면'):
        out.append('Neo4j Browser를 연다')
    if seg['meta'].get('결과 화면'):
        out.append('결과 화면을 연다')
    for r in seg['rows']:
        k, t = r['kind'], r['target'] or ''
        q = re.findall(r'「([^」]*)」', t)
        if k in SKIP:
            continue
        if k == '부탁':
            key = t.split()[0]
            if key not in asks:
                raise 멈춤(f'구간 {seg["name"]} 줄 {r["n"]}: 부탁 {key}가 부탁 글에 없음')
            if key not in sent:
                sent.add(key)
                out.append(f'부탁 <b>{html.escape(key)}</b>를 말하면서 써서 보낸다')
            continue
        out.append({
            '폴더 펴기': lambda: f'탐색기에서 <code>{html.escape(t)}</code> 폴더를 편다',
            '파일 열기': lambda: f'<code>{html.escape(t)}</code>을 연다',
            '짚기': lambda: f'짚는다 — {html.escape(t)}',
            '새 대화': lambda: 'Codex 새 대화를 연다',
            '답 기다림': lambda: '답을 기다린다',
            '새 터미널': lambda: '새 터미널을 연다',
            '명령': lambda: f'터미널에 <code>{html.escape(q[0] if q else t)}</code>를 친다',
            '대화': lambda: f'대화에 <code>{html.escape(q[0] if q else t)}</code>라고 적어 보낸다',
            '대화 답': lambda: f'문제에 <code>{html.escape(q[0] if q else t)}</code>라고 답한다',
            'F5': lambda: '결과 화면을 새로 고친다(F5)',
            '편집기 찾기': lambda: f'「{html.escape(q[0] if q else t)}」 줄로 간다',
            'Browser 연결': lambda: 'Browser에 연결한다',
            'Browser 넣기': lambda: f'Browser 입력칸에 쿼리를 넣는다 — {html.escape(t)}',
            'Browser 실행': lambda: '쿼리를 실행한다',
        }.get(k, lambda: html.escape(f'{k} {t}'.strip()))())
    return out


def 표그림(rows, head=None):
    th = ('<tr>' + ''.join(f'<th>{html.escape(str(h))}</th>' for h in head) + '</tr>') if head else ''
    tr = ''.join('<tr>' + ''.join(f'<td>{html.escape(str(c))}</td>' for c in r) + '</tr>' for r in rows)
    return f'<table class="t">{th}{tr}</table>'


def 답글(s):
    s = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', s)   # 파일 링크는 이름만
    return f'<pre class="ans">{html.escape(s.strip())}</pre>'


def 뒤그림(xs):
    out = []
    for x in xs:
        if '개수' in x:
            d = x['랩 DB']
            out.append(f'<div class="sub">시험이 센 랩 DB 개수({html.escape(x["개수"])})</div>' + 표그림([list(d.values())], list(d.keys())))
        elif '기대 답' in x:
            rows = [[k, v.get('참값 줄'), v.get('적은 줄'), '같음' if v.get('뜻이 같음') else '다름'] for k, v in x['견줌'].items()]
            out.append('<div class="sub">시험이 원자료 참값과 견준 맞는 답 표</div>' + 표그림(rows, ['질문 · 물을 값', '참값 줄', '적은 줄', '뜻']))
        elif '질문 쿼리' in x:
            rows = [[k, v.get('참값 줄'), v.get('꺼낸 줄'), '같음' if v.get('같음') else '다름'] for k, v in x['질문 쿼리'].items() if isinstance(v, dict) and '참값 줄' in v]
            out.append('<div class="sub">시험이 맞는 답 표와 랩 DB가 돌려준 줄을 견준 것</div>' + 표그림(rows, ['질문 · 물을 값', '맞는 답 줄', '랩 DB 줄', '견줌']))
    return ''.join(out)


def 행(label, body):
    return f'<div class="row"><div class="lab">{label}</div><div>{body}</div></div>'


def 대본그림(lines):
    """구간의 대본 큐 → 강사가 하는 말만 문단으로. 큐 번호 · 조작 칸은 싣지 않는다 — 작업자끼리 쓰는 메모라(공통 C-5, 사용자 「html 은 그냥 장, 대본만 있으면됨」)."""
    return '<div class="script">' + ''.join(f'<p class="line">{html.escape(c["text"])}</p>' for c in lines) + '</div>'


def 파일그림(got):
    """부탁 뒤 Codex가 바꾼 파일 — 편집기에서 여는 그 글 그대로(접어 둔다)."""
    return ''.join(f'<details class="file"><summary>Codex가 바꾼 파일 {html.escape(p)}</summary><pre class="term">{html.escape(t)}</pre></details>'
                   for p, t in got.get('파일', {}).items())


def 결과그림(page):
    """시험 때 남긴 결과 화면(한 장짜리 HTML) — 다른 글에 섞이지 않게 iframe 안에 그대로 띄운다."""
    return f'<iframe class="shot" sandbox="allow-scripts" srcdoc="{html.escape(page, quote=True)}"></iframe>'


def 구간(seg, note, d, idx, used, take, codex, lines=None, 화면들=None):
    """구간 하나. 대본을 준 편은 화면 쪽(찍힌 화면 · 부탁과 답 · 터미널 · Browser · 결과 화면)을 위에, 대본을 아래에 놓는다(영상_실습 길 13).
    화면들은 편 하나에서 이어 쓰는 칸 — 명령마다 그 뒤 결과 화면을 「last」에 두고, 결과 화면을 여는 구간이 그것을 싣는다."""
    asks, browser = d['asks'], d['browser']
    화면들 = {} if 화면들 is None else 화면들
    final = lines is not None   # 대본을 준 편 — 화면과 대본만 싣는다(시험 정보 · 접기 · 잰 것은 싣지 않는다)
    screen = ('Neo4j Browser' if seg['meta'].get('Browser 화면') or any(r['kind'].startswith('Browser') for r in seg['rows'])
              else SCREEN.get(seg['meta'].get('페이지', '0'), '둘째 화면'))
    # 대본을 준 편은 구간 이름을 보이지 않는다(공통 C-5 — 구간 · 큐 번호는 제작 메모). 의견 복사가 쓰는 자리 표시(data-card)에만 남는다
    parts = [f'<div class="seg" id="{seg["name"]}"><h4>{"" if final else seg["name"] + " "}<span class="scr">{screen}</span></h4>']
    if lines is None:
        head = [행('하는 일', '<ol>' + ''.join(f'<li>{x}</li>' for x in 하는일(seg, asks)) + '</ol>'),
                행('까닭', f'<p>{html.escape(note["까닭"])}</p>'),
                행('강사가 말할 요지', f'<p class="say">{html.escape(note["요지"])}</p>')]
    else:
        head = [대본그림(lines)]
    pic = seg['meta'].get('그림 화면')
    if pic and not take:   # 웹 VS Code 밖 그림 위에 펜 그림 · 글상자를 그리는 둘째 페이지 구간(머리 「- 그림 화면:」) — 그 바탕 그림이 이 구간의 화면이다
        p = Path(pic)
        if not p.is_file():
            raise 멈춤(f'{seg["name"]}: 단계표 머리의 그림 화면 {pic}이 없음')
        parts.append(행('화면', f'<figure class="wide"><img src="data:image/{"png" if p.suffix.lower() == ".png" else "jpeg"};base64,'
                              f'{base64.b64encode(p.read_bytes()).decode()}" onclick="this.classList.toggle(\'big\')"></figure>'))
    elif idx is not None and not take and (seg['meta'].get('페이지') == '1' or seg['meta'].get('결과 화면')) and 화면들.get('last'):
        parts.append(행('결과 화면' if final else '시험 때 결과 화면', 결과그림(화면들['last'])))   # 둘째 페이지(결과 화면) 구간 — 바로 앞 명령 뒤의 그 화면
    if take:
        shots, timing = 프레임(take)
        parts.append(행('찍힌 화면', ('' if final else f'<div class="sub">{timing["duration"] / 1000:.1f}초 · 오류 '
                       f'{"없음" if not timing.get("error") else html.escape(str(timing["error"]))} · 그림을 누르면 크게</div>')
                       + ''.join(f'<figure><img src="data:image/jpeg;base64,{b}" onclick="this.classList.toggle(\'big\')">'
                                 f'<figcaption>{l}</figcaption></figure>' for l, b in shots)))
    for key in dict.fromkeys(r['target'].split()[0] for r in seg['rows'] if r['kind'] == '부탁'):
        text, body = asks[key], f'<pre class="ask">{html.escape(asks[key])}</pre>'
        if idx is not None and not take and key.startswith('즉'):
            # 즉석 부탁(녹화에서 답을 보고 보내는 보강 — 영상_실습 V-13)은 시험에서 같은 글을 보냈으면 그 답을 싣는다. 글이 다르면 같은 절에서 부탁 글 번호가
            # 가리키지 않는 시험 턴(시험이 강사 몫으로 보낸 판정 말 · 보강)과 즉석 부탁이 나오는 차례로 짝지어 일반 부탁처럼 시험 때 글 · 「지금 글과 다름」 · 답을
            # 싣는다 — 말 한 구절만 고쳐도 시험에서 실제로 보낸 판정과 그 뒤 화면이 빠지지 않게. 짝도 없으면 보내지 않았다고 밝히고, 그 단계에서 즉석 부탁 뒤에
            # 치는 명령도 시험에 없으니 명령 줄은 그 단계에 한해 「돌리지 않음」으로 싣는다(아래 명령 갈래).
            sec = next((r['guide'] or '').split('-')[0].split()[0] for r in seg['rows'] if r['kind'] == '부탁' and r['target'].split()[0] == key)
            extra = sorted(k[2] for k in idx if k[0] == '부탁' and k[1] == sec and f'{sec}-{k[2]}' not in asks)
            j = used[('즉', sec)]
            used[('즉', sec)] += 1
            got = next((v for k, v in idx.items() if k[0] == '부탁' and norm(v['prompt']) == norm(text)), None)
            if got is not None and final:
                body += '<div class="sub">Codex 답</div>' + 답글(got['answer'])
            elif got is not None:
                body += f'<div class="sub">시험 때 보낸 같은 글({got["turn"]})의 답</div>' + 답글(got['answer']) + 파일그림(got) + 뒤그림(got['뒤'])
            elif j < len(extra):
                got = idx[('부탁', sec, extra[j])]
                body += ('<div class="sub">Codex 답</div>' + 답글(got['answer'])) if final else (f'<div class="sub">시험 때 보낸 글: <b class=warn>지금 글과 다름</b> ({got["turn"]})</div><pre class="ask old">{html.escape(got["prompt"])}</pre>'
                         + '<div class="sub">시험 때 받은 답</div>' + 답글(got['answer']) + 파일그림(got) + 뒤그림(got['뒤']))
            else:
                화면들['즉석'] = sec
                parts.append(행('Codex에 보내는 글', body) if final else
                             행(f'보낼 즉석 부탁 {html.escape(key)}', body + '<div class="sub">시험 때는 보내지 않았다 — 녹화에서 그 자리 답을 보고 보낸다</div>'))
                continue
        elif idx is not None and not take:
            sec, n = key.rsplit('-', 1)
            got = idx.get(('부탁', sec, int(n)))
            if got is None:
                raise 멈춤(f'구간 {seg["name"]}: 시험 기록에 {sec}절 {n}째 부탁이 없음')
            same = norm(got['prompt']) == norm(text)
            body += ('<div class="sub">Codex 답</div>' + 답글(got['answer'])) if final else (f'<div class="sub">시험 때 보낸 글: {"지금 글과 같음" if same else "<b class=warn>지금 글과 다름</b>"} ({got["turn"]})</div>'
                     + ('' if same else f'<pre class="ask old">{html.escape(got["prompt"])}</pre>')
                     + '<div class="sub">시험 때 받은 답</div>' + 답글(got['answer']) + 파일그림(got) + 뒤그림(got['뒤']))
        parts.append(행('Codex에 보내는 글' if final else f'{"보낸 " if take else "보낼 "}부탁 {html.escape(key)}', body))
    if take and codex and (Path(take) / '보냄.json').exists():
        parts.append(행('Codex가 준 답', f'<div class="anscap">{답글(답찾기(codex, take))}</div>'))
    for r in seg['rows'] if idx is not None and not take else []:
        sec = (r['guide'] or '').split('-')[0]
        if r['kind'] == '명령':
            c = re.findall(r'「([^」]*)」', r['target'])[0]
            k = ('명령', sec, c.replace('"', ''))
            got, i = idx.get(k, []), used[k]
            used[k] += 1
            if not got and ENV_COPY.fullmatch(c):   # 키 넣는 장면의 .env 복사 — 시험은 같은 일을 키 걸음으로 했다(그 걸음이 없으면 아래에서 멈춘다)
                keys, j = idx.get(('키', sec), []), used[('키', sec)]
                if j < len(keys):
                    used[('키', sec)] += 1
                    parts.append(행('터미널', f'<pre class="term">&gt; {html.escape(c)}</pre>') if final else
                                 행('시험 때 터미널', f'<div class="sub">&gt; {html.escape(c)} — 시험 때는 {html.escape(keys[j]["글"])}</div>'))
                    화면들['last'] = None
                    continue
            if i >= len(got) and 화면들.get('즉석') == sec:
                parts.append(행('터미널', f'<pre class="term">&gt; {html.escape(c)}</pre>') if final else
                             행('시험 때 터미널', f'<div class="sub">&gt; {html.escape(c)} — 시험 때는 돌리지 않았다(이 단계의 즉석 부탁을 녹화에서 보낸 뒤에 친다)</div>'))
                화면들['last'] = None
                continue
            if i >= len(got) and not c.startswith('python run.py') and not ENV_COPY.fullmatch(c):   # 실습 명령이 아닌 셸 · 서버 명령(파일 목록 보기, 정비 요청 서버 띄우기) — 시험 도구는 치지 않는다
                parts.append(행('터미널', f'<pre class="term">&gt; {html.escape(c)}</pre>') if final else
                             행('시험 때 터미널', f'<div class="sub">&gt; {html.escape(c)} — 실습 명령(python run.py)이 아니라 시험 때는 치지 않았다</div>'))
                continue
            if i >= len(got):
                raise 멈춤(f'구간 {seg["name"]} 줄 {r["n"]}: 시험 기록에 {sec}절의 「{c}」 {i + 1}째가 없음')
            parts.append(행('터미널' if final else '시험 때 터미널', f'<pre class="term">&gt; {html.escape(c)}\n' + html.escape('\n'.join(got[i]['출력'])) + '</pre>'
                           + ('' if final else 뒤그림(got[i]['뒤']))))
            화면들['last'] = got[i].get('화면')
        elif r['kind'] == 'Browser 넣기' and r['target'].startswith('파일 '):
            no = int(re.search(r'질문\s*(\d+)', r['target'])[1])
            q = idx.get(('질문', sec, no))
            if q is None:
                raise 멈춤(f'구간 {seg["name"]} 줄 {r["n"]}: 시험 기록에 {sec}절 질문 {no} 쿼리가 없음')
            body = f'<pre class="term">{html.escape(chr(10).join(q["쿼리"]))}</pre>'
            for val, res in q.items():
                if isinstance(res, dict):
                    body += (f'<div class="sub">물을 값 {html.escape(val)}</div>' + 표그림(res.get('앞 세 줄', []))) if final else (f'<div class="sub">물을 값 {html.escape(val)} — 참값 {res.get("참값 줄")}줄 · 꺼낸 {res.get("꺼낸 줄")}줄 · '
                             f'{"맞는 답과 같음" if res.get("뜻이 같음") else "<b class=warn>다름</b>"}(앞 세 줄)</div>' + 표그림(res.get('앞 세 줄', [])))
            parts.append(행(f'{"" if final else "시험 때 "}Browser(질문 {no})', body))
        elif r['kind'] == 'Browser 넣기':
            text = browser[r['target']]
            hit = [b for b in idx.get(('Browser', sec), []) if norm(b['쿼리']) == norm(text)]
            if not hit:
                raise 멈춤(f'구간 {seg["name"]} 줄 {r["n"]}: 시험 기록에 {sec}절 Browser 쿼리 「{text[:40]}」가 없음')
            b = hit[-1]
            parts.append(행('Browser' if final else '시험 때 Browser', f'<pre class="term">{html.escape(b["쿼리"])}</pre>'
                           + (f'<b class="warn">오류 {html.escape(str(b["오류"]))}</b>' if b.get('오류') else 표그림(b['결과']))))
    body = head + parts[1:] if lines is None else parts[1:] + head
    return parts[0] + ''.join(body) + VOTE.format(n=seg['name']) + '</div>'


def 표밖구간(name, lines, why):
    """대본에만 있는 구간 — 단계표 밖 장면. 까닭(why — 표의 「> 표 밖 <구간>: …」 줄)은 제작 사정이라 싣지 않고 말만 싣는다(사용자 2026-12-09 「장, 대본만」)."""
    return (f'<div class="seg" id="{name}"><h4><span class="scr">단계표 밖</span></h4>'
            + 대본그림(lines) + VOTE.format(n=name) + '</div>')


PHOTO = re.compile(r'[0-9A-Za-z가-힣_.-]+\.(?:jpe?g|png)')
사진자리 = namedtuple('사진자리', 'folder script')   # 만들기()의 편 목록에서 사진 편 한 자리 — VS Code 편은 (편 폴더, 시험 기록) 짝이다


def 큐마다화면(script, lines, folder, ids):
    """「# 촬영 본문 끝」 아래 「### 큐마다 화면」 표(| 큐 | 화면 | — 화면은 그림 이름(.png 없이)을 쉼표로, 말하는 동안 바뀌면 둘 이상) → {큐: (그림 이름, …)}.
    표가 없으면 빈 dict(그때는 조작 칸의 사진 이름을 쓴다). 표가 있으면 대본의 큐가 모두 표에 있고 표의 큐가 모두 대본에 있으며 그림이 그 폴더에 있어야 한다 — 아니면 그 자리를 대며 멈춘다."""
    shots, body, inside = {}, True, False
    for no, line in enumerate(lines, 1):
        if line.startswith('# 촬영 본문 끝'):
            body = False
            continue
        if body:
            continue
        if line.startswith('### '):
            inside = line.strip() == '### 큐마다 화면'
            continue
        m = re.match(r'^\|\s*([A-Za-z]+\d+)\s*\|\s*([^|]+?)\s*\|\s*$', line) if inside else None
        if m:
            names = tuple(s.strip() for s in m.group(2).split(',') if s.strip())
            for n in names:
                if not (folder / f'{n}.png').is_file():
                    raise 멈춤(f'{script}:{no}: 「큐마다 화면」의 그림 {n}.png이 {folder}에 없음')
            shots[m.group(1)] = names
    if not shots:
        return {}
    lost = [i for i in ids if i not in shots]
    extra = [k for k in shots if k not in set(ids)]
    if lost or extra:
        raise 멈춤(f'{script}: 「큐마다 화면」 표와 대본의 큐가 다름 — 표에 없는 큐 {lost[:6]} · 대본에 없는 큐 {extra[:6]}')
    return shots


def 사진편(folder, script):
    """사진 편(웹 VS Code 밖 장면 — 포털처럼 녹화하지 않고 실제 화면을 사진으로 찍은 것) → 장마다 그 장의 조작 칸이 가리킨 사진을 위에, 대본을 아래에.
    대본은 실습 대본 꼴(「# 제목」, 「## 장」, 「| 큐 | 발화 | 조작 |」 표, 「# 촬영 본문 끝」)이다. 조작 칸에 적은 사진이 그 폴더에 없거나,
    표 줄이 장 밖에 있거나, 장이 하나도 없으면 그 자리를 대며 멈춘다."""
    folder, script = Path(folder), Path(script)
    try:
        lines = script.read_text(encoding='utf-8').splitlines()
    except OSError as e:
        raise 멈춤(f'--사진편 {script}: 읽지 못함 — {e}') from None
    title, chs = script.stem, []
    for no, line in enumerate(lines, 1):
        if line.startswith('# 촬영 본문 끝'):
            break
        if line.startswith('# '):
            title = line[2:].strip()
        elif line.startswith('## '):
            chs.append((line[3:].strip(), [], []))
        elif line.startswith('|'):
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if len(cells) < 3 or cells[0] in ('큐', '') or set(cells[0]) <= set('-: '):   # 머리 줄 · 가름 줄
                continue
            if not chs:
                raise 멈춤(f'{script}:{no}: 표 줄이 「## 장」 앞에 있음')
            op = ' | '.join(cells[2:])
            chs[-1][1].append({'id': cells[0], 'text': cells[1], 'op': op})
            for name in PHOTO.findall(op):
                if not (folder / name).is_file():
                    raise 멈춤(f'{script}:{no}: 조작 칸의 사진 {name}이 {folder}에 없음')
                if name not in chs[-1][2]:
                    chs[-1][2].append(name)
    if not chs:
        raise 멈춤(f'{script}: 「## 장」이 없음')
    out = [f'<h2>{html.escape(title)}</h2>']
    mapped = 큐마다화면(script, lines, folder, [c['id'] for _, cues, _ in chs for c in cues])
    if mapped:   # 「### 큐마다 화면」 표가 있는 대본(포털 — 포털대본/도구/화면대본html.py와 같은 꼴): 같은 화면이 이어지는 큐를 한 장면으로 묶어 장면마다 위에 사진, 아래에 말
        for no, (head, cues, _) in enumerate(chs, 1):
            out.append(f'<h3>{html.escape(head)}</h3>')
            groups = []
            for c in cues:
                if groups and mapped[groups[-1][-1]['id']] == mapped[c['id']]:
                    groups[-1].append(c)
                else:
                    groups.append([c])
            for k, g in enumerate(groups, 1):
                sid = f'{script.stem}-{no:02d}-{k:02d}'
                figs = '<div class="then">말하는 사이 화면이 이렇게 바뀝니다</div>'.join(
                    f'<figure class="wide"><img src="data:image/png;base64,{base64.b64encode((folder / f"{n}.png").read_bytes()).decode()}" '
                    f'onclick="this.classList.toggle(\'big\')"></figure>' for n in mapped[g[0]['id']])
                out.append(f'<div class="seg" id="{sid}"><h4><span class="scr">실제 화면 사진</span></h4>'
                           + 행('화면', figs) + 대본그림(g) + VOTE.format(n=sid) + '</div>')
        return ''.join(out)
    for no, (head, cues, shots) in enumerate(chs, 1):
        sid = f'{script.stem}-{no:02d}'
        figs = ''.join(f'<figure class="wide"><img src="data:image/{"png" if n.endswith(".png") else "jpeg"};base64,'
                       f'{base64.b64encode((folder / n).read_bytes()).decode()}" onclick="this.classList.toggle(\'big\')">'
                       f'<figcaption>{html.escape(n)}</figcaption></figure>' for n in shots)
        out.append(f'<h3>{html.escape(head)}</h3><div class="seg" id="{sid}"><h4><span class="scr">실제 화면 사진</span></h4>'
                   + (행('화면', figs) if figs else '') + 대본그림(cues) + VOTE.format(n=sid) + '</div>')
    return ''.join(out)


CSS = 바탕 + ''.join(l + chr(10) for l in 초안CSS.splitlines() if l.startswith(('.vote', '.collect'))) + """
body{max-width:1120px}
h2{margin:64px 0 16px;padding-bottom:12px;border-bottom:1px solid var(--line)}
h3{margin:36px 0 12px;color:var(--ink)}
.ep{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:var(--radius-s);padding:14px 20px;color:var(--ink2)}
.q{background:var(--warn-soft);border:1px solid var(--warn-line);border-radius:var(--radius-s);padding:16px 22px;margin:18px 0} .q ol{margin:6px 0}
.box{background:var(--ok-soft);border:1px solid var(--ok-line);border-radius:var(--radius-s);padding:16px 22px;margin:18px 0;color:var(--ok-ink)} .box ul{margin:6px 0} .box p{margin:6px 0}
.seg{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:24px 28px;margin:22px 0}
.seg h4{margin:0 0 14px;font-size:17.5px;font-weight:700;letter-spacing:-.016em}
.scr{font-weight:650;color:var(--accent-ink);background:var(--accent-soft);border:1px solid var(--accent-line);border-radius:999px;padding:1px 10px;font-size:12.5px;margin-left:8px;vertical-align:2px}
.row{display:grid;grid-template-columns:120px 1fr;gap:16px;margin:12px 0} .lab{color:var(--muted);font-size:13px;font-weight:650;padding-top:4px}
.row p,.row ol{margin:0} .say{color:var(--ink)}
pre{white-space:pre-wrap;word-break:break-word;margin:6px 0;padding:14px 18px;border-radius:var(--radius-s);font-family:var(--font);font-size:14.5px;line-height:1.7}
.ask{background:var(--accent-soft);border:1px solid var(--accent-line);color:var(--accent-ink)} .ask.old{background:var(--bad-soft);border-color:var(--bad-line);color:#7f1d1d}
.ans{background:#f8f9fb;border:1px solid var(--line);color:var(--ink2)} .term{background:#0f172a;color:#e2e8f0;font-family:var(--mono);font-size:13px;border:0}
.sub{font-size:13px;color:var(--muted);margin-top:8px} .warn{color:var(--bad);font-weight:650}
table.t{width:auto;font-size:13px;margin:6px 0;border-radius:8px} table.t td,table.t th{padding:4px 10px}
figure{display:inline-block;margin:12px 14px 0 0;width:340px;vertical-align:top}
figure img{width:100%;border:1px solid var(--line);border-radius:10px;box-shadow:0 2px 12px rgba(17,24,39,.08);cursor:zoom-in;transition:transform .15s}
figure img:hover{transform:translateY(-2px)}
figure img.big{position:fixed;left:2vw;top:2vh;width:96vw;height:96vh;object-fit:contain;background:rgba(15,23,42,.9);border:0;border-radius:0;box-shadow:none;transform:none;z-index:9;cursor:zoom-out}
figcaption{font-size:12.5px;color:var(--muted);margin-top:6px}
figure.wide{display:block;width:100%;margin:12px 0 0}
div.script{margin:10px 0 12px}
.script .line{font-size:16.5px;line-height:1.85;color:var(--ink);margin:0 0 12px}
.anscap pre{max-height:360px;overflow:auto}
iframe.shot{width:100%;height:580px;border:1px solid var(--line);border-radius:var(--radius-s);background:#fff}
@media (max-width:760px){body{padding:36px 16px 72px}.row{grid-template-columns:1fr;gap:4px}figure{width:100%}}
"""


def 대본구간(script):
    """대본 → {구간: [큐 …]}(대본 차례). 단계표의 구간이 대본에 없으면 멈춘다."""
    try:
        cues = 큐목록(script)
    except SystemExit as e:
        raise 멈춤(f'{script}: 대본을 읽지 못함 — {e}') from None
    by = {}
    for c in cues:
        by.setdefault(c['segment'][:-4], []).append(c)
    return by


def 만들기(out, eps, takes, codex, title, scripts=None, 그림밖=False):
    """eps는 실을 차례의 편 목록이다 — VS Code 편은 (편 폴더, 시험 기록 또는 None), 사진 편은 사진자리(사진 폴더, 대본). 준 차례 그대로 싣는다."""
    scripts, body, any_script = scripts or {}, [], False
    for item in eps:
        if isinstance(item, 사진자리):
            body.append(사진편(item.folder, item.script))
            any_script = True
            continue
        ep_dir, trial = item
        table = Path(ep_dir) / '단계표.md'
        d = 번호맞춤(표(table), table)
        name, ep, notes, asks, outside = 표글(table)
        idx = 시험(trial) if trial else None
        script = scripts.get(Path(ep_dir).name)
        by = 대본구간(script) if script else None
        if by is None:
            까닭요지(table, notes)
        else:
            any_script = True
            lost = [s['name'] for s in d['segs'] if s['name'] not in by]
            if lost:
                raise 멈춤(f'{script}: 단계표 {table}의 구간 {", ".join(lost)}이 대본의 구간 나눔에 없음 — 대본 「구간 나눔:」 줄과 단계표 「### 구간」을 맞춘다')
        used, ch, 화면들 = Counter(), None, {}
        body.append(f'<h2>{html.escape(name)}</h2>' + (f'<div class="ep">{html.escape(ep)}</div>' if ep and by is None else ''))
        if asks and by is None:
            body.append('<div class="q"><b>판단해 주실 곳</b><ol>' + ''.join(
                f'<li>{f"<a href=#{s}>{s}</a> — " if s else ""}{html.escape(t)}</li>' for s, t in asks) + '</ol></div>')
        if trial and by is None:
            body.append(f'<div class="sub">시험 기록: {html.escape(Path(trial).name)} — 가이드 부탁을 그대로 보낸 시험의 답 · 터미널 · Browser 결과'
                        '(아직 찍지 않은 구간에만 붙인다)</div>')
        table_segs = {s['name']: s for s in d['segs']}
        order = list(by) if by is not None else list(table_segs)
        for sname in order:
            seg = table_segs.get(sname)
            if seg is None:   # 대본에만 있는 구간 — 단계표 밖 장면
                head = by[sname][0]['chapter']
                if head != ch:
                    ch = head
                    body.append(f'<h3>{html.escape(ch)}</h3>')
                if sname not in outside:
                    raise 멈춤(f'{table}: 대본에만 있는 구간 {sname}을 왜 단계표 밖에 두었는지 적은 줄이 없음 — 표에 「> 표 밖 {sname}: <까닭>」 한 줄을 적는다')
                body.append(표밖구간(sname, by[sname], outside[sname]))
                continue
            n = notes.get(sname)
            if n is None:
                raise 멈춤(f'{table}: 구간 {sname}의 「### 구간」 줄을 찾지 못함')
            head = by[sname][0]['chapter'] if by is not None else n['장']
            if head != ch:
                ch = head
                body.append(f'<h3>{html.escape(ch)}</h3>')
            body.append(구간(seg, n, d, idx, used, takes.get(sname), codex, by[sname] if by is not None else None, 화면들))
    intro = ('구간마다 위에 화면, 아래에 대본입니다. 「좋음 · 다시」를 고르고 남길 말을 적은 뒤, 맨 아래 「의견 모아 복사」로 보내 주세요.'
             if any_script else
             '구간마다 하는 일 · 까닭 · 보낼 부탁 글 · 시험 때 나온 답과 화면 · 강사가 말할 요지를 차례로 놓았습니다. '
             '이 흐름으로 찍어도 되는지, 바꿀 차례나 부탁이 있는지 봐 주세요. 말(요지)은 녹화 뒤 받은 답을 보고 대본으로 다듬습니다.')
    doc = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(title)}</title>{머리}<style>{CSS}</style></head><body>'
           f'<h1>{html.escape(title)}</h1><p>{intro}</p>' + ''.join(body) + SCRIPT + '</body></html>')
    if 그림밖:
        doc = 그림밖으로(out, doc)
    Path(out).write_text(doc, encoding='utf-8', newline='')
    return doc


def 그림밖으로(out, doc):
    """「--그림밖」 — HTML 안의 그림(data:image — 사진 편의 화면 사진 · 찍힌 화면 · 그림 화면)을 <출력 이름>_그림/ 폴더의 JPEG(가로 1600점까지)로 꺼내 상대 주소로
    가리킨다. 데스크톱 앱의 브라우저는 600KB쯤 넘는 HTML을 열지 못해서다(검사/대본전후html.py 「그림밖」과 같은 까닭 · 같은 폴더 이름 — 4회차 포털 사진 28장을
    넣은 HTML이 5MB였다). 결과 화면 틀(iframe srcdoc — 결과 화면 하나가 100KB쯤이라 5회차 VS Code 한 편의 다섯 장만으로 600KB를 넘었다)도
    같은 폴더의 `screenNNNN.html`(주소에 한글이 섞이지 않게)로 꺼내 iframe src로 가리킨다. 만들 때마다 그 폴더의 옛 JPEG · 화면 HTML을 지운다. 보낼 때는 HTML과 그 폴더를 함께 둔다."""
    from urllib.parse import quote
    out = Path(out)
    folder = out.parent / f'{out.stem}_그림'
    if folder.exists():
        for f in [*folder.glob('*.jpg'), *folder.glob('screen*.html')]:
            f.unlink()
    folder.mkdir(parents=True, exist_ok=True)
    seen, n, pages = {}, [0], {}

    def 화면꺼냄(m):
        page = html.unescape(m.group(1))
        if page not in pages:
            pages[page] = f'screen{len(pages) + 1:04d}.html'
            (folder / pages[page]).write_bytes(page.encode('utf-8'))
        # allow-same-origin: 출처 없는 샌드박스 틀은 앱 브라우저에 따로 떠 빈칸으로 보였다(2026-12-10, 4회차 확인 HTML — srcdoc 틀은 보이고 src 틀만 비었다)
        return f'<iframe class="shot" sandbox="allow-scripts allow-same-origin" src="{quote(folder.name)}/{pages[page]}"></iframe>'

    doc = re.sub(r'<iframe class="shot" sandbox="allow-scripts" srcdoc="([^"]*)"></iframe>', 화면꺼냄, doc)

    def 꺼냄(m):
        key = m.group(2)
        if key not in seen:
            n[0] += 1
            im = Image.open(io.BytesIO(base64.b64decode(key))).convert('RGB')
            if im.width > 1600:
                im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
            name = f'{n[0]:04d}.jpg'
            im.save(folder / name, 'JPEG', quality=82)
            seen[key] = name
        return f'src="{quote(folder.name)}/{seen[key]}"'

    return re.sub(r'src="data:image/(png|jpeg);base64,([A-Za-z0-9+/=]+)"', 꺼냄, doc)


def 자가시험():
    """일부러 깨뜨린 입력 넷이 멈추거나 「다름」으로 잡히고, 깨뜨리지 않은 입력은 지나가는지(본보기 표 · 시험 기록을 복사해 깨뜨린다).
    본보기 표는 시험 기록 가이드부탁_v98과 짝인 옛 실전 06-2 덧붙임 표를 둔 합성/_흐름자가시험_v98 — 편 폴더의 표를 새로 써도 이 시험은 흔들리지 않는다."""
    ep = HERE / '합성' / '_흐름자가시험_v98'
    trial = next(iter(sorted((ROOT / '작업').glob('*/판정/가이드부탁_v98'))), None)
    if trial is None:
        raise 멈춤('자가시험: 작업/*/판정/가이드부탁_v98(본보기 시험 기록)이 없음')
    ok, e1 = 0, ep.parent / '_흐름자가시험'   # 부탁 글 경로가 표 기준이라 같은 깊이에 둔다
    shutil.rmtree(e1, ignore_errors=True)
    e1.mkdir()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            s = (ep / '단계표.md').read_text(encoding='utf-8')
            (e1 / '단계표.md').write_text(s.replace('> 까닭:', '> 깍닭:', 1), encoding='utf-8', newline='')
            try:
                만들기(tmp / 'a.html', [(e1, None)], {}, None, '자가시험')
                print('① 실패: 까닭 줄이 빠진 표를 지나침')
            except 멈춤 as e:
                ok += '까닭' in str(e)
            t2 = tmp / 't2'
            shutil.copytree(trial, t2)
            (t2 / 'turn11.prompt.txt').unlink()
            try:
                만들기(tmp / 'b.html', [(ep, t2)], {}, None, '자가시험')
                print('② 실패: turn 파일이 하나 빠진 기록을 지나침')
            except 멈춤 as e:
                ok += 'turn' in str(e)
            t3 = tmp / 't3'
            shutil.copytree(trial, t3)
            p = t3 / 'turn08.prompt.txt'
            p.write_text(p.read_text(encoding='utf-8').replace('HYD-08', 'HYD-09', 1), encoding='utf-8', newline='')
            n3 = 만들기(tmp / 'c.html', [(ep, t3)], {}, None, '자가시험').count('지금 글과 다름')
            ok += n3 == 1 or print(f'③ 실패: 다른 글로 보낸 시험의 「다름」이 {n3}곳') or 0
            n0 = 만들기(tmp / 'd.html', [(ep, trial)], {}, None, '자가시험').count('지금 글과 다름')
            ok += n0 == 0 or print(f'바탕 실패: 깨뜨리지 않은 입력에서 「다름」 {n0}곳') or 0
            # ④ 한 대화에 부탁이 둘이면 둘째 take는 둘째 답을 받아야 한다(첫 task_complete를 집던 결함)
            cx, tk = tmp / 'cx', tmp / 'take'
            (cx / 'sessions' / '2026').mkdir(parents=True)
            tk.mkdir()
            ev = lambda ts, o: json.dumps({'timestamp': ts, **o}, ensure_ascii=False)
            user = lambda ts, t: ev(ts, {'type': 'response_item', 'payload': {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': t}]}})
            done = lambda ts, t: ev(ts, {'type': 'event_msg', 'payload': {'type': 'task_complete', 'last_agent_message': t}})
            (cx / 'sessions' / '2026' / 'rollout-x.jsonl').write_text('\n'.join([
                user('2026-12-08T01:00:00.000Z', '첫째 부탁 글입니다 이렇게 길게 적어 둡니다'), done('2026-12-08T01:01:00.000Z', '첫째 답'),
                user('2026-12-08T01:05:00.000Z', '둘째 부탁 글입니다 이렇게 길게 적어 둡니다'), done('2026-12-08T01:06:00.000Z', '둘째 답')]), encoding='utf-8')
            since = int(datetime.fromisoformat('2026-12-08T01:05:00+00:00').timestamp() * 1000)
            (tk / '보냄.json').write_text(json.dumps({'since': since, 'head': '둘째 부탁 글입니다 이렇게 길게 적어 둡니다'}, ensure_ascii=False), encoding='utf-8')
            got = 답찾기(cx, tk)
            ok += got == '둘째 답' or print(f'④ 실패: 둘째 부탁의 답으로 「{got}」을 집음') or 0
            # ⑤ 대본을 주면 구간마다 그 말이 실리고, ⑥ 단계표의 구간 하나가 빠진 대본은 멈춘다(대본은 단계표의 구간 이름으로 지어 쓴다)
            names = [s['name'] for s in 표(ep / '단계표.md')['segs']]
            def 지은대본(segs):
                pre, rows, cut, last = names[0].split('-')[0], [], [], None
                for k, s in enumerate(segs):
                    ch = s.split('-')[1][:2]
                    if ch != last:
                        rows.append(f'\n## {int(ch)}. 장 {ch}\n\n| 큐 | 발화 | 조작 |\n|---|---|---|')
                        last = ch
                    cid = f'{pre}{ch}{k:02d}'
                    rows.append(f'| {cid} | 자가시험 말 {s} 입니다. | 조작 {s} |')
                    if s[-1].isalpha():
                        cut.append(cid)
                return '# 자가시험 대본\n' + '\n'.join(rows) + '\n\n# 촬영 본문 끝\n\n구간 나눔: ' + ' '.join(cut) + '\n'
            sc = tmp / '대본.md'
            sc.write_text(지은대본(names), encoding='utf-8', newline='')
            doc = 만들기(tmp / 'e.html', [(ep, trial)], {}, None, '자가시험', {ep.name: sc})
            hit = sum(f'자가시험 말 {s} 입니다.' in doc for s in names)
            leak = [w for w in ('시험 때', '지금 글과', '판단해 주실 곳', '시험 기록:') if w in doc]
            # 큐 번호 · 조작 칸 · 구간 이름(제작 메모 — 공통 C-5)도 대본 편에 보이지 않는다(구간 이름은 의견 복사의 자리 표시에만)
            leak += [w for s in names for w in (f'조작 {s}', f'<h4>{s} ') if w in doc]
            leak += [w for w in re.findall(r'>부탁 [^<]+<', doc)]
            leak += [c for c in re.findall(r'(?m)^\| (\S+) \| 자가시험 말', 지은대본(names)) if c in doc]
            ok += hit == len(names) and not leak or print(f'⑤ 실패: 대본의 말이 {hit}/{len(names)}구간에 실림 · 대본 편에 실린 시험 정보 {leak}') or 0
            sc.write_text(지은대본(names[:-1]), encoding='utf-8', newline='')
            try:
                만들기(tmp / 'f.html', [(ep, trial)], {}, None, '자가시험', {ep.name: sc})
                print('⑥ 실패: 구간 하나가 빠진 대본을 지나침')
            except 멈춤 as e:
                ok += names[-1] in str(e)
            # ⑲ 대본에만 있는 구간은 표에 「> 표 밖」 줄이 없으면 멈추고, ⑳ 그 줄이 있으면 까닭과 말이 실린다
            extra, why = names[0].split('-')[0] + '-99', 'ZZ표밖까닭ZZ'
            sc.write_text(지은대본(names + [extra]), encoding='utf-8', newline='')
            try:
                만들기(tmp / 'f2.html', [(ep, trial)], {}, None, '자가시험', {ep.name: sc})
                print('⑲ 실패: 「> 표 밖」 줄이 없는 대본만의 구간을 지나침')
            except 멈춤 as e:
                ok += extra in str(e) and '표 밖' in str(e)
            src = (ep / '단계표.md').read_text(encoding='utf-8')
            at = src.index('\n') + 1   # 제목 줄 바로 아래 — 머리 글 자리(「### 즉석 부탁」 같은 절 안에 들지 않게)
            (e1 / '단계표.md').write_text(src[:at] + f'\n> 표 밖 {extra}: {why}\n' + src[at:], encoding='utf-8', newline='')
            doc = 만들기(tmp / 'f3.html', [(e1, trial)], {}, None, '자가시험', {e1.name: sc})
            ok += (why not in doc and f'자가시험 말 {extra} 입니다.' in doc) or print('⑳ 실패: 표 밖 구간의 말이 실리지 않았거나 제작 사정(까닭)이 실림') or 0
            # ⑧ 명령 기록에 결과 화면이 있으면 F5 구간에 그 화면이 대본보다 위에 실리고, 결과 화면이 없는 기록에는 화면 칸이 없다
            t8, mark = tmp / 't8', 'ZZ결과화면표지ZZ'
            shutil.copytree(trial, t8)
            rec = json.loads((t8 / 'record.json').read_text(encoding='utf-8'))
            for x in rec:
                if '명령' in x:
                    x['결과 화면'] = '화면.html'
            (t8 / 'record.json').write_text(json.dumps(rec, ensure_ascii=False), encoding='utf-8')
            (t8 / '화면.html').write_text(f'<!doctype html><p>{mark}</p>', encoding='utf-8')
            sc.write_text(지은대본(names), encoding='utf-8', newline='')
            doc = 만들기(tmp / 'i.html', [(ep, t8)], {}, None, '자가시험', {ep.name: sc})
            at = doc.find(mark)
            seg = doc[doc.rfind('<div class="seg"', 0, at):doc.find('<div class="seg"', at) if doc.find('<div class="seg"', at) > 0 else None] if at > 0 else ''
            base = 만들기(tmp / 'j.html', [(ep, trial)], {}, None, '자가시험', {ep.name: sc})
            ok += (at > 0 and 0 <= seg.find('class="shot"') < seg.find('class="script"') and 'class="shot"' not in base
                   or print(f'⑧ 실패: 결과 화면 표지 {"없음" if at < 0 else "있음"} · 대본보다 위 {seg.find("class=\"shot\"") < seg.find("class=\"script\"")} · '
                            f'화면 없는 기록에 화면 칸 {"class=\"shot\"" in base}') or 0)
            # ⑨ 기록이 가리킨 결과 화면 파일이 없으면 멈춘다
            (t8 / '화면.html').unlink()
            try:
                만들기(tmp / 'k.html', [(ep, t8)], {}, None, '자가시험', {ep.name: sc})
                print('⑨ 실패: 없는 결과 화면 파일을 지나침')
            except 멈춤 as e:
                ok += '결과 화면' in str(e)
            # ⑭ 「결과 화면」 칸이 없는 2회차 기록은 돌린 명령마다 남긴 run<NN>_result.html을 그 명령의 화면으로 결과 화면 구간에 싣고,
            # ⑮ 돌린 명령보다 번호가 큰 사본이 있으면 멈춘다
            t14, rmark = tmp / 't14', 'ZZ사본화면표지ZZ'
            shutil.copytree(trial, t14)
            ran = sum('명령' in x and '돌리지 않음' not in x for x in json.loads((t14 / 'record.json').read_text(encoding='utf-8')))
            for n in range(1, ran + 1):
                (t14 / f'run{n:02d}_result.html').write_text(f'<!doctype html><p>{rmark}</p>', encoding='utf-8')
            doc = 만들기(tmp / 'p.html', [(ep, t14)], {}, None, '자가시험', {ep.name: sc})
            at = doc.find(rmark)
            seg = doc[doc.rfind('<div class="seg"', 0, at):doc.find('<div class="seg"', at) if doc.find('<div class="seg"', at) > 0 else None] if at > 0 else ''
            ok += (ran > 0 and at > 0 and 0 <= seg.find('class="shot"') < seg.find('class="script"')
                   or print(f'⑭ 실패: 돌린 명령 {ran}개 · 사본 화면 표지 {"없음" if at < 0 else "있음"}') or 0)
            (t14 / f'run{ran + 1:02d}_result.html').write_text('<!doctype html><p>남는 사본</p>', encoding='utf-8')
            try:
                만들기(tmp / 'q.html', [(ep, t14)], {}, None, '자가시험', {ep.name: sc})
                print('⑮ 실패: 돌린 명령보다 많은 결과 화면 사본을 지나침')
            except 멈춤 as e:
                ok += f'run{ran + 1:02d}_result.html' in str(e)
            # ⑯ 단계표 머리에 「- 그림 화면:」이 있는 구간은 그 그림이 화면 칸에 실리고, ⑰ 그 그림 파일이 없으면 멈춘다
            gp, gmark = tmp / '바탕.png', 'iVBORw0KGgo'   # PNG 머리의 base64
            Image.new('RGB', (16, 9), 'white').save(gp)
            (e1 / '단계표.md').write_text(re.sub(r'(?m)^(### 구간 \S+)$', lambda m: m.group(1) + f'\n- 그림 화면: {gp.as_posix()}', s, count=1), encoding='utf-8', newline='')
            doc = 만들기(tmp / 'r.html', [(e1, None)], {}, None, '자가시험')
            ok += (f'data:image/png;base64,{gmark}' in doc and gmark not in 만들기(tmp / 'r0.html', [(ep, None)], {}, None, '자가시험')
                   or print('⑯ 실패: 그림 화면이 화면 칸에 실리지 않음(또는 그림 화면이 없는 표에도 실림)') or 0)
            gp.unlink()
            try:
                만들기(tmp / 's.html', [(e1, None)], {}, None, '자가시험')
                print('⑰ 실패: 없는 그림 화면을 지나침')
            except 멈춤 as e:
                ok += '그림 화면' in str(e)
            # ⑩ 부탁 기록에 바뀐 파일 사본이 있으면 그 글이 답 아래에 실리고, ⑪ 사본 파일이 없으면 멈춘다
            t10, fmark = tmp / 't10', 'ZZ바뀐파일표지ZZ'
            shutil.copytree(trial, t10)
            rec = json.loads((t10 / 'record.json').read_text(encoding='utf-8'))
            for x in rec:   # 이 편 표에 실리는 부탁이 어느 것이든 걸리게, 모든 부탁 기록에 같은 사본을 단다
                if '부탁' in x:
                    x['바뀐 파일 사본'] = {'app/features/x.csv': '파일.txt'}
            (t10 / 'record.json').write_text(json.dumps(rec, ensure_ascii=False), encoding='utf-8')
            (t10 / '파일.txt').write_text(fmark, encoding='utf-8')
            doc = 만들기(tmp / 'l.html', [(ep, t10)], {}, None, '자가시험')
            final = 만들기(tmp / 'l2.html', [(ep, t10)], {}, None, '자가시험', {ep.name: sc})
            ok += (doc.count(fmark) >= 1 and fmark not in base and fmark not in final) or print(f'⑩ 실패: 흐름 확인의 바뀐 파일 표지 {doc.count(fmark)}곳 · 대본 편에 실림 {fmark in final}') or 0
            (t10 / '파일.txt').unlink()
            try:
                만들기(tmp / 'm.html', [(ep, t10)], {}, None, '자가시험', {ep.name: sc})
                print('⑪ 실패: 없는 바뀐 파일 사본을 지나침')
            except 멈춤 as e:
                ok += '사본' in str(e)
            # ⑫ 사진 편은 준 차례 자리에 실리고(VS Code 편 뒤에 주면 뒤에, 앞에 주면 앞에) 장마다 조작 칸의 사진이 대본 위에 온다,
            # ⑬ 조작 칸의 사진이 폴더에 없으면 멈춘다
            pd, pmark, phead = tmp / '사진', 'ZZ사진편말ZZ', '<h2>포털 구간</h2>'
            pd.mkdir()
            Image.new('RGB', (8, 8), 'white').save(pd / '01_화면.jpg')
            ps = tmp / '사진편.md'
            ps.write_text(f'# 포털 구간\n\n## 1. 쿼리 보기\n\n| 큐 | 발화 | 조작 |\n|---|---|---|\n| 12-1 | {pmark} 입니다. | `01_화면.jpg`의 단추를 짚는다 |\n\n'
                          '# 촬영 본문 끝\n', encoding='utf-8', newline='')
            doc = 만들기(tmp / 'n.html', [(ep, trial), 사진자리(pd, ps)], {}, None, '자가시험')   # VS Code 편 뒤
            ph = doc.find(phead)
            img, at = doc.find('<figure class="wide">', ph), doc.find(pmark)
            after = 0 < doc.find('<h2>') < ph < img < at
            doc = 만들기(tmp / 'n2.html', [사진자리(pd, ps), (ep, trial)], {}, None, '자가시험')   # VS Code 편 앞
            ph2 = doc.find(phead)
            img2, at2 = doc.find('<figure class="wide">', ph2), doc.find(pmark)
            before = 0 < doc.find('<h2>') == ph2 < img2 < at2 < doc.find('<h2>', at2)
            ok += (after and before or print(f'⑫ 실패: 뒤에 준 사진 편이 그 자리에 {after}(첫 편 머리 · 사진 편 머리 {ph} · 사진 {img} · 말 {at}), '
                                              f'앞에 준 사진 편이 그 자리에 {before}') or 0)
            (pd / '01_화면.jpg').unlink()
            try:
                만들기(tmp / 'o.html', [(ep, trial), 사진자리(pd, ps)], {}, None, '자가시험')
                print('⑬ 실패: 없는 사진을 지나침')
            except 멈춤 as e:
                ok += '01_화면.jpg' in str(e)
            # ㉓ 「### 큐마다 화면」 표가 있으면 같은 화면이 이어지는 큐를 한 장면으로 묶어 장면마다 그 그림을 위에 놓는다(큐 둘이 같은 그림이면 장면 하나),
            # ㉔ 표에 없는 큐가 대본에 있으면 멈춘다
            Image.new('RGB', (8, 8), 'white').save(pd / 's_가.png')
            Image.new('RGB', (8, 8), 'black').save(pd / 's_나.png')
            ms = tmp / '표사진편.md'
            ms.write_text(f'# 포털 구간\n\n## 1. 둘러보기\n\n| 큐 | 발화 | 조작 |\n|---|---|---|\n| g0101 | {pmark}가 | 조작 없음 |\n'
                          f'| g0102 | {pmark}나 | 조작 없음 |\n| g0103 | {pmark}다 | 조작 없음 |\n\n# 촬영 본문 끝\n\n### 큐마다 화면\n\n'
                          '| 큐 | 화면 |\n|---|---|\n| g0101 | s_가 |\n| g0102 | s_가 |\n| g0103 | s_나 |\n', encoding='utf-8', newline='')
            doc = 만들기(tmp / 'q.html', [사진자리(pd, ms)], {}, None, '자가시험')
            segs = doc.count('<div class="seg"')
            first = doc.find('<div class="seg"')
            a, b, c = doc.find(f'{pmark}가'), doc.find(f'{pmark}나'), doc.find(f'{pmark}다')
            second = doc.find('<div class="seg"', first + 1)
            ok += (segs == 2 and doc.count('<figure class="wide">') == 2 and doc.find('<figure', first) < a < b < second < doc.find('<figure', second) < c
                   or print(f'㉓ 실패: 장면 {segs}개(2여야) · 그림 {doc.count("<figure class=\"wide\">")}장(2여야) · 차례 {first},{a},{b},{second},{c}') or 0)
            ms.write_text(ms.read_text(encoding='utf-8').replace('| g0103 | s_나 |\n', ''), encoding='utf-8', newline='')
            try:
                만들기(tmp / 'q2.html', [사진자리(pd, ms)], {}, None, '자가시험')
                print('㉔ 실패: 표에 없는 큐를 지나침')
            except 멈춤 as e:
                ok += 'g0103' in str(e)
            # ㉑ 즉석 부탁의 글이 시험 때와 달라도, 같은 절에 부탁 글 번호가 가리키지 않는 시험 턴(강사 몫의 보강)이 있으면 그 턴의 글 · 답을
            # 「지금 글과 다름」으로 싣고 「보내지 않았다」로 빼지 않는다(본보기 기록에는 그런 턴이 없어 바탕은 「보내지 않았다」 그대로다)
            t21, smark, amark = tmp / 't21', 'ZZ시험때보강글ZZ', 'ZZ시험때보강답ZZ'
            shutil.copytree(trial, t21)
            rec = json.loads((t21 / 'record.json').read_text(encoding='utf-8'))
            rec.append({'단계': '09', '부탁': '보강 — 자가시험'})
            (t21 / 'record.json').write_text(json.dumps(rec, ensure_ascii=False), encoding='utf-8')
            nt = sum('부탁' in x and '보내지 않음' not in x for x in rec)
            (t21 / f'turn{nt:02d}.prompt.txt').write_text(smark, encoding='utf-8')
            (t21 / f'turn{nt:02d}.answer.txt').write_text(amark, encoding='utf-8')
            doc = 만들기(tmp / 't.html', [(ep, t21)], {}, None, '자가시험')
            base0 = 만들기(tmp / 't0.html', [(ep, trial)], {}, None, '자가시험')
            ok += ((smark in doc and amark in doc and doc.count('지금 글과 다름') == 1 and '시험 때는 보내지 않았다' not in doc
                    and '시험 때는 보내지 않았다' in base0)
                   or print(f'㉑ 실패: 시험 때 글 {smark in doc} · 답 {amark in doc} · 다름 {doc.count("지금 글과 다름")}곳 · '
                            f'보내지 않았다 {"시험 때는 보내지 않았다" in doc} · 바탕의 보내지 않았다 {"시험 때는 보내지 않았다" in base0}') or 0)
            # ㉒ 키 넣는 장면의 .env 복사 명령은 시험 기록의 그 절 키 걸음에 짝지어 실리고, 키 걸음이 없는 기록이면 멈춘다
            add = '| 1 | 10-1 | | | 명령 | 「python run.py build」 | |'   # 즉석 부탁이 없는 절 — 즉석 절이면 「시험 때 돌리지 않았다」 길로 지나간다
            assert s.count(add) == 1
            keyrow = '| 1 | 10-1 | | | 명령 | 「Copy-Item .env.example .env」 | |'
            (e1 / '단계표.md').write_text(s.replace(add, keyrow + '\n' + add, 1), encoding='utf-8', newline='')
            t22, kmark = tmp / 't22', 'ZZ키걸음글ZZ'
            shutil.copytree(trial, t22)
            rec = json.loads((t22 / 'record.json').read_text(encoding='utf-8'))
            rec.insert(0, {'단계': '10', '키': kmark})
            (t22 / 'record.json').write_text(json.dumps(rec, ensure_ascii=False), encoding='utf-8')
            doc = 만들기(tmp / 'u.html', [(e1, t22)], {}, None, '자가시험')
            ok += ('Copy-Item .env.example .env' in doc and kmark in doc) or print('㉒ 실패: .env 복사 명령이 키 걸음에 짝지어 실리지 않음') or 0
            try:
                만들기(tmp / 'v.html', [(e1, trial)], {}, None, '자가시험')
                print('㉒ 실패: 키 걸음이 없는 기록에서 .env 복사 명령을 지나침')
            except 멈춤 as e:
                ok += 'Copy-Item' in str(e)
    finally:
        shutil.rmtree(e1, ignore_errors=True)
    print(f'자가시험 {ok}/24 통과')
    return ok == 24


def main(argv):
    if argv[:1] == ['--자가시험']:
        return 0 if 자가시험() else 1
    if not argv or argv[0].startswith('--'):
        print(__doc__)
        return 2
    out, rest = argv[0], argv[1:]
    eps, takes, scripts, codex, title, i = [], {}, {}, None, '녹화 전 흐름 확인', 0
    밖 = '--그림밖' in rest
    rest = [a for a in rest if a != '--그림밖']
    while i < len(rest):
        a = rest[i]
        if a in ('--take', '--대본', '--codex', '--제목', '--사진편'):
            v = rest[i + 1]
            if a in ('--take', '--대본'):
                k, _, p = v.partition('=')
                (takes if a == '--take' else scripts)[k] = p
            elif a == '--사진편':   # 편 폴더 인자들과 같은 목록에 만난 차례대로 — 실리는 차례가 명령줄 차례다
                f, _, s = v.partition('=')
                eps.append(사진자리(f, s))
            elif a == '--codex':
                codex = v
            else:
                title = v
            i += 2
            continue
        ep, _, trial = a.partition('=')
        eps.append((ep, trial or None))
        i += 1
    bad = sorted(set(scripts) - {Path(e[0]).name for e in eps if not isinstance(e, 사진자리)})
    if bad:
        print(f'멈춤: --대본의 편 폴더 이름 {", ".join(bad)}이 준 편 폴더에 없음', file=sys.stderr)
        return 1
    try:
        만들기(out, eps, takes, codex, title, scripts, 밖)
    except 멈춤 as e:
        print('멈춤:', e, file=sys.stderr)
        return 1
    print('만듦', out, f'{Path(out).stat().st_size // 1024} KB')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
