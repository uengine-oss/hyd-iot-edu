"""명령 하나를 실행하고 결과를 터미널에 보인다. 넣은 그래프는 Neo4j Browser에서 본다.

python run.py          넣는 스키마(data/model/ — 받은 것, 이 폴더에서 다시 뽑았으면 output/schema/)와 원자료 표마다 열 이름
python run.py db       이 폴더 전용 랩 DB를 켜고 Neo4j Browser 주소를 보인다
python run.py load     스키마와 app/features/mapping.csv로 원자료를 엮어 넣기 전에 검사하고, 통과하면 유일 제약과 MERGE 쿼리를 만들어
                       output/load.cypher에 적고 랩 DB에 보낸다 — 만든 쿼리와 랩 DB가 돌려준 개수를 그대로 보인다
python run.py ask      app/features/questions.cypher의 질문마다(「// 질문 1」 줄 아래 쿼리 하나) app/features/expected.csv의 물을 값마다
                       그 값을 $value로 넘겨 보내고, 랩 DB가 돌려준 줄을 답안지 줄과 나란히 보인다
python run.py clear    랩 DB의 노드와 관계를 모두 지운다(매핑을 고쳐 처음부터 다시 넣을 때)
python run.py add      나중에 받은 설비 자료(extra/new_unit/)의 줄을 같은 매핑 표로 엮어, 새로 생긴 노드 · 연결만 load와 같은 쿼리로 보낸다
python run.py draft    스키마 초안 기능(app/features/draft_schema.py)을 다시 돌려 output/schema/에 적는다 — 그 뒤 load · ask는 그 스키마를 쓴다.
                       같은 글이면 받아 둔 답을 쓰고, 받아 둔 답이 쓸 수 없는 초안이면 같은 글로 새로 받는다(같은 글은 두 번까지)

매핑 표(mapping.csv)는 스키마의 클래스마다 식별자 한 줄 · 속성마다 한 줄 · 관계마다 한 줄이다(스키마에 없는 열은 적지 않는다):
  대상        클래스.id(그 클래스의 식별자) · 클래스.속성 · 관계 이름 가운데 하나
  원자료_표    한 줄이 인스턴스(관계면 연결) 하나가 되는 data/의 표
  원자료_열    값이 오는 열 — 식별자는 열 여럿이면 +로 잇고, 관계는 「시작 쪽 열 → 종료 쪽 열」(그 열들로 양쪽 인스턴스의 식별자를 만든다)
  까닭        그렇게 정한 까닭
노드는 식별자를 id 속성으로 갖는다(열 여럿이면 값을 :로 이은 것).
"""
from pathlib import Path
import argparse
import os
import sys
import webbrowser

from app.utils import llm_client
from app.utils.tables import ANSWER_TOKENS

# 출력은 늘 UTF-8로 쓴다 — 한국어 Windows에서 AI가 이 명령을 대신 실행하면 파이썬이 cp949로 써서 한글이 깨지고 「—」 같은 글자에서 멈춘다.
for _stream in (sys.stdout, sys.stderr):
    _stream.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent
# 학생이 Codex에 치는 글을 「부탁」이라 부르는 랩이라, LLM에 보내는 것은 터미널에서 「글」 · 「요청」으로 부른다(강사말 「이름」 — 한 낱말이 두 대상을 가리키지 않게,
# 2회차 확정 대본 wd0404 「request는 우리가 보낼 요청」 · wd0602 「모아 놓은 글을 LLM한테 보냈다는 줄」)
ANNOUNCE = 'LLM에 글을 보냅니다(요청 해시 {digest}, 이 폴더 기록 {n}번째 · 안내용 상한 {cap}개) — 첫 요청은 1분쯤 걸릴 수 있습니다.'
llm_client.configure(ROOT, project=True, max_tokens=ANSWER_TOKENS, announce=ANNOUNCE, word='요청')      # 응답 기록은 output/model_responses/, 접속 값과 키는 이 폴더의 .env

from app.utils import actions      # noqa: E402 — llm_client를 이 폴더로 맞춘 뒤 불러온다
from app.utils.tables import Stop      # noqa: E402
from app.utils.graphlab import Off      # noqa: E402
from app.utils.db import DockerOff      # noqa: E402
from app.ui.render import page, lines      # noqa: E402


def local(text):
    for root in (str(ROOT), ROOT.as_posix()):
        text = text.replace(root + os.sep, '').replace(root + '/', '').replace(root, '.')
    return text


def draft(args):
    """스키마 초안 기능 — 결과는 그 기능을 만들 때와 같은 결과 화면(output/result.html)과 터미널에."""
    title, blocks = actions.DR.draft()
    output = ROOT / 'output'
    output.mkdir(exist_ok=True)
    target = output / 'result.html'
    first = not target.exists()
    target.write_text(local(page(f'그래프 DB에 넣기 — {title}', '방금 실행한 명령: python run.py draft', blocks)), encoding='utf-8', newline='\n')      # 머리글은 실습 이름(노션 학생글)
    print(local('\n'.join(lines(blocks))))
    print('\n결과 화면: output/result.html' + ('' if first else ' — 열어 둔 화면에서 F5로 새로 고침합니다'))
    if first and not args.no_open:
        webbrowser.open(target.as_uri())
    return 1 if any(b['kind'] == 'lead' and b.get('tone') == 'stop' for b in blocks) else 0


def main():
    commands = dict(actions.COMMANDS, draft=draft)
    parser = argparse.ArgumentParser(description='그래프 실습')
    parser.add_argument('action', nargs='?', default='look', choices=list(commands))
    parser.add_argument('--no-open', action='store_true', help='db · draft에서 브라우저를 열지 않습니다')
    args = parser.parse_args()
    try:
        code = commands[args.action](args)
    except Stop as stop:
        print(local(str(stop)))
        code = 1
    except (Off, DockerOff, RuntimeError) as e:      # 랩 DB에 닿지 못함 · Docker가 꺼짐 · 랩 DB가 제때 뜨지 않음 — 할 일을 말한다
        print(local(str(e)))
        code = 1
    sys.exit(code if isinstance(code, int) else 0)


if __name__ == '__main__':
    main()
