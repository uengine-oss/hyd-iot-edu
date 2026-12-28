# -*- coding: utf-8 -*-
"""새 실습 후보 두 가지(오일 분석 · 편의점 교대)의 그림을 만들어 포털의 등록 검사에 넣어 본다. 서버 · DB 없이 된다. <py> 만들기.py"""
import pathlib, sys, json, copy
여기 = pathlib.Path(__file__).resolve().parent; 원 = (여기.parent / '그림만들기.py').read_text(encoding='utf-8'); 앞 = 원[:원.index('\nALL = {')]; 뒤 = 원[원.index('def catalog('):]
__file__ = str(여기 / '만들기.py'); exec(compile(앞, '그림만들기.py', 'exec')); 줄 = 뒤.split('\n'); 끝 = next(i for i, l in enumerate(줄[1:], 1) if l and not l[0].isspace()); exec(compile('\n'.join(줄[:끝]), '그림만들기.py', 'exec'))
# 오일 분석 — 기계가 재지 못하는 것을 사람이 넣어 시작한다
on = [('startEvent', 's', '오일 분석 결과가 나쁘다는 알림', 0, A, 'msg'), ('task', 't', '조치 제안', 1, A), ('userTask', 'u', '설비보전팀장 승인', 2, H), ('exclusiveGateway', 'g', '승인?', 4, H),
      ('serviceTask', 'w', '정비 요청 등록', 5, S), ('serviceTask', 'r', '완료 보고', 6, S), ('endEvent', 'e1', '정비팀에 넘김', 7, S), ('serviceTask', 'j', '반려 보고', 5, S1), ('endEvent', 'e2', '반려 종결', 7, S1), ('serviceTask', 'n', '생산관리자에게 지연 알림', 2, S), ('endEvent', 'e3', '알림 보냄', 3, S)]
of = [('f1', 's', 't'), ('f2', 't', 'u'), ('f3', 'u', 'g'), ('f4', 'g', 'w', '승인'), ('f5', 'w', 'r'), ('f6', 'r', 'e1'), ('f7*', 'g', 'j'), ('f8', 'j', 'e2'), ('f9', 'b', 'n'), ('f10', 'n', 'e3')]
om = {'name': '내 오일 분석', 'start': {'kind': 'alert', 'patterns': ['OIL_ANALYSIS']}, 'lanes': {}, 'timers': {'b': 'P1D'}, 'flows': {'f4': yes('approval', '승인'), 'f7': REST},
      'tasks': {'t': {'part': 'task:decide', 'agent': 'agent:cooling'}, 'u': {'part': 'task:select-or-reject', 'role': '설비보전팀장'}, 'w': {'part': 'task:work-order'}, 'r': rep('정비 요청 등록'), 'j': rep('반려'), 'n': rep('승인 지연', notify=[{'role': 'role:prod-mgr'}])}}
# 편의점 아르바이트 교대 — 공장도 AI도 없는 일. 사람이 채우는 칸과 갈림만으로 돌아가나
P1, P2 = '앞 사람', '다음 사람'
칸 = lambda *L: [dict(zip(('key', 'text', 'type', 'required', 'options'), (*x, *([None] * (5 - len(x)))))) for x in L]
mn = [('startEvent', 's', '교대할 시간', 0, P1), ('userTask', 'a', '넘길 일 적기', 1, P1), ('userTask', 'v', '돈과 물건 세어 보기', 2, P2), ('exclusiveGateway', 'g', '맞나?', 3, P2), ('serviceTask', 'r', '이어받음 보고', 4, S), ('endEvent', 'e1', '이어받음', 5, S), ('serviceTask', 'x', '점장에게 알림', 4, S1), ('endEvent', 'e2', '점장이 확인할 것', 5, S1)]
mf = [('f1', 's', 'a'), ('f2', 'a', 'v'), ('f3', 'v', 'g'), ('f4', 'g', 'r', '맞는다'), ('f5', 'r', 'e1'), ('f6*', 'g', 'x'), ('f7', 'x', 'e2')]
def 사람칸(L): return [{k: v for k, v in {'key': a, 'text': b, 'type': c, 'required': True, 'items': d}.items() if v is not None} for a, b, c, d in L]
mm = {'name': '내 아르바이트 교대', 'start': {'kind': 'human', 'fields': 사람칸([('memo', '넘길 말', 'text', None)])}, 'lanes': {}, 'timers': {}, 'flows': {'f4': yes('same', '맞는다'), 'f6': REST},
      'tasks': {'a': {'part': 'human', 'role': '인계자', 'fields': 사람칸([('cash', '금고에 있는 돈(원)', 'number', None), ('todo', '아직 안 끝난 일', 'textarea', None)])}, 'v': {'part': 'human', 'role': '인수자', 'fields': 사람칸([('counted', '내가 센 돈(원)', 'number', None), ('same', '적힌 것과 맞나', 'select', ['맞는다', '다르다'])])},
                'r': rep('정상'), 'x': rep('알림', title='교대할 때 돈이 다름', summary='적힌 돈 {cash}원 · 센 돈 {counted}원', notify=[{'role': 'role:prod-mgr'}])}}
모 = {'오일분석.bpmn': (('Process_oil', '내 오일 분석', [A, H, S], on, of, [('b', 'u', '하루', False)], {'f4': 옆아래('g', 'w')}), om), '아르바이트교대.bpmn': (('Process_part', '내 아르바이트 교대', [P1, P2, S], mn, mf, [], {}), mm)}
if __name__ == '__main__':
    import inspect
    HERE = 여기; print('검사 함수', [n for n, f in inspect.getmembers(B, inspect.isfunction) if n in ('check', 'parse_bpmn', 'convert', 'preflight', 'build_definition', 'apply_mapping')])
    for 이름, (그, 골) in 모.items(): x = build(이름, *그[:5], 그[5], 그[6]); print(이름, len(x))
