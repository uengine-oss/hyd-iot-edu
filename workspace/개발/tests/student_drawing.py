"""학생이 demo.bpmn.io 에서 그려 내려받은 것과 같은 모양의 .bpmn(풀 · 레인 · 좌표 · 저절로 붙은 id · 시계에는 시간 값 없음 · isExecutable=false)을 만든다 + 「판단 → 승인 → 시스템 단계들 → 결과 보고」 한 줄짜리 흐름."""
from copy import deepcopy
from xml.sax.saxutils import escape
MSG = '<bpmn:messageEventDefinition id="M1" />'
def make(pid, pool, lanes, nodes, flows, timers=(), default={}):
    """nodes: (종류, id, 이름, 레인 번호, 열[, 안쪽]) · flows: (id, 에서, 로[, 이름]) · timers: (id, 붙은 단계, 이름)"""
    H, X0, COL = 160, 220, 150; W = X0 + COL * (max(n[4] for n in nodes) + 1) + 40
    size = lambda t: (36, 36) if 'Event' in t else (50, 50) if 'Gateway' in t else (100, 80); box = {}
    for t, i, name, ln, col, *_ in nodes:
        w, h = size(t); box[i] = (X0 + COL * col + 50 - w / 2, 80 + H * ln + H / 2 - h / 2, w, h)
    for i, on, _ in timers: x, y, w, h = box[on]; box[i] = (x + w - 30, y + h - 18, 36, 36)
    inc, out = {}, {}
    for f in flows: out.setdefault(f[1], []).append(f[0]); inc.setdefault(f[2], []).append(f[0])
    refs = lambda i: ''.join(f'<bpmn:incoming>{f}</bpmn:incoming>' for f in inc.get(i, [])) + ''.join(f'<bpmn:outgoing>{f}</bpmn:outgoing>' for f in out.get(i, []))
    s = ['<?xml version="1.0" encoding="UTF-8"?>\n<bpmn:definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" xmlns:di="http://www.omg.org/spec/DD/20100524/DI" id="Definitions_1" targetNamespace="http://bpmn.io/schema/bpmn" exporter="bpmn-js (https://demo.bpmn.io)" exporterVersion="18.6.1">',
         f'<bpmn:collaboration id="Collaboration_1"><bpmn:participant id="Participant_1" name="{escape(pool)}" processRef="{pid}" /></bpmn:collaboration>', f'<bpmn:process id="{pid}" isExecutable="false"><bpmn:laneSet id="LaneSet_1">']
    for n, ln in enumerate(lanes): s.append(f'<bpmn:lane id="Lane_{n}" name="{escape(ln)}">' + ''.join(f'<bpmn:flowNodeRef>{x[1]}</bpmn:flowNodeRef>' for x in nodes if x[3] == n) + ''.join(f'<bpmn:flowNodeRef>{b[0]}</bpmn:flowNodeRef>' for b in timers if next(x for x in nodes if x[1] == b[1])[3] == n) + '</bpmn:lane>')
    s.append('</bpmn:laneSet>')
    for t, i, name, ln, col, *e in nodes: s.append(f'<bpmn:{t} id="{i}" name="{escape(name)}"' + (f' default="{default[i]}"' if i in default else '') + f'>{refs(i)}{e[0] if e else ""}</bpmn:{t}>')
    for i, on, name in timers: s.append(f'<bpmn:boundaryEvent id="{i}" name="{escape(name)}" cancelActivity="false" attachedToRef="{on}">{refs(i)}<bpmn:timerEventDefinition id="T_{i}" /></bpmn:boundaryEvent>')
    for f in flows: s.append(f'<bpmn:sequenceFlow id="{f[0]}" sourceRef="{f[1]}" targetRef="{f[2]}"' + (f' name="{escape(f[3])}"' if len(f) > 3 else '') + ' />')
    s.append('</bpmn:process><bpmndi:BPMNDiagram id="BPMNDiagram_1"><bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="Collaboration_1">')
    b = lambda i, x, y, w, h, a='': f'<bpmndi:BPMNShape id="{i}_di" bpmnElement="{i}"{a}><dc:Bounds x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" /></bpmndi:BPMNShape>'
    s.append(b('Participant_1', 160, 80, W - 160, H * len(lanes), ' isHorizontal="true"')); s += [b(f'Lane_{n}', 190, 80 + H * n, W - 190, H, ' isHorizontal="true"') for n in range(len(lanes))]; s += [b(i, *box[i]) for i in box]
    for f in flows:
        ax, ay, aw, ah = box[f[1]]; bx, by, bw, bh = box[f[2]]; ac, bc = (ax + aw / 2, ay + ah / 2), (bx + bw / 2, by + bh / 2)
        if f[1] in {t[0] for t in timers}: pts = [(ac[0], ay + ah), (ac[0], bc[1]), (bx, bc[1])]
        elif abs(ac[1] - bc[1]) < 5: pts = [(ax + aw, ac[1]), (bx, bc[1])] if bx > ax else [(ac[0], ay), (ac[0], ay - 25), (bc[0], ay - 25), (bc[0], by)]
        elif 'Gateway' in next((n[0] for n in nodes if n[1] == f[1]), ''): pts = [(ac[0], ay + ah if bc[1] > ac[1] else ay), (ac[0], bc[1]), (bx if bx > ax else bx + bw, bc[1])]
        else: mid = (ax + aw + bx) / 2; pts = [(ax + aw, ac[1]), (mid, ac[1]), (mid, bc[1]), (bx, bc[1])] if bx > ax + aw else [(ac[0], ay + ah if bc[1] > ac[1] else ay), (ac[0], by - 20 if bc[1] > ac[1] else by + bh + 20), (bc[0], by - 20 if bc[1] > ac[1] else by + bh + 20), (bc[0], by if bc[1] > ac[1] else by + bh)]
        s.append(f'<bpmndi:BPMNEdge id="{f[0]}_di" bpmnElement="{f[0]}">' + ''.join(f'<di:waypoint x="{x:.0f}" y="{y:.0f}" />' for x, y in pts) + '</bpmndi:BPMNEdge>')
    return '\n'.join(s) + '\n</bpmndi:BPMNPlane></bpmndi:BPMNDiagram></bpmn:definitions>\n'
L = ['AI 에이전트', '담당자', '시스템']


OK = {"op": "==", "value": "승인", "var": "approval"}


def report(outcome, summary, title="{asset} 결과", **config):
    return {"part": "svc:report", "config": {"outcome": outcome, "summary": summary, "title": title, **config}}


def line(def_id, name, pattern, agent, approve, steps, *, end=("결과 보고", report("정상", "조치를 마쳤습니다")), timers=None):
    """경보 → 판단 → 승인 → (승인) steps … → end → 끝 / (반려) → 반려 보고 → 끝. steps = [(이름, 단계 설정)], end=None 이면 결과 보고 없이 끝난다."""
    tail = list(steps) + ([end] if end else [])
    n = [("startEvent", "S", "경보", 0, 0, MSG), ("task", "A1", "판단", 0, 1), ("userTask", "A2", "승인", 1, 2), ("exclusiveGateway", "G", "승인?", 1, 3)]
    n += [("serviceTask", f"M{i}", nm, 2, 4 + i) for i, (nm, _) in enumerate(tail)] + [("endEvent", "E", "끝", 2, 4 + len(tail)),
          ("serviceTask", "X", "반려 보고", 1, 5), ("endEvent", "E2", "반려", 1, 6)]
    chain = ["G"] + [f"M{i}" for i in range(len(tail))] + ["E"]
    f = [("F1", "S", "A1"), ("F2", "A1", "A2"), ("F3", "A2", "G"), ("FX", "G", "X", "반려"), ("FY", "X", "E2")]
    f += [(f"C{i}", a, b) for i, (a, b) in enumerate(zip(chain, chain[1:]))]
    m = {"name": name, "start": {"kind": "alert", "patterns": [pattern]}, "lanes": {}, "timers": {}, "flows": {"C0": OK, "FX": {"default": True}},
         "tasks": {"A1": agent, "A2": approve, **{f"M{i}": c for i, (_, c) in enumerate(tail)}, "X": report("반려", "반려했습니다. {approval_reason}")}}
    return make(def_id, name, L, n, f, (), {"G": "FX"}), m, def_id


# ---------------------------------------------------------------- 9회차 쿨러 그림: 처음 그린 것(COOL1)과 효과 확인 · 정비 요청을 더한 것(COOL2)
cool_n = [('startEvent', 'Event_0s1', '쿨러 성능 저하 경보', 0, 0, MSG), ('task', 'Activity_0ai', '원인 진단 · 조치 제안', 0, 1), ('userTask', 'Activity_1ok', '운전원 승인', 1, 2), ('exclusiveGateway', 'Gateway_1a', '승인?', 1, 3),
          ('serviceTask', 'Activity_2cm', '냉각 명령', 2, 4), ('serviceTask', 'Activity_3rp', '결과 보고', 2, 5), ('endEvent', 'Event_1e', '처리 완료', 2, 6), ('serviceTask', 'Activity_4rj', '결과 보고: 반려', 1, 5), ('endEvent', 'Event_2e', '반려 종결', 1, 6),
          ('serviceTask', 'Activity_5nt', '승인 지연 알림', 2, 2), ('endEvent', 'Event_3e', '알림 보냄', 2, 3)]
cool_f = [('Flow_1', 'Event_0s1', 'Activity_0ai'), ('Flow_2', 'Activity_0ai', 'Activity_1ok'), ('Flow_3', 'Activity_1ok', 'Gateway_1a'), ('Flow_4', 'Gateway_1a', 'Activity_2cm', '승인'), ('Flow_5', 'Activity_2cm', 'Activity_3rp'), ('Flow_6', 'Activity_3rp', 'Event_1e'),
          ('Flow_7', 'Gateway_1a', 'Activity_4rj', '반려'), ('Flow_8', 'Activity_4rj', 'Event_2e'), ('Flow_9', 'Event_4b', 'Activity_5nt'), ('Flow_10', 'Activity_5nt', 'Event_3e')]
cool_t = [('Event_4b', 'Activity_1ok', '10분')]
COOL1 = make('Process_1', '쿨러 경보 처리', L, cool_n, cool_f, cool_t, {'Gateway_1a': 'Flow_7'})
n2 = [x if x[1] not in ('Activity_3rp', 'Event_1e') else (*x[:4], x[4] + 3) for x in cool_n] + [('serviceTask', 'Activity_6ob', '효과 확인', 2, 5), ('exclusiveGateway', 'Gateway_2b', '유온 정상?', 2, 6), ('serviceTask', 'Activity_7wo', '정비 요청 등록', 2, 7), ('serviceTask', 'Activity_8bd', '결과 보고: 미달', 1, 8), ('endEvent', 'Event_5e', '회복 안 됨', 1, 9)]
f2 = [x for x in cool_f if x[0] != 'Flow_5'] + [('Flow_11', 'Activity_2cm', 'Activity_6ob'), ('Flow_12', 'Activity_6ob', 'Gateway_2b'), ('Flow_13', 'Gateway_2b', 'Activity_7wo', '예'), ('Flow_14', 'Gateway_2b', 'Activity_8bd', '아니요'), ('Flow_15', 'Activity_7wo', 'Activity_3rp'), ('Flow_16', 'Activity_8bd', 'Event_5e')]
COOL2 = make('Process_1', '쿨러 경보 처리', L, n2, f2, cool_t, {'Gateway_1a': 'Flow_7', 'Gateway_2b': 'Flow_14'})

# ---------------------------------------------------------------- 10회차 구매(금액이 크면 두 사람이 차례로 승인) · 11회차 교대(다시 써 오라고 되돌아감)
BUY_N = [('startEvent', 'S1', '재고 보충 요청', 0, 0, MSG), ('task', 'A1', '발주안 제안', 0, 1), ('userTask', 'A2', '구매 담당 승인', 1, 2), ('exclusiveGateway', 'G1', '승인?', 1, 3),
         ('exclusiveGateway', 'G2', '300만 원 초과?', 1, 4), ('userTask', 'A3', '구매팀장 승인', 1, 5), ('exclusiveGateway', 'G3', '팀장도 승인?', 1, 6), ('serviceTask', 'A4', '발주 등록', 2, 7),
         ('serviceTask', 'A5', '입고 확인', 2, 8), ('serviceTask', 'A6', '결과 보고', 2, 9), ('endEvent', 'E1', '처리 완료', 2, 10), ('serviceTask', 'A7', '결과 보고: 반려', 0, 7), ('endEvent', 'E2', '반려 종결', 0, 8)]
BUY_F = [('F1', 'S1', 'A1'), ('F2', 'A1', 'A2'), ('F3', 'A2', 'G1'), ('F4', 'G1', 'G2', '승인'), ('F5', 'G1', 'A7', '반려'), ('F6', 'G2', 'A3', '초과'), ('F7', 'G2', 'A4', '이하'), ('F8', 'A3', 'G3'),
         ('F9', 'G3', 'A4', '승인'), ('F10', 'G3', 'A7', '반려'), ('F11', 'A4', 'A5'), ('F12', 'A5', 'A6'), ('F13', 'A6', 'E1'), ('F14', 'A7', 'E2')]
BUY = make('Process_buy', '내 예비품 구매', L, BUY_N, BUY_F, (), {'G1': 'F5', 'G2': 'F7', 'G3': 'F10'})
SHIFT_N = [('startEvent', 'S1', '인계 요청', 1, 0), ('task', 'A1', '인계안 작성', 0, 1), ('userTask', 'A2', '인계자 검토', 1, 2), ('exclusiveGateway', 'G1', '이대로 넘길까?', 1, 3), ('userTask', 'A3', '인수자 확인', 2, 4),
           ('exclusiveGateway', 'G2', '받을까?', 2, 5), ('endEvent', 'E1', '인계 완료', 2, 6), ('endEvent', 'E2', '인계 취소', 1, 5)]
SHIFT_F = [('F1', 'S1', 'A1'), ('F2', 'A1', 'A2'), ('F3', 'A2', 'G1'), ('F4', 'G1', 'A3', '넘긴다'), ('F5', 'G1', 'A1', '다시 써 와'), ('F6', 'G1', 'E2', '취소'), ('F7', 'A3', 'G2'), ('F8', 'G2', 'E1', '받는다'), ('F9', 'G2', 'A1', '다시 써 와')]
SHIFT = make('Process_shift', '내 교대 인수인계', ['AI 에이전트', '인계자', '인수자'], SHIFT_N, SHIFT_F, (), {'G1': 'F6'})


# ---------------------------------------------------------------- 단계 여섯 · 아홉 · 열넷인 그림의 단계 설정(화면이 저장하는 모양 그대로)과 틀린 그림
S6 = {'name': '쿨러 경보 처리', 'start': {'kind': 'alert', 'patterns': ['COOLER_DEGRADATION']}, 'lanes': {}, 'timers': {'Event_4b': 'PT10M'},
      'tasks': {'Activity_0ai': {'part': 'task:decide', 'agent': 'agent:cooling'}, 'Activity_1ok': {'part': 'task:select-or-reject', 'role': '운전원'}, 'Activity_2cm': {'part': 'task:command'},
                'Activity_3rp': {'part': 'svc:report', 'config': {'outcome': '정상'}}, 'Activity_4rj': {'part': 'svc:report', 'config': {'outcome': '반려'}}, 'Activity_5nt': {'part': 'svc:report', 'config': {'outcome': '승인 지연', 'notify': [{'role': 'role:prod-mgr', 'when': 'True'}]}}},
      'flows': {'Flow_4': {'var': 'approval', 'op': '==', 'value': '승인'}, 'Flow_7': {'default': True}}}
S9 = deepcopy(S6); S9['tasks'].update(Activity_6ob={'part': 'task:reobserve'}, Activity_7wo={'part': 'task:work-order'}, Activity_8bd={'part': 'svc:report', 'config': {'outcome': '미달'}})
S9['flows'].update(Flow_13={'var': 'recovered', 'op': '==', 'value': True}, Flow_14={'default': True})
# 단계 열넷: 예비품 구매를 두 사람이 차례로 승인하고 늦으면 알리는 그림
B = ['AI 에이전트', '구매 담당', '구매팀장', '시스템']
n14 = [('startEvent', 'E_s', '재고 부족 경보', 0, 0, MSG), ('task', 'T_ai', '필요한 수량과 공급사 비교', 0, 1), ('userTask', 'T_ok1', '구매 담당 승인', 1, 2), ('exclusiveGateway', 'G_1', '승인?', 1, 3), ('exclusiveGateway', 'G_2', '300만 원 초과?', 1, 4),
       ('userTask', 'T_ok2', '구매팀장 승인', 2, 5), ('exclusiveGateway', 'G_3', '팀장 승인?', 2, 6), ('serviceTask', 'T_po', '발주', 3, 7), ('serviceTask', 'T_gr', '입고 확인', 3, 8), ('exclusiveGateway', 'G_4', '모두 들어왔나?', 3, 9),
       ('serviceTask', 'T_st', '입고 알림', 3, 10), ('userTask', 'T_sign', '받은 부품 확인', 1, 11), ('serviceTask', 'R_ok', '결과 보고: 입고 완료', 3, 12), ('endEvent', 'E_ok', '구매 완료', 3, 13), ('serviceTask', 'R_short', '결과 보고: 수량 부족', 2, 10), ('endEvent', 'E_short', '수량 부족', 2, 11), ('serviceTask', 'R_no1', '결과 보고: 담당 반려', 0, 4), ('endEvent', 'E_no1', '담당 반려', 0, 5),
       ('serviceTask', 'R_no2', '결과 보고: 팀장 반려', 1, 7), ('endEvent', 'E_no2', '팀장 반려', 1, 8), ('serviceTask', 'T_late1', '담당 승인 지연 알림', 2, 2), ('endEvent', 'E_l1', '알림 보냄', 2, 3), ('serviceTask', 'T_late2', '팀장 승인 지연 알림', 3, 5), ('endEvent', 'E_l2', '알림 보냄', 3, 6), ('serviceTask', 'T_late3', '납기 지연 보고', 1, 9), ('endEvent', 'E_l3', '납기 지연', 1, 10)]
f14 = [('F1', 'E_s', 'T_ai'), ('F2', 'T_ai', 'T_ok1'), ('F3', 'T_ok1', 'G_1'), ('F4', 'G_1', 'G_2', '승인'), ('F5', 'G_1', 'R_no1', '반려'), ('F6', 'R_no1', 'E_no1'), ('F7', 'G_2', 'T_ok2', '예'), ('F8', 'G_2', 'T_po', '아니요'), ('F9', 'T_ok2', 'G_3'), ('F10', 'G_3', 'T_po', '승인'), ('F11', 'G_3', 'R_no2', '반려'), ('F12', 'R_no2', 'E_no2'),
       ('F13', 'T_po', 'T_gr'), ('F14', 'T_gr', 'G_4'), ('F15', 'G_4', 'T_st', '예'), ('F25', 'T_st', 'T_sign'), ('F26', 'T_sign', 'R_ok'), ('F16', 'R_ok', 'E_ok'), ('F17', 'G_4', 'R_short', '아니요'), ('F18', 'R_short', 'E_short'), ('F19', 'B_1', 'T_late1'), ('F20', 'T_late1', 'E_l1'), ('F21', 'B_2', 'T_late2'), ('F22', 'T_late2', 'E_l2'), ('F23', 'B_3', 'T_late3'), ('F24', 'T_late3', 'E_l3')]
FLOW14 = make('Process_spare14', '예비품 구매 두 번 승인', B, n14, f14, [('B_1', 'T_ok1', '10분'), ('B_2', 'T_ok2', '10분'), ('B_3', 'T_gr', '6일')], {'G_1': 'F5', 'G_2': 'F8', 'G_3': 'F11', 'G_4': 'F17'})
REP = lambda o: {'part': 'svc:report', 'config': {'outcome': o}}
S14 = {'name': '', 'start': {'kind': 'alert', 'patterns': ['SPARE_BELOW_MIN']}, 'lanes': {}, 'timers': {'B_1': 'PT10M', 'B_2': 'PT10M', 'B_3': 'P6D'},
       'tasks': {'T_ai': {'part': 'task:decide', 'agent': 'agent:spare-buy'}, 'T_ok1': {'part': 'task:select-or-reject', 'role': '구매 담당'}, 'T_ok2': {'part': 'human', 'role': '구매팀장', 'fields': [{'key': 'boss_ok', 'text': '이 발주를 승인합니까', 'type': 'select', 'items': ['승인', '반려']}]},
                 'T_po': {'part': 'svc:erp-po'}, 'T_gr': {'part': 'svc:goods-receipt'}, 'T_st': REP('알림'), 'T_sign': {'part': 'human', 'role': '구매 담당', 'fields': [{'key': 'seen', 'text': '받은 부품의 상태', 'type': 'textarea'}]},
                 'R_ok': REP('입고 완료'), 'R_short': REP('미달'), 'R_no1': REP('반려'), 'R_no2': REP('반려'), 'T_late1': REP('승인 지연'), 'T_late2': REP('승인 지연'), 'T_late3': REP('알림')},
       'flows': {'F4': {'var': 'approval', 'op': '==', 'value': '승인'}, 'F5': {'default': True}, 'F7': {'var': 'approved_amount', 'op': '>', 'value': 300}, 'F8': {'default': True}, 'F10': {'var': 'boss_ok', 'op': '==', 'value': '승인'}, 'F11': {'default': True}, 'F15': {'var': 'received', 'op': '==', 'value': True}, 'F17': {'default': True}}}
# 틀린 그림: 끝이 이어지지 않고, 갈림 없이 두 갈래
BAD = make('Process_bad', '덜 그린 그림', ['담당자'], [('startEvent', 'E_1', '시작', 0, 0), ('userTask', 'T_1', '점검 결과 적기', 0, 1), ('serviceTask', 'T_2', '결과 보고', 0, 2), ('userTask', 'T_3', '다시 보기', 0, 3), ('endEvent', 'E_2', '끝', 0, 4)],
           [('F1', 'E_1', 'T_1'), ('F2', 'T_1', 'T_2'), ('F3', 'T_1', 'T_3'), ('F4', 'T_3', 'E_2')])
# 사람이 시작하는 그림: 물을 칸을 직접 만든다
ASK = make('Process_check', '주간 점검', ['AI 에이전트', '담당자', '시스템'], [('startEvent', 'E_1', '점검 시작', 1, 0), ('userTask', 'T_1', '점검 결과 적기', 1, 1), ('task', 'T_2', '점검 요약 쓰기', 0, 2), ('exclusiveGateway', 'G_1', '이상이 있나?', 1, 3), ('serviceTask', 'T_3', '이상 알림', 2, 4), ('endEvent', 'E_2', '알림 보냄', 2, 5), ('endEvent', 'E_3', '이상 없음', 1, 5)],
           [('F1', 'E_1', 'T_1'), ('F2', 'T_1', 'T_2'), ('F3', 'T_2', 'G_1'), ('F4', 'G_1', 'T_3', '있음'), ('F5', 'T_3', 'E_2'), ('F6', 'G_1', 'E_3', '없음')], (), {'G_1': 'F6'})
