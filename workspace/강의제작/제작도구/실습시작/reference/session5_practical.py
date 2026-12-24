"""5회차 실전반 추가 단계의 강사 판 — 통합반 강사 판(reference/session5_agent/ · reference/session5_handover/)에서 추가 단계가 바꾸는 곳만 둔다.
학생 폴더에는 들어가지 않는다(코딩랩 K-4). build_session5_projects.py --course 실전반 --completed와 reference/session5_practical_trials.py가 files()로 읽는다.

- cause(VS Code 1 추가 단계 — 실습흐름.md 「### 실전반 덧붙임」): 8호기 경보의 답안지 한 줄(expected.csv)과, 8호기에서 드러나는 1호기에만 맞던 자리를 고친 지시 한 줄.
  통합반 강사 판 지시에 1호기의 이름 · 값을 박은 말은 없다(스키마의 id 예시뿐). 다만 확인하는 차례 1번이 「경보의 증상에서 고장 유형을 찾고」라
  설비로 좁히지 않는다. 그래프에 냉각 방식이 하나뿐인 통합반에서는 그래도 맞지만, 실전반 그래프에서는 증상 「유온 상승」이 쿨러와 열교환기의 고장 유형
  둘을 가리켜 8호기 경보에 1호기의 원인 후보(핀 오염 · 팬 구동 불량 …)까지 받는다(2026-12-08 측정의 첫 쿼리도 설비로 좁히지 않았다 —
  그 글은 session5_practical_trials.py의 MEASURED_FIRST). 그래서 그 한 줄을 「경보가 온 설비의 구성 요소에서 생기는 고장 유형」으로 좁힌다.
  도구(tools.py) · 설정(agent.json)은 통합반 강사 판 그대로다. 8호기 자료는 실전반 실습 ZIP의 extra/new_unit/에 있고, 추가 단계에서 python run.py add-unit이 data/에 더한다.
- handover(VS Code 2 추가 단계 — 실습흐름.md 「### 실전반 덧붙임」): 납기 도구가 남은 오더 사이의 틈과, 정비 하나의 정지 시간(정비 표준 작업 — extra/task_standards.csv)이 그 틈에 들어가는지를
  돌려주게 넓히고(tools.py의 read_deadlines), 지시 · 결과 칸 · 답안지에 보전팀장 몫 두 칸을 더한다. 정비 요청을 거는 도구는 두지 않는다.
  값을 쓸 기준 · 결과 칸 코드(result.py) · 설정은 통합반 강사 판 그대로다.
바꿀 글은 통합반 강사 판에 꼭 정해진 수만큼 있어야 하고, 아니면 멈춘다(통합반 판이 바뀌면 여기를 함께 맞춘다).
"""
import csv
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = {'cause': HERE / 'session5_agent', 'handover': HERE / 'session5_handover'}
NAMES = {'cause': ('tools.py', 'instructions.md', 'agent.json', 'expected.csv'),
         'handover': ('tools.py', 'instructions.md', 'agent.json', 'expected.csv', 'result_fields.json', 'value_limits.json', 'result.py')}

# ───────────── cause ─────────────
CAUSE_EDITS = {
    'instructions.md': [
        ('원인 후보를 좁히는 에이전트의 완성본 한 판 -->', '원인 후보를 좁히는 에이전트의 완성본 한 판(실전반 — 다른 설비에도 통하게 고친 판) -->', 1),
        ('1. 경보의 증상에서 고장 유형을 찾고, 그 고장 유형을 일으키는 원인 후보를 모두 그래프에서 읽는다.',
         '1. 경보가 온 설비에서 생기는 고장 유형을 찾는다 — 그 설비의 구성 요소에 OCCURS_IN으로 이어진 고장 유형 가운데 경보의 증상이 가리키는 것이다. '
         '설비마다 식히는 방식이 달라 같은 증상이 다른 설비의 고장 유형도 가리킬 수 있으니, 설비로 먼저 좁힌다. 그 고장 유형을 일으키는 원인 후보를 모두 그래프에서 읽는다.', 1),
    ],
}
# 8호기 경보의 답안지 — 운전팀 메모(extra/new_unit/operations_memo.md 6 · 7행)와 HX-45.3(extra/new_unit/hx45_heat_exchanger_manual.md 20 · 21행).
# 경보 6은 추가 단계에서 python run.py add-unit으로 data/alarms.csv에 더한 뒤에 돌린다.
# 그 밤 값으로는 냉각수 밸브인지 스트레이너인지 가릴 수 없어(둘 다 유량 부족의 까닭 — 20행), 무엇부터 확인에 둘을 적는다(1호기 경보 3과 같은 원칙 — 흐름 VS Code 1 4단계).
CAUSE_ROW = ('6,냉각수 유량 부족(냉각수 유량 12 L/min 미만 · 출구 유온 52 ℃ 초과 — 유량이 정상이 아니라 플레이트 스케일은 아님),'
             '냉각수 스트레이너와 냉각수 밸브,extra/new_unit/operations_memo.md:6-7 · extra/new_unit/hx45_heat_exchanger_manual.md:20-21\n')

# ───────────── handover ─────────────
NEW_READ_DEADLINES = '''

def _gaps(orders, at):
    """남은 오더 사이의 틈 — 앞 오더의 납기부터 다음 오더의 계획 시작까지(납기 전에는 그 오더를 만들어야 하므로 납기를 끝으로 본다).
    그 시각에 돌고 있는 오더가 없으면 그 시각부터 첫 오더의 계획 시작까지가 첫 틈이고, 마지막 오더의 납기 뒤는 끝이 정해지지 않은 틈이다."""
    out, free_from, before = [], at, None
    for _, o in orders:
        start, due = datetime.fromisoformat(o['planned_start']), datetime.fromisoformat(o['due_at'])
        if start > free_from:
            out.append({'from': free_from.isoformat(), 'to': o['planned_start'], 'hours': _hours(start, free_from),
                        'after_order': before, 'before_order': o['order_id']})
        if due > free_from:
            free_from, before = due, o['order_id']
    out.append({'from': free_from.isoformat(), 'to': None, 'hours': None, 'after_order': before, 'before_order': None,
                'note': '그 뒤로 잡힌 오더가 아직 없다'})
    return out


def _task(asset, sop):
    """정비 표준 작업(정비 관리 CMMS에서 뽑은 것)에서 그 설비 · 그 조치 방법의 줄 — (파일 줄, 줄) 또는 None."""
    for line, r in enumerate(_rows(TASKS), 2):
        if r['asset'] == asset and r['sop'] == sop:
            return line, r
    return None


def read_deadlines(asset: str, alarm_time: str, maintenance_sop: str | None = None) -> dict:
    """납기 기록(생산 관리에서 뽑은 생산 오더)에서, 그 설비에 그 시각 남아 있던 생산 오더와 그 시각부터 납기까지 남은 시간, 그리고 남은 오더 사이에
    설비를 세울 수 있는 틈(앞 오더의 납기부터 다음 오더의 계획 시작까지)을 돌려준다. 남아 있던 오더는 그 시각에 이미 확정돼 있고 납기가 아직 오지 않은
    오더다(그 시각에 돌고 있던 오더와 그 뒤에 잡힌 오더). 남은 오더가 없으면 없다고 돌려준다.
    설비를 세우고 하는 정비의 조치 방법 id를 maintenance_sop에 넣으면, 정비 표준 작업에서 그 정비의 정지 시간을 읽어 틈마다 그 정비가 들어가는지와
    들어가는 첫 틈을 함께 돌려준다. 정지 시간이 정비 표준 작업에 없으면 짐작하지 않고 없다고 돌려준다. 정비 요청을 걸지는 않는다.

    Args:
        asset: 설비 번호(예: HYD-01).
        alarm_time: 경보 시각(예: 2026-11-24T02:10:00+09:00). 남은 시간과 틈은 이 시각부터 센다.
        maintenance_sop: 설비를 세우고 할 정비의 조치 방법 id(예: SOP-COOL-14). 넣지 않으면 틈만 돌려준다.
    """
    try:
        at = datetime.fromisoformat(alarm_time)
    except ValueError:
        return {'error': f'경보 시각 {alarm_time}을 읽지 못했습니다. 2026-11-24T02:10:00+09:00 꼴로 넣으세요.'}
    orders = _open_orders(asset, at)
    gaps = _gaps(orders, at)
    out = {'asset': asset, 'at': alarm_time, 'source': 'data/business/orders.csv',
           'orders': [{'order_id': o['order_id'], 'item': o['item'], 'customer': o['customer'], 'quantity': int(o['quantity']),
                       'planned_start': o['planned_start'], 'due_at': o['due_at'],
                       'running': datetime.fromisoformat(o['planned_start']) <= at,
                       'hours_to_due': _hours(datetime.fromisoformat(o['due_at']), at), 'line': line} for line, o in orders],
           'gaps': gaps}
    if not orders:
        out['note'] = f'{alarm_time}에 {asset}에 남아 있던 생산 오더가 없습니다.'
    if maintenance_sop:
        found = _task(asset, maintenance_sop)
        if found is None:
            out['maintenance'] = {'sop': maintenance_sop, 'note': f'정비 표준 작업(extra/task_standards.csv)에 {asset}의 {maintenance_sop} 정지 시간이 없어, '
                                                                 '틈에 들어가는지 가르지 않았다'}
        else:
            line, task = found
            stop = float(task['stop_h'])
            for g in gaps:
                g['enough'] = g['hours'] is None or g['hours'] >= stop
            out['maintenance'] = {'sop': maintenance_sop, 'task': task['task'], 'stop_hours': stop,
                                  'source': f'extra/task_standards.csv {line}줄', 'first_enough_gap': next(g for g in gaps if g['enough'])}
    return out
'''
HANDOVER_EDITS = {
    'tools.py': [
        ('「그래서 무엇을 하나」까지 넘기는 에이전트의 한 판."""', '「그래서 무엇을 하나」까지 넘기는 에이전트의 한 판(실전반 — 보전팀장 몫을 더한 판)."""', 1),
        ("ORDERS = ROOT / 'data/business/orders.csv'\n", "ORDERS = ROOT / 'data/business/orders.csv'\nTASKS = ROOT / 'extra/task_standards.csv'      # 추가 단계 자료(랩 맨 위 extra/)\n", 1),
    ],
    'instructions.md': [
        ('「그래서 무엇을 하나」까지 넘기는 에이전트의 한 판 -->', '「그래서 무엇을 하나」까지 넘기는 에이전트의 한 판(실전반 — 보전팀장 몫을 더한 판) -->', 1),
        ('받게 정해 둔 칸으로 넘기는 일을 한다.\n', '받게 정해 둔 칸으로 넘기는 일을 한다. 원인을 없애는 정비와 그 정비를 할 틈은 보전팀장이 받을 칸에 따로 넘긴다.\n', 1),
        ('\n## 하지 않는 일\n',
         '\n## 보전팀장에게 넘길 것\n'
         '당장 할 조치로 유온을 낮춰도 원인은 남는다(매뉴얼의 근본 조치 절). 흔적이 있는 원인을 없애는 조치 방법 — 고장 유형의 REMEDIED_BY 가운데 그 원인을 '
         'ADDRESSES하는 것 — 을 그래프에서 찾고, 그 조치를 할 틈은 납기 도구(read_deadlines)에 그 조치 방법 id를 maintenance_sop로 넣어 남은 오더 사이에서 찾는다. '
         '도구가 돌려준 틈 가운데 정지 시간이 들어가는 첫 틈을 고르고, 시각과 앞뒤 오더는 도구가 준 그대로 쓴다. 원인을 가릴 수 없었거나 정비 표준 작업에 '
         '정지 시간이 없으면 틈을 짐작하지 말고 그렇다고 적는다. 정비 요청을 걸지와 언제 할지는 보전팀장이 정한다.\n'
         '\n## 하지 않는 일\n', 1),
        ('그런 일은 추천 조치에 담아 넘긴다.', '그런 일은 추천 조치나 보전팀장 칸에 담아 넘긴다.', 1),
        ('마지막 답은 아래 네 칸을 담은 JSON 객체 하나로만 쓴다', '마지막 답은 아래 여섯 칸을 담은 JSON 객체 하나로만 쓴다', 1),
        ('- 확인하지 못한 것: 읽지 못했거나 믿을 수 없던 값과 그 까닭. 없으면 「없음」.\n',
         '- 확인하지 못한 것: 읽지 못했거나 믿을 수 없던 값과 그 까닭. 없으면 「없음」.\n'
         '- 보전팀장 — 원인을 없애는 조치: 흔적이 있는 원인을 없애는 조치 방법(id와 이름)과, 정비 요청은 보전팀장이 승인해 건다는 것. '
         '원인을 가릴 수 없으면 「원인을 가린 뒤 정함」과 가장 먼저 의심할 후보를 없애는 조치.\n'
         '- 보전팀장 — 설비를 세울 틈: 그 조치의 정지 시간이 들어가는 남은 오더 사이의 첫 틈(언제부터 언제까지)과 그 앞뒤 오더. '
         '정지 시간을 모르거나 원인을 가릴 수 없으면 그렇다고 적는다.\n', 1),
    ],
}
FIELDS = {'보전팀장 — 원인을 없애는 조치': '흔적이 있는 원인을 없애는 조치(근본 조치) — 정비 요청은 보전팀장이 승인해 건다. 원인을 가릴 수 없으면 그렇다고',
          '보전팀장 — 설비를 세울 틈': '그 조치의 정지 시간이 들어가는 남은 오더 사이의 첫 틈(언제부터 언제까지)과 그 앞뒤 오더 — 정지 시간을 모르면 그렇다고'}
FIELDS_NOTE = ' · 뒤의 두 칸은 보전팀장이 받는다(매뉴얼의 근본 조치 절 · 납기 기록 · 정비 표준 작업)'
# 오늘 밤 경보의 보전팀장 몫 — 매뉴얼 HM-8.7(data/manuals/hm8_manual.md 70 · 72행), 정지 시간(extra/task_standards.csv 2행 — HYD-01 쿨러 핀 세척 3시간),
# 틈(data/business/orders.csv 10 · 14 · 15행 — MO-1123-07 납기 08:00, MO-1124-02 계획 시작 12:00 · 납기 20:00, MO-1124-05 계획 시작 21:00)
HANDOVER_CELLS = {'4': ('SOP-COOL-14 쿨러 핀 세척 — 당장 할 조치로 유온을 낮춰도 핀 오염은 남음, 정비 요청은 보전팀장이 승인',
                        '11월 24일 08:00(지금 오더 MO-1123-07 납기)부터 12:00(다음 오더 MO-1124-02 계획 시작)까지 4시간 — 핀 세척 정지 3시간이 들어감'
                        '(그 뒤 20:00~21:00 틈은 1시간이라 모자람)',
                        ' · 보전팀장 data/manuals/hm8_manual.md:70 · 72 · 정지 시간 extra/task_standards.csv:2 · 틈 data/business/orders.csv:10 · 14 · 15')}
SOURCE = '답을 가져온 곳'


def edited(text, edits, where):
    for old, new, times in edits:
        if text.count(old) != times:
            raise ValueError(f'{where}: 바꿀 글이 {text.count(old)}번 나옵니다(정해 둔 수 {times}) — {old[:60]!r}')
        text = text.replace(old, new)
    return text


def csv_text(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator='\n').writerows(rows)
    return out.getvalue()


def handover_expected(text):
    """통합반 답안지에 보전팀장 두 칸을 「답을 가져온 곳」 앞에 끼우고, 오늘 밤 경보 줄만 채운다. 나머지 칸 · 줄은 그대로다."""
    rows = list(csv.reader(io.StringIO(text)))
    if csv_text(rows) != text:
        raise ValueError('reference/session5_handover/expected.csv를 표로 읽고 다시 쓰면 글이 달라집니다 — 따옴표 꼴을 다시 봅니다.')
    head = rows[0]
    if head[-1] != SOURCE:
        raise ValueError(f'reference/session5_handover/expected.csv의 마지막 칸이 「{SOURCE}」가 아닙니다.')
    out = [head[:-1] + list(FIELDS) + [SOURCE]]
    filled = set()
    for row in rows[1:]:
        cells = HANDOVER_CELLS.get(row[0])
        if cells:
            filled.add(row[0])
            out.append(row[:-1] + list(cells[:2]) + [row[-1] + cells[2]])
        else:
            out.append(row[:-1] + ['', ''] + [row[-1]])
    if filled != set(HANDOVER_CELLS):
        raise ValueError(f'reference/session5_handover/expected.csv에 경보 {sorted(set(HANDOVER_CELLS) - filled)} 줄이 없습니다.')
    return csv_text(out)


def handover_fields(text):
    value = json.loads(text)
    if any(k in value for k in FIELDS):
        raise ValueError('reference/session5_handover/result_fields.json에 보전팀장 칸이 이미 있습니다.')
    value['_'] += FIELDS_NOTE
    return json.dumps(value | FIELDS, ensure_ascii=False, indent=2) + '\n'


def handover_tools(text):
    text = edited(text, HANDOVER_EDITS['tools.py'], 'reference/session5_handover/tools.py')
    head, sep, tail = text.partition('\n\ndef read_deadlines(')
    if not sep or '\ndef ' in tail:
        raise ValueError('reference/session5_handover/tools.py: read_deadlines가 한 번, 파일 맨 끝 함수로 있어야 바꿔 끼울 수 있습니다.')
    return head + NEW_READ_DEADLINES


def files(key):
    """실전반 강사 판 {파일 이름: 글} — 통합반 강사 판을 읽어 추가 단계가 바꾸는 곳만 바꾼다."""
    out = {name: (BASE[key] / name).read_text(encoding='utf-8') for name in NAMES[key]}
    if key == 'cause':
        out['instructions.md'] = edited(out['instructions.md'], CAUSE_EDITS['instructions.md'], 'reference/session5_agent/instructions.md')
        if not out['expected.csv'].endswith('\n') or out['expected.csv'].count('\n') != 4:
            raise ValueError('reference/session5_agent/expected.csv가 머리 한 줄 · 경보 셋이 아닙니다 — 8호기 줄을 더할 자리를 다시 봅니다.')
        out['expected.csv'] += CAUSE_ROW
    else:
        out['tools.py'] = handover_tools(out['tools.py'])
        out['instructions.md'] = edited(out['instructions.md'], HANDOVER_EDITS['instructions.md'], 'reference/session5_handover/instructions.md')
        out['result_fields.json'] = handover_fields(out['result_fields.json'])
        out['expected.csv'] = handover_expected(out['expected.csv'])
    return out


# 실전반 강사 판이 통합반 강사 판과 다른 파일(추가 단계가 바꾸는 것) — 시험이 나머지가 바이트 그대로인지 본다
CHANGED = {'cause': ('instructions.md', 'expected.csv'), 'handover': ('tools.py', 'instructions.md', 'result_fields.json', 'expected.csv')}
