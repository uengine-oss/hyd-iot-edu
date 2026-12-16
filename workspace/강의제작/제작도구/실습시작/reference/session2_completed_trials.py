"""2회차 완성본 도구(session2_completed.py)의 시험 — 강사 답안으로 만든 가짜 녹화 폴더에서 네 완성본(설계 · 그래프 × 통합반 · 실전반)을 지어 본다. 수업 LLM은 부르지 않는다.

설계 랩의 녹화는 이 PC의 가짜 LLM 서버(127.0.0.1)가 강사 스키마로 답한다 — 질문 셋(실전반은 넷)으로 한 번, 질문을 더해 한 번 draft를 돌린 폴더다.
그래프 랩은 강사의 매핑 표 · 질문 쿼리를 넣은 폴더다(완성본 도구가 랩 DB를 실제로 띄워 묻고 지운다).
일부러 깨뜨린 셋 — 제공 코드를 고친 폴더 · 받은 그대로인 폴더 · 다른 반 폴더 — 은 까닭을 대며 멈춰야 한다. ZIP에 .env와 키가 들지 않는 것도 본다.

python reference/session2_completed_trials.py --out 작업/<작업 폴더>/검사/<새 이름> [--only ontology|graph]
"""
from pathlib import Path
import argparse
import http.server
import json
import shutil
import sys
import threading
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import session2_completed as C      # noqa: E402
import session2_feature_answers as A      # noqa: E402
import session2_feature_trials as T      # noqa: E402

FAKE_KEY = 'trial-key-0000'


class FakeLLM(http.server.BaseHTTPRequestHandler):
    reply = ''

    def do_POST(self):
        self.rfile.read(int(self.headers['Content-Length']))
        body = json.dumps({'model': 'fake', 'choices': [{'finish_reason': 'stop', 'message': {'content': type(self).reply}}]}).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def recorded(kind, course, out, port):
    """녹화를 마친 것과 같은 랩 폴더."""
    practical = course == '실전반'
    folder = out / f'녹화-{course}' / f'{kind}-lab'
    shutil.copytree(C.COURSES[course]['dest'] / folder.name, folder)
    if kind == 'graph':
        if practical:
            T.put_in_place(folder)
        T.write(folder, {'app/features/mapping.csv': A.MAPPING_HEAD + '\n' + A.MAPPING + (A.PRACTICAL_MAPPING if practical else ''),
                         'app/features/questions.cypher': A.QUERIES_HEAD + '\n\n' + A.QUERIES + (A.PRACTICAL_QUERY if practical else '')})
        return folder
    (folder / '.env').write_text(f'OPENAI_BASE_URL=http://127.0.0.1:{port}/v1\nLLM_API_KEY={FAKE_KEY}\nLLM_MODEL=coding\n', encoding='utf-8')
    T.write(folder, {'app/features/draft_schema.py': A.DRAFT_SCHEMA, 'app/features/criteria.md': A.CRITERIA})
    three = T.drop(T.drop(A.schema(), 'properties.csv', ('Asset,installed,',)), 'paths.csv', ('4,',))
    rounds = [((1, 2, 3, 4), A.schema()), ((1, 2, 3, 4, 5), A.schema(True))] if practical else [((1, 2, 3), three), ((1, 2, 3, 4), A.schema())]
    for numbers, schema in rounds:
        FakeLLM.reply = T.reply_of(schema)
        T.write(folder, {'app/features/questions.md': T.questions_of(numbers), 'app/features/expected.csv': T.only_numbers(A.expected_csv(practical), numbers)})
        # 질문 목록의 「- 」 줄까지 든 글은 답안지와 견주는 몫이라 강사 글 전체를 쓰는 마지막 바퀴에만 있으면 된다
        code, text = C.run_lab(folder, 'draft', '--no-open')
        assert code == 0, text[-2000:]
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--only', choices=['ontology', 'graph'])
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f'{out}: 이미 있습니다.')
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), FakeLLM)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    results = []

    def check(name, ok, seen=''):
        results.append(ok)
        print(('통과' if ok else '실패'), name, seen if not ok else '')

    def stops(name, mark, *call):
        try:
            C.completed(*call)
        except SystemExit as why:
            check(name, mark in str(why), str(why))
        else:
            check(name, False, '멈추지 않음')
    try:
        for kind in ([args.only] if args.only else ['ontology', 'graph']):
            for course in ('통합반', '실전반'):
                source = recorded(kind, course, out / kind, server.server_port)
                archive = out / kind / f'완성본-{course}' / f'{kind}-lab-completed.zip'
                try:
                    screens = C.completed(kind, course, source, archive)
                except SystemExit as why:
                    check(f'{kind} {course} 완성본', False, str(why))
                    continue
                with zipfile.ZipFile(archive) as z:
                    names, data = z.namelist(), b''.join(z.read(n) for n in z.namelist())
                check(f'{kind} {course} 완성본 — 새 폴더에서 키 없이 {" · ".join(screens)}', True)
                check(f'{kind} {course} ZIP에 .env · 키 · 랩 DB 연결 없음', not any(n.endswith(('.env', '.lab_connection.json')) for n in names) and FAKE_KEY.encode() not in data, names)
                (archive.parent / '화면.txt').write_text('\n\n'.join(f'== {k}\n{v}' for k, v in screens.items()), encoding='utf-8')
            good = out / kind / '녹화-통합반' / f'{kind}-lab'
            broken = out / kind / '깨뜨림-제공코드' / good.name
            shutil.copytree(good, broken)
            (broken / 'run.py').write_bytes((broken / 'run.py').read_bytes() + b'\n')
            stops(f'{kind} 제공 코드를 고친 폴더 → 멈춤', 'run.py', kind, '통합반', broken, out / 'no.zip')
            raw = out / kind / '깨뜨림-빈폴더' / good.name
            shutil.copytree(C.COURSES['통합반']['dest'] / good.name, raw)
            stops(f'{kind} 받은 그대로인 폴더 → 멈춤', '받은 그대로', kind, '통합반', raw, out / 'no.zip')
            stops(f'{kind} 다른 반 폴더 → 멈춤', '녹화한 랩 폴더가 아닙니다', kind, '실전반', good, out / 'no.zip')
    finally:
        server.shutdown()
    print(f'{sum(results)}/{len(results)} 통과')
    raise SystemExit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
