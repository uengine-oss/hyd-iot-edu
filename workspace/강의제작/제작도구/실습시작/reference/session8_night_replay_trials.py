"""8회차 실습을 키 없이 다시 볼 때의 시험 — 완성본(session8_completed.py)이 기대는 것 셋을 본다. 같은 글을 두 번씩 보내 재는 동안에도 차례마다 제 답이 나오는가 · 걸린 시간이 답을 처음 받을 때의 것으로 나오는가 · 되물을 때 조사한 기록을 이어 읽는가. 돈 · Docker를 쓰지 않는다.

    python reference/session8_night_replay_trials.py <빈 폴더> [--깨뜨림]      # 랩을 짓는 데 1분, 돌리는 데 3분. 종료 0 = 모두 통과
가짜 LLM과 가짜 그래프는 session8_night_team_trials의 것을 쓰되, 보고서를 쓸 때마다 까닭이 달라지게 한다 — 실제 모델은 같은 글을 받아도 답이 매번 다르다. --깨뜨림은 차례마다 답 기록을 나누는 줄을 빼고 돌려, 이 시험이 그것을 잡는지 본다(실패가 나와야 맞다).
"""
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / 'reference')]
import build_session8_night as B  # noqa: E402
from session8_night_team_trials import KEY, STUB, Relay, state  # noqa: E402

bad, count, slow = [], itertools.count(1), {'초': 0}


def check(ok, text):
    print(('통과 ' if ok else '실패 ') + text, flush=True)
    if not ok:
        bad.append(text)


class Varied(Relay):
    def do_POST(self):
        time.sleep(slow['초'])
        super().do_POST()

    def other(self, kind, user, turn, messages):
        message, why = super().other(kind, user, turn, messages)
        return (message | {'content': message['content'].replace('의 까닭', f'의 까닭 {next(count)}번째')} if kind == '종합' and why == 'stop' else message), why


def main():
    root = Path(sys.argv[1])
    lab = root / B.NAME
    B.build(lab, reference=True)
    (lab / 'app/utils/graph.py').write_text(STUB, encoding='utf-8')
    if '--깨뜨림' in sys.argv:
        p = lab / 'run.py'
        text = p.read_text(encoding='utf-8')
        cut = re.sub(r"(?m)^if os\.environ\.get\('LAB_SLOT'\):.*\n.*RESPONSES.*\n", '', text)
        assert cut != text
        p.write_text(cut, encoding='utf-8', newline='\n')
    server = ThreadingHTTPServer(('127.0.0.1', 0), Varied)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    (lab / '.env').write_text(f'OPENAI_BASE_URL=http://127.0.0.1:{server.server_port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL=coding\n', encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'LAB_NIGHT', 'LAB_SLOT')}
    nights = lab / 'output/nights'
    state['work'] = ['쿨러 팬 점검']
    slots = [f'{n}--m{k}' for n in ('2026-11-26', '2026-11-30', '2026-12-03') for k in (1, 2)]
    made = ['2026-12-03/alone.json', '2026-12-03/answers.json', '2026-12-03/report.json', *(f'{s}/measured.json' for s in slots)]

    def run(*args):
        r = subprocess.run([sys.executable, 'run.py', *args, *([] if args[0] == 'detect' else ['--no-open'])], cwd=lab, capture_output=True, env=env)
        said = (r.stdout + r.stderr).decode('utf-8')
        if r.returncode:
            check(False, f'{" ".join(args)} — 끝 코드 {r.returncode}: {said.strip()[-600:]}')
        return said

    def walk():
        slow['초'] = 1.5
        run('alone')
        run('investigate')
        slow['초'] = 0
        run('order')
        run('report')
        run('measure')
        return {n: json.loads((nights / n).read_text(encoding='utf-8')) for n in made if (nights / n).is_file()}

    told = lambda v: re.sub(r'"(?:seconds|wall_seconds|쓰는 데|확인하는 데)": [\d.]+', '', json.dumps(v, ensure_ascii=False))
    run('detect')
    run('group')
    first = walk()
    pair = lambda got, n: [told(got[f'{n}--m{k}/measured.json']['전']) for k in (1, 2)]
    check(len(first) == len(made) and all(len(set(pair(first, n))) == 2 for n in ('2026-11-26', '2026-11-30', '2026-12-03')), '키가 있을 때 — 같은 밤의 두 보고서는 글이 서로 다르다')

    server.shutdown()
    (lab / '.env').unlink()
    for n in ('alone.json', 'answers.json', 'report.json', 'order.json'):
        (nights / '2026-12-03' / n).unlink()
    for s in slots:
        shutil.rmtree(nights / s)
    asked, begin = len(state['seen']), time.perf_counter()
    again = walk()
    check(len(state['seen']) == asked, f'키 없이 — LLM에 한 번도 보내지 않는다({time.perf_counter() - begin:.0f}초)')
    for n in made:
        check(n in again and told(again[n]) == told(first[n]), f'키 없이 — {n}이 처음과 글자까지 같다')
    for n, field in (('2026-12-03/alone.json', 'wall_seconds'), ('2026-12-03/answers.json', 'wall_seconds'), *((f'{s}/measured.json', f) for s in slots for f in ('쓰는 데', '확인하는 데'))):
        a, b = first[n][field], again.get(n, {}).get(field, -99)
        check(abs(a - b) <= (1.6 if field == 'wall_seconds' else 4), f'키 없이 — {n} 「{field}」 처음 {a}초, 다시 {b}초')
    lost = [x.name for x in (lab / 'output/trace').glob('*--ask-*.json') if '조사한 기록이 없습니다' in x.read_text(encoding='utf-8')]
    check(not lost and (lab / 'output/trace/2026-12-03--ask-1.json').is_file(), '되묻기 — 처음 조사한 기록을 이어 읽는다')
    print('실패', *bad, sep='\n  ') if bad else print('모두 통과')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
