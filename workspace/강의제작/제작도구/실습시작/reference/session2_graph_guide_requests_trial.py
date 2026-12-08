"""2회차 그래프 랩(실전반 판 — 통합반 단계를 모두 품는다)을 가이드의 부탁 글과 Browser 쿼리 그대로 강사의 길을 끝까지 돈다(코딩랩 길 11의 「가이드 글 그대로 한 번」,
감독 멈춤 ② 판정의 「그래프 랩은 v91 뒤로 바뀐 부탁 글을 그대로 보낸 적이 없다 — 녹화가 그 글을 쓰니 한 번은 본다」). 설계 랩 판은 session2_guide_requests_trial.py.

강사처럼: 부탁을 보내고(rehearsal_turn.sh — 학생 역 Codex 계정 · 녹화와 같은 모델), 그 사이에 자기 터미널에서 python run.py …를 돌리고(학생 조건),
가이드가 Browser에 치게 하는 쿼리를 그대로 랩 DB에 보낸다(제공 코드 graphlab.send — Browser와 같은 HTTP 길). 질문 쿼리는 Codex가 questions.cypher의 「// 질문 N」 아래 적은
쿼리를 그대로 보내고, 가이드대로 쿼리 안의 물을 값을 다른 값으로 바꿔 한 번 더 보낸다.
판정은 하지 않는다 — 턴마다 Codex의 답, 명령 출력, Browser 결과를 기록에 남기고, 끝에 넣은 수 · 다시 넣은 뒤 수 · 질문마다 쿼리 결과와 기대 답(expected.csv)이
원자료에서 따로 센 참값과 뜻이 같은지를 숫자로 적는다(사람이 그 기록을 읽고 정한다). 끝나면 이 시험이 띄운 랩 DB 컨테이너를 익명 볼륨째 지운다.

python reference/session2_graph_guide_requests_trial.py <학생 ZIP(실전반 graph-lab)> --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더>/<새 이름>
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING (rehearsal_turn.sh와 같다)
"""
from pathlib import Path
import argparse
import csv
import html
import io
import json
import os
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import session2_graph_lab as GL      # noqa: E402
import session2_design_trials as T      # noqa: E402 — 견줄 꼴(key)
import session2_graph_design_trials as GT      # noqa: E402 — 랩 DB에 묻기 · 참값 · 컨테이너
import session2_guide_requests_trial as GR      # noqa: E402 — ZIP 풀기 · 턴 보내기
from session2_project_trials import STUDENT, command      # noqa: E402

NEW, GO = 'new', 'resume'
NEW_VALUES = GL.DD.NEW_VALUES
# 질문마다 (부탁이 쿼리에 적게 한 물을 값, 가이드대로 바꿔 한 번 더 물을 값)
ASKED = {1: ('HYD-01', 'HYD-04'), 2: ('유온', '토출 압력'), 3: ('커플링 탄성체', '펌프 축 씰 키트(고온형 FKM)'), 4: ('2020-01-01', '2021-01-01'),
         5: (NEW_VALUES[1], NEW_VALUES[0])}
# 가이드가 Browser에 치게 하는 쿼리 — 가이드 글과 같은지 시작할 때 본다(다르면 멈춘다)
CREATE = "CREATE (:Asset {id: 'HYD-01'})"
BROWSER = {
    '03': [CREATE, CREATE, 'MATCH (a:Asset) RETURN count(a)'],
    '05': ['MATCH (c:Component) RETURN count(c)', 'MATCH (a:Asset) RETURN a.code, a.installed, valueType(a.installed)'],
    '06': ["MATCH (a:Asset {code: 'HYD-01'})-[r1:HAS_COMPONENT]->(c:Component)-[r2:HAS_SENSOR]->(s:Sensor) RETURN a, r1, c, r2, s",
           'MATCH (s:Sensor) WHERE s.limit IS NOT NULL RETURN s.id, s.limit, s.limitType',
           "MATCH (c:Component)-[:HAS_COMPONENT]->(a:Asset {code: 'HYD-01'}) RETURN c"],
    '08': ['MATCH (n) RETURN labels(n)[0] AS 클래스, count(n) AS 개수'],
}
# 강사의 길 — (가이드 단계, 할 일). 부탁은 가이드 「정답 보기」의 글 그대로(GL의 같은 객체), 새 대화는 가이드의 note대로.
PATH = [('01', ('run',)), ('01', ('run', 'db')),
        ('02', ('ask', GL.EXPECT, NEW)), ('02', ('expected', 'base')),
        ('03', ('ask', GL.CONSTRAINT, GO)), ('03', ('run', 'constraints')), ('03', ('browser',)),
        ('04', ('ask', GL.LOAD_DRAFT, GO)), ('04', ('ask', GL.LOAD_PICK, GO)),
        ('05', ('run', 'load')), ('05', ('counts', '넣은 뒤')), ('05', ('browser',)),
        ('06', ('browser',)),
        ('07', ('ask', GL.Q1, GO)), ('07', ('question', 1, 'base')), ('07', ('ask', GL.Q2, GO)), ('07', ('question', 2, 'base')),
        ('07', ('ask', GL.Q3, GO)), ('07', ('question', 3, 'base')), ('07', ('ask', GL.Q4, GO)), ('07', ('question', 4, 'base')),
        ('07', ('run', 'load')), ('07', ('counts', '다시 넣은 뒤')),
        ('08', ('ask', GL.UNIT_ADD, GO)), ('08', ('run', 'add')), ('08', ('counts', '더한 뒤')), ('08', ('browser',)),
        ('08', ('ask', GL.UNIT_EXPECT, GO)), ('08', ('expected', 'unit')), ('08', ('ask', GL.UNIT_Q5, GO)),
        *[('08', ('question', n, 'unit')) for n in (1, 2, 3, 4, 5)]]
NAMES = {id(getattr(GL, name)): name for name in ('EXPECT', 'CONSTRAINT', 'LOAD_DRAFT', 'LOAD_PICK', 'Q1', 'Q2', 'Q3', 'Q4', 'UNIT_ADD', 'UNIT_EXPECT', 'UNIT_Q5')}
MARK = re.compile(r'^\s*//\s*질문\s*(\d+)')


def guide_has_browser_queries(practice):
    """Browser 쿼리가 가이드 글 그대로인지 — 가이드가 바뀌었는데 이 시험이 옛 쿼리를 보내면 시험이 아니다."""
    guide = html.unescape(next(practice.glob('*_guide.html')).read_text(encoding='utf-8'))
    missing = [q for queries in BROWSER.values() for q in queries if q not in guide]
    if missing:
        raise SystemExit(f'가이드에 없는 Browser 쿼리: {missing} — 가이드(session2_graph_lab.steps)에 맞춰 BROWSER를 고칩니다.')


def question_queries(lab):
    """questions.cypher → {질문 번호: [쿼리, …]} — 「// 질문 N」 줄 아래에서 다음 표시 줄 앞까지, // 주석 줄을 빼고 ;로 나눈다."""
    out, current = {}, None
    for line in (lab / 'app/features/questions.cypher').read_text(encoding='utf-8-sig').splitlines():
        found = MARK.match(line)
        if found:
            current = int(found.group(1))
            out.setdefault(current, [])
            continue
        if current is None or line.strip().startswith('//'):
            continue
        out[current].append(line)
    return {n: [q.strip() for q in '\n'.join(lines).split(';') if q.strip()] for n, lines in out.items()}


def rows_key(found):
    return sorted(T.key(['' if x is None else (json.dumps(x, ensure_ascii=False) if isinstance(x, (dict, list)) else str(x)) for x in row]) for row in found['rows'])


def expected_rows(lab):
    """expected.csv → {(질문 번호, 물을 값): 정렬한 답 줄들} — # 줄은 설명, 맨 끝 근거 칸의 쉼표는 근거 글로 본다."""
    text = (lab / 'app/features/expected.csv').read_text(encoding='utf-8-sig')
    lines = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith('#')]
    reader = csv.reader(io.StringIO('\n'.join(lines)))
    header = next(reader, [])
    if header[:3] != ['번호', '물을_값', '답']:
        return {'머리 줄이 다름': header}
    out = {}
    for row in reader:
        if len(row) < 3 or not row[0].strip():
            continue
        number = re.sub(r'\D', '', row[0])
        out.setdefault((int(number) if number else row[0], row[1].strip()), []).append(T.key([v.strip() for v in row[2].split('|')]))
    return {k: sorted(v) for k, v in out.items()}


def compare(got, truth, numbers):
    """{'질문 · 값': {참값 줄, 꺼낸 줄, 뜻이 같음}} — 참값에 없는 질문 · 값을 적었으면 그 몫도 따로 적는다."""
    keys = sorted(k for k in truth if k[0] in numbers)
    out = {f'{k[0]} · {k[1]}': {'참값 줄': len(truth[k]), '적은 줄': len(got.get(k, [])), '뜻이 같음': got.get(k) == truth[k]} for k in keys}
    extra = sorted(str(k) for k in got if k not in truth)
    if extra:
        out['참값에 없는 질문 · 값'] = extra
    return out


def ask_question(lab, n, truth):
    queries = question_queries(lab).get(n, [])
    record = {'질문': n, '적힌 쿼리 수': len(queries), '쿼리': queries[:2]}
    if len(queries) != 1:
        record['물음'] = 'questions.cypher에서 이 질문의 쿼리를 하나로 찾지 못함'
        return record
    query = queries[0]
    first, second = ASKED[n]
    pairs = [(first, query)]
    if query.count(first) == 1:
        pairs.append((second, query.replace(first, second)))
    else:
        record['바꿔 묻기'] = f'쿼리 안에서 물을 값 「{first}」을 하나로 찾지 못함({query.count(first)}곳) — 바꿔 묻지 않음'
    found = GT.ask(lab, [(q, {}) for _, q in pairs])
    for (value, _), f in zip(pairs, found):
        if f['error']:
            record[value] = {'오류': f['error']}
            continue
        got = rows_key(f)
        want = truth.get((n, value), [])
        record[value] = {'참값 줄': len(want), '꺼낸 줄': len(got), '뜻이 같음': got == want, '앞 세 줄': f['rows'][:3]}
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or args.practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    out.mkdir(parents=True)
    practice = args.practice.resolve()
    lab = GR.unzip(args.zip, practice)
    guide_has_browser_queries(practice)
    truth = {'base': GT.truth_with_new_unit(lab, out, False), 'unit': GT.truth_with_new_unit(lab, out, True)}
    browser = {step: list(queries) for step, queries in BROWSER.items()}
    record, summary, n = [], {'질문마다': {}, '기대 답': {}, '개수': {}}, 0
    try:
        built = None
        for step, item in PATH:
            kind = item[0]
            if kind == 'ask':
                _, request, mode = item
                n += 1
                answer, log = GR.send(lab, out, n, request['text'], mode)
                record.append({'단계': step, '부탁': NAMES[id(request)], '대화': mode, '답 앞부분': answer[:600],
                               '모델': [line for line in log.splitlines() if line.startswith(('[모델]', '[추론]', '[토큰]'))]})
            elif kind == 'run':
                run = subprocess.run([sys.executable, 'run.py', *item[1:], '--no-open'], cwd=lab, capture_output=True, env=os.environ | STUDENT)
                output = (run.stdout + run.stderr).decode('utf-8', 'replace')      # 학생 조건 — 끝 코드는 기록만 한다(넣지 못함도 강사가 보는 결과다)
                record.append({'단계': step, '명령': ' '.join(['python run.py', *item[1:]]), '끝 코드': run.returncode, '출력': output.splitlines()[:40]})
            elif kind == 'browser':
                queries = browser[step]
                found = GT.ask(lab, [(q, {}) for q in queries])
                record.append({'단계': step, 'Browser': [{'쿼리': q, '결과': f['rows'][:12] if f['rows'] is not None else None, '줄 수': len(f['rows']) if f['rows'] is not None else None,
                                                          '오류': f['error']} for q, f in zip(queries, found)]})
            elif kind == 'counts':
                if built is None:
                    built = json.loads(command(lab, '-c', GT.MODEL_PROBE).strip().splitlines()[-1])
                    summary['개수']['받은 모델대로 엮은 수'] = built
                summary['개수'][item[1]] = GT.counts(lab)
                record.append({'단계': step, '개수': item[1], '랩 DB': summary['개수'][item[1]]})
            elif kind == 'expected':
                got = expected_rows(lab)
                numbers = (1, 2, 3, 4) if item[1] == 'base' else (1, 2, 3, 4, 5)
                summary['기대 답'][item[1]] = compare(got, truth[item[1]], numbers) if '머리 줄이 다름' not in got else got
                record.append({'단계': step, '기대 답': item[1], '견줌': summary['기대 답'][item[1]]})
            elif kind == 'question':
                _, number, which = item
                result = ask_question(lab, number, truth[which])
                summary['질문마다'][f'{which} · 질문 {number}'] = result
                record.append({'단계': step, '질문 쿼리': result})
            (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8')
    finally:
        for path in sorted((lab / 'app/features').glob('*')):
            if path.is_file():
                (out / f'마지막_{path.name}').write_text(path.read_text(encoding='utf-8-sig'), encoding='utf-8')
        name = GT.container_of(lab)
        if name:
            subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True)
            left = subprocess.run(['docker', 'ps', '-a', '--filter', f'name=^{name}$', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip()
            summary['컨테이너'] = f'{name} — ' + ('남아 있음' if left else '지움(익명 볼륨째)')
        (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=1, default=str))


if __name__ == '__main__':
    main()
