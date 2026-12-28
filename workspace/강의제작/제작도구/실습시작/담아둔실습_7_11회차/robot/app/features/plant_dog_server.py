"""로봇 개 서버 — MCP 서버 하나. 함수 하나가 AI가 쓸 수 있는 도구 하나다(6회차에 만든 점검 기록 서버와 같은 꼴)."""
import json, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.utils.mcp_server import read_only, serve      # noqa: E402


def _dog(path, body=None):
    q = urllib.request.Request('http://localhost:8137' + path, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(q, timeout=30) as r:
            return json.loads(r.read())
    except OSError:
        return {'error': '로봇 개가 꺼져 있습니다. 터미널에서 node dog.mjs를 켭니다.'}


@read_only
def look() -> dict:
    """로봇 개가 지금 어디에 있고, 설비와 창고 선반과 집이 몇 미터 앞 어느 쪽에 있는지 본다. 바로 앞까지 가면 계기판과 상자 이름표도 읽는다."""
    return _dog('/look')


def walk(forward: float, turn_left: float, seconds: float) -> dict:
    """로봇 개를 정한 시간만큼 걷게 하고, 멈춘 뒤 보이는 것을 돌려준다.

    Args:
        forward: 앞으로 걷는 빠르기. 1초에 몇 미터인지로 적는다. -1에서 1까지이고, 음수면 뒷걸음이다.
        turn_left: 왼쪽으로 도는 빠르기. -1.5에서 1.5까지이고, 음수면 오른쪽으로 돈다. 1.5로 1초 돌면 85도쯤 돈다.
        seconds: 걷는 시간(초). 4초까지. 짧게 걷고 다시 보는 편이 정확하다.
    """
    return _dog('/walk', {'forward': forward, 'turn_left': turn_left, 'seconds': seconds})


def say(text: str) -> dict:
    """로봇 개 머리 위에 말풍선을 띄운다.

    Args:
        text: 짧은 말 한마디. 스무 글자 안팎.
    """
    return _dog('/say', {'text': text})


def lie_down(down: bool) -> dict:
    """로봇 개를 엎드리게 하거나 일어서게 한다.

    Args:
        down: 엎드리려면 true, 일어서려면 false.
    """
    return _dog('/pose', {'down': down})


if __name__ == '__main__':
    serve(name='robot-dog', title='로봇 개')
