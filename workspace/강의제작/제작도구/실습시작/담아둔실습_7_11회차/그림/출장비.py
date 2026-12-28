# -*- coding: utf-8 -*-
"""11회차 새 실습 「출장비 정산」 그림과 포털 설정. 시험용 포털(18088)에 넣고 등록 · 배포한다.
쓰는 법: PYTHONUTF8=1 python 출장비.py [그림만]"""
import json, pathlib, sys, urllib.error, urllib.request
여기 = pathlib.Path(__file__).resolve().parent; src = (여기 / '만들기.py').read_text(encoding='utf-8').replace("__name__ == '__main__'", 'False')
g = {'__file__': str(여기 / '만들기.py'), '__name__': 'm'}; exec(compile(src, '만들기.py', 'exec'), g); g['HERE'] = 여기
build, rep, yes, REST, S, S1, 사람칸 = (g[k] for k in ('build', 'rep', 'yes', 'REST', 'S', 'S1', '사람칸'))
URL, ME = 'http://localhost:18088/svc/process', 'user:me'
P1, P2, P3 = '구매 담당', '구매팀장', '재무 담당'
nodes = [('startEvent', 's', '출장비 정산을 올림', 0, P1), ('userTask', 'u', '팀장 확인', 1, P2), ('exclusiveGateway', 'g', '돈을 주나?', 2, P2), ('userTask', 'v', '돈 보내기', 3, P3),
         ('serviceTask', 'r', '정산 끝남 보고', 4, S), ('endEvent', 'e1', '정산 끝남', 5, S), ('serviceTask', 'x', '다시 올려 달라고 알림', 3, S1), ('endEvent', 'e2', '다시 올려야 함', 4, S1),
         ('serviceTask', 'n', '확인이 늦다고 알림', 1, (S, 2)), ('endEvent', 'e3', '알림 보냄', 2, (S, 2))]
flows = [('f1', 's', 'u'), ('f2', 'u', 'g'), ('f3', 'g', 'v', '준다'), ('f4*', 'g', 'x'), ('f5', 'x', 'e2'), ('f6', 'v', 'r'), ('f7', 'r', 'e1'), ('f8', 'b', 'n'), ('f9', 'n', 'e3')]
mapping = {'name': '출장비 정산', 'lanes': {}, 'timers': {'b': 'P1D'}, 'flows': {'f3': yes('decide', '다시 올리게 한다', '!='), 'f4': REST},
           'start': {'kind': 'human', 'fields': 사람칸([('who', '누가 다녀왔나요?', 'text', None), ('trip', '어디에 언제 다녀왔나요?', 'text', None), ('spent', '쓴 돈(원)', 'number', None), ('allowed', '규정대로 셈한 돈(원)', 'number', None), ('receipts', '영수증', 'textarea', None), ('reasons', '규정에 걸린 것과 까닭', 'textarea', None)])},
           'tasks': {'u': {'part': 'human', 'role': P2, 'inputs': ['who', 'trip', 'spent', 'allowed', 'receipts', 'reasons'], 'fields': 사람칸([('decide', '어떻게 할까요?', 'select', ['돈을 준다', '다시 올리게 한다']), ('pay', '얼마를 줄까요?(원)', 'number', None), ('why', '왜 그렇게 정했나요?', 'textarea', None)])},
                     'v': {'part': 'human', 'role': P3, 'inputs': ['who', 'trip', 'pay', 'why'], 'fields': 사람칸([('paid', '보낸 돈(원)', 'number', None)])},
                     'r': rep('정상', title='출장비 정산 끝남', summary='{who} · {trip} · 보낸 돈 {paid}원'), 'x': rep('반려', title='출장비 정산을 다시 올려 주세요', summary='{who} · {trip} · 까닭: {why}'), 'n': rep('알림', title='출장비 정산 확인이 하루 넘게 늦습니다', summary='{who} · {trip}')}}

def call(m, path, body=None):
    q = urllib.request.Request(URL + path, method=m, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(q, timeout=60) as r: return r.status, json.loads(r.read() or b'null')
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'null')

if __name__ == '__main__':
    xml = build('출장비정산.bpmn', 'Process_expense', '출장비 정산', [P1, P2, P3, S], nodes, flows, [('b', 'u', '하루', False)], {}); print('그림', len(xml), '자')
    if '그림만' in sys.argv: sys.exit()
    st, roles = call('POST', '/api/roles', {'name': '재무 담당', 'key': 'finance'}); print('역할', st, json.dumps(roles, ensure_ascii=False)[:200])
    st, r = call('POST', '/api/flows/import', {'xml': xml, 'file_name': '출장비정산.bpmn'}); d = r.get('detail') or r
    if st == 409 and isinstance(d, dict) and d.get('confirm'): st, r = call('POST', '/api/flows/import', {'xml': xml, 'file_name': '출장비정산.bpmn', 'definition_id': d['confirm']['definition_id'], 'same_flow': True})
    if st >= 300: sys.exit(f'넣기 막힘 {st} {json.dumps(r, ensure_ascii=False)[:600]}')
    did = r['definition_id']; st, r = call('POST', f'/api/flows/{did}/register', {'mapping': mapping, 'by': ME})
    if st >= 300:
        d = r.get('detail') or r; print('등록 막힘', st, d.get('reason')); [print('  -', (q.get('where') or {}).get('name'), '|', q['field'], '|', q['reason']) for q in d.get('problems') or []]; sys.exit(1)
    v = r['version']; print('등록됨', did, '판본', v); st, r = call('POST', f'/api/process/definitions/{did}/deploy', {'version': v, 'by': ME, 'reason': '시험'}); print('배포', st, '' if st < 300 else json.dumps(r, ensure_ascii=False)[:400])
