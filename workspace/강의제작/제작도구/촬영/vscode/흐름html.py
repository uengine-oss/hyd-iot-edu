"""웹 VS Code 편의 흐름 HTML — 녹화 전에 사용자에게 화면 흐름을 확인받는 한 장(영상_실습 길 13).
언제: 단계표 · 리허설 · 랩 시험(가이드 부탁 그대로)을 마친 편을 찍기 전에. 이미 찍은 구간이 있으면 그 화면과 실제 답도 함께 넣는다.
사용(저장소 루트에서, PYTHONUTF8=1):
  <py> workspace/강의제작/제작도구/촬영/vscode/흐름html.py <출력.html> <편 폴더>[=<시험 기록 폴더>] … [--take <구간>=<take 폴더> …]
       [--codex <CODEX_HOME>] [--제목 "<글>"]
  <py> workspace/강의제작/제작도구/촬영/vscode/흐름html.py --자가시험
- 편 폴더의 단계표.md 한 장에서 장 · 구간 · 줄을 읽고(표 · 부탁 글 · Browser 글은 녹화 실행기 촬영도구/단계실행.mjs의 표읽기 · 부탁글 · 브라우저글을
  그대로 부른다 — 녹화가 읽는 글과 같은 글), 구간마다 하는 일(줄을 쉬운 말로), 까닭 · 강사가 말할 요지(단계표의 「> 까닭:」 · 「> 요지:」 줄, 맨 위
  「> 편 요지:」 — 작업자가 쓴다, 실행기는 읽지 않는다), 보낼 부탁 글을 놓는다. 「> 물음:」 줄(사용자가 골라야 할 흐름)은 편 맨 위 「판단해 주실 곳」에 모은다.
- 시험 기록 폴더(실습시작/reference/session2_guide_requests_trial.py · session2_graph_guide_requests_trial.py가 쓴 record.json과
  turnNN.prompt.txt · turnNN.answer.txt)를 주면, 가이드 절마다 n째 부탁 · 명령과 Browser 쿼리 · 질문 쿼리에 그 시험의 답 · 출력 · 결과를 붙인다.
  부탁 · 명령 뒤에 시험이 잰 것(랩 DB 개수 · 기대 답 견줌)은 그 부탁 · 명령에 붙인다. 시험 때 보낸 글이 지금 부탁 글과 다르면 둘 다 보인다.
- --take: 이미 찍은 구간이면 그 녹화의 첫 화면 · 부탁을 보내기 직전 · 끝 화면을 넣고, --codex가 있으면 그 녹화가 보낸 부탁의 실제 답
  (<CODEX_HOME>/sessions · archived_sessions의 rollout 가운데 보낸 글 머리를 품은 것의 task_complete)을 붙인다.
- 멈추는 때: 구간에 「> 까닭:」 · 「> 요지:」가 없음, 부탁 줄의 번호가 부탁 글에 없음, 시험 기록의 부탁 수와 turn 파일 수가 다름,
  시험 기록에서 그 절의 그 부탁 · 명령 · 쿼리를 찾지 못함, take에 프레임이나 timing.json이 없음 — 모두 그 자리를 대며.
- 자가시험: 까닭 줄을 뺀 표 · turn 파일 하나를 지운 시험 기록 · 다른 글로 보낸 시험이 각각 멈추거나 「다름」으로 잡히고, 깨뜨리지 않은 입력은 지나가는지 본다.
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
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
TOOL = HERE / '촬영도구'
ROOT = HERE.parents[4]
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
SKIP = ('Codex 입력칸 누르기', '엔터', '실행 기다림', '짚기 지움', '구간 끝', '쉼', '터미널 기다림')
SCREEN = {'0': '웹 VS Code', '1': '결과 화면'}


class 멈춤(Exception):
    pass


norm = lambda s: re.sub(r'\s+', ' ', s or '').strip()


def 표(table):
    r = subprocess.run(['node', '--input-type=module', '-e', NODE, str(TOOL), str(table)], capture_output=True, encoding='utf-8')
    if r.returncode:
        raise 멈춤(f'{table}: 단계표를 읽지 못함 — {r.stderr.strip()[-600:]}')
    return json.loads(r.stdout)


def 표글(table):
    """단계표 md에서 실행기가 읽지 않는 것: 제목 · 장 · 「> 편 요지:」 · 구간마다 「> 까닭:」 「> 요지:」, 어디서든 「> 물음:」(사용자가 고를 것)."""
    title, ep, ch, cur, notes, asks = '', '', '', None, {}, []
    for no, line in enumerate(Path(table).read_text(encoding='utf-8').splitlines(), 1):
        if line.startswith('# '):
            title = re.sub(r'\s*단계표\s*$', '', line[2:].strip())
        elif m := re.match(r'^> 편 요지:\s*(.+)', line):
            ep = m[1]
        elif m := re.match(r'^> 물음:\s*(.+)', line):
            asks.append((cur, m[1]))
        elif m := re.match(r'^## (?!#)(.+)', line):
            ch, cur = m[1].strip(), None
        elif m := re.match(r'^### 구간 (\S+)', line):
            cur = m[1]
            notes[cur] = {'장': ch, 'line': no}
        elif line.startswith('### '):
            cur = None
        elif cur and (m := re.match(r'^> (까닭|요지):\s*(.+)', line)):
            notes[cur][m[1]] = m[2]
    for name, n in notes.items():
        for k in ('까닭', '요지'):
            if not n.get(k):
                raise 멈춤(f'{table}:{n["line"]}: 구간 {name}에 「> {k}: …」 줄이 없음 — 흐름 HTML은 작업자가 쓴 까닭 · 요지를 싣는다')
    return title, ep, notes, asks


def 시험(folder):
    """시험 기록 → {('부탁', 절, n): …, ('명령', 절, 글): [출력 …], ('Browser', 절): [쿼리 …], ('질문', 절, 번호): 항목}."""
    folder = Path(folder)
    rec = json.loads((folder / 'record.json').read_text(encoding='utf-8'))
    turns = sorted(folder.glob('turn*.prompt.txt'))
    asks = [x for x in rec if '부탁' in x]
    if len(asks) != len(turns):
        raise 멈춤(f'{folder}: 시험 기록의 부탁 {len(asks)}개와 turn 파일 {len(turns)}개가 다름')
    idx, n_ask, k, last = defaultdict(list), Counter(), 0, None
    for x in rec:
        sec = x.get('단계', '')
        if '부탁' in x:
            n_ask[sec] += 1
            k += 1
            t = folder / f'turn{k:02d}'
            last = {'이름': x['부탁'], 'prompt': Path(f'{t}.prompt.txt').read_text(encoding='utf-8'),
                    'answer': Path(f'{t}.answer.txt').read_text(encoding='utf-8'), 'turn': t.name, '뒤': []}
            idx[('부탁', sec, n_ask[sec])] = last
        elif '명령' in x:
            last = {'출력': x.get('출력', []), '끝 코드': x.get('끝 코드'), '뒤': []}
            idx[('명령', sec, x['명령'])].append(last)
        elif 'Browser' in x:
            idx[('Browser', sec)] += x['Browser']
        elif '질문 쿼리' in x:
            idx[('질문', sec, x['질문 쿼리']['질문'])] = x['질문 쿼리']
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
    picks += [('부탁을 보내기 직전', at(int(a['rec']) - 120)) for a in timing['anchors'] if a['kind'] == 'submit']
    picks.append(('끝 화면', fr[-1]))
    out = []
    for label, f in picks:
        im = Image.open(take / f['file']).convert('RGB')
        im.thumbnail((960, 540))
        b = io.BytesIO()
        im.save(b, 'JPEG', quality=82)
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
            out.append('<div class="sub">시험이 원자료 참값과 견준 기대 답</div>' + 표그림(rows, ['질문 · 물을 값', '참값 줄', '적은 줄', '뜻']))
    return ''.join(out)


def 행(label, body):
    return f'<div class="row"><div class="lab">{label}</div><div>{body}</div></div>'


def 구간(seg, note, d, idx, used, take, codex):
    asks, browser = d['asks'], d['browser']
    screen = ('Neo4j Browser' if seg['meta'].get('Browser 화면') or any(r['kind'].startswith('Browser') for r in seg['rows'])
              else SCREEN.get(seg['meta'].get('페이지', '0'), '둘째 화면'))
    parts = [f'<div class="seg" id="{seg["name"]}"><h4>{seg["name"]} <span class="scr">{screen}</span></h4>',
             행('하는 일', '<ol>' + ''.join(f'<li>{x}</li>' for x in 하는일(seg, asks)) + '</ol>'),
             행('까닭', f'<p>{html.escape(note["까닭"])}</p>'),
             행('강사가 말할 요지', f'<p class="say">{html.escape(note["요지"])}</p>')]
    for key in dict.fromkeys(r['target'].split()[0] for r in seg['rows'] if r['kind'] == '부탁'):
        text, body = asks[key], f'<pre class="ask">{html.escape(asks[key])}</pre>'
        if idx is not None and not key.startswith('즉'):
            sec, n = key.rsplit('-', 1)
            got = idx.get(('부탁', sec, int(n)))
            if got is None:
                raise 멈춤(f'구간 {seg["name"]}: 시험 기록에 {sec}절 {n}째 부탁이 없음')
            same = norm(got['prompt']) == norm(text)
            body += (f'<div class="sub">시험 때 보낸 글: {"지금 글과 같음" if same else "<b class=warn>지금 글과 다름</b>"} ({got["turn"]})</div>'
                     + ('' if same else f'<pre class="ask old">{html.escape(got["prompt"])}</pre>')
                     + '<div class="sub">시험 때 받은 답</div>' + 답글(got['answer']) + 뒤그림(got['뒤']))
        parts.append(행(f'보낼 부탁 {html.escape(key)}', body))
    for r in seg['rows'] if idx is not None else []:
        sec = (r['guide'] or '').split('-')[0]
        if r['kind'] == '명령':
            c = re.findall(r'「([^」]*)」', r['target'])[0]
            k = ('명령', sec, c)
            got, i = idx.get(k, []), used[k]
            used[k] += 1
            if i >= len(got):
                raise 멈춤(f'구간 {seg["name"]} 줄 {r["n"]}: 시험 기록에 {sec}절의 「{c}」 {i + 1}째가 없음')
            parts.append(행('시험 때 터미널', f'<pre class="term">&gt; {html.escape(c)}\n' + html.escape('\n'.join(got[i]['출력'])) + '</pre>' + 뒤그림(got[i]['뒤'])))
        elif r['kind'] == 'Browser 넣기' and r['target'].startswith('파일 '):
            no = int(re.search(r'질문\s*(\d+)', r['target'])[1])
            q = idx.get(('질문', sec, no))
            if q is None:
                raise 멈춤(f'구간 {seg["name"]} 줄 {r["n"]}: 시험 기록에 {sec}절 질문 {no} 쿼리가 없음')
            body = f'<pre class="term">{html.escape(chr(10).join(q["쿼리"]))}</pre>'
            for val, res in q.items():
                if isinstance(res, dict):
                    body += (f'<div class="sub">물을 값 {html.escape(val)} — 참값 {res.get("참값 줄")}줄 · 꺼낸 {res.get("꺼낸 줄")}줄 · '
                             f'{"기대 답과 같음" if res.get("뜻이 같음") else "<b class=warn>다름</b>"}(앞 세 줄)</div>' + 표그림(res.get('앞 세 줄', [])))
            parts.append(행(f'시험 때 Browser(질문 {no})', body))
        elif r['kind'] == 'Browser 넣기':
            text = browser[r['target']]
            hit = [b for b in idx.get(('Browser', sec), []) if norm(b['쿼리']) == norm(text)]
            if not hit:
                raise 멈춤(f'구간 {seg["name"]} 줄 {r["n"]}: 시험 기록에 {sec}절 Browser 쿼리 「{text[:40]}」가 없음')
            b = hit[-1]
            parts.append(행('시험 때 Browser', f'<pre class="term">{html.escape(b["쿼리"])}</pre>'
                           + (f'<b class="warn">오류 {html.escape(str(b["오류"]))}</b>' if b.get('오류') else 표그림(b['결과']))))
    if take:
        shots, timing = 프레임(take)
        body = (f'<div class="sub">{html.escape(Path(take).name)} · {timing["duration"] / 1000:.1f}초 · 오류 '
                f'{"없음" if not timing.get("error") else html.escape(str(timing["error"]))}</div>'
                + ''.join(f'<figure><img src="data:image/jpeg;base64,{b}"><figcaption>{l}</figcaption></figure>' for l, b in shots))
        if codex and (Path(take) / '보냄.json').exists():
            body += '<div class="sub">녹화 때 받은 실제 답</div>' + 답글(답찾기(codex, take))
        parts.append(행('이미 찍은 녹화', body))
    return ''.join(parts) + '</div>'


CSS = """
body{font-family:'Malgun Gothic',sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#222;line-height:1.55}
h1{font-size:22px} h2{font-size:19px;border-bottom:2px solid #444;padding-bottom:4px;margin-top:40px} h3{font-size:16px;color:#345;margin-top:26px}
.ep{background:#f3f6fa;border-left:4px solid #5a7fa8;padding:8px 12px}
.q{background:#fff3e0;border:2px solid #e8a33d;border-radius:6px;padding:8px 14px;margin:12px 0} .q ol{margin:4px 0}
.seg{border:1px solid #ccd;border-radius:6px;padding:10px 14px;margin:14px 0}
.seg h4{margin:0 0 6px;font-size:15px} .scr{font-weight:normal;color:#fff;background:#6a7d91;border-radius:3px;padding:1px 6px;font-size:12px;margin-left:6px}
.row{display:grid;grid-template-columns:130px 1fr;gap:10px;margin:6px 0} .lab{color:#567;font-size:13px;font-weight:bold}
.row p,.row ol{margin:0} .say{color:#1d4f2a}
pre{white-space:pre-wrap;word-break:break-word;margin:4px 0;padding:8px;border-radius:4px;font-size:13px}
.ask{background:#fff8e6;border:1px solid #e6d29a} .ask.old{background:#fde8e8;border-color:#e5a5a5}
.ans{background:#eef5ee;border:1px solid #b9d6b9} .term{background:#1e1e1e;color:#ddd;font-family:Consolas,monospace}
.sub{font-size:12px;color:#666;margin-top:6px} .warn{color:#b00}
table.t{border-collapse:collapse;font-size:12px;margin:4px 0} table.t td,table.t th{border:1px solid #ccc;padding:2px 6px}
figure{display:inline-block;margin:6px 8px 0 0;width:470px} figure img{width:100%;border:1px solid #aaa} figcaption{font-size:12px;color:#555}
"""


def 만들기(out, eps, takes, codex, title):
    body = []
    for ep_dir, trial in eps:
        table = Path(ep_dir) / '단계표.md'
        d = 표(table)
        name, ep, notes, asks = 표글(table)
        idx = 시험(trial) if trial else None
        used, ch = Counter(), None
        body.append(f'<h2>{html.escape(name)}</h2>' + (f'<div class="ep">{html.escape(ep)}</div>' if ep else ''))
        if asks:
            body.append('<div class="q"><b>판단해 주실 곳</b><ol>' + ''.join(
                f'<li>{f"<a href=#{s}>{s}</a> — " if s else ""}{html.escape(t)}</li>' for s, t in asks) + '</ol></div>')
        if trial:
            body.append(f'<div class="sub">시험 기록: {html.escape(Path(trial).name)} — 가이드 부탁을 그대로 보낸 시험의 답 · 터미널 · Browser 결과</div>')
        for seg in d['segs']:
            n = notes.get(seg['name'])
            if n is None:
                raise 멈춤(f'{table}: 구간 {seg["name"]}의 「### 구간」 줄을 찾지 못함')
            if n['장'] != ch:
                ch = n['장']
                body.append(f'<h3>{html.escape(ch)}</h3>')
            body.append(구간(seg, n, d, idx, used, takes.get(seg['name']), codex))
    doc = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>{CSS}</style></head><body>'
           f'<h1>{html.escape(title)}</h1><p>구간마다 하는 일 · 까닭 · 보낼 부탁 글 · 시험 때 나온 답과 화면 · 강사가 말할 요지를 차례로 놓았습니다. '
           '이 흐름으로 찍어도 되는지, 바꿀 차례나 부탁이 있는지 봐 주세요. 말(요지)은 녹화 뒤 받은 답을 보고 대본으로 다듬습니다.</p>'
           + ''.join(body) + '</body></html>')
    Path(out).write_text(doc, encoding='utf-8', newline='')
    return doc


def 자가시험():
    """일부러 깨뜨린 입력 넷이 멈추거나 「다름」으로 잡히고, 깨뜨리지 않은 입력은 지나가는지(실제 편 폴더 · 시험 기록을 복사해 깨뜨린다)."""
    ep = HERE / '합성' / '실전_02_06-2덧'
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
    finally:
        shutil.rmtree(e1, ignore_errors=True)
    print(f'자가시험 {ok}/5 통과')
    return ok == 5


def main(argv):
    if argv[:1] == ['--자가시험']:
        return 0 if 자가시험() else 1
    if not argv or argv[0].startswith('--'):
        print(__doc__)
        return 2
    out, rest = argv[0], argv[1:]
    eps, takes, codex, title, i = [], {}, None, '녹화 전 흐름 확인', 0
    while i < len(rest):
        a = rest[i]
        if a in ('--take', '--codex', '--제목'):
            v = rest[i + 1]
            if a == '--take':
                k, _, p = v.partition('=')
                takes[k] = p
            elif a == '--codex':
                codex = v
            else:
                title = v
            i += 2
            continue
        ep, _, trial = a.partition('=')
        eps.append((ep, trial or None))
        i += 1
    try:
        만들기(out, eps, takes, codex, title)
    except 멈춤 as e:
        print('멈춤:', e, file=sys.stderr)
        return 1
    print('만듦', out, f'{Path(out).stat().st_size // 1024} KB')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
