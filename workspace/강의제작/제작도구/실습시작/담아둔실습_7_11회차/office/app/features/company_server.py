"""회사 장부 서버 — MCP 서버 하나. 이 파일의 함수 하나가 도구 하나다. 회사 장부(company.db)를 읽고, 포털에 그려 둔 「출장비 정산」 흐름을 시작한다.
승인하는 도구는 일부러 두지 않았다. 승인은 사람이 포털에서 한다."""
import json, os, sqlite3, sys, urllib.error, urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.utils.mcp_server import read_only, serve      # noqa: E402

PORTAL = os.environ.get('PORTAL', 'http://localhost:8088')
FLOW = os.environ.get('FLOW', 'Process_expense')        # 포털에 넣은 내 그림의 이름


def _rows(sql, *values):
    with sqlite3.connect(ROOT / 'company.db') as c:
        c.row_factory = sqlite3.Row
        return [dict(r) for r in c.execute(sql, values)]


def _portal(method, path, body=None):
    q = urllib.request.Request(f'{PORTAL}/svc/process{path}', method=method, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(q, timeout=60) as r:
            return json.loads(r.read() or b'null'), None
    except urllib.error.HTTPError as e:
        detail = json.loads(e.read() or b'{}').get('detail')
        return None, detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)
    except OSError:
        return None, f'포털({PORTAL})에 닿지 않습니다. 포털을 켰는지 봅니다.'


def _count(receipts):
    rule = {r['항목']: r for r in _rows('select * from "규정"')}
    out, spent, allowed = [], 0, 0
    for r in receipts:
        kind, won = r.get('kind'), int(r.get('amount', 0))
        limit = rule.get(kind, {}).get('한 번에 줄 수 있는 돈')
        give = won if limit == '낸 돈 그대로' else min(won, int(limit)) if limit is not None else 0
        note = '규정에 없는 항목' if limit is None else f'{won - give:,}원 넘음' if give < won and int(limit) else '주지 않는 항목' if give < won else ''
        spent += won; allowed += give
        out.append({**r, 'give': give, 'note': note})
    return out, spent, allowed


@read_only
def read_trips(name: str) -> dict:
    """직원 한 사람의 출장 기록과 정산을 올렸는지를 읽는다.

    Args:
        name: 직원 이름. 예: 김하늘
    """
    rows = _rows('select 출장.*, 정산."처리 건" from "출장" left join "정산" on 정산."출장 번호" = 출장."번호" where "이름" = ? order by "떠난 날" desc', name)
    return {'trips': rows} if rows else {'error': f'{name}의 출장 기록이 없습니다.'}


@read_only
def read_rules() -> dict:
    """회사의 출장비 규정을 읽는다. 항목마다 얼마까지 주는지와 알아 둘 것이 있다."""
    return {'rules': _rows('select * from "규정"')}


@read_only
def check_receipts(receipts: list[dict]) -> dict:
    """영수증에서 읽은 값을 출장비 규정과 맞춰 보고 돈을 셈한다. 올리기 전에 이것으로 먼저 보여 준다.

    Args:
        receipts: 영수증 목록. 하나마다 {"date": "2027-01-14", "kind": "기차 · 택시 · 숙박 · 식사 · 간식 가운데 하나", "shop": "가게 이름", "amount": 12000}
    """
    lines, spent, allowed = _count(receipts)
    return {'lines': lines, 'spent': spent, 'allowed': allowed, 'cut': spent - allowed}


def send_expense(trip_no: str, receipts: list[dict], reasons: str) -> dict:
    """출장비 정산을 포털에 올린다. 포털에서 팀장이 확인할 일이 새로 생긴다. 사용자가 「올려 줘」라고 한 뒤에만 쓴다.

    Args:
        trip_no: 출장 번호. 예: T-0114
        receipts: check_receipts에 넣은 것과 같은 영수증 목록
        reasons: 규정에 걸린 것마다 사용자가 말한 까닭. 까닭을 듣지 못했으면 「듣지 못함」이라고 적는다
    """
    trip = _rows('select * from "출장" where "번호" = ?', trip_no)
    if not trip:
        return {'error': f'{trip_no} 출장이 장부에 없습니다.'}
    done = _rows('select * from "정산" where "출장 번호" = ?', trip_no)
    if done:
        return {'error': f'{trip_no}는 이미 올렸습니다(처리 건 {done[0]["처리 건"]}).'}
    lines, spent, allowed = _count(receipts); t = trip[0]
    table = '\n'.join(f'{r.get("date", "")} {r.get("kind", "")} {r.get("shop", "")} {int(r.get("amount", 0)):,}원' + (f' — {r["note"]}' if r['note'] else '') for r in lines)
    made, wrong = _portal('POST', '/api/instances/start', {'definition_id': FLOW, 'event_id': f'expense-{trip_no}-{datetime.now():%m%d%H%M%S}', 'name': f'{t["이름"]} 출장비 정산 ({t["어디"]})',
                          **({'version': os.environ['FLOW_VERSION']} if os.environ.get('FLOW_VERSION') else {}),
                          'variables': {'who': t['이름'], 'trip': f'{t["어디"]} · {t["떠난 날"]} ~ {t["돌아온 날"]}', 'spent': spent, 'allowed': allowed, 'receipts': table, 'reasons': reasons}})
    if wrong:
        return {'error': f'포털이 받지 않았습니다. {wrong}'}
    with sqlite3.connect(ROOT / 'company.db') as c:
        c.execute('insert into "정산" values (?,?,?,?,?)', (trip_no, made['proc_inst_id'], spent, allowed, datetime.now().isoformat(timespec='seconds')))
    return {'case': made['proc_inst_id'], 'spent': spent, 'allowed': allowed, 'next': '팀장이 포털에서 확인합니다.'}


@read_only
def where_is_it(trip_no: str) -> dict:
    """올린 정산이 지금 어디까지 갔는지 포털에서 읽는다.

    Args:
        trip_no: 출장 번호. 예: T-0114
    """
    done = _rows('select * from "정산" where "출장 번호" = ?', trip_no)
    if not done:
        return {'error': f'{trip_no}는 아직 올리지 않았습니다.'}
    case, wrong = _portal('GET', f'/api/instances/{done[0]["처리 건"]}')
    if wrong:
        return {'error': wrong}
    todo, _ = _portal('GET', f'/api/todolist?proc_inst_id={done[0]["처리 건"]}')
    return {'status': case.get('status'), 'steps': [{'step': w.get('activity_name'), 'status': w.get('status'), 'who': w.get('assignee_name') or w.get('user_id')} for w in todo or []]}


if __name__ == '__main__':
    serve(name='company', title='회사 장부 서버')
