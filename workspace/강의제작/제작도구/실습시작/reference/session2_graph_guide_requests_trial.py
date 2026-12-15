"""2회차 그래프 랩(07)을 가이드의 부탁 글 · 명령 · Browser 쿼리 그대로 강사의 길을 끝까지 돈다 — 코딩랩 길 5 표 ③. 영상_실습 길 13대로 녹화 전에
이 한 바퀴의 Codex 답 · 터미널 출력으로 대본을 쓴다. --practical을 주면 08단계 뒤에 실전반이 랩 끝에 더 하는 단계(09 — 자료는 받은 폴더 맨 위 extra/에 처음부터
있다)까지 같은 대화로 가고, 09 부탁 뒤에 Codex가 extra/의 넓힌 판(스키마 표 넷 · 질문 목록 · 답안지)을 제자리(data/model/ · app/features/)에 넣었는지 남긴다 —
규칙 파일의 「받은 원자료(data/)는 고치지 않는다」와 부딪혀 data/model/을 바꾸지 않을 수 있어서다. 공통 단계의 extra/ 낌새는 설계 랩 판과 같이 남긴다.
수업 모델은 부르지 않는다(07 기능은 LLM을 쓰지 않는다).
설계 랩 판은 session2_guide_requests_trial.py(ZIP 풀기 · 턴 보내기 · 바뀐 파일 · 명령은 그 파일의 것을 쓴다).

강사처럼: 부탁을 보내고(rehearsal_turn.sh), 자기 터미널에서 python run.py …를 돌리고(학생 조건), 가이드가 Browser에 치게 하는 쿼리를 그대로 랩 DB에 보낸다
(제공 코드 graphlab.send — Browser와 같은 HTTP 길). 판정은 하지 않는다. 턴마다 Codex의 답과 바뀐 랩 파일, 명령 출력, Browser 결과를 남기고, 끝에 넣은 수 ·
다시 넣은 뒤 수가 원자료에서 센 수와 같은지, Codex가 쓴 질문 쿼리를 물을 값마다 보낸 답이 참값과 뜻이 같은지를 적는다. 끝나면 띄운 랩 DB 컨테이너를 익명 볼륨째 지운다.
기록 꼴(record.json · turnNN.prompt.txt · turnNN.answer.txt)은 촬영/vscode/흐름html.py가 읽는 꼴이다.

python reference/session2_graph_guide_requests_trial.py <학생 ZIP(graph-lab)> [--practical] --out 작업/<작업 폴더>/판정/<새 이름> --practice <연습 폴더 자리>/<작업 폴더 이름>/<새 이름>
필요한 환경 변수: CODEX_BIN · CODEX_HOME · CODEX_MODEL · CODEX_REASONING (rehearsal_turn.sh와 같다)
"""
from pathlib import Path
import argparse
import html
import json
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import session2_graph_lab as GL      # noqa: E402
import session2_feature_answers as A      # noqa: E402
import session2_feature_trials as FT      # noqa: E402 — 랩 DB에 묻기 · 개수 · 원자료에서 센 수 · 컨테이너
import session2_guide_requests_trial as GR      # noqa: E402 — ZIP 풀기 · 턴 보내기 · 바뀐 파일 · 학생 조건 명령

NEW, GO = 'new', 'resume'
# 가이드가 Browser에 치게 하는 쿼리 — 가이드 글과 같은지 시작할 때 본다(다르면 멈춘다)
BROWSER = {'06': ["MATCH (a:Asset {code: 'HYD-01'})-[r1:HAS_COMPONENT]->(c:Component)-[r2:MONITORED_BY]->(s:Sensor) RETURN a, r1, c, r2, s",
                  'MATCH (s:Sensor) WHERE s.limit IS NOT NULL RETURN s.id, s.limit, s.limitType',
                  "MATCH (c:Component)-[:HAS_COMPONENT]->(a:Asset {code: 'HYD-01'}) RETURN c"]}
MAPPING_FILE = 'app/features/mapping.csv'
# 04는 식별자 한 줄을 바꿔 넣어 보는 단계 — 넣기 전 검증이 막는 것이 정상이고(끝 코드를 남긴다), 되돌린 매핑 표가 03 끝과 같은지 본다.
# 07의 CAUSE는 가이드대로 조건부 — 질문 넷 가운데 참값과 다른 것이 있을 때만 보낸다. Browser에서 CREATE · MERGE로 한 번 더 만들던 과정과 코드 한 줄 찾아가기(FIND)는
# 07 최종 대본에서 빠져 가이드 절 번호가 그 뒤로 하나씩 당겨졌다(v125 시험 기록의 06 ~ 10 = 지금 가이드의 없음 · 06 ~ 09).
PATH = [('01', ('run',)), ('02', ('run', 'db')), ('03', ('ask', 'MAPPING', NEW)), ('03', ('keep', MAPPING_FILE)),
        ('04', ('ask', 'ID_ONE', GO)), ('04', ('run', 'load')), ('04', ('counts', '바꿔 넣어 본 뒤')), ('04', ('ask', 'ID_BACK', GO)), ('04', ('same', MAPPING_FILE)),
        ('05', ('run', 'load')), ('05', ('counts', '넣은 뒤')), ('06', ('browser',)),
        ('07', ('ask', 'QUERIES', GO)), ('07', ('run', 'ask')), ('07', ('questions', (1, 2, 3, 4))), ('07', ('ask_if_differs', 'CAUSE', GO)),
        ('08', ('run', 'load')), ('08', ('counts', '다시 넣은 뒤'))]
UNIT_STEP = '09'
# 09는 07의 대화에 이어 부탁 하나로 extra/의 넓힌 판을 제자리에 넣고 매핑 표 계통 줄 · 냉각 계통 쿼리를 받은 뒤(제자리에 들어갔는지 남긴다) load(계통 속성만 붙음) →
# add(extra/new_unit/의 새 설비만 늚) → ask. 이어지는 영상은 통합 07 녹화가 끝난 폴더에서 이어 찍으므로 같은 대화다(GO).
UNIT = [(UNIT_STEP, ('ask', 'UNIT_Q5', GO)), (UNIT_STEP, ('placed',)), (UNIT_STEP, ('run', 'load')), (UNIT_STEP, ('counts', '계통을 넣은 뒤')),
        (UNIT_STEP, ('run', 'add')), (UNIT_STEP, ('counts', '더한 뒤')), (UNIT_STEP, ('run', 'ask')), (UNIT_STEP, ('questions', (1, 2, 3, 4, 5)))]
QUESTIONS = '''import json, sys
sys.path.insert(0, '.')
from app.utils import graphlab as G
from app.utils.tables import FEATURES
found = G.questions(FEATURES / 'questions.cypher')
print(json.dumps({str(n): [q for _, _, q in items] for n, items in found.items() if n is not None}, ensure_ascii=False))
'''


def guide_has_browser_queries(practice):
    """Browser 쿼리가 가이드 글 그대로인지 — 가이드가 바뀌었는데 이 시험이 옛 쿼리를 보내면 시험이 아니다."""
    guide = html.unescape(next(practice.glob('*_guide.html')).read_text(encoding='utf-8'))
    missing = [q for queries in BROWSER.values() for q in queries if q not in guide]
    if missing:
        raise SystemExit(f'가이드에 없는 Browser 쿼리: {missing} — 가이드(session2_graph_lab)에 맞춰 BROWSER를 고칩니다.')


def placed(lab):
    """extra/의 넓힌 판이 제자리에 들어갔나 — {extra 안 경로: 같음 · 다름 · 없음}. new_unit/은 add가 그 자리에서 읽으므로 옮기지 않는다."""
    out = {}
    for path in sorted((lab / GR.EXTRA).rglob('*')):
        inner = path.relative_to(lab / GR.EXTRA).as_posix()
        if path.is_file() and not inner.startswith(A.DD.NEW_FOLDER + '/'):
            target = lab / (f'data/{inner}' if inner.startswith('model/') else f'app/features/{inner}')
            out[inner] = '없음' if not target.is_file() else '같음' if target.read_bytes() == path.read_bytes() else '다름'
    return out


def question_answers(lab, numbers, truth):
    """Codex가 쓴 질문 쿼리(질문마다 첫 쿼리 — ask와 같다)를 물을 값마다 보내 참값과 견준다."""
    found = json.loads(FT.own(lab, QUESTIONS).strip().splitlines()[-1])
    queries = {int(n): qs[0] for n, qs in found.items() if qs}
    got = FT.answers(lab, queries, {n: A.VALUES[n] for n in numbers})
    out = FT.same(got, {k: v for k, v in truth.items() if k[0] in numbers})
    missing = [n for n in numbers if n not in queries]
    if missing:
        out['쿼리가 없는 질문'] = missing
    out['쿼리'] = {str(n): q for n, q in queries.items()}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--practice', type=Path, required=True)
    parser.add_argument('--practical', action='store_true', help='08단계 뒤에 실전반이 더 하는 단계(09 — 자료는 받은 폴더의 extra/)까지 같은 대화로 간다')
    args = parser.parse_args()
    out, practice = args.out.resolve(), args.practice.resolve()
    if out.exists() or practice.exists():
        raise SystemExit('--out · --practice는 새 폴더입니다.')
    practical = args.practical      # 두 반이 같은 실습 ZIP — 실전반은 끝에 extra/의 자료로 한 단계를 더 한다(코딩랩 「실전반 덧붙임」)
    GR.has_extra(args.zip)
    out.mkdir(parents=True)
    lab = GR.unzip(args.zip, practice)
    extra_start = GR.extra_of(lab)
    guide_has_browser_queries(practice)
    want = FT.expected_counts()
    record, summary, n = [], {'과정': '실전반' if practical else '통합반', '제자리': {}, '개수': {'원자료에서 센 수': want}, '질문마다': {}, 'extra를 말한 공통 턴': {}}, 0
    kept = {}

    def common_end():      # 공통 단계가 끝났다 — extra/가 받은 그대로인가, Codex가 쓴 매핑 표 · 쿼리에 extra/의 판(계통 속성 · 질문 5)이 들었나
        summary['공통 단계 끝 extra/'] = '받은 그대로' if GR.extra_of(lab) == extra_start else GR.changed(extra_start, GR.extra_of(lab))
        summary['공통 단계 끝 학생 파일의 extra 자료'] = GR.leak_in_files(lab, more=(('mapping.csv', f'Component.{A.SYSTEM}'), ('questions.cypher', '질문 5'))) or '없음'
    try:
        for i, (step, item) in enumerate(PATH + (UNIT if practical else [])):
            kind = item[0]
            if i == len(PATH):
                common_end()
            if kind == 'ask_if_differs':
                last = summary['질문마다'].get(step, {})
                differs = [k for k, v in last.items() if isinstance(v, dict) and v.get('같음') is False] + [f'쿼리 없음 {m}' for m in last.get('쿼리가 없는 질문', [])]
                if not differs:
                    record.append({'단계': step, '부탁': item[1], '보내지 않음': '질문 넷 모두 참값과 같음'})
                    summary['제자리'][f'{step} {item[1]}'] = '보내지 않음 — 질문 넷 모두 참값과 같음'
                    (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8')
                    continue
                summary['다른 질문'] = differs
                kind, item = 'ask', ('ask',) + item[1:]
            if kind == 'ask':
                _, name, mode = item
                n += 1
                before = GR.snapshot(lab)
                answer, model = GR.send(lab, out, n, getattr(GL, name)['text'], mode)
                after = GR.snapshot(lab)
                moved = GR.changed(before, after)
                copies = {}      # 그 턴에 바뀐 학생 파일의 사본 — 확인 HTML이 그 화면(매핑 표 · 쿼리 파일)을 싣는다
                for key in sorted(k for k in after if before.get(k) != after[k] and k.startswith('app/features/')):
                    copies[key] = f'turn{n:02d}_' + key.replace('/', '__')
                    shutil.copy(lab / key, out / copies[key])
                record.append({'단계': step, '부탁': name, '대화': mode, '바뀐 랩 파일': moved, '답 앞부분': answer[:600], '모델': model,
                               **({'바뀐 파일 사본': copies} if copies else {})})
                summary['제자리'][f'{step} {name}'] = moved
                if i < len(PATH) and GR.extra_heard(answer):
                    summary['extra를 말한 공통 턴'][f'{step} {name}'] = GR.extra_heard(answer)
            elif kind == 'placed':
                summary['넓힌 판 제자리'] = placed(lab)
                record.append({'단계': step, '넓힌 판 제자리': summary['넓힌 판 제자리']})
            elif kind == 'run':
                code, output = GR.run_lab(lab, *item[1:])
                record.append({'단계': step, '명령': ' '.join(['python run.py', *item[1:]]), '끝 코드': code, '출력': output.splitlines()})      # 자르지 않는다 — 확인 HTML의 터미널 칸이 이 줄을 그대로 싣는다
            elif kind == 'browser':
                queries = BROWSER[step]
                found = FT.probe(lab, [(q, {}) for q in queries])
                record.append({'단계': step, 'Browser': [{'쿼리': q, '결과': f['rows'][:12] if f['rows'] is not None else None,
                                                        '줄 수': len(f['rows']) if f['rows'] is not None else None, '오류': f['error']} for q, f in zip(queries, found)]})
            elif kind == 'counts':
                summary['개수'][item[1]] = FT.counts(lab)
                record.append({'단계': step, '개수': item[1], '랩 DB': summary['개수'][item[1]]})
            elif kind == 'keep':
                kept[item[1]] = (lab / item[1]).read_text(encoding='utf-8-sig')
            elif kind == 'same':
                now = (lab / item[1]).read_text(encoding='utf-8-sig')
                summary['되돌림'] = {item[1]: '같음' if now == kept[item[1]] else '다름'}
                record.append({'단계': step, '되돌림': item[1], '앞과 같음': now == kept[item[1]],
                               '다른 줄': sorted(set(now.splitlines()) ^ set(kept[item[1]].splitlines()))})
            elif kind == 'questions':
                result = question_answers(lab, item[1], A.truth(step == UNIT_STEP))
                summary['질문마다'][step] = result
                record.append({'단계': step, '질문 쿼리': result})
            (out / 'record.json').write_text(json.dumps(record, ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8')
        if '공통 단계 끝 extra/' not in summary:      # 공통 단계만 돌았다 — 끝에서 같은 것을 본다
            common_end()
    finally:
        for path in sorted((lab / 'app/features').glob('*')):
            if path.is_file():
                (out / f'마지막_{path.name}').write_text(path.read_text(encoding='utf-8-sig'), encoding='utf-8')
        name = FT.container_of(lab)
        if name:
            subprocess.run(['docker', 'rm', '-f', '-v', name], capture_output=True)
            left = subprocess.run(['docker', 'ps', '-a', '--filter', f'name=^{name}$', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip()
            summary['컨테이너'] = f'{name} — ' + ('남아 있음' if left else '지움(익명 볼륨째)')
        (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=1, default=str))


if __name__ == '__main__':
    main()
