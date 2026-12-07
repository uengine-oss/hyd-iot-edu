"""명령 하나를 실행하고 결과를 터미널에 보인다. 넣은 그래프는 Neo4j Browser에서 본다.

python run.py               받은 모델(data/model/)과, 넣을 때 쿼리에 넘기는 줄($클래스이름 · $관계이름)
python run.py db            이 폴더 전용 랩 DB를 켜고 Neo4j Browser 주소를 보인다
python run.py constraints   app/features/constraints.cypher의 쿼리를 랩 DB에 보낸다
python run.py load          app/features/load.cypher의 쿼리를 랩 DB에 보낸다 — 받은 모델대로 원자료를 엮은 줄을 $클래스이름 · $관계이름으로 넘긴다
python run.py add           app/features/add_unit.cypher의 쿼리를 랩 DB에 보낸다 — 나중에 받은 자료(data/new_unit/)로 새로 생긴 줄만 넘긴다
"""
from pathlib import Path
import argparse
import os
import sys

from app.utils import actions
from app.utils.design import Stop
from app.utils.graphlab import Off
from app.utils.db import DockerOff

# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent


def local(text):
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text


def main():
    parser = argparse.ArgumentParser(description='그래프 실습')
    parser.add_argument('action', nargs='?', default='look', choices=list(actions.COMMANDS))
    parser.add_argument('--no-open', action='store_true', help='db에서 Neo4j Browser를 열지 않습니다')
    args = parser.parse_args()
    try:
        code = actions.COMMANDS[args.action](args)
    except Stop as stop:
        print(local(str(stop)))
        code = 1
    except (Off, DockerOff, RuntimeError) as e:      # 랩 DB에 닿지 못함 · Docker가 꺼짐 · 랩 DB가 제때 뜨지 않음 — 할 일을 말한다
        print(local(str(e)))
        code = 1
    sys.exit(code if isinstance(code, int) else 0)


if __name__ == '__main__':
    main()
