"""오래 걸리는 셋(문서 읽기 · 표 정의 읽기 · 적재)은 접수하면 바로 답하고, 진행과 결과를 번호로 이어 읽는다. 전에는 서버가 끝냈는데 화면은 「실패」라고 말했다(요청 하나로 기다리다 끊김).
서버는 진짜 라우트이고 그래프 · 업무 DB만 대역이다(knowledge_server)."""
import base64, pathlib, time, uuid
import pytest
from fastapi.testclient import TestClient
import knowledge_server as SV
FILES = pathlib.Path(__file__).parent / 'data' / 'uploads'
b64 = lambda raw: base64.b64encode(raw).decode()
P = '/svc/process/api'
ID = {k: str(uuid.uuid4()) for k in ('r1', 'r2', 'd1', 'c1')}      # 화면이 만드는 요청 번호(UUID)


@pytest.fixture
def api(tmp_path, monkeypatch):
    SV.fresh(); return TestClient(SV.build(monkeypatch, tmp_path))


def follow(api, rec, seconds=20):
    seen = [rec]
    while rec['state'] == 'running' and seconds > 0: time.sleep(.05); seconds -= .05; rec = api.get(f"{P}/progress/{rec['request_id']}").json(); seen.append(rec)
    return rec, seen


def test_문서는_맡기면_번호로_진행을_읽고_끝나면_읽은_문서를_연다(api):
    rec = api.post(f'{P}/kg/manuals/preview', json=dict(filename='표있음.pdf', data=b64((FILES / '표있음.pdf').read_bytes()), request_id=ID['r1'])).json()
    rec, _ = follow(api, rec)
    assert rec['state'] == 'done' and rec['steps'][0]['done'] == rec['steps'][0]['total'] == 2
    opened = api.get(f"{P}/kg/manuals/sources/{rec['result']['source_id']}/preview").json()
    assert opened['paged'] and opened['pages'] == 2 and opened['opening'][0] == '1. 정기 점검' and '표가 있는 쪽(2쪽)' in opened['warnings'][0]
    assert api.get(f'{P}/progress/' + ID['r1']).json()['result'] == rec['result']                 # 창을 닫았다 열어도 결과가 남아 있다


def test_맡긴_일이_실패하면_기록이_까닭과_상태_코드를_갖는다(api):
    r = api.post(f'{P}/kg/manuals/preview', json=dict(filename='한글.hwp', data=b64((FILES / '한글.hwp').read_bytes()), request_id=ID['r2']))
    if r.status_code == 200:
        rec, _ = follow(api, r.json()); assert rec['state'] == 'failed' and rec['status'] == 400 and '한글에서 PDF로 저장해' in rec['error']
    else: assert r.status_code == 400 and '한글에서 PDF로 저장해' in r.json()['detail']


def test_번호_없이_부르는_스크립트는_지금처럼_결과를_바로_받는다(api):
    r = api.post(f'{P}/kg/manuals/preview', json=dict(filename='a.md', data=b64('# 지침\n1. 멈춘다.\n'.encode()))).json()
    assert r['source_id'] and r['opening'] == ['# 지침', '1. 멈춘다.']


def test_표_정의는_바이트로_받아_옛_한글도_읽고_적재는_읽어_둔_번호로만_한다(api):
    rec, _ = follow(api, api.post(f'{P}/kg/ddl/preview', json=dict(filename='pg_cp949.sql', data=b64((FILES / 'pg_cp949.sql').read_bytes()), request_id=ID['d1'])).json())
    plan = api.get(f"{P}/kg/ddl/plans/{rec['result']['batch']}").json()
    assert '�' not in str(plan) and any(c['comment'] for c in plan['tables'][0]['columns'])
    SV.STATE['slow'] = 1.6
    rec, seen = follow(api, api.post(f'{P}/kg/ddl/commit', json=dict(batch=plan['batch'], by='user:me', request_id=ID['c1'])).json())
    assert seen[0]['state'] == 'running' and rec['state'] == 'done' and rec['result']['inputs'] == len(plan['inputs'])
    whole = api.post(f'{P}/kg/ddl/commit', json=dict(plan, by='user:me'))
    assert whole.status_code == 400 and '번호' in whole.json()['detail']                     # 화면이 고친 계획은 받지 않는다
    assert api.post(f'{P}/kg/ddl/commit', json=dict(batch='없는 번호', by='user:me')).status_code == 404


def test_고른_열과_시스템은_읽어_둔_글에서_다시_풀고_원천을_바꿔도_남는다(api):
    first = api.post(f'{P}/kg/ddl/preview', json=dict(filename='x.sql', data=b64(b'create table orders (id int primary key, qty int, note text);'))).json()
    assert first['datasource'] == 'hyd-enterprise' and first['tables'][0]['selected'] == ['qty', 'note'] and not first['sourceWarnings']
    again = api.post(f'{P}/kg/ddl/preview', json=dict(plan=first['batch'], selection={'orders': ['qty']}, systems={'orders': 'sys:mes'}, datasource='hyd-legacy')).json()
    assert [i['column'] for i in again['inputs']] == ['qty'] and again['inputs'][0]['system'] == 'sys:mes' and again['tables'][0]['table'] == 'legacy.orders'
    assert '옛 설비 DB' in again['sourceWarnings'][0] and '도구 연결' in again['sourceWarnings'][0]      # 그 원천에 없는 표라는 사실과 할 일


@pytest.mark.parametrize('raw, says', [(b'', '비어 있습니다'), (b'-- hello', 'CREATE TABLE 문이 없습니다'), (b'PK\x03\x04zip', '표 정의 파일이 아닙니다'), (b'create table t (a int, ' + b'x' * 200_100, '200,000자')])
def test_표_정의가_아닌_파일은_까닭과_할_일을_말한다(api, raw, says):
    r = api.post(f'{P}/kg/ddl/preview', json=dict(filename='x.sql', data=b64(raw)))
    assert r.status_code == 400 and says in r.json()['detail'], r.text
