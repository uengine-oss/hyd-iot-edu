"""8회차 실습에서 학생이 조금 다르게 했을 때의 시험 — 도구가 멈춤 · 랩 DB가 꺼짐 · 손으로 고친 파일이 깨짐 · 이름이 다름 · 앞에서 받은 결과가 낡음 · 답안지에 「정할 것」을 더함. 돈 · Docker를 쓰지 않는다.

    python reference/session8_night_slip_trials.py <빈 폴더>      # 랩을 짓는 데 1분, 돌리는 데 1분. 종료 0 = 모두 통과
가짜 LLM과 가짜 그래프는 session8_night_team_trials의 것을 그대로 쓴다. 여기서 보는 것은 두 가지다 — LLM을 켜기 전에 멈추는가(부른 횟수로 잰다), 무엇을 어떻게 고치면 되는지 알리는가.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / 'reference')]
import build_session8_night as B  # noqa: E402
from session8_night_team_trials import KEY, STUB, Relay, state  # noqa: E402

DB_OFF = "    if (Path(__file__).resolve().parents[2] / '.꺼짐').is_file():\n        raise LabDbOff('랩 DB가 아직 없습니다 — 터미널에서 python run.py load로 랩 DB를 켜고 그래프를 올린 뒤 다시 실행합니다.')\n"
bad = []


def check(ok, text):
    print(('통과 ' if ok else '실패 ') + text, flush=True)
    if not ok:
        bad.append(text)


def main():
    root = Path(sys.argv[1])
    lab = root / B.NAME
    if not lab.exists():
        B.build(lab, reference=True)
    head = 'def run(query, params=None, read_only=False):\n'
    assert head in STUB
    (lab / 'app/utils/graph.py').write_text(STUB.replace(head, head + DB_OFF), encoding='utf-8')
    server = ThreadingHTTPServer(('127.0.0.1', 0), Relay)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    (lab / '.env').write_text(f'OPENAI_BASE_URL=http://127.0.0.1:{server.server_port}/v1\nLLM_API_KEY={KEY}\nLLM_MODEL=coding\n', encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'LAB_NIGHT')}
    night, features = lab / 'output/nights/2026-12-03', lab / 'app/features'

    def run(*args):
        """→ (종료 코드, 나온 글, 그동안 LLM을 부른 횟수)."""
        before = len(state['seen'])
        r = subprocess.run([sys.executable, 'run.py', *args, '--no-open'] if args[0] not in ('detect', 'tools') else [sys.executable, 'run.py', *args], cwd=lab, capture_output=True, env=env)
        return r.returncode, (r.stdout + r.stderr).decode('utf-8'), len(state['seen']) - before

    def stops(what, words, *args):
        """이 명령은 LLM을 부르지 않고 멈추며, 이 말들로 알려야 한다."""
        code, said, asked = run(*args)
        check(code != 0 and not asked and 'Traceback' not in said and all(w in said for w in words), f'{what} — {said.strip().splitlines()[-1][:230]}')

    class Changed:
        """파일 하나를 잠깐 바꿔 둔다(new가 None이면 치워 둔다)."""
        def __init__(self, path, new):
            self.path, self.new, self.old = path, new, path.read_bytes()

        def __enter__(self):
            self.path.unlink() if self.new is None else self.path.write_text(self.new(self.old.decode('utf-8')) if callable(self.new) else self.new, encoding='utf-8', newline='')

        def __exit__(self, *_):
            self.path.write_bytes(self.old)
    page = lambda name: (night / name).read_text(encoding='utf-8')
    read = lambda name: json.loads(page(name))
    run('detect')

    # ── 1편 — 답안지와 묶는 시간 ──
    sheet, settings = features / 'incident_expected.csv', features / 'group_settings.json'
    (lab / '.꺼짐').write_text('', encoding='utf-8')
    for command in ('each', 'group', 'alone', 'investigate', 'report', 'review', 'measure', 'morning'):
        code, said, asked = run(command)
        check(code != 0 and not asked and 'python run.py load' in said, f'{command} — 랩 DB가 꺼져 있으면 LLM을 켜기 전에 멈추고 load를 알린다')
    code, said, asked = run('try')
    check(code == 0 and not asked and 'app/features/group.py' in said and '경보 12건 → 묶음 8개: 1 2 11(2호기)' in said and '같은 사건일 수도 있음: 9호기 · 10호기 · 11호기 · 12호기' in said and '아직 넣어 볼 자료가 없습니다' in said and not list(night.glob('*.html')),
          'try — 랩 DB가 꺼져 있어도 만든 코드만 지금 밤의 자료로 돌려 보고, 결과 화면은 만들지 않는다')
    (lab / '.꺼짐').unlink()
    with Changed(sheet, lambda t: t.replace(',1 2 11,', ',1·2·11,').replace(',3 4 5 6,', ',3번 4번 5번 6번,').replace('2026-12-03,3', '2026년 12월 3일,3').replace('2026-12-03,4', '2026-12-03 밤,4').replace('2026-12-03,5', '12월 3일,5')):
        code, said, _ = run('group')
        check(code == 0 and '답안지의 사건 5개 가운데 똑같이 묶은 것 5개' in said, 'group — 답안지의 번호와 날짜를 조금 다르게 적어도 알아듣는다(1·2·11 · 3번 · 2026년 12월 3일 · 12월 3일)')
    with Changed(sheet, lambda t: t.replace('2026-12-03,2', '목요일 밤,2')):
        stops('group — 답안지의 밤을 날짜로 읽지 못하면 파일:줄로 알린다', ('incident_expected.csv:3', '「목요일 밤」'), 'group')
    with Changed(sheet, lambda t: t.replace(',8,', ',없음,')):
        stops('group — 답안지에 경보 번호가 없는 줄', ('incident_expected.csv:5', '경보 번호가 없습니다'), 'group')
    with Changed(settings, '{\n "같은_설비_시간": 6\n "같은_라인_분": 15\n}\n'):
        stops('group — 묶는 시간 파일의 쉼표가 빠짐', ('group_settings.json:3', '쉼표(,)가 빠졌거나'), 'group')
    shutil.move(settings, features / 'grouping_settings.json')
    stops('group — 묶는 시간 파일의 이름이 다름', ('group_settings.json이 없습니다', 'grouping_settings.json'), 'group')
    shutil.move(features / 'grouping_settings.json', settings)
    with Changed(features / 'grouper/instructions.md', None):
        stops('group — 확인 에이전트의 지시가 아직 없음', ('app/features/grouper/에 instructions.md가 아직 없습니다',), 'group')
    state['pairs'] = True
    code, said, _ = run('group')
    state['pairs'] = False
    asked = [u for _, _, u, _ in state['seen'] if u.startswith('같은 사건일') and 'HYD-09' in u][-1]
    check(code == 0 and '답안지의 사건 5개 가운데 똑같이 묶은 것 5개' in said and '일부만' not in said and all(x in page('groups.html') for x in ('9호기와 10호기: 함께 묶음', '11호기 · 12호기: 함께 묶음', '16호기와 18호기는 달라진 값이')) and "['" not in page('groups.html'),
          'group — 까닭을 짝마다 목록으로 적거나 저 혼자인 번호를 적어도, 글로 풀어 호기 이름으로 보이고 묶지 않은 것으로 읽는다')
    with Changed(features / 'grouper/tools.py', lambda t: t.replace("        got, have = nights.summary(asset, tag, start, end), nights.tags(asset)\n", "        return {'값': 'ㄱ' * 50_000}\n", 1)):
        code, said, _ = run('group')
        check(code == 0 and 'read_values 도구가 돌려준 글이 50,0' in said and '도구 오류 1번' in page('groups.html') and '40,000자까지' in page('groups.html'), 'group — 도구가 너무 긴 글을 돌려주면 LLM에게 보내지 않고, 터미널과 화면에 까닭을 알린다')
    check('이 설비들에서 밤새 잰 값: 유온 TS1' in asked and '캐비닛 온도 TS4' in asked, 'group — 묻는 글에 그 설비들에서 재는 값의 이름이 모두 든다')
    run('group')

    # ── 2편 — 맡기기와 만든 도구 ──
    said = (features / 'investigator/instructions.md').read_text(encoding='utf-8')
    check('judge_actions' in said and '맡긴 글에 없으면 마지막 경보가 울린 때로' in said, '조사 에이전트의 지시에 앞 회차와 같은 차례(지금 할 조치는 판단 기능에서)가 있다 — 없으면 「지금 할 조치」가 그때그때 달라진다')
    stops('investigate 3호기 — 사건 번호와 설비를 나란히 보인다', ('사건 번호로 고릅니다', '3번 16호기', '5번 3호기', '2번 9호기 · 10호기 · 11호기 · 12호기'), 'investigate', '3호기')
    fields = features / 'investigator/result_fields.json'
    with Changed(fields, lambda t: t.replace('"정비":', '"정비팀이 할 일":')):
        stops('investigate — 결과 칸의 이름이 다름', ('result_fields.json에 「정비」 칸이 없습니다', '정비팀이 할 일'), 'investigate')
    with Changed(fields, None):
        stops('investigate 3 — 결과 칸이 아직 없음', ('investigator/에 result_fields.json이 아직 없습니다',), 'investigate', '3')
    code, said, _ = run('investigate')
    whole = read('answers.json')['wall_seconds']
    tools = features / 'investigator/tools.py'
    with Changed(tools, lambda t: t.replace("mine = [r for r in nights.rows(nights.folder() / 'state.csv') if r['asset'] == asset]", 'mine = nights.night_span()')):
        code, said, _ = run('investigate', '4번')
        got = next(a for a in read('answers.json')['answers'] if a['incident'] == 4)
        check(code == 0 and '사건 4 — 답함' in said and '도구 오류 1번: read_settings_log' in said and 'app/features/investigator/tools.py:' in said and 'AttributeError' in page('answers.html') and '도구 오류 1번' in page('answers.html') and len(got['tool_errors']) == 1,
              f'investigate — 도구가 멈추면 답함이어도 어느 파일 몇째 줄인지 터미널과 화면에 보인다 — {got.get("tool_errors", [""])[0][:140]}')
    check(read('answers.json')['wall_seconds'] >= whole, f'investigate 4번 — 하나만 다시 맡겨도 다섯을 다 받은 시간은 그대로다({whole}초)')
    run('investigate', '4')
    for text, want, what in (('쿨러 팬 점검, 쿨러 팬 벨트 교체 (점검으로 벨트 처짐을 확인한 뒤 정한다)', [('쿨러 팬 점검', '1'), ('쿨러 팬 벨트 교체', '1')], '이름 둘을 한 줄에 이어 적고 설명을 붙여도 표에서 시간을 찾는다'),
                             ('쿨러 팬 점검으로 확인한 뒤 정한다', [('쿨러 팬 점검으로 확인한 뒤 정한다', None)], '이름이 아닌 글이면 짐작하지 않고 표에 없다고 알린다')):
        state['work'] = text
        run('investigate', '3')
        state['work'] = None
        got = next(a for a in read('answers.json')['answers'] if a['incident'] == 3)
        check([(w['정비'], w.get('정비 시간')) for w in got['work']] == want and ('표준 작업 표에 없음' in page('answers.html')) == (want[0][1] is None or '표에 없는 일' in page('answers.html')), f'investigate — 「정비」 칸: {what}')
    run('investigate', '3')
    words = {'정지 한계는 2.0 mm/s다': '멈추는 값은 2.0 mm/s다', 'OVERHEAT_TRIP이 기록됐다': '과열 정지가 기록됐다', 'REMOTE_AUTO라 허용된다': '원격 자동이라 허용된다', 'TRIP(사유 OVERTEMP)으로 바뀌었다': '정지(사유 과열)로 바뀌었다', 'CE는 80.6이다': '냉각 효율(CE)은 80.6이다'}
    r = subprocess.run([sys.executable, '-X', 'utf8', '-c', f'import json; from app.ui import night_page as p; print(json.dumps([p.easy(x) for x in {list(words)!r}], ensure_ascii=False))'], cwd=lab, capture_output=True, env=env | {'LAB_NIGHT': '2026-12-03'})
    made = json.loads(r.stdout.decode('utf-8') or '[]')
    check(made == list(words.values()), f'화면 — 낱말을 바꾼 자리의 조사가 바꾼 낱말에 맞는다 {[x for x in made if x not in words.values()] or ""}{r.stderr.decode("utf-8")[-200:]}')
    code, said, _ = run('tools')
    check(code == 0 and 'read_values' in said and '도구 7개' in said, 'tools — 에이전트를 적지 않아도 조사 에이전트의 도구 목록이 나온다')
    code, said, _ = run('chart', '16호기', '--tags', 'TS1')
    check(code == 0 and '멈추는 값 65' in (lab / 'output/chart.html').read_text(encoding='utf-8'), 'chart 16호기 — 설비 이름으로 적어도 알아듣는다')

    # ── 3편 — 순서와 보고서 ──
    five = read('answers.json')
    five['answers'][4]['work'] = five['answers'][4]['work'][:1]
    put = lambda value: (night / 'answers.json').write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    four = five | {'answers': [a for a in five['answers'] if a['incident'] != 3]}
    put(four)
    code, said, _ = run('order')
    check(code == 0 and '답이 없는 사건 3 — 16호기의 정비는 빠져 있습니다' in said and '16호기의 정비는 빠져 있습니다' in page('order.html'), 'order — 조사하지 않은 사건의 정비가 빠졌다는 것을 터미널과 순서표 맨 위에 적는다')
    code, said, _ = run('report')
    made = read('report.json')
    check(code == 0 and made['사건'] == 5 and '16호기의 정비는 빠져 있습니다' in page('report.html') and '사건 3 (답 없음)' in state['lead'], 'report — 보고서 맨 위와 종합 에이전트가 받는 글에도 답이 없는 사건이 남고, 사건 수는 다섯 그대로다')
    put(five)
    stops('report — 순서를 계산한 뒤 답이 바뀜', ('정비 순서를 계산한 뒤에 조사한 답이 바뀌었습니다', 'python run.py order'), 'report')
    moved = json.loads(json.dumps(five))
    moved['answers'][3]['경보'] = moved['answers'][2]['경보']
    run('order')
    put(moved)
    stops('report — 다시 묶은 뒤의 옛 답', ('사건 4의 답은 지금과 다르게 묶였을 때',), 'report')
    put(five)
    with Changed(features / 'lead/result_fields.json', lambda t: t.replace('"정할 것": "회의', '"회의에서 정할 것": "회의')):
        stops('report — 종합 에이전트의 결과 칸 이름이 다름', ('lead/result_fields.json에 「정할 것」 칸이 없습니다', '회의에서 정할 것'), 'report')
    state['decide'] = ['**[3호기 팬을 오늘 먼저 볼까요?]**\n왜 지금: 진동이 오른다\n- 3호기부터 본다\n- 16호기부터 본다']
    code, said, _ = run('report')
    check(code == 0 and '줄을 나눈 글로 와서' in said and 'lead/result_fields.json의 「정할 것」 설명' in said, 'report — 칸을 나누려다 글 안에서 줄만 나눴으면 어디를 고칠지 알린다')
    state['decide'] = ['3호기를 오늘 볼지 정한다', '환기 점검을 언제 할지 정한다']
    code, said, _ = run('report')
    check(code == 0 and '줄을 나눈 글로 와서' not in said, 'report — 한 줄짜리 글로 온 것은 그대로 둔다')
    state['decide'] = ['3호기(HYD-03, 사건 5) 쿨러 팬 점검을 오늘 할지 정한다']
    state['named'] = lambda key, user: ' '.join(re.search(rf'(?m)^- (.+?) · ([^·\n]+) · [\d.]+시간 .*답에 쓸 번호 {key}\)', user).groups())      # 번호 대신 「3호기 쿨러 팬 점검」으로 적는 답
    code, said, _ = run('report')
    check(code == 0 and all(w['판단'] in ('미뤄도 된다', '미루면 안 된다') for w in read('report.json')['미룸']) and '판단을 찾지 못했습니다' not in said, 'report — 미룬 정비를 번호 대신 설비와 정비 이름으로 적은 답도 그 정비의 판단으로 읽는다')
    check('3호기(사건 5) 쿨러 팬 점검을' in page('report.html'), 'report — 괄호 안의 설비 코드만 지우고 괄호는 살린다')
    state['named'], state['linked'] = (lambda key, user: f'정비 {key[0]}번째'), [3, 16]
    code, said, _ = run('report')
    check(read('report.json')['함께 읽고 알게 된 것'][0]['사건'] == [5, 3] and '3호기 · 16호기' in page('report.html'), 'report — 사건 번호 자리에 설비 번호를 적은 답도 그 설비의 사건으로 읽는다')
    check(code == 0 and '판단을 찾지 못했습니다 — 답에 적힌 이름: 정비 ' in said and '「답에 쓸 번호」' in said and '판단이 적혀 있지 않음' in page('report.html'), 'report — 어느 정비의 판단인지 알 수 없는 이름이면, 무슨 이름으로 왔고 무엇을 고칠지 알린다')
    state['decide'] = state['named'] = None
    state['linked'] = [3, 5]
    run('report')

    # ── 4편 — 손으로 고친 보고서, 재기 ──
    report, line = night / 'report.json', next(k for k, x in enumerate(page('report.json').split('\n'), 1) if '"까닭": "' in x and '의 까닭' in x)
    at = lambda change: (lambda t: '\n'.join(change(x) if k == line else x for k, x in enumerate(t.split('\n'), 1)))
    with Changed(report, at(lambda x: x.rstrip(',').rstrip('"') + (',' if x.endswith(',') else ''))):
        stops('review — 까닭을 지우다 닫는 따옴표까지 지움', (f'report.json:{line}', '닫는 큰따옴표', 'Ctrl+Z', 'python run.py report'), 'review', '--no-fix')
    with Changed(report, at(lambda x: x.replace('"까닭": "', '"까닭": “').replace('의 까닭"', '의 까닭”'))):
        stops('review — 둥근 따옴표로 적음', (f'report.json:{line}', '“ ” 꼴'), 'review', '--no-fix')
    with Changed(report, lambda t: t.replace('"정비 시간": 1.0', '"정비 시간": "3"', 1)):
        stops('review — 정비 시간을 글로 적음', ('「정비 시간」은 따옴표 없이 숫자로만', '"3"'), 'review', '--no-fix')
    before = {p: p.stat().st_mtime_ns for p in (lab / 'output').rglob('*') if p.is_file()}
    code, said, asked = run('try')
    check(code == 0 and not asked and all(x in said for x in ('app/features/order.py', '새로 할 정비 4가지', '오늘 1. HYD-16', 'app/features/check_report.py', '곳을 짚었습니다', '도구 7개를 읽었습니다')) and before == {p: p.stat().st_mtime_ns for p in (lab / 'output').rglob('*') if p.is_file()},
          'try — 순서 코드와 검사 코드가 낸 값을 보이고, 결과 파일은 하나도 건드리지 않는다')
    with Changed(features / 'order.py', 'def plan(works, hours, rules):\n    return works[0]["정비시간"]\n'):
        code, said, asked = run('try')
        check(code == 1 and not asked and 'order.py:2' in said and 'KeyError' in said and 'app/features/check_report.py' in said and 'Traceback' not in said, 'try — 멈추는 코드가 있으면 파일:줄을 대고, 나머지 코드는 마저 돌려 본다')
    with Changed(features / 'check_report.py', None):
        code, said, asked = run('try')
        check(code == 0 and not asked and '아직 없는 코드 — app/features/check_report.py(꼴은 app/utils/review.py 맨 위 설명)' in said, 'try — 뒤 명령이 찾을 코드가 그 자리에 없으면 자리와 꼴을 알린다(다른 이름으로 지어 두면 여기서 드러난다)')
    moved_system = root / '정비시스템'
    shutil.move(root / 'maintenance-system', moved_system)
    stops('review — 옆 폴더가 없음', ('maintenance-system/requests.csv', '받은 폴더의 자리를 바꾸지 않았는지'), 'review', '--no-fix')
    shutil.move(moved_system, root / 'maintenance-system')
    run('measure', '--times', '0') if not (lab / 'data/past').is_dir() else None
    answer_sheet = lab / 'data/past/report_expected.csv'
    with Changed(answer_sheet, lambda t: t + '2026-12-03,HYD-16,팬 최대 운전,미루면 안 된다,또 멈춘다\n'):
        stops('measure — 순서표에 없는 이름을 답안지에 더함', ('report_expected.csv:7', '정비 순서표에 없어', '「정비」 칸에 정할 것'), 'measure', '--times', '1')
    with Changed(answer_sheet, lambda t: t + '2026-12-03,HYD-16,정할 것,하면 안 된다,또 멈춘다\n'):
        stops('measure — 정할 것을 잴 말을 적지 않음', ('report_expected.csv:7', '있어야 하거나 없어야 할 말'), 'measure', '--times', '1')
    with Changed(answer_sheet, lambda t: t + '2026-12-03,HYD-03,정할 것,환기 점검이 있다,오늘 무엇이 밀리는지 적혀 있어야 한다\n2026-12-03,HYD-16,정할 것,58.3이 없다,아침 6시 상태로는 또 멈춘다\n2026-12-03,HYD-03,정할 것,58.3이 있다,일부러 틀린 줄\n'):
        code, said, _ = run('measure', '--times', '1')
        text = (lab / 'output/measure.html').read_text(encoding='utf-8')
        check(code == 0 and '3호기 정할 것 — 붙이기 전 1번 가운데 1번, 붙인 뒤 1번 맞음(답안지: 환기 점검이 있다)' in said and '16호기 정할 것 — 붙이기 전 1번 가운데 1번' in said and '3호기 정할 것 — 붙이기 전 1번 가운데 0번, 붙인 뒤 0번 맞음(답안지: 58.3이 있다)' in said
              and '답안지와 맞춰 본 것 — 붙이기 전 6번 가운데' in text and '3호기 쿨러 팬 점검 — 붙이기 전 1번 가운데 0번, 붙인 뒤 1번 맞음' in said, 'measure — 정할 것에 있어야 하는 말과 없어야 하는 말도 답안지에 더해 잰다' + ('' if code == 0 else '\n' + said[-900:]))
    check((lab / 'output/nights/2026-12-03--m1/measured.json').is_file(), 'measure — 밤마다 앞뒤가 남는다')
    leaked = [x.name for x in (lab / 'output').rglob('*') if x.is_file() and KEY in x.read_text(encoding='utf-8', errors='ignore')]
    check(not leaked, '키가 결과에 남지 않는다')
    (lab / '.env').unlink()
    print('실패', *bad, sep='\n  ') if bad else print('모두 통과')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
