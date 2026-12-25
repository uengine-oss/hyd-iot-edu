"""8회차 실습을 키 없이 다시 볼 때의 시험 — 완성본(session8_completed.py)이 기대는 것 셋을 본다. 같은 글을 두 번 보내는 명령들(재기 · 사건을 골라 맡겼다가 다시 맡기기 · 확인만 했다가 다시 확인하기)에서 저마다 제 답이 나오는가 · 걸린 시간이 답을 처음 받을 때의 것으로 나오는가 · 되물을 때 조사한 기록을 이어 읽는가. 돈 · Docker를 쓰지 않는다.

    python reference/session8_night_replay_trials.py <빈 폴더> [--깨뜨림]      # 랩을 짓는 데 1분, 돌리는 데 3분. 종료 0 = 모두 통과
가짜 LLM과 가짜 그래프는 session8_night_team_trials의 것을 쓰되, 답할 때마다 글이 달라지게 한다 — 실제 모델은 같은 글을 받아도 답이 매번 다르다. --깨뜨림은 답 기록을 나누는 줄(run.py)을 빼고 돌려, 이 시험이 그것을 잡는지 본다(실패가 나와야 맞다).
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

    def reply(self, message, why):
        if why == 'stop':
            message = message | {'content': re.sub(r'"(원인|짚은 것)": "(?!없음)', lambda m: f'{m[0]}{next(count)}번째 ', message['content'])}
        super().reply(message, why)


def main():
    root = Path(sys.argv[1])
    lab = root / B.NAME
    B.build(lab, reference=True)
    (lab / 'app/utils/graph.py').write_text(STUB, encoding='utf-8')
    if '--깨뜨림' in sys.argv:
        p = lab / 'run.py'
        text = p.read_text(encoding='utf-8')
        cut = re.sub(r'(?m)^    lab_agent\.RESPONSES \+= .*\n', '', text)
        assert cut != text
        p.write_text(cut, encoding='utf-8', newline='\n')
    server = ThreadingHTTPServer(('127.0.0.1', 0), Varied)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    (lab / '.env').write_text(f'OPENAI_BASE_URL=http://127.0.0.1:{server.server_port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL=coding\n', encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'LAB_NIGHT', 'LAB_SLOT')}
    nights = lab / 'output/nights'
    state['work'], state['more'] = ['쿨러 팬 점검'], True      # more = 검토자가 볼 때마다 한 줄을 짚는다
    slots = [f'{n}--m{k}' for n in ('2026-11-26', '2026-11-30', '2026-12-03') for k in (1, 2)]
    made = ['2026-12-03/alone.json', '2026-12-03/answers.json', '2026-12-03/review.json', '2026-12-03/report.json', *(f'{s}/measured.json' for s in slots)]

    def run(*args):
        r = subprocess.run([sys.executable, 'run.py', *args, *([] if args[0] == 'detect' else ['--no-open'])], cwd=lab, capture_output=True, env=env)
        said = (r.stdout + r.stderr).decode('utf-8')
        if r.returncode:
            check(False, f'{" ".join(args)} — 끝 코드 {r.returncode}: {said.strip()[-600:]}')
        return said

    def walk():
        read = lambda n: json.loads((nights / '2026-12-03' / n).read_text(encoding='utf-8'))
        run('investigate', '3')
        early = {'investigate 3': read('answers.json')}
        slow['초'] = 1.5
        run('alone')
        run('investigate')
        slow['초'] = 0
        run('order')
        run('report')
        run('review', '--no-fix')
        early['review --no-fix'] = read('review.json')
        run('review')
        run('measure')
        return early | {n: json.loads((nights / n).read_text(encoding='utf-8')) for n in made if (nights / n).is_file()}

    told = lambda v: re.sub(r'"(?:seconds|wall_seconds|쓰는 데|확인하는 데|걸린 초|초|때|written_at)": (?:[\d.]+|"[^"]*")', '', json.dumps(v, ensure_ascii=False))
    run('detect')
    run('group')
    first = walk()
    pair = lambda got, n: [told(got[f'{n}--m{k}/measured.json']['전']) for k in (1, 2)]
    check(len(first) == len(made) + 2 and all(len(set(pair(first, n))) == 2 for n in ('2026-11-26', '2026-11-30', '2026-12-03')), '키가 있을 때 — 같은 밤의 두 보고서는 글이 서로 다르다')
    third = lambda v: told(next(a for a in v['answers'] if a['incident'] == 3)['answer'])
    check(third(first['investigate 3']) != third(first['2026-12-03/answers.json']) and told(first['review --no-fix']) != told(first['2026-12-03/review.json']), '키가 있을 때 — 골라 맡긴 답과 다시 맡긴 답, 확인만 한 답과 다시 확인한 답이 서로 다르다')

    server.shutdown()
    (lab / '.env').unlink()
    for n in ('alone.json', 'answers.json', 'review.json', 'report.json', 'order.json'):
        (nights / '2026-12-03' / n).unlink()
    for s in slots:
        shutil.rmtree(nights / s)
    asked, begin = len(state['seen']), time.perf_counter()
    again = walk()
    check(len(state['seen']) == asked, f'키 없이 — LLM에 한 번도 보내지 않는다({time.perf_counter() - begin:.0f}초)')
    for n in ('investigate 3', 'review --no-fix', *made):
        check(n in again and told(again[n]) == told(first[n]), f'키 없이 — {n}이 처음과 글자까지 같다')
    for n, field in (('2026-12-03/alone.json', 'wall_seconds'), ('2026-12-03/answers.json', 'wall_seconds'), *((f'{s}/measured.json', f) for s in slots for f in ('쓰는 데', '확인하는 데'))):
        a, b = first[n][field], again.get(n, {}).get(field, -99)
        check(.5 <= b <= a + 1.6, f'키 없이 — {n} 「{field}」 처음 {a}초, 다시 {b}초(답을 기다린 시간이라 0에 가깝지 않고, 프로그램을 켜는 시간이 빠져 처음보다 길지 않다)')
    lost = [x.name for x in (lab / 'output/trace').glob('*--ask-*.json') if '조사한 기록이 없습니다' in x.read_text(encoding='utf-8')]
    check(not lost and (lab / 'output/trace/2026-12-03--ask-1.json').is_file(), '되묻기 — 처음 조사한 기록을 이어 읽는다')
    print('실패', *bad, sep='\n  ') if bad else print('모두 통과')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
