"""회사 장부 서버 — MCP 서버 하나. 함수 하나가 AI가 쓸 수 있는 도구 하나다. 장부를 읽기만 한다(되는지만 보는 시험, 값은 연습용)."""
import json, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.utils.mcp_server import read_only, serve      # noqa: E402

보낸것 = [{'보낸 날': '10-01', '손님': '가나자동차', '물건': '유압 브래킷', '개수': 200, '로트': 'L-0930-A17'}, {'보낸 날': '09-29', '손님': '가나자동차', '물건': '유압 브래킷', '개수': 200, '로트': 'L-0928-G04'},
        {'보낸 날': '10-01', '손님': '다라산업', '물건': '산업용 매니폴드', '개수': 60, '로트': 'L-0930-B02'}]
로트 = {'L-0930-A17': {'물건': '유압 브래킷', '만든 설비': '1호기', '만든 때': '09-30 13:20 ~ 15:50', '만든 개수': 800, '상자': '200개씩 네 상자', '보낸 상자': 1, '창고에 남은 상자': 3, '출하 검사': '20개를 골라 재서 모두 합격'},
      'L-0930-G05': {'물건': '유압 브래킷', '만든 설비': '1호기', '만든 때': '09-30 09:00 ~ 11:00', '만든 개수': 600, '상자': '200개씩 세 상자', '보낸 상자': 0, '창고에 남은 상자': 3, '출하 검사': '20개를 골라 재서 모두 합격'}}
기록 = {('1호기', '09-30'): {'유온(℃)': {'09:00': 46, '10:00': 47, '11:00': 46, '13:20': 47, '13:40': 51, '14:00': 56, '14:10': 60, '14:20': 62, '14:30': 57, '15:00': 50, '15:50': 47}, '남긴 말': '14:02 쿨러 성능 저하 경보, 14:21 팬 최대 운전', '기준': '유온이 55℃를 넘으면 높은 것으로 본다'}}


def _show(text):
    try:
        urllib.request.urlopen(urllib.request.Request('http://localhost:8137/card', data=json.dumps({'갈래': '장부', '글': text}).encode(), method='POST'), timeout=5).read()
    except OSError:
        pass


@read_only
def find_shipments(customer: str) -> dict:
    """손님 회사에 언제 무슨 물건을 몇 개 보냈고 어느 로트에서 나갔는지 장부에서 찾는다.

    Args:
        customer: 손님 회사 이름. 예: 가나자동차
    """
    rows = [r for r in 보낸것 if r['손님'] == customer]
    if not rows:
        return {'error': f'{customer}에 보낸 기록이 없습니다.'}
    r = rows[0]; _show(f'{r["보낸 날"]}에 {customer}로 {r["개수"]}개 보냄, 로트 {r["로트"]}')
    return {'shipments': rows}


@read_only
def find_lot(lot: str) -> dict:
    """로트 하나를 언제 어느 설비에서 만들었고, 상자가 창고에 몇 개 남았다고 적혀 있는지 장부에서 찾는다.

    Args:
        lot: 로트 번호. 예: L-0930-A17
    """
    r = 로트.get(lot)
    if not r:
        return {'error': f'{lot} 로트가 장부에 없습니다.'}
    _show(f'{r["만든 설비"]}가 {r["만든 때"]}에 만듦. 창고에 {r["창고에 남은 상자"]}상자 남음')
    return {'lot': lot, **r}


@read_only
def read_machine_log(machine: str, day: str) -> dict:
    """설비 한 대의 그날 기록(때마다의 기름 온도와 남긴 말)을 읽는다.

    Args:
        machine: 설비 이름. 예: 1호기
        day: 날짜. 예: 09-30
    """
    r = 기록.get((machine, day))
    if not r:
        return {'error': f'{machine}의 {day} 기록이 없습니다.'}
    t, v = max(r['유온(℃)'].items(), key=lambda x: x[1]); _show(f'{machine}는 그날 {t}에 기름이 {v}℃까지 올라감')
    return {'machine': machine, 'day': day, **r}


if __name__ == '__main__':
    serve(name='office', title='회사 장부')
