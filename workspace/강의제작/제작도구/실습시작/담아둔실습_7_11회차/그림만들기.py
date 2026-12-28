"""9 · 10 · 11회차 실습 대본에 나오는 그림을 bpmn.io가 여는 파일로 만들고, 포털의 등록 검사 함수(서버 · DB 없음)에 넣는다.
쓰는 법: PYTHONUTF8=1 .venv314/Scripts/python.exe 그림만들기.py
그림마다 (파일 이름, 큰 상자 이름, 줄, 칸(가로 자리 · 줄), 화살표, 시계, 단계에서 고를 것). 단계에서 고를 것 = 대본이 화면에서 고르는 값 그대로."""
import json, pathlib, sys, copy
ROOT = 'D:/work/피지컬_AI_사관학교/'
sys.path[:0] = [ROOT + 'common', ROOT + 'it/process']
from procsvc import bpmn_import as B, course_policy as P
HERE = pathlib.Path(__file__).resolve().parent
LH, X0, Y0, CW = 150, 160, 80, 150
SIZE = {'task': (100, 80), 'userTask': (100, 80), 'serviceTask': (100, 80), 'exclusiveGateway': (50, 50), 'startEvent': (36, 36), 'endEvent': (36, 36)}
MSG = '<bpmn:messageEventDefinition id="{}_msg" />'

def build(name, pid, pool, lanes, nodes, flows, timers=(), ways=None):
    """nodes: (종류, id, 이름, 칸, 줄[, 'msg']) · 줄이 (줄, n)이면 그 줄 안의 n째 층(0부터) · flows: (id, 출발, 도착[, 이름]) · 빗금은 id 끝이 * · ways: {화살표 id: pos를 받아 꺾는 점을 내는 함수}."""
    floor = {q[1]: q[4][1] if isinstance(q[4], tuple) else 0 for q in nodes}; nodes = [(*q[:4], q[4][0] if isinstance(q[4], tuple) else q[4], *q[5:]) for q in nodes]
    H_ = {l: LH * (1 + max([floor[q[1]] for q in nodes if q[4] == l] or [0])) for l in lanes}; TOP = {l: Y0 + sum(H_[m] for m in lanes[:n]) for n, l in enumerate(lanes)}
    pos, defaults = {}, {}
    for f in flows:
        if f[0].endswith('*'): defaults[f[1]] = f[0][:-1]
    W = X0 + max(n[3] for n in nodes) * CW + 170
    for k, i, t, c, l, *e in nodes:
        w, h = SIZE[k]; pos[i] = (X0 + 60 + c * CW + 50 - w / 2, TOP[l] + floor[i] * LH + LH / 2 - h / 2, w, h)
    for i, on, t, *_ in timers:
        x, y, w, h = pos[on]; pos[i] = (x + w - 30, y + h - 18, 36, 36)
    inn, out = {}, {}
    for f in flows: out.setdefault(f[1], []).append(f[0].rstrip('*')); inn.setdefault(f[2], []).append(f[0].rstrip('*'))
    esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')
    x = ['<?xml version="1.0" encoding="UTF-8"?>', '<bpmn:definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" xmlns:di="http://www.omg.org/spec/DD/20100524/DI" id="Definitions_1" targetNamespace="http://bpmn.io/schema/bpmn">',
         f'<bpmn:collaboration id="Collaboration_1"><bpmn:participant id="Participant_1" name="{esc(pool)}" processRef="{pid}" /></bpmn:collaboration>', f'<bpmn:process id="{pid}" isExecutable="false"><bpmn:laneSet id="LaneSet_1">']
    for n, l in enumerate(lanes):
        x.append(f'<bpmn:lane id="Lane_{n}" name="{esc(l)}">' + ''.join(f'<bpmn:flowNodeRef>{q[1]}</bpmn:flowNodeRef>' for q in nodes if q[4] == l) + ''.join(f'<bpmn:flowNodeRef>{t[0]}</bpmn:flowNodeRef>' for t in timers if next(q for q in nodes if q[1] == t[1])[4] == l) + '</bpmn:lane>')
    x.append('</bpmn:laneSet>')
    io = lambda i: ''.join(f'<bpmn:incoming>{f}</bpmn:incoming>' for f in inn.get(i, [])) + ''.join(f'<bpmn:outgoing>{f}</bpmn:outgoing>' for f in out.get(i, []))
    for k, i, t, c, l, *e in nodes:
        d = f' default="{defaults[i]}"' if i in defaults else ''
        x.append(f'<bpmn:{k} id="{i}" name="{esc(t)}"{d}>{io(i)}{MSG.format(i) if e else ""}</bpmn:{k}>')
    for i, on, t, cancel, *_ in timers:
        x.append(f'<bpmn:boundaryEvent id="{i}" name="{esc(t)}"{"" if cancel else " cancelActivity=" + chr(34) + "false" + chr(34)} attachedToRef="{on}">{io(i)}<bpmn:timerEventDefinition id="{i}_t" /></bpmn:boundaryEvent>')
    for f in flows: x.append(f'<bpmn:sequenceFlow id="{f[0].rstrip("*")}"' + (f' name="{esc(f[3])}"' if len(f) > 3 else '') + f' sourceRef="{f[1]}" targetRef="{f[2]}" />')
    x += ['</bpmn:process>', '<bpmndi:BPMNDiagram id="BPMNDiagram_1"><bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="Collaboration_1">',
          f'<bpmndi:BPMNShape id="Participant_1_di" bpmnElement="Participant_1" isHorizontal="true"><dc:Bounds x="{X0-30}" y="{Y0}" width="{W-X0+30+30}" height="{sum(H_.values())}" /></bpmndi:BPMNShape>']
    for n, l in enumerate(lanes): x.append(f'<bpmndi:BPMNShape id="Lane_{n}_di" bpmnElement="Lane_{n}" isHorizontal="true"><dc:Bounds x="{X0}" y="{TOP[l]}" width="{W-X0+30}" height="{H_[l]}" /></bpmndi:BPMNShape>')
    for i, (a, b, w, h) in pos.items():
        k = next((q[0] for q in nodes if q[1] == i), 'boundary'); mark = ' isMarkerVisible="true"' if k == 'exclusiveGateway' else ''
        lab = ''
        if k not in ('task', 'userTask', 'serviceTask'):              # 이름은 그 도형에서 나가는 화살표를 비켜 놓는다
            go = [pos[f[2]][1] + pos[f[2]][3] / 2 - (b + h / 2) for f in flows if f[1] == i]; up, down = any(q < -1 for q in go), any(q > 1 for q in go)
            u, v, n_ = (a + w + 2, b + 12, 60) if k == 'boundary' else (a - 62, b - 14, 70) if k == 'exclusiveGateway' and up and down else (a + w / 2 - 45, b + h + 5, 90) if k == 'exclusiveGateway' and up else (a + w / 2 - 45, b - 22, 90) if k == 'exclusiveGateway' else (a + w / 2 - 45, b + h + 4, 90)
            lab = f'<bpmndi:BPMNLabel><dc:Bounds x="{u}" y="{v}" width="{n_}" height="20" /></bpmndi:BPMNLabel>'
        x.append(f'<bpmndi:BPMNShape id="{i}_di" bpmnElement="{i}"{mark}><dc:Bounds x="{a}" y="{b}" width="{w}" height="{h}" />{lab}</bpmndi:BPMNShape>')
    for f in flows:
        (a, b, w, h), (c, d, u, v) = pos[f[1]], pos[f[2]]
        s, t = (a + w, b + h / 2), (c, d + v / 2)
        timer = any(q[0] == f[1] for q in timers); gate = next((q[0] for q in nodes if q[1] == f[1]), '') == 'exclusiveGateway'
        if c + u / 2 <= a + w / 2 - 1 and not timer:                     # 되돌아가는 화살표: 위로 올려 왼쪽으로
            s = (a + w / 2, b); t = (c + u / 2, d); y = min(b, d) - 24; pts = [s, (s[0], y), (t[0], y), t] if abs(b - d) > 1 or True else [s, t]
        elif timer: s = (a + w / 2, b + h); pts = [s, (s[0], t[1]), t] if t[0] > s[0] else [s, (s[0], d - 14), (c + u / 2, d - 14), (c + u / 2, d)]
        elif abs(s[1] - t[1]) < 1: pts = [s, t]
        elif gate: s = (a + w / 2, b + h if t[1] > s[1] else b); pts = [s, (s[0], t[1]), t]
        else: m = (s[0] + t[0]) / 2; pts = [s, (m, s[1]), (m, t[1]), t]
        if ways and f[0].rstrip('*') in ways: pts = ways[f[0].rstrip('*')](pos)
        x.append(f'<bpmndi:BPMNEdge id="{f[0].rstrip("*")}_di" bpmnElement="{f[0].rstrip("*")}">' + ''.join(f'<di:waypoint x="{round(p)}" y="{round(q)}" />' for p, q in pts) + 이름자리(f, pts) + '</bpmndi:BPMNEdge>')
    x.append('</bpmndi:BPMNPlane></bpmndi:BPMNDiagram></bpmn:definitions>')
    (HERE / name).write_text('\n'.join(x), encoding='utf-8', newline='\n'); return '\n'.join(x)

def 이름자리(f, pts):
    if len(f) < 4: return ''
    (a, b), (c, d) = pts[0], pts[1]; n = 13 * len(f[3]) + 6
    x, y = ((a + 6, b - 20) if abs(b - d) < 1 else (a + 6, b + 8) if d > b else (a - n - 6, d + 6))      # 옆으로 나가면 선 위, 아래로 나가면 선 오른쪽, 되돌아가면 꺾인 선 아래
    return f'<bpmndi:BPMNLabel><dc:Bounds x="{x}" y="{y}" width="{n}" height="14" /></bpmndi:BPMNLabel>'

def rep(outcome, **k):
    if 'notify' in k: k['notify'] = [dict(q, when='True') for q in k['notify']]      # 화면의 「늘 알림」
    return {'part': 'svc:report', 'config': {'outcome': outcome, **k}}
yes = lambda var, v, op='==': {'var': var, 'op': op, 'value': v}
REST = {'default': True}
A, H, S = 'AI 에이전트', '담당자', '시스템'
# 자리는 이론 그림(9회차 33장 · 10회차 24 · 33장)을 따른다: 보고와 알림은 시스템이 하니 시스템 줄, 승인한 길은 오른쪽으로 나가고 빗금 길은 아래로 나간다.
S1, S2, H1 = (S, 1), (S, 2), (H, 1)
# ---- 9회차 쿨러 경보
cn = [('startEvent', 's', '쿨러 성능 저하 경보', 0, A, 'msg'), ('task', 't', '진단 · 조치 제안', 1, A), ('userTask', 'u', '운전원 승인', 2, H), ('exclusiveGateway', 'g', '승인?', 4, H),
      ('serviceTask', 'c', '냉각 명령', 5, S), ('serviceTask', 'r', '결과 보고', 6, S), ('endEvent', 'e1', '처리 완료', 7, S), ('serviceTask', 'j', '반려 보고', 5, S1), ('endEvent', 'e2', '반려 종결', 7, S1),
      ('serviceTask', 'n', '생산관리자에게 알림', 2, S), ('endEvent', 'e3', '알림 보냄', 3, S)]
cf = [('f1', 's', 't'), ('f2', 't', 'u'), ('f3', 'u', 'g'), ('f4', 'g', 'c', '승인'), ('f5', 'c', 'r'), ('f6', 'r', 'e1'), ('f7*', 'g', 'j'), ('f8', 'j', 'e2'), ('f9', 'b', 'n'), ('f10', 'n', 'e3')]
cm = {'name': '내 쿨러 경보', 'start': {'kind': 'alert', 'patterns': ['COOLER_DEGRADATION']}, 'lanes': {}, 'timers': {'b': 'PT1M'}, 'flows': {'f4': yes('approval', '승인'), 'f7': REST},
      'tasks': {'t': {'part': 'task:decide', 'agent': 'agent:cooling'}, 'u': {'part': 'task:select-or-reject', 'role': '운전원'}, 'c': {'part': 'task:command'}, 'r': rep('정상'), 'j': rep('반려'), 'n': rep('승인 지연', notify=[{'role': 'role:prod-mgr'}])}}
cn2 = [q if q[1] != 'e2' else (*q[:3], 6, S1) for q in cn if q[1] not in ('r', 'e1')] + [('serviceTask', 'o', '효과 확인', 6, S), ('exclusiveGateway', 'k', '식었나?', 7, S), ('serviceTask', 'w', '정비 요청 등록', 8, S), ('serviceTask', 'r', '결과 보고', 9, S), ('endEvent', 'e1', '처리 완료', 10, S), ('serviceTask', 'x', '미달 보고', 8, S1), ('endEvent', 'e4', '회복 안 됨', 10, S1)]
cf2 = [q for q in cf if q[0] != 'f5'] + [('f11', 'c', 'o'), ('f12', 'o', 'k'), ('f13', 'k', 'w', '예'), ('f14*', 'k', 'x'), ('f15', 'w', 'r'), ('f16', 'x', 'e4')]
cm2 = copy.deepcopy(cm); cm2['tasks'].update(o={'part': 'task:reobserve'}, w={'part': 'task:work-order'}, x=rep('미달', notify=[{'role': 'role:maint-mgr'}])); cm2['flows'].update(f13=yes('recovered', True), f14=REST)
# ---- 10회차 정기 정비
pn = [('startEvent', 's', '정비할 때가 됐다는 알림', 0, A, 'msg'), ('task', 't', '정비 계획 제안', 1, A), ('userTask', 'u', '설비보전팀장 승인', 2, H), ('exclusiveGateway', 'g', '승인?', 4, H),
      ('serviceTask', 'w', '정비 요청 등록 · 생산팀 알림', 5, S), ('endEvent', 'e1', '정비팀에 넘김', 7, S), ('serviceTask', 'q', '생산관리자에게 알림', 5, S1), ('serviceTask', 'j', '반려 보고', 6, S1), ('endEvent', 'e2', '반려 종결', 7, S1),
      ('serviceTask', 'n', '생산관리자에게 지연 알림', 2, S), ('endEvent', 'e3', '알림 보냄', 3, S)]
pf = [('f1', 's', 't'), ('f2', 't', 'u'), ('f3', 'u', 'g'), ('f4', 'g', 'w', '승인'), ('f5', 'w', 'e1'), ('f7*', 'g', 'q'), ('f7b', 'q', 'j'), ('f8', 'j', 'e2'), ('f9', 'b', 'n'), ('f10', 'n', 'e3')]
pm = {'name': '내 정기 정비', 'start': {'kind': 'alert', 'patterns': ['PM_DUE']}, 'lanes': {}, 'timers': {'b': 'PT6H'}, 'flows': {'f4': yes('approval', '승인'), 'f7': REST},
      'tasks': {'t': {'part': 'task:decide', 'agent': 'agent:pm-plan'}, 'u': {'part': 'task:select-or-reject', 'role': '설비보전팀장'},
                'w': {'part': 'task:work-order', 'config': {'mail': {'to': 'production@hyd.local', 'subject': '2호기 정기 정비 안내', 'body': '{work_order.said.plan}. 네 시간 세웁니다.'}}},
                'q': rep('알림', title='2호기 정기 정비', summary='이번에는 세우지 않습니다. 까닭: {approval_reason}', notify=[{'role': 'role:prod-mgr'}]), 'j': rep('반려'), 'n': rep('승인 지연', notify=[{'role': 'role:prod-mgr'}])}}
# ---- 10회차 예비품 구매
sn = [('startEvent', 's', '재고가 부족하다는 알림', 0, A, 'msg'), ('task', 't', '발주안 제안', 1, A), ('userTask', 'u', '구매 담당 승인', 2, H), ('exclusiveGateway', 'g', '승인?', 4, H),
      ('serviceTask', 'j', '반려 보고', 5, S1), ('endEvent', 'e2', '반려 종결', 6, S1), ('serviceTask', 'n', '구매팀장에게 알림', 2, S), ('endEvent', 'e3', '알림 보냄', 3, S),
      ('serviceTask', 'p', '발주 넣기', 5, S), ('serviceTask', 'i', '입고 확인', 6, S), ('exclusiveGateway', 'k', '모두 합격?', 7, S), ('serviceTask', 'r', '완료 보고', 8, S), ('endEvent', 'e1', '입고 완료', 9, S),
      ('serviceTask', 'x', '부족 보고', 8, S1), ('endEvent', 'e4', '부족 종결', 9, S1), ('serviceTask', 'l', '구매 담당에게 알림', 7, S2), ('endEvent', 'e5', '지연 종결', 8, S2)]
sf = [('f1', 's', 't'), ('f2', 't', 'u'), ('f3', 'u', 'g'), ('f4', 'g', 'p', '승인'), ('f7*', 'g', 'j'), ('f8', 'j', 'e2'), ('f9', 'b', 'n'), ('f10', 'n', 'e3'), ('f11', 'p', 'i'), ('f12', 'i', 'k'), ('f13', 'k', 'r', '모두 합격'), ('f14*', 'k', 'x'), ('f15', 'r', 'e1'), ('f16', 'x', 'e4'), ('f17', 'd', 'l'), ('f18', 'l', 'e5')]
sm = {'name': '내 예비품 구매', 'start': {'kind': 'alert', 'patterns': ['SPARE_BELOW_MIN']}, 'lanes': {}, 'timers': {'b': 'P1D', 'd': 'P6D'}, 'flows': {'f4': yes('approval', '승인'), 'f7': REST, 'f13': yes('received', True), 'f14': REST},
      'tasks': {'t': {'part': 'task:decide', 'agent': 'agent:spare-buy'}, 'u': {'part': 'task:select-or-reject', 'role': '구매 담당'}, 'j': rep('반려'), 'n': rep('승인 지연', notify=[{'role': 'role:purchasing-mgr'}]),
                'p': {'part': 'svc:erp-po', 'config': {'mail': {'to': 'supplier@hyd.local', 'subject': '씰 키트 주문', 'body': '{approved_part_no} {approved_qty}개를 주문합니다. 금액은 {approved_amount}만 원입니다.'}}}, 'i': {'part': 'svc:goods-receipt'}, 'r': rep('입고 완료'), 'x': rep('미달', summary='{goods_receipt.said}'), 'l': rep('지연')}}
자리2 = {'j': (7, S1), 'e2': (8, S1), 'p': (9, S), 'i': (10, S), 'k': (11, S), 'r': (12, S), 'e1': (13, S), 'x': (12, S1), 'e4': (13, S1), 'l': (11, S2), 'e5': (12, S2)}
sn2 = [q if q[1] not in 자리2 else (*q[:3], *자리2[q[1]], *q[5:]) for q in sn] + [('exclusiveGateway', 'm', '300만 원 이하?', 5, H), ('userTask', 'v', '구매팀장 승인', 6, H1), ('exclusiveGateway', 'y', '승인?', 7, H1), ('serviceTask', 'z', '구매 담당에게 지연 알림', 5, S), ('endEvent', 'e6', '알림 보냄', 6, S)]
sf2 = [q for q in sf if q[0] != 'f4'] + [('f4', 'g', 'm', '승인'), ('f20', 'm', 'p', '300만 원 이하'), ('f21*', 'm', 'v'), ('f22', 'v', 'y'), ('f23', 'y', 'p', '승인'), ('f24*', 'y', 'j'), ('f26', 'a', 'z'), ('f27', 'z', 'e6')]
sm2 = copy.deepcopy(sm); sm2['tasks'].update(v={'part': 'task:select-or-reject', 'role': '구매팀장'}, z=rep('승인 지연')); sm2['timers']['a'] = 'P1D'
sm2['flows'].update(f20=yes('approved_amount', 300, '<='), f21=REST, f23=yes('approval', '승인'), f24=REST)
# ---- 11회차 교대 인수인계
O, I = '넘기는 사람', '받는 사람'
hn = [('startEvent', 's', '교대 메모 적음', 0, O), ('task', 't', '인계안 작성', 1, A), ('userTask', 'u', '넘기는 사람 검토', 2, O), ('exclusiveGateway', 'g', '넘기나?', 3, O), ('endEvent', 'e2', '반려 종결', 4, O),
      ('userTask', 'v', '받는 사람 확인', 4, I), ('exclusiveGateway', 'k', '이어받나?', 5, I), ('endEvent', 'e1', '이어받음', 6, I), ('serviceTask', 'n', '넘기는 사람에게 알림', 5, S), ('endEvent', 'e3', '알림 보냄', 6, S)]
hf = [('f1', 's', 't'), ('f2', 't', 'u'), ('f3', 'u', 'g'), ('f4', 'g', 'v', '넘긴다'), ('f5*', 'g', 't', '다시(한 번만)'), ('f6', 'g', 'e2', '반려'), ('f7', 'v', 'k'), ('f8', 'k', 'e1', '이어받는다'), ('f9*', 'k', 't', '다시(한 번만)'), ('f10', 'b', 'n'), ('f11', 'n', 'e3')]
hm = {'name': '내 교대 인수인계', 'start': P.HANDOVER['mapping']['start'], 'lanes': {}, 'timers': {'b': 'PT30M'}, 'flows': {'f4': yes('sender_decision', 'approve'), 'f5': REST, 'f6': yes('sender_decision', 'reject'), 'f8': yes('receiver_decision', 'confirm'), 'f9': REST},
      'tasks': {'t': {'part': 'handover:task:draft', 'agent': 'agent:handover'}, 'u': {'part': 'handover:task:sender', 'role': '인계자'}, 'v': {'part': 'handover:task:receiver', 'role': '인수자'}, 'n': rep('승인 지연', notify=[{'role': 'role:shift-out'}])}}

def 옆아래(f, t, d=0):       # 오른쪽으로 나가서 도착할 네모 위로 내려온다
    return lambda pos: [(pos[f][0] + pos[f][2], pos[f][1] + pos[f][3] / 2), (pos[t][0] + pos[t][2] / 2 + d, pos[f][1] + pos[f][3] / 2), (pos[t][0] + pos[t][2] / 2 + d, pos[t][1])]
def 바로아래(f, t):
    return lambda pos: [(pos[f][0] + pos[f][2] / 2, pos[f][1] + pos[f][3]), (pos[t][0] + pos[t][2] / 2, pos[t][1])]

ALL = {
 '쿨러경보.bpmn': (('Process_cool', '내 쿨러 경보', [A, H, S], cn, cf, [('b', 'u', '10분', False)], {'f4': 옆아래('g', 'c')}), cm),
 '쿨러경보_승인건너뜀.bpmn': (('Process_cool', '내 쿨러 경보', [A, H, S], cn, cf + [('f99', 't', 'c')], [('b', 'u', '10분', False)], {'f4': 옆아래('g', 'c'), 'f99': lambda pos: [(pos['t'][0] + 100, pos['t'][1] + 20), (pos['c'][0] + 80, pos['t'][1] + 20), (pos['c'][0] + 80, pos['c'][1])]}), cm),
 '쿨러경보_2.bpmn': (('Process_cool', '내 쿨러 경보', [A, H, S], cn2, cf2, [('b', 'u', '10분', False)], {'f4': 옆아래('g', 'c')}), cm2),
 '정기정비.bpmn': (('Process_pm', '내 정기 정비', [A, H, S], pn, pf, [('b', 'u', '반나절', False)], {'f4': 옆아래('g', 'w')}), pm),
 '예비품구매.bpmn': (('Process_spare', '내 예비품 구매', [A, H, S], sn, sf, [('b', 'u', '하루', False), ('d', 'i', '약속한 날', True)], {'f4': 옆아래('g', 'p')}), sm),
 '예비품구매_2.bpmn': (('Process_spare', '내 예비품 구매', [A, H, S], sn2, sf2, [('b', 'u', '하루', False), ('d', 'i', '약속한 날', True), ('a', 'v', '하루', False)], {'f20': 옆아래('m', 'p', 20), 'f23': 옆아래('y', 'p', -20), 'f24': 바로아래('y', 'j')}), sm2),
 '교대인수인계.bpmn': (('Process_shift', '내 교대 인수인계', [A, O, I, S], hn, hf, [('b', 'v', '30분', False)]), hm),
}

def catalog(definition, include):
    base = json.load(open(ROOT + 'it/process/definitions/' + definition, encoding='utf-8'))
    agents = ['agent:cooling', 'agent:pm-plan', 'agent:spare-buy', 'agent:handover']
    roles = {'role:operator': '운전원', 'role:prod-mgr': '생산관리자', 'role:maint-mgr': '설비보전팀장', 'role:purchasing': '구매 담당', 'role:purchasing-mgr': '구매팀장', 'role:shift-out': '인계자', 'role:shift-in': '인수자'}
    users = [{'id': a, 'username': a, 'is_agent': True} for a in agents] + [{'id': k, 'username': v} for k, v in roles.items()]
    try: return B.catalog(base, users, include_handover=include) if include else B.catalog(base, users)
    except TypeError: return B.catalog(base, users)

if __name__ == '__main__':
    import inspect
    out = {}
    for file, (args, m) in ALL.items():          # 고를것.json: 단계에서 고를 값과 도형 · 화살표 id의 이름(포털에서 돌려 보는 세션과 대본이 함께 읽는다)
        ids = {q[1]: q[2] for q in args[3]} | {t[0]: '시계 ' + t[2] for t in args[5]} | {f[0].rstrip('*'): f'화살표 {f[1]}→{f[2]} ' + (f[3] if len(f) > 3 else '') for f in args[4]}
        out[file] = {'단계에서 고를 것(mapping)': m, 'id 이름': ids}
    (HERE / '고를것.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    cat = catalog('anomaly_response_v22.json', 'include_handover' in inspect.signature(B.catalog).parameters)
    for file, (args, m) in ALL.items():
        xml = build(file, *args); p = B.parse_bpmn(xml)
        r = B.check(p, m, {'catalog': cat, 'definition_id': 'my_flow', 'version': '1', 'file_name': file, 'xml_sha256': B.xml_sha256(xml), 'name': None})
        print(f'== {file}:', '통과' if r['ok'] else f"고칠 곳 {len(r['problems'])}")
        for q in r['problems']: print('   -', (q.get('where') or {}).get('name'), '|', q['field'], '|', q['reason'])
        for q in r.get('notices') or []: print('   (알림)', (q.get('where') or {}).get('name'), '|', q['reason'])
